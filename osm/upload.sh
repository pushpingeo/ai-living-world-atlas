#!/usr/bin/env bash
# Upload what this runner built (out/<id>/*.fgb, *.parquet) to R2 under osm/<release>/<id>/ (osm.yml). Run from the repo root.
#   osm/upload.sh RELEASE
# An extract whose files didn't all go up is left out of the manifest (its stats.json is removed). Env: BUCKET, Cloudflare.
set -u
RELEASE=$1
[ -d out ] || { echo "nothing built on this runner"; exit 0; }
S3ENV=$(osm/r2-s3-env.sh) || exit 1; eval "$S3ENV"; echo "::add-mask::$AWS_SECRET_ACCESS_KEY"
failed=0
# One extract per stats.json (ids can hold a slash, e.g. us/texas).
for st in $(find out -name stats.json); do d=$(dirname "$st"); id=${d#out/}
  if ! aws s3 cp "$d" "s3://$BUCKET/osm/$RELEASE/$id/" --recursive --exclude "*" --include "*.fgb" --include "*.parquet" \
       --endpoint-url "$R2_ENDPOINT" --content-type application/octet-stream --cache-control "public, max-age=31536000, immutable" --only-show-errors; then
    echo "::warning::$id: upload failed; left out of this release"; rm -f "$st"; failed=1
  fi
done
[ "$failed" = 0 ] || echo "::warning::some extracts weren't uploaded"
exit 0
