#!/usr/bin/env bash
set -euo pipefail

# Usage: get_previous_version.sh [version]
#
# Extracts versions from the git history of the root VERSION file, filters
# duplicates and reverts, and either lists them (no argument) or prints the
# version preceding <version> (or the latest version if <version> is newer).

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VALIDATE_SEMVER="$SCRIPT_DIR/validate_semver.sh"

usage() {
    echo "Usage: $0 [version]" >&2
    exit 1
}

if [ "$#" -gt 1 ]; then
    echo "Error: Too many arguments" >&2
    usage
fi

versions=()
dates=()
seen=""
max_version=""

while IFS='|' read -r commit_hash date_human; do
    version="$(git show "$commit_hash:VERSION" 2>/dev/null | tr -d '[:space:]' || true)"
    [ -n "$version" ] || continue

    if ! bash "$VALIDATE_SEMVER" "$version" >/dev/null 2>&1; then
        continue
    fi

    case "$seen" in
        *"|$version|"*) continue ;;
    esac

    if [ -n "$max_version" ] && \
       bash "$VALIDATE_SEMVER" "$version" ">$max_version" >/dev/null 2>&1; then
        continue
    fi

    versions+=("$version")
    dates+=("$date_human")
    seen="${seen}|${version}|"
    max_version="$version"
done < <(git log --all --format="%H|%ci" -- VERSION)

if [ "$#" -eq 0 ]; then
    echo "Recent versions:"
    i=0
    while [ "$i" -lt "${#versions[@]}" ]; do
        echo "${versions[$i]} | ${dates[$i]}"
        i=$((i + 1))
    done
    exit 0
fi

REQUESTED_VERSION="$1"

if [ "${#versions[@]}" -eq 0 ]; then
    echo "Error: No version history found" >&2
    exit 1
fi

LATEST_VERSION="${versions[0]}"

if bash "$VALIDATE_SEMVER" "$REQUESTED_VERSION" ">$LATEST_VERSION" >/dev/null 2>&1; then
    echo "$LATEST_VERSION"
    exit 0
fi

i=0
while [ "$i" -lt "${#versions[@]}" ]; do
    if [ "${versions[$i]}" = "$REQUESTED_VERSION" ]; then
        next_idx=$((i + 1))
        if [ "$next_idx" -lt "${#versions[@]}" ]; then
            echo "${versions[$next_idx]}"
            exit 0
        fi
        echo "Error: No previous version found (this is the oldest version)" >&2
        exit 1
    fi
    i=$((i + 1))
done

echo "Error: Version $REQUESTED_VERSION not found in git history" >&2
exit 1
