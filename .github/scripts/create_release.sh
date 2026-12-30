#!/usr/bin/env bash
set -euo pipefail

# Usage: create_release.sh <version> <current_branch>
#
# Updates VERSION, app/pyproject.toml and backend/pyproject.toml, refreshes
# both uv.lock files, validates all version sources, commits and pushes the
# bump to current_branch, then creates the release branch and version tag.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

if [ "$#" -ne 2 ]; then
    echo "Usage: $0 <version> <current_branch>" >&2
    exit 1
fi

VERSION="$1"
CURRENT_BRANCH="${2#refs/heads/}"

echo "Creating release for version: $VERSION"
echo "Current branch: $CURRENT_BRANCH"

"$ROOT_DIR/.github/scripts/validate_semver.sh" "$VERSION" >/dev/null

if git rev-parse -q --verify "refs/tags/v$VERSION" >/dev/null 2>&1; then
    echo "Error: tag v$VERSION already exists" >&2
    exit 1
fi

if ! command -v uv >/dev/null 2>&1; then
    echo "Error: uv is required to refresh uv.lock files" >&2
    exit 1
fi

git config user.name "github-actions[bot]"
git config user.email "github-actions[bot]@users.noreply.github.com"

printf '%s\n' "$VERSION" > VERSION

python3 - "$VERSION" <<'PY'
import re
import sys
from pathlib import Path

version = sys.argv[1]

for filename in ("app/pyproject.toml", "backend/pyproject.toml"):
    path = Path(filename)
    content = path.read_text()
    updated, count = re.subn(
        r'(?m)^version = "[^"]*"',
        f'version = "{version}"',
        content,
        count=1,
    )
    if count != 1:
        raise SystemExit(f"Error: could not find version in {filename}")
    path.write_text(updated)
PY

echo "Updating uv.lock files..."
(cd app && uv lock)
(cd backend && uv lock)

echo "Validating version sources..."
"$ROOT_DIR/.github/scripts/extract_version.sh"

echo "Committing version changes..."
git add VERSION app/pyproject.toml app/uv.lock backend/pyproject.toml backend/uv.lock RELEASE_NOTES.md
if git diff --cached --quiet; then
    echo "Error: no version changes to commit" >&2
    exit 1
fi
git commit -m "chore: bump version to $VERSION"
git push origin "$CURRENT_BRANCH"

NEW_BRANCH_NAME="release/$VERSION"

echo "Creating tag: v$VERSION"
git tag "v$VERSION"
git push origin "v$VERSION"

echo "Creating release branch: $NEW_BRANCH_NAME"
git checkout -b "$NEW_BRANCH_NAME"
git push origin "$NEW_BRANCH_NAME"

echo ""
echo "Updated version to $VERSION"
echo "Created branch '$NEW_BRANCH_NAME'"
echo "Created and pushed tag v$VERSION"
echo "The publish workflow will now build Docker images and create the GitHub release"
