#!/usr/bin/env bash
set -euo pipefail

# Script: validate_semver.sh
# Description: Validates version strings against SemVer specification
# Usage: validate_semver.sh <version> [range]

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
NC='\033[0m' # No Color

usage() {
    echo "Usage: $0 <version> [range]" >&2
    echo ""
    echo "Validates a version string against SemVer specification."
    echo "Optionally validates that the version satisfies a semver range."
    echo ""
    echo "Examples:"
    echo "  $0 1.2.3"
    echo "  $0 2.0.0-rc.1"
    echo "  $0 1.2.3 '>=1.0.0'"
    echo "  $0 2.5.0 '^2.0.0'"
    echo "  $0 1.2.5 '~1.2.0'"
    echo "  $0 1.5.2 '1.x'"
    exit 1
}

parse_version() {
    local version="$1"
    version="${version%%+*}"

    local prerelease=""
    if [[ "$version" == *-* ]]; then
        prerelease="${version#*-}"
        version="${version%%-*}"
    fi

    local major="${version%%.*}"
    local rest="${version#*.}"
    local minor="${rest%%.*}"
    local patch="${rest#*.}"

    echo "$major $minor $patch $prerelease"
}

# Returns: 1 if v1 > v2, -1 if v1 < v2, 0 if equal
compare_versions() {
    local v1="$1"
    local v2="$2"

    read -r maj1 min1 pat1 pre1 <<< "$(parse_version "$v1")"
    read -r maj2 min2 pat2 pre2 <<< "$(parse_version "$v2")"

    if [ "$maj1" -gt "$maj2" ]; then echo 1; return; fi
    if [ "$maj1" -lt "$maj2" ]; then echo -1; return; fi

    if [ "$min1" -gt "$min2" ]; then echo 1; return; fi
    if [ "$min1" -lt "$min2" ]; then echo -1; return; fi

    if [ "$pat1" -gt "$pat2" ]; then echo 1; return; fi
    if [ "$pat1" -lt "$pat2" ]; then echo -1; return; fi

    if [ -z "$pre1" ] && [ -n "$pre2" ]; then echo 1; return; fi
    if [ -n "$pre1" ] && [ -z "$pre2" ]; then echo -1; return; fi

    if [ "$pre1" \> "$pre2" ]; then echo 1; return; fi
    if [ "$pre1" \< "$pre2" ]; then echo -1; return; fi

    echo 0
}

check_constraint() {
    local version="$1"
    local operator="$2"
    local target="$3"
    local cmp

    cmp=$(compare_versions "$version" "$target")

    case "$operator" in
        "="|"")
            [ "$cmp" -eq 0 ]
            ;;
        ">")
            [ "$cmp" -eq 1 ]
            ;;
        ">=")
            [ "$cmp" -eq 1 ] || [ "$cmp" -eq 0 ]
            ;;
        "<")
            [ "$cmp" -eq -1 ]
            ;;
        "<=")
            [ "$cmp" -eq -1 ] || [ "$cmp" -eq 0 ]
            ;;
        *)
            return 1
            ;;
    esac
}

check_caret_range() {
    local version="$1"
    local target="$2"

    read -r maj min pat pre <<< "$(parse_version "$target")"

    if ! check_constraint "$version" ">=" "$target"; then
        return 1
    fi

    local upper
    if [ "$maj" != "0" ]; then
        upper="$((maj + 1)).0.0"
    elif [ "$min" != "0" ]; then
        upper="0.$((min + 1)).0"
    else
        upper="0.0.$((pat + 1))"
    fi

    check_constraint "$version" "<" "$upper"
}

check_tilde_range() {
    local version="$1"
    local target="$2"

    read -r maj min pat pre <<< "$(parse_version "$target")"

    if ! check_constraint "$version" ">=" "$target"; then
        return 1
    fi

    local upper="$maj.$((min + 1)).0"
    check_constraint "$version" "<" "$upper"
}

check_wildcard() {
    local version="$1"
    local pattern="$2"

    local dot_count
    dot_count=$(echo "$pattern" | tr -cd '.' | wc -c | tr -d ' ')

    if [ "$dot_count" -eq 0 ]; then
        pattern="${pattern}.x.x"
    elif [ "$dot_count" -eq 1 ]; then
        pattern="${pattern}.x"
    fi

    pattern="${pattern//x/[0-9]+}"
    pattern="${pattern//X/[0-9]+}"
    pattern="${pattern//\*/[0-9]+}"
    pattern="${pattern//./\\.}"
    pattern="^${pattern}(-.*)?(\\+.*)?$"

    [[ "$version" =~ $pattern ]]
}

satisfies_range() {
    local version="$1"
    local range="$2"

    if [[ "$range" =~ ^\^(.+)$ ]]; then
        check_caret_range "$version" "${BASH_REMATCH[1]}"
        return $?
    fi

    if [[ "$range" =~ ^~(.+)$ ]]; then
        check_tilde_range "$version" "${BASH_REMATCH[1]}"
        return $?
    fi

    if [[ "$range" =~ [xX*] ]]; then
        check_wildcard "$version" "$range"
        return $?
    fi

    if [[ "$range" =~ [[:space:]] ]]; then
        local all_satisfied=true
        local constraint
        while read -r constraint; do
            [ -z "$constraint" ] && continue
            if ! satisfies_range "$version" "$constraint"; then
                all_satisfied=false
                break
            fi
        done <<< "$(echo "$range" | tr ' ' '\n')"
        [ "$all_satisfied" = true ]
        return $?
    fi

    if [[ "$range" =~ ^(>=|>|<=|<|=)?(.+)$ ]]; then
        local operator="${BASH_REMATCH[1]}"
        local target="${BASH_REMATCH[2]}"
        [ -z "$operator" ] && operator="="
        check_constraint "$version" "$operator" "$target"
        return $?
    fi

    return 1
}

if [ $# -eq 0 ]; then
    echo -e "${RED}Error: No version specified${NC}" >&2
    usage
fi

VERSION="$1"
RANGE="${2:-}"

SEMVER_REGEX='^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-((0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*)(\.(0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*))*))?(\+([0-9a-zA-Z-]+(\.[0-9a-zA-Z-]+)*))?$'

if [[ ! "$VERSION" =~ $SEMVER_REGEX ]]; then
    echo -e "${RED}Error: Version '$VERSION' is not valid SemVer format${NC}" >&2
    echo "" >&2
    echo "Valid SemVer format examples:" >&2
    echo "  - Stable releases: 1.2.3, 2.0.0, 10.5.8" >&2
    echo "  - Pre-releases: 2.0.0-rc.1, 1.0.0-alpha, 1.0.0-beta.2" >&2
    echo "  - With build metadata: 1.0.0-beta.2+build.123" >&2
    echo "" >&2
    echo "Format: MAJOR.MINOR.PATCH[-PRERELEASE][+BUILD]" >&2
    exit 1
fi

if [ -n "$RANGE" ]; then
    if satisfies_range "$VERSION" "$RANGE"; then
        echo -e "${GREEN}✓ Version '$VERSION' satisfies range '$RANGE'${NC}"
        RANGE_SATISFIED=true
    else
        echo -e "${RED}Error: Version '$VERSION' does not satisfy range '$RANGE'${NC}" >&2
        exit 1
    fi
else
    RANGE_SATISFIED=false
fi

CORE_VERSION="${VERSION%%+*}"
if [[ "$CORE_VERSION" == *-* ]]; then
    echo -e "${YELLOW}✓ Detected pre-release version: $VERSION${NC}"
    IS_PRERELEASE=true
    TYPE=prerelease
else
    echo -e "${GREEN}✓ Detected stable release version: $VERSION${NC}"
    IS_PRERELEASE=false
    TYPE=stable
fi

if [ -n "${GITHUB_OUTPUT:-}" ]; then
    {
        echo "version=$VERSION"
        echo "is_prerelease=$IS_PRERELEASE"
        echo "range_satisfied=$RANGE_SATISFIED"
        echo "type=$TYPE"
    } >> "$GITHUB_OUTPUT"
fi

exit 0
