# Replay of the liveness history (24 Dec 2026)

Kept as the record of how the figures in `../sweep-false-failures-2026-12-24.md` were made; not run by any workflow.

1. Download the `liveness-backup` release's `liveness-state-*.parquet` files to `/tmp/lb`.
2. `python load.py` writes each night's checks to `/tmp/work` (an endpoint's check is read from the backup of the
   night it was made).
3. `python replay.py old`, then `r1`, then `new`: today's rules, rule 1 only, rules 1 to 3. `old` must match
   `history.csv` on results/liveness night for night; it did, exactly, for 29 Nov to 24 Dec.

`replay_old.csv`, `replay_r1.csv` and `replay_new.csv` are the three results.
