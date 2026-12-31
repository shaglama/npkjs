#!/usr/bin/env bash
# Bootstrap using Nitpick INSTALL.md section 3. Only publish verified outputs.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/common.sh

for tool in llc opt ld.lld; do
    version=$("$LLVM_BIN/$tool" --version | sed -n 1p)
    [[ " $version " == *" $LLVM_VERSION "* ]] || die "need $tool $LLVM_VERSION, found $version"
done

check_compiler() (
    cd "$1"
    verify npkc.ll "$NITPICK_IR_SHA256"
    verify npkrt.o "$NPKRT_O_SHA256"
    verify npkc "$NPKC_SHA256"
    [[ -x npkc && -d lib && ! -L lib ]] || die "incomplete Nitpick build"
    [[ -z $(find lib -type l -print -quit) ]] || die "unexpected link in lib"
    digest=$(find lib -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum)
    [[ ${digest%% *} == "$NITPICK_LIB_SHA256" ]] || die "wrong SHA-256 for Nitpick lib"
)

mkdir -p .tools
exec 9>.tools/bootstrap.lock
flock 9
if [[ ! -d .tools/npk ]]; then
    work=$(mktemp -d "$PWD/.tools/bootstrap.XXXXXXXX")
    trap 'rm -rf "$work"' EXIT
    echo "Building Nitpick $NITPICK_COMMIT"
    (
        cd "$work"
        git init -q
        git fetch -q --depth 1 "$NITPICK_REPO" "$NITPICK_COMMIT"
        git checkout -q --detach FETCH_HEAD
        [[ $(git rev-parse HEAD) == "$NITPICK_COMMIT" ]] || die "wrong compiler checkout"
        asm=("$LLVM_BIN/llc" -O0 -filetype=obj -relocation-model=static)
        "${asm[@]}" runtime/npkrt.ll -o npkrt.o
        verify npkrt.o "$NPKRT_O_SHA256"
        "${asm[@]}" bootstrap/seed/stage1.ll -o builder.o
        "$LLVM_BIN/ld.lld" -static -o builder builder.o npkrt.o
        ulimit -Sn 1024
        ./builder src/npkc.npk -o npkc.ll
        verify npkc.ll "$NITPICK_IR_SHA256"
        "${asm[@]}" npkc.ll -o npkc.o
        "$LLVM_BIN/ld.lld" -static -o npkc npkc.o npkrt.o
        mkdir out
        mv lib npkrt.o npkc.ll npkc out/
        check_compiler out
    )
    mv -T "$work/out" .tools/npk
else
    check_compiler .tools/npk
fi
echo "Verified npkc $NITPICK_COMMIT and LLVM $LLVM_VERSION"
