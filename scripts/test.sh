#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/check-roadmap.py
mkdir -p build
printf 'a\r\n\0\xf0\x9f\x8c\x8d' > build/input
printf '[a\r\n\0\xf0\x9f\x8c\x8d]\n' > build/expected
for mode in O0 O2; do
    scripts/build.sh "-$mode" tests/seed.npk
    timeout 10s "build/$mode/seed" < build/input > "build/$mode/actual" 2> "build/$mode/stderr"
    cmp build/expected "build/$mode/actual"
    cmp /dev/null "build/$mode/stderr"
done
echo "Nitpick byte I/O passed at -O0 and -O2"
