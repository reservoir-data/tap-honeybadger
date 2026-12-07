"""Tests for the REST client.

Copyright (c) 2026 Edgar-Ramírez Mondragón
"""

from __future__ import annotations

import json
from http import HTTPStatus
from typing import Any
from urllib.parse import urlparse

import pytest
import requests
from singer_sdk.exceptions import RetriableAPIError
from singer_sdk.streams.rest import PageContext

from tap_honeybadger.client import HoneybadgerPaginator, retry_after
from tap_honeybadger.streams import Deploys, Projects
from tap_honeybadger.tap import TapHoneybadger

NOW = 1_800_000_000.0
RETRY_AFTER = 42
SECOND_ATTEMPT_WAIT = 4


def make_response(
    body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    status: int = HTTPStatus.OK,
) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(body or {}).encode()
    response.headers.update(headers or {})
    return response


@pytest.fixture
def tap() -> TapHoneybadger:
    return TapHoneybadger(config={"auth_token": "hbu_test"}, validate_config=True)


@pytest.mark.parametrize(
    ("links", "expected"),
    [
        pytest.param(
            {"next": "/v3/projects?page=2", "prev": None},
            "/v3/projects?page=2",
            id="next",
        ),
        pytest.param(
            {"older": "/v3/x/deploys?before=abc", "newer": None},
            "/v3/x/deploys?before=abc",
            id="older",
        ),
        pytest.param(
            {"next": None},
            None,
            id="last-page",
        ),
        pytest.param(
            None,
            None,
            id="no-links",
        ),
    ],
)
def test_paginator(links: dict[str, str | None] | None, expected: str | None) -> None:
    body = {"data": []} if links is None else {"data": [], "links": links}
    assert HoneybadgerPaginator().get_next_url(make_response(body)) == expected


@pytest.mark.parametrize(
    ("headers", "expected"),
    [
        pytest.param(
            {"Retry-After": "30"},
            30,
            id="retry-after-seconds",
        ),
        pytest.param(
            {"Retry-After": "Fri, 15 Jan 2027 08:00:30 GMT"},
            30,
            id="retry-after-date",
        ),
        pytest.param(
            {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": str(int(NOW) + 90)},
            90,
            id="rate-limit-reset",
        ),
        pytest.param(
            {"X-RateLimit-Remaining": "10", "X-RateLimit-Reset": str(int(NOW) + 90)},
            None,
            id="rate-limit-not-exhausted",
        ),
        pytest.param({}, None, id="no-headers"),
    ],
)
def test_retry_after(headers: dict[str, str], expected: float | None) -> None:
    response = make_response(headers=headers, status=HTTPStatus.TOO_MANY_REQUESTS)
    assert retry_after(response, now=NOW) == expected


def test_retry_after_without_response() -> None:
    assert retry_after(None) is None


def test_next_page_request_follows_link(tap: TapHoneybadger) -> None:
    stream = Deploys(tap=tap)
    context = {"project_id": "Xk9mZp"}
    first = stream.get_http_request(page=PageContext(context, None))
    assert first.url == "https://app.honeybadger.io/v3/projects/Xk9mZp/deploys"
    assert first.params == {"limit": 100}

    token = urlparse("/v3/projects/Xk9mZp/deploys?limit=100&before=abc")
    second = stream.get_http_request(page=PageContext(context, token))
    assert second.url == first.url
    assert second.params == {"limit": "100", "before": "abc"}


def test_offset_page_size(tap: TapHoneybadger) -> None:
    assert Projects(tap=tap).get_url_params(None, None) == {"per_page": 100}


def test_wait_generator_uses_retry_after(tap: TapHoneybadger) -> None:
    stream = Projects(tap=tap)
    wait = stream.backoff_wait_generator()
    wait.send(None)
    limited = make_response(
        headers={"Retry-After": str(RETRY_AFTER)},
        status=HTTPStatus.TOO_MANY_REQUESTS,
    )
    assert wait.send(RetriableAPIError("rate limited", limited)) == RETRY_AFTER
    failed = make_response(status=HTTPStatus.BAD_GATEWAY)
    assert wait.send(RetriableAPIError("bad gateway", failed)) == SECOND_ATTEMPT_WAIT
