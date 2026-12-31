#!/usr/bin/env bash
# Run locally with NPKJS_CI_SKIP_APT=1 to exercise downloads without installing anything.
set -euo pipefail
cd "$(dirname "$0")/../.."
source scripts/common.sh

mkdir -p .tools/debs
debs=()
while IFS=: read -r name sha; do
    file="${name}_${LLVM_DEB_VER}_amd64.deb"
    path="$PWD/.tools/debs/$file"
    if [[ ! -f $path ]]; then
        curl -fsSL --retry 4 --connect-timeout 20 -o "$path.part" "$LLVM_POOL/$file"
        verify "$path.part" "$sha"
        mv "$path.part" "$path"
    else
        verify "$path" "$sha"
    fi
    debs+=("$path")
done <<< "$LLVM_DEBS"

if [[ ${NPKJS_CI_SKIP_APT:-0} != 1 ]]; then
    [[ ${RUNNER_ENVIRONMENT:-} == github-hosted ]] || die "local trial requires NPKJS_CI_SKIP_APT=1"
    sudo apt-get update -qq
    sudo apt-get install -y -qq --no-install-recommends "${debs[@]}"
fi
scripts/toolchain.sh
