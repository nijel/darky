# darky

Wishes tracking application.

[![CI status](https://github.com/nijel/darky/actions/workflows/test.yml/badge.svg)](https://github.com/nijel/darky/actions/workflows/test.yml)
[![Translation status](https://hosted.weblate.org/widgets/darky/-/shields-badge.svg)](https://hosted.weblate.org/engage/darky/?utm_source=widget)
[![codecov](https://codecov.io/gh/nijel/darky/branch/master/graph/badge.svg)](https://codecov.io/gh/nijel/darky)
[![pre-commit.ci status](https://results.pre-commit.ci/badge/github/nijel/darky/master.svg)](https://results.pre-commit.ci/latest/github/nijel/darky/master)

## Local development

Darky requires Python 3.13 or newer within the range in `pyproject.toml`.
Install uv and GNU gettext, then run these commands from the repository root.
uv uses the Python version in `.python-version` by default.

```sh
uv sync --locked
uv run --locked python manage.py compilemessages
uv run --locked python manage.py migrate
uv run --locked python manage.py runserver
```

Run the Django tests and set up the Git hooks with these commands.

```sh
uv run --locked python manage.py test
uv run --locked pre-commit install
uv run --locked pre-commit run --all-files
```

For a runtime-only environment, use `uv sync --locked --no-default-groups`.
To update a direct dependency, change its pin in `pyproject.toml`, run
`uv lock`, and commit the updated manifest and lockfile together.

## Containers and deployment

Set `DJANGO_SECRET_KEY` to a unique secret and build and start Darky with Docker
Compose. The app listens at http://localhost:8000. Compose applies migrations
in a one-shot service before starting the app and stores the SQLite database
in a named volume.

```sh
export DJANGO_SECRET_KEY="$(openssl rand -hex 32)"
docker compose build migrate
docker compose up --wait --no-build
```

For PostgreSQL 17, set `DARKY_DB_PASSWORD` and start with both Compose files.

```sh
docker compose -f compose.yml -f compose.postgresql.yml up --wait --no-build
```

For an external PostgreSQL server, supply `DARKY_DB_ENGINE=postgresql` and
`DARKY_DB_HOST`, `DARKY_DB_NAME`, `DARKY_DB_USER`, and `DARKY_DB_PASSWORD`
to both the migration and app containers. `DARKY_DB_PORT` defaults to 5432.
For SQLite with a bind mount, give UID 10001 write access to `/data`.

The container checks `http://127.0.0.1:8000/healthz` for HTTP 200 and a
plain-text body of `ok` followed by a newline. This checks that Django can
serve requests. Database availability can be monitored separately.

For a public deployment, set `DJANGO_ALLOWED_HOSTS` to a space-separated list
of hostnames. Terminate HTTPS at the reverse proxy and set `DARKY_HTTPS=1`
for secure cookies and for Django to recognize the proxy's
`X-Forwarded-Proto` header. Configure the proxy to overwrite that header.
Set `DJANGO_CSRF_TRUSTED_ORIGINS` to a space-separated list of full origins
if requests need to come from additional trusted origins.

## Releases

Each successful push to `master` publishes the container that passed the
SQLite and PostgreSQL smoke tests to `ghcr.io/nijel/darky:sha-<full-commit-sha>`.
The publishing jobs use the `ghcr-publish` GitHub environment, whose
deployment branch policy allows only `master`.
Set GHCR package visibility to public if deployments need anonymous pulls.

**Release** runs on Sundays at 10:00 UTC. To release on demand, wait until
**Test and publish** succeeds for the current `master` commit and select
**Actions → Release → Run workflow** on `master`. GitHub uses
`vYEAR.MONTH.RELEASE` and GHCR uses the same version without `v`. The month
is in UTC and the counter starts at zero. If a run fails, rerun it in Actions
to resume the same release. If CI has yet to publish the SHA image, wait for
CI before retrying.

Deploy the digest-qualified reference in the GitHub release. Back up the
database, set `DARKY_IMAGE` to that reference, then run `docker compose pull`
and `docker compose up --wait --no-build` with the same Compose files and
environment as the existing deployment.

## License

Copyright (C) 2008 - 2016 Michal Čihař michal@cihar.com

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY
WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A
PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with
this program. If not, see https://www.gnu.org/licenses/.
