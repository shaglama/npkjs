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
    # Run every refusal sweep under a bounded invocation of the same
    # binary. Read the count from the fixture to keep both sides in sync.
    shards=$(sed -n 's/^pub fixed int64:SWEEP_SHARDS = \([0-9]*\)i64;$/\1/p' tests/unit/eval_source.npk)
    [[ "$shards" =~ ^[1-9][0-9]*$ ]]
    object_shards=$(sed -n 's/^fixed int64:OBJECT_SHARDS = \([0-9]*\)i64;$/\1/p' tests/unit/core.npk)
    [[ "$object_shards" =~ ^[1-9][0-9]*$ ]]
    groups=(scripts execution data syntax)
    for ((i = 0; i < object_shards; i++)); do groups+=("objects-$i"); done
    for ((i = 0; i < shards; i++)); do groups+=("sweep-$i"); done
    for group in "${groups[@]}"; do
        timeout 10s "build/$mode/core" "$group" < build/identifier-flags.bin \
            > "build/$mode/$group.actual" 2> "build/$mode/$group.stderr" || {
            status=$?
            cat "build/$mode/$group.stderr" >&2
            echo "Core group $group failed at -$mode with exit $status" >&2
            exit "$status"
        }
        expected=/dev/null
        if [[ "$group" == syntax ]]; then expected=build/core.expected; fi
        cmp "$expected" "build/$mode/$group.actual"
        cmp /dev/null "build/$mode/$group.stderr"
    done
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
