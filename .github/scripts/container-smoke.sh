#!/usr/bin/env bash
set -euo pipefail

database=$1
compose_files=(-f compose.yml)
case "$database" in
    sqlite3) vendor=sqlite ;;
    postgresql)
        vendor=postgresql
        compose_files+=(-f compose.postgresql.yml)
        ;;
    *) exit 2 ;;
esac

export DJANGO_SECRET_KEY=darky-container-smoke-test
export DARKY_DB_PASSWORD=darky-container-smoke-test
export DARKY_HTTPS=0
export DARKY_IMAGE=${DARKY_IMAGE:-darky:local}

compose() {
    docker compose --project-name "darky-smoke-$database-$$" "${compose_files[@]}" "$@"
}

cleanup() {
    local status=$?
    if [ "$status" -ne 0 ]; then
        compose logs || true
    fi
    compose down --volumes
    return "$status"
}
trap cleanup EXIT

compose up --wait --no-build
base_url="http://$(compose port web 8000)"
curl --silent --show-error --fail "$base_url/healthz" | cmp - <(printf 'ok\n')
curl --silent --show-error --fail "$base_url/login/" | grep -F 'name="username"'
curl --silent --show-error --fail "$base_url/media/css/style.css" --output /dev/null
curl --silent --show-error --fail "$base_url/media/js/navigation.js" --output /dev/null
curl --silent --show-error --fail "$base_url/static/admin/css/base.css" --output /dev/null

compose exec -T web python manage.py shell -c \
    "from django.db import connection; from django.contrib.auth.models import User; assert connection.vendor == '$vendor'; User.objects.create_user(username='container-smoke')"
compose up --wait --no-build --force-recreate --no-deps web
compose exec -T web python manage.py shell -c \
    "from django.contrib.auth.models import User; assert User.objects.filter(username='container-smoke').exists()"
