"""Honeybadger tap class.

Copyright (c) 2026 Edgar-Ramírez Mondragón
"""

from __future__ import annotations

from typing import override

from singer_sdk import Stream, Tap
from singer_sdk import typing as th

from tap_honeybadger import streams
from tap_honeybadger.client import DEFAULT_API_URL

STREAM_TYPES: tuple[type[Stream], ...] = (
    streams.Account,
    streams.AccountMembers,
    streams.AccountInvitations,
    streams.Projects,
    streams.Faults,
    streams.Notices,
    streams.Comments,
    streams.AffectedUsers,
    streams.Sites,
    streams.UptimeChecks,
    streams.Outages,
    streams.CheckIns,
    streams.CheckInEvents,
    streams.Deploys,
    streams.Environments,
    streams.IngestionKeys,
    streams.Integrations,
    streams.Dashboards,
    streams.Alarms,
    streams.AlarmHistory,
    streams.InsightsStreams,
    streams.Teams,
    streams.TeamMembers,
    streams.TeamInvitations,
    streams.StatusPages,
    streams.StatusPageIncidents,
    streams.IncidentUpdates,
)


class TapHoneybadger(Tap):
    """Singer tap for Honeybadger."""

    name = "tap-honeybadger"

    config_jsonschema = th.PropertiesList(
        th.Property(
            "auth_token",
            th.StringType,
            required=True,
            secret=True,
            description=(
                "Honeybadger API token: a personal token (`hbu_...`) or an account token "
                "(`hba_...`) with read scopes"
            ),
        ),
        th.Property(
            "api_url",
            th.URIType,
            default=DEFAULT_API_URL,
            description=(
                "Base URL of the Honeybadger v3 API. Use `https://eu-app.honeybadger.io/v3` "
                "for accounts in the EU region."
            ),
        ),
    ).to_dict()

    @override
    def discover_streams(self) -> list[Stream]:
        return [stream_type(tap=self) for stream_type in STREAM_TYPES]
