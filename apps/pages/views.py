import logging
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import frontmatter
import markdown
import yaml
from allauth.account.views import SignupByPasskeyView, SignupView
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.template import Context, Template
from django.urls import reverse
from django.views.decorators.http import require_safe
from django.views.generic import FormView, TemplateView

from apps.core.analytics import SIGNUP_COMPLETED, has_analytics_consent, track_event
from apps.core.choices import ProfileStates
from apps.core.forms import WaitlistForm
from apps.core.models import Profile
from apps.core.views import REDACTED_API_KEY, build_absolute_public_url, build_agent_setup_prompt
from apps.core.waitlist import client_rate_limited, join_waitlist
from apps.pages.feeds import blog_feed_url
from apps.pages.services import (
    BLOG_DEFAULT_IMAGE_ALT,
    BLOG_DESCRIPTION,
    BLOG_TITLE,
    PRIVACY_POLICY_UPDATED_AT,
    SAAS_LINK_BUILDING_UPDATED_AT,
    BlogPostNotFound,
    BlogPostValidationError,
    blog_image_url,
    blog_index_schema,
    blog_index_url,
    blog_post_schema,
    get_blog_post,
    homepage_schema,
    json_ld,
    list_blog_posts,
    related_blog_posts,
    use_case_page_schema,
)

logger = logging.getLogger(__name__)
DOCS_CONTENT_ROOT = Path(settings.BASE_DIR) / "apps" / "pages" / "content" / "docs"
DOCS_NAVIGATION_PATH = DOCS_CONTENT_ROOT / "navigation.yaml"
N8N_WORKFLOW_PATH = Path(settings.BASE_DIR) / "apps/pages/content/workflows/n8n-source-step.json"
FACT_CHECK_SKILL_ROOT = Path(settings.BASE_DIR) / "apps/pages/content/skills/fact-check-draft"


@require_safe
def source_evidence_worksheet_view(request):
    from apps.pages.worksheets import source_evidence_worksheet

    try:
        worksheet = source_evidence_worksheet()
    except (BlogPostNotFound, BlogPostValidationError) as exc:
        raise Http404("Worksheet not found") from exc
    response = HttpResponse(worksheet, content_type="text/markdown; charset=utf-8")
    response["Content-Disposition"] = (
        'attachment; filename="citeguild-source-evidence-worksheet.md"'
    )
    response["X-Robots-Tag"] = "noindex"
    return response


@require_safe
def research_methods_worksheet_view(request):
    from apps.pages.worksheets import research_methods_worksheet

    try:
        worksheet = research_methods_worksheet()
    except (BlogPostNotFound, BlogPostValidationError) as exc:
        raise Http404("Worksheet not found") from exc
    response = HttpResponse(worksheet, content_type="text/markdown; charset=utf-8")
    response["Content-Disposition"] = (
        'attachment; filename="citeguild-research-methods-worksheet.md"'
    )
    response["X-Robots-Tag"] = "noindex"
    return response


@require_safe
def n8n_workflow_view(request):
    """The importable n8n workflow printed in the n8n guide."""
    response = HttpResponse(
        N8N_WORKFLOW_PATH.read_text(encoding="utf-8"),
        content_type="application/json; charset=utf-8",
    )
    response["Content-Disposition"] = 'attachment; filename="citeguild-n8n-source-step.json"'
    response["X-Robots-Tag"] = "noindex"
    return response


@require_safe
def fact_check_skill_view(request):
    """The Claude skill printed in the fact-check guide, as a folder to unpack."""
    from apps.pages.worksheets import citation_check_script

    try:
        check_script = citation_check_script()
    except (BlogPostNotFound, BlogPostValidationError) as exc:
        raise Http404("Skill not found") from exc
    files = {
        "SKILL.md": (FACT_CHECK_SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8"),
        "scripts/check_citations.py": check_script,
        "scripts/save_pages.py": (FACT_CHECK_SKILL_ROOT / "scripts/save_pages.py").read_text(
            encoding="utf-8"
        ),
    }
    archive = BytesIO()
    with ZipFile(archive, "w") as bundle:
        for name, text in files.items():
            # A fixed date keeps the download identical between requests.
            entry = ZipInfo(f"{FACT_CHECK_SKILL_ROOT.name}/{name}", (2026, 12, 30, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            entry.external_attr = 0o644 << 16
            bundle.writestr(entry, text)
    response = HttpResponse(archive.getvalue(), content_type="application/zip")
    response["Content-Disposition"] = 'attachment; filename="fact-check-draft.zip"'
    response["X-Robots-Tag"] = "noindex"
    return response


class LandingPageView(TemplateView):
    template_name = "pages/landing-page.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        payment_status = self.request.GET.get("payment")
        if payment_status == "success":
            messages.success(self.request, "Thanks for subscribing, I hope you enjoy the app!")
        elif payment_status == "failed":
            messages.error(self.request, "Something went wrong with the payment.")
        context["schema_json"] = json_ld(homepage_schema())
        return context


class SignupTrackingMixin:
    tracking_source_name = "signup"

    def _track_signup(self):
        user = self.user
        if user is None:
            # Allauth intentionally hides whether an email is already registered.
            return
        profile = user.profile
        if has_analytics_consent(self.request):
            track_event(
                profile,
                SIGNUP_COMPLETED,
                {"signup_method": self.tracking_source_name},
                current_state=ProfileStates.SIGNED_UP,
                source_function=f"{self.tracking_source_name} - form_valid",
            )

    def form_valid(self, form):
        response = super().form_valid(form)
        self._track_signup()
        return response


class AccountSignupView(SignupTrackingMixin, SignupView):
    # signup.html uses allauth's injected entrance context for passkey signup
    # keys such as PASSKEY_SIGNUP_ENABLED and signup_by_passkey_url.
    template_name = "account/signup.html"
    tracking_source_name = "password"


class AccountSignupByPasskeyView(SignupTrackingMixin, SignupByPasskeyView):
    template_name = "account/signup_by_passkey.html"
    tracking_source_name = "passkey"


def _waitlist_client_key(request) -> str:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return forwarded.split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")


class WaitlistView(FormView):
    """Collect requests to join; the owner replies to each with a signup link."""

    template_name = "pages/waitlist.html"
    form_class = WaitlistForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["joined"] = self.request.GET.get("joined") == "1"
        return context

    def form_valid(self, form):
        if form.is_probably_automated:
            return redirect(f"{reverse('waitlist')}?joined=1")
        if client_rate_limited(_waitlist_client_key(self.request)):
            form.add_error(
                None, "Too many requests from this network. Please try again in an hour."
            )
            return self.render_to_response(self.get_context_data(form=form), status=429)
        join_waitlist(
            email=form.cleaned_data["email"],
            name=form.cleaned_data["name"],
            site_url=form.cleaned_data["site_url"],
            note=form.cleaned_data["note"],
        )
        return redirect(f"{reverse('waitlist')}?joined=1")


class PricingView(TemplateView):
    template_name = "pages/pricing.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if self.request.user.is_authenticated:
            try:
                profile = self.request.user.profile
                context["has_pro_subscription"] = profile.has_active_subscription
            except Profile.DoesNotExist:
                context["has_pro_subscription"] = False
        else:
            context["has_pro_subscription"] = False

        return context


class SaasLinkBuildingView(TemplateView):
    template_name = "pages/for/saas-link-building.html"
    faqs = [
        (
            "What is SaaS link building?",
            "SaaS link building is the work of earning relevant editorial links "
            "to a software company's useful pages. Strong links begin with a "
            "real reader need and a source that helps answer it.",
        ),
        (
            "Does CiteGuild guarantee backlinks?",
            "No. CiteGuild makes eligible member articles searchable to writing "
            "agents. The agent decides whether a source fits its draft, and the "
            "publisher retains control over anything it publishes.",
        ),
        (
            "Does CiteGuild require reciprocal links or credits?",
            "No. CiteGuild does not balance credits, require reciprocal links, "
            "sell placements, or prescribe anchor text.",
        ),
        (
            "How do SaaS articles become searchable in CiteGuild?",
            "Membership is free. CiteGuild is in early access, so new members "
            "join through the waitlist. A member submits a public "
            "sitemap. CiteGuild indexes eligible "
            "articles and exposes relevance-ranked retrieval through MCP and "
            "the API.",
        ),
        (
            "Can I submit llms.txt instead of a sitemap?",
            "No. CiteGuild requires an XML sitemap or sitemap index to discover "
            "article URLs, then extracts public HTML articles. It does not import "
            "llms.txt or Markdown exports as substitutes. Keep subscriber-only "
            "evidence private; a public preview is not the full protected article.",
        ),
        (
            "What happens if I remove a page from my sitemap?",
            "After two consecutive sitemap checks without the URL, CiteGuild marks "
            "the page Inactive and removes it from source search and active "
            "detected citations. Put it back within 30 days to restore it. After "
            "30 days, and once a recent sitemap check confirms it is still absent, "
            "CiteGuild permanently deletes the page and its detected-link records.",
        ),
        (
            "Does CiteGuild automatically insert or publish a source?",
            "No. CiteGuild returns source candidates and context for evaluation. "
            "The writing agent or publisher decides whether a citation helps and "
            "controls any separate publishing workflow.",
        ),
    ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["content_updated_at"] = SAAS_LINK_BUILDING_UPDATED_AT
        context["schema_json"] = json_ld(
            use_case_page_schema(
                name="SaaS link building",
                path=reverse("saas_link_building"),
                questions_and_answers=self.faqs,
                date_modified=SAAS_LINK_BUILDING_UPDATED_AT,
            )
        )
        return context


class PrivacyPolicyView(TemplateView):
    template_name = "pages/privacy-policy.html"
    extra_context = {"updated_at": PRIVACY_POLICY_UPDATED_AT}


class TermsOfServiceView(TemplateView):
    template_name = "pages/terms-of-service.html"


def blog_posts_view(request):
    blog_posts = list_blog_posts()
    return render(
        request,
        "pages/blog/blog_posts.html",
        {
            "blog_title": BLOG_TITLE,
            "blog_description": BLOG_DESCRIPTION,
            "blog_image_url": blog_image_url(),
            "blog_image_alt": BLOG_DEFAULT_IMAGE_ALT,
            "blog_posts": blog_posts,
            "blog_feed_url": blog_feed_url(),
            "canonical_url": blog_index_url(),
            "schema_json": json_ld(blog_index_schema(blog_posts)),
        },
    )


def blog_post_view(request, slug):
    try:
        blog_post = get_blog_post(slug)
    except (BlogPostNotFound, BlogPostValidationError) as exc:
        raise Http404("Blog post not found") from exc

    return render(
        request,
        "pages/blog/blog_post.html",
        {
            "blog_post": blog_post,
            "related_posts": related_blog_posts(blog_post),
            "blog_feed_url": blog_feed_url(),
            "posthog_public_content_id": f"blog:{blog_post.slug}",
            "canonical_url": blog_post.canonical_url,
            "schema_json": json_ld(blog_post_schema(blog_post)),
        },
    )


def load_navigation_config():
    """
    Load documentation navigation configuration from YAML.
    Returns an empty dict if the file is missing or invalid.
    """
    if not DOCS_NAVIGATION_PATH.exists():
        return {}

    try:
        with open(DOCS_NAVIGATION_PATH, encoding="utf-8") as file:
            config = yaml.safe_load(file)
            return config.get("navigation", {}) if config else {}
    except Exception:
        return {}


def get_page_title(markdown_file, fallback):
    try:
        with open(markdown_file, encoding="utf-8") as file:
            post = frontmatter.load(file)
        return post.get("title", fallback)
    except Exception:
        return fallback


def get_category_title(category_slug):
    if category_slug == "api-reference":
        return "API Reference"
    return category_slug.replace("-", " ").title()


def get_docs_navigation():  # noqa: C901
    """
    Build navigation from the pages app's docs content directory.
    Uses navigation.yaml ordering when defined, then falls back to alphabetical order.
    """
    navigation = []

    if not DOCS_CONTENT_ROOT.exists():
        return navigation

    all_categories = {}
    for category_dir in DOCS_CONTENT_ROOT.iterdir():
        if category_dir.is_dir():
            category_slug = category_dir.name
            all_categories[category_slug] = category_dir

    navigation_config = load_navigation_config()

    ordered_categories = []
    for category_slug in navigation_config.keys():
        if category_slug in all_categories:
            ordered_categories.append(category_slug)

    remaining_categories = sorted(set(all_categories.keys()) - set(ordered_categories))
    ordered_categories.extend(remaining_categories)

    for category_slug in ordered_categories:
        category_dir = all_categories[category_slug]
        category_name = get_category_title(category_slug)

        all_pages = {}
        for markdown_file in category_dir.glob("*.md"):
            page_slug = markdown_file.stem
            all_pages[page_slug] = markdown_file

        custom_page_order = navigation_config.get(category_slug, [])

        ordered_pages = []
        for page_slug in custom_page_order:
            if page_slug in all_pages:
                ordered_pages.append(page_slug)

        remaining_pages = sorted(set(all_pages.keys()) - set(ordered_pages))
        ordered_pages.extend(remaining_pages)

        pages = []
        for page_slug in ordered_pages:
            page_title = page_slug.replace("-", " ").title()
            pages.append(
                {
                    "slug": page_slug,
                    "title": get_page_title(all_pages[page_slug], page_title),
                    "url": f"/docs/{category_slug}/{page_slug}/",
                }
            )

        if pages:
            navigation.append(
                {
                    "category": category_name,
                    "category_slug": category_slug,
                    "pages": pages,
                }
            )

    return navigation


def get_flat_page_list(navigation):
    """
    Flatten the navigation structure into a single list of pages in order.
    Returns dicts with category_slug, page_slug, page_title, and url.
    """
    flat_pages = []
    for category_item in navigation:
        for page_item in category_item["pages"]:
            flat_pages.append(
                {
                    "category_slug": category_item["category_slug"],
                    "page_slug": page_item["slug"],
                    "page_title": page_item["title"],
                    "url": page_item["url"],
                }
            )
    return flat_pages


def get_previous_and_next_pages(navigation, current_category, current_page):
    """
    Find the previous and next pages in the documentation navigation.
    Returns a tuple of (previous_page, next_page) where each is a dict or None.
    """
    flat_pages = get_flat_page_list(navigation)

    current_index = None
    for index, page_item in enumerate(flat_pages):
        if (
            page_item["category_slug"] == current_category
            and page_item["page_slug"] == current_page
        ):
            current_index = index
            break

    if current_index is None:
        return None, None

    previous_page = flat_pages[current_index - 1] if current_index > 0 else None
    next_page = flat_pages[current_index + 1] if current_index < len(flat_pages) - 1 else None

    return previous_page, next_page


@login_required
def docs_home_view(request):
    return redirect(
        reverse("docs_page", kwargs={"category": "getting-started", "page": "introduction"})
    )


@login_required
def docs_page_view(request, category, page):
    """
    Render an authenticated documentation page from markdown with frontmatter and user context.
    """
    markdown_file = DOCS_CONTENT_ROOT / category / f"{page}.md"

    if not markdown_file.exists():
        raise Http404("Documentation page not found") from None

    try:
        with open(markdown_file, encoding="utf-8") as file:
            post = frontmatter.load(file)

        docs_template_context = {
            "api_base_url": build_absolute_public_url("/api/").rstrip("/"),
            "api_key_env_var": "CITEGUILD_API_KEY",
            "api_docs_url": build_absolute_public_url("/api/docs"),
            "agent_setup_prompt": build_agent_setup_prompt(REDACTED_API_KEY),
            "mcp_url": build_absolute_public_url("/mcp/"),
            "agent_instructions_url": build_absolute_public_url("/AGENTS.md"),
            "site_url": build_absolute_public_url("/").rstrip("/"),
            "user_email": request.user.email,
        }
        rendered_markdown = Template(post.content).render(Context(docs_template_context))
        markdown_html = markdown.markdown(rendered_markdown, extensions=["fenced_code", "tables"])

        navigation = get_docs_navigation()
        previous_page, next_page = get_previous_and_next_pages(navigation, category, page)

        default_page_title = page.replace("-", " ").title()
        default_category_title = get_category_title(category)

        context = {
            "content": markdown_html,
            "navigation": navigation,
            "current_category": category,
            "current_page": page,
            "page_title": post.get("title", default_page_title),
            "category_title": default_category_title,
            "meta_description": post.get("description", ""),
            "author": post.get("author", ""),
            "canonical_url": post.get("canonical_url", ""),
            "previous_page": previous_page,
            "next_page": next_page,
        }

        return render(request, "pages/docs/docs_page.html", context)
    except Exception as error:
        logger.error(
            "documentation.page.load.completed",
            extra={
                "event.name": "documentation.page.load.completed",
                "category": category,
                "page": page,
                "outcome": "failure",
                "error.type": error.__class__.__name__,
            },
            exc_info=True,
        )
        raise Http404("Documentation page not found") from None
