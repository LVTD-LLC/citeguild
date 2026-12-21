from django.contrib import admin

from apps.core.models import (
    Article,
    ArticleCrawlAttempt,
    ArticleEmbedding,
    ArticleSourceURL,
    DetectedNetworkLink,
    EmailSent,
    OutboundLinkObservation,
    PageCrawlWork,
    PageExtractionResult,
    Project,
    ProjectStateTransition,
    ProjectSyncRequest,
    SitemapCandidate,
    SitemapInventory,
    WaitlistEntry,
)

admin.site.register(EmailSent)
admin.site.register(Project)
admin.site.register(ProjectStateTransition)
admin.site.register(ProjectSyncRequest)
admin.site.register(SitemapInventory)
admin.site.register(SitemapCandidate)
admin.site.register(PageCrawlWork)
admin.site.register(PageExtractionResult)
admin.site.register(Article)
admin.site.register(ArticleSourceURL)
admin.site.register(ArticleCrawlAttempt)
admin.site.register(ArticleEmbedding)
admin.site.register(OutboundLinkObservation)
admin.site.register(DetectedNetworkLink)


@admin.register(WaitlistEntry)
class WaitlistEntryAdmin(admin.ModelAdmin):
    list_display = ("email", "name", "site_url", "created_at", "invited_at")
    list_filter = ("invited_at",)
    search_fields = ("email", "name", "site_url")
    readonly_fields = ("uuid", "created_at", "updated_at")
    ordering = ("-created_at",)
