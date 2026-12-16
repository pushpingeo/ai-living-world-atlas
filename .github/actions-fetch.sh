#!/usr/bin/env bash
# Fetch every published wave (runs/published.txt) and every tags-* branch, then combine them into /tmp/pub.
set -euo pipefail
mkdir -p /tmp/waves /tmp/pub
DS=(); LY=(); TG=()
while read -r b; do
  [ -z "$b" ] && continue
  case "$b" in \#*) continue;; esac
  if git fetch -q origin "results/$b" 2>/dev/null; then
    # a wave that produced nothing (e.g. a diagnostic run) has no parquet files; skip it rather than fail
    if python -m atlas.parts get FETCH_HEAD datasets "/tmp/waves/$b.datasets.parquet" \
       && python -m atlas.parts get FETCH_HEAD layers "/tmp/waves/$b.layers.parquet" uid,dataset_id,fields,title,abstract,geometry_type,q_pass,native_crs,crawled_at; then
      DS+=("/tmp/waves/$b.datasets.parquet"); LY+=("/tmp/waves/$b.layers.parquet")
    else echo "::warning::$b: could not read its datasets or layers; skipped" >&2; echo "$b: SKIPPED (could not read)" >> /tmp/pub/SOURCES.txt; continue; fi
    echo "$b: $(git show FETCH_HEAD:RUN.txt)" >> /tmp/pub/SOURCES.txt
  fi
done < runs/published.txt
for b in $(git ls-remote --heads origin 'results/tags-*' | awk '{print $2}' | sed 's#refs/heads/##'); do
  git fetch -q origin "$b" && git show FETCH_HEAD:tags.parquet > "/tmp/waves/$(basename $b).tags.parquet" 2>/dev/null && TG+=("/tmp/waves/$(basename $b).tags.parquet") || true
done
# the rolling liveness sweep (results/liveness): retired endpoints come out, publisher text edits go in.
# The sweep itself sets SKIP_LIVENESS=1, because it needs the index as published, retired endpoints included.
LV=""
if [ "${SKIP_LIVENESS:-0}" != "1" ] && git fetch -q origin results/liveness 2>/dev/null; then
  mkdir -p /tmp/liveness
  git show FETCH_HEAD:state.parquet > /tmp/liveness/state.parquet 2>/dev/null && LV=/tmp/liveness
  git show FETCH_HEAD:changes.parquet > /tmp/liveness/changes.parquet 2>/dev/null || rm -f /tmp/liveness/changes.parquet
fi
# the endpoint register (atlas/identity.py, robustness plan phase 1): only where IDENTITY=1 (deploy-mcp, which keeps it).
# A register that exists but can't be read stops the run: starting again from nothing would hand out new dataset_keys.
ID=""
if [ "${IDENTITY:-0}" = "1" ]; then
  mkdir -p /tmp/identity; rm -f /tmp/identity/*.parquet
  if git ls-remote --exit-code --heads origin results/identity >/dev/null 2>&1; then
    git fetch -q origin results/identity || { echo "::error::results/identity exists but couldn't be fetched"; exit 1; }
    for f in identity aliases seed; do git show "FETCH_HEAD:$f.parquet" > "/tmp/identity/$f.parquet" 2>/dev/null || rm -f "/tmp/identity/$f.parquet"; done
    if git cat-file -e FETCH_HEAD:identity.parquet 2>/dev/null && [ ! -s /tmp/identity/identity.parquet ]; then
      echo "::error::results/identity has identity.parquet but it couldn't be read"; exit 1; fi
  fi
  ID="--identity /tmp/identity/identity.parquet --identity-seed /tmp/identity/seed.parquet"
fi
# the dataset ids Tobler's main and newest release bind: a publish never loses one (contract rule, 15 Dec 2026)
python -m atlas.tobler_bound --out /tmp/pub/bound.txt
python -m atlas.combine "${DS[@]}" --layers "${LY[@]}" ${TG[@]:+--tags "${TG[@]}"} --out /tmp/pub --only-passing ${LV:+--liveness $LV} --hold /tmp/pub/bound.txt $ID  # the viewer and MCP carry passing datasets only; the full index stays in the wave files
