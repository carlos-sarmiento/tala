#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <release-tag>" >&2
  exit 2
fi

release_tag="$1"
head_sha="$(git rev-parse HEAD)"
remote_ref="refs/tags/$release_tag"

remote_sha() {
  git ls-remote --refs --tags origin "$remote_ref" | awk 'NR == 1 { print $1 }'
}

existing_remote_sha="$(remote_sha)"
if [[ -n "$existing_remote_sha" ]]; then
  if [[ "$existing_remote_sha" != "$head_sha" ]]; then
    echo "$release_tag already points to $existing_remote_sha instead of $head_sha" >&2
    exit 1
  fi
  echo "$release_tag already tags this commit"
  exit 0
fi

if git rev-parse -q --verify "$remote_ref" >/dev/null; then
  existing_local_sha="$(git rev-list -n 1 "$release_tag")"
  if [[ "$existing_local_sha" != "$head_sha" ]]; then
    echo "Local $release_tag points to $existing_local_sha instead of $head_sha" >&2
    exit 1
  fi
else
  git tag "$release_tag" "$head_sha"
fi

if git push origin "$remote_ref"; then
  exit 0
fi

# Another serialized or racing release job may have created the same tag for this commit.
existing_remote_sha="$(remote_sha)"
if [[ "$existing_remote_sha" == "$head_sha" ]]; then
  echo "$release_tag was created concurrently for this commit"
  exit 0
fi

echo "Unable to publish $release_tag" >&2
exit 1
