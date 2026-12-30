#!/usr/bin/env bash
set -euo pipefail

# Usage: extract_release_notes.sh <version>
#
# Extracts release notes for the given version from RELEASE_NOTES.md into
# release_notes.md and appends the published GHCR image locations.

VERSION="${1:-}"

if [ -z "$VERSION" ]; then
    echo "Error: Version argument required" >&2
    echo "Usage: $0 <version>" >&2
    exit 1
fi

if [ ! -f RELEASE_NOTES.md ]; then
    echo "Error: RELEASE_NOTES.md not found" >&2
    exit 1
fi

echo "Extracting release notes for version $VERSION from RELEASE_NOTES.md"

awk -v ver="$VERSION" '
  BEGIN { printing=0 }
  /^# Release Notes - v/ {
    if ($0 == "# Release Notes - v" ver) {
      printing=1
      next
    } else if (printing) {
      exit
    }
  }
  printing { print }
' RELEASE_NOTES.md > release_notes.md

if [ ! -s release_notes.md ]; then
    echo "Error: Could not extract release notes for version $VERSION" >&2
    exit 1
fi

IMAGE_PREFIX="${IMAGE_PREFIX:-ghcr.io/${GITHUB_REPOSITORY:-vurmil/bielik_tmp}}"
IMAGE_PREFIX="$(printf '%s' "$IMAGE_PREFIX" | tr '[:upper:]' '[:lower:]')"

{
    echo ""
    echo "---"
    echo ""
    echo "### Docker Images"
    echo ""
    echo '```bash'
    echo "docker pull $IMAGE_PREFIX/app:$VERSION"
    echo "docker pull $IMAGE_PREFIX/backend:$VERSION"
    echo "docker pull $IMAGE_PREFIX/frontend:$VERSION"
    echo '```'
} >> release_notes.md

echo "Release notes written to release_notes.md"
