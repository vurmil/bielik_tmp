#!/usr/bin/env bash
set -euo pipefail

# Usage: revert_release.sh <version>
#
# Reverts a failed version release:
#   - rolls the version files on main back to the previous version
#   - deletes the GitHub Release, tag and release branch
#
# Requirements: gh, uv, git authenticated with push access to origin.

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

usage() {
    echo "Usage: $0 <version>" >&2
    exit 1
}

if [ "$#" -ne 1 ]; then
    echo -e "${RED}Error: Version argument required${NC}" >&2
    usage
fi

VERSION="$1"
TAG_NAME="v$VERSION"
BRANCH_NAME="release/$VERSION"

echo -e "${BLUE}=====================================${NC}"
echo -e "${BLUE}Version Release Revert Tool${NC}"
echo -e "${BLUE}=====================================${NC}"
echo ""

echo -e "${YELLOW}[1/7] Validating version format...${NC}"
if ! "$SCRIPT_DIR/validate_semver.sh" "$VERSION" &>/dev/null; then
    echo -e "${RED}Error: Invalid version format: $VERSION${NC}" >&2
    exit 1
fi
echo -e "${GREEN}Version format is valid${NC}"
echo ""

echo -e "${YELLOW}[2/7] Checking prerequisites and refreshing main...${NC}"
if ! command -v gh &>/dev/null; then
    echo -e "${RED}Error: gh CLI is not installed${NC}" >&2
    exit 1
fi
if ! gh auth status &>/dev/null; then
    echo -e "${RED}Error: Not authenticated with GitHub${NC}" >&2
    exit 1
fi
if ! command -v uv &>/dev/null; then
    echo -e "${RED}Error: uv is not installed${NC}" >&2
    exit 1
fi
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo -e "${RED}Error: Working tree must be clean before reverting a release${NC}" >&2
    exit 1
fi

CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD)
if [ "$CURRENT_BRANCH" != "main" ]; then
    git checkout main
fi
git pull --ff-only origin main
git fetch --tags origin
echo -e "${GREEN}Repository history is current${NC}"
echo ""

echo -e "${YELLOW}[3/7] Checking existing resources...${NC}"

TAG_EXISTS_LOCAL=false
git rev-parse -q --verify "refs/tags/$TAG_NAME" &>/dev/null && TAG_EXISTS_LOCAL=true
TAG_EXISTS_REMOTE=false
git ls-remote --tags origin | grep -q "refs/tags/$TAG_NAME$" && TAG_EXISTS_REMOTE=true
BRANCH_EXISTS_LOCAL=false
git rev-parse -q --verify "refs/heads/$BRANCH_NAME" &>/dev/null && BRANCH_EXISTS_LOCAL=true
BRANCH_EXISTS_REMOTE=false
git ls-remote --heads origin | grep -q "refs/heads/$BRANCH_NAME$" && BRANCH_EXISTS_REMOTE=true
RELEASE_EXISTS=false
gh release view "$TAG_NAME" &>/dev/null && RELEASE_EXISTS=true

echo "  local tag: $TAG_EXISTS_LOCAL"
echo "  remote tag: $TAG_EXISTS_REMOTE"
echo "  local branch: $BRANCH_EXISTS_LOCAL"
echo "  remote branch: $BRANCH_EXISTS_REMOTE"
echo "  GitHub release: $RELEASE_EXISTS"
echo ""

if [ "$TAG_EXISTS_LOCAL" = false ] && [ "$TAG_EXISTS_REMOTE" = false ] && \
   [ "$BRANCH_EXISTS_LOCAL" = false ] && [ "$BRANCH_EXISTS_REMOTE" = false ] && \
   [ "$RELEASE_EXISTS" = false ]; then
    echo -e "${RED}Error: No resources found for version $VERSION${NC}" >&2
    exit 1
fi

echo -e "${YELLOW}[4/7] Extracting previous version from git history...${NC}"
if ! PREVIOUS_VERSION=$("$SCRIPT_DIR/get_previous_version.sh" "$VERSION" 2>&1); then
    echo -e "${RED}Error: Failed to extract previous version${NC}" >&2
    echo "$PREVIOUS_VERSION" >&2
    exit 1
fi
echo -e "${GREEN}Previous version: $PREVIOUS_VERSION${NC}"

"$SCRIPT_DIR/extract_version.sh" >/dev/null
CURRENT_VERSION="$(tr -d '[:space:]' < VERSION)"

if [ "$CURRENT_VERSION" = "$VERSION" ]; then
    ROLLBACK_REQUIRED=true
elif [ "$CURRENT_VERSION" = "$PREVIOUS_VERSION" ]; then
    ROLLBACK_REQUIRED=false
    echo -e "${YELLOW}Main is already at $PREVIOUS_VERSION; cleanup-only retry${NC}"
else
    echo -e "${RED}Error: main is at $CURRENT_VERSION, not $VERSION or $PREVIOUS_VERSION${NC}" >&2
    exit 1
fi
echo ""

echo -e "${BLUE}Revert Summary${NC}"
echo "Version to revert: $VERSION"
echo "Previous version:  $PREVIOUS_VERSION"
if [ "$ROLLBACK_REQUIRED" = true ]; then
    echo "  - rollback VERSION, pyproject.toml and uv.lock files to $PREVIOUS_VERSION"
    echo "  - commit and push to origin/main"
fi
echo "  - delete release/tag/branch resources that exist"
echo ""
echo -n "Type 'yes' to confirm: "
read -r CONFIRMATION
if [ "$CONFIRMATION" != "yes" ]; then
    echo "Aborted."
    exit 0
fi
echo ""

echo -e "${YELLOW}[5/7] Preparing version rollback...${NC}"
if [ "$ROLLBACK_REQUIRED" = true ]; then
    git config user.name "github-actions[bot]" || true
    git config user.email "github-actions[bot]@users.noreply.github.com" || true

    printf '%s\n' "$PREVIOUS_VERSION" > VERSION
    python3 - "$PREVIOUS_VERSION" <<'PY'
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
    (cd app && uv lock)
    (cd backend && uv lock)
    "$SCRIPT_DIR/extract_version.sh"

    git add VERSION app/pyproject.toml app/uv.lock backend/pyproject.toml backend/uv.lock
    git commit -m "chore: revert version from $VERSION to $PREVIOUS_VERSION"
    git push origin main
    echo -e "${GREEN}Published rollback to main${NC}"
else
    echo -e "${GREEN}Main already advertises $PREVIOUS_VERSION${NC}"
fi
echo ""

echo -e "${YELLOW}[6/7] Deleting release resources...${NC}"
CLEANUP_FAILED=false

if [ "$RELEASE_EXISTS" = true ]; then
    gh release delete "$TAG_NAME" --yes || CLEANUP_FAILED=true
fi
if [ "$TAG_EXISTS_REMOTE" = true ]; then
    git push --delete origin "$TAG_NAME" 2>/dev/null || CLEANUP_FAILED=true
fi
if [ "$TAG_EXISTS_LOCAL" = true ]; then
    git tag -d "$TAG_NAME" || CLEANUP_FAILED=true
fi
if [ "$BRANCH_EXISTS_REMOTE" = true ]; then
    git push --delete origin "$BRANCH_NAME" || CLEANUP_FAILED=true
fi
if [ "$BRANCH_EXISTS_LOCAL" = true ]; then
    if [ "$(git rev-parse --abbrev-ref HEAD)" = "$BRANCH_NAME" ]; then
        git checkout main
    fi
    git branch -D "$BRANCH_NAME" || CLEANUP_FAILED=true
fi
echo ""

echo -e "${YELLOW}[7/7] Finalizing...${NC}"
if [ "$CLEANUP_FAILED" = true ]; then
    echo -e "${RED}Revert published with cleanup errors${NC}" >&2
    exit 1
fi
echo -e "${GREEN}Revert complete${NC}"
