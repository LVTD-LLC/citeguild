from django.urls import path

from apps.pages import views
from apps.pages.feeds import BlogFeed

urlpatterns = [
    path("", views.LandingPageView.as_view(), name="landing"),
    path("privacy-policy", views.PrivacyPolicyView.as_view(), name="privacy_policy"),
    path("terms-of-service", views.TermsOfServiceView.as_view(), name="terms_of_service"),
    path("pricing", views.PricingView.as_view(), name="pricing"),
    path("waitlist", views.WaitlistView.as_view(), name="waitlist"),
    path(
        "for/saas-link-building",
        views.SaasLinkBuildingView.as_view(),
        name="saas_link_building",
    ),
    path("blog/", views.blog_posts_view, name="blog_posts"),
    path("blog/feed.xml", BlogFeed(), name="blog_feed"),
    path(
        "blog/find-sources-ai-writing/worksheet.md",
        views.source_evidence_worksheet_view,
        name="source_evidence_worksheet",
    ),
    path(
        "blog/original-research-methods-template/worksheet.md",
        views.research_methods_worksheet_view,
        name="research_methods_worksheet",
    ),
    path(
        "blog/n8n-blog-writing-sources/workflow.json",
        views.n8n_workflow_view,
        name="n8n_source_workflow",
    ),
    path(
        "blog/claude-fact-check-skill/fact-check-draft.zip",
        views.fact_check_skill_view,
        name="fact_check_skill",
    ),
    path("blog/<slug:slug>", views.blog_post_view, name="blog_post"),
    path("docs/", views.docs_home_view, name="docs_home"),
    path("docs/<str:category>/<str:page>/", views.docs_page_view, name="docs_page"),
]
