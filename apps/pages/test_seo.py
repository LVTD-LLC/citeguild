import re

import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

PRIVATE_PREFIXES = ("/home", "/settings", "/sites/", "/admin-panel", "/api/", "/mcp/")
AI_CRAWLERS = ("GPTBot", "OAI-SearchBot", "ClaudeBot", "PerplexityBot", "Google-Extended")


def test_robots_txt_welcomes_ai_crawlers_and_hides_private_routes(client, settings):
    settings.SITE_URL = "https://citeguild.example"

    response = client.get(reverse("robots_txt"))

    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/plain")
    content = response.content.decode()
    for crawler in AI_CRAWLERS:
        assert f"User-agent: {crawler}" in content
    for prefix in PRIVATE_PREFIXES:
        assert f"Disallow: {prefix}" in content
    assert "Disallow: /blog" not in content
    assert "Sitemap: https://citeguild.example/sitemap.xml" in content


def test_llms_txt_summarizes_the_product_with_absolute_public_links(client, settings):
    settings.SITE_URL = "https://citeguild.example"

    response = client.get(reverse("llms_txt"))

    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/plain")
    content = response.content.decode()
    assert content.startswith("# CiteGuild\n")
    assert "early access through a waitlist" in content
    assert "does not guarantee backlinks" in content
    links = re.findall(r"\]\((\S+?)\)", content)
    assert len(links) >= 15
    assert all(link.startswith("https://citeguild.example/") for link in links)


def test_long_form_palette_overrides_the_typography_defaults(settings):
    """`prose` sets light-only colors, so the tokens must come after it for dark mode."""
    css = (settings.BASE_DIR / "frontend/src/styles/index.css").read_text()
    rule = css.split("  .app-prose {", 1)[1].split("\n  }", 1)[0]

    assert rule.index("@apply prose") < rule.index("--tw-prose-body:")
    assert "@apply prose" not in rule[rule.index("--tw-prose-body:") :]


def test_llms_txt_links_resolve_to_public_pages(client):
    content = client.get(reverse("llms_txt")).content.decode()
    paths = {re.sub(r"^https?://[^/]+", "", link) for link in re.findall(r"\]\((\S+?)\)", content)}

    for path in sorted(paths):
        assert client.get(path).status_code == 200, path


def test_landing_page_carries_social_metadata_and_faq_markup(client, settings):
    settings.SITE_URL = "https://citeguild.example"

    content = client.get(reverse("landing")).content.decode()

    assert content.count("<h1") == 1
    assert '<link rel="canonical" href="https://citeguild.example/" />' in content
    assert '<meta property="og:site_name" content="CiteGuild" />' in content
    assert '<meta name="twitter:card" content="summary_large_image" />' in content
    description = re.search(r'<meta name="description" content="([^"]+)"', content)
    assert description is not None
    assert 100 <= len(description.group(1)) <= 155
    assert 'itemtype="https://schema.org/FAQPage"' in content
    assert content.count('itemtype="https://schema.org/Question"') >= 5
    assert "https://fonts.googleapis.com" not in content
    assert "cdn.jsdelivr.net" not in content
