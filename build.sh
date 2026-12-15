#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
rev=$(cat version)
source_repo=${1:-$PWD/build/upstream}
mkdir -p build
if [[ $# == 0 && ! -d $source_repo/.git ]]; then
    git clone --depth 1 --branch v1.0.12 https://github.com/ayasa520/Vivid.git "$source_repo"
fi
git -C "$source_repo" cat-file -e "$rev^{commit}"
src=$(mktemp -d "$PWD/build/tree.XXXXXXXX")
trap 'rm -rf -- "$src"' EXIT
git -C "$source_repo" archive "$rev" | tar -x -C "$src"
(cd "$src" && git apply --no-index - < ../../preview.patch)
cmake -S "$src/consumer/layer-shell" -B "$src/out" -GNinja -DCMAKE_BUILD_TYPE=Release
cmake --build "$src/out" --parallel 2
install -m755 "$src/out/vivid-layer-shell-consumer" build/preview
