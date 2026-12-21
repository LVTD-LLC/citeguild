from datetime import date
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib import sitemaps
from django.urls import reverse

from apps.pages.services import SAAS_LINK_BUILDING_UPDATED_AT, list_blog_posts


def public_site_url():
    return settings.SITE_URL.rstrip("/")


class ConfiguredSite:
    """Sitemap site object backed by SITE_URL instead of django_site defaults."""

    def __init__(self):
        parsed_url = urlsplit(public_site_url())
        self.domain = parsed_url.netloc
        self.name = self.domain


def configured_sitemap_protocol():
    parsed_url = urlsplit(public_site_url())
    return parsed_url.scheme or "https"


class ConfiguredSitemapMixin:
    """Render sitemap URLs from SITE_URL, not the mutable django_site row."""

    def get_urls(self, page=1, site=None, protocol=None):
        return super().get_urls(
            page=page,
            site=ConfiguredSite(),
            protocol=configured_sitemap_protocol(),
        )


class StaticViewSitemap(ConfiguredSitemapMixin, sitemaps.Sitemap):
    """Generate Sitemap for the site"""

    priority = 0.9

    def items(self):
        """Identify items that will be in the Sitemap

        Returns:
            List: urlNames that will be in the Sitemap
        """
        return [
            "landing",
            "privacy_policy",
            "terms_of_service",
            "pricing",
            "waitlist",
            "saas_link_building",
            "blog_posts",
        ]

    def lastmod(self, item):
        if item == "landing":
            return date(2026, 11, 10)
        if item == "pricing":
            return date(2026, 11, 17)
        return SAAS_LINK_BUILDING_UPDATED_AT if item == "saas_link_building" else None

    def location(self, item):
        """Get location for each item in the Sitemap

        Args:
            item (str): Item from the items function

        Returns:
            str: Url for the sitemap item
        """
        return reverse(item)


class BlogSitemap(ConfiguredSitemapMixin, sitemaps.Sitemap):
    priority = 0.85
    changefreq = "monthly"

    def items(self):
        return list_blog_posts()

    def location(self, item):
        return item.get_absolute_url()

    def lastmod(self, item):
        return item.updated_at


sitemaps = {
    "static": StaticViewSitemap,
    "blog": BlogSitemap,
}
