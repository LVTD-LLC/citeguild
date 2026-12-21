import json
import re
import time
from html import unescape
from pathlib import Path
from zipfile import ZipFile

import pytest
from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
from allauth.socialaccount.models import SocialAccount
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.contrib.staticfiles import finders
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_landing_page_uses_citeguild_logo_for_navigation_and_favicon(client):
    response = client.get(reverse("landing"))

    assert response.status_code == 200
    content = response.content.decode()
    logo_url = "/static/images/citeguild-logo.svg"
    assert f'href="{logo_url}"' in content
    assert f'src="{logo_url}"' in content
    assert "data:image/svg+xml" not in content
    assert 'href="/static/images/citeguild-media-kit.zip"' in content
    for icon in ("favicon.ico", "favicon-32.png", "apple-touch-icon.png"):
        assert f'href="/static/images/{icon}"' in content
        assert finders.find(f"images/{icon}")


def test_media_kit_matches_site_artwork():
    images = Path(finders.find("images/citeguild-logo.svg")).parent
    with ZipFile(images / "citeguild-media-kit.zip") as kit:
        assert kit.read("logos/citeguild-logo.svg") == (images / "citeguild-logo.svg").read_bytes()
        for icon in ("favicon.ico", "favicon-32.png", "apple-touch-icon.png"):
            assert kit.read(f"icons/{icon}") == (images / icon).read_bytes()
        for card in (images / "meta").glob("*.png"):
            assert kit.read(f"meta/{card.name}") == card.read_bytes()


@pytest.mark.parametrize(
    ("route", "card"),
    [
        ("landing", "home"),
        ("pricing", "membership"),
        ("waitlist", "waitlist"),
        ("privacy_policy", "privacy"),
        ("terms_of_service", "terms"),
        ("saas_link_building", "saas"),
        ("uses", "technology"),
        ("blog_posts", "guides"),
    ],
)
def test_public_share_cards(client, settings, route, card):
    settings.SITE_URL = "https://canonical.example/"
    response = client.get(reverse(route))
    assert response.status_code == 200
    content = " ".join(response.content.decode().split())
    path = f"images/meta/{card}.png"
    assert finders.find(path)
    url = f"https://canonical.example/static/{path}"
    assert f'property="og:image" content="{url}"' in content
    assert f'name="twitter:image" content="{url}"' in content
    assert 'property="og:image:alt" content="CiteGuild.' in content
    assert 'name="twitter:image:alt" content="CiteGuild.' in content


def mark_password_reauthenticated(client, username):
    session = client.session
    session["account_authentication_methods"] = [
        {"method": "password", "at": time.time(), "username": username}
    ]
    session.save()


def test_landing_page_explains_source_discovery_and_backlink_outcome(client):
    response = client.get(reverse("landing"))

    assert response.status_code == 200
    content = response.content.decode()
    assert content.count("<h1") == 1
    assert "Where AI writing agents find sources worth" in content
    assert "earn backlinks without outreach or link swaps" in content
    assert "CiteGuild never inserts a link." in content
    assert "No guaranteed backlinks" in content
    assert 'aria-label="Homepage"' in content
    assert "citeguild-logo.svg" in content
    assert "data-uidotsh-pick=" not in content
    assert "https://ui.sh/ui-picker.js" not in content
    assert "Join the waitlist" in content
    assert "Start for Free" not in content
    assert "Get Started" not in content
    assert "The source desk for AI writing agents" not in content


def test_landing_page_exposes_feature_anchors_and_product_schema(client):
    response = client.get(reverse("landing"))

    assert response.status_code == 200
    content = response.content.decode()
    for anchor in (
        "how-it-works",
        "article-indexing",
        "agent-retrieval",
        "citation-observation",
        "membership",
    ):
        assert f'id="{anchor}"' in content

    match = re.search(r'<script type="application/ld\+json">(.*?)</script>', content, re.DOTALL)
    assert match is not None
    schema = json.loads(match.group(1))
    graph = {item["@type"]: item for item in schema["@graph"]}
    assert set(graph) == {"Organization", "SoftwareApplication"}
    assert graph["SoftwareApplication"]["offers"] == {
        "@type": "Offer",
        "price": "0.00",
        "priceCurrency": "USD",
        "url": "https://testserver/pricing",
        "availability": "https://schema.org/InStock",
    }


def test_saas_link_building_page_meets_use_case_contract(client, settings):
    settings.SITE_URL = "https://citeguild.lvtd.dev"

    response = client.get(reverse("saas_link_building"))

    assert response.status_code == 200
    content = response.content.decode()
    visible_text = unescape(re.sub(r"<[^>]+>", " ", content))
    visible_words = re.findall(r"\b[\w’'-]+\b", visible_text)
    assert len(visible_words) >= 800
    assert content.count("<h1") == 1
    assert "SaaS link building without forced swaps." in content
    assert re.search(
        r'<link rel="canonical"\s+href="https://citeguild\.lvtd\.dev/for/saas-link-building"\s*/>',
        content,
    )
    description = re.search(r'<meta name="description"\s+content="([^"]+)"', content)
    assert description is not None
    assert 100 <= len(description.group(1)) <= 155
    assert content.count("https://citeguild.lvtd.dev/") >= 4
    assert "developers.google.com/search/docs/essentials/spam-policies" in content
    assert "developers.google.com/search/docs/fundamentals/creating-helpful-content" in content
    assert "developers.google.com/search/docs/crawling-indexing/qualify-outbound-links" in content

    match = re.search(r'<script type="application/ld\+json">(.*?)</script>', content, re.DOTALL)
    assert match is not None
    schema = json.loads(match.group(1))
    graph = {item["@type"]: item for item in schema["@graph"]}
    assert set(graph) == {"SoftwareApplication", "BreadcrumbList", "FAQPage"}
    assert graph["SoftwareApplication"]["url"].endswith("/for/saas-link-building")
    assert len(graph["FAQPage"]["mainEntity"]) == 7


def test_saas_source_example_has_matching_free_membership_and_content_dates(client, settings):
    from xml.etree import ElementTree

    settings.SITE_URL = "https://testserver"
    response = client.get(reverse("saas_link_building"))
    content = response.content.decode()
    match = re.search(r'<script type="application/ld\+json">(.*?)</script>', content, re.DOTALL)
    graph = json.loads(match.group(1))["@graph"]
    faq = next(item for item in graph if item["@type"] == "FAQPage")
    membership = next(
        item["acceptedAnswer"]["text"]
        for item in faq["mainEntity"]
        if item["name"] == "How do SaaS articles become searchable in CiteGuild?"
    )
    visible_html = re.sub(r"<script\b[^>]*>.*?</script>", "", content, flags=re.DOTALL)
    visible_text = " ".join(unescape(re.sub(r"<[^>]+>", " ", visible_html)).split())
    assert membership in visible_text
    assert "new members join through the waitlist" in membership
    assert "paid member" not in content.lower()
    assert 'id="worked-example"' in content
    assert "Stripe API v1 POST requests" in visible_text
    assert "That is a test plan, not a reported result." in visible_text
    assert "https://docs.stripe.com/api/idempotent_requests" in content
    assert f'href="{reverse("blog_post", args=["find-sources-ai-writing"])}"' in content
    worksheet_path = reverse("blog_post", args=["original-research-methods-template"])
    assert f'href="{worksheet_path}#methods-template"' in content
    worksheet = client.get(worksheet_path)
    assert worksheet.status_code == 200
    assert 'id="methods-template"' in worksheet.content.decode()
    sitemap_input = next(
        item["acceptedAnswer"]["text"]
        for item in faq["mainEntity"]
        if item["name"] == "Can I submit llms.txt instead of a sitemap?"
    )
    assert sitemap_input in visible_text
    assert 'href="#missing-from-sitemap"' in content
    assert content.count('id="missing-from-sitemap"') == 1
    assert "https://developer.yoast.com/features/xml-sitemaps/functional-specification/" in content
    assert "Not listed in the sitemap:" in visible_text
    assert "Listed, but not indexed in CiteGuild:" in visible_text
    assert "Marked Active in Pages, but missing from search:" in visible_text
    writer_guide = reverse("blog_post", args=["find-sources-ai-writing"])
    assert f'href="{writer_guide}#search-with-an-agent"' in content
    assert "https://ghost.org/help/post-settings/" in content
    assert "Do not remove a correct canonical" in visible_text
    assert 'href="#removed-from-sitemap"' in content
    assert content.count('id="removed-from-sitemap"') == 1
    assert "Missing from two consecutive checks:" in visible_text
    assert "Back in the sitemap within 30 days:" in visible_text
    assert "Still missing after 30 days:" in visible_text
    assert "Pages that are Inactive because they returned a 404" in visible_text
    removal = next(
        item["acceptedAnswer"]["text"]
        for item in faq["mainEntity"]
        if item["name"] == "What happens if I remove a page from my sitemap?"
    )
    assert removal in visible_text
    assert "30 days" in removal
    assert faq["dateModified"] == "2026-12-17"
    assert '<time datetime="2026-12-17">December 17, 2026</time>' in content

    sitemap = client.get(reverse("django.contrib.sitemaps.views.sitemap"))
    root = ElementTree.fromstring(sitemap.content)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    dates = {
        item.find("sm:loc", ns).text: item.find("sm:lastmod", ns)
        for item in root.findall("sm:url", ns)
    }
    target = next(url for url in dates if url.endswith("/for/saas-link-building"))
    assert dates[target].text == "2026-12-17"
    homepage = next(url for url in dates if url.rstrip("/").endswith("testserver"))
    assert dates[homepage].text == "2026-11-10"


def test_saas_link_building_page_has_two_public_inbound_links(client):
    target = reverse("saas_link_building")

    landing = client.get(reverse("landing")).content.decode()
    pricing = client.get(reverse("pricing")).content.decode()

    assert f'href="{target}"' in landing
    assert f'href="{target}"' in pricing


def test_uses_page_is_noindex(client):
    response = client.get(reverse("uses"))

    assert response.status_code == 200
    assert '<meta name="robots" content="noindex, follow" />' in " ".join(
        response.content.decode().split()
    )


def test_public_pages_share_the_selected_navigation_without_picker(client):
    response = client.get(reverse("pricing"))

    assert response.status_code == 200
    content = response.content.decode()
    assert 'aria-label="Homepage"' in content
    assert "citeguild-logo.svg" in content
    assert "Join the waitlist" in content
    assert ">Membership</a>" in content
    assert 'aria-current="page"' in content
    assert "https://ui.sh/ui-picker.js" not in content


def test_login_page_shows_passkey_option(client):
    response = client.get(reverse("account_login"))
    assert response.status_code == 200

    content = response.content.decode()
    assert "Sign in with a passkey" in content
    assert 'id="mfa_login"' in content
    assert "window.webauthnJSON.get(requestOptions)" in content
    assert "X-Requested-With" in content
    assert "allauth.webauthn.forms.loginForm" not in content


def test_signup_page_shows_passkey_signup_option(client):
    response = client.get(reverse("account_signup"))
    assert response.status_code == 200

    content = response.content.decode()
    assert "Username" not in content
    assert "Confirm Password" not in content
    assert "Cofirm Password" not in content
    assert "Sign up using a passkey" in content
    assert reverse("account_signup_by_passkey") in content


def test_public_policies_match_citeguild_indexing_and_editorial_behavior(client):
    terms = client.get(reverse("terms_of_service"))
    privacy = client.get(reverse("privacy_policy"))

    assert terms.status_code == 200
    assert privacy.status_code == 200
    terms_content = " ".join(terms.content.decode().split())
    privacy_content = " ".join(privacy.content.decode().split())
    assert "CiteGuild is free to use" in terms_content
    assert "does not guarantee a backlink" in terms_content
    assert "Membership never requires one member to link to another" in terms_content
    assert "Submit a site without authority" in terms_content
    assert "Public page text" in privacy_content
    assert "search results containing public titles, URLs, excerpts" in privacy_content
    assert "OpenRouter Privacy Policy" in privacy_content
    assert "[link]" not in privacy_content
    assert "[Any other" not in privacy_content


def test_passkey_signup_page_uses_app_styling(client):
    response = client.get(reverse("account_signup_by_passkey"))
    assert response.status_code == 200

    content = response.content.decode()
    assert "Create your account with a passkey" in content
    assert "Password" not in content
    assert "Continue with passkey" in content
    assert "Menu:" not in content


def test_login_page_uses_email_instead_of_username(client):
    response = client.get(reverse("account_login"))
    assert response.status_code == 200

    content = response.content.decode()
    assert 'placeholder="Email"' in content
    assert 'type="email"' in content
    assert 'placeholder="Username"' not in content


def test_signup_redirects_to_email_code_verification(client, monkeypatch, settings):
    sent_confirmations = []

    def fake_send_confirmation_mail(self, request, emailconfirmation, signup):
        sent_confirmations.append((emailconfirmation.email_address.email, signup))

    monkeypatch.setattr(
        "citeguild.adapters.CustomAccountAdapter.send_confirmation_mail",
        fake_send_confirmation_mail,
    )
    settings.POSTHOG_API_KEY = ""

    response = client.post(
        reverse("account_signup"),
        data={
            "email": "newuser@example.com",
            "password1": "strong-test-pass-123",
        },
    )

    assert response.status_code == 302
    assert response["Location"] == reverse("account_email_verification_sent")
    user = get_user_model().objects.get(email="newuser@example.com")
    assert user.username
    assert sent_confirmations == [("newuser@example.com", True)]
    verification = client.session["account_email_verification_code"]
    assert verification["email"] == "newuser@example.com"
    assert verification["code"]


def test_email_verification_code_page_uses_app_styling(client, monkeypatch, settings):
    def fake_send_confirmation_mail(self, request, emailconfirmation, signup):
        pass

    monkeypatch.setattr(
        "citeguild.adapters.CustomAccountAdapter.send_confirmation_mail",
        fake_send_confirmation_mail,
    )
    settings.POSTHOG_API_KEY = ""

    client.post(
        reverse("account_signup"),
        data={
            "email": "codeuser@example.com",
            "password1": "strong-test-pass-123",
        },
    )

    response = client.get(reverse("account_email_verification_sent"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Enter email verification code" in content
    assert 'autocomplete="one-time-code"' in content
    assert "Menu:" not in content


def test_passkey_signup_verifies_email_then_shows_styled_passkey_creation(
    client, monkeypatch, settings
):
    def fake_send_confirmation_mail(self, request, emailconfirmation, signup):
        pass

    monkeypatch.setattr(
        "citeguild.adapters.CustomAccountAdapter.send_confirmation_mail",
        fake_send_confirmation_mail,
    )
    settings.POSTHOG_API_KEY = ""

    signup_response = client.post(
        reverse("account_signup_by_passkey"),
        data={"email": "passkey-new@example.com"},
    )
    assert signup_response.status_code == 302
    assert signup_response["Location"] == reverse("account_email_verification_sent")

    code = client.session["account_email_verification_code"]["code"]
    verify_response = client.post(
        reverse("account_email_verification_sent"),
        data={"code": code},
    )

    assert verify_response.status_code == 302
    assert verify_response["Location"] == reverse("mfa_signup_webauthn")

    form_response = client.get(reverse("mfa_signup_webauthn"))
    assert form_response.status_code == 200
    content = form_response.content.decode()
    assert "Create your passkey" in content
    assert 'id="mfa_webauthn_signup"' in content
    assert "allauth.webauthn.forms.signupForm" in content
    assert "Menu:" not in content


def test_dashboard_does_not_show_email_confirmation_reminder(client):
    user = get_user_model().objects.create_user(
        username="unverified",
        email="unverified@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": False},
    )
    client.force_login(user)

    response = client.get(reverse("home"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Your email is not yet confirmed" not in content
    assert "No sites yet" in content
    assert "$10 monthly · no trial" not in content


def test_settings_requires_email_confirmation_before_passkey_setup(client):
    user = get_user_model().objects.create_user(
        username="settingsuser",
        email="settingsuser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": False},
    )
    client.force_login(user)

    response = client.get(reverse("settings"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Your email is not yet confirmed" in content
    assert "Confirm email to add passkey" in content
    assert "Add passkey" not in content
    assert reverse("mfa_add_webauthn") not in content


def test_settings_handles_users_without_allauth_email_address(client):
    user = get_user_model().objects.create_user(
        username="noemailaddress",
        email="noemailaddress@example.com",
        password="strong-test-pass-123",
    )
    client.force_login(user)

    response = client.get(reverse("settings"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Your email is not yet confirmed" in content
    assert "Confirm email to add passkey" in content
    assert "Add passkey" not in content
    assert reverse("mfa_add_webauthn") not in content


def test_settings_shows_passkey_setup_when_email_confirmed(client):
    user = get_user_model().objects.create_user(
        username="verifiedsettingsuser",
        email="verifiedsettingsuser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": True},
    )
    client.force_login(user)

    response = client.get(reverse("settings"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Your email is not yet confirmed" not in content
    assert "Confirm email to add passkey" not in content
    assert "Add passkey" in content
    assert "Account email" in content
    assert reverse("mfa_add_webauthn") in content
    assert reverse("account_email") in content


def test_settings_shows_passkey_manage_link_when_passkey_exists(client):
    user = get_user_model().objects.create_user(
        username="passkeyuser",
        email="passkeyuser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": True},
    )
    Authenticator.objects.create(
        user=user,
        type=Authenticator.Type.WEBAUTHN,
        data={"name": "Test passkey"},
    )
    client.force_login(user)

    response = client.get(reverse("settings"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "You have 1 passkey set up." in content
    assert "Manage passkeys" in content
    assert "Generate recovery codes" in content
    assert reverse("mfa_list_webauthn") in content
    assert reverse("mfa_generate_recovery_codes") in content


def test_settings_links_to_existing_recovery_codes(client):
    user = get_user_model().objects.create_user(
        username="recoverysettingsuser",
        email="recoverysettingsuser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": True},
    )
    Authenticator.objects.create(
        user=user,
        type=Authenticator.Type.WEBAUTHN,
        data={"name": "Test passkey"},
    )
    RecoveryCodes.activate(user)
    client.force_login(user)

    response = client.get(reverse("settings"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "View recovery codes" in content
    assert reverse("mfa_view_recovery_codes") in content


def test_mfa_index_uses_app_styling(client):
    user = get_user_model().objects.create_user(
        username="mfauser",
        email="mfauser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": True},
    )
    client.force_login(user)

    response = client.get(reverse("mfa_index"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Passkeys" in content
    assert "Add passkey" in content
    assert "Recovery codes" in content
    assert "Menu:" not in content


def test_mfa_index_links_to_recovery_code_generation_when_passkey_exists(client):
    user = get_user_model().objects.create_user(
        username="mfarecoveryuser",
        email="mfarecoveryuser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": True},
    )
    Authenticator.objects.create(
        user=user,
        type=Authenticator.Type.WEBAUTHN,
        data={"name": "Test passkey"},
    )
    client.force_login(user)

    response = client.get(reverse("mfa_index"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Generate codes" in content
    assert reverse("mfa_generate_recovery_codes") in content


def test_recovery_codes_generate_page_uses_app_styling_and_creates_codes(client):
    user = get_user_model().objects.create_user(
        username="generatecodesuser",
        email="generatecodesuser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": True},
    )
    Authenticator.objects.create(
        user=user,
        type=Authenticator.Type.WEBAUTHN,
        data={"name": "Test passkey"},
    )
    assert client.login(username="generatecodesuser", password="strong-test-pass-123")
    mark_password_reauthenticated(client, "generatecodesuser")

    response = client.get(reverse("mfa_generate_recovery_codes"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Generate recovery codes" in content
    assert "Recovery codes are the fallback for passkey-protected accounts." in content
    assert "Menu:" not in content

    response = client.post(reverse("mfa_generate_recovery_codes"))

    assert response.status_code == 302
    assert response["Location"] == reverse("mfa_view_recovery_codes")
    assert Authenticator.objects.filter(
        user=user,
        type=Authenticator.Type.RECOVERY_CODES,
    ).exists()


def test_recovery_codes_page_uses_app_styling(client):
    user = get_user_model().objects.create_user(
        username="viewcodesuser",
        email="viewcodesuser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": True},
    )
    RecoveryCodes.activate(user)
    assert client.login(username="viewcodesuser", password="strong-test-pass-123")
    mark_password_reauthenticated(client, "viewcodesuser")

    response = client.get(reverse("mfa_view_recovery_codes"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Recovery codes" in content
    assert "Download codes" in content
    assert "Generate new codes" in content
    assert reverse("mfa_download_recovery_codes") in content
    assert reverse("mfa_generate_recovery_codes") in content
    assert "Menu:" not in content


def test_recovery_codes_page_can_require_save_confirmation(client, settings):
    settings.MFA_RECOVERY_CODES_SHOW_ONCE = True
    user = get_user_model().objects.create_user(
        username="viewoncecodesuser",
        email="viewoncecodesuser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": True},
    )
    RecoveryCodes.activate(user)
    assert client.login(username="viewoncecodesuser", password="strong-test-pass-123")
    mark_password_reauthenticated(client, "viewoncecodesuser")

    response = client.get(reverse("mfa_view_recovery_codes"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "I have saved my recovery codes" in content
    assert "allauth.recoveryCodes.forms.viewForm" in content
    assert "Download codes" not in content


def test_webauthn_add_page_loads_styled_form_and_scripts(client):
    user = get_user_model().objects.create_user(
        username="addpasskeyuser",
        email="addpasskeyuser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": True},
    )
    assert client.login(username="addpasskeyuser", password="strong-test-pass-123")
    mark_password_reauthenticated(client, "addpasskeyuser")

    response = client.get(reverse("mfa_add_webauthn"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Add passkey" in content
    assert 'id="mfa_webauthn_add"' in content
    assert "allauth.webauthn.forms.addForm" in content
    assert "mfa/js/webauthn.js" in content
    assert "Menu:" not in content


def test_reauthenticate_page_uses_app_styling(client):
    user = get_user_model().objects.create_user(
        username="reauthuser",
        email="reauthuser@example.com",
        password="strong-test-pass-123",
    )
    client.force_login(user)

    response = client.get(reverse("account_reauthenticate"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Confirm access" in content
    assert "Menu:" not in content


def test_account_email_page_uses_app_styling(client):
    assert settings.ACCOUNT_CHANGE_EMAIL is True
    user = get_user_model().objects.create_user(
        username="emailpageuser",
        email="emailpageuser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": True},
    )
    client.force_login(user)

    response = client.get(reverse("account_email"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Email address" in content
    assert "Current email" in content
    assert "Change Email" in content
    assert "Menu:" not in content


def test_social_connections_page_uses_app_styling(client, settings):
    settings.SOCIALACCOUNT_PROVIDERS = {"github": {"APP": {"client_id": "x", "secret": "y"}}}
    user = get_user_model().objects.create_user(
        username="githubconnectionsuser",
        email="githubconnectionsuser@example.com",
        password="strong-test-pass-123",
    )
    SocialAccount.objects.create(
        user=user,
        provider="github",
        uid="12345",
        extra_data={"login": "octocat"},
    )
    client.force_login(user)

    response = client.get(reverse("socialaccount_connections"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "Connected accounts" in content
    assert "octocat" in content
    assert "Remove selected account" in content
    assert "Remove this connected account?" in content
    assert "Add a third-party account" in content
    assert "Connect GitHub" in content
    assert "data-social-account-connections" in content
    assert "Menu:" not in content


def test_social_connections_page_shows_connect_cta_without_connected_account(client, settings):
    settings.SOCIALACCOUNT_PROVIDERS = {"github": {"APP": {"client_id": "x", "secret": "y"}}}
    user = get_user_model().objects.create_user(
        username="nogithubconnectionsuser",
        email="nogithubconnectionsuser@example.com",
        password="strong-test-pass-123",
    )
    client.force_login(user)

    response = client.get(reverse("socialaccount_connections"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "No third-party accounts are connected yet." in content
    assert "Connect GitHub" in content
    assert "Social auth unavailable" not in content
    assert "Remove selected account" not in content


def test_settings_resend_confirmation_uses_email_code(client, monkeypatch):
    sent_confirmations = []

    def fake_send_confirmation_mail(self, request, emailconfirmation, signup):
        sent_confirmations.append((emailconfirmation, signup))

    monkeypatch.setattr(
        "citeguild.adapters.CustomAccountAdapter.send_confirmation_mail",
        fake_send_confirmation_mail,
    )
    user = get_user_model().objects.create_user(
        username="resenduser",
        email="resenduser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": False},
    )
    client.force_login(user)

    response = client.post(reverse("resend_confirmation"))

    assert response.status_code == 302
    assert response["Location"] == reverse("account_email_verification_sent")
    assert len(list(get_messages(response.wsgi_request))) == 1
    assert len(sent_confirmations) == 1
    emailconfirmation, signup = sent_confirmations[0]
    assert signup is False
    assert emailconfirmation.key == client.session["account_email_verification_code"]["code"]
    assert not EmailAddress.objects.get(user=user, email=user.email).verified


def test_settings_resend_confirmation_requires_post(client):
    user = get_user_model().objects.create_user(
        username="resendgetuser",
        email="resendgetuser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": False},
    )
    client.force_login(user)

    response = client.get(reverse("resend_confirmation"))

    assert response.status_code == 405


def test_settings_resend_confirmation_code_confirms_email(client, monkeypatch):
    sent_confirmations = []

    def fake_send_confirmation_mail(self, request, emailconfirmation, signup):
        sent_confirmations.append(emailconfirmation)

    monkeypatch.setattr(
        "citeguild.adapters.CustomAccountAdapter.send_confirmation_mail",
        fake_send_confirmation_mail,
    )
    user = get_user_model().objects.create_user(
        username="confirmresenduser",
        email="confirmresenduser@example.com",
        password="strong-test-pass-123",
    )
    EmailAddress.objects.update_or_create(
        user=user,
        email=user.email,
        defaults={"primary": True, "verified": False},
    )
    client.force_login(user)

    response = client.post(reverse("resend_confirmation"))

    assert response.status_code == 302
    assert len(sent_confirmations) == 1
    confirm_response = client.post(
        reverse("account_email_verification_sent"),
        data={"code": sent_confirmations[0].key},
    )

    assert confirm_response.status_code == 302
    assert EmailAddress.objects.get(user=user, email=user.email).verified is True


def test_mailgun_sender_defaults_are_configurable():
    expected_server_email = "CiteGuild Errors <rasul@citeguild.com>"

    assert settings.DEFAULT_FROM_EMAIL == "CiteGuild <rasul@citeguild.com>"
    assert settings.SERVER_EMAIL == expected_server_email
    assert settings.ANYMAIL["MAILGUN_SENDER_DOMAIN"] == "mg.citeguild.com"


@pytest.mark.parametrize(
    "route", ["landing", "pricing", "account_signup", "account_signup_by_passkey"]
)
def test_membership_entry_reaches_public_first_search_without_an_account(client, route):
    from html.parser import HTMLParser
    from urllib.parse import urlsplit

    class WalkthroughLink(HTMLParser):
        target = None

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "a" and attrs.get("href", "").endswith("#search-with-mcp"):
                self.target = attrs["href"]

    response = client.get(reverse(route))
    assert response.status_code == 200
    parser = WalkthroughLink()
    parser.feed(response.content.decode())
    assert parser.target is not None
    target = urlsplit(parser.target)
    guide = client.get(target.path)
    assert guide.status_code == 200
    assert f'id="{target.fragment}"' in guide.content.decode()
    assert "Copy prompt" in guide.content.decode()
    if route in {"landing", "pricing"}:
        # Public entry points must not funnel shell/HTTP clients into MCP setup.
        for interface in ("mcp", "cli", "api"):
            anchor = f"search-with-{interface}"
            assert f'#{anchor}"' in response.content.decode()
            assert f'id="{anchor}"' in guide.content.decode()
    else:
        assert 'name="invitation_code"' not in response.content.decode()
        assert 'content="noindex, nofollow"' in response.content.decode()
