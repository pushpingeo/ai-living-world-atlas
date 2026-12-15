#!/usr/bin/env bash
# After a Pages deploy: fetch every detail file (dz/000..fff) and a sample of other data files from the live site,
# each both with and without Accept-Encoding: gzip, and fail if any comes back other than 200 with a body.
# Why both: Pages' CDN keeps the two variants of a URL separately. On 13 Dec (pages run 49142623814) 1,478 dz files
# came back 200 with 0 bytes, some only in one variant, though the uploaded artifact had no empty files.
# Usage: check-live-pages.sh BASE_URL [EXTRA_PATHS_FILE]   (BASE_URL ends in /data/)
set -uo pipefail
BASE="$1"; EXTRA="${2:-}"
LIST=$(mktemp); BAD=$(mktemp)
printf 'dz/%03x.json.gz\n' $(seq 0 4095) > "$LIST"
[ -n "$EXTRA" ] && [ -s "$EXTRA" ] && cat "$EXTRA" >> "$LIST"
check() {  # $1 = list file; writes "path variant status bytes" for every bad answer
  local enc
  for enc in identity gzip; do
    xargs -P 8 -I{} curl -s -o /dev/null --retry 2 --max-time 30 -H "Accept-Encoding: $enc" \
      -w "{} $enc %{http_code} %{size_download}\n" "$BASE{}" < "$1"
  done | awk '$3 != 200 || $4 == 0'
}
check "$LIST" > "$BAD"
N=$(wc -l < "$LIST")
if [ -s "$BAD" ]; then
  echo "First pass: $(wc -l < "$BAD") bad answers of $((N * 2)); checking those files again in 60 s"
  sleep 60
  awk '{print $1}' "$BAD" | sort -u > "$LIST.again"
  check "$LIST.again" > "$BAD"
fi
# HTTP 429 is Pages refusing the pace, not a bad file (15 Dec: 3,193 of 8,792 on the first pass stopped the OSM chain
# before deploy-mcp). After the second pass, files that only ever got 429 are "not checked": a warning, not a failure.
# The Worker reads R2's copy first since 15 Dec, so Pages is now the fallback.
if [ -s "$BAD" ] && ! awk '$3 != 429 {bad=1} END {exit !bad}' "$BAD"; then
  echo "::warning::$(awk '{print $1}' "$BAD" | sort -u | wc -l) live data files not checked: Pages answered HTTP 429 (too many requests) twice"
  echo "Live check: $(wc -l < "$BAD") answers were 429 (not checked); nothing came back empty or broken" >> "${GITHUB_STEP_SUMMARY:-/dev/null}"
  exit 0
fi
if [ -s "$BAD" ]; then
  echo "::error::$(awk '{print $1}' "$BAD" | sort -u | wc -l) live data files are empty or failing after deploy (e.g. $(head -3 "$BAD" | awk '{print $1" ("$2": HTTP "$3", "$4" bytes)"}' | paste -sd ';' -)). Re-run pages."
  head -50 "$BAD"
  echo "Live check: FAILED, $(wc -l < "$BAD") bad answers. Re-run pages." >> "${GITHUB_STEP_SUMMARY:-/dev/null}"
  exit 1
fi
echo "Live check: all $N files read non-empty, plain and gzip ($((N * 2)) requests)" | tee -a "${GITHUB_STEP_SUMMARY:-/dev/null}"
