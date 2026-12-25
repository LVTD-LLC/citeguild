from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path
from urllib.parse import urlsplit

import frontmatter
import markdown
from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from apps.pages.markdown import ScrollableTablesExtension

logger = logging.getLogger(__name__)

SAAS_LINK_BUILDING_UPDATED_AT = date(2026, 12, 25)
PRIVACY_POLICY_UPDATED_AT = date(2026, 12, 22)

BLOG_TITLE = "CiteGuild Blog"
BLOG_DESCRIPTION = "AI-native editorial source network for relevant agent-discovered citations"
BLOG_DEFAULT_AUTHOR = "LVTD LLC"
BLOG_DEFAULT_AUTHOR_URL = "https://lvtd.dev"
# Matches the default in components/seo.html, so guides allow full snippets and image previews.
BLOG_DEFAULT_ROBOTS = "index, follow, max-snippet:-1, max-image-preview:large"
BLOG_DEFAULT_IMAGE_ALT = "CiteGuild. Guides for writing with sources."
BLOG_MARKDOWN_EXTENSIONS = ["fenced_code", "tables", ScrollableTablesExtension()]
BLOG_REQUIRED_FRONTMATTER = ("title", "description", "published_at")
BLOG_RELATED_LIMIT = 3
# Interactive tools a post can show above its text, through the `tool` front matter field.
BLOG_TOOL_TEMPLATES = {"citation-checker": "pages/blog/tools/citation-checker.html"}
BLOG_SLUG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class BlogPostNotFound(Exception):
    pass


class BlogPostValidationError(ValueError):
    pass


@dataclass(frozen=True)
class BlogPost:
    slug: str
    title: str
    description: str
    content: str
    html: str
    published_at: datetime
    updated_at: datetime
    author: str
    keywords: tuple[str, ...]
    topics: tuple[str, ...]
    canonical_url: str
    image: str
    image_alt: str
    robots: str
    item_list: tuple[tuple[str, str], ...]
    faqs: tuple[tuple[str, str], ...]
    howto_steps: tuple[tuple[str, str], ...]
    related: tuple[str, ...]
    tool: str
    source_path: Path

    @property
    def image_url(self) -> str:
        # Markdown validation also runs before collectstatic has built the manifest.
        return build_absolute_public_url(self.image) if self.image else blog_image_url()

    @property
    def tool_template(self) -> str:
        return BLOG_TOOL_TEMPLATES.get(self.tool, "")

    def get_absolute_url(self) -> str:
        return reverse("blog_post", kwargs={"slug": self.slug})

    @property
    def reading_time_minutes(self) -> int:
        words = re.findall(r"\w+", self.content)
        return max(1, round(len(words) / 225))

    @property
    def metadata_keywords(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys([*self.keywords, *self.topics]))


def blog_posts_dir() -> Path:
    return Path(settings.BLOG_POSTS_DIR)


def build_absolute_public_url(path: str) -> str:
    parsed = urlsplit(path)
    if parsed.scheme and parsed.netloc:
        return path
    return f"{settings.SITE_URL.rstrip('/')}/{path.lstrip('/')}"


def is_blog_slug(value: str) -> bool:
    return bool(BLOG_SLUG_PATTERN.fullmatch(value))


def _coerce_string(value, field_name: str) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    raise BlogPostValidationError(f"{field_name} must be a string")


def _coerce_string_list(value, field_name: str) -> tuple[str, ...]:
    if value in (None, ""):
        return ()
    if isinstance(value, str):
        values = [part.strip() for part in value.split(",")]
    elif isinstance(value, (list, tuple)):
        values = [str(part).strip() for part in value]
    else:
        raise BlogPostValidationError(f"{field_name} must be a string or list")
    return tuple(part for part in values if part)


def _coerce_named_links(value, field_name: str) -> tuple[tuple[str, str], ...]:
    if value in (None, ""):
        return ()
    if not isinstance(value, list):
        raise BlogPostValidationError(f"{field_name} must be a list")

    items = []
    for item in value:
        if not isinstance(item, dict):
            raise BlogPostValidationError(f"{field_name} entries must be mappings")
        name = _coerce_string(item.get("name"), f"{field_name}.name")
        url = _coerce_string(item.get("url"), f"{field_name}.url")
        if not name or not url:
            raise BlogPostValidationError(f"{field_name} entries require name and url")
        items.append((name, url))
    return tuple(items)


def _coerce_howto_steps(value) -> tuple[tuple[str, str], ...]:
    if value in (None, ""):
        return ()
    if not isinstance(value, list):
        raise BlogPostValidationError("howto_steps must be a list")

    steps = []
    for item in value:
        if not isinstance(item, dict):
            raise BlogPostValidationError("howto_steps entries must be mappings")
        name = _coerce_string(item.get("name"), "howto_steps.name")
        text = _coerce_string(item.get("text"), "howto_steps.text")
        if not name or not text:
            raise BlogPostValidationError("howto_steps entries require name and text")
        steps.append((name, text))
    return tuple(steps)


def _coerce_faqs(value) -> tuple[tuple[str, str], ...]:
    if value in (None, ""):
        return ()
    if not isinstance(value, list):
        raise BlogPostValidationError("faqs must be a list")

    items = []
    for item in value:
        if not isinstance(item, dict):
            raise BlogPostValidationError("faqs entries must be mappings")
        question = _coerce_string(item.get("question"), "faqs.question")
        answer = _coerce_string(item.get("answer"), "faqs.answer")
        if not question or not answer:
            raise BlogPostValidationError("faqs entries require question and answer")
        items.append((question, answer))
    return tuple(items)


def _ensure_aware(value: datetime) -> datetime:
    if timezone.is_aware(value):
        return value
    return timezone.make_aware(value, timezone.get_default_timezone())


def _coerce_datetime(value, field_name: str) -> datetime:
    if isinstance(value, datetime):
        return _ensure_aware(value)
    if isinstance(value, date):
        return _ensure_aware(datetime.combine(value, time.min))
    if isinstance(value, str):
        parsed_datetime = parse_datetime(value)
        if parsed_datetime is not None:
            return _ensure_aware(parsed_datetime)
        parsed_date = parse_date(value)
        if parsed_date is not None:
            return _ensure_aware(datetime.combine(parsed_date, time.min))
    raise BlogPostValidationError(f"{field_name} must be a date or datetime")


def _validate_required_frontmatter(metadata: dict, path: Path) -> None:
    missing = [field for field in BLOG_REQUIRED_FRONTMATTER if not metadata.get(field)]
    if missing:
        fields = ", ".join(missing)
        raise BlogPostValidationError(f"{path.name} missing required frontmatter: {fields}")


def load_blog_post(path: Path, *, content_dir: Path | None = None) -> BlogPost:
    content_dir = content_dir or blog_posts_dir()
    slug = path.relative_to(content_dir).with_suffix("").as_posix()
    if "/" in slug or not is_blog_slug(slug):
        raise BlogPostValidationError(f"{path.name} must use a lowercase filename slug")

    try:
        post = frontmatter.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise BlogPostValidationError(f"{path.name} has invalid frontmatter") from exc

    metadata = dict(post.metadata)
    _validate_required_frontmatter(metadata, path)

    title = _coerce_string(metadata.get("title"), "title")
    description = _coerce_string(metadata.get("description"), "description")
    published_at = _coerce_datetime(metadata.get("published_at"), "published_at")
    updated_at = _coerce_datetime(metadata.get("updated_at", published_at), "updated_at")
    author = _coerce_string(metadata.get("author", BLOG_DEFAULT_AUTHOR), "author")
    keywords = _coerce_string_list(metadata.get("keywords"), "keywords")
    topics = _coerce_string_list(metadata.get("topics"), "topics")
    canonical_url = _coerce_string(metadata.get("canonical_url"), "canonical_url")
    image = _coerce_string(metadata.get("image"), "image")
    image_alt = _coerce_string(metadata.get("image_alt"), "image_alt")
    robots = _coerce_string(metadata.get("robots", BLOG_DEFAULT_ROBOTS), "robots")
    item_list = _coerce_named_links(metadata.get("item_list"), "item_list")
    faqs = _coerce_faqs(metadata.get("faqs"))
    howto_steps = _coerce_howto_steps(metadata.get("howto_steps"))
    related = _coerce_string_list(metadata.get("related"), "related")
    tool = _coerce_string(metadata.get("tool"), "tool")
    if tool and tool not in BLOG_TOOL_TEMPLATES:
        raise BlogPostValidationError("tool must name a known blog tool")

    content = post.content.strip()
    html = markdown.markdown(content, extensions=BLOG_MARKDOWN_EXTENSIONS)

    return BlogPost(
        slug=slug,
        title=title,
        description=description,
        content=content,
        html=html,
        published_at=published_at,
        updated_at=updated_at,
        author=author,
        keywords=keywords,
        topics=topics,
        canonical_url=canonical_url
        or build_absolute_public_url(reverse("blog_post", kwargs={"slug": slug})),
        image=image,
        image_alt=image_alt if image else BLOG_DEFAULT_IMAGE_ALT,
        robots=robots,
        item_list=item_list,
        faqs=faqs,
        howto_steps=howto_steps,
        related=related,
        tool=tool,
        source_path=path,
    )


def list_blog_posts() -> list[BlogPost]:
    content_dir = blog_posts_dir()
    if not content_dir.exists():
        return []

    posts = []
    for path in content_dir.glob("*.md"):
        try:
            posts.append(load_blog_post(path, content_dir=content_dir))
        except BlogPostValidationError:
            logger.warning(
                "blog.post.load.completed",
                extra={
                    "event.name": "blog.post.load.completed",
                    "post_slug": path.stem,
                    "outcome": "failure",
                    "error.type": "BlogPostValidationError",
                },
            )
    return sorted(posts, key=lambda post: (post.published_at, post.slug), reverse=True)


def related_blog_posts(post: BlogPost, *, limit: int = BLOG_RELATED_LIMIT) -> list[BlogPost]:
    """Guides to read next: the post's own `related` slugs, then posts sharing topics."""
    candidates = {
        other.slug: other
        for other in list_blog_posts()
        if other.slug != post.slug and "noindex" not in other.robots.lower()
    }
    chosen = [candidates.pop(slug) for slug in post.related if slug in candidates]
    topics = set(post.topics)
    # sorted() is stable, so equal overlaps keep list_blog_posts' newest-first order.
    by_topic = sorted(
        (other for other in candidates.values() if topics & set(other.topics)),
        key=lambda other: len(topics & set(other.topics)),
        reverse=True,
    )
    return [*chosen, *by_topic][:limit]


def get_blog_post(slug: str) -> BlogPost:
    if not is_blog_slug(slug):
        raise BlogPostNotFound(slug)

    content_dir = blog_posts_dir()
    path = content_dir / f"{slug}.md"
    if not path.exists():
        raise BlogPostNotFound(slug)
    return load_blog_post(path, content_dir=content_dir)


def iter_blog_post_validation_errors() -> list[BlogPostValidationError]:
    content_dir = blog_posts_dir()
    if not content_dir.exists():
        return []

    errors = []
    for path in sorted(content_dir.glob("*.md")):
        try:
            load_blog_post(path, content_dir=content_dir)
        except BlogPostValidationError as exc:
            errors.append(exc)
    return errors


def blog_image_url() -> str:
    return build_absolute_public_url(static("images/meta/guides.png"))


def blog_index_url() -> str:
    return build_absolute_public_url(reverse("blog_posts"))


def author_schema(name: str, author_url: str = BLOG_DEFAULT_AUTHOR_URL) -> dict:
    if name == "CiteGuild":
        return organization_schema()
    schema = {"@type": "Person", "name": name}
    if author_url:
        schema["url"] = author_url
    return schema


def organization_schema() -> dict:
    return {
        "@type": "Organization",
        "@id": f"{build_absolute_public_url('/')}#organization",
        "name": "CiteGuild",
        "url": build_absolute_public_url("/"),
        "logo": {
            "@type": "ImageObject",
            "url": build_absolute_public_url(static("images/citeguild-logo.svg")),
        },
    }


def publisher_schema() -> dict:
    return organization_schema()


def software_application_schema() -> dict:
    return {
        "@type": "SoftwareApplication",
        "@id": f"{build_absolute_public_url('/')}#software",
        "name": "CiteGuild",
        "url": build_absolute_public_url("/"),
        "description": (
            "CiteGuild makes member articles discoverable when AI writing agents "
            "need a relevant source."
        ),
        "applicationCategory": "BusinessApplication",
        "operatingSystem": "Web",
        "publisher": {"@id": organization_schema()["@id"]},
        "offers": {
            "@type": "Offer",
            "price": "0.00",
            "priceCurrency": "USD",
            "url": build_absolute_public_url(reverse("pricing")),
            "availability": "https://schema.org/InStock",
        },
    }


def homepage_schema() -> dict:
    return {
        "@context": "https://schema.org",
        "@graph": [organization_schema(), software_application_schema()],
    }


def use_case_page_schema(
    *,
    name: str,
    path: str,
    questions_and_answers: list[tuple[str, str]],
    date_modified: date | None = None,
) -> dict:
    software = software_application_schema()
    software["url"] = build_absolute_public_url(path)

    breadcrumbs = breadcrumb_list_schema([("Home", "/"), (name, path)])
    breadcrumbs.pop("@context")
    faq = faq_page_schema(questions_and_answers)
    faq.pop("@context")
    if date_modified is not None:
        faq["dateModified"] = date_modified.isoformat()
    return {
        "@context": "https://schema.org",
        "@graph": [software, breadcrumbs, faq],
    }


def faq_page_schema(questions_and_answers: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": question,
                "acceptedAnswer": {"@type": "Answer", "text": answer},
            }
            for question, answer in questions_and_answers
        ],
    }


def breadcrumb_list_schema(items: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": position,
                "name": name,
                "item": build_absolute_public_url(path),
            }
            for position, (name, path) in enumerate(items, start=1)
        ],
    }


def article_schema(
    *,
    headline: str,
    description: str,
    path: str,
    date_published: datetime,
    date_modified: datetime,
) -> dict:
    url = build_absolute_public_url(path)
    return {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": headline,
        "description": description,
        "url": url,
        "datePublished": date_published.isoformat(),
        "dateModified": date_modified.isoformat(),
        "publisher": publisher_schema(),
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
    }


def blog_post_schema(post: BlogPost) -> dict:
    article = {
        "@type": "BlogPosting",
        "headline": post.title,
        "description": post.description,
        "image": post.image_url,
        "url": post.canonical_url,
        "datePublished": post.published_at.isoformat(),
        "dateModified": post.updated_at.isoformat(),
        "author": author_schema(post.author),
        "publisher": publisher_schema(),
        "articleBody": post.content,
        "mainEntityOfPage": {"@type": "WebPage", "@id": post.canonical_url},
    }
    if post.metadata_keywords:
        article["keywords"] = list(post.metadata_keywords)

    graph = [
        article,
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "Home",
                    "item": build_absolute_public_url("/"),
                },
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": "Blog",
                    "item": blog_index_url(),
                },
                {
                    "@type": "ListItem",
                    "position": 3,
                    "name": post.title,
                    "item": post.canonical_url,
                },
            ],
        },
    ]
    if post.item_list:
        graph.append(
            {
                "@type": "ItemList",
                "name": f"Options covered in {post.title}",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": position,
                        "name": name,
                        "url": url,
                    }
                    for position, (name, url) in enumerate(post.item_list, start=1)
                ],
            }
        )
    if post.faqs:
        faq = faq_page_schema(list(post.faqs))
        faq.pop("@context")
        graph.append(faq)
    if post.howto_steps:
        graph.append(
            {
                "@type": "HowTo",
                "name": post.title,
                "description": post.description,
                "url": post.canonical_url,
                "step": [
                    {
                        "@type": "HowToStep",
                        "position": position,
                        "name": name,
                        "text": text,
                    }
                    for position, (name, text) in enumerate(post.howto_steps, start=1)
                ],
            }
        )
    return {"@context": "https://schema.org", "@graph": graph}


def blog_index_schema(posts: list[BlogPost]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": BLOG_TITLE,
        "description": BLOG_DESCRIPTION,
        "url": blog_index_url(),
        "publisher": publisher_schema(),
        "blogPost": [
            {
                "@type": "BlogPosting",
                "headline": post.title,
                "description": post.description,
                "url": post.canonical_url,
                "datePublished": post.published_at.isoformat(),
            }
            for post in posts
        ],
    }


def json_ld(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
