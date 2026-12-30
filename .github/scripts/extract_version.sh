#!/usr/bin/env bash
set -euo pipefail

# Usage:
#   extract_version.sh [branch_name]
#
# Reads the project version from the root VERSION file, validates it and
# verifies that app/pyproject.toml and backend/pyproject.toml match.
# If branch_name is release/<version>, validates that it matches too.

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

read_toml_version() {
    local file="$1"
    if [ ! -f "$file" ]; then
        echo "Error: $file not found" >&2
        return 1
    fi
    sed -n 's/^version = "\([^"]*\)".*/\1/p' "$file" | head -n 1
}

APP_VERSION="$(read_toml_version app/pyproject.toml)"
BACKEND_VERSION="$(read_toml_version backend/pyproject.toml)"

if [ "$APP_VERSION" != "$VERSION" ] || [ "$BACKEND_VERSION" != "$VERSION" ]; then
    echo "Error: version mismatch detected:" >&2
    echo "  VERSION:               $VERSION" >&2
    echo "  app/pyproject.toml:    $APP_VERSION" >&2
    echo "  backend/pyproject.toml: $BACKEND_VERSION" >&2
    exit 1
fi

if [ "$#" -gt 0 ]; then
    BRANCH="${1#refs/heads/}"
    case "$BRANCH" in
        release/*)
            BRANCH_VERSION="${BRANCH#release/}"
            if [ "$BRANCH_VERSION" != "$VERSION" ]; then
                echo "Error: branch version '$BRANCH_VERSION' does not match VERSION '$VERSION'" >&2
                exit 1
            fi
            ;;
    esac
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
