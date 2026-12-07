# tap-honeybadger

Singer tap for [Honeybadger.io](https://honeybadger.io/).

Built with the [Meltano Tap SDK](https://sdk.meltano.com) for Singer Taps.

## Capabilities

- `catalog`
- `state`
- `discover`
- `about`
- `stream-maps`
- `schema-flattening`
- `batch`

## Settings

| Setting | Required | Default | Description |
| :--------- | :------- | :------------------------------ | :----------------------------------------------------------------------------------------------- |
| auth_token | True | None | Honeybadger API token: a personal token (`hbu_...`) or an account token (`hba_...`) with read scopes |
| api_url | False | https://app.honeybadger.io/v3 | Base URL of the Honeybadger v3 API. Use `https://eu-app.honeybadger.io/v3` for accounts in the EU region. |

### Inherited Singer SDK Settings

| Setting | Required | Default | Description |
| :-------------------------------- | :------- | :------ | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| stream_maps | False | None | Config object for stream maps capability. For more information check out [Stream Maps](https://sdk.meltano.com/en/latest/stream_maps.html). |
| stream_map_config | False | None | User-defined config values to be used within map expressions. |
| faker_config | False | None | Config for the [`Faker`](https://faker.readthedocs.io/en/master/) instance variable `fake` used within map expressions. Only applicable if the plugin specifies `faker` as an additional dependency (through the `singer-sdk` `faker` extra or directly). |
| faker_config.seed | False | None | Value to seed the Faker generator for deterministic output: https://faker.readthedocs.io/en/master/#seeding-the-generator |
| faker_config.locale | False | None | One or more LCID locale strings to produce localized output for: https://faker.readthedocs.io/en/master/#localization |
| flattening_enabled | False | None | 'True' to enable schema flattening and automatically expand nested properties. |
| flattening_max_depth | False | None | The max depth to flatten schemas. |
| batch_config | False | None | |
| batch_config.encoding | False | None | Specifies the format and compression of the batch files. |
| batch_config.encoding.format | False | None | Format to use for batch files. |
| batch_config.encoding.compression | False | None | Compression format to use for batch files. |
| batch_config.storage | False | None | Defines the storage layer to use when writing batch files |
| batch_config.storage.root | False | None | Root path to use when writing batch files. |
| batch_config.storage.prefix | False | None | Prefix to use when writing batch files. |

A full list of supported settings and capabilities is available by running: `tap-honeybadger --about`

### Source Authentication and Authorization

The tap uses the [Honeybadger v3 API](https://docs.honeybadger.io/api/v3/), which takes an API token as a Bearer token:

- A personal token (`hbu_...`) reads every account the user belongs to. Create one in the [user profile page](https://app.honeybadger.io/users/edit).
- An account token (`hba_...`) reads a single account. Create one in the account settings.

Give the token the read scopes of the streams you want to sync. Status page incidents need the `incidents:read` scope.

The v3 API allows 360 requests per hour by default. When the tap hits the limit it waits for as long as the `Retry-After` header says, then retries.

## Streams

Stream schemas come from the [Honeybadger v3 OpenAPI document](https://docs.honeybadger.io/api/v3/openapi.json), bundled in `src/tap_honeybadger/openapi.json`.

| Stream | Parent | Endpoint |
| :---------------------- | :---------------------- | :------------------------------------------------------------------ |
| `account` | | `/account` |
| `account_members` | | `/account/members` |
| `account_invitations` | | `/account/invitations` |
| `projects` | | `/projects` |
| `faults` | `projects` | `/projects/{project_id}/faults` |
| `notices` | `faults` | `/projects/{project_id}/faults/{fault_id}/notices` |
| `comments` | `faults` | `/projects/{project_id}/faults/{fault_id}/comments` |
| `affected_users` | `faults` | `/projects/{project_id}/faults/{fault_id}/affected_users` |
| `sites` | `projects` | `/projects/{project_id}/sites` |
| `uptime_checks` | `sites` | `/projects/{project_id}/sites/{site_id}/checks` |
| `outages` | `sites` | `/projects/{project_id}/sites/{site_id}/outages` |
| `check_ins` | `projects` | `/projects/{project_id}/check_ins` |
| `check_in_events` | `check_ins` | `/projects/{project_id}/check_ins/{check_in_id}/events` |
| `deploys` | `projects` | `/projects/{project_id}/deploys` |
| `environments` | `projects` | `/projects/{project_id}/environments` |
| `ingestion_keys` | `projects` | `/projects/{project_id}/ingestion_keys` |
| `integrations` | `projects` | `/projects/{project_id}/integrations` |
| `dashboards` | `projects` | `/projects/{project_id}/dashboards` |
| `alarms` | `projects` | `/projects/{project_id}/alarms` |
| `alarm_history` | `alarms` | `/projects/{project_id}/alarms/{alarm_id}/history` |
| `insights_streams` | `projects` | `/projects/{project_id}/streams` |
| `teams` | | `/teams` |
| `team_members` | `teams` | `/teams/{team_id}/members` |
| `team_invitations` | `teams` | `/teams/{team_id}/invitations` |
| `status_pages` | | `/status_pages` |
| `status_page_incidents` | `status_pages` | `/status_pages/{status_page_id}/incidents` |
| `incident_updates` | `status_page_incidents` | `/status_pages/{status_page_id}/incidents/{incident_id}/updates` |

To update the bundled OpenAPI document and the catalog snapshots in `tests/__snapshots__`:

```bash
uv run scripts/update_catalog.py
uv run pytest --snapshot-update tests/test_schema_evolution.py
```

The [Update Catalog](.github/workflows/update_catalog.yaml) workflow does this every Friday, and opens a pull request if the catalog changed.

## Usage

You can easily run `tap-honeybadger` by itself or in a pipeline using [Meltano](https://meltano.com/).

### Executing the Tap Directly

```bash
tap-honeybadger --version
tap-honeybadger --help
tap-honeybadger --config CONFIG --discover > ./catalog.json
```

## Developer Resources

### Initialize your Development Environment

```bash
uv tool install --with tox-uv tox
```

### Create and Run Tests

Run all tests:

The tests sync from a real Honeybadger account, so set `TAP_HONEYBADGER_AUTH_TOKEN` first. If the account's first project has no faults or no deploys yet, the tests report an error or a deployment to it first, so the `faults`, `notices`, `affected_users` and `deploys` streams have data.

```bash
tox run-parallel
```

### Testing with [Meltano](https://www.meltano.com)

_**Note:** This tap will work in any Singer environment and does not require Meltano.
Examples here are for convenience and to streamline end-to-end orchestration scenarios._

Your project comes with a custom `meltano.yml` project file already created. Go ahead and [install Meltano](https://docs.meltano.com/getting-started/installation/) if you haven't already.

1. Install all plugins

   ```bash
   meltano install
   ```

1. Check that the extractor is working properly

   ```bash
   meltano invoke tap-honeybadger --version
   ```

1. Execute an ELT pipeline

   ```bash
   meltano run tap-honeybadger target-jsonl
   ```

### SDK Dev Guide

See the [dev guide](https://sdk.meltano.com/en/latest/dev_guide.html) for more instructions on how to use the SDK to
develop your own taps and targets.
