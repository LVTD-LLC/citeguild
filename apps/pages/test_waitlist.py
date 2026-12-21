import pytest
from django.core.cache import cache
from django.urls import reverse

from apps.core import waitlist
from apps.core.models import WaitlistEntry

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_cache_and_stub_queue(monkeypatch):
    cache.clear()
    queued = []
    monkeypatch.setattr(waitlist, "async_task", lambda *args, **kwargs: queued.append(args))
    yield queued
    cache.clear()


def test_waitlist_page_shows_form_and_is_indexable(client):
    response = client.get(reverse("waitlist"))

    content = response.content.decode()
    assert response.status_code == 200
    assert content.count("<h1") == 1
    assert 'name="email"' in content
    assert "Join the waitlist" in content
    assert "noindex" not in content
    assert reverse("account_signup") not in content


def test_waitlist_request_is_stored_and_admin_is_notified(client, _clear_cache_and_stub_queue):
    response = client.post(
        reverse("waitlist"),
        {
            "email": "  Reader@Example.com ",
            "name": "Ada",
            "site_url": "example.com/blog",
            "note": "I publish Django guides.",
        },
    )

    assert response.status_code == 302
    assert response["Location"] == f"{reverse('waitlist')}?joined=1"
    entry = WaitlistEntry.objects.get()
    assert entry.email == "reader@example.com"
    assert entry.name == "Ada"
    assert entry.site_url == "https://example.com/blog"
    assert entry.invited_at is None
    assert _clear_cache_and_stub_queue == [
        ("apps.core.waitlist.notify_admin_of_waitlist_entry", entry.id)
    ]

    confirmation = client.get(response["Location"]).content.decode()
    assert "You're on the list." in confirmation
    assert 'name="email"' not in confirmation


def test_repeat_request_does_not_duplicate_or_reveal_membership(
    client, _clear_cache_and_stub_queue
):
    WaitlistEntry.objects.create(email="reader@example.com", note="first note")

    response = client.post(
        reverse("waitlist"), {"email": "reader@example.com", "name": "Ada", "note": "second"}
    )

    assert response.status_code == 302
    entry = WaitlistEntry.objects.get()
    assert entry.name == "Ada"
    assert entry.note == "first note"
    assert _clear_cache_and_stub_queue == []


def test_invalid_email_is_rejected_with_a_visible_error(client):
    response = client.post(reverse("waitlist"), {"email": "not-an-email"})

    assert response.status_code == 200
    assert "Enter a valid email address." in response.content.decode()
    assert not WaitlistEntry.objects.exists()


def test_honeypot_submission_is_dropped_silently(client, _clear_cache_and_stub_queue):
    response = client.post(
        reverse("waitlist"), {"email": "bot@example.com", "website": "https://spam.example"}
    )

    assert response.status_code == 302
    assert not WaitlistEntry.objects.exists()
    assert _clear_cache_and_stub_queue == []


def test_waitlist_requests_are_rate_limited_per_client(client):
    for number in range(waitlist.WAITLIST_RATE_LIMIT):
        assert (
            client.post(reverse("waitlist"), {"email": f"r{number}@example.com"}).status_code == 302
        )

    response = client.post(reverse("waitlist"), {"email": "one-too-many@example.com"})

    assert response.status_code == 429
    assert WaitlistEntry.objects.count() == waitlist.WAITLIST_RATE_LIMIT


def test_admin_notification_contains_the_request(monkeypatch):
    sent = []
    monkeypatch.setattr(
        waitlist,
        "send_admin_notification",
        lambda subject, message: sent.append((subject, message)),
    )
    entry = WaitlistEntry.objects.create(email="reader@example.com", note="Hello there")

    assert waitlist.notify_admin_of_waitlist_entry(entry.id) == "sent"
    assert waitlist.notify_admin_of_waitlist_entry(entry.id + 1) == "missing"
    assert "reader@example.com" in sent[0][1]
    assert "Hello there" in sent[0][1]


@pytest.mark.parametrize("route", ["landing", "pricing", "saas_link_building", "account_login"])
def test_public_pages_send_newcomers_to_the_waitlist_not_signup(client, route):
    content = client.get(reverse(route)).content.decode()

    assert reverse("waitlist") in content
    assert f'href="{reverse("account_signup")}"' not in content


def test_signup_stays_reachable_by_direct_link_without_an_invitation(client):
    response = client.get(reverse("account_signup"))

    assert response.status_code == 200
    assert "invitation" not in response.content.decode().lower()
