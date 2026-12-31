#!/usr/bin/env bash
# The compiler consumes the checked-in tables. Only regeneration needs the UCD.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/common.sh
[[ $# == 0 || ( $# == 1 && $1 == --write ) ]] || die "usage: scripts/unicode.sh [--write]"
cache=.tools/unicode
mkdir -p "$cache" build
data="$cache/DerivedCoreProperties-$UNICODE_VERSION.txt"
url="https://www.unicode.org/Public/$UNICODE_VERSION/ucd/DerivedCoreProperties.txt"
if [[ ! -f $data ]]; then
    curl -fsSL --retry 4 --connect-timeout 20 -o "$data.part" "$url"
    verify "$data.part" "$DERIVED_CORE_SHA256"
    mv "$data.part" "$data"
fi
verify "$data" "$DERIVED_CORE_SHA256"
python3 scripts/identifiers.py "$data" "$url" > build/identifier_data.npk
target=src/source/identifier_data.npk
if [[ $# == 1 ]]; then
    cp build/identifier_data.npk "$target"
fi
diff -u "$target" build/identifier_data.npk
echo "Verified Unicode $UNICODE_VERSION identifier tables"
