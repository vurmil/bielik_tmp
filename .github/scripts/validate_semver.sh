#!/usr/bin/env bash
set -euo pipefail

# Usage: validate_semver.sh <version>
# Validates a version string against the SemVer specification.

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <version>" >&2
    exit 1
fi

VERSION="$1"

# Official SemVer 2.0.0 regex (https://semver.org/#is-there-a-suggested-regular-expression-regex-to-check-a-semver-string)
SEMVER_RE='^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-((0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*)(\.(0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*))*))?(\+([0-9a-zA-Z-]+(\.[0-9a-zA-Z-]+)*))?$'

if [[ ! "$VERSION" =~ $SEMVER_RE ]]; then
    echo "Error: '$VERSION' is not a valid SemVer version" >&2
    echo "Format: MAJOR.MINOR.PATCH[-PRERELEASE][+BUILD], e.g. 1.0.0 or 1.0.0-rc.1" >&2
    exit 1
fi

CORE_VERSION="${VERSION%%+*}"
if [[ "$CORE_VERSION" == *-* ]]; then
    IS_PRERELEASE="true"
else
    IS_PRERELEASE="false"
fi

echo "Valid SemVer: $VERSION"

if [ -n "${GITHUB_OUTPUT:-}" ]; then
    {
        echo "version=$VERSION"
        echo "is_prerelease=$IS_PRERELEASE"
    } >> "$GITHUB_OUTPUT"
fi
