# results_rev2 — final simulation campaign

8,901 OMNeT++ runs of `simulation/` (this commit) driven by
`tools/campaign_runner.py --jobs tools/jobs_rev2.json`: 8,850 statistical runs
(30 seeds per configuration cell) and 51 deterministic single runs. Together
with the 2,350 statistical and 11 deterministic runs of `results_rev1/` that
were not re-run here (less the unused `FullB_GE_B0`, 30 runs), they make up the
11,170 statistical runs and 62 deterministic scenarios reported in the study.

Every receiver rule of a configuration family runs on the same seeds, and each
bus draws from its own random-number stream, so rules can be compared per seed.

## Archives

Only the scalar files (`.sca`) are included; the analysis reads nothing else.
Each archive unpacks to bare `<config>-<iteration vars>#<repetition>.sca`
files, so all four can be unpacked into one directory.

| Archive | Configurations | Runs | Size | Content |
|---|---|---:|---:|---|
| `scalars_base.tar.xz` | 53 cells | 1,387 | 1.3 MB | i.i.d. BER sweep (`SW_BER_*`), burst-error ablation (`GE_*`), full message set and profiles without deadline (`FullB_GE_*`, `P2_GE_*`, `P3_GE_*`), multi-frame (`MFD4_*`, `MFD10_*`), deterministic scenarios |
| `scalars_receivers.tar.xz` | 117 cells | 2,234 | 3.3 MB | standard-receiver baselines B2, B2′, B2″ at transfer and frame level, TID-guard variants, replicate-all (`R2_*`) |
| `scalars_grid.tar.xz` | 72 cells | 2,160 | 0.3 MB | burst-parameter grid, 9 cells x 8 receiver rules (`GEP2_*`) |
| `scalars_deadline.tar.xz` | 104 cells | 3,120 | 2.5 MB | transmit deadline of 4 periods, all rules (`D4_*`) |

A "cell" is a configuration together with its iteration-variable values.

SHA-256 (also in `SHA256SUMS`; check with `sha256sum -c SHA256SUMS`):

```
fad6e1bd0ca6b8558b512fc0969926579d183f091be82b6eb716b2187cbca5c2  scalars_deadline.tar.xz
827c79cf7e30fe6c2d1a9fe1fcb38fc0ddad71d55fe603875df9c5cec4652941  scalars_grid.tar.xz
af2981785d0255afb2e55a77dd115432222ca1ca6a2f11c57451e48b74f4d737  scalars_receivers.tar.xz
73e642ef7bc741b05654ed2947171b4e7f85e05cd1f78151119a9fe9113af8ad  scalars_base.tar.xz
```

## Configuration names

| Suffix / prefix | Receiver rule |
|---|---|
| `B0`, `B0_nodedup` | single channel (B0 with the time-based dedup layer; `nodedup` = B0′, no dedup) |
| `time`, `FTD_time` | reception-time identification only ("time only", FTD-CAN) |
| `tid`, `FTD`, `FTD_tid` | FTD-DroneCAN: window and transfer-ID guard |
| `tidSet16`, `H16` | FTD-DroneCAN_H, per-TID horizon |
| `tidFwd`, `fwd` | FTD-DroneCAN_F, forward-distance rule |
| `ideal` | reference: full sequence number (needs extra wire bits) |
| `spec` | B2, transfer level, fixed 1 s interface switch (libcanard) |
| `specA` | B2′, transfer level, libuavcan adaptive switch (integer-millisecond estimator) |
| `specAX` | B2′ with a real-valued estimator (sensitivity check) |
| `spec1ms` | B2″, transfer level, designer-chosen 1 ms switch |
| `sF`, `sAF`, `sF1` | B2, B2′, B2″ at frame level (one reassembly state, as in the libraries) |

Prefixes: `SW_` i.i.d. bit errors; `GE_` Gilbert-Elliott bursts on an isolated
400 Hz flow; `GEP2_` burst-parameter grid; `FullB_`/`R2_Full_` full message set
P1; `P2_`/`P3_` traffic profiles; `R2_FullR_` replicate every flow; `MFD4_`,
`MFD10_` dual-channel 4- and 10-frame transfers; `D4_` with the transmit
deadline; `R2_FailB_`, `R2_IMOB_`, `R2_MFIMOB_` and the other single-run
configurations are the deterministic fault scenarios.

## summary/

| File | Written by | Content |
|---|---|---|
| `summary.csv` | `tools/summarize_runs.py` | one row per cell: runs, receiver module, and the means (95% CI) of sent, lost, deadline misses, application-visible failures, duplicates, out-of-order deliveries, plus the false-suppression total |
| `table_numbers.txt` | `tools/table_numbers.py` | standard receivers in the deterministic and i.i.d. experiments, multi-frame loss, ablation and grid for B2″, profiles at transfer vs frame level, transmit deadline, measured L_max |
| `paired_stats.txt` | `tools/paired_stats.py` | seed-paired differences (mean, 95% CI, better/tie/worse seeds), per-flow transfers never delivered, false-suppression count over the deadline runs |
| `perflow_table.txt` | `tools/perflow_table.py` | per-flow deadline misses, transfers never delivered and application-visible failures of the full message set |

All four files are regenerated identically (up to line endings on Windows checkouts) from the archives with the
commands in the top-level README. The mapping from these files to the tables
and figures of the study is in the top-level README, "Where the study's
numbers come from".
