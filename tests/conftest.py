"""Pytest configuration for tests in this directory.

Copyright (c) 2026 Edgar-Ramírez Mondragón
"""

from __future__ import annotations

import logging
import os
import platform
import time
from typing import Any

import pytest
import requests

from tap_honeybadger.client import DEFAULT_API_URL

REPORTING_API_URL = "https://api.honeybadger.io/v1"
TIMEOUT = 30

#: Honeybadger keeps notices for 15 days on its free plan. Tests run weekly, so report
#: a new one well before the last one is purged.
MAX_NOTICE_AGE = 5 * 24 * 60 * 60

logger = logging.getLogger(__name__)

pytest_plugins = "pytester"


def _get(
    session: requests.Session,
    path: str,
    params: dict[str, int] | None = None,
) -> list[dict[str, str]]:
    response = session.get(f"{DEFAULT_API_URL}{path}", params=params, timeout=TIMEOUT)
    response.raise_for_status()
    data: list[dict[str, str]] = response.json()["data"]
    return data


@pytest.fixture(scope="session", autouse=True)
def seed_data() -> None:
    """Report an error and a deployment, if the account has no recent ones.

    This gives the fault and deploy streams data to test. A fault outlives its
    notices, which Honeybadger purges after the retention period, so an error is
    reported again unless a fault occurred recently. A deployment is reported only if
    there is none.

    Honeybadger processes reports asynchronously, so they may only show up in the
    next test run.
    """
    token = os.environ.get("TAP_HONEYBADGER_AUTH_TOKEN")
    if not token:
        return

    # Seeding is best-effort: a failure here must not fail the tests
    with requests.Session() as session:
        session.headers["Authorization"] = f"Bearer {token}"
        try:
            projects = _get(session, "/projects")
            if not projects:
                return
            project_path = f"/projects/{projects[0]['id']}"
            occurred_after = int(time.time()) - MAX_NOTICE_AGE
            has_recent_faults = bool(
                _get(
                    session,
                    f"{project_path}/faults",
                    {"per_page": 1, "occurred_after": occurred_after},
                )
            )
            has_deploys = bool(_get(session, f"{project_path}/deploys", {"limit": 1}))
            if has_recent_faults and has_deploys:
                return
            keys = _get(session, f"{project_path}/ingestion_keys")
        except requests.RequestException:
            logger.exception("Could not check whether to seed data")
            return
        if not keys:
            return

    headers = {"X-API-Key": keys[0]["key"], "Accept": "application/json"}
    revision = os.environ.get("GITHUB_SHA", "local")
    repository = os.environ.get("GITHUB_REPOSITORY", "reservoir-data/tap-honeybadger")

    notice: dict[str, Any] = {
        "notifier": {"name": "tap-honeybadger-tests", "version": "0.0.0"},
        "error": {
            "class": "SeedDataError",
            "message": "SeedDataError: reported by the tap-honeybadger test suite",
            "tags": ["seed"],
            "fingerprint": "tap-honeybadger-seed",
            "backtrace": [{"number": "1", "file": "tests/conftest.py", "method": "seed_data"}],
        },
        "request": {"context": {"user_id": "seed-user", "user_email": "seed@example.com"}},
        "server": {
            "environment_name": "ci",
            "hostname": platform.node(),
            "revision": revision,
        },
    }
    deploy: dict[str, Any] = {
        "deploy": {
            "environment": "ci",
            "revision": revision,
            "repository": f"https://github.com/{repository}",
            "local_username": os.environ.get("GITHUB_ACTOR", "tap-honeybadger"),
        },
    }

    reports = [("/notices", notice)] if not has_recent_faults else []
    if not has_deploys:
        reports.append(("/deploys", deploy))

    for path, payload in reports:
        try:
            requests.post(
                f"{REPORTING_API_URL}{path}",
                json=payload,
                headers=headers,
                timeout=TIMEOUT,
            ).raise_for_status()
        except requests.RequestException:
            logger.exception("Could not seed %s", path)
