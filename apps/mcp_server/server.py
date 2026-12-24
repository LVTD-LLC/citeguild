import logging
from typing import Annotated

from django.core.exceptions import PermissionDenied
from django.db import close_old_connections
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_http_request
from mcp.types import ToolAnnotations
from pydantic import Field

from apps.api.services import serialize_user_info
from apps.core.link_suggestions import (
    MAX_LIST_LIMIT,
    LinkSuggestionError,
    LinkSuggestionService,
    serialize_suggestion,
)
from apps.core.models import Profile
from apps.mcp_server.analytics import configure_mcp_analytics
from apps.mcp_server.auth import authenticate_mcp_headers
from apps.search.service import (
    MAX_EXCLUDED_DOMAINS,
    MAX_QUERY_CHARS,
    MAX_SEARCH_LIMIT,
    SearchError,
    SearchService,
)

logger = logging.getLogger(__name__)

SearchQuery = Annotated[
    str,
    Field(min_length=1, max_length=MAX_QUERY_CHARS, pattern=r"\S+"),
]
SearchLimit = Annotated[int, Field(ge=1, le=MAX_SEARCH_LIMIT, strict=True)]
SearchLanguage = Annotated[
    str,
    Field(max_length=35, pattern=r"^[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*$"),
]
ExcludedDomain = Annotated[
    str,
    Field(
        min_length=1,
        max_length=253,
        pattern=(
            r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
            r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*\.?$"
        ),
    ),
]
ExcludedDomains = Annotated[list[ExcludedDomain], Field(max_length=MAX_EXCLUDED_DOMAINS)]

mcp = FastMCP(
    name="CiteGuild",
    instructions=(
        "AI-native editorial source network for relevant agent-discovered citations "
        "Authenticate hosted MCP requests with OAuth. Legacy clients may send an API key "
        "with X-API-Key or Authorization: Bearer <api_key>."
    ),
)

mcp_analytics = configure_mcp_analytics(mcp)

# These tools only read the authenticated account or the closed member corpus.
# Declaring that lets clients such as Codex skip write-approval prompts and run
# several searches in parallel. Keep these hints accurate if a tool gains writes.
READ_ONLY_TOOL = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=False,
)


def _get_request_profile() -> Profile | None:
    try:
        request = get_http_request()
    except RuntimeError:
        return None

    return authenticate_mcp_headers(request.headers)


def _authenticate_profile() -> Profile:
    profile = _get_request_profile()
    if profile is None:
        raise PermissionError(
            "Missing or invalid CiteGuild MCP credentials. "
            "Use OAuth, X-API-Key, or Authorization: Bearer <api_key>."
        )
    return profile


@mcp.tool(
    name="get_user_info",
    description=("Return safe account and profile details for the authenticated CiteGuild user."),
    annotations=READ_ONLY_TOOL,
)
def get_user_info() -> dict:
    """Return safe user/profile details for the authenticated MCP user."""
    close_old_connections()
    profile = _authenticate_profile()
    return serialize_user_info(profile)


def _search_payload(response) -> dict:
    return {
        "contract_version": response.contract_version,
        "results": [
            {
                "article_id": str(result.article_id),
                "title": result.title,
                "canonical_url": result.canonical_url,
                "domain": result.domain,
                "excerpt": result.excerpt,
                "relevance": result.relevance,
                "language": result.language,
                "last_seen_at": result.last_seen_at.isoformat().replace("+00:00", "Z"),
            }
            for result in response.results
        ],
    }


@mcp.tool(
    name="search_member_articles",
    description=(
        "Find relevant active member articles for a query or draft passage. "
        "Use results as candidate sources and verify them before citing; relevance is not "
        "an endorsement or a requirement to link."
    ),
    annotations=READ_ONLY_TOOL,
    timeout=30,
)
def search_member_articles(
    query: SearchQuery,
    limit: SearchLimit = 10,
    language: SearchLanguage | None = None,
    excluded_domains: ExcludedDomains | None = None,
) -> dict:
    """Search the shared v1 member corpus with authenticated account access."""
    close_old_connections()
    try:
        profile = _authenticate_profile()
        response = SearchService().search(
            profile=profile,
            query=query,
            limit=limit,
            language=language,
            excluded_domains=excluded_domains or (),
            transport="mcp",
        )
        return _search_payload(response)
    except SearchError as error:
        if error.code == "account_inactive":
            message = "An active account is required to search."
        elif error.code in {
            "invalid_query",
            "query_required",
            "query_too_long",
            "invalid_limit",
            "invalid_language",
            "invalid_excluded_domain",
            "too_many_excluded_domains",
        }:
            message = "The search request is invalid."
        else:
            message = "Search is temporarily unavailable."
        raise ToolError(f"{error.code}: {message}") from None
    except ToolError:
        raise
    except Exception as error:
        logger.error(
            "mcp.search.completed",
            extra={
                "event.name": "mcp.search.completed",
                "operation.status": "failed",
                "outcome": "failure",
                "error.type": error.__class__.__name__,
            },
        )
        raise ToolError("internal_error: Search is temporarily unavailable.") from None
    finally:
        close_old_connections()


SuggestionDomain = Annotated[
    ExcludedDomain,
    Field(description="One of your own site hosts. Omit to cover every site you own."),
]
SuggestionLimit = Annotated[int, Field(ge=1, le=MAX_LIST_LIMIT, strict=True)]
SuggestionOffset = Annotated[int, Field(ge=0, le=10_000, strict=True)]
SuggestionKind = Annotated[
    str,
    Field(
        pattern=r"^(internal|network)$",
        description="internal: pages on the same site. network: other member sites.",
    ),
]
SuggestionStatus = Annotated[str, Field(pattern=r"^(open|approved|dismissed|linked)$")]
SuggestionDecision = Annotated[str, Field(pattern=r"^(approve|dismiss|reopen)$")]
SuggestionId = Annotated[
    str,
    Field(
        pattern=(
            r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
            r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
        )
    ),
]

_SUGGESTION_MESSAGES = {
    "site_not_found": "That site does not belong to this account.",
    "suggestion_not_found": "The suggestion was not found.",
    "suggestion_already_linked": "The suggested link is already on the page.",
}


def _suggestion_payload(suggestion) -> dict:
    payload = serialize_suggestion(suggestion)
    payload["id"] = str(payload["id"])
    for key in ("created_at", "decided_at", "linked_at"):
        if payload[key] is not None:
            payload[key] = payload[key].isoformat().replace("+00:00", "Z")
    return payload


def _suggestion_tool_error(error: Exception, *, event_name: str) -> ToolError:
    if isinstance(error, LinkSuggestionError):
        message = _SUGGESTION_MESSAGES.get(error.code, "The request is invalid.")
        return ToolError(f"{error.code}: {message}")
    if isinstance(error, PermissionDenied):
        return ToolError("account_inactive: An active account is required.")
    logger.error(
        event_name,
        extra={
            "event.name": event_name,
            "operation.status": "failed",
            "outcome": "failure",
            "error.type": error.__class__.__name__,
        },
    )
    return ToolError("internal_error: Link suggestions are temporarily unavailable.")


@mcp.tool(
    name="list_link_suggestions",
    description=(
        "List links you could add to your own already published articles: related pages "
        "on the same site (internal) and related articles on other member sites (network). "
        "Each result names your article, the passage where a link would fit, and the "
        "related page. Read the related page before using it; a suggestion is never an "
        "obligation to link."
    ),
    annotations=READ_ONLY_TOOL,
    timeout=30,
)
def list_link_suggestions(
    domain: SuggestionDomain | None = None,
    kind: SuggestionKind | None = None,
    status: SuggestionStatus = "open",
    limit: SuggestionLimit = 20,
    offset: SuggestionOffset = 0,
) -> dict:
    """List owner-scoped link suggestions from the shared suggestion service."""
    close_old_connections()
    try:
        profile = _authenticate_profile()
        listing = LinkSuggestionService.list_for_owner(
            profile,
            domain=domain,
            kind=kind,
            status=status,
            limit=limit,
            offset=offset,
        )
        return {
            "count": listing.count,
            "limit": listing.limit,
            "offset": listing.offset,
            "results": [_suggestion_payload(item) for item in listing.results],
        }
    except PermissionError:
        raise
    except Exception as error:
        raise _suggestion_tool_error(
            error, event_name="mcp.link_suggestions.list.completed"
        ) from None
    finally:
        close_old_connections()


@mcp.tool(
    name="decide_link_suggestion",
    description=(
        "Record your decision on one link suggestion: approve, dismiss or reopen. "
        "This only updates the suggestion's status in CiteGuild; it never edits or "
        "publishes anything on a site."
    ),
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
    timeout=30,
)
def decide_link_suggestion(suggestion_id: SuggestionId, decision: SuggestionDecision) -> dict:
    """Record an owner decision through the shared suggestion service."""
    close_old_connections()
    try:
        profile = _authenticate_profile()
        suggestion = LinkSuggestionService.decide(
            profile,
            suggestion_id,
            decision,
            interface="mcp",
        )
        return _suggestion_payload(suggestion)
    except PermissionError:
        raise
    except Exception as error:
        raise _suggestion_tool_error(
            error, event_name="mcp.link_suggestions.decide.completed"
        ) from None
    finally:
        close_old_connections()
