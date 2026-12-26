# results/identity: the atlas's endpoint register

Robustness plan, phase 1. Written by `deploy-mcp` after each database load (atlas/identity.py, via combine.py).

- `identity.parquet`: one row per endpoint the atlas has ever published, never deleted. Keyed by `ekey` (the
  endpoint's uid) and by where it is (`skey` = sha1 of the normalised service address, `layer`). Carries
  `dataset_key`, `first_seen`, and for endpoints that have left, `gone_since`, `gone_reason` and any `moved_*`.
- `aliases.parquet`: dataset keys that merged into another (old_key -> new_key).
- `seed.parquet`: the first_seen backfill, made once on 16 Dec 2026 from the 18 liveness backups (28 Nov to 15 Dec):
  each endpoint's earliest backup. Read only while the register doesn't exist yet. Dates from it mean "on or before".

A copy of each register goes to R2, `atlas-backup/identity/`. To restore, push a copy here as identity.parquet.
