#!/usr/bin/env bash
set -euo pipefail

# Usage:
#   extract_version.sh [branch_name]
#
# Reads the project version from the root VERSION file, validates it and
# verifies that app/pyproject.toml, backend/pyproject.toml and both uv.lock
# files match. If branch_name is provided it must be release/<version> and
# match the project version.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

if [ ! -f VERSION ]; then
    echo "Error: VERSION file not found in repository root" >&2
    exit 1
fi

VERSION="$(tr -d '[:space:]' < VERSION)"
if [ -z "$VERSION" ]; then
    echo "Error: VERSION file is empty" >&2
    exit 1
fi

GITHUB_OUTPUT="" "$ROOT_DIR/.github/scripts/validate_semver.sh" "$VERSION" >/dev/null

read_toml_field() {
    local file="$1"
    local field="$2"
    if [ ! -f "$file" ]; then
        echo "Error: $file not found" >&2
        return 1
    fi
    sed -n "s/^${field} = \"\\([^\"]*\\)\".*/\\1/p" "$file" | head -n 1
}

read_lock_version() {
    local file="$1"
    local package_name="$2"
    if [ ! -f "$file" ]; then
        echo "Error: $file not found" >&2
        return 1
    fi
    awk -v name="$package_name" '
        $0 == "name = \"" name "\"" { found=1; next }
        found && /^version = "/ {
            sub(/^version = "/, "")
            sub(/".*$/, "")
            print
            exit
        }
    ' "$file"
}

APP_NAME="$(read_toml_field app/pyproject.toml name)"
BACKEND_NAME="$(read_toml_field backend/pyproject.toml name)"
APP_VERSION="$(read_toml_field app/pyproject.toml version)"
BACKEND_VERSION="$(read_toml_field backend/pyproject.toml version)"
APP_LOCK_VERSION="$(read_lock_version app/uv.lock "$APP_NAME")"
BACKEND_LOCK_VERSION="$(read_lock_version backend/uv.lock "$BACKEND_NAME")"

if [ "$APP_VERSION" != "$VERSION" ] || \
   [ "$BACKEND_VERSION" != "$VERSION" ] || \
   [ "$APP_LOCK_VERSION" != "$VERSION" ] || \
   [ "$BACKEND_LOCK_VERSION" != "$VERSION" ]; then
    echo "Error: version mismatch detected:" >&2
    echo "  VERSION:                     $VERSION" >&2
    echo "  app/pyproject.toml:          ${APP_VERSION:-<missing>}" >&2
    echo "  app/uv.lock:                 ${APP_LOCK_VERSION:-<missing>}" >&2
    echo "  backend/pyproject.toml:      ${BACKEND_VERSION:-<missing>}" >&2
    echo "  backend/uv.lock:             ${BACKEND_LOCK_VERSION:-<missing>}" >&2
    exit 1
fi

if [ "$#" -gt 0 ]; then
    BRANCH="${1#refs/heads/}"
    case "$BRANCH" in
        release/*)
            BRANCH_VERSION="${BRANCH#release/}"
            ;;
        *)
            echo "Error: branch '$BRANCH' is not a release/<version> branch" >&2
            exit 1
            ;;
    esac

    if [ "$BRANCH_VERSION" != "$VERSION" ]; then
        echo "Error: branch version '$BRANCH_VERSION' does not match VERSION '$VERSION'" >&2
        exit 1
    fi
fi

CORE_VERSION="${VERSION%%+*}"
if [[ "$CORE_VERSION" == *-* ]]; then
    IS_PRERELEASE="true"
else
    IS_PRERELEASE="false"
fi

echo "Project version: $VERSION"

if [ -n "${GITHUB_OUTPUT:-}" ]; then
    {
        echo "version=$VERSION"
        echo "is_prerelease=$IS_PRERELEASE"
    } >> "$GITHUB_OUTPUT"
fi
