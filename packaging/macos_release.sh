#!/bin/bash
# Called by release.yml on Linux: builds the macOS app in its own run and adds it to the release.
# Always ends with success: without a macOS build the release simply stays without one.
# Needs GH_TOKEN, GH_REPO, VERSION and PARENT.
WAIT="${WAIT:-20}"            # seconds between two looks
QUEUE="${QUEUE:-45}"          # looks to wait for a runner (15 min)
TOTAL="${TOTAL:-135}"         # looks altogether (45 min)

gh workflow run macos.yml --ref "$VERSION" -f version="$VERSION" -f parent="$PARENT" || { echo "::notice::macOS build could not be started"; exit 0; }
id=""
for _ in 1 2 3 4 5 6; do
  sleep "$WAIT"
  id=$(gh run list --workflow macos.yml --limit 20 --json databaseId,displayTitle -q ".[] | select(.displayTitle | contains(\"($PARENT)\")) | .databaseId" | head -n 1)
  [ -n "$id" ] && break
done
[ -z "$id" ] && { echo "::notice::macOS run not found"; exit 0; }

status=""
for ((i = 0; i < TOTAL; i++)); do
  status=$(gh run view "$id" --json status -q .status)
  [ "$status" = completed ] && break
  [ "$status" = queued ] && [ "$i" -ge "$QUEUE" ] && break
  sleep "$WAIT"
done
result=$(gh run view "$id" --json conclusion -q .conclusion)
if [ "$status" = completed ] && [ "$result" = success ]; then
  gh run download "$id" -n portable-macos -D macos-dist && gh release upload "$VERSION" macos-dist/* --clobber && echo "macOS build added to $VERSION"
else
  echo "::notice::No macOS build for $VERSION (status $status, result ${result:-none})"
fi
if [ "$status" != completed ]; then
  gh run cancel "$id"
  for _ in 1 2 3 4 5 6; do
    sleep "$WAIT"
    [ "$(gh run view "$id" --json status -q .status)" = completed ] && break
  done
fi
gh run delete "$id" || true
exit 0
