"""Tests standard tap features using the built-in SDK tests library.

Copyright (c) 2026 Edgar-Ramírez Mondragón
"""

from __future__ import annotations

from typing import Any

from singer_sdk.testing import SuiteConfig, get_tap_test_class

from tap_honeybadger.tap import TapHoneybadger

SAMPLE_CONFIG: dict[str, Any] = {}

TestTapHoneybadger = get_tap_test_class(
    TapHoneybadger,
    config=SAMPLE_CONFIG,
    suite_config=SuiteConfig(
        max_records_limit=10,
        ignore_no_records_for_streams=[
            # The test account has none of these. The test suite seeds faults,
            # notices, affected users and deploys (see conftest.py)
            "account_invitations",
            "comments",
            "sites",
            "uptime_checks",
            "outages",
            "check_ins",
            "check_in_events",
            "integrations",
            "dashboards",
            "alarms",
            "alarm_history",
            "teams",
            "team_members",
            "team_invitations",
            "status_pages",
            "status_page_incidents",
            "incident_updates",
        ],
    ),
)
