import logging
from unittest.mock import patch

import pytest
from allauth.account.models import EmailAddress
from django.core.exceptions import PermissionDenied
from django.test import override_settings
from django.urls import reverse

from apps.core.models import Project
from apps.core.projects import ProjectService
from apps.core.sitemap_submission import (
    SitemapDocumentKind,
    SitemapSubmissionError,
    SitemapSubmissionErrorCode,
    SitemapValidation,
)
from apps.core.tests.test_article_embeddings import create_article


def subscribe(profile):
    profile.stripe_subscription_status = "active"
    profile.stripe_customer_id = "cus_test"
    profile.save(update_fields=["stripe_subscription_status", "stripe_customer_id", "updated_at"])


@pytest.mark.django_db
class TestHomeView:
    @pytest.fixture(autouse=True)
    def valid_sitemap(self, monkeypatch):
        monkeypatch.setattr(
            "apps.core.sitemap_submission.validate_sitemap",
            lambda *args, **kwargs: SitemapValidation(SitemapDocumentKind.URL_SET),
        )

    def test_home_view_status_code(self, auth_client):
        url = reverse("home")
        response = auth_client.get(url)
        assert response.status_code == 200

    def test_home_view_uses_correct_template(self, auth_client):
        url = reverse("home")
        response = auth_client.get(url)
        assert "pages/home.html" in [t.name for t in response.templates]

    def test_authenticated_shell_uses_plain_navigation_without_visual_shortcuts(self, auth_client):
        content = auth_client.get(reverse("home")).content.decode()

        assert 'aria-label="Homepage"' in content
        assert ">Sites</a>" in content
        assert ">Docs</a>" in content
        assert ">Settings</a>" in content
        assert 'aria-current="page"' in content
        assert "shortcut-kbd" not in content
        assert 'data-shortcut-key="h"' in content
        assert 'data-shortcut-key="s"' in content

    def test_home_view_includes_copyable_agent_prompt(self, auth_client, profile):
        subscribe(profile)
        ProjectService.create(
            owner=profile,
            name="Ready for agents",
            sitemap_url="https://agents.example/sitemap.xml",
        )
        api_key = profile.rotate_api_key()
        url = reverse("home")
        response = auth_client.get(url)
        content = response.content.decode()

        assert response.status_code == 200
        assert content.index("Connect an AI agent") < content.index('id="site-list-heading"')
        assert "Prompt preview (API key hidden)" in content
        assert "data-copy-button" in content
        assert 'data-copy-method="POST"' in content
        assert "data-copy-csrf-token" in content
        assert "https://github.com/LVTD-LLC/citeguild-skills" in content
        assert reverse("agent_setup_prompt") in content
        assert "Hidden — copied securely" in content
        assert api_key not in content
        assert "?api_key=" not in content

    def test_agent_setup_prompt_endpoint_returns_full_key_without_caching(
        self,
        auth_client,
        profile,
    ):
        api_key = profile.get_api_key()

        response = auth_client.post(reverse("agent_setup_prompt"))

        assert response.status_code == 200
        assert response.json()["prompt"] == (
            "You can refer to CiteGuild skills that live in "
            "https://github.com/LVTD-LLC/citeguild-skills. "
            f"Your CiteGuild API key is {api_key}."
        )
        assert response.headers["Cache-Control"] == "no-store, private"
        assert response.headers["Pragma"] == "no-cache"
        assert "Cookie" in response.headers["Vary"]

    def test_agent_setup_prompt_endpoint_requires_login(self, client):
        response = client.post(reverse("agent_setup_prompt"))

        assert response.status_code == 302
        assert reverse("account_login") in response.headers["Location"]

    def test_agent_setup_prompt_endpoint_rejects_get(self, auth_client):
        response = auth_client.get(reverse("agent_setup_prompt"))

        assert response.status_code == 405

    def test_agent_setup_prompt_endpoint_rotates_legacy_hash_only_key(
        self,
        auth_client,
        profile,
    ):
        legacy_key = profile.get_api_key()
        profile.api_key_ciphertext = ""
        profile.save(update_fields=["api_key_ciphertext", "updated_at"])

        response = auth_client.post(reverse("agent_setup_prompt"))

        profile.refresh_from_db()
        new_api_key = profile.get_api_key()
        assert response.status_code == 200
        assert new_api_key is not None
        assert new_api_key != legacy_key
        assert new_api_key in response.json()["prompt"]
        assert not profile.check_api_key(legacy_key)

    def test_home_view_shows_agent_prompt_before_first_site_exists(self, auth_client, profile):
        subscribe(profile)

        content = auth_client.get(reverse("home")).content.decode()

        assert "Connect an AI agent" in content
        assert "data-copy-button" in content
        assert content.index("Connect an AI agent") < content.index("No sites yet")

    def test_failed_site_shows_owner_scoped_manual_retry(self, auth_client, profile):
        subscribe(profile)
        project = ProjectService.create(
            owner=profile,
            name="Needs retry",
            sitemap_url="https://retry.example/sitemap.xml",
        )
        project.last_error_code = "fetch_failed"
        project.save(update_fields=["last_error_code", "updated_at"])

        content = auth_client.get(reverse("home")).content.decode()

        assert "Last sync failed: fetch_failed" in content
        assert "Retry sync" in content
        assert reverse("retry_site_sync", args=[project.uuid]) in content

    def test_dashboard_shows_inactive_article_counts_and_reasons(self, auth_client, profile):
        subscribe(profile)
        article = create_article(profile)
        article.state = "inactive"
        article.inactivity_reason = "http_410"
        article.save(update_fields=["state", "inactivity_reason", "updated_at"])

        content = auth_client.get(reverse("home")).content.decode()

        assert "1 inactive in history" in content
        assert "1 unavailable" in content

    def test_retry_site_sync_queues_owner_site(self, auth_client, profile):
        subscribe(profile)
        project = ProjectService.create(
            owner=profile,
            name="Retry",
            sitemap_url="https://retry.example/sitemap.xml",
        )

        with patch("apps.core.views.retry_project_sync") as retry:
            retry.return_value.uuid = project.uuid
            response = auth_client.post(reverse("retry_site_sync", args=[project.uuid]))

        assert response.status_code == 302
        assert response.url == reverse("home")
        retry.assert_called_once_with(owner=profile, project_uuid=project.uuid)

    def test_free_user_sees_add_site_form(self, auth_client):
        response = auth_client.get(reverse("home"))
        content = response.content.decode()

        assert "No sites yet" in content
        assert "Your sites" in content
        assert "Subscribe for $10/month" not in content
        assert 'x-ref="addSiteDialog"' in content
        guide_url = reverse("blog_post", kwargs={"slug": "find-sources-ai-writing"})
        cli_url = reverse("docs_page", kwargs={"category": "features", "page": "cli"})
        assert f'href="{guide_url}#search-with-an-agent"' in content
        assert f'href="{cli_url}"' in content
        assert "without adding a site of your own" in content
        guide = auth_client.get(guide_url)
        assert guide.status_code == 200
        assert 'id="search-with-an-agent"' in guide.content.decode()
        assert auth_client.get(cli_url).status_code == 200

    def test_legacy_checkout_return_does_not_gate_access(self, auth_client):
        response = auth_client.get(reverse("home"), {"payment": "success"})

        assert "Your sites" in response.content.decode()
        assert "Confirming your subscription" not in response.content.decode()

    def test_subscribed_user_sees_empty_state_and_accessible_add_site_form(
        self, auth_client, profile
    ):
        subscribe(profile)

        response = auth_client.get(reverse("home"))
        content = response.content.decode()

        assert "No sites yet" in content
        assert content.count("data-open-add-site") == 1
        assert 'x-ref="addSiteDialog"' in content
        assert 'id="id_name"' not in content
        assert 'for="id_sitemap_url"' in content
        assert ':aria-busy="submitting.toString()"' in content
        assert "infer the site name" in content

    def test_subscribed_user_can_add_site_from_dashboard(self, auth_client, profile):
        subscribe(profile)

        response = auth_client.post(
            reverse("home"),
            {"sitemap_url": "https://EXAMPLE.com/sitemap.xml"},
            follow=True,
        )

        assert response.status_code == 200
        assert "example.com was validated and queued" in response.content.decode()
        project = Project.objects.get(owner=profile)
        assert project.name == "example.com"
        assert project.normalized_host == "example.com"

    def test_free_user_can_post_site(self, auth_client):
        response = auth_client.post(
            reverse("home"),
            {"sitemap_url": "https://blocked.example/sitemap.xml"},
        )

        assert response.status_code == 302
        assert response.url == reverse("home")
        assert Project.objects.exists()

    @patch("apps.core.views.SitemapSubmissionService.submit", side_effect=PermissionDenied)
    def test_account_disabled_race_is_logged(self, create_project, auth_client, profile, caplog):
        subscribe(profile)

        with caplog.at_level(logging.WARNING, logger="apps.core.views"):
            response = auth_client.post(
                reverse("home"),
                {"sitemap_url": "https://race.example/sitemap.xml"},
                follow=True,
            )

        create_project.assert_called_once()
        assert response.redirect_chain[0][0] == reverse("pricing")
        assert "account is inactive" in response.content.decode()
        record = next(item for item in caplog.records if item.msg == "project.create.completed")
        assert record.__dict__["operation.status"] == "account_became_inactive"
        assert record.outcome == "failure"

    def test_temporary_sitemap_failure_is_visible_and_retryable(
        self, auth_client, profile, monkeypatch
    ):
        subscribe(profile)
        monkeypatch.setattr(
            "apps.core.sitemap_submission.validate_sitemap",
            lambda *args, **kwargs: (_ for _ in ()).throw(
                SitemapSubmissionError(
                    SitemapSubmissionErrorCode.TEMPORARY_FETCH,
                    retryable=True,
                )
            ),
        )

        response = auth_client.post(
            reverse("home"),
            {"sitemap_url": "https://temporary.example/sitemap.xml"},
        )

        assert response.status_code == 503
        assert "could not be reached right now. Try again" in response.content.decode()
        assert not Project.objects.filter(name="Temporary").exists()

    def test_site_list_is_owner_scoped(self, auth_client, profile, django_user_model):
        subscribe(profile)
        ProjectService.create(
            owner=profile, name="Mine", sitemap_url="https://mine.example/sitemap.xml"
        )
        other = django_user_model.objects.create_user(username="other-dashboard", password="test")
        subscribe(other.profile)
        ProjectService.create(
            owner=other.profile,
            name="Other private site",
            sitemap_url="https://other.example/sitemap.xml",
        )

        content = auth_client.get(reverse("home")).content.decode()

        assert "Mine" in content
        assert "Other private site" not in content

    def test_subscribed_user_can_rename_own_site(self, auth_client, profile):
        subscribe(profile)
        project = ProjectService.create(
            owner=profile,
            name="example.com",
            sitemap_url="https://example.com/sitemap.xml",
        )

        response = auth_client.post(
            reverse("rename_site", args=[project.uuid]),
            {"name": "Example Journal"},
            follow=True,
        )

        assert response.status_code == 200
        assert "Site name updated" in response.content.decode()
        project.refresh_from_db()
        assert project.name == "Example Journal"

    def test_user_cannot_rename_another_accounts_site(
        self, auth_client, profile, django_user_model
    ):
        subscribe(profile)
        other = django_user_model.objects.create_user(username="other-site-owner", password="test")
        subscribe(other.profile)
        project = ProjectService.create(
            owner=other.profile,
            name="Private site",
            sitemap_url="https://private-site.example/sitemap.xml",
        )

        response = auth_client.post(
            reverse("rename_site", args=[project.uuid]),
            {"name": "Changed"},
        )

        assert response.status_code == 404
        project.refresh_from_db()
        assert project.name == "Private site"

    def test_duplicate_site_error_is_clear_and_does_not_create_a_second_row(
        self, auth_client, profile
    ):
        subscribe(profile)
        ProjectService.create(
            owner=profile, name="Existing", sitemap_url="https://example.com/sitemap.xml"
        )

        response = auth_client.post(
            reverse("home"),
            {"sitemap_url": "https://EXAMPLE.com/other.xml"},
        )

        assert response.status_code == 400
        assert "already belongs to a CiteGuild project" in response.content.decode()
        assert Project.objects.count() == 1

    def test_rotate_api_key_stores_hash_and_shows_key_once(self, auth_client, profile):
        with patch("apps.core.views.track_funnel_event") as track:
            response = auth_client.post(reverse("rotate_api_key"), follow=True)
        content = response.content.decode()
        profile.refresh_from_db()

        assert response.status_code == 200
        assert profile.api_key_prefix
        assert profile.api_key_hash
        assert profile.api_key_hash not in content
        assert "Copy this key now" in content
        assert profile.api_key_prefix in content
        assert track.call_args.args[1] == "citeguild_agent_credential_created"
        assert track.call_args.args[2] == {"credential_kind": "api_key", "rotation": True}

        response = auth_client.get(reverse("settings"))
        content = response.content.decode()

        assert "Copy this key now" not in content
        assert profile.api_key_prefix in content

    def test_settings_profile_form_cannot_change_login_email_directly(self, auth_client, user):
        original_email = user.email
        submitted_email = "submitted-change@example.com"
        EmailAddress.objects.update_or_create(
            user=user,
            email=original_email,
            defaults={"primary": True, "verified": True},
        )

        response = auth_client.post(
            reverse("settings"),
            data={
                "first_name": "Ada",
                "last_name": "Lovelace",
                "email": submitted_email,
            },
        )

        assert response.status_code == 302
        user.refresh_from_db()
        assert user.first_name == "Ada"
        assert user.last_name == "Lovelace"
        assert user.email == original_email
        assert not EmailAddress.objects.filter(user=user, email=submitted_email).exists()


@override_settings(SITE_URL="http://example.com")
def test_build_absolute_public_url_upgrades_non_local_http():
    from apps.core.views import build_absolute_public_url

    assert build_absolute_public_url("/api/user") == "https://example.com/api/user"


@override_settings(SITE_URL="http://notlocalhost.example")
def test_build_absolute_public_url_does_not_treat_hostname_substrings_as_local():
    from apps.core.views import build_absolute_public_url

    assert build_absolute_public_url("/api/user") == "https://notlocalhost.example/api/user"


@override_settings(SITE_URL="http://localhost:8000")
def test_build_absolute_public_url_preserves_localhost_http():
    from apps.core.views import build_absolute_public_url

    assert build_absolute_public_url("/api/user") == "http://localhost:8000/api/user"


def test_agent_setup_prompt_contains_only_skills_repository_and_api_key():
    from apps.core.views import build_agent_setup_prompt

    api_key = "ak_test.secret-value"
    prompt = build_agent_setup_prompt(api_key)

    assert prompt == (
        "You can refer to CiteGuild skills that live in "
        "https://github.com/LVTD-LLC/citeguild-skills. "
        f"Your CiteGuild API key is {api_key}."
    )


@override_settings(SITE_URL="https://citeguild.example")
def test_agent_instructions_link_official_plugin_installation(client):
    response = client.get("/AGENTS.md")
    content = response.content.decode()

    assert response.status_code == 200
    assert "https://github.com/LVTD-LLC/citeguild-skills" in content
    assert "https://github.com/LVTD-LLC/citeguild-skills#install-for-chatgpt-and-codex" in content
    assert "codex plugin marketplace add LVTD-LLC/citeguild-skills" in content
    assert "codex plugin add citeguild@citeguild-skills" in content
