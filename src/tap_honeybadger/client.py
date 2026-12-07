"""REST client handling, including HoneybadgerStream base class.

Copyright (c) 2026 Edgar-Ramírez Mondragón
"""

from __future__ import annotations

import time
from email.utils import parsedate_to_datetime
from importlib import resources
from typing import TYPE_CHECKING, Any, ClassVar, override
from urllib.parse import ParseResult, urljoin

from singer_sdk import OpenAPISchema, RESTStream
from singer_sdk.authenticators import BearerTokenAuthenticator
from singer_sdk.pagination import BaseHATEOASPaginator

if TYPE_CHECKING:
    from collections.abc import Generator

    import requests
    from singer_sdk.helpers.types import Context
    from singer_sdk.streams.rest import HTTPRequest, PageContext

DEFAULT_API_URL = "https://app.honeybadger.io/v3"
PAGE_SIZE = 100

#: Longest wait for a retry when the response does not say how long to wait.
MAX_FALLBACK_WAIT = 60

#: Properties the tap adds to records, from the stream context, by schema key.
CONTEXT_PROPERTIES: dict[str, tuple[str, ...]] = {
    "AffectedUser": ("project_id", "fault_id"),
    "UptimeCheck": ("project_id", "site_id"),
}

#: Properties the API only returns for query parameters the tap does not send.
UNUSED_PROPERTIES: dict[str, tuple[str, ...]] = {
    "Fault": ("notices_count_in_range",),
}


class HoneybadgerOpenAPI(OpenAPISchema[str]):
    """Schemas from the Honeybadger v3 OpenAPI document."""

    @override
    def fetch_schema(self, key: str) -> dict[str, Any]:
        schema = super().fetch_schema(key)

        # Conditionals that pick a variant per type (e.g. an integration's settings)
        # do not translate to a Singer schema, and the base properties cover them.
        conditionals = schema.get("allOf", [])
        if conditionals and all("if" in part for part in conditionals):
            del schema["allOf"]

        for name in UNUSED_PROPERTIES.get(key, ()):
            schema["properties"].pop(name, None)

        for name in CONTEXT_PROPERTIES.get(key, ()):
            schema["properties"][name] = {"type": "string"}
        return schema


OPENAPI_SCHEMA = HoneybadgerOpenAPI(resources.files("tap_honeybadger") / "openapi.json")


class HoneybadgerPaginator(BaseHATEOASPaginator):
    """Follow the root-relative links Honeybadger returns for the next page.

    Numbered-page collections link to the next page with ``links.next``, and
    time-ordered collections link to older items with ``links.older``.
    """

    @override
    def get_next_url(self, response: requests.Response) -> str | None:
        links: dict[str, str | None] = response.json().get("links") or {}
        return links.get("next") or links.get("older")


def retry_after(response: requests.Response | None, *, now: float | None = None) -> float | None:
    """Return the seconds to wait before retrying, as the response tells it.

    Reads ``Retry-After`` (seconds or an HTTP date), then ``X-RateLimit-Reset``
    (Unix time) if the rate limit is used up.

    Args:
        response: The failed response, if any.
        now: The current Unix time, for testing.

    Returns:
        Seconds to wait, or None if the response gives no hint.
    """
    if response is None:
        return None

    now = time.time() if now is None else now
    headers = response.headers

    if value := headers.get("Retry-After"):
        try:
            return max(float(value), 0)
        except ValueError:
            try:
                return max(parsedate_to_datetime(value).timestamp() - now, 0)
            except TypeError, ValueError:
                pass

    if headers.get("X-RateLimit-Remaining") == "0" and (reset := headers.get("X-RateLimit-Reset")):
        try:
            return max(float(reset) - now, 0)
        except ValueError:
            pass

    return None


class HoneybadgerStream(RESTStream[ParseResult]):
    """Honeybadger stream class."""

    records_jsonpath = "$.data[*]"

    #: Name of the query parameter that sets the page size, if the endpoint has one.
    page_size_param: ClassVar[str | None] = None

    @override
    @property
    def url_base(self) -> str:
        return str(self.config.get("api_url", DEFAULT_API_URL)).rstrip("/")

    @override
    @property
    def authenticator(self) -> BearerTokenAuthenticator:
        return BearerTokenAuthenticator(token=self.config["auth_token"])

    @override
    def get_new_paginator(self) -> HoneybadgerPaginator:
        return HoneybadgerPaginator()

    @override
    def get_url_params(
        self,
        context: Context | None,
        next_page_token: ParseResult | None,
    ) -> dict[str, Any]:
        if self.page_size_param:
            return {self.page_size_param: PAGE_SIZE}
        return {}

    @override
    def get_http_request(self, *, page: PageContext[ParseResult]) -> HTTPRequest:
        request = super().get_http_request(page=page)
        if page.next_page_token:
            # The link already carries every query parameter for the next page
            request.url = urljoin(f"{self.url_base}/", page.next_page_token.geturl())
            request.params = {}
        return request

    @override
    def backoff_wait_generator(self) -> Generator[float, Any]:
        """Wait as long as the API asks, or back off exponentially.

        Yields:
            Seconds to wait before the next attempt.
        """
        exception = yield 0
        attempt = 0
        while True:
            attempt += 1
            wait = retry_after(getattr(exception, "response", None))
            if wait is None:
                wait = min(2.0**attempt, MAX_FALLBACK_WAIT)
            exception = yield wait

    @override
    def backoff_jitter(self, value: float) -> float:
        # Waiting for a rate limit reset needs no jitter
        return value


class OffsetPaginatedStream(HoneybadgerStream):
    """A stream over a numbered-page collection."""

    page_size_param = "per_page"


class TimeSeriesStream(HoneybadgerStream):
    """A stream over a time-ordered collection."""

    page_size_param = "limit"
