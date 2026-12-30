#!/usr/bin/env bash
set -euo pipefail

# Usage: create_release.sh <version>
# Updates the version in VERSION, app/pyproject.toml and backend/pyproject.toml,
# refreshes both uv.lock files and validates that all versions match.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <version>" >&2
    exit 1
fi

VERSION="$1"
"$ROOT_DIR/.github/scripts/validate_semver.sh" "$VERSION" >/dev/null

if git rev-parse -q --verify "refs/tags/v$VERSION" >/dev/null 2>&1; then
    echo "Error: tag v$VERSION already exists" >&2
    exit 1
fi

if ! command -v uv >/dev/null 2>&1; then
    echo "Error: uv is required to refresh uv.lock files" >&2
    exit 1
fi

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

echo "Refreshing uv.lock files..."
(cd app && uv lock)
(cd backend && uv lock)

"$ROOT_DIR/.github/scripts/extract_version.sh"

echo "Version files updated to $VERSION"
