#!/usr/bin/env bash
set -euo pipefail
src="$1"; base="$2"
test -d "$src"
archive="/tmp/${base}.tar.gz"
side="/tmp/${base}.SHA256SUM"
tar -C "$src" -czf "$archive" .
(cd /tmp && sha256sum "${base}.tar.gz" > "${base}.SHA256SUM")
cat "$side"
repo=2018cx/Game2Sim
tag=game2sim-ci-native-media-staging-20270102
gh release upload "$tag" -R "$repo" "$archive" "$side"
sum=$(awk '{print $1}' "$side")
actual=$(gh api "repos/$repo/releases/507258479" | jq -r --arg name "${base}.tar.gz" '.assets[]|select(.name==$name)|.digest // empty')
if [ -n "$actual" ]; then
  test "$actual" = "sha256:$sum"
else
  verify=$(mktemp -d)
  gh release download "$tag" -R "$repo" -p "${base}.tar.gz" -D "$verify"
  test "$(sha256sum "$verify/${base}.tar.gz" | awk '{print $1}')" = "$sum"
fi
echo "Verified draft release asset SHA-256 $base $sum"
