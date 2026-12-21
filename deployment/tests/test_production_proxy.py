import pytest
from django.http import HttpResponse
from django.test import RequestFactory

from citeguild.production_proxy import ProductionProxy


def probe(request):
    return HttpResponse(f"{request.META['HTTP_HOST']} {request.path_info}")


@pytest.mark.parametrize("host", ["citeguild.dev", "citeguild.cr.lvtd.dev", "citeguild.lvtd.dev"])
def test_redirect_preserves_method_path_and_query(host):
    request = RequestFactory().post("/join/?ref=one", HTTP_HOST=host)
    response = ProductionProxy(probe)(request)
    assert response.status_code == 308
    assert response.url == "https://citeguild.com/join/?ref=one"


@pytest.mark.parametrize("path", ["/api/user", "/mcp/", "/oauth/token", "/stripe-webhook/"])
def test_legacy_integrations_use_canonical_host(path):
    request = RequestFactory().post(path, HTTP_HOST="citeguild.lvtd.dev")
    assert ProductionProxy(probe)(request).content == f"citeguild.com {path}".encode()


def test_only_get_probe_rewrites_unknown_host():
    request = RequestFactory().get("/_kamal/health", HTTP_HOST="internal")
    assert ProductionProxy(probe)(request).content == b"citeguild.com /api/healthcheck"
    assert request.META["HTTP_X_FORWARDED_PROTO"] == "https"
    other = RequestFactory().get("/admin/", HTTP_HOST="untrusted")
    assert ProductionProxy(probe)(other).content == b"untrusted /admin/"


def test_maintenance_blocks_traffic_but_allows_health(monkeypatch, tmp_path):
    monkeypatch.setattr("citeguild.production_proxy.MAINTENANCE", tmp_path)
    proxy = ProductionProxy(probe)
    assert proxy(RequestFactory().post("/join/")).status_code == 503
    assert proxy(RequestFactory().get("/_kamal/health")).status_code == 200
