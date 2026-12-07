"""Stream type classes for tap-honeybadger.

Copyright (c) 2026 Edgar-Ramírez Mondragón
"""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from singer_sdk import StreamSchema

from tap_honeybadger.client import (
    OPENAPI_SCHEMA,
    HoneybadgerStream,
    OffsetPaginatedStream,
    TimeSeriesStream,
)

if TYPE_CHECKING:
    from singer_sdk.helpers.types import Context, Record


# Account


class Account(HoneybadgerStream):
    """The account the token belongs to, or the user's first account."""

    name = "account"
    path = "/account"
    primary_keys = ("id",)
    records_jsonpath = "$.data"
    schema = StreamSchema(OPENAPI_SCHEMA, key="Account")


class AccountMembers(OffsetPaginatedStream):
    """Account members."""

    name = "account_members"
    path = "/account/members"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="AccountMember")


class AccountInvitations(OffsetPaginatedStream):
    """Account invitations."""

    name = "account_invitations"
    path = "/account/invitations"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="AccountInvitation")


# Projects


class Projects(OffsetPaginatedStream):
    """Projects."""

    name = "projects"
    path = "/projects"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Project")

    @override
    def generate_child_contexts(self, record: Record, context: Context | None) -> list[Context]:
        return [{"project_id": record["id"]}]


class Faults(OffsetPaginatedStream):
    """Faults."""

    name = "faults"
    path = "/projects/{project_id}/faults"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Fault")
    parent_stream_type = Projects

    @override
    def generate_child_contexts(self, record: Record, context: Context | None) -> list[Context]:
        return [{"project_id": record["project_id"], "fault_id": record["id"]}]


class Notices(TimeSeriesStream):
    """Notices, the individual occurrences of a fault."""

    name = "notices"
    path = "/projects/{project_id}/faults/{fault_id}/notices"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Notice")
    parent_stream_type = Faults


class Comments(TimeSeriesStream):
    """Fault comments."""

    name = "comments"
    path = "/projects/{project_id}/faults/{fault_id}/comments"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Comment")
    parent_stream_type = Faults


class AffectedUsers(HoneybadgerStream):
    """Users affected by a fault, with how many notices each one saw."""

    name = "affected_users"
    path = "/projects/{project_id}/faults/{fault_id}/affected_users"
    primary_keys = ("project_id", "fault_id", "user")
    schema = StreamSchema(OPENAPI_SCHEMA, key="AffectedUser")
    parent_stream_type = Faults

    @override
    def post_process(self, row: Record, context: Context | None = None) -> Record | None:
        if context is not None:
            row["project_id"] = context["project_id"]
            row["fault_id"] = context["fault_id"]
        return row


class Sites(OffsetPaginatedStream):
    """Uptime monitoring sites."""

    name = "sites"
    path = "/projects/{project_id}/sites"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Site")
    parent_stream_type = Projects

    @override
    def generate_child_contexts(self, record: Record, context: Context | None) -> list[Context]:
        return [{"project_id": record["project_id"], "site_id": record["id"]}]


class UptimeChecks(TimeSeriesStream):
    """Uptime checks of a site."""

    name = "uptime_checks"
    path = "/projects/{project_id}/sites/{site_id}/checks"
    primary_keys = ("site_id", "created_at", "location")
    schema = StreamSchema(OPENAPI_SCHEMA, key="UptimeCheck")
    parent_stream_type = Sites

    @override
    def post_process(self, row: Record, context: Context | None = None) -> Record | None:
        if context is not None:
            row["project_id"] = context["project_id"]
            row["site_id"] = context["site_id"]
        return row


class Outages(TimeSeriesStream):
    """Outages of a site."""

    name = "outages"
    path = "/projects/{project_id}/sites/{site_id}/outages"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Outage")
    parent_stream_type = Sites


class CheckIns(OffsetPaginatedStream):
    """Check-ins."""

    name = "check_ins"
    path = "/projects/{project_id}/check_ins"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="CheckIn")
    parent_stream_type = Projects

    @override
    def generate_child_contexts(self, record: Record, context: Context | None) -> list[Context]:
        return [{"project_id": record["project_id"], "check_in_id": record["id"]}]


class CheckInEvents(TimeSeriesStream):
    """Events of a check-in."""

    name = "check_in_events"
    path = "/projects/{project_id}/check_ins/{check_in_id}/events"
    primary_keys = ("check_in_id", "created_at")
    schema = StreamSchema(OPENAPI_SCHEMA, key="CheckInEvent")
    parent_stream_type = CheckIns


class Deploys(TimeSeriesStream):
    """Deployments."""

    name = "deploys"
    path = "/projects/{project_id}/deploys"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Deploy")
    parent_stream_type = Projects


class Environments(OffsetPaginatedStream):
    """Project environments."""

    name = "environments"
    path = "/projects/{project_id}/environments"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Environment")
    parent_stream_type = Projects


class IngestionKeys(OffsetPaginatedStream):
    """Keys that apps use to report data to a project."""

    name = "ingestion_keys"
    path = "/projects/{project_id}/ingestion_keys"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="IngestionKey")
    parent_stream_type = Projects


class Integrations(OffsetPaginatedStream):
    """Project integrations."""

    name = "integrations"
    path = "/projects/{project_id}/integrations"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Integration")
    parent_stream_type = Projects


class Dashboards(OffsetPaginatedStream):
    """Insights dashboards."""

    name = "dashboards"
    path = "/projects/{project_id}/dashboards"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Dashboard")
    parent_stream_type = Projects


class Alarms(HoneybadgerStream):
    """Insights alarms."""

    name = "alarms"
    path = "/projects/{project_id}/alarms"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Alarm")
    parent_stream_type = Projects

    @override
    def generate_child_contexts(self, record: Record, context: Context | None) -> list[Context]:
        return [{"project_id": record["project_id"], "alarm_id": record["id"]}]


class AlarmHistory(HoneybadgerStream):
    """Evaluation history of an alarm."""

    name = "alarm_history"
    path = "/projects/{project_id}/alarms/{alarm_id}/history"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="AlarmHistoryEntry")
    parent_stream_type = Alarms


class InsightsStreams(OffsetPaginatedStream):
    """Insights event streams."""

    name = "insights_streams"
    path = "/projects/{project_id}/streams"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Stream")
    parent_stream_type = Projects


# Teams


class Teams(OffsetPaginatedStream):
    """Teams."""

    name = "teams"
    path = "/teams"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="Team")

    @override
    def generate_child_contexts(self, record: Record, context: Context | None) -> list[Context]:
        return [{"team_id": record["id"]}]


class TeamMembers(OffsetPaginatedStream):
    """Team members."""

    name = "team_members"
    path = "/teams/{team_id}/members"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="TeamMember")
    parent_stream_type = Teams


class TeamInvitations(OffsetPaginatedStream):
    """Team invitations."""

    name = "team_invitations"
    path = "/teams/{team_id}/invitations"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="TeamInvitation")
    parent_stream_type = Teams


# Status pages


class StatusPages(OffsetPaginatedStream):
    """Status pages."""

    name = "status_pages"
    path = "/status_pages"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="StatusPage")

    @override
    def generate_child_contexts(self, record: Record, context: Context | None) -> list[Context]:
        return [{"status_page_id": record["id"]}]


class StatusPageIncidents(TimeSeriesStream):
    """Status page incidents."""

    name = "status_page_incidents"
    path = "/status_pages/{status_page_id}/incidents"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="StatusPageIncident")
    parent_stream_type = StatusPages

    @override
    def generate_child_contexts(self, record: Record, context: Context | None) -> list[Context]:
        return [{"status_page_id": record["status_page_id"], "incident_id": record["id"]}]


class IncidentUpdates(TimeSeriesStream):
    """Updates posted to a status page incident."""

    name = "incident_updates"
    path = "/status_pages/{status_page_id}/incidents/{incident_id}/updates"
    primary_keys = ("id",)
    schema = StreamSchema(OPENAPI_SCHEMA, key="IncidentUpdate")
    parent_stream_type = StatusPageIncidents
