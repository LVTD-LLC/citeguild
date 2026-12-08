import anyio
import httpx
import pytest


@pytest.mark.parametrize(
    ("scheme", "query", "expected"),
    [
        ("http", "", "/mcp/"),
        ("https", "", "/mcp/"),
        ("http", "session=abc&x=1", "/mcp/?session=abc&x=1"),
    ],
)
def test_bare_mcp_path_redirects_relatively(scheme, query, expected):
    from starlette.requests import Request

    from citeguild.asgi import redirect_mcp

    request = Request(
        {
            "type": "http",
            "method": "POST",
            "scheme": scheme,
            "server": ("citeguild.com", 80),
            "path": "/mcp",
            "raw_path": b"/mcp",
            "root_path": "",
            "query_string": query.encode(),
            "headers": [(b"host", b"citeguild.com")],
        }
    )

    response = redirect_mcp(request)

    assert response.status_code == 307
    assert response.headers["location"] == expected


def test_advertised_https_resource_never_redirects_to_cleartext():
    """The proxy forwards HTTPS requests to the app as HTTP; the redirect must not leak that."""
    from citeguild.asgi import application

    async def run():
        transport = httpx.ASGITransport(app=application)
        base_url = "http://citeguild.com"
        async with httpx.AsyncClient(transport=transport, base_url=base_url) as client:
            response = await client.post(
                "/mcp",
                headers={"X-API-Key": "not-a-real-key"},
                json={},
                follow_redirects=False,
            )
        return response

    response = anyio.run(run)

    assert response.status_code == 307
    location = response.headers["location"]
    assert location == "/mcp/"
    resolved = httpx.URL("https://citeguild.com/mcp").join(location)
    assert str(resolved) == "https://citeguild.com/mcp/"
