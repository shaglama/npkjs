#!/usr/bin/env bash
# Compile a Nitpick entry point as build/<optimization>/<name>.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/common.sh
if [[ $# == 0 ]]; then set -- -O2 src/npkjs.npk; fi
[[ $# == 2 && $1 =~ ^-O[02]$ && $2 == *.npk ]] || die "usage: scripts/build.sh -O0|-O2 program.npk"
scripts/toolchain.sh
out="build/${1#-}/$(basename "$2" .npk)"
mkdir -p "$(dirname "$out")"
.tools/npk/npkc "$2" --extra-picky=no-wildx -o "$out.ll"
ir="$out.ll"
LC_ALL=C awk -f scripts/check-fp.awk "$ir"
if [[ $1 == -O2 ]]; then
    "$LLVM_BIN/opt" -O2 -S "$ir" -o "$out.opt.ll"
    ir="$out.opt.ll"
    LC_ALL=C awk -f scripts/check-fp.awk "$ir"
fi
"$LLVM_BIN/llc" "$1" -filetype=obj -relocation-model=static "$ir" -o "$out.o"
"$LLVM_BIN/ld.lld" -static -o "$out" "$out.o" .tools/npk/npkrt.o
echo "Built $out"
