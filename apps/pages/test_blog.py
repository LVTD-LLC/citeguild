import html
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from email.message import Message as HTTPMessage
from pathlib import Path

import pytest
from django.contrib.auth.models import AnonymousUser
from django.contrib.sitemaps.views import sitemap as sitemap_view
from django.core.checks import run_checks
from django.urls import reverse

from apps.pages.services import (
    BLOG_DEFAULT_ROBOTS,
    BlogPostValidationError,
    blog_post_schema,
    get_blog_post,
    list_blog_posts,
    load_blog_post,
    publisher_schema,
    related_blog_posts,
)
from citeguild.sitemaps import BlogSitemap, StaticViewSitemap, sitemaps

pytestmark = pytest.mark.django_db


@pytest.fixture
def blog_posts_dir(tmp_path, settings):
    settings.BLOG_POSTS_DIR = tmp_path
    settings.SITE_URL = "https://canonical.example"
    return tmp_path


def write_post(blog_posts_dir, slug, frontmatter, body):
    fields = "\n".join(f"{key}: {value}" for key, value in frontmatter.items())
    path = blog_posts_dir / f"{slug}.md"
    path.write_text(f"---\n{fields}\n---\n\n{body}\n", encoding="utf-8")
    return path


def test_blog_index_renders_empty_state(client, blog_posts_dir):
    response = client.get(reverse("blog_posts"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "No blog posts available at the moment." in content
    assert 'href="https://canonical.example/blog/"' in content
    default_image_url = "https://canonical.example/static/images/meta/guides.png"
    assert f'property="og:image" content="{default_image_url}"' in content
    assert 'name="twitter:card" content="summary_large_image"' in content
    assert f'name="twitter:image" content="{default_image_url}"' in content


def test_blog_post_renders_markdown_and_frontmatter_metadata(client, blog_posts_dir):
    write_post(
        blog_posts_dir,
        "agent-managed-workflows",
        {
            "title": "Agent-managed workflows",
            "description": "How AI agents keep the app current.",
            "published_at": "2026-07-03",
            "updated_at": "2026-07-04",
            "author": "Ada Lovelace",
            "keywords": "[Django, SaaS]",
            "topics": "[agent workflows, deployments]",
            "image": "/static/blog/agent-managed-workflows.png",
            "image_alt": "Agent workflow dashboard",
        },
        "## Why agents need it\n\nAgents need **stable files** for posts.",
    )

    response = client.get(reverse("blog_post", kwargs={"slug": "agent-managed-workflows"}))

    assert response.status_code == 200
    content = response.content.decode()
    assert "<title>Agent-managed workflows | CiteGuild Blog</title>" in content
    assert '<meta name="description" content="How AI agents keep the app current." />' in content
    assert (
        '<link rel="canonical" href="https://canonical.example/blog/agent-managed-workflows" />'
        in content
    )
    assert "<h2>Why agents need it</h2>" in content
    assert "<strong>stable files</strong>" in content
    assert 'property="article:published_time"' in content
    assert 'content="2026-07-03T00:00:00+00:00"' in content
    assert (
        'property="og:image" content="https://canonical.example/static/blog/agent-managed-workflows.png"'
        in content
    )
    assert "Agent workflow dashboard" in content
    assert '"@type": "BlogPosting"' in content
    assert '"datePublished": "2026-07-03T00:00:00+00:00"' in content
    schema = json.loads(response.context["schema_json"])
    article = next(item for item in schema["@graph"] if item["@type"] == "BlogPosting")
    assert article["author"]["@type"] == "Person"
    assert article["author"]["name"] == "Ada Lovelace"


def test_blog_posts_are_sorted_by_publication_date(blog_posts_dir):
    write_post(
        blog_posts_dir,
        "older-post",
        {
            "title": "Older post",
            "description": "Older description.",
            "published_at": "2026-07-01",
        },
        "Older body.",
    )
    write_post(
        blog_posts_dir,
        "newer-post",
        {
            "title": "Newer post",
            "description": "Newer description.",
            "published_at": "2026-07-03",
        },
        "Newer body.",
    )

    assert [post.slug for post in list_blog_posts()] == ["newer-post", "older-post"]


def test_publisher_schema_uses_citeguild_logo(blog_posts_dir):
    assert publisher_schema()["logo"] == {
        "@type": "ImageObject",
        "url": "https://canonical.example/static/images/citeguild-logo.svg",
    }


def test_blog_post_absolute_url_uses_django_method_convention(blog_posts_dir):
    write_post(
        blog_posts_dir,
        "method-post",
        {
            "title": "Method post",
            "description": "Method description.",
            "published_at": "2026-07-03",
        },
        "Method body.",
    )

    post = get_blog_post("method-post")

    assert post.get_absolute_url() == "/blog/method-post"


def test_blog_index_skips_invalid_markdown_files(client, blog_posts_dir, caplog):
    write_post(
        blog_posts_dir,
        "valid-post",
        {
            "title": "Valid post",
            "description": "Valid description.",
            "published_at": "2026-07-03",
        },
        "Valid body.",
    )
    (blog_posts_dir / "invalid-post.md").write_text(
        "---\ntitle: Missing description\npublished_at: 2026-07-03\n---\n\nInvalid body.\n",
        encoding="utf-8",
    )

    with caplog.at_level("WARNING", logger="apps.pages.services"):
        response = client.get(reverse("blog_posts"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Valid post" in content
    assert "Invalid body" not in content
    record = next(record for record in caplog.records if record.name == "apps.pages.services")
    assert record.getMessage() == "blog.post.load.completed"
    assert getattr(record, "event.name") == "blog.post.load.completed"
    assert record.post_slug == "invalid-post"
    assert record.outcome == "failure"
    assert getattr(record, "error.type") == "BlogPostValidationError"


def test_blog_post_404s_when_markdown_file_is_missing(client, blog_posts_dir):
    response = client.get(reverse("blog_post", kwargs={"slug": "missing-post"}))

    assert response.status_code == 404


def test_blog_post_404s_when_frontmatter_is_invalid(client, blog_posts_dir):
    (blog_posts_dir / "invalid-post.md").write_text(
        "---\n"
        "title: Invalid post\n"
        "description: Invalid description.\n"
        "published_at: not-a-date\n"
        "---\n\n"
        "Body.\n",
        encoding="utf-8",
    )

    response = client.get(reverse("blog_post", kwargs={"slug": "invalid-post"}))

    assert response.status_code == 404


def test_blog_frontmatter_check_reports_missing_seo_fields(blog_posts_dir):
    (blog_posts_dir / "missing-description.md").write_text(
        "---\ntitle: Missing description\npublished_at: 2026-07-03\n---\n\nBody.\n",
        encoding="utf-8",
    )

    errors = [error for error in run_checks() if error.id == "blog.E001"]

    assert len(errors) == 1
    assert "missing required frontmatter: description" in errors[0].msg


def test_blog_sitemap_uses_markdown_posts(blog_posts_dir):
    write_post(
        blog_posts_dir,
        "sitemap-post",
        {
            "title": "Sitemap post",
            "description": "Sitemap description.",
            "published_at": "2026-07-03",
            "updated_at": "2026-07-04",
        },
        "Sitemap body.",
    )

    sitemap = BlogSitemap()
    post = sitemap.items()[0]

    assert sitemap.location(post) == "/blog/sitemap-post"
    assert sitemap.lastmod(post).isoformat() == "2026-07-04T00:00:00+00:00"


def test_static_sitemap_excludes_noindex_technology_stack():
    sitemap = StaticViewSitemap()

    assert "uses" not in sitemap.items()
    assert "saas_link_building" in sitemap.items()


def test_blog_sitemap_uses_site_url_and_last_modified_header(rf, blog_posts_dir):
    write_post(
        blog_posts_dir,
        "sitemap-post",
        {
            "title": "Sitemap post",
            "description": "Sitemap description.",
            "published_at": "2026-07-03",
            "updated_at": "2026-07-04",
        },
        "Sitemap body.",
    )

    request = rf.get("/sitemap.xml")
    request.user = AnonymousUser()

    response = sitemap_view(request, {"blog": sitemaps["blog"]})
    response.render()

    assert response.status_code == 200
    assert response.headers["Last-Modified"]
    assert b"https://canonical.example/blog/sitemap-post" in response.content


def test_blog_post_schema_uses_checked_in_markdown_content(blog_posts_dir):
    write_post(
        blog_posts_dir,
        "schema-post",
        {
            "title": "Schema post",
            "description": "Schema description.",
            "published_at": "2026-07-03",
        },
        "The article body comes from markdown.",
    )

    post = get_blog_post("schema-post")
    schema = json.loads(post_schema_json(post))

    article = schema["@graph"][0]
    breadcrumbs = schema["@graph"][1]

    assert article["headline"] == "Schema post"
    assert article["image"] == "https://canonical.example/static/images/meta/guides.png"
    assert post.image_alt == "CiteGuild. Guides for writing with sources."
    assert article["url"] == "https://canonical.example/blog/schema-post"
    assert article["articleBody"] == "The article body comes from markdown."
    assert breadcrumbs["@type"] == "BreadcrumbList"
    assert breadcrumbs["itemListElement"][-1]["item"] == article["url"]


def test_blog_post_schema_supports_item_lists_and_faqs(blog_posts_dir):
    (blog_posts_dir / "alternatives-post.md").write_text(
        "---\n"
        "title: Alternatives post\n"
        "description: Alternatives description.\n"
        "published_at: 2026-08-05\n"
        "item_list:\n"
        "  - name: First tool\n"
        "    url: https://first.example\n"
        "faqs:\n"
        "  - question: Which tool is first?\n"
        "    answer: First tool is listed first.\n"
        "---\n\n"
        "Article body.\n",
        encoding="utf-8",
    )

    schema = json.loads(post_schema_json(get_blog_post("alternatives-post")))
    types = {item["@type"] for item in schema["@graph"]}
    item_list = next(item for item in schema["@graph"] if item["@type"] == "ItemList")
    faq = next(item for item in schema["@graph"] if item["@type"] == "FAQPage")

    assert types == {"BlogPosting", "BreadcrumbList", "ItemList", "FAQPage"}
    assert item_list["itemListElement"][0]["name"] == "First tool"
    assert faq["mainEntity"][0]["name"] == "Which tool is first?"


@pytest.mark.parametrize("steps", [None, []])
def test_blog_schema_omits_howto_without_steps(blog_posts_dir, steps):
    metadata = {
        "title": "Regular article",
        "description": "An article without a procedure.",
        "published_at": "2026-10-10",
    }
    if steps is not None:
        metadata["howto_steps"] = steps
    write_post(blog_posts_dir, "regular-article", metadata, "Article body.")

    schema = blog_post_schema(get_blog_post("regular-article"))

    assert {item["@type"] for item in schema["@graph"]} == {"BlogPosting", "BreadcrumbList"}


def test_blog_schema_renders_ordered_howto_steps(client, blog_posts_dir):
    write_post(
        blog_posts_dir,
        "source-workflow",
        {
            "title": "Source workflow",
            "description": "Find and verify sources.",
            "published_at": "2026-10-10",
            "howto_steps": [
                {"name": " Find a candidate ", "text": " Open a relevant source. "},
                {"name": "Verify the claim", "text": "Read the supporting passage."},
            ],
        },
        "## Find a candidate\n\nOpen a relevant source.\n\n"
        "## Verify the claim\n\nRead the supporting passage.",
    )

    response = client.get(reverse("blog_post", kwargs={"slug": "source-workflow"}))

    assert response.status_code == 200
    schema = json.loads(response.context["schema_json"])
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "HowTo",
    }
    howto = next(item for item in schema["@graph"] if item["@type"] == "HowTo")
    assert howto == {
        "@type": "HowTo",
        "name": "Source workflow",
        "description": "Find and verify sources.",
        "url": "https://canonical.example/blog/source-workflow",
        "step": [
            {
                "@type": "HowToStep",
                "position": 1,
                "name": "Find a candidate",
                "text": "Open a relevant source.",
            },
            {
                "@type": "HowToStep",
                "position": 2,
                "name": "Verify the claim",
                "text": "Read the supporting passage.",
            },
        ],
    }


@pytest.mark.parametrize(
    "steps",
    ["not a list", ["not a mapping"], [{"name": "Missing text"}], [{"name": " ", "text": "x"}]],
)
def test_blog_rejects_invalid_howto_steps(blog_posts_dir, steps):
    path = write_post(
        blog_posts_dir,
        "invalid-howto",
        {
            "title": "Invalid how-to",
            "description": "Invalid step metadata.",
            "published_at": "2026-10-10",
            "howto_steps": steps,
        },
        "Article body.",
    )

    with pytest.raises(BlogPostValidationError, match="howto_steps"):
        load_blog_post(path, content_dir=blog_posts_dir)


@pytest.mark.parametrize("site_url", ["https://citeguild.com", "https://canonical.example"])
def test_checked_in_haro_alternatives_article_meets_content_contract(settings, client, site_url):
    settings.SITE_URL = site_url
    path = Path(__file__).parent / "posts" / "haro-alternatives.md"
    post = load_blog_post(path, content_dir=path.parent)
    schema = blog_post_schema(post)

    assert post.title == "7 Best HARO Alternatives for 2026"
    assert len(post.description) <= 155
    assert len(post.content.split()) >= 1500
    assert post.content.count("](/") >= 3
    assert "citeguild.lvtd.dev" not in post.html
    assert "citeguild.dev" not in post.html
    expected_url = f"{site_url}/blog/haro-alternatives"
    assert post.canonical_url == expected_url
    article = next(item for item in schema["@graph"] if item["@type"] == "BlogPosting")
    assert article["url"] == expected_url
    assert article["mainEntityOfPage"]["@id"] == expected_url
    assert article["datePublished"].startswith("2026-08-05")
    assert article["dateModified"].startswith("2026-11-18")
    settings.BLOG_POSTS_DIR = path.parent
    response = client.get(reverse("blog_post", kwargs={"slug": post.slug}))
    assert response.status_code == 200
    rendered = response.content.decode()
    assert f'<link rel="canonical" href="{expected_url}"' in rendered
    assert f'property="og:url" content="{expected_url}"' in rendered
    assert "citeguild.lvtd.dev" not in rendered
    assert "citeguild.dev" not in rendered
    assert 'class="blog-table-scroll app-focus"' in rendered
    assert 'aria-label="Article table 1, scroll to see all columns"' in rendered
    assert 'role="region" tabindex="0"' in rendered
    assert '<th scope="col">Main limitation</th>' in rendered
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "ItemList",
        "FAQPage",
    }


@pytest.mark.parametrize("site_url", ["https://citeguild.com", "https://canonical.example"])
def test_source_selection_guide_renders_indexable_metadata(settings, client, site_url):
    settings.SITE_URL = site_url
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    post = get_blog_post("find-sources-ai-writing")
    expected_url = f"{site_url}/blog/find-sources-ai-writing"

    assert post.title == "Find Sources for AI Writing"
    assert len(post.description) <= 155
    assert len(post.content.split()) >= 1200
    response = client.get(post.get_absolute_url())

    assert response.status_code == 200
    rendered = response.content.decode()
    assert "<title>Find Sources for AI Writing | CiteGuild Blog</title>" in rendered
    assert f'<meta name="robots" content="{BLOG_DEFAULT_ROBOTS}"' in rendered
    assert f'<link rel="canonical" href="{expected_url}"' in rendered
    assert f'property="og:url" content="{expected_url}"' in rendered
    assert "citeguild.lvtd.dev" not in rendered
    assert "citeguild.dev" not in rendered
    schema = json.loads(response.context["schema_json"])
    article = next(item for item in schema["@graph"] if item["@type"] == "BlogPosting")
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    assert article["headline"] == post.title
    assert article["author"]["@type"] == "Organization"
    assert article["author"]["name"] == "CiteGuild"
    assert article["author"]["url"] == f"{site_url}/"
    assert article["url"] == expected_url
    assert article["mainEntityOfPage"]["@id"] == expected_url
    assert article["datePublished"].startswith("2026-10-10")
    assert article["dateModified"].startswith("2026-12-23")
    assert 'id="choose-search-route"' in rendered
    assert 'class="blog-table-scroll app-focus"' in rendered
    assert '<th scope="col">Where to start</th>' in rendered
    faq = next(item for item in schema["@graph"] if item["@type"] == "FAQPage")
    assert all(question["name"] in post.html for question in faq["mainEntity"])
    download_path = reverse("source_evidence_worksheet")
    assert f'href="{download_path}"' in rendered
    assert "Check whether the sources share one origin" in rendered
    assert "Fictional example, not a CiteGuild result" in rendered
    download = client.get(download_path)
    assert download.status_code == 200
    assert download["X-Robots-Tag"] == "noindex"
    assert download["Content-Disposition"].startswith("attachment;")
    assert "Source relationship" in download.content.decode()
    assert download_path not in client.get("/sitemap.xml").content.decode()
    assert 'content="noindex"' not in rendered
    head = client.head(download_path)
    assert head.status_code == 200
    assert head.content == b""


def test_source_selection_guide_is_discoverable_from_home_blog_and_sitemap(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    guide_path = reverse("blog_post", kwargs={"slug": "find-sources-ai-writing"})

    for route in ("landing", "blog_posts"):
        response = client.get(reverse(route))
        assert response.status_code == 200
        assert f'href="{guide_path}"' in response.content.decode()

    response = client.get("/sitemap.xml")
    assert response.status_code == 200
    assert f"<loc>https://citeguild.com{guide_path}</loc>" in response.content.decode()


def test_mcp_source_servers_comparison_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    path = Path(__file__).parent / "posts" / "mcp-servers-for-finding-sources.md"
    post = load_blog_post(path, content_dir=path.parent)
    schema = blog_post_schema(post)
    expected_url = "https://citeguild.com/blog/mcp-servers-for-finding-sources"

    assert len(post.description) <= 155
    assert len(post.content.split()) >= 1500
    assert post.content.count("](/") >= 3
    assert post.canonical_url == expected_url
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "ItemList",
        "FAQPage",
    }

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    response = client.get(post_path)
    assert response.status_code == 200
    rendered = response.content.decode()
    assert f'<link rel="canonical" href="{expected_url}"' in rendered
    assert 'content="noindex"' not in rendered
    assert '<th scope="col">What it cannot tell you</th>' in rendered

    guide = client.get(reverse("blog_post", kwargs={"slug": "find-sources-ai-writing"}))
    assert f'href="{post_path}"' in guide.content.decode()
    assert f'href="{post_path}"' in client.get(reverse("blog_posts")).content.decode()
    sitemap = client.get("/sitemap.xml").content.decode()
    assert f"<loc>{expected_url}</loc>" in sitemap


def test_claude_code_source_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    path = Path(__file__).parent / "posts" / "claude-code-blog-sources.md"
    post = load_blog_post(path, content_dir=path.parent)
    schema = blog_post_schema(post)
    expected_url = "https://citeguild.com/blog/claude-code-blog-sources"

    assert len(post.description) <= 155
    assert len(post.content.split()) >= 1500
    assert post.content.count("](/") >= 3
    assert post.canonical_url == expected_url
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    # Plugin commands and the plugin-scoped tool name must match the published plugin.
    assert "/plugin marketplace add LVTD-LLC/citeguild-skills" in post.content
    assert "/plugin install citeguild@citeguild-skills" in post.content
    assert "mcp__plugin_citeguild_citeguild__search_member_articles" in post.content
    assert "/citeguild:find-editorial-citations" in post.content
    # Duplicate MCP servers connect once; a manual `claude mcp add` entry wins over the plugin.
    assert "two connections" not in post.content
    assert "connects to a duplicated server only once" in post.content
    assert "once per clone" in post.content
    assert "--scope project" in post.content
    assert "system/init" in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    response = client.get(post_path)
    assert response.status_code == 200
    rendered = response.content.decode()
    assert f'<link rel="canonical" href="{expected_url}"' in rendered
    assert f'<meta name="robots" content="{BLOG_DEFAULT_ROBOTS}"' in rendered
    assert '<th scope="col">Where CiteGuild fits</th>' in rendered
    for anchor_id in ("install-the-plugin", "where-it-fits", "when-to-skip"):
        assert f'id="{anchor_id}"' in rendered

    guide = client.get(reverse("blog_post", kwargs={"slug": "find-sources-ai-writing"}))
    assert f'href="{post_path}#install-the-plugin"' in guide.content.decode()
    assert f'href="{post_path}"' in client.get(reverse("blog_posts")).content.decode()
    sitemap = client.get("/sitemap.xml").content.decode()
    assert f"<loc>{expected_url}</loc>" in sitemap


def test_codex_source_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    path = Path(__file__).parent / "posts" / "codex-writing-sources.md"
    post = load_blog_post(path, content_dir=path.parent)
    schema = blog_post_schema(post)
    expected_url = "https://citeguild.com/blog/codex-writing-sources"

    assert len(post.description) <= 155
    assert len(post.content.split()) >= 1500
    assert post.content.count("](/") >= 3
    assert post.canonical_url == expected_url
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    # Install commands, env var and skill name must match the published Codex plugin.
    assert "codex plugin marketplace add LVTD-LLC/citeguild-skills" in post.content
    assert "codex plugin add citeguild@citeguild-skills" in post.content
    assert "CITEGUILD_API_KEY" in post.content
    assert "~/.codex/.env" in post.content
    assert "$citeguild:find-editorial-citations" in post.content
    # The key never belongs in TOML config or a URL.
    assert "keep the key out of `config.toml`" in post.content
    # Fact-check corrections: match the API's behavior and OpenAI's documented wording.
    assert "does not accept keys in query strings" in post.content
    assert "rejects keys in query strings" not in post.content
    assert "loads `~/.codex/.env` at startup" not in post.content
    assert "once per machine" not in post.content
    faq = next(item for item in schema["@graph"] if item["@type"] == "FAQPage")
    exec_answer = next(
        question["acceptedAnswer"]["text"]
        for question in faq["mainEntity"]
        if question["name"].startswith("Can codex exec")
    )
    assert "Run the command once by hand first" in exec_answer
    # The hosted MCP tools declare readOnlyHint; the guide describes that, not a manual allow step.
    read_only_claim = (
        "marks both of its tools, `get_user_info` and `search_member_articles`, as read-only"
    )
    assert read_only_claim in post.content
    assert "CiteGuild marks its tools as read-only" in exec_answer
    assert "so allow search_member_articles deliberately" not in exec_answer

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    response = client.get(post_path)
    assert response.status_code == 200
    rendered = response.content.decode()
    assert f'<link rel="canonical" href="{expected_url}"' in rendered
    assert f'<meta name="robots" content="{BLOG_DEFAULT_ROBOTS}"' in rendered
    assert '<th scope="col">Tool in a Codex session</th>' in rendered
    for anchor_id in ("install-the-plugin", "api-key", "codex-exec", "when-to-skip"):
        assert f'id="{anchor_id}"' in rendered

    guide = client.get(reverse("blog_post", kwargs={"slug": "find-sources-ai-writing"}))
    assert f'href="{post_path}#install-the-plugin"' in guide.content.decode()
    claude_guide = client.get(reverse("blog_post", kwargs={"slug": "claude-code-blog-sources"}))
    assert f'href="{post_path}"' in claude_guide.content.decode()
    assert f'href="{post_path}"' in client.get(reverse("blog_posts")).content.decode()
    sitemap = client.get("/sitemap.xml").content.decode()
    assert f"<loc>{expected_url}</loc>" in sitemap


def test_citation_check_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    path = Path(__file__).parent / "posts" / "stop-ai-inventing-citations.md"
    post = load_blog_post(path, content_dir=path.parent)
    schema = blog_post_schema(post)
    expected_url = "https://citeguild.com/blog/stop-ai-inventing-citations"

    assert len(post.description) <= 155
    assert len(post.content.split()) >= 1500
    assert post.content.count("](/") >= 3
    assert post.canonical_url == expected_url
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    # Field names must match the v1 JSON search response.
    assert "jq '[.results[] | {url: .canonical_url, title, found_via: \"citeguild\"}]'" in (
        post.content
    )
    # A check that could not run is never reported as a pass.
    assert "`UNCHECKED` blocks publishing on purpose" in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    response = client.get(post_path)
    assert response.status_code == 200
    rendered = response.content.decode()
    assert f'<link rel="canonical" href="{expected_url}"' in rendered
    assert f'<meta name="robots" content="{BLOG_DEFAULT_ROBOTS}"' in rendered
    for anchor_id in ("three-records", "pre-publish-check", "reading-results", "limits"):
        assert f'id="{anchor_id}"' in rendered

    guide = client.get(reverse("blog_post", kwargs={"slug": "find-sources-ai-writing"}))
    assert f'href="{post_path}#pre-publish-check"' in guide.content.decode()
    assert f'href="{post_path}"' in client.get(reverse("blog_posts")).content.decode()
    sitemap = client.get("/sitemap.xml").content.decode()
    assert f"<loc>{expected_url}</loc>" in sitemap


def test_published_citation_check_script_blocks_invented_and_drifted_citations(tmp_path):
    """Run the exact script printed in the guide against local pages."""
    import gzip
    import re
    import subprocess
    import sys
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    post = (Path(__file__).parent / "posts" / "stop-ai-inventing-citations.md").read_text()
    script = re.search(r"```python\n(.*?)```", post, re.S).group(1)
    (tmp_path / "check_citations.py").write_text(script)

    pages = {
        "/guide": (
            "text/html; charset=utf-8",
            "<html><head><script>var x = 'only inside a script';</script></head><body>"
            "<p>Python 3.12 brings an  estimated 5% overall\n performance improvement.</p>"
            "<p>We stopped losing retries &mdash; after the \u201cmigration\u201d.</p>"
            "</body></html>",
            False,
        ),
        "/zipped": (
            "text/html",
            "<html><body><article>Teams that write the claim first search less."
            "</article></body></html>",
            True,
        ),
        "/report.pdf": ("application/pdf", "%PDF-1.4", False),
        # Only these exact addresses exist, as on servers that need the last slash.
        "/docs/": ("text/html", "<p>The limit is 40 requests.</p>", False),
        "/caf%C3%A9?q=%C3%BC": ("text/html", "<p>The bar opened in 1911.</p>", False),
    }

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in pages:
                self.send_error(404)
                return
            content_type, body, compressed = pages[self.path]
            data = gzip.compress(body.encode()) if compressed else body.encode()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            if compressed:
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def run(draft, sources, evidence):
        (tmp_path / "draft.md").write_text(draft)
        (tmp_path / "sources.json").write_text(json.dumps(sources))
        (tmp_path / "evidence.json").write_text(json.dumps(evidence))
        return subprocess.run(
            [sys.executable, "-I", "check_citations.py"]
            + ["draft.md", "sources.json", "evidence.json"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=60,
        )

    try:
        sources = [{"url": f"{base}{p}"} for p in ("/guide", "/zipped", "/missing", "/report.pdf")]
        good_rows = [
            {
                "claim": "Python 3.12 is about 5% faster",
                "url": f"{base}/guide",
                "passage": "Python 3.12 brings an estimated 5% overall performance improvement",
            },
            {
                "claim": "Moving the queue stopped lost retries",
                "url": f"{base}/guide/",
                "passage": 'stopped losing retries - after the "migration"',
            },
            {
                "claim": "Writing the claim first saves searching",
                "url": f"{base}/zipped",
                "passage": "Teams that write the claim first search less.",
            },
        ]
        passing = run(
            f"[5% faster]({base}/guide#perf) and <{base}/zipped> and "
            f'<a href="{base}/guide">html</a>',
            sources,
            good_rows,
        )
        assert passing.returncode == 0, passing.stdout + passing.stderr
        assert passing.stdout.count("OK ") == 3

        # Pages are opened at the address in the draft, not at the one used to compare.
        exact = run(
            f"[limit]({base}/docs/#limits) and [bar]({base}/caf\u00e9?q=\u00fc)",
            [{"url": f"{base}/docs"}, {"url": f"{base}/caf\u00e9?q=\u00fc"}],
            [
                {"claim": "Limit", "url": f"{base}/docs", "passage": "The limit is 40 requests."},
                {
                    "claim": "Opened in 1911",
                    "url": f"{base}/caf\u00e9?q=\u00fc",
                    "passage": "The bar opened in 1911.",
                },
            ],
        )
        assert exact.returncode == 0, exact.stdout + exact.stderr
        assert exact.stdout.count("OK ") == 2

        # A form of the address that does not load fails, even after one that does.
        row = {"claim": "Limit", "url": f"{base}/docs", "passage": "The limit is 40 requests."}
        for links in (f"<{base}/docs/> <{base}/docs>", f"<{base}/docs> <{base}/docs/>"):
            both = run(links, [{"url": f"{base}/docs/"}], [row])
            assert both.returncode == 1
            assert "HTTP 404" in both.stdout

        failing = run(
            "\n".join(
                [
                    f"[25% faster]({base}/guide)",
                    "[a study](https://example.org/invented-study)",
                    f"[gone]({base}/missing)",
                    f"[pdf]({base}/report.pdf)",
                ]
            ),
            sources,
            [
                {
                    "claim": "Python 3.12 is 25% faster",
                    "url": f"{base}/guide",
                    "passage": "Python 3.12 brings an estimated 5% overall performance improvement",
                },
                {"claim": "hidden", "url": f"{base}/guide", "passage": "only inside a script"},
                {"claim": "gone", "url": f"{base}/missing", "passage": "x"},
                {"claim": "pdf", "url": f"{base}/report.pdf", "passage": "x"},
            ],
        )
    finally:
        server.shutdown()

    out = failing.stdout
    assert failing.returncode == 1
    assert "claim numbers ['25%'] not in passage" in out
    assert "passage not on page for: hidden" in out
    assert "https://example.org/invented-study: cited but never retrieved in this run" in out
    assert f"FAIL {base}/missing: HTTP 404" in out
    assert f"UNCHECKED {base}/report.pdf: not an HTML page" in out
    assert "OK " not in out


def _citation_check_scope():
    post = (Path(__file__).parent / "posts" / "stop-ai-inventing-citations.md").read_text()
    scope = {"__name__": "check_citations"}
    exec(re.search(r"```python\n(.*?)```", post, re.S).group(1), scope)  # noqa: S102
    return scope


def _published_matchers():
    """Both guides print the same matching code, so a row gets the same answer from each."""

    def on_page(scope, markup, passage):
        page = scope["PageText"]()
        page.feed(markup)
        page.close()
        return scope["contains"](scope["plain"]("".join(page.pieces)), passage)

    return [
        lambda markup, passage, scope=scope: on_page(scope, markup, passage)
        for scope in (_citation_check_scope(), _archive_check_scope())
    ]


@pytest.mark.parametrize(
    ("passage", "page"),
    [
        ("It costs $29 a month", "It costs €29 a month"),
        ("It costs **$29** a month", "It costs €29 a month"),
        ("Revenue moved by -5% last year", "Revenue moved by +5% last year"),
        ("Run it when `status != 200`", "Run it when status = 200"),
        ("Bindings for C++ are included", "Bindings for C# are included"),
        ("The plan costs $5.", "The plan costs $5.99"),
        ("[Supported](https://source.example/) on Windows", "Unsupported on Windows"),
        # The passage stops at the number, and the page goes on with its currency.
        ("It costs 29", "It costs 29 € a month"),
        ("29 a month", "Only € 29 a month"),
        ("29 a month", "Only ¥29 a month"),
        ("29 a month", "Only €\n  29 a month"),
        ("29M last year", "It made €29M last year"),
        ("29M last year", "It made 3.29M last year"),
        ("Revenue was 1.5M", "Revenue was 1.5M € in May"),
        ("Up to 5", "Up to 5-10 users"),
        ("-   5% on last year", "5% on last year"),
        ("5 degrees colder", "Now -5 degrees colder"),
        ("Up to 1 5 users", "Up to 15 users"),
        ("2 ** 3 is 8", "23 is 8"),
        ("- 5% on last year", "5% on last year"),
        ("~~Free~~ for teams", "Free for teams"),
    ],
)
def test_published_scripts_keep_symbols_that_change_a_fact(passage, page):
    for on_page in _published_matchers():
        assert not on_page(f"<p>{html.escape(page)}</p>", passage)


@pytest.mark.parametrize(
    ("passage", "markup"),
    [
        (
            "Set `max_uses` in [the API](https://source.example/a_(b)) first",
            "Set <code>max_uses</code> in <a href='/a'>the API</a> first",
        ),
        ("***Both*** plans cost *$29* a month", "<b><i>Both</i></b> plans cost <i>$29</i> a month"),
        ("**Note:** keep a_b_c as it is", "<b>Note:</b> keep a_b_c as it is"),
        ("Price.** It costs $29 a month", "<b>Price.</b> It costs $29 a month"),
        ("- The plan is [free][1] for teams", "The plan is <a href='/f'>free</a> for teams"),
        ("### 2. Save the page first", "Save the page first"),
        ("![Chart](https://source.example/a.png) Sales grew", "<img alt='Chart'>Sales grew"),
        ("See <https://source.example/a> for more", "See https://source.example/a for more"),
        ("> 5 users need a plan", "&gt; 5 users need a plan"),
        ("In 2024", "In 2024 €5 was paid"),
        ("5 \\* 3 is 15", "5 * 3 is 15"),
    ],
)
def test_published_scripts_accept_passages_copied_as_markdown(passage, markup):
    for on_page in _published_matchers():
        assert on_page(f"<p>{markup}</p>", passage)


@pytest.mark.parametrize("passage", ["", " ", "***", "`_`"])
def test_published_scripts_never_match_a_passage_without_words(passage):
    for on_page in _published_matchers():
        assert not on_page("<p>Any *** text _ here</p>", passage)


@pytest.mark.parametrize(
    ("claim", "passage", "missing"),
    [
        ("It costs $29", "Only €29 a month", ["$29"]),
        ("It costs $29", "Nur 29 € im Monat", ["$29"]),
        ("It costs €29", "Nur 29 € im Monat", []),
        ("It costs $29", "It costs ¥29, ₹29 or ₩29", ["$29"]),
        ("It costs $29", "Only €\n\n29 a month", ["$29"]),
        ("It costs $29", "It costs 29 dollars", []),
        ("It holds 1,500 rows", "Up to 1500 rows", []),
        ("It takes 15 seconds", "It takes 1,5 seconds", ["15"]),
        ("It grew by 5%", "It grew by 5", ["5%"]),
        ("Either £5 or $6", "Either £6 or $5", ["£5", "$6"]),
    ],
)
def test_published_citation_check_script_compares_numbers(claim, passage, missing):
    assert _citation_check_scope()["missing_numbers"](claim, passage) == missing


@pytest.mark.parametrize(
    ("draft", "status", "output"),
    [
        ("[a][1]\n\n[1]: https://source.example/Limit_(rate)", 0, "OK "),
        ("[a](https://source.example/Limit_(rate)#top)", 0, "OK "),
        ("> [a][1]\n>\n> [1]: <https://source.example/invented>", 1, "never retrieved"),
        ("- [a][1]\n\n    [1]: https://source.example/invented", 1, "never retrieved"),
        ("[a](HTTPS://source.example/invented)", 1, "never retrieved"),
        ("<a HREF = https://source.example/invented>a</a>", 1, "never retrieved"),
        ("<a href='https://source.example/invented'>a</a>", 1, "never retrieved"),
        # Evidence without a link to check it against is not a pass.
        ("See https://source.example/plain", 1, "NOTE no links found in the draft"),
    ],
)
def test_published_citation_check_script_reads_link_styles(tmp_path, capsys, draft, status, output):
    scope = _citation_check_scope()
    scope["fetch_text"] = lambda url: "the limit is 40 requests."
    url = "https://source.example/Limit_(rate)"
    # A number inside a link address does not support a claim.
    rows = [{"claim": "40 requests", "url": url, "passage": "The limit is 40 [requests](/v9)"}]
    files = {"draft.md": draft, "sources.json": json.dumps([{"url": url}])}
    for name, content in {**files, "evidence.json": json.dumps(rows)}.items():
        (tmp_path / name).write_text(content)
    paths = [str(tmp_path / name) for name in ("draft.md", "sources.json", "evidence.json")]
    assert scope["main"](*paths) == status
    assert output in capsys.readouterr().out

    rows[0]["claim"] = "9 requests"
    (tmp_path / "evidence.json").write_text(json.dumps(rows))
    if output == "OK ":
        assert scope["main"](*paths) == 1


def test_published_citation_check_script_keeps_query_strings():
    norm_url = _citation_check_scope()["norm_url"]
    assert norm_url("https://a.example/p?a=1&region=us&copy=2") == (
        "https://a.example/p?a=1&region=us&copy=2"
    )
    assert norm_url("https://a.example/p?a=1&amp;b=2#top") == "https://a.example/p?a=1&b=2"
    assert norm_url("HTTPS://a.example/P/") == "https://a.example/P"


def test_outbound_link_policy_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    path = Path(__file__).parent / "posts" / "outbound-links-ai-writing.md"
    post = load_blog_post(path, content_dir=path.parent)
    schema = blog_post_schema(post)
    expected_url = "https://citeguild.com/blog/outbound-links-ai-writing"

    assert len(post.description) <= 155
    assert len(post.content.split()) >= 1500
    assert post.content.count("](/") >= 3
    assert post.canonical_url == expected_url
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    # Quotes must match Google's link documentation checked on 2026-12-15.
    assert '"no magical ideal number of links a given page should contain."' in post.content
    assert '"only when you don\'t trust the source, and not for every external link."' in (
        post.content
    )
    # The published script's tracking list must cover the parameters CiteGuild strips.
    from apps.core.projects import OUTBOUND_TRACKING_QUERY_PARAMETERS

    for key in OUTBOUND_TRACKING_QUERY_PARAMETERS:
        assert key.startswith("utm_") or f'"{key}"' in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    response = client.get(post_path)
    assert response.status_code == 200
    rendered = response.content.decode()
    assert f'<link rel="canonical" href="{expected_url}"' in rendered
    assert f'<meta name="robots" content="{BLOG_DEFAULT_ROBOTS}"' in rendered
    for anchor_id in ("when-to-link", "rel-values", "agent-policy", "link-check"):
        assert f'id="{anchor_id}"' in rendered
    # The whole script must render inside one code block.
    assert "FENCES = (&quot;`&quot; * 3" in rendered or 'FENCES = ("`" * 3' in rendered

    guide = client.get(reverse("blog_post", kwargs={"slug": "find-sources-ai-writing"}))
    assert f'href="{post_path}#agent-policy"' in guide.content.decode()
    checker = client.get(reverse("blog_post", kwargs={"slug": "stop-ai-inventing-citations"}))
    assert f'href="{post_path}#link-check"' in checker.content.decode()
    assert f'href="{post_path}"' in client.get(reverse("blog_posts")).content.decode()
    sitemap = client.get("/sitemap.xml").content.decode()
    assert f"<loc>{expected_url}</loc>" in sitemap


def test_published_link_check_script_flags_weak_links(tmp_path):
    """Run the exact script printed in the guide against sample drafts."""
    import re
    import subprocess
    import sys

    path = Path(__file__).parent / "posts" / "outbound-links-ai-writing.md"
    post = path.read_text()
    script = re.search(r"```python\n(.*?)```", post, re.S).group(1)
    (tmp_path / "check_links.py").write_text(script)

    def run(draft, *extra):
        (tmp_path / "draft.md").write_text(draft)
        return subprocess.run(
            [sys.executable, "-I", "check_links.py", "draft.md", *extra],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=60,
        )

    fence = "`" * 3
    failing = run(
        "\n".join(
            [
                "For more, [click here](https://example.com/guide).",
                "See <https://example.org/report>.",
                "We use [Acme](https://acme.example/) for this.",
                "Acme [pricing page](https://acme.example/pricing?utm_source=x&gclid=1).",
                "[first source](https://a.example/1) [second source](https://a.example/2)",
                "[](https://empty.example/x)",
                '<a href="https://b.example/report">read more</a>',
                "[Old benchmark results](http://old.example/bench) and "
                "[old benchmark again](http://old.example/bench#table).",
                "Named in a list: [Acme](https://acme.example/) <!-- link-ok -->",
                "Inline `[click here](https://ignored.example/x)` is code.",
                fence,
                "[here](https://ignored.example/y)",
                fence,
                "![chart](https://img.example/a.png)",
                "[home](https://www.oursite.example/) and [our guide](/blog/x).",
            ]
        ),
        "--site",
        "oursite.example",
    )
    out = failing.stdout
    assert failing.returncode == 1, out + failing.stderr
    assert "https://example.com/guide: generic link text 'click here'" in out
    assert "https://example.org/report: the URL is the link text" in out
    assert "line 3: https://acme.example/: links a homepage" in out
    assert "remove tracking parameters" in out
    assert "line 5: https://a.example/2: chained to the previous link" in out
    assert "https://b.example/report: generic link text 'read more'" in out
    assert "https://empty.example/x: empty link text" in out
    assert "NOTE line 8: http://old.example/bench: plain http" in out
    assert "http://old.example/bench: linked 2 times" in out
    assert "ignored.example" not in out
    assert "img.example" not in out
    assert "oursite.example" not in out
    assert "line 9" not in out
    assert "The count is not a target." in out

    passing = run(
        "Google's [anchor text guidance](https://developers.google.com/search/docs/"
        "crawling-indexing/links-crawlable#write-good-anchor-text) asks for descriptive links.",
    )
    assert passing.returncode == 0, passing.stdout + passing.stderr
    assert "To fix: 0." in passing.stdout

    # The guide follows its own policy.
    (tmp_path / "guide.md").write_text(post)
    own = subprocess.run(
        [sys.executable, "-I", "check_links.py", "guide.md", "--site", "citeguild.com"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert own.returncode == 0, own.stdout


def test_domain_filter_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    path = Path(__file__).parent / "posts" / "restrict-ai-agent-web-search-domains.md"
    post = load_blog_post(path, content_dir=path.parent)
    schema = blog_post_schema(post)
    expected_url = "https://citeguild.com/blog/restrict-ai-agent-web-search-domains"

    assert len(post.description) <= 155
    assert len(post.content.split()) >= 1500
    assert post.content.count("](/") >= 3
    assert post.canonical_url == expected_url
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    # Quotes must match the provider references checked on 2026-12-19.
    assert '"never matches a web fetch URL,"' in post.content
    assert (
        '"also searches the rest of the web, so results outside `include_domains` '
        'can still surface."' in post.content
    )
    # The CiteGuild section must match the search contract it describes.
    from apps.search.service import MAX_EXCLUDED_DOMAINS

    assert MAX_EXCLUDED_DOMAINS == 20
    assert "up to 20 exact domains to exclude" in post.content
    assert "It has no allow list." in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    response = client.get(post_path)
    assert response.status_code == 200
    rendered = response.content.decode()
    assert f'<link rel="canonical" href="{expected_url}"' in rendered
    assert f'<meta name="robots" content="{BLOG_DEFAULT_ROBOTS}"' in rendered
    for anchor_id in ("filters-compared", "claude", "openai", "policy-check", "check-draft"):
        assert f'id="{anchor_id}"' in rendered
    assert 'class="blog-table-scroll app-focus"' in rendered

    guide = client.get(reverse("blog_post", kwargs={"slug": "find-sources-ai-writing"}))
    assert f'href="{post_path}#filters-compared"' in guide.content.decode()
    servers = client.get(reverse("blog_post", kwargs={"slug": "mcp-servers-for-finding-sources"}))
    assert f'href="{post_path}#filters-compared"' in servers.content.decode()
    assert f'href="{post_path}"' in client.get(reverse("blog_posts")).content.decode()
    sitemap = client.get("/sitemap.xml").content.decode()
    assert f"<loc>{expected_url}</loc>" in sitemap


def test_openclaw_source_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    path = Path(__file__).parent / "posts" / "openclaw-writing-sources.md"
    post = load_blog_post(path, content_dir=path.parent)
    schema = blog_post_schema(post)
    expected_url = "https://citeguild.com/blog/openclaw-writing-sources"

    assert len(post.description) <= 155
    assert len(post.content.split()) >= 1500
    assert post.content.count("](/") >= 3
    assert post.canonical_url == expected_url
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    # The config block must match the hosted server and keep the key out of config.
    config_blocks = [
        json.loads(block)
        for block in re.findall(r"```json\n(.*?)\n```", post.content, flags=re.S)
        if '"mcp"' in block
    ]
    assert len(config_blocks) == 1
    server = config_blocks[0]["mcp"]["servers"]["citeguild"]
    assert server["url"] == "https://citeguild.com/mcp/"
    assert server["transport"] == "streamable-http"
    assert server["headers"] == {"Authorization": "Bearer ${CITEGUILD_API_KEY}"}
    assert "~/.openclaw/.env" in post.content
    assert "does not accept keys in query strings" in post.content
    # The tool filter and probe output must name the writing tools the MCP server registers.
    server_source = (Path(__file__).parents[1] / "mcp_server" / "server.py").read_text()
    registered = set(re.findall(r'@mcp\.tool\(\s*name="([a-z_]+)"', server_source))
    writing_tools = {"get_user_info", "search_member_articles"}
    assert writing_tools <= registered
    assert set(server["toolFilter"]["include"]) == writing_tools
    for tool in writing_tools:
        assert f'"citeguild__{tool}"' in post.content
    # Untested routes stay labeled as untested.
    assert "we tested the API-key route on OpenClaw, not OAuth" in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    response = client.get(post_path)
    assert response.status_code == 200
    rendered = response.content.decode()
    assert f'<link rel="canonical" href="{expected_url}"' in rendered
    assert f'<meta name="robots" content="{BLOG_DEFAULT_ROBOTS}"' in rendered
    for anchor_id in ("store-the-key", "add-the-server", "check-the-connection", "scheduled-jobs"):
        assert f'id="{anchor_id}"' in rendered
    assert 'class="blog-table-scroll app-focus"' in rendered

    guide = client.get(reverse("blog_post", kwargs={"slug": "find-sources-ai-writing"}))
    assert f'href="{post_path}#add-the-server"' in guide.content.decode()
    for sibling in ("codex-writing-sources", "claude-code-blog-sources"):
        page = client.get(reverse("blog_post", kwargs={"slug": sibling}))
        assert f'href="{post_path}"' in page.content.decode()
    assert f'href="{post_path}"' in client.get(reverse("blog_posts")).content.decode()
    sitemap = client.get("/sitemap.xml").content.decode()
    assert f"<loc>{expected_url}</loc>" in sitemap


def test_hermes_source_guide_meets_content_contract(settings, client):
    import yaml

    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    path = Path(__file__).parent / "posts" / "hermes-agent-writing-sources.md"
    post = load_blog_post(path, content_dir=path.parent)
    schema = blog_post_schema(post)
    expected_url = "https://citeguild.com/blog/hermes-agent-writing-sources"

    assert len(post.description) <= 155
    assert len(post.content.split()) >= 1500
    assert post.content.count("](/") >= 3
    assert post.canonical_url == expected_url
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    # The config block must match the hosted server and keep the key out of config.
    config_blocks = [
        yaml.safe_load(block)
        for block in re.findall(r"```yaml\n(.*?)\n?```", post.content, flags=re.S)
        if "mcp_servers" in block
    ]
    assert len(config_blocks) == 1
    server = config_blocks[0]["mcp_servers"]["citeguild"]
    assert server["url"] == "https://citeguild.com/mcp/"
    assert server["headers"] == {"Authorization": "Bearer ${CITEGUILD_API_KEY}"}
    assert server["tools"]["resources"] is False
    assert server["tools"]["prompts"] is False
    assert "~/.hermes/.env" in post.content
    assert "does not accept keys in query strings" in post.content
    # The tool filter and session tool names must cover the writing tools the server registers.
    server_source = (Path(__file__).parents[1] / "mcp_server" / "server.py").read_text()
    registered = set(re.findall(r'@mcp\.tool\(\s*name="([a-z_]+)"', server_source))
    writing_tools = {"get_user_info", "search_member_articles"}
    assert writing_tools <= registered
    assert set(server["tools"]["include"]) == writing_tools
    for tool in writing_tools:
        assert f"mcp__citeguild__{tool}" in post.content
    # Untested routes stay labeled as untested.
    assert "We tested the API-key route on Hermes, not OAuth" in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    response = client.get(post_path)
    assert response.status_code == 200
    rendered = response.content.decode()
    assert f'<link rel="canonical" href="{expected_url}"' in rendered
    assert f'<meta name="robots" content="{BLOG_DEFAULT_ROBOTS}"' in rendered
    for anchor_id in (
        "store-the-key",
        "add-the-server",
        "check-the-connection",
        "source-rule",
        "scheduled-jobs",
    ):
        assert f'id="{anchor_id}"' in rendered
    assert 'class="blog-table-scroll app-focus"' in rendered

    guide = client.get(reverse("blog_post", kwargs={"slug": "find-sources-ai-writing"}))
    assert f'href="{post_path}#add-the-server"' in guide.content.decode()
    siblings = ("openclaw-writing-sources", "codex-writing-sources", "claude-code-blog-sources")
    for sibling in siblings:
        page = client.get(reverse("blog_post", kwargs={"slug": sibling}))
        assert f'href="{post_path}"' in page.content.decode()
    assert f'href="{post_path}"' in client.get(reverse("blog_posts")).content.decode()
    sitemap = client.get("/sitemap.xml").content.decode()
    assert f"<loc>{expected_url}</loc>" in sitemap


def test_published_source_policy_script_checks_drafts_and_emits_filters(tmp_path):
    """Run the exact script printed in the guide."""
    import subprocess
    import sys

    path = Path(__file__).parent / "posts" / "restrict-ai-agent-web-search-domains.md"
    post = path.read_text()
    script = re.search(r"```python\n(.*?)```", post, re.S).group(1)
    (tmp_path / "check_source_policy.py").write_text(script)
    policy = re.search(r"```json\n(\{\n  \"allow\".*?)```", post, re.S).group(1)
    (tmp_path / "policy.json").write_text(policy)

    def run(*args):
        return subprocess.run(
            [sys.executable, "-I", "check_source_policy.py", *args],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=60,
        )

    fence = "`" * 3
    (tmp_path / "draft.md").write_text(
        "\n".join(
            [
                "[What's new](https://docs.python.org/3/whatsnew/3.12.html) and "
                "[a paper](https://www.nature.com/articles/abc).",
                "[News](https://www.nature.com/news/xyz) and [post](https://medium.com/@a/b).",
                "[Look-alike](https://xn--pthon-8ya.org/docs) <https://www.who.int/news>",
                '<a href="https://competitor.example/pricing">pricing</a>',
                "[boundary](https://nature.com/articlesextra/1)",
                "`[code](https://ignored.example/x)` ![chart](https://img.example/a.png)",
                "[our guide](/blog/x)",
                fence,
                "[fenced](https://ignored.example/y)",
                fence,
            ]
        )
    )
    (tmp_path / "sources.json").write_text(
        json.dumps([{"url": "https://peps.python.org/pep-0709/"}, {"url": "https://x.example/"}])
    )
    checked = run("policy.json", "draft.md", "sources.json")
    out = checked.stdout
    assert checked.returncode == 1, out + checked.stderr
    assert "FAIL draft.md line 2: https://www.nature.com/news/xyz: outside the allowlist" in out
    assert "FAIL draft.md line 2: https://medium.com/@a/b: blocked by 'medium.com'" in out
    assert (
        "FAIL draft.md line 3: https://xn--pthon-8ya.org/docs: non-ASCII or punycode "
        "hostname; check it is not a look-alike domain"
    ) in out
    assert "https://competitor.example/pricing: blocked by 'competitor.example'" in out
    assert "https://nature.com/articlesextra/1: outside the allowlist" in out
    assert "FAIL sources.json: https://x.example/: outside the allowlist" in out
    assert "docs.python.org" not in out
    assert "who.int" not in out
    assert "peps.python.org" not in out
    assert "ignored.example" not in out
    assert "img.example" not in out
    assert "Checked 10 links against 4 allow and 2 block entries. Outside policy: 6." in out

    (tmp_path / "ok.md").write_text("[PEP 709](https://peps.python.org/pep-0709/)")
    passing = run("policy.json", "ok.md")
    assert passing.returncode == 0, passing.stdout

    # The Claude output printed in the guide is what the script emits.
    claude = run("policy.json", "--emit", "claude")
    assert claude.returncode == 0
    printed = re.search(r"```text\n(WARNING: Claude.*?)```", post, re.S).group(1)
    assert printed == claude.stderr + claude.stdout

    def emitted(api):
        result = run("policy.json", "--emit", api)
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout), result.stderr

    openai, warnings = emitted("openai")
    assert openai == {
        "type": "web_search",
        "filters": {
            "allowed_domains": ["docs.python.org", "peps.python.org", "nature.com", "who.int"],
            "blocked_domains": ["medium.com", "competitor.example"],
        },
    }
    assert "'nature.com/articles' widened to 'nature.com'" in warnings
    perplexity, _ = emitted("perplexity")
    assert perplexity["search_domain_filter"][-2:] == ["-medium.com", "-competitor.example"]
    tavily, _ = emitted("tavily")
    assert tavily["exclude_domains"] == ["medium.com", "competitor.example"]
    exa, _ = emitted("exa")
    assert "*.who.int" in exa["includeDomains"]
    assert "nature.com/articles" in exa["includeDomains"]
    assert "*.nature.com/articles" not in exa["includeDomains"]
    citeguild, warnings = emitted("citeguild")
    assert citeguild == {
        "excluded_domains": [
            "medium.com",
            "www.medium.com",
            "competitor.example",
            "www.competitor.example",
        ]
    }
    assert "no allowlist" in warnings

    (tmp_path / "wild.json").write_text('{"allow": ["*.example.com"]}')
    assert run("wild.json", "draft.md").returncode == 1
    big = {"block": [f"site{i}.example" for i in range(11)]}
    (tmp_path / "big.json").write_text(json.dumps(big))
    over = run("big.json", "--emit", "citeguild")
    assert over.returncode == 1
    assert over.stdout == ""
    assert "excluded_domains has 22 entries; the documented maximum is 20." in over.stderr
    (tmp_path / "ten.json").write_text(json.dumps({"block": big["block"][:10]}))
    assert run("ten.json", "--emit", "citeguild").returncode == 0
    assert run("policy.json", "--emit", "bing").returncode == 1
    # A misplaced or unknown flag is a usage error, never a silent check run.
    for args in (
        ("policy.json", "draft.md", "--emit", "claude"),
        ("policy.json", "--emit=claude"),
        ("policy.json", "ok.md", "--strict"),
        ("policy.json", "--emit"),
    ):
        misused = run(*args)
        assert misused.returncode == 1, args
        assert "Usage:" in misused.stderr, args
        assert "Checked" not in misused.stdout, args


def post_schema_json(post):
    from apps.pages.services import blog_post_schema, json_ld

    return json_ld(blog_post_schema(post))


def test_page_date_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    post = get_blog_post("find-web-page-publication-date")
    schema = blog_post_schema(post)
    expected_url = "https://citeguild.com/blog/find-web-page-publication-date"

    assert len(post.description) <= 155
    assert len(post.content.split()) >= 1500
    assert post.canonical_url == expected_url
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    # Visible answers and FAQ markup must say the same thing.
    visible = post.content.replace("`", "")
    for question, answer in post.faqs:
        assert f"### {question}\n\n{answer}" in visible

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    response = client.get(post_path)
    assert response.status_code == 200
    rendered = response.content.decode()
    assert f'<link rel="canonical" href="{expected_url}"' in rendered
    assert f'<meta name="robots" content="{BLOG_DEFAULT_ROBOTS}"' in rendered
    linked = re.findall(r"\]\(#([a-z-]+)\)", post.content)
    assert len(linked) == 9
    for anchor_id in linked:
        assert f'id="{anchor_id}"' in rendered

    guide = client.get(reverse("blog_post", kwargs={"slug": "find-sources-ai-writing"}))
    assert f'href="{post_path}#script"' in guide.content.decode()
    checker = client.get(reverse("blog_post", kwargs={"slug": "stop-ai-inventing-citations"}))
    assert f'href="{post_path}#where-dates-live"' in checker.content.decode()
    assert f'href="{post_path}"' in client.get(reverse("blog_posts")).content.decode()
    assert f"<loc>{expected_url}</loc>" in client.get("/sitemap.xml").content.decode()


def _page_dates_module():
    """Load the exact script printed in the guide."""
    import types

    post = (Path(__file__).parent / "posts" / "find-web-page-publication-date.md").read_text()
    script = re.search(r"```python\n(.*?)```", post, re.S).group(1)
    module = types.ModuleType("page_dates")
    exec(compile(script, "page_dates.py", "exec"), module.__dict__)  # noqa: S102
    return module


ARTICLE = (
    '<script type="application/ld+json">{"@graph": [{"@type": "BlogPosting",'
    ' "datePublished": "2025-09-30T22:27:37-04:00", "dateModified": "2026-01-16"},'
    ' {"@type": "VideoObject", "datePublished": "2019-01-01"}]}</script>'
)


@pytest.mark.parametrize(
    ("html", "archived", "verdict"),
    [
        (ARTICLE, None, "NOT CROSS-CHECKED"),
        (ARTICLE, "2025-10-20", "CONSISTENT"),
        (ARTICLE, "2025-09-29", "CONSISTENT"),
        (ARTICLE, "2024-05-30", "OLDER THAN STATED"),
        (ARTICLE, OSError("refused"), "NOT CROSS-CHECKED"),
        # A page updated a month after it was published is normal, not a conflict.
        (
            '<meta property="article:published_time" content="2026-01-01">'
            '<meta property="article:modified_time" content="2026-02-01">',
            "2026-01-03",
            "CONSISTENT",
        ),
        # Every JSON-LD block counts, not only the first one.
        (
            '<script type="application/ld+json">{"@type": "Organization"}</script>' + ARTICLE,
            "2025-10-20",
            "CONSISTENT",
        ),
        (
            '<meta name="citation_date" content="2023/04/19">'
            '<meta name="citation_online_date" content="2023/10/23">',
            "2023-04-20",
            "CONSISTENT",
        ),
        ('<meta name="dc.date.issued" content="29990105">', None, "CONFLICT"),
        (ARTICLE + '<meta itemprop="datePublished" content="2026-12-18">', None, "CONFLICT"),
        (
            '<meta property="article:published_time" content="March 9, 2026">'
            '<meta property="article:modified_time" content="2026-01-01">',
            None,
            "CONFLICT",
        ),
        (
            '<time datetime="2021-09-01">Sep 1</time>'
            '<meta property="article:modified_time" content="2026-01-01">'
            "<pre>curl -z 2021-09-01</pre>",
            "2020-11-11",
            "NO PUBLISHED DATE",
        ),
    ],
)
def test_published_page_date_script_verdicts(monkeypatch, html, archived, verdict):
    from datetime import date

    module = _page_dates_module()
    headers = {"Content-Type": "text/html", "Last-Modified": "Tue, 22 Dec 2026 09:05:03 GMT"}

    def first_archived(url):
        if isinstance(archived, Exception):
            raise archived
        return date.fromisoformat(archived) if archived else None

    monkeypatch.setattr(module, "get", lambda url: (html, headers))
    monkeypatch.setattr(module, "first_archived", first_archived)

    row = module.inspect("https://example.com/2018/06/30/post#part")

    assert row["verdict"] == verdict
    assert row["url"] == "https://example.com/2018/06/30/post"
    # URL and header dates are listed as clues, never as a published date.
    assert ("clue", "URL path", date(2018, 6, 30)) in row["signals"]
    assert ("server", "Last-Modified header", date(2026, 12, 22)) in row["signals"]
    assert date(2019, 1, 1) not in row["published"]
    # A check that could not run is not a pass.
    assert module.main(["https://example.com/2018/06/30/post"]) == int(verdict != "CONSISTENT")


@pytest.mark.parametrize(
    ("value", "day"),
    [
        ("2025-09-30T22:27:37-04:00", "2025-09-30"),
        ("2026-12-03T23:07:14.994Z", "2026-12-03"),
        ("2023/04/19", "2023-04-19"),
        ("20240105", "2024-01-05"),
        ("March 9, 2026", "2026-03-09"),
        ("Tue, 22 Dec 2026 09:05:03 GMT", "2026-12-22"),
        ("1612111111", None),
        ("2026-13-45", None),
        ("", None),
    ],
)
def test_published_page_date_script_reads_common_date_formats(value, day):
    parsed = _page_dates_module().to_day(value)

    assert (parsed.isoformat() if parsed else None) == day


def test_published_page_date_script_reports_unread_pages(monkeypatch, capsys):
    module = _page_dates_module()
    monkeypatch.setattr(module, "get", lambda url: ("%PDF", {"Content-Type": "application/pdf"}))

    assert module.main(["--no-archive", "https://example.com/report.pdf"]) == 1
    assert "UNREAD  https://example.com/report.pdf" in capsys.readouterr().out


def test_publisher_methods_worksheet_is_rendered_and_discoverable(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    path = reverse("blog_post", kwargs={"slug": "original-research-methods-template"})
    response = client.get(path)

    assert response.status_code == 200
    rendered = response.content.decode()
    assert f'<link rel="canonical" href="https://citeguild.com{path}"' in rendered
    assert f'<meta name="robots" content="{BLOG_DEFAULT_ROBOTS}"' in rendered
    assert 'id="methods-template"' in rendered
    assert "entirely fictional teaching material" in rendered
    assert '<th scope="col">Inclusion decision</th>' in rendered
    schema = json.loads(response.context["schema_json"])
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    article = next(item for item in schema["@graph"] if item["@type"] == "BlogPosting")
    assert article["url"] == f"https://citeguild.com{path}"
    assert article["datePublished"].startswith("2026-10-21")
    assert article["dateModified"].startswith("2026-12-27")
    faq = next(item for item in schema["@graph"] if item["@type"] == "FAQPage")
    assert all(question["name"] in rendered for question in faq["mainEntity"])
    for route in ("landing", "blog_posts"):
        assert f'href="{path}"' in client.get(reverse(route)).content.decode()
    sitemap = client.get("/sitemap.xml")
    assert sitemap.status_code == 200
    assert f"<loc>https://citeguild.com{path}</loc>" in sitemap.content.decode()
    assert 'href="/sitemap.xml"' in rendered
    publisher_path = reverse("saas_link_building")
    assert f'href="{publisher_path}#missing-from-sitemap"' in rendered
    publisher_guide = client.get(publisher_path)
    assert publisher_guide.status_code == 200
    assert b'id="missing-from-sitemap"' in publisher_guide.content
    download_path = reverse("research_methods_worksheet")
    assert f'href="{download_path}"' in rendered
    assert download_path not in sitemap.content.decode()
    head = client.head(download_path)
    assert head.status_code == 200
    assert head.content == b""
    assert head["X-Robots-Tag"] == "noindex"
    assert head["Content-Disposition"].startswith("attachment;")


@pytest.mark.django_db
def test_only_loaded_public_blog_exposes_content_id(client, settings):
    settings.POSTHOG_API_KEY = "phc_test"
    # Use the shipped repository content, not a request-supplied path or private ID.
    settings.BLOG_POSTS_DIR = settings.BASE_DIR / "apps/pages/posts"
    response = client.get("/blog/find-sources-ai-writing")
    assert response.status_code == 200
    assert b'data-posthog-public-content-id="blog:find-sources-ai-writing"' in response.content
    for url in ("/", "/blog/", "/pricing", "/blog/not-a-published-post", "/docs/"):
        response = client.get(url)
        assert b"data-posthog-public-content-id=" not in response.content


def test_blog_feed_lists_indexable_posts_with_absolute_site_urls(client, blog_posts_dir):
    write_post(
        blog_posts_dir,
        "older-post",
        {
            "title": "Older post",
            "description": "Older description.",
            "published_at": "2026-07-01",
            "updated_at": "2026-07-05",
            "topics": "[sources]",
        },
        "Older body.",
    )
    write_post(
        blog_posts_dir,
        "newer-post",
        {
            "title": "Newer post",
            "description": "Newer description.",
            "published_at": "2026-07-03",
        },
        "Newer body.",
    )
    write_post(
        blog_posts_dir,
        "hidden-post",
        {
            "title": "Hidden post",
            "description": "Hidden description.",
            "published_at": "2026-07-04",
            "robots": "noindex, follow",
        },
        "Hidden body.",
    )

    response = client.get(reverse("blog_feed"))

    assert response.status_code == 200
    assert response["Content-Type"].startswith("application/rss+xml")
    channel = ET.fromstring(response.content).find("channel")
    assert channel.findtext("link") == "https://canonical.example/blog/"
    atom_link = channel.find("{http://www.w3.org/2005/Atom}link")
    assert atom_link.get("href") == "https://canonical.example/blog/feed.xml"
    items = channel.findall("item")
    assert [item.findtext("title") for item in items] == ["Newer post", "Older post"]
    assert items[0].findtext("link") == "https://canonical.example/blog/newer-post"
    assert items[0].findtext("guid") == "https://canonical.example/blog/newer-post"
    assert items[0].findtext("description") == "Newer description."
    assert items[0].findtext("pubDate").startswith("Fri, 03 Jul 2026")
    assert [category.text for category in items[1].findall("category")] == ["sources"]
    assert b"Hidden post" not in response.content
    assert b"testserver" not in response.content


def test_blog_pages_advertise_feed(client, blog_posts_dir):
    write_post(
        blog_posts_dir,
        "feed-post",
        {
            "title": "Feed post",
            "description": "Feed description.",
            "published_at": "2026-07-03",
        },
        "Feed body.",
    )
    alternate = re.compile(
        r'<link rel="alternate"\s+type="application/rss\+xml"\s+title="CiteGuild Blog"'
        r'\s+href="https://canonical\.example/blog/feed\.xml" />'
    )

    index = client.get(reverse("blog_posts")).content.decode()
    post = client.get(reverse("blog_post", kwargs={"slug": "feed-post"})).content.decode()

    assert alternate.search(index)
    assert alternate.search(post)
    assert '<a href="https://canonical.example/blog/feed.xml"' in index


def _related_fixture(blog_posts_dir):
    base = {"description": "A description.", "published_at": "2026-07-01"}
    write_post(
        blog_posts_dir,
        "main-post",
        base
        | {
            "title": "Main post",
            "topics": "[agents, sourcing]",
            "related": "[picked-post, missing-post, hidden-post, main-post]",
        },
        "Body.",
    )
    write_post(blog_posts_dir, "picked-post", base | {"title": "Picked post"}, "Body.")
    write_post(
        blog_posts_dir,
        "hidden-post",
        base | {"title": "Hidden post", "topics": "[agents]", "robots": "noindex, follow"},
        "Body.",
    )
    write_post(
        blog_posts_dir,
        "one-topic",
        base | {"title": "One topic", "topics": "[agents]", "published_at": "2026-07-09"},
        "Body.",
    )
    write_post(
        blog_posts_dir,
        "two-topics",
        base | {"title": "Two topics", "topics": "[agents, sourcing]"},
        "Body.",
    )
    write_post(blog_posts_dir, "unrelated", base | {"title": "Unrelated post"}, "Body.")


def test_related_posts_use_picks_then_shared_topics(blog_posts_dir):
    _related_fixture(blog_posts_dir)

    related = related_blog_posts(get_blog_post("main-post"))

    assert [post.slug for post in related] == ["picked-post", "two-topics", "one-topic"]
    assert related_blog_posts(get_blog_post("unrelated")) == []


def test_blog_post_footer_links_waitlist_and_related_guides(client, blog_posts_dir):
    _related_fixture(blog_posts_dir)

    content = client.get(reverse("blog_post", kwargs={"slug": "main-post"})).content.decode()
    footer = content.split('id="post-cta-heading"', 1)[1].split("</section>", 1)[0]

    assert f'href="{reverse("waitlist")}"' in footer
    assert 'data-posthog-cta-location="blog_post_footer"' in footer
    assert "Open dashboard" not in footer
    assert 'href="/blog/picked-post"' in footer
    assert "Hidden post" not in footer
    assert "Unrelated post" not in footer


def test_blog_post_footer_sends_members_to_the_dashboard(auth_client, blog_posts_dir):
    _related_fixture(blog_posts_dir)

    content = auth_client.get(reverse("blog_post", kwargs={"slug": "main-post"})).content.decode()
    footer = content.split('id="post-cta-heading"', 1)[1].split("</section>", 1)[0]

    assert "Open dashboard" in footer
    assert "Join the waitlist" not in footer


def test_published_posts_name_three_valid_related_guides():
    posts = {post.slug: post for post in list_blog_posts()}
    inbound = dict.fromkeys(posts, 0)
    for post in posts.values():
        assert len(post.related) == len(set(post.related)) == 3, post.slug
        assert set(post.related) <= posts.keys() - {post.slug}, post.slug
        for slug in post.related:
            inbound[slug] += 1

    assert [slug for slug, count in inbound.items() if count == 0] == []


def test_privacy_policy_names_waitlist_data_and_its_date(client):
    content = client.get(reverse("privacy_policy")).content.decode()

    assert "Waitlist requests: your email address" in content
    assert "Reply to waitlist requests" in content
    assert "December 22, 2026" in content


def test_n8n_guide_matches_its_downloadable_workflow(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    path = Path(__file__).parent / "posts" / "n8n-blog-writing-sources.md"
    post = load_blog_post(path, content_dir=path.parent)
    schema = blog_post_schema(post)

    assert len(post.description) <= 155
    assert {item["@type"] for item in schema["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    # Every visible answer matches the structured data.
    for question, answer in post.faqs:
        assert f"### {question}" in post.content
        assert answer in post.content.replace("**", "")

    download = client.get(reverse("n8n_source_workflow"))
    assert download.status_code == 200
    assert download["Content-Type"] == "application/json; charset=utf-8"
    assert download["Content-Disposition"].startswith("attachment;")
    assert download["X-Robots-Tag"] == "noindex"
    workflow = json.loads(download.content)
    nodes = {node["name"]: node for node in workflow["nodes"]}
    code_blocks = re.findall(r"```javascript\n(.*?)\n```", post.content, flags=re.S)
    for name in ("Claims", "Candidates", "Check links"):
        assert nodes[name]["parameters"]["jsCode"] in code_blocks
        assert f"**{name}**" in post.content

    # The search node matches the hosted server and ships without a credential.
    search = nodes["Search CiteGuild"]
    assert search["parameters"]["endpointUrl"] == "https://citeguild.com/mcp/"
    assert search["parameters"]["authentication"] == "bearerAuth"
    assert all("credentials" not in node for node in workflow["nodes"])
    server_source = (Path(__file__).parents[1] / "mcp_server" / "server.py").read_text()
    registered = set(re.findall(r'@mcp\.tool\(\s*name="([a-z_]+)"', server_source))
    assert search["parameters"]["tool"]["value"] in registered
    assert search["parameters"]["jsonInput"].removeprefix("=") in post.content

    # Limits of what was tested stay stated.
    assert "not on n8n Cloud" in post.content

    response = client.get(reverse("blog_post", kwargs={"slug": post.slug}))
    assert response.status_code == 200
    rendered = response.content.decode()
    assert 'href="/blog/n8n-blog-writing-sources/workflow.json"' in rendered
    for anchor in re.findall(r"\]\(#([a-z-]+)\)", post.content):
        assert f'id="{anchor}"' in rendered


@pytest.mark.parametrize("slug", ["find-sources-ai-writing", "stop-ai-inventing-citations"])
def test_n8n_guide_is_linked_from_related_guides(settings, slug):
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    assert "/blog/n8n-blog-writing-sources#" in get_blog_post(slug).content


def test_citation_codes_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    post = get_blog_post("ai-citation-markers")

    assert len(post.description) <= 155
    assert {item["@type"] for item in blog_post_schema(post)["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    # Every visible answer matches the structured data.
    for question, answer in post.faqs:
        assert f"### {question}" in post.content
        assert answer in post.content.replace("`", "")

    response = client.get(reverse("blog_post", kwargs={"slug": post.slug}))
    assert response.status_code == 200
    rendered = response.content.decode()
    for anchor in re.findall(r"\]\(#([a-z-]+)\)", post.content):
        assert f'id="{anchor}"' in rendered
    # Codes in the table must show as text, not turn into markup or links.
    assert "&lt;cite index=" in rendered
    assert "[oai_citation:0‡example.org](https://example.org/page)</code>" in rendered
    # The checker stays hidden until its script runs.
    checker = rendered[rendered.index("data-citation-checker") :]
    assert "hidden>" in checker[: checker.index("</h2>")]
    assert "js/citation-checker.js" in rendered


@pytest.mark.parametrize(
    ("line", "found"),
    [
        ('Rose. :chatgpt-content-reference{index="0"}', True),
        ("Rose [e.org](chatgpt://url-citation?citation-number=0).", True),
        ("[Acme](chatgpt://generic-entity?number=0) rose.", True),
        ("Open chatgpt://codex in the app.", False),
        ("Rose :contentReference[oaicite:0]{index=0}.", True),
        ("Rose [oai_citation:0‡example.org](https://example.org/page).", True),
        ("Rose. citeturn0search0", True),
        ("Rose. fileciteturn0file2", True),
        ('^[Rose.]({"attribution":{"attributableIndex":"1009-1"}})', True),
        ("Rose【4:0†source】.", True),
        ("Rose【6†L9-L11】.", True),
        (':codex-file-citation{path="/tmp/report.xlsx"}', True),
        ("Rose【F:src/app.py†L2-L9】.", True),
        ("[cite_start]Rose", True),
        ("Rose[cite: 1, 2].", True),
        ("[span_1](start_span)Rose", True),
        ('Rose.<grok-card data-id="e8ff4f">', True),
        ('Rose.<grok:render card_id="07c2c1" type="render_inline_citation">', True),
        ('[](grok_render_citation_card_json={"cardIds":["3bb883"]})', True),
        ("Rose.[web:1]", True),
        ('<cite index="1-1">Rose.</cite>', True),
        ('<cite name="4" index="4-1">Rose.</cite>', True),
        ("[a page](https://example.org/?utm_source=chatgpt.com)", True),
        ("[a page](https://example.org/?utm_source=openai)", True),
        (
            "[a](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQabc)",
            True,
        ),
        (
            "Rose [1], see [it](https://example.org/?utm_source=news) and <cite>A Book</cite>.",
            False,
        ),
        ("She will turn 20 in May at GMT+3【note】.", False),
    ],
)
def test_published_citation_code_search(tmp_path, line, found):
    content = (Path(__file__).parent / "posts" / "ai-citation-markers.md").read_text("utf-8")
    command, gate = re.findall(r"```bash\n(.*?)\n```", content, flags=re.S)
    (tmp_path / "draft.md").write_text(f"{line}\n", encoding="utf-8")
    result = subprocess.run(
        ["bash", "-c", command], cwd=tmp_path, env={"PATH": "/usr/bin:/bin"}, capture_output=True
    )
    assert result.returncode == (0 if found else 1), result.stderr

    def publish(draft):
        script = f"{command}\n{gate}\necho published".replace("draft.md", draft)
        run = subprocess.run(["bash", "-c", script], cwd=tmp_path, capture_output=True, text=True)
        return "published" in run.stdout.splitlines()

    assert publish("draft.md") is not found
    assert publish("missing.md") is False


@pytest.mark.parametrize(
    "slug", ["stop-ai-inventing-citations", "outbound-links-ai-writing", "codex-writing-sources"]
)
def test_citation_codes_guide_is_linked_from_related_guides(settings, slug):
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    assert "(/blog/ai-citation-markers" in get_blog_post(slug).content


def test_internal_linking_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    post = get_blog_post("internal-linking-opportunities")

    assert len(post.description) <= 155
    assert {item["@type"] for item in blog_post_schema(post)["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    for question, answer in post.faqs:
        assert f"### {question}\n\n{answer}" in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    rendered = client.get(post_path).content.decode()
    for anchor in re.findall(r"\]\(#([a-z-]+)\)", post.content):
        assert f'id="{anchor}"' in rendered

    # The guide practices what it asks for: other pages link to it in their text.
    for slug in ("outbound-links-ai-writing", "original-research-methods-template"):
        assert f"]({post_path})" in get_blog_post(slug).content
    for name in ("landing", "saas_link_building"):
        page = client.get(reverse(name)).content.decode()
        assert f'href="{post_path}"' in page[: page.index("<footer")]
    assert post_path in client.get("/llms.txt").content.decode()
    assert "Link suggestions" in client.get(reverse("pricing")).content.decode()


def _link_worklist_module():
    """Load the exact script printed in the guide."""
    import types

    post = (Path(__file__).parent / "posts" / "internal-linking-opportunities.md").read_text()
    script = re.search(r"```python\n(.*?)```", post, re.S).group(1)
    module = types.ModuleType("link_worklist")
    exec(compile(script, "link_worklist.py", "exec"), module.__dict__)  # noqa: S102
    return module


FILLER = "<p>" + "Plain words so the page counts as read. " * 6 + "</p>"
LINK = '<a href="/blog/target">our guide</a>'


def _run_link_worklist(monkeypatch, pages, *args):
    """Run the published script on a small site held in memory."""
    module = _link_worklist_module()
    base = "https://site.example"
    locations = "".join(f"<url><loc>{base}{path}</loc></url>" for path in pages)
    site = {
        "/sitemap.xml": f"<sitemapindex><sitemap><loc>{base}/posts.xml</loc></sitemap>"
        f"<sitemap><loc>{base}/sitemap.xml</loc></sitemap></sitemapindex>",
        "/posts.xml": f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{locations}'
        f"<url><loc>{base}/about</loc></url></urlset>",
        **pages,
    }

    def fetch(url):
        headers = HTTPMessage()
        path = url.removeprefix(base)
        headers["Content-Type"] = "text/xml" if path.endswith(".xml") else "text/html"
        body = site[path]
        if isinstance(body, tuple):
            body, headers["X-Robots-Tag"] = body
        return body.encode(), headers, url

    monkeypatch.setattr(module, "fetch", fetch)
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    return module.main([f"{base}/sitemap.xml", "--only", "/blog/", *args])


@pytest.mark.parametrize(
    ("html", "in_text", "elsewhere"),
    [
        (f"<p>A sentence that is long enough and links to {LINK}.</p>", 1, 0),
        # An icon or button inside a paragraph does not hide the links after it.
        (f"<p>See <svg><path/></svg> the notes first, and then read {LINK} here.</p>", 1, 0),
        (f"<p>Copy it <button>Copy</button> and afterwards read all of {LINK}.</p>", 1, 0),
        (f"<ul><li>One long item in the list<li>Item two, which also links to {LINK}</ul>", 1, 0),
        (
            '<p>www, query and slash are fine: <a href="//www.site.example/blog/target/?a#b">x</a>',
            1,
            0,
        ),
        (
            '<base href="/blog/"><p>A long enough sentence with a <a href="target ">link</a>.</p>',
            1,
            0,
        ),
        # Menus, cards, code, sidebars and boxes after an unclosed paragraph are not text.
        (f"<nav><p>A long enough sentence in a menu, with {LINK}</p></nav>", 0, 1),
        ('<p><a href="/blog/target">A long card title that is only a link</a></p>', 0, 1),
        (f"<pre>A long enough line of code, with {LINK}</pre>", 0, 1),
        (f"<p>A long last paragraph, never closed.<div class=related>{LINK}</div>", 0, 1),
        (f"<aside><p>A long enough callout sentence with {LINK}</p></aside>", 0, 1),
        ('<p>A malformed address is skipped, not fatal: <a href="http://[x">x</a></p>', 0, 0),
    ],
)
def test_published_link_worklist_script_tells_text_from_other_links(
    monkeypatch, capsys, html, in_text, elsewhere
):
    pages = {"/blog/target": FILLER, "/blog/source": FILLER + html}
    assert _run_link_worklist(monkeypatch, pages, "--json") == 0

    rows = {row["url"]: row for row in json.loads(capsys.readouterr().out)["pages"]}
    target = rows["https://site.example/blog/target"]
    assert len(target["linked_in_text_from"]) == in_text
    assert target["linked_elsewhere"] == elsewhere


def test_published_link_worklist_script_reports_what_it_left_out(monkeypatch, capsys):
    text_link = f"<p>A sentence that is long enough and links to {LINK}.</p>"
    pages = {
        "/blog/": FILLER + text_link,
        "/blog/target": FILLER,
        # The same page twice is one linking page.
        "/blog/source": FILLER + text_link,
        "/blog/source/": FILLER + text_link,
        "/blog/hidden": '<meta name="robots" content="noindex, follow">' + FILLER + text_link,
        "/blog/header": (FILLER + text_link, "noindex"),
        "/blog/preview": ('<meta name="robots" content="max-image-preview:none">' + FILLER, "all"),
        "/blog/app": '<div id="root"></div><p>We use cookies.</p>',
        "/blog/unclosed": f"{FILLER}<aside>{FILLER}",
        "/blog/?p=1": FILLER,
    }
    # Something was not read, so the run is not a clean pass.
    assert _run_link_worklist(monkeypatch, pages) == 1

    out = capsys.readouterr().out
    assert "4 pages read, 3 not read, 2 noindex left out" in out
    assert "/blog/app  almost no text in the HTML" in out
    assert "/blog/unclosed  <aside> is never closed" in out
    assert "/blog/?p=1  this script cannot tell pages apart by query string" in out
    assert "LISTING, not checked  https://site.example/blog/\n" in out
    # The listing's own link counts as elsewhere, not in text.
    assert "      1          1  https://site.example/blog/target\n" in out
    assert "      0          0  https://site.example/blog/preview\n" in out


def test_published_link_worklist_script_keeps_a_shared_canonical_from_hiding_pages(
    monkeypatch, capsys
):
    home = '<link rel="canonical" href="/">'
    pages = {f"/blog/{slug}": home + FILLER for slug in ("a", "b", "c")}
    assert _run_link_worklist(monkeypatch, pages, "--json") == 0
    assert len(json.loads(capsys.readouterr().out)["pages"]) == 3


def test_published_link_worklist_script_saves_text_to_a_new_folder(monkeypatch, tmp_path):
    pages = {
        "/blog/target": f"<title>Target</title><header><h1>Target</h1></header>{FILLER}",
        "/blog/日": f"<h2>Part one</h2><p>Read {LINK} before you start on this.</p>{FILLER}",
        "/blog/本": FILLER,
    }
    folder = tmp_path / "link-text"
    assert _run_link_worklist(monkeypatch, pages, "--save", str(folder)) == 0

    saved = [path.read_text() for path in folder.iterdir()]
    assert len(saved) == 3
    page = next(text for text in saved if "Part one" in text)
    assert "## Part one\nRead our guide before you start on this.\n" in page
    assert "Links in text:\nsite.example/blog/target\n" in page
    # An agent must not search stale copies.
    with pytest.raises(SystemExit, match="choose a new folder"):
        _run_link_worklist(monkeypatch, pages, "--save", str(folder))


def test_published_link_worklist_script_refuses_other_schemes():
    with pytest.raises(ValueError, match="not an http address"):
        _link_worklist_module().fetch("file:///etc/passwd")


def test_blog_post_tool_is_optional_and_must_be_known(client, blog_posts_dir):
    base = {"title": "Post", "description": "Summary", "published_at": "2026-12-24"}
    write_post(blog_posts_dir, "plain", base, "Body.")
    write_post(blog_posts_dir, "with-tool", base | {"tool": "citation-checker"}, "Body.")
    path = write_post(blog_posts_dir, "unknown", base | {"tool": "../secrets"}, "Body.")

    plain = client.get(reverse("blog_post", kwargs={"slug": "plain"})).content.decode()
    with_tool = client.get(reverse("blog_post", kwargs={"slug": "with-tool"})).content.decode()
    assert "data-citation-checker" not in plain
    assert "data-citation-checker" in with_tool
    with pytest.raises(BlogPostValidationError, match="known blog tool"):
        load_blog_post(path, content_dir=blog_posts_dir)


def test_archive_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    post = get_blog_post("archive-cited-sources")

    assert len(post.description) <= 155
    assert {item["@type"] for item in blog_post_schema(post)["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    for question, answer in post.faqs:
        assert f"### {question}\n\n{answer}" in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    rendered = client.get(post_path).content.decode()
    for anchor in re.findall(r"\]\(#([a-z-]+)\)", post.content):
        assert f'id="{anchor}"' in rendered

    for slug in (
        "stop-ai-inventing-citations",
        "outbound-links-ai-writing",
        "find-web-page-publication-date",
    ):
        assert f"]({post_path}" in get_blog_post(slug).content
    assert post_path in client.get("/llms.txt").content.decode()
    # The two published scripts read the same evidence file.
    assert "evidence.json" in get_blog_post("stop-ai-inventing-citations").content


PASSAGE = "The limit is 40 requests per minute."
COPY = "https://web.archive.org/web/20260102030405id_/https://source.example/limits"


def _archive_check_scope():
    post = (Path(__file__).parent / "posts" / "archive-cited-sources.md").read_text()
    scope = {"__name__": "archive_check"}
    exec(re.search(r"```python\n(.*?)```", post, re.S).group(1), scope)  # noqa: S102
    return scope


def _run_archive_check(monkeypatch, tmp_path, pages, rows, *args):
    """Run the exact script printed in the guide on pages held in memory."""
    import types
    import urllib.error

    post = (Path(__file__).parent / "posts" / "archive-cited-sources.md").read_text()
    script = re.search(r"```python\n(.*?)```", post, re.S).group(1)
    module = types.ModuleType("archive_check")
    exec(compile(script, "archive_check.py", "exec"), module.__dict__)  # noqa: S102

    requested = []

    def get(url):
        requested.append(url)
        if "/cdx/search/cdx?" in url:
            if pages.get("cdx") == "refused":
                raise module.ArchiveBusy
            found = COPY in pages
            return "20260102030405 https://source.example/limits\n" if found else "", "", url
        page = pages.get(url, 404)
        if isinstance(page, int):
            raise urllib.error.HTTPError(url, page, "error", HTTPMessage(), None)
        body, final = page if isinstance(page, tuple) else (page, url)
        return body, "text/html; charset=utf-8", final

    monkeypatch.setattr(module, "get", get)
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    source = tmp_path / ("draft.md" if isinstance(rows, str) else "evidence.json")
    source.write_text(rows if isinstance(rows, str) else json.dumps(rows))
    return module.main([str(source), *args]), requested


HAS = "<p>The <b>limit</b> is 40&nbsp;requests per minute.</p>"
LACKS = "<p>The limit is 60 requests per minute.</p>"


@pytest.mark.parametrize(
    ("copy", "live", "verdict"),
    [
        (HAS, HAS, "ARCHIVED"),
        (HAS, 404, "ARCHIVED"),
        (HAS, LACKS, "ARCHIVED"),
        # An older or different copy does not back the citation.
        (LACKS, HAS, "SAVE"),
        (None, HAS, "SAVE"),
        (None, 404, "LOST"),
        (LACKS, 410, "LOST"),
        (LACKS, LACKS, "NOT FOUND"),
        # Tags inside a word, or none between two cells, do not hide a passage.
        ("<p>The li<b>mit</b> is <span>40</span> requests per minute.</p>", 404, "ARCHIVED"),
        # Text inside a script is not text a reader sees.
        (f"<script>{PASSAGE}</script>", LACKS, "NOT FOUND"),
        # A page that could not be read is never a pass.
        (503, HAS, "UNCHECKED"),
        (None, 403, "UNCHECKED"),
    ],
)
def test_published_archive_check_script_verdicts(
    monkeypatch, tmp_path, capsys, copy, live, verdict
):
    pages = {"https://source.example/limits": live}
    if copy is not None:
        pages[COPY] = copy
    rows = [{"url": "https://source.example/limits#rate", "passage": PASSAGE}]
    status, _ = _run_archive_check(monkeypatch, tmp_path, pages, rows, "--json")

    (row,) = json.loads(capsys.readouterr().out)
    assert row["verdict"] == verdict
    assert status == (0 if verdict == "ARCHIVED" else 1)
    assert row["passage"] == PASSAGE
    if verdict == "ARCHIVED":
        note = {HAS: "", LACKS: "the live page lacks the passage: review the link"}
        assert row["note"] == note.get(live, "the live page is gone: link the copy")
    if copy is not None:
        assert row["archived_url"] == COPY.replace("id_/", "/")


def test_published_archive_check_script_reports_the_capture_it_read(monkeypatch, tmp_path, capsys):
    served = COPY.replace("20260102030405", "20250607080910")
    pages = {COPY: (HAS, served), "https://source.example/limits": HAS}
    rows = [{"url": "https://source.example/limits", "passage": PASSAGE}]
    assert _run_archive_check(monkeypatch, tmp_path, pages, rows, "--json")[0] == 0
    (row,) = json.loads(capsys.readouterr().out)
    assert "/web/20250607080910/" in row["archived_url"]


@pytest.mark.parametrize(
    ("passage", "copy"),
    [
        ("It costs $29 a month", "It costs €29 a month"),
        ("Revenue moved by -5% last year", "Revenue moved by +5% last year"),
        ("Revenue moved by −5% last year", "Revenue moved by 5% last year"),
        ("Teams of > 10 seats", "Teams of < 10 seats"),
        ("Bindings for C++ are included", "Bindings for C# are included"),
        ("Each call costs $.50 today", "Each call costs $50 today"),
        ("Run it when status != 200", "Run it when status = 200"),
        ("The plan costs $5.", "The plan costs $5.99"),
        ("It can drop to 5 degrees", "It can drop to -5 degrees"),
        ("Supported on Windows", "Unsupported on Windows"),
        ("Refundable within 30 days", "Non-refundable within 30 days"),
        ("Sales grew by 5", "Sales grew by 5%"),
        ("It holds 40 users", "It holds 140 users"),
        ("The limit is 1.5 seconds", "The limit is 1,5 seconds"),
        ("The limit is 1.5 seconds", "The limit is 15 seconds"),
    ],
)
def test_published_archive_check_script_keeps_symbols_that_change_a_fact(
    monkeypatch, tmp_path, capsys, passage, copy
):
    url = "https://source.example/limits"
    rows = [{"url": url, "passage": passage}]
    for text, verdict in ((copy, "SAVE"), (passage, "ARCHIVED")):
        pages = {COPY: f"<p>{html.escape(text)}</p>", url: f"<p>{html.escape(passage)}</p>"}
        _run_archive_check(monkeypatch, tmp_path, pages, rows, "--json")
        assert json.loads(capsys.readouterr().out)[0]["verdict"] == verdict


@pytest.mark.parametrize(
    ("passage", "markup"),
    [
        ("The plan costs $5", "The plan costs $5<sup>.99</sup>"),
        ("It can drop to 5 degrees", "It can drop to −<span>5</span> degrees"),
        ("Supported on Windows", "<em>Un</em>supported on Windows"),
        ("About 106 cells", "About 10<sup>6</sup> cells"),
        ("It costs $10 a month", "<del>It costs $10 a month</del>"),
    ],
)
def test_published_archive_check_script_reads_across_tags(passage, markup):
    scope = _archive_check_scope()
    scope["get"] = lambda url: (f"<p>{markup}</p>", "text/html", url)
    assert scope["find"]("https://source.example/", [passage])[0] == [False]


@pytest.mark.parametrize(
    ("passage", "markup"),
    [
        ("Use the document today", "Use the docu&shy;ment to&#8203;day"),
        ("It doesn’t read “this”", 'It doesn\'t <i>read</i> "this"'),
        ("It works on Linux.", "It works on Linux.<sup>3</sup> Next"),
        ("Foo bar", "<span>Foo</span><span>bar</span>"),
        ("Between 5%-10% of users", "Between 5% – 10% of users"),
    ],
)
def test_published_archive_check_script_finds_text_a_reader_sees(passage, markup):
    scope = _archive_check_scope()
    scope["get"] = lambda url: (f"<p>{markup}</p>", "text/html", url)
    assert scope["find"]("https://source.example/", [passage])[0] == [True]


def test_published_archive_check_script_never_judges_a_body_it_cannot_read(monkeypatch):
    import io
    import urllib.request

    requested = []

    def urlopen(request, timeout):
        requested.append(request.full_url)
        headers = HTTPMessage()
        headers["Content-Type"] = "text/html"
        body = io.BytesIO(f"<p>{PASSAGE}</p>".encode())
        if "id_/" in request.full_url or "source.example" in request.full_url[:30]:
            headers["Content-Encoding"] = "zstd"
            body = io.BytesIO(b"\x28\xb5\x2f\xfd")
        body.headers, body.geturl = headers, lambda: request.full_url
        return body

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    find = _archive_check_scope()["find"]
    # The archive has a second view of the same capture. A live page does not.
    assert find(COPY, [PASSAGE])[0] == [True]
    assert requested == [COPY, COPY.replace("id_/", "/")]
    found, reason, _ = find("https://source.example/limits", [PASSAGE])
    assert found == [None] and "compressed" in reason


def test_published_archive_check_script_judges_each_passage(monkeypatch, tmp_path, capsys):
    url = "https://source.example/limits"
    pages = {COPY: "<p>Only the copy has this.</p>", url: "<p>Only the live page has this.</p>"}
    rows = [
        {"url": url, "passage": "Only the copy has this."},
        {"url": url, "passage": "***"},
        {"url": url, "passage": "Only the live page has this."},
    ]
    assert _run_archive_check(monkeypatch, tmp_path, pages, rows, "--json")[0] == 1
    found = [row["verdict"] for row in json.loads(capsys.readouterr().out)]
    assert found == ["ARCHIVED", "COPY ONLY", "SAVE"]


def test_published_archive_check_script_does_not_pass_a_row_without_a_passage(
    monkeypatch, tmp_path, capsys
):
    pages = {COPY: HAS, "https://source.example/limits": HAS}
    rows = [
        {"url": "https://source.example/limits", "passage": PASSAGE},
        {"url": "https://source.example/limits", "passage": " "},
    ]
    assert _run_archive_check(monkeypatch, tmp_path, pages, rows)[0] == 1
    assert "COPY ONLY  https://source.example/limits\n" in capsys.readouterr().out

    draft = (
        "See [limits](https://source.example/limits#a) and [more][1].\n\n"
        "```\n<https://code.example/>\n```\n\n[1]: https://source.example/Limit_(rate)\n"
    )
    assert _run_archive_check(monkeypatch, tmp_path, pages, draft)[0] == 1
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith("COPY")]
    assert lines == [
        "COPY ONLY  https://source.example/limits",
        "COPY ONLY  https://source.example/Limit_(rate)",
    ]


@pytest.mark.parametrize(
    "rows", [["text"], [{"passage": "No address"}], [{"url": "x", "passage": 4}]]
)
def test_published_archive_check_script_names_a_bad_row(monkeypatch, tmp_path, rows):
    with pytest.raises(SystemExit, match="row 1 needs a url and a passage"):
        _run_archive_check(monkeypatch, tmp_path, {}, rows)


def test_published_archive_check_script_stops_when_the_archive_refuses(
    monkeypatch, tmp_path, capsys
):
    rows = [{"url": f"https://source.example/{n}", "passage": PASSAGE} for n in range(3)]
    status, requested = _run_archive_check(monkeypatch, tmp_path, {"cdx": "refused"}, rows)
    assert status == 1
    assert len(requested) == 1
    assert capsys.readouterr().out.count("UNCHECKED") == 3


@pytest.mark.parametrize(
    ("url", "code", "busy"),
    [
        ("https://web.archive.org/cdx/search/cdx?url=x", None, True),
        ("https://web.archive.org/cdx/search/cdx?url=x", 429, True),
        ("https://web.archive.org/cdx/search/cdx?url=x", 503, False),
        # A source that refuses connections says nothing about the archive.
        ("https://source.example/limits", None, False),
        ("https://source.example/limits", 429, False),
    ],
)
def test_published_archive_check_script_blames_the_right_host(monkeypatch, url, code, busy):
    import urllib.error
    import urllib.request

    scope = _archive_check_scope()
    error = (
        urllib.error.HTTPError(url, code, "error", HTTPMessage(), None)
        if code
        else urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))
    )

    def urlopen(request, timeout):
        raise error

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    with pytest.raises(scope["ArchiveBusy"] if busy else urllib.error.URLError):
        scope["get"](url)


def test_published_archive_check_script_refuses_other_schemes():
    with pytest.raises(ValueError, match="not an http address"):
        _archive_check_scope()["get"]("file:///etc/passwd")


def _ai_access_scope():
    post = (Path(__file__).parent / "posts" / "robots-txt-ai-crawlers.md").read_text()
    scope = {"__name__": "ai_access"}
    exec(re.search(r"```python\n(.*?)```", post, re.S).group(1), scope)  # noqa: S102
    return scope


def _published_robots_files():
    post = (Path(__file__).parent / "posts" / "robots-txt-ai-crawlers.md").read_text()
    return re.findall(r"```txt\n(.*?)```", post, re.S)


def test_ai_crawler_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    post = get_blog_post("robots-txt-ai-crawlers")

    assert len(post.title) <= 60
    assert len(post.description) <= 155
    assert {item["@type"] for item in blog_post_schema(post)["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    for question, answer in post.faqs:
        assert f"### {question}\n\n{answer}" in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    rendered = client.get(post_path).content.decode()
    for anchor in re.findall(r"\]\(#([a-z-]+)\)", post.content):
        assert f'id="{anchor}"' in rendered
    for slug in ("original-research-methods-template", "find-web-page-publication-date"):
        assert f"]({post_path}" in get_blog_post(slug).content
    assert post_path in client.get("/llms.txt").content.decode()


def test_recommended_robots_file_keeps_search_open_and_refuses_training():
    check = _ai_access_scope()
    groups = check["parse"](_published_robots_files()[0])

    for name in [*check["SEARCH"], *check["ON_REQUEST"], "Google-Extended", "Amzn-SearchBot"]:
        assert check["allowed"](groups, name, "/blog/post"), name
        assert not check["allowed"](groups, name, "/account/"), name
    for name in (
        "GPTBot",
        "ClaudeBot",
        "Applebot-Extended",
        "Amazonbot",
        "MistralAI-Training",
        "CCBot",
        check["SHARED"],
    ):
        assert not check["allowed"](groups, name, "/blog/post"), name
    assert list(check["warnings"](groups, "/blog/post")) == []


def test_ai_access_warns_about_the_mistakes_the_guide_names():
    check = _ai_access_scope()
    lost_rules = check["parse"](_published_robots_files()[-1])
    assert check["allowed"](lost_rules, "OAI-SearchBot", "/drafts/a")
    assert not check["allowed"](lost_rules, "PerplexityBot", "/drafts/a")
    assert "/drafts/" in next(check["warnings"](lost_rules, "/blog/post"))

    shared = check["parse"](_published_robots_files()[1])
    assert "Google-Extended" in next(check["warnings"](shared, "/"))
    old = check["parse"]("User-agent: Claude-Web\nDisallow: /")
    assert "ClaudeBot" in next(check["warnings"](old, "/"))


@pytest.mark.parametrize(
    ("robots", "path", "expected"),
    [
        ("User-agent: *\nDisallow: /", "/a", False),
        ("User-agent: *\nDisallow:", "/a", True),
        ("", "/a", True),
        ("User-agent: gptbot/1.2\nDisallow: /", "/a", False),
        ("User-agent: *\nDisallow: /\nUser-agent: GPTBot\nAllow: /", "/a", True),
        ("User-agent: GPTBot\nDisallow: /a\nAllow: /a/b", "/a/b", True),
        ("User-agent: GPTBot\nDisallow: /a\nAllow: /a", "/a", True),
        ("User-agent: GPTBot\nDisallow: /*.pdf$", "/x.pdf", False),
        ("User-agent: GPTBot\nDisallow: /*.pdf$", "/x.pdf?y=1", True),
        ("User-agent: GPTBot\nDisallow: /b\n\nUser-agent: GPTBot\nDisallow: /a", "/a", False),
        ("User-agent: GPTBot # training\nDisallow: /caf\u00e9", "/caf%c3%a9", False),
        ("Disallow: /\nUser-agent: GPTBot", "/a", True),
    ],
)
def test_ai_access_reads_rules_like_the_standard(robots, path, expected):
    check = _ai_access_scope()
    assert check["allowed"](check["parse"](robots), "GPTBot", check["normal"](path)) is expected


def test_ai_access_does_not_read_a_training_preference_from_the_wildcard():
    check = _ai_access_scope()
    groups = check["parse"]("User-agent: *\nDisallow: /")
    assert check["allowed"](groups, check["SHARED"], "/")
    assert not check["allowed"](groups, "GPTBot", "/")


@pytest.mark.parametrize(
    ("robots", "status"),
    [
        ("User-agent: GPTBot\nDisallow: /", 0),
        ("User-agent: PerplexityBot\nDisallow: /blog/", 1),
        (None, 2),
    ],
)
def test_ai_access_exit_status(tmp_path, capsys, robots, status):
    path = tmp_path / "robots.txt"
    if robots is not None:
        path.write_text(robots)
    assert _ai_access_scope()["main"](["--file", str(path), "/blog/post"]) == status
    output = capsys.readouterr()
    assert ("nothing was checked" in output.err) is (status == 2)


@pytest.mark.parametrize(
    ("code", "readable"), [(404, True), (403, True), (429, False), (503, False)]
)
def test_ai_access_treats_only_a_missing_file_as_no_rules(monkeypatch, code, readable):
    import urllib.error
    import urllib.request

    def refuse(request, timeout):
        raise urllib.error.HTTPError(request.full_url, code, "", {}, None)

    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    assert _ai_access_scope()["main"](["https://source.example/a"]) == (0 if readable else 2)


def test_ai_access_does_not_pass_a_file_it_could_not_use(monkeypatch, tmp_path, capsys):
    import gzip
    import io
    import urllib.request

    main = _ai_access_scope()["main"]
    page = tmp_path / "robots.txt"
    page.write_text("\n<!doctype html><title>Not found</title>")
    assert main(["--file", str(page), "/a"]) == 2
    page.write_text("User-agent: *\nDissalow: /")
    assert main(["--file", str(page), "/a"]) == 0
    assert "'Dissalow: /'" in capsys.readouterr().out

    def serve(body, encoding):
        reply = io.BytesIO(body)
        reply.headers = {"Content-Encoding": encoding}
        monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: reply)
        return main(["https://source.example/a"])

    packed = gzip.compress(b"User-agent: *\nDisallow: /")
    assert serve(packed, "GZIP") == 1
    assert serve(packed[:12] + b"broken" + packed[18:], "gzip") == 2


def _fact_check_skill_files(client):
    """Unpack the skill a reader downloads."""
    import io
    import zipfile

    download = client.get(reverse("fact_check_skill"))
    assert download.status_code == 200
    assert download["Content-Type"] == "application/zip"
    assert download["X-Robots-Tag"] == "noindex"
    assert download.content == client.get(reverse("fact_check_skill")).content
    bundle = zipfile.ZipFile(io.BytesIO(download.content))
    return {name: bundle.read(name).decode() for name in bundle.namelist()}


def test_fact_check_guide_matches_its_downloadable_skill(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    post = get_blog_post("claude-fact-check-skill")
    schema = blog_post_schema(post)

    assert len(post.description) <= 155
    assert {item["@type"] for item in schema["@graph"]} >= {"BlogPosting", "FAQPage", "HowTo"}
    for question, answer in post.faqs:
        assert f"### {question}" in post.content
        assert answer in post.content

    files = _fact_check_skill_files(client)
    assert set(files) == {
        "fact-check-draft/SKILL.md",
        "fact-check-draft/scripts/check_citations.py",
        "fact-check-draft/scripts/save_pages.py",
    }

    # The page prints two of the files, and the citation-check guide prints the third.
    assert files["fact-check-draft/SKILL.md"].rstrip() in post.content
    assert files["fact-check-draft/scripts/save_pages.py"].rstrip() in post.content
    guide = get_blog_post("stop-ai-inventing-citations").content
    printed = re.search(r"```python\n(#!.*?)```", guide, re.S).group(1)
    assert files["fact-check-draft/scripts/check_citations.py"] == printed

    # Only the bundled scripts and the working folder are approved in advance.
    allowed = re.search(r"^allowed-tools: (.*)$", files["fact-check-draft/SKILL.md"], re.M)[1]
    assert allowed == (
        "Read Grep Edit(/.fact-check/**) "
        'Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/save_pages.py" *) '
        'Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/check_citations.py" *)'
    )

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    rendered = client.get(post_path).content.decode()
    assert f'href="{reverse("fact_check_skill")}"' in rendered
    for anchor in re.findall(r"\]\(#([a-z-]+)\)", post.content):
        assert f'id="{anchor}"' in rendered
    for slug in ("stop-ai-inventing-citations", "claude-code-blog-sources"):
        assert f"]({post_path})" in get_blog_post(slug).content
    assert post_path in client.get("/llms.txt").content.decode()


def test_fact_check_skill_saves_pages_its_own_check_accepts(settings, client, tmp_path):
    """Save a page, quote it, and pass the quote through the bundled check."""
    import sys
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            found = self.path in ("/guide/", "/script-only")
            self.send_response(200 if found else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            if self.path == "/guide/":
                filler = "<p>One more line about <b>asyn</b>cio.</p>" * 20
                self.wfile.write(
                    "<title>Notes</title><p>Many improvements,\nwith some benchmarks showing\n"
                    f"a 75% speed up.</p><p>Second &amp; last.</p>{filler}".encode()
                )
            elif self.path == "/script-only":
                self.wfile.write(b"<div id=app></div><script>render()</script>")

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"

    def run(name, *args):
        command = [sys.executable, "-B", str(skill / "scripts" / name), *args]
        return subprocess.run(command, cwd=tmp_path, capture_output=True, text=True)

    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    skill = tmp_path / "skills" / "fact-check-draft"
    (skill / "scripts").mkdir(parents=True)
    for name, text in _fact_check_skill_files(client).items():
        (tmp_path / "skills" / name).write_text(text, encoding="utf-8")

    (tmp_path / "draft.md").write_text(
        f"Some are faster ([notes]({base}/guide/)). See [again]({base}/guide/#second), "
        f"[gone]({base}/gone) and [app]({base}/script-only).\n"
    )
    work = tmp_path / ".fact-check"
    work.mkdir()
    (work / "page-09.txt").write_text("left over from another draft")
    (work / "page-notes.txt").write_text("a file of the user's own")
    try:
        saved = run("save_pages.py", "draft.md")
        assert saved.returncode == 0, saved.stderr
        assert "1 of 3 linked pages saved" in saved.stdout
        assert f"NOT READ {base}/gone: HTTP Error 404" in saved.stdout
        assert f"NOT READ {base}/script-only: almost no text" in saved.stdout
        assert sorted(path.name for path in work.glob("page-*")) == [
            "page-01.txt",
            "page-notes.txt",
        ]
        sources = json.loads((work / "sources.json").read_text())
        assert sources == [{"url": f"{base}/guide/", "file": ".fact-check/page-01.txt"}]

        # A sentence split over lines in the HTML stays on one line, so a search finds it.
        lines = (work / "page-01.txt").read_text().splitlines()
        passage = "Many improvements, with some benchmarks showing a 75% speed up."
        assert passage in lines
        assert "Second & last." in lines
        assert "One more line about asyncio." in lines

        row = {"claim": "Some are 75% faster", "url": f"{base}/guide", "passage": passage}
        (work / "evidence.json").write_text(json.dumps([row]))
        (tmp_path / "one.md").write_text(f"Faster ([notes]({base}/guide/)).\n")
        files = (".fact-check/sources.json", ".fact-check/evidence.json")
        checked = run("check_citations.py", "one.md", *files)
        assert checked.returncode == 0, checked.stdout
        row["passage"] = "Every benchmark showed a 75% speed up."
        (work / "evidence.json").write_text(json.dumps([row]))
        assert "passage not on page" in run("check_citations.py", "one.md", *files).stdout
    finally:
        server.shutdown()
        server.server_close()


def test_gemini_redirect_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    post = get_blog_post("gemini-grounding-api-redirect-links")

    assert len(post.description) <= 155
    assert {item["@type"] for item in blog_post_schema(post)["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    for question, answer in post.faqs:
        assert f"### {question}\n\n{answer}" in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    rendered = client.get(post_path).content.decode()
    for anchor in re.findall(r"\]\(#([a-z-]+)\)", post.content):
        assert f'id="{anchor}"' in rendered
    for slug in ("ai-citation-markers", "archive-cited-sources", "stop-ai-inventing-citations"):
        assert f"]({post_path})" in get_blog_post(slug).content
    assert post_path in client.get("/llms.txt").content.decode()


def test_published_gemini_link_script(tmp_path):
    """Run the exact script printed in the guide."""
    import sys

    guide = Path(__file__).parent / "posts" / "gemini-grounding-api-redirect-links.md"
    text = guide.read_text(encoding="utf-8")
    script = re.search(r"```python\n(#!.*?)```", text, re.S).group(1)
    # The guide says the script opens no links, so it must not import a way to.
    assert re.findall(r"^(?:import|from) .*$", script, re.M) == ["import re", "import sys"]
    (tmp_path / "grounding_links.py").write_text(script, encoding="utf-8")

    def run(draft, *names):
        (tmp_path / "draft.md").write_text(draft, encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-B", "grounding_links.py", *(names or ("draft.md",))],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )

    link = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQ"
    # The output printed in the guide.
    shown = run(f"Intro.\n\nHeat pumps can cut heating bills. [energy.gov]({link}...)\n")
    expected = re.search(r"```text\n(draft\.md:3 .*?)```", text, re.S).group(1)
    assert shown.stdout.replace("AUZIYQ\n", "AUZIYQ...\n") == expected
    assert shown.returncode == 1

    several = run(
        f"One fact. Bills fell by 12% [a.org]({link}a-_=), [www.b.co.uk]({link}b).\n"
        f"[1] c.com ({link}c)\n* [{link}d]({link}d)\n* See README.md ({link}e)\n"
        f"* Again [a.org]({link}a-_=)\n"
    ).stdout
    assert re.findall(r"^draft\.md:([\d,]+)  (.*)$", several, re.M) == [
        ("1,5", "a.org"),
        ("1", "b.co.uk"),
        ("2", "c.com"),
        ("3", "publisher not named"),
        ("4", "publisher not named"),
    ]
    assert several.count("text:   Bills fell by 12%\n") == 2
    assert f"link:   {link}a-_=\n" in several
    assert "5 temporary links to replace" in several

    # A name after the link belongs to it, not the one in front of it.
    after = run(
        f'<a href="{link}a">a.org</a> and <a href="{link}b">b.org</a>\n'
        f'{{"uri":"{link}c","title":"c.com"}},{{"uri":"{link}d","title":"d.com"}}\n'
        f"Rose ({link}e, e.org). Fell ({link}f, f.org).\n"
    ).stdout
    names = re.findall(r"^draft\.md:\d  (.*)$", after, re.M)
    assert names == ["a.org", "b.org", "c.com", "d.com", "e.org", "f.org"]

    # A draft must not pass because the link is written another way.
    for other in (
        link.removeprefix("https://"),
        link.replace("/", "\\/"),
        link.replace(":", "%3A").replace("/", "%2F"),
        link.replace("vertexaisearch", "VertexAISearch"),
    ):
        assert run(f"Rose ({other}).\n").returncode == 1, other
    (tmp_path / "wide.txt").write_text(f"Rose ({link}).\n", encoding="utf-16")
    assert run("", "wide.txt").returncode == 1
    assert run("", "--help").returncode == 2

    clean = run("Rose ([docs](https://cloud.google.com/vertex-ai)).\n")
    assert (clean.returncode, clean.stdout) == (0, "0 temporary links to replace\n")
    missing = run("Fine.\n", "draft.md", "nope.md")
    assert missing.returncode == 2
    assert "NOT READ  nope.md" in missing.stdout


def test_codex_file_citation_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    post = get_blog_post("codex-file-citation")

    assert len(post.description) <= 155
    assert {item["@type"] for item in blog_post_schema(post)["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    for question, answer in post.faqs:
        assert f"### {question}\n\n{answer}" in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    rendered = client.get(post_path).content.decode()
    for anchor in re.findall(r"\]\(#([a-z-]+)\)", post.content):
        assert f'id="{anchor}"' in rendered
    for slug in ("ai-citation-markers", "codex-writing-sources"):
        assert f"]({post_path})" in get_blog_post(slug).content
    assert post_path in client.get("/llms.txt").content.decode()


def test_published_codex_link_script(tmp_path):
    """Run the exact script printed in the guide."""
    import sys

    guide = Path(__file__).parent / "posts" / "codex-file-citation.md"
    text = guide.read_text(encoding="utf-8")
    script = re.search(r"```python\n(#!.*?)\n```", text, re.S).group(1)
    # The guide says the script makes no requests, so it must not import a way to.
    assert re.findall(r"^(?:import|from) .*$", script, re.M) == [
        "import os",
        "import re",
        "import sys",
        "from urllib.parse import quote",
    ]
    (tmp_path / "codex_links.py").write_text(script, encoding="utf-8")
    for name in ("output/visitors.pdf", "docs/a (1) [x].csv", "README.md"):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).touch()
    notes = tmp_path / "docs" / "notes.md"

    def run(draft, *arguments):
        notes.write_bytes(draft.encode("utf-8"))
        return subprocess.run(
            [sys.executable, "-B", "codex_links.py", *(arguments or ("docs/notes.md",))],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )

    def repaired(draft):
        run(draft, "--write", "docs/notes.md")
        return notes.read_bytes().decode("utf-8")

    # The output printed in the guide. A preview changes nothing.
    draft = (
        "Intro.\n\n"
        ':codex-file-citation{path="/Users/sam/museum/output/visitors.pdf" purpose="output"}\n\n'
        'See :codex-file-citation{path="C:\\Users\\sam\\survey.xlsx" purpose="source"}.\n'
    )
    shown = run(draft)
    assert shown.stdout == re.search(r"```text\n(docs/notes\.md:3 .*?)```", text, re.S).group(1)
    assert shown.returncode == 1
    assert notes.read_text(encoding="utf-8") == draft

    fixed = "Intro.\n\n[visitors.pdf](../output/visitors.pdf)\n\nSee `survey.xlsx`.\n"
    assert repaired(draft) == fixed
    assert (run(fixed).returncode, run(fixed).stdout) == (0, "0 codes found\n")

    for code, expected in (
        (":codex-file-citation{path=README.md purpose=source}", "[README.md](../README.md)"),
        ("::codex-file-citation{path='../../README.md'}", "[README.md](../README.md)"),
        (
            ':codex-file-citation{path="docs/a (1) [x].csv"}',
            r"[a (1) \[x\].csv](a%20%281%29%20%5Bx%5D.csv)",
        ),
        (
            ":codex-file-citation[codex-file-citation]{line_range_start=2 line_range_end=9 "
            'path=src/a.py git_url="https://github.com/o/r/blob/main/src/a.py#L2-L9"}',
            "[src/a.py](https://github.com/o/r/blob/main/src/a.py#L2-L9)",
        ),
        (
            ':codex-file-citation{path="https://docs.google.com/document/d/1?tab=(a)"}',
            "[docs.google.com](https://docs.google.com/document/d/1?tab=%28a%29)",
        ),
        (':codex-file-citation{path="/tmp/a}b.md" page_number="4"}', "`a}b.md`"),
        (
            r':codex-file-citation[x]{line\_range\_start=3 path=a.py git\_url="https://e.org/a\_b"}',
            "[a.py](https://e.org/a_b)",
        ),
        (":codex-file-citation{path=/tmp/Sam's.pdf purpose=source}", "`Sam's.pdf`"),
        (':codex-file-citation{path="README.md:12"}', "[README.md](../README.md)"),
    ):
        assert repaired(f"Rose {code}.\r\nEnd") == f"Rose {expected}.\r\nEnd", code

    # Code samples stay. So does a code the script cannot use, but it is still reported.
    code = ':codex-file-citation{path="README.md"}'
    for sample in (
        f"Use `{code}` here.\n",
        f"```\n{code}\n```\n",
        f"> ~~~text\n> {code}\n> ~~~\n",
        f"- ```\n  {code}\n  ```\n",
        f"```\n```python x\n{code}\n```\n",
    ):
        assert repaired(sample) == sample
        assert run(sample).returncode == 0
    for broken in (
        ':codex-file-citation{path="C:UserssamREADME.md"}\n',
        ':codex-file-citation{path="/tmp/a\\"b"}\n',
        ':codex-file-citation{path="/Users/sam/"}\n',
    ):
        assert repaired(broken) == broken
        assert run(broken).returncode == 1
    # A sample before a code does not hide it.
    assert repaired(f"- ```\n  a\n  ```\n```b``` {code}\n").endswith("[README.md](../README.md)\n")
    by_name = run(':codex-file-citation{path="/Users/sam/other/README.md"}\n')
    assert "in this project, same name only" in by_name.stdout

    assert run("", "--help").returncode == 2
    missing = run("Fine.\n", "docs/notes.md", "nope.md")
    assert missing.returncode == 2
    assert "NOT READ  nope.md" in missing.stdout


def _claude_cite_guide():
    guide = Path(__file__).parent / "posts" / "claude-cite-index.md"
    return guide.read_text(encoding="utf-8")


def test_claude_cite_index_guide_meets_content_contract(settings, client):
    settings.SITE_URL = "https://citeguild.com"
    settings.BLOG_POSTS_DIR = Path(__file__).parent / "posts"
    post = get_blog_post("claude-cite-index")

    assert len(post.description) <= 155
    assert {item["@type"] for item in blog_post_schema(post)["@graph"]} == {
        "BlogPosting",
        "BreadcrumbList",
        "FAQPage",
        "HowTo",
    }
    for question, answer in post.faqs:
        assert f"### {question}\n\n{answer}" in post.content

    post_path = reverse("blog_post", kwargs={"slug": post.slug})
    rendered = client.get(post_path).content.decode()
    for anchor in re.findall(r"\]\(#([a-z-]+)\)", post.content):
        assert f'id="{anchor}"' in rendered
    # A browser would hide a tag that is not escaped, which is what the guide is about.
    assert not re.search(r"</?cite\b", post.html)
    assert "data-citation-checker" in rendered
    for slug in ("ai-citation-markers", "claude-fact-check-skill"):
        assert f"]({post_path})" in get_blog_post(slug).content
    assert post_path in client.get("/llms.txt").content.decode()


@pytest.mark.parametrize(
    ("draft", "clean"),
    [
        ('<cite index="10-1">Rose.</cite> End.', "Rose. [NEEDS SOURCE] End."),
        ('<cite name="4" index="4-1,5-2:3">Two\nlines</cite>.', "Two\nlines [NEEDS SOURCE]."),
        (r'"<cite index=\"3-16\">Rose.</cite>"', '"Rose. [NEEDS SOURCE]"'),
        ("He wrote <cite>A Book</cite>.", "He wrote <cite>A Book</cite>."),
        ('<cite data-index="3">A Book</cite>', '<cite data-index="3">A Book</cite>'),
        ('<CITE INDEX="1-1">Rose.</CITE>', "Rose. [NEEDS SOURCE]"),
    ],
)
def test_published_claude_cite_commands(tmp_path, draft, clean):
    """Run the exact commands printed in the guide."""
    commands = re.findall(r"```bash\n(.*?)\n```", _claude_cite_guide(), re.S)
    count, folder, remove, gate = commands
    (tmp_path / "draft.md").write_text(draft, encoding="utf-8")

    def run(command):
        return subprocess.run(
            ["bash", "-c", command], cwd=tmp_path, capture_output=True, text=True, check=False
        )

    tagged = draft != clean
    found = run(count.replace("curl -s https://example.com/your-page", "cat draft.md"))
    assert found.stdout.strip() == str(int(tagged))
    assert ("draft.md:1:" in run(folder).stdout) is tagged
    assert ("go on" in run(f"{gate}\necho go on").stdout) is not tagged
    assert "go on" not in run(f"{gate}\necho go on".replace("draft.md", "missing.md")).stdout
    assert run(remove).returncode == 0
    assert (tmp_path / "draft.clean.md").read_text(encoding="utf-8") == clean
    assert (tmp_path / "draft.md").read_text(encoding="utf-8") == draft


def test_published_claude_cite_function():
    source = re.search(r"```python\n(.*?)\n```", _claude_cite_guide(), re.S).group(1)
    published = {}
    exec(source, published)  # noqa: S102

    def result(name):
        return {
            "type": "web_search_result",
            "title": f"Page [{name}]",
            "url": f"https://e.org/{name}_(x)",
        }

    def search(content):
        return {"type": "web_search_tool_result", "tool_use_id": "s", "content": content}

    messages = [
        {"role": "user", "content": "How many visitors?"},
        {"role": "assistant", "content": [search([result("a"), result("b")])]},
        {"role": "user", "content": [{"type": "text", "text": "And now?"}]},
        {
            "role": "assistant",
            "content": [
                search({"type": "web_search_tool_result_error", "error_code": "unavailable"}),
                search([result("c")]),
            ],
        },
    ]
    results = published["search_results"](messages)
    assert [page["url"][-5] for page in results] == ["a", "b", "c"]

    link = published["link_cites"]
    page_c = "[Page c](<https://e.org/c_(x)>)"
    page_a = "[Page a](<https://e.org/a_(x)>)"
    assert link('<cite index="3-1">Rose</cite>.', results) == f"Rose ({page_c})."
    assert link('<cite index="3-1,3-2,1-4:6">Rose</cite>', results) == f"Rose ({page_c}, {page_a})"
    for unknown in ("0-1", "4-1", "x"):
        assert link(f'<cite index="{unknown}">Rose</cite>', results) == "Rose (NEEDS SOURCE)"
    assert link("<cite>A Book</cite>", results) == "<cite>A Book</cite>"
    # An unclosed tag must not take the words or the closing tag of the next one.
    unclosed = '<cite index="1-1">Rose. '
    assert link(f"{unclosed}<cite>A Book</cite>", results) == f"{unclosed}<cite>A Book</cite>"
    assert link(f'{unclosed}<cite index="3-1">Fell</cite>', results) == f"{unclosed}Fell ({page_c})"
