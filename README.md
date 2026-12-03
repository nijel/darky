# darky

Wishes tracking application.

[![CI status](https://github.com/nijel/darky/actions/workflows/test.yml/badge.svg)](https://github.com/nijel/darky/actions/workflows/test.yml)
[![Translation status](https://hosted.weblate.org/widgets/darky/-/shields-badge.svg)](https://hosted.weblate.org/engage/darky/?utm_source=widget)
[![codecov](https://codecov.io/gh/nijel/darky/branch/master/graph/badge.svg)](https://codecov.io/gh/nijel/darky)
[![pre-commit.ci status](https://results.pre-commit.ci/badge/github/nijel/darky/master.svg)](https://results.pre-commit.ci/latest/github/nijel/darky/master)

## Local development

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
