from django.contrib.syndication.views import Feed
from django.urls import reverse
from django.utils.feedgenerator import Rss201rev2Feed

from apps.pages.services import (
    BLOG_DESCRIPTION,
    BLOG_TITLE,
    blog_index_url,
    build_absolute_public_url,
    list_blog_posts,
)

BLOG_FEED_ITEM_LIMIT = 20


def blog_feed_url() -> str:
    return build_absolute_public_url(reverse("blog_feed"))


def feed_blog_posts():
    """Indexable posts only, newest first."""
    return [post for post in list_blog_posts() if "noindex" not in post.robots.lower()][
        :BLOG_FEED_ITEM_LIMIT
    ]


class BlogFeed(Feed):
    """RSS 2.0 feed of public blog posts.

    Every URL is absolute and built from SITE_URL, so the feed never depends on
    the mutable django_site row or on the request host.
    """

    feed_type = Rss201rev2Feed
    title = BLOG_TITLE
    description = BLOG_DESCRIPTION
    language = "en"

    def link(self):
        return blog_index_url()

    def feed_url(self):
        return blog_feed_url()

    def items(self):
        return feed_blog_posts()

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.description

    def item_link(self, item):
        return item.canonical_url

    def item_guid(self, item):
        return item.canonical_url

    item_guid_is_permalink = True

    def item_pubdate(self, item):
        return item.published_at

    def item_updateddate(self, item):
        return item.updated_at

    def item_author_name(self, item):
        return item.author

    def item_categories(self, item):
        return item.topics
