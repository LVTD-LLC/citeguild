import logging
from dataclasses import dataclass

from django.conf import settings
from django.core.cache import cache
from django_q.tasks import async_task

from apps.core.models import WaitlistEntry
from apps.core.notifications import send_admin_notification

logger = logging.getLogger(__name__)

WAITLIST_RATE_LIMIT = 5
WAITLIST_RATE_WINDOW_SECONDS = 60 * 60


@dataclass(frozen=True)
class WaitlistResult:
    entry: WaitlistEntry | None
    created: bool


def client_rate_limited(client_key: str) -> bool:
    """Allow a handful of requests per client per hour; fail open if the cache is down."""
    if not client_key:
        return False
    cache_key = f"waitlist-rate:{client_key}"
    try:
        if cache.add(cache_key, 1, timeout=WAITLIST_RATE_WINDOW_SECONDS):
            return False
        return cache.incr(cache_key) > WAITLIST_RATE_LIMIT
    except Exception:
        return False


def join_waitlist(
    *, email: str, name: str = "", site_url: str = "", note: str = ""
) -> WaitlistResult:
    """Record one entry per email. A repeat request fills in details left blank earlier."""
    entry, created = WaitlistEntry.objects.get_or_create(
        email=email,
        defaults={"name": name, "site_url": site_url, "note": note},
    )
    if not created:
        changed = []
        for field, value in (("name", name), ("site_url", site_url), ("note", note)):
            if value and not getattr(entry, field):
                setattr(entry, field, value)
                changed.append(field)
        if changed:
            entry.save(update_fields=[*changed, "updated_at"])
    logger.info(
        "waitlist.join.completed",
        extra={
            "event.name": "waitlist.join.completed",
            "waitlist_entry_id": entry.id,
            "entry.created": created,
            "outcome": "success",
        },
    )
    if created:
        _queue_admin_notification(entry.id)
    return WaitlistResult(entry=entry, created=created)


def _queue_admin_notification(entry_id: int) -> None:
    try:
        async_task("apps.core.waitlist.notify_admin_of_waitlist_entry", entry_id)
    except Exception as exc:
        logger.warning(
            "waitlist.notification.queued",
            extra={
                "event.name": "waitlist.notification.queued",
                "waitlist_entry_id": entry_id,
                "outcome": "failure",
                "error.type": exc.__class__.__name__,
            },
        )


def notify_admin_of_waitlist_entry(entry_id: int) -> str:
    entry = WaitlistEntry.objects.filter(id=entry_id).first()
    if entry is None:
        return "missing"
    lines = [
        f"Email: {entry.email}",
        f"Name: {entry.name or '—'}",
        f"Site: {entry.site_url or '—'}",
        "",
        entry.note or "(no note)",
        "",
        f"{settings.SITE_URL.rstrip('/')}/admin/core/waitlistentry/{entry.id}/change/",
    ]
    send_admin_notification("New CiteGuild waitlist request", "\n".join(lines))
    return "sent"
