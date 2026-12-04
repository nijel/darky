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
login_page=$(curl --silent --show-error --fail "$base_url/login/")
grep -F 'name="username"' <<< "$login_page"
stylesheet=$(sed -nE 's@.*href="(/static/darky/style\.[0-9a-f]{12}\.css)".*@\1@p' <<< "$login_page")
test -n "$stylesheet"
curl --silent --show-error --fail "$base_url$stylesheet" --output /dev/null
for asset in darky/navigation.js admin/css/base.css; do
    asset_url=$(compose exec -T web python -c \
        'import sys; import django; from django.templatetags.static import static; django.setup(); print(static(sys.argv[1]))' \
        "$asset")
    [[ "$asset_url" =~ \.[0-9a-f]{12}\. ]]
    curl --silent --show-error --fail "$base_url$asset_url" --output /dev/null
done

compose exec -T web python manage.py shell -c \
    "from django.db import connection; from django.contrib.auth.models import User; assert connection.vendor == '$vendor'; User.objects.create_user(username='container-smoke')"
compose up --wait --no-build --force-recreate --no-deps web
compose exec -T web python manage.py shell -c \
    "from django.contrib.auth.models import User; assert User.objects.filter(username='container-smoke').exists()"
