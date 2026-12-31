#!/usr/bin/env bash
# Verify both inputs, including after a cache restore. No guest code runs.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/common.sh
cache=.tools/test262
archive="$cache/test262.tar.gz"
mkdir -p "$cache/wheels" build
if [[ ! -f $archive ]]; then
    curl -fsSL --retry 4 --connect-timeout 20 -o "$archive.part" \
        "https://codeload.github.com/tc39/test262/tar.gz/$TEST262_COMMIT"
    verify "$archive.part" "$TEST262_SHA256"
    mv "$archive.part" "$archive"
fi
verify "$archive" "$TEST262_SHA256"

# Only wheel archives are cached. Recheck the selected wheel at installation.
reader=$(mktemp -d "$PWD/build/reader.XXXXXXXX")
trap 'rm -rf "$reader"' EXIT
abi=$(python3 -c 'import sys; print("cp%d%d" % sys.version_info[:2])')
pip_args=(--disable-pip-version-check --no-cache-dir --no-deps --only-binary=:all:
          --require-hashes -q -r .github/ci/requirements.txt)
if ! compgen -G "$cache/wheels/pyyaml-*-$abi-$abi-*.whl" >/dev/null; then
    python3 -m pip download "${pip_args[@]}" --dest "$cache/wheels"
fi
python3 -m pip install "${pip_args[@]}" --no-index --find-links "$cache/wheels" \
    --target "$reader" --ignore-installed
export PYTHONPATH="$reader:$PWD"
export PYTHONDONTWRITEBYTECODE=1
python3 tests/test262/check.py
python3 tests/test262/inventory.py "$archive" build/test262.jsonl > build/test262-summary.json
diff -u tests/test262/baseline.json build/test262-summary.json
cat build/test262-summary.json
