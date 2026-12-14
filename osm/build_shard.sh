#!/usr/bin/env bash
# Build a list of Geofabrik extracts on this runner (osm.yml's build and retry jobs). Run from osm/.
#   osm/build_shard.sh LIST REFUSED
# LIST: lines "id|pbf-url". Each extract is downloaded, filtered (osmium tags-filter) and built (build.py) into ../out/<id>.
# REFUSED: written with the "id|url" lines whose download failed, for the next retry round on a fresh runner.
# 14 Dec 2026: Geofabrik's refusals are per runner (osm run 17: one runner refused all 9 of its extracts, the other five
# got all theirs), so a refused extract goes to a fresh runner (osm.yml's retry jobs) instead of waiting 15 and 30 minutes
# on the same one, which never helped. RETRY_WAITS (seconds, space-separated) still adds in-job waits if set.
# Env: UA, PARQUET_FLAG ("--parquet" or empty).
set -u
LIST=$1 REFUSED=$2
FILTER=$(python3 build.py --print-filter)
one() {  # id url: download, filter, build; returns 2 when the download failed
  local id=$1 url=$2 code
  # retry with pauses (Geofabrik slows or refuses heavy users), and say what it answered if it fails.
  # --speed-limit/--speed-time: a download that stalls (under 10 kB/s for 2 minutes) is a failed try, not a hang
  # (12 Dec 2026: nothing else bounded a stalled transfer but the job's 300 minutes)
  # curl's exit code counts too: a transfer cut off after a 200 header still says 200 (and left a partial file)
  code=$(curl -sL -A "$UA" --retry 4 --retry-delay 30 --retry-all-errors --connect-timeout 60 --speed-limit 10000 --speed-time 120 \
    -o in.osm.pbf -w '%{http_code}' "$url") \
    || { echo "$id: download failed (curl exit $?, HTTP $code)"; rm -f in.osm.pbf; return 2; }
  if [ "$code" != "200" ]; then echo "$id: download failed (HTTP $code)"; rm -f in.osm.pbf; return 2; fi
  osmium tags-filter --overwrite -o filtered.osm.pbf in.osm.pbf $FILTER \
    || { echo "::warning::$id: osmium tags-filter failed"; rm -f in.osm.pbf filtered.osm.pbf; return 1; }
  python3 build.py --pbf filtered.osm.pbf --region "$id" --out "../out/$id" --source-bytes $(stat -c %s in.osm.pbf) \
    $PARQUET_FLAG || { echo "::warning::$id: build failed"; rm -f "../out/$id/stats.json"; }
  rm -f in.osm.pbf filtered.osm.pbf
}
pass() {  # list -> refused
  : > "$2"
  while IFS='|' read -r id url; do
    [ -n "$id" ] || continue
    echo "::group::$id"; one "$id" "$url" || { [ $? = 2 ] && echo "$id|$url" >> "$2"; }; echo "::endgroup::"
  done < "$1"
}
pass "$LIST" "$REFUSED"
for wait in ${RETRY_WAITS:-}; do
  [ -s "$REFUSED" ] || break
  sleep $(( wait + RANDOM % 60 ))
  mv "$REFUSED" "$REFUSED.prev"; pass "$REFUSED.prev" "$REFUSED"; rm -f "$REFUSED.prev"
done
n=$(grep -c . "$REFUSED" || true)
echo "$n refused on this runner"
exit 0
