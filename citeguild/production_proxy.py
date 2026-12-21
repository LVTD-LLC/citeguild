"""Preserve the old HTTPS host and integration contracts behind Kamal."""

import re
from pathlib import Path

from django.http import HttpResponse, HttpResponsePermanentRedirect

MAINTENANCE = Path("/run/citeguild/maintenance")

INTEGRATION = re.compile(
    r"^/(?:api(?:/|$)|mcp(?:/|$)|stripe-webhook(?:/|$)|anymail(?:/|$)|"
    r"oauth/(?:token|register|revoke)(?:/|$)|\.well-known/(?:oauth-|openid-))"
)


class ProductionProxy:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "GET" and request.path_info == "/_kamal/health":
            # The proxy probes the target over HTTP before routing public traffic.
            request.path = request.path_info = request.META["PATH_INFO"] = "/api/healthcheck"
            request.META["HTTP_HOST"] = "citeguild.com"
            request.META["HTTP_X_FORWARDED_PROTO"] = "https"
        else:
            if request.path_info != "/api/healthcheck" and MAINTENANCE.exists():
                return HttpResponse("Maintenance", status=503, headers={"Retry-After": "120"})
            host = request.META.get("HTTP_HOST", "").lower().removesuffix(":443")
            if host == "citeguild.lvtd.dev" and INTEGRATION.match(request.path_info):
                request.META["HTTP_HOST"] = "citeguild.com"
            elif host in {"citeguild.lvtd.dev", "citeguild.dev", "citeguild.cr.lvtd.dev"}:
                return HttpResponsePermanentRedirect(
                    "https://citeguild.com" + request.get_full_path(), preserve_request=True
                )
        return self.get_response(request)
