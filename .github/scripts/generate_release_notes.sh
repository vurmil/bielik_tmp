#!/usr/bin/env bash
set -euo pipefail

# Usage: GEMINI_API_KEY=<key> ./generate_release_notes.sh -v <version> [-p]
#   -v <version>  version to generate notes for
#   -p            write/update RELEASE_NOTES.md and commit it (default is dry run)
#
# Uses Gemini when GEMINI_API_KEY is available. If the key is missing or the API
# call fails, falls back to a simple list of changes from git history.

VERSION=""
DRY_RUN="true"
GEMINI_MODEL="${GEMINI_MODEL:-gemini-3.1-flash-lite-preview}"

while getopts 'v:p' flag; do
    case "$flag" in
        v) VERSION="$OPTARG" ;;
        p) DRY_RUN="false" ;;
        *)
            echo "Usage: GEMINI_API_KEY=<key> $0 -v <version> [-p]" >&2
            exit 1
            ;;
    esac
done

if [ -z "$VERSION" ]; then
    echo "Error: version argument (-v) is required" >&2
    exit 1
fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

if [ -f RELEASE_NOTES.md ] && grep -Fq "# Release Notes - v$VERSION" RELEASE_NOTES.md; then
    echo "Release notes already exist for v$VERSION"
    exit 0
fi

PREV_TAG=""
if [ -x "$ROOT_DIR/.github/scripts/get_previous_version.sh" ]; then
    PREV_VERSION="$("$ROOT_DIR/.github/scripts/get_previous_version.sh" "$VERSION" 2>/dev/null || true)"
    if [ -n "$PREV_VERSION" ] && git rev-parse -q --verify "refs/tags/v$PREV_VERSION" >/dev/null 2>&1; then
        PREV_TAG="v$PREV_VERSION"
    fi
fi

if [ -z "$PREV_TAG" ]; then
    PREV_TAG="$(git describe --tags --abbrev=0 2>/dev/null || true)"
fi

if [ -n "$PREV_TAG" ]; then
    echo "Collecting changes since $PREV_TAG..."
    COMMIT_LIST="$(git log "$PREV_TAG..HEAD" --no-merges --pretty=format:'- %s')"
else
    echo "No previous tag found, collecting full history..."
    COMMIT_LIST="$(git log --no-merges --pretty=format:'- %s')"
fi

if [ -z "$COMMIT_LIST" ]; then
    COMMIT_LIST="- Brak nowych zmian"
fi

fallback_notes() {
    printf '# Release Notes - v%s\n\n## Zmiany\n\n%s\n' "$VERSION" "$COMMIT_LIST"
}

NOTES=""

if [ -n "${GEMINI_API_KEY:-}" ] && command -v curl >/dev/null 2>&1 && command -v jq >/dev/null 2>&1; then
    PROMPT="Jesteś technical writerem tworzącym przyjazne dla użytkownika release notes dla projektu Write for Bielik (aplikacja do zbierania próbek polskiego pisma odręcznego; repo zawiera app, backend i frontend).

Na podstawie poniższych commitów przygotuj release notes w dokładnie takim formacie:

# Release Notes - v$VERSION

[Krótkie podsumowanie wydania w 1-2 zdaniach.]

### ✨ Nowe funkcje
- **Nazwa funkcji**: opis

### 🐛 Poprawki błędów
- **Opis problemu**: co naprawiono i jak to wpływa na użytkownika

### 🛠️ Pozostałe zmiany
- opis

Pisz po polsku, zwięźle i konkretnie. Pomijaj committy typowo techniczne (chore, ci, typo), chyba że mają istotne znaczenie dla użytkownika.

Commity:
$COMMIT_LIST"

    REQUEST="$(jq -n --arg text "$PROMPT" '{
        contents: [{ parts: [{ text: $text }] }],
        generationConfig: { temperature: 0.7, maxOutputTokens: 2048 }
    }')"

    HEADER_FILE="$(mktemp)"
    trap 'rm -f "$HEADER_FILE"' EXIT
    printf 'x-goog-api-key: %s\n' "$GEMINI_API_KEY" > "$HEADER_FILE"
    chmod 600 "$HEADER_FILE"

    echo "Calling Gemini API ($GEMINI_MODEL)..."
    RESPONSE="$(curl -fsS -X POST \
        "https://generativelanguage.googleapis.com/v1beta/models/$GEMINI_MODEL:generateContent" \
        -H @"$HEADER_FILE" \
        -H "Content-Type: application/json" \
        -d "$REQUEST" 2>/dev/null || true)"

    NOTES="$(jq -r '.candidates[0].content.parts[0].text // empty' <<< "$RESPONSE" 2>/dev/null || true)"

    if [ -z "$NOTES" ]; then
        echo "Warning: Gemini API did not return release notes, using fallback" >&2
    fi
else
    echo "Warning: GEMINI_API_KEY (or curl/jq) unavailable, using fallback release notes" >&2
fi

if [ -z "$NOTES" ]; then
    NOTES="$(fallback_notes)"
fi

if [ "$DRY_RUN" = "true" ]; then
    printf '%s\n' "$NOTES"
    exit 0
fi

if [ -f RELEASE_NOTES.md ]; then
    TMP_FILE="$(mktemp)"
    {
        printf '%s\n\n' "$NOTES"
        cat RELEASE_NOTES.md
    } > "$TMP_FILE"
    mv "$TMP_FILE" RELEASE_NOTES.md
else
    printf '%s\n' "$NOTES" > RELEASE_NOTES.md
fi

git config user.name "github-actions[bot]"
git config user.email "github-actions[bot]@users.noreply.github.com"
git add RELEASE_NOTES.md
git commit -m "docs: auto-generate release notes for v$VERSION"
git push origin HEAD

echo "Release notes generated and committed for v$VERSION"
