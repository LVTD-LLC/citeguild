"""Bounded, owner-scoped read model for one sitemap-backed site."""

from __future__ import annotations

from dataclasses import dataclass

from django.core.paginator import Page, Paginator
from django.db.models import Count, F, Max, Q

from apps.core.choices import ArticleStates
from apps.core.models import Article, DetectedNetworkLink, Profile, Project
from apps.core.projects import ProjectService


@dataclass(frozen=True, slots=True)
class SitemapDetailsData:
    project: Project
    article_counts: dict[str, int]
    links_given: Page
    links_received: Page
    linked_domain_count: int
    linking_domain_count: int


@dataclass(frozen=True, slots=True)
class SitemapArticlesData:
    project: Project
    articles: Page


@dataclass(frozen=True, slots=True)
class SitemapLinksData:
    project: Project
    direction: str
    links: Page
    domain_count: int
    domain_summaries: tuple[dict, ...]


class SitemapDetailsService:
    LINK_PAGE_SIZE = 20
    ARTICLE_PAGE_SIZE = 25
    DOMAIN_SUMMARY_SIZE = 5
    INACTIVE_ARTICLE_GUIDANCE = {
        "noindex": (
            "This page asks crawlers not to index it. Keep that setting if intentional; "
            "otherwise review the page's noindex directive."
        ),
        "empty": (
            "Not enough readable article text was extracted. Check that the public page "
            "serves its main article as HTML."
        ),
        "sitemap_removed": (
            "This page is no longer in the active sitemap inventory. "
            "If you want it included, add it back to your sitemap within 30 days; "
            "after that, CiteGuild permanently deletes it and its detected-link records."
        ),
        "http_404": "The page returned 404. Restore it only if it should still be available.",
        "http_410": "The page returned 410. Restore it only if it should still be available.",
    }

    @classmethod
    def article_guidance(cls, article: Article) -> str:
        if article.is_active:
            return (
                "Indexed in CiteGuild. Retrieval still depends on site and account "
                "eligibility, the query and relevance; a citation is not guaranteed."
            )
        if article.state == ArticleStates.DISCOVERED:
            return (
                "Not searchable yet. Processing may still be running; check the "
                "latest site sync and check back later."
            )
        return cls.INACTIVE_ARTICLE_GUIDANCE.get(
            article.inactivity_reason,
            "Not currently available to source search. Review the public page "
            "and the latest site sync; ask the site operator if this persists.",
        )

    @staticmethod
    def _cross_site_links():
        return DetectedNetworkLink.objects.filter(is_active=True).exclude(
            source_article__project_id=F("target_project_id")
        )

    @classmethod
    def _links_given(cls, project: Project):
        return (
            cls._cross_site_links()
            .filter(source_article__project=project)
            .select_related("source_article", "target_project", "target_article")
            .order_by("-last_detected_at", "-id")
        )

    @classmethod
    def _links_received(cls, project: Project):
        return (
            cls._cross_site_links()
            .filter(target_project=project)
            .select_related("source_article__project", "target_project", "target_article")
            .order_by("-last_detected_at", "-id")
        )

    @staticmethod
    def _article_counts(project: Project) -> dict[str, int]:
        return Article.objects.filter(project=project).aggregate(
            total=Count("id", filter=~Q(inactivity_reason="sitemap_removed")),
            searchable=Count("id", filter=Q(is_active=True)),
            waiting=Count("id", filter=Q(state=ArticleStates.DISCOVERED)),
            inactive=Count("id", filter=Q(state=ArticleStates.INACTIVE)),
        )

    @classmethod
    def for_owner(
        cls,
        owner: Profile,
        project_uuid,
        *,
        given_page=1,
        received_page=1,
    ) -> SitemapDetailsData:
        project = ProjectService.get_for_owner(owner, project_uuid)
        project.latest_sync = project.sync_requests.order_by("-created_at", "-id").first()
        links_given = cls._links_given(project)
        links_received = cls._links_received(project)
        return SitemapDetailsData(
            project=project,
            article_counts=cls._article_counts(project),
            links_given=Paginator(links_given, cls.LINK_PAGE_SIZE).get_page(given_page or 1),
            links_received=Paginator(links_received, cls.LINK_PAGE_SIZE).get_page(
                received_page or 1
            ),
            linked_domain_count=links_given.values("target_project_id").distinct().count(),
            linking_domain_count=links_received.values("source_article__project_id")
            .distinct()
            .count(),
        )

    @classmethod
    def articles_for_owner(
        cls,
        owner: Profile,
        project_uuid,
        *,
        page=1,
    ) -> SitemapArticlesData:
        project = ProjectService.get_for_owner(owner, project_uuid)
        articles = Article.objects.filter(project=project).order_by("-last_seen_at", "-id")
        article_page = Paginator(articles, cls.ARTICLE_PAGE_SIZE).get_page(page or 1)
        for article in article_page:
            article.indexing_guidance = cls.article_guidance(article)
        return SitemapArticlesData(
            project=project,
            articles=article_page,
        )

    @classmethod
    def links_for_owner(
        cls,
        owner: Profile,
        project_uuid,
        *,
        direction="in",
        page=1,
    ) -> SitemapLinksData:
        project = ProjectService.get_for_owner(owner, project_uuid)
        normalized_direction = "out" if direction == "out" else "in"
        links_given = cls._links_given(project)
        links_received = cls._links_received(project)
        selected_links = links_given if normalized_direction == "out" else links_received
        domain_field = (
            "target_project__normalized_host"
            if normalized_direction == "out"
            else "source_article__project__normalized_host"
        )
        domain_summaries = tuple(
            selected_links.values(domain=F(domain_field))
            .annotate(
                link_count=Count("id"),
                last_detected_at=Max("last_detected_at"),
            )
            .order_by("-link_count", "domain")[: cls.DOMAIN_SUMMARY_SIZE]
        )
        links_page = Paginator(selected_links, cls.LINK_PAGE_SIZE).get_page(page or 1)
        return SitemapLinksData(
            project=project,
            direction=normalized_direction,
            links=links_page,
            domain_count=selected_links.values(domain_field).distinct().count(),
            domain_summaries=domain_summaries,
        )
