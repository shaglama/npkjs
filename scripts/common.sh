# Sourced at the repository root by the build and test scripts.
source .github/ci/pins.env
LLVM_BIN=${LLVM_BIN:-/usr/lib/llvm-20/bin}
die() { echo "npkjs: $*" >&2; exit 1; }
verify() {
    local found
    found=$(sha256sum "$1" | cut -d' ' -f1)
    [[ $found == "$2" ]] || die "wrong SHA-256 for $1 (received $found, expected $2)"
}
