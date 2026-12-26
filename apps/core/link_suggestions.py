"""Suggest links an owner could add to articles CiteGuild has already indexed.

Two layers share one inbox: related pages on the same site, and related articles
on other member sites. Candidates come from the stored whole-article vectors, so
a scan never calls the embedding provider. CiteGuild only suggests; it never
edits a member's site, and it never prescribes anchor text.
"""

from __future__ import annotations

import logging
import math
import re
import time
from collections import Counter
from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import unquote, urlsplit
from uuid import UUID

from django.conf import settings
from django.conf.locale import LANG_INFO
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.db import transaction
from django.db.models import Count, F, Q
from django.utils import timezone
from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import ApiException, ResponseHandlingException

from apps.core.choices import (
    ArticleEmbeddingStates,
    ArticleStates,
    ExtractionStates,
    LinkSuggestionKinds,
    LinkSuggestionStatuses,
    ProjectStates,
)
from apps.core.funnel_analytics import LINK_SUGGESTION_DECIDED, track_funnel_event
from apps.core.models import (
    Article,
    ArticleSourceURL,
    LinkSuggestion,
    LinkSuggestionScan,
    OutboundLinkObservation,
    Profile,
    Project,
)

logger = logging.getLogger(__name__)

SCAN_TASK = "apps.core.link_suggestions.scan_due_articles"
SCAN_LOCK_KEY = "link-suggestions:scan-lock"
SCAN_LOCK_SECONDS = 25 * 60
SCAN_BATCH_SIZE = 200
RESCAN_AFTER = timedelta(days=7)
CANDIDATES_PER_LAYER = 8
SUGGESTIONS_PER_LAYER = 3
# Whole-article vectors this close are almost always the same text at two URLs.
DUPLICATE_RELEVANCE = 0.97
# Vectors miss copies with a few edits, so shared sentences are checked as well.
# In sampled pairs, edited copies shared 46% or more and related pages 33% or less.
COPY_SENTENCE_SHARE = 0.4
MIN_COPY_SENTENCES = 5
MAX_PASSAGE_CHARS = 400
MIN_PASSAGE_CHARS = 40
MAX_PASSAGES_PER_ARTICLE = 1_500
MAX_LIST_LIMIT = 100

DECISIONS = {
    "approve": LinkSuggestionStatuses.APPROVED,
    "dismiss": LinkSuggestionStatuses.DISMISSED,
    "reopen": LinkSuggestionStatuses.OPEN,
}

# Pages every site has. They match each other closely and never need a link.
_UTILITY_SLUGS = frozenset(
    """
    accessibility-statement acceptable-use-policy contact contact-us cookie-notice
    cookie-policy cookies-policy disclaimer dmca imprint legal legal-notice log-in login
    privacy privacy-notice privacy-policy refund-policy register sign-in sign-up signin
    signup terms terms-and-conditions terms-of-service terms-of-use tos
    agb datenschutz datenschutzerklaerung datenschutzerklärung impressum kontakt
    mentions-legales mentions-légales politique-de-confidentialite
    politique-de-confidentialité
    aviso-legal contacto politica-de-privacidad política-de-privacidad
    """.split()
)
_UTILITY_PARENTS = frozenset(
    {"about", "account", "accounts", "auth", "company", "legal", "pages", "policies"}
)
_PAGE_SUFFIX_RE = re.compile(r"\.(?:html?|php|aspx?)$")
_TERM_RE = re.compile(r"[^\W_]{3,}", re.UNICODE)
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
_STOPWORDS = frozenset(
    """
    about above after again all also and any are because been before being below between
    both but can could did does doing down during each few for from further had has have
    having her here hers him his how into its itself just more most much must not now off
    once only other our ours out over own same she should some such than that the their
    theirs them then there these they this those through too under until very was were
    what when where which while who whom why will with would you your yours
    """.split()
)


class LinkSuggestionError(Exception):
    """Stable adapter-safe failure without user content."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class LinkSuggestionList:
    count: int
    limit: int
    offset: int
    results: tuple[LinkSuggestion, ...]


def _terms(text: str) -> list[str]:
    return [term for term in _TERM_RE.findall(text.casefold()) if term not in _STOPWORDS]


def _is_utility_page(url: str) -> bool:
    """A legal, contact or sign-in page, judged by its path.

    `/privacy` and `/legal/privacy` count; `/blog/privacy` may be a real article.
    """
    path = unquote(urlsplit(url).path).casefold().replace("_", "-")
    segments = [segment for segment in path.split("/") if segment]
    if not segments:
        return False
    *parents, slug = segments
    return _PAGE_SUFFIX_RE.sub("", slug) in _UTILITY_SLUGS and all(
        parent in _UTILITY_PARENTS or parent in LANG_INFO for parent in parents
    )


def _clip(text: str) -> str:
    if len(text) <= MAX_PASSAGE_CHARS:
        return text
    cut = text.rfind(" ", 0, MAX_PASSAGE_CHARS - 1)
    return f"{text[: cut if cut > 0 else MAX_PASSAGE_CHARS - 1]}…"


@dataclass(frozen=True, slots=True)
class _Passages:
    """An article split into sentences, tokenized once and reused per candidate."""

    sentences: tuple[str, ...]
    keys: tuple[str, ...]
    terms: tuple[frozenset[str], ...]
    rarity: dict[str, float]

    @classmethod
    def from_text(cls, text: str, *, title: str = "") -> _Passages:
        # Extracted text often starts with the headline; a link does not go there.
        headline = " ".join(title.split()).casefold()
        sentences = []
        for line in text.splitlines():
            for sentence in _SENTENCE_RE.split(" ".join(line.split())):
                if len(sentence) >= MIN_PASSAGE_CHARS and sentence.casefold() != headline:
                    sentences.append(sentence)
                if len(sentences) >= MAX_PASSAGES_PER_ARTICLE:
                    break
        terms = tuple(frozenset(_terms(sentence)) for sentence in sentences)
        frequency = Counter(term for sentence_terms in terms for term in sentence_terms)
        total = len(sentences)
        # A word in every sentence (the site's own subject) says little about one passage.
        rarity = {term: math.log(1 + total / count) for term, count in frequency.items()}
        keys = tuple(sentence.casefold() for sentence in sentences)
        return cls(tuple(sentences), keys, terms, rarity)

    def shared_with(self, other: _Passages) -> frozenset[str]:
        return frozenset(self.keys) & frozenset(other.keys)

    def is_copy_of(self, other: _Passages) -> bool:
        """Most of the shorter page's sentences also appear in the longer one."""
        shared = len(self.shared_with(other))
        shorter = min(len(set(self.keys)), len(set(other.keys)))
        return shared >= MIN_COPY_SENTENCES and shared >= COPY_SENTENCE_SHARE * shorter

    def best(
        self,
        weights: dict[str, float],
        *,
        minimum_matches: int,
        skip: frozenset[str] = frozenset(),
    ) -> tuple[str, frozenset]:
        best_score = 0.0
        best_index = -1
        for index, sentence_terms in enumerate(self.terms):
            matched = sentence_terms & weights.keys()
            if len(matched) < minimum_matches or self.keys[index] in skip:
                continue
            score = sum(weights[term] * self.rarity[term] for term in matched)
            score /= math.sqrt(len(sentence_terms))
            if score > best_score:
                best_score = score
                best_index = index
        if best_index < 0:
            return "", frozenset()
        return _clip(self.sentences[best_index]), self.terms[best_index]


def _topic_weights(title: str, text: str) -> dict[str, float]:
    weights = {term: 1.0 for term, _count in Counter(_terms(text)).most_common(40)}
    for term in _terms(title):
        weights[term] = 3.0
    return weights


def _same_language(first: str, second: str) -> bool:
    if not first or not second:
        return True
    return first.split("-")[0].lower() == second.split("-")[0].lower()


def _eligible_articles():
    return Article.objects.filter(
        project__state=ProjectStates.ACTIVE,
        project__owner__user__is_active=True,
        state=ArticleStates.ACTIVE,
        is_active=True,
        extraction_state=ExtractionStates.READY,
        embedding__state=ArticleEmbeddingStates.SUCCEEDED,
        embedding__content_hash=F("content_hash"),
        embedding__model=settings.EMBEDDING_MODEL,
        embedding__dimensions=settings.EMBEDDING_DIMENSIONS,
    )


def _eligible_project_uuids() -> set[UUID]:
    return set(
        Project.objects.filter(
            state=ProjectStates.ACTIVE,
            owner__user__is_active=True,
        ).values_list("uuid", flat=True)
    )


def _linked_target_ids(source: Article, target_ids: set[int]) -> set[int]:
    """Targets the source already links to, by resolved article or by any known URL."""
    if not target_ids:
        return set()
    observations = OutboundLinkObservation.objects.filter(source_article=source, is_active=True)
    linked = set(
        observations.filter(target_article_id__in=target_ids).values_list(
            "target_article_id", flat=True
        )
    )
    destinations = set(observations.values_list("normalized_destination_url", flat=True))
    if not destinations:
        return linked
    linked.update(
        Article.objects.filter(
            pk__in=target_ids, normalized_canonical_url__in=destinations
        ).values_list("pk", flat=True)
    )
    linked.update(
        ArticleSourceURL.objects.filter(
            article_id__in=target_ids, normalized_url__in=destinations
        ).values_list("article_id", flat=True)
    )
    return linked


@dataclass(frozen=True, slots=True)
class _Candidate:
    target_id: int
    kind: str
    relevance: float
    source_passage: str
    target_passage: str


def _pair_passages(source: Article, source_passages: _Passages, hit) -> tuple[str, str]:
    """The sentence to link from and one from the target, or blanks for a poor pair."""
    target_passages = _Passages.from_text(hit.content, title=hit.title)
    if source_passages.is_copy_of(target_passages):
        return "", ""
    # A sentence printed on both pages is template text, not about the target.
    shared = source_passages.shared_with(target_passages)
    # No sentence about the target's subject means nowhere obvious to put the link.
    source_passage, passage_terms = source_passages.best(
        _topic_weights(hit.title, hit.content),
        minimum_matches=2,
        skip=shared,
    )
    if not source_passage:
        return "", ""
    weights = dict.fromkeys(_terms(source.title), 1.0)
    weights.update(dict.fromkeys(passage_terms, 2.0))
    target_passage, _terms_used = target_passages.best(weights, minimum_matches=1, skip=shared)
    return source_passage, target_passage


def _is_scored_match(source: Article, hit) -> bool:
    return (
        math.isfinite(hit.score)
        and settings.LINK_SUGGESTION_MIN_RELEVANCE <= hit.score < DUPLICATE_RELEVANCE
        and _same_language(source.language, hit.language)
        and not _is_utility_page(hit.canonical_url)
    )


def _layer_candidates(source, source_passages, hits, *, kind, target_ids, linked):
    candidates = []
    for hit in hits:
        target_id = target_ids.get(hit.article_uuid)
        if (
            target_id is None
            or target_id == source.pk
            or target_id in linked
            or not _is_scored_match(source, hit)
        ):
            continue
        source_passage, target_passage = _pair_passages(source, source_passages, hit)
        if not source_passage:
            continue
        candidates.append(
            _Candidate(
                target_id=target_id,
                kind=kind,
                relevance=round(max(0.0, min(1.0, hit.score)), 6),
                source_passage=source_passage,
                target_passage=target_passage,
            )
        )
        if len(candidates) >= SUGGESTIONS_PER_LAYER:
            break
    return candidates


def _nearest_articles(article: Article, eligible_project_uuids: set[UUID], client):
    """Closest pages on the same site and on other member sites, nearest first."""
    from apps.search.qdrant import semantic_search

    project = article.project
    if _is_utility_page(article.normalized_canonical_url):
        return [], []
    vector = [float(value) for value in article.embedding.vector]
    internal_hits = semantic_search(
        vector,
        authorized_project_uuids={project.uuid},
        site_host=project.normalized_host,
        # One extra result: the article is always its own nearest neighbour.
        limit=CANDIDATES_PER_LAYER + 1,
        client=client,
    )
    other_projects = eligible_project_uuids - {project.uuid}
    network_hits = (
        semantic_search(
            vector,
            authorized_project_uuids=other_projects,
            excluded_site_hosts={project.normalized_host},
            limit=CANDIDATES_PER_LAYER,
            client=client,
        )
        if other_projects
        else []
    )
    return internal_hits, network_hits


def scan_article(
    article: Article,
    *,
    eligible_project_uuids: set[UUID],
    client: QdrantClient | None = None,
    now=None,
) -> int:
    """Refresh one article's suggestions and return how many are open afterwards."""
    now = now or timezone.now()
    project = article.project
    internal_hits, network_hits = _nearest_articles(article, eligible_project_uuids, client)

    with transaction.atomic():
        existing = {
            suggestion.target_article_id: suggestion
            for suggestion in LinkSuggestion.objects.select_for_update().filter(
                source_article=article
            )
        }
        target_ids = dict(
            Article.objects.filter(
                uuid__in=[hit.article_uuid for hit in (*internal_hits, *network_hits)]
            ).values_list("uuid", "pk")
        )
        linked = _linked_target_ids(article, set(target_ids.values()) | set(existing))

        for target_id, suggestion in existing.items():
            if target_id in linked and suggestion.status in {
                LinkSuggestionStatuses.OPEN,
                LinkSuggestionStatuses.APPROVED,
            }:
                suggestion.status = LinkSuggestionStatuses.LINKED
                suggestion.linked_at = now
                suggestion.save(update_fields=["status", "linked_at", "updated_at"])

        source_passages = _Passages.from_text(article.content, title=article.title)
        candidates = [
            *_layer_candidates(
                article,
                source_passages,
                internal_hits,
                kind=LinkSuggestionKinds.INTERNAL,
                target_ids=target_ids,
                linked=linked,
            ),
            *_layer_candidates(
                article,
                source_passages,
                network_hits,
                kind=LinkSuggestionKinds.NETWORK,
                target_ids=target_ids,
                linked=linked,
            ),
        ]
        fresh = set()
        for candidate in candidates:
            fresh.add(candidate.target_id)
            suggestion = existing.get(candidate.target_id)
            if suggestion is None:
                LinkSuggestion.objects.create(
                    project=project,
                    source_article=article,
                    target_article_id=candidate.target_id,
                    kind=candidate.kind,
                    relevance=candidate.relevance,
                    source_passage=candidate.source_passage,
                    target_passage=candidate.target_passage,
                )
            elif suggestion.status == LinkSuggestionStatuses.OPEN:
                suggestion.kind = candidate.kind
                suggestion.relevance = candidate.relevance
                suggestion.source_passage = candidate.source_passage
                suggestion.target_passage = candidate.target_passage
                suggestion.save()
            # A decision is the owner's; a rescan never reopens or rewrites it.

        stale = [
            suggestion.pk
            for target_id, suggestion in existing.items()
            if suggestion.status == LinkSuggestionStatuses.OPEN and target_id not in fresh
        ]
        LinkSuggestion.objects.filter(pk__in=stale).delete()
        LinkSuggestionScan.objects.update_or_create(
            article=article,
            defaults={"content_hash": article.content_hash, "scanned_at": now},
        )
        return LinkSuggestion.objects.filter(
            source_article=article,
            status=LinkSuggestionStatuses.OPEN,
        ).count()


def _log_scan(*, status: str, scanned: int, started_at: float, error_type: str = "") -> None:
    log = logger.info if status != "failed" else logger.warning
    log(
        "link_suggestions.scan.completed",
        extra={
            "event.name": "link_suggestions.scan.completed",
            "operation.status": status,
            "outcome": "failure" if status == "failed" else "success",
            "link_suggestions.scanned_articles": scanned,
            "duration_ms": max(0, round((time.perf_counter() - started_at) * 1_000)),
            "error.type": error_type,
        },
    )


def scan_due_articles(
    batch_size: int = SCAN_BATCH_SIZE,
    *,
    client: QdrantClient | None = None,
    now=None,
) -> dict:
    """Scan a bounded batch of articles that are new, changed, or a week stale."""
    from apps.search.qdrant import QdrantContractError

    started_at = time.perf_counter()
    if not (settings.LINK_SUGGESTIONS_ENABLED and settings.CITEGUILD_INDEXING_ENABLED):
        return {"status": "disabled", "scanned": 0}
    # A slow batch must not overlap the next scheduled run.
    if not cache.add(SCAN_LOCK_KEY, "1", timeout=SCAN_LOCK_SECONDS):
        return {"status": "locked", "scanned": 0}

    now = now or timezone.now()
    scanned = 0
    try:
        # A raised cutoff applies to the inbox now, not at each article's next rescan.
        LinkSuggestion.objects.filter(
            status=LinkSuggestionStatuses.OPEN,
            relevance__lt=settings.LINK_SUGGESTION_MIN_RELEVANCE,
        ).delete()
        due = (
            _eligible_articles()
            .filter(
                Q(link_suggestion_scan__isnull=True)
                | Q(link_suggestion_scan__scanned_at__lte=now - RESCAN_AFTER)
                | ~Q(link_suggestion_scan__content_hash=F("content_hash"))
            )
            .order_by(F("link_suggestion_scan__scanned_at").asc(nulls_first=True), "pk")
            .values_list("pk", flat=True)[: max(1, int(batch_size))]
        )
        article_ids = list(due)
        eligible_project_uuids = _eligible_project_uuids() if article_ids else set()
        for article_id in article_ids:
            article = (
                _eligible_articles()
                .select_related("project", "embedding")
                .filter(pk=article_id)
                .first()
            )
            if article is None:
                continue
            scan_article(
                article,
                eligible_project_uuids=eligible_project_uuids,
                client=client,
                now=now,
            )
            scanned += 1
    except (
        ApiException,
        ResponseHandlingException,
        ImproperlyConfigured,
        QdrantContractError,
    ) as error:
        # The index is unavailable; the same articles are still due on the next run.
        _log_scan(
            status="failed",
            scanned=scanned,
            started_at=started_at,
            error_type=type(error).__name__,
        )
        return {"status": "failed", "scanned": scanned}
    finally:
        cache.delete(SCAN_LOCK_KEY)
    _log_scan(status="succeeded", scanned=scanned, started_at=started_at)
    return {"status": "succeeded", "scanned": scanned}


class LinkSuggestionService:
    @staticmethod
    def _visible(owner: Profile):
        """Owner-scoped rows whose two articles are both still eligible to show."""
        return (
            LinkSuggestion.objects.filter(
                project__owner=owner,
                source_article__is_active=True,
                target_article__is_active=True,
                target_article__project__state=ProjectStates.ACTIVE,
                target_article__project__owner__user__is_active=True,
            )
            .select_related("project", "source_article", "target_article__project")
            .defer("source_article__content", "target_article__content")
            .order_by("-relevance", "id")
        )

    @classmethod
    def list_for_owner(
        cls,
        owner: Profile,
        *,
        domain: str | None = None,
        kind: str | None = None,
        status: str = LinkSuggestionStatuses.OPEN,
        limit: int = 20,
        offset: int = 0,
    ) -> LinkSuggestionList:
        if kind is not None and kind not in LinkSuggestionKinds.values:
            raise LinkSuggestionError("invalid_kind")
        if status not in LinkSuggestionStatuses.values:
            raise LinkSuggestionError("invalid_status")
        if (
            isinstance(limit, bool)
            or isinstance(offset, bool)
            or not isinstance(limit, int)
            or not isinstance(offset, int)
            or not 1 <= limit <= MAX_LIST_LIMIT
            or offset < 0
        ):
            raise LinkSuggestionError("invalid_page")
        suggestions = cls._visible(owner).filter(status=status)
        if domain is not None:
            host = str(domain).strip().rstrip(".").lower()
            if not Project.objects.filter(owner=owner, normalized_host=host).exists():
                raise LinkSuggestionError("site_not_found")
            suggestions = suggestions.filter(project__normalized_host=host)
        if kind is not None:
            suggestions = suggestions.filter(kind=kind)
        return LinkSuggestionList(
            count=suggestions.count(),
            limit=limit,
            offset=offset,
            results=tuple(suggestions[offset : offset + limit]),
        )

    @classmethod
    def counts_for_project(cls, owner: Profile, project: Project) -> dict[str, dict[str, int]]:
        """Visible suggestion counts as counts[kind][status], zero-filled."""
        counts = {
            kind: dict.fromkeys(LinkSuggestionStatuses.values, 0)
            for kind in LinkSuggestionKinds.values
        }
        rows = (
            cls._visible(owner)
            .filter(project=project)
            .order_by()
            .values("kind", "status")
            .annotate(total=Count("id"))
        )
        for row in rows:
            counts[row["kind"]][row["status"]] = row["total"]
        return counts

    @classmethod
    def decide(
        cls,
        owner: Profile,
        suggestion_uuid,
        decision: str,
        *,
        interface: str = "dashboard",
    ) -> LinkSuggestion:
        """Record the owner's decision. Nothing is published or changed on their site."""
        status = DECISIONS.get(decision)
        if status is None:
            raise LinkSuggestionError("invalid_decision")
        owner.refresh_from_db()
        if not owner.has_product_access:
            raise PermissionDenied("An active account is required.")
        with transaction.atomic():
            suggestion = (
                LinkSuggestion.objects.select_for_update(of=("self",))
                .select_related("project")
                .filter(project__owner=owner, uuid=suggestion_uuid)
                .first()
            )
            if suggestion is None:
                raise LinkSuggestionError("suggestion_not_found")
            if suggestion.status == LinkSuggestionStatuses.LINKED:
                raise LinkSuggestionError("suggestion_already_linked")
            if suggestion.status == status:
                return suggestion
            suggestion.status = status
            suggestion.decided_at = (
                None if status == LinkSuggestionStatuses.OPEN else timezone.now()
            )
            suggestion.save(update_fields=["status", "decided_at", "updated_at"])
        track_funnel_event(
            owner,
            LINK_SUGGESTION_DECIDED,
            {
                "site_id": str(suggestion.project.uuid),
                "kind": suggestion.kind,
                "decision": decision,
                "interface": interface,
            },
            source_function="LinkSuggestionService.decide",
        )
        return suggestion


def serialize_suggestion(suggestion: LinkSuggestion) -> dict:
    """Public-safe fields shared by the API and MCP adapters."""
    source = suggestion.source_article
    target = suggestion.target_article
    return {
        "id": suggestion.uuid,
        "kind": suggestion.kind,
        "status": suggestion.status,
        "relevance": suggestion.relevance,
        "site": suggestion.project.normalized_host,
        "source_title": source.title,
        "source_url": source.normalized_canonical_url,
        "source_passage": suggestion.source_passage,
        "target_title": target.title,
        "target_url": target.normalized_canonical_url,
        "target_domain": target.project.normalized_host,
        "target_passage": suggestion.target_passage,
        "created_at": suggestion.created_at,
        "decided_at": suggestion.decided_at,
        "linked_at": suggestion.linked_at,
    }
