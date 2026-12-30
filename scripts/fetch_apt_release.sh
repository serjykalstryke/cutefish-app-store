#!/bin/bash
# SPDX-License-Identifier: BSD-3-Clause
# Accept only the latest stable release built from this project's main history.
set -euo pipefail
repo=serjykalstryke/cutefish-app-store
release=$(gh api "repos/$repo/releases/latest")
tag=$(jq -er 'select(.draft == false and .prerelease == false) | .tag_name' <<<"$release")
[[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]
version=${tag#v}
commit=$(git rev-parse --verify "refs/tags/$tag^{commit}")
git merge-base --is-ancestor "$commit" HEAD

mkdir packages
gh release download "$tag" --repo "$repo" --dir packages --pattern SHA256SUMS \
    --pattern "cutefish-app-store_${version}_amd64.deb" --pattern "cutefish-app-store_${version}_arm64.deb"
if jq -e 'any(.assets[]; .name == "InRelease")' <<<"$release" >/dev/null; then
    # An existing signature must verify. Never replace an invalid signature.
    gh release download "$tag" --repo "$repo" --dir packages --pattern InRelease
    echo "signed=true" >> "$GITHUB_OUTPUT"
else
    # A release uploader alone cannot introduce a new package into the archive.
    run=$(gh api "repos/$repo/actions/workflows/packages.yml/runs?event=push&head_sha=$commit" |
        jq -er --arg tag "$tag" --arg sha "$commit" '
          first(.workflow_runs[] | select(.head_sha == $sha and .head_branch == $tag and
            .path == ".github/workflows/packages.yml" and .event == "push" and .conclusion == "success")) | .id')
    for arch in amd64 arm64; do
        name="cutefish-app-store_${version}_${arch}.deb"
        gh run download "$run" --repo "$repo" --name "cutefish-app-store-$arch" --dir "build/$arch"
        cmp "build/$arch/$name" "packages/$name"
    done
    echo "signed=false" >> "$GITHUB_OUTPUT"
fi
echo "version=$version" >> "$GITHUB_OUTPUT"
