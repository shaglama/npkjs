#!/usr/bin/env bash
# Exercise the build's LLVM flag policy independently of compiler output.
set -euo pipefail
export LC_ALL=C
awk -f scripts/check-fp.awk <<'IR'
@text = constant [10 x i8] c" fast nsz "
define double @"uses contract"(double %fast) {
    %negative = fneg double %fast ; nsz would lose the sign
    ret double %negative
}
attributes #0 = { "denormal-fp-math"="ieee,ieee" "no-nans-fp-math"="false" }
IR
expect_rejection() {
    local actual
    if actual=$(awk -f scripts/check-fp.awk <<< "$1" 2>&1) || [[ $actual != "-:1: forbidden LLVM $2" ]]; then
        printf 'Unexpected result for %s\n%s\n' "$1" "$actual" >&2
        exit 1
    fi
}
for flag in fast reassoc nnan ninf nsz arcp contract afn; do
    expect_rejection "%n = fadd $flag double %a, %b" "fast-math flag $flag"
done
expect_rejection '%same = fcmp nnan oeq double %a, %b' 'fast-math flag nnan'
expect_rejection '%v = tail call nsz double @f()' 'fast-math flag nsz'
expect_rejection 'attributes #0 = { "no-signed-zeros-fp-math"="true" }' 'floating-point attribute'
expect_rejection 'attributes #0 = { "denormal-fp-math"="positive-zero,ieee" }' 'denormal mode'
echo "LLVM floating-point flag checks passed"
