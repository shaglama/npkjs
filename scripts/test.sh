#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/check-roadmap.py
bash tests/unit/check-fp.sh
scripts/unicode.sh
scripts/test262.sh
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

printf '5\n' > build/core.expected
for mode in O0 O2; do
    scripts/build.sh "-$mode" tests/unit/core.npk
    timeout 10s "build/$mode/core" < build/identifier-flags.bin \
        > "build/$mode/core.actual" 2> "build/$mode/core.stderr" || {
        status=$?
        cat "build/$mode/core.stderr" >&2
        echo "Core tests failed at -$mode with exit $status" >&2
        exit "$status"
    }
    cmp build/core.expected "build/$mode/core.actual"
    cmp /dev/null "build/$mode/core.stderr"
    echo "Source, Unicode identifiers, AST, bytecode, values, binary64, heap and VM checks passed at -$mode"

    scripts/build.sh "-$mode" src/npkjs.npk
    python3 tests/cli/arithmetic.py "build/$mode/npkjs"
    python3 -B tests/cli/check.py "build/$mode/npkjs"
done

for mode in O0 O2; do
    scripts/build.sh "-$mode" tests/test262/parseprobe.npk
    PYTHONPATH="$PWD" python3 -B tests/test262/check_parse.py "build/$mode/parseprobe"
done
PYTHONPATH="$PWD" python3 -B tests/test262/parse_shard.py
diff -u tests/test262/parse-baseline.json build/test262-parse.json

for mode in O0 O2; do
    scripts/build.sh "-$mode" tests/test262/executeprobe.npk
    PYTHONPATH="$PWD" python3 -B tests/test262/check_execute.py "build/$mode/executeprobe"
done
PYTHONPATH="$PWD" python3 -B tests/test262/execute_shard.py
diff -u tests/test262/execute-baseline.json build/test262-execute.json
