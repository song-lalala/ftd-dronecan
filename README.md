# FTD-DroneCAN

Formal models, simulation model, campaign tooling, and result data for the study:

> **FTD-DroneCAN: Fault-Tolerant Dual-Channel CAN for Small-UAV Onboard Networks**
> Moogeun Song, Jiyeon Kim and Dongik Lee. Manuscript submitted for publication.

FTD-DroneCAN integrates the FTD-CAN dual-channel scheme into the DroneCAN
transfer layer. It replicates each transfer on two asynchronous CAN channels,
reassembles each channel separately, delivers the first complete copy, and
suppresses a later copy only if it arrives within an elimination window derived
analytically from worst-case response-time analysis **and** carries the same
5-bit transfer-ID that DroneCAN already puts in every tail byte. The mechanism
costs zero additional bits on the wire, needs no frame-format change, and runs
on commercial off-the-shelf CAN controllers.

The name denotes the integration presented in this study. It is **not** part of
the DroneCAN specification.

**Prior work.** The UPPAAL model here originates from
M. Song and D. Lee, "Asynchronous Dual-Channel Controller Area Network for
Tolerating Inconsistent Message Omission and Duplication," *IEEE Access*,
vol. 12, pp. 183265–183278, 2024
([10.1109/ACCESS.2024.3511997](https://doi.org/10.1109/ACCESS.2024.3511997)).
`uppaal/FTD-CAN_v3.66_released.xml` is the model released with that article;
`uppaal/FTD-CAN_v3.67_corrected.xml` is the corrected version used here
(Appendix C of the study). Diffing the two reproduces the correction.

---

## What the repository covers

The models, tools and data here cover everything the study reports:

- **Transfer-ID guard.** Receiver policies `transferId` (FTD-DroneCAN) and its
  duplicate-free variants `tidSet` (per-TID horizon, "FTD-DroneCAN_H") and
  `tidFwd` (forward distance, "FTD-DroneCAN_F"); UPPAAL verification of the
  guard, including transfer-ID wraparound (`uppaal/E8_transfer_id/`).
- **The DroneCAN standard receiver as a baseline, at frame level.** B2
  (libcanard, fixed 1 s interface switch), B2′ (libuavcan, adaptive switch with
  its integer-millisecond estimator; `specAdaptiveExact` keeps the real-valued
  estimator for comparison), and B2″ (designer-chosen switch delay of 1 ms).
  Each keeps one reassembly state, as the libraries do.
- **Transmit deadline.** A sender drops a replica whose transmission has not
  started within 4 periods (`txDeadlinePeriods`), which bounds the age of any
  copy.
- **Common-cause failures** (beta-factor model), **burst-parameter grid**,
  **traffic profiles P1–P3**, **dual-channel multi-frame transfers**, and
  per-bus independent random-number streams so that every comparison is paired
  by seed.
- **The final campaign**: 11,170 statistical runs plus 62 deterministic
  scenarios (see [Run accounting](#run-accounting)).

## Layout

```
uppaal/            Formal verification (UPPAAL 5.0.0)
  FTD-CAN_v3.66_released.xml       model released with the 2024 article
  FTD-CAN_v3.67_corrected.xml      dispatcher ISR priority corrected
  FTD-CAN_v3.67_MSG3_enlarged.xml  MAX_MSG_NUM = 3, structural robustness
  queries/, logs/                  A[] invariants and verifyta output
  E8_transfer_id/                  transfer-ID guard verification
    models/        12 variants: guard on/off x envelope closed/open/wraparound
    queries/       validity, agreement, at-most-once, P4 no false suppression,
                   W1 false suppression reachable without the guard
    logs/          verifyta output
    E8_results.csv verdict, CPU time, state count, peak memory per job

simulation/        OMNeT++ 6.4 discrete-event model (final version)
  candemo.cc, *.ned, CanFrame.msg (+ generated CanFrame_m.*), Makefile
                   priority-arbitrated CAN / CAN FD bus, i.i.d. and
                   Gilbert-Elliott error processes, beta-factor common-cause
                   outage, retransmission, last-bit IMO/IMD injection, DroneCAN
                   multi-frame transfers, transmit deadline, receiver policies
                   none | time | transferId | tidSet | tidFwd | ideal |
                   spec (B2) | specAdaptive (B2') | specFrame / specAdaptiveFrame
                   (frame-level B2, B2', B2'')
  omnetpp.ini      every configuration of the study, including the
                   deterministic fault scenarios
  generated/       full-message-set and profile configurations written by
                   tools/msgset_tool.py (P1 full set L1-L3, replicate-all,
                   P2 hexacopter, P3 500 kb/s)

tools/             Python tooling (3.10+; matplotlib for the figures)
  msgset_tool.py       window synthesis and condition check (`window`),
                       assumption-violation grid (`robust`), ini generation
  campaign_runner.py   parallel campaign driver for a job list
  jobs_rev2.json       job list of the final campaign (results_rev2/)
  jobs_rev1.json       job list of the second campaign (results_rev1/)
  pack_scalars.py      packs .sca files into the results_rev2 archives
  summarize_runs.py    results_rev2/summary/summary.csv
  table_numbers.py     article numbers: standard receivers, multi-frame,
                       profiles, transmit deadline
  paired_stats.py      seed-paired comparisons, per-flow loss, false suppression
  perflow_table.py     per-flow table of the full message set
  plot_fig3_fig4.py    Figures 3 and 4 at final size
  campaign_agg.py, campaign_plots.py   aggregation and figures of results_rev1/
  uppaal_tid_gen.py, uppaal_e8_run.py  generate and run the E8 UPPAAL variants

msgset/            Frozen message set v1.2 (P1) and profile P2
results/           First campaign (490 runs)
results_rev1/      Second campaign (3,148 runs): summary/, figures/,
                   scalars.tar.gz
results_rev2/      Final campaign (8,901 runs): scalars_*.tar.xz, SHA256SUMS,
                   summary/ -- see results_rev2/README.md
```

## Environment

Run on Windows 11, AMD Ryzen 9 9950X (16C/32T), 94 GB RAM.

| Component | Version |
|---|---|
| UPPAAL | 5.0.0 |
| OMNeT++ | 6.4.0 (clang64 tool chain bundled with the Windows release) |
| Python | 3.14 (any 3.10+ works) |
| matplotlib | 3.10 (figures only) |

The enlarged UPPAAL model (`_MSG3_`) needs roughly 72 GB of memory and hours
per query; the corrected two-message model verifies in about 20 minutes per
query. The transfer-ID guard adds **no state**: it reads the last accepted
transfer-ID back from `mrxApp` instead of storing it, so the guarded
two-message model explores exactly the same 27,718,819 states as the unguarded
one, and the three-instance wraparound model the same 168,202,355 states as the
enlarged model. `E8_results.csv` holds the measured figures.

## Reproducing

All commands run from the repository root.

### 1. Window synthesis (Tables 2 and A3)

```
python tools/msgset_tool.py window --csv msgset/frozen_msgset_v1.2.csv --nerr 1 --per-frame --errbits 31 --out out/win
python tools/msgset_tool.py robust --csv msgset/frozen_msgset_v1.2.csv --per-frame --errbits 31 --out out/robust
```

`window` prints W_m per flow (e.g. F01 351 us, F07 4,511 us, F12 7,231 us) and
the margin p_m/(2 W_m); `robust` prints the 36-combination grid (e.g. 1 Mb/s,
n_err = 3, eps = 50 us, extra high-priority flow: minimum margin 1.26x at F01).

### 2. Formal verification (Table 4)

```
verifyta -o0 uppaal/FTD-CAN_v3.67_corrected.xml uppaal/queries/q1_q2_q3.q
VERIFYTA=<path to verifyta> python tools/uppaal_e8_run.py --dir uppaal/E8_transfer_id
```

Use default `verifyta` options; `-S1`/`-S2` roughly doubled wall time in our
runs.

### 3. Simulation campaign

Build with OMNeT++ (`cd simulation && make MODE=release` with the committed
Makefile, from an OMNeT++ shell), then:

```
python tools/campaign_runner.py --sim simulation --jobs tools/jobs_rev2.json \
       --result-dir results_rev2 --workers 24 [--opp <OMNeT++ install dir>]
```

The runner passes `-c <config> -r <run>` for every run of the job list;
results land in `simulation/results_rev2/`. A full campaign writes about
120 GB of vector files besides the scalars; only the scalars are analysed.

`results_rev1/` was produced by an earlier version of the simulator with
`tools/jobs_rev1.json`. The committed simulator reproduces those runs: in spot
checks every scalar of the earlier runs is identical, and the later version
only records additional scalars.

### 4. From the committed results

```
mkdir sca && for f in results_rev2/scalars_*.tar.xz; do tar -xJf "$f" -C sca; done
python tools/plot_fig3_fig4.py --sca sca --out out/figures
python tools/table_numbers.py  --res sca --out out/table_numbers.txt
python tools/paired_stats.py   --res sca --out out/paired_stats.txt
python tools/perflow_table.py  --res sca --out out/perflow_table.txt
python tools/summarize_runs.py --res sca --out out/summary.csv
```

The four text outputs and `summary.csv` are identical to the files committed
under `results_rev2/summary/`. For `results_rev1/`, unpack
`results_rev1/scalars.tar.gz` into `results_rev1/scalars/` and run
`tools/campaign_agg.py --res results_rev1/scalars --out <dir>`.

## Where the study's numbers come from

Numbering follows the submitted article. "rev2" is `results_rev2/`,
"rev1" is `results_rev1/`; configuration names are those of
`simulation/omnetpp.ini`.

| Item | Source |
|---|---|
| Table 2 — per-flow window synthesis | `msgset_tool.py window` (command above) |
| Table 3 — condition of Theorem 1 per replicated flow | W_m from Table 2; measured maximum ages: `table_numbers.txt`, "Measured L_max" (rev2 `D4_*_tid`) |
| Table 4 — UPPAAL verification summary | `uppaal/logs/`, `uppaal/E8_transfer_id/E8_results.csv` |
| Table 5 — frozen message set v1.2 | `msgset/frozen_msgset_v1.2.csv` |
| Table 6 — deterministic fault scenarios | rev2 single-run configurations (`R2_FailB_*`, `R2_IMOB_*`, `R2_MFIMOB_*`, `FTD_Fail`, `B0_Single_Fail`, `B1_Parallel_Fail`, `S_IMO_*`, `MF_IMO_*`) and rev1 `S_IMD_*`; `summary.csv`, `table_numbers.txt`, `results_rev1/summary/validity_and_determinism.csv` |
| Table 7 — identification-policy ablation | rev2: `GE_B0_nodedup`, `R2_GE_B0_W180`, `R2_GE_spec`, `R2_GE_specA`, `R2_GE_specAX`, `R2_GE_spec1ms`, `GE_FTD_W180`, `GE_FTD_tid_W180`, `R2_GE_tidSet16`, `R2_GE_tidFwd`, `R2_GE_ideal_W180`; `summary.csv` |
| Table 8 — multi-frame transfer loss | rev2 `MFD4_*`, `MFD10_*`; `table_numbers.txt` |
| Table 9 — benefit under correlated failures | rev1 `CM_*`; `results_rev1/summary/common_cause_beta_sweep.csv` |
| Table 10 — traffic profiles, with and without transmit deadline | rev2 `FullB_GE_*`, `P2_GE_*`, `P3_GE_*`, `R2_{Full,P2,P3}_*`, `D4_{Full,P2,P3}_*`; `table_numbers.txt`, `paired_stats.txt` |
| Table A3 — robustness of the synthesis | `msgset_tool.py robust` (command above) |
| Table A4 — Gilbert-Elliott parameters | `simulation/omnetpp.ini` (GE configurations) |
| Table A5 — loss under i.i.d. bit errors | rev2 `SW_BER_*` (standard receivers in Section 6.2: `R2_SW_*`); `summary.csv`, `table_numbers.txt` |
| Section 5.1 — validity check against Ferreira et al. | rev1 `FerreiraBER`; `results_rev1/summary/validity_and_determinism.csv` |
| Table A6 — window-width sensitivity | rev2 `GE_FTD`, `GE_FTD_W180`, `GE_FTD_W1080`, `GE_FTD_tid`, `GE_FTD_tid_W180`, `GE_FTD_tid_W1080`; `summary.csv` |
| Table A7 — per-flow results, full message set | rev2 `FullB_GE_B0_nodedup`, `FullB_GE_FTD_time`, `R2_Full_sF1`, `FullB_GE_FTD`; `perflow_table.txt` |
| Table A8 — bandwidth cost of redundancy | bus utilization scalars of rev2 `FullB_GE_*` and `R2_FullR_*`; `results_rev1/summary/paired_verification_bus_load.csv` |
| Table A9 — burst-parameter grid | rev2 `GEP2_*` (and `D4_GEP2_*` for the deadline rows of Section 6); `summary.csv`, `paired_stats.txt` |
| Figure 3 — i.i.d. BER sweep, square law | `plot_fig3_fig4.py` (rev2 `SW_BER_B0_nodedup`, `SW_BER_FTD_tid`) |
| Figure 4 — full message set, replicated flows | `plot_fig3_fig4.py` (the four Table A7 configurations) |
| Section 6, seed-paired comparisons and false suppression | `paired_stats.txt` |

Tables 1, A1, A2 and A10 and Figures 1 and 2 are analytical or expository and
have no data artifact.

Comments in the code and configuration files may use other equation, table
and section numbers; the table above gives the article's numbering.

## Run accounting

The study reports 11,170 statistical runs plus 62 deterministic scenarios.

| Source | Statistical | Deterministic |
|---|---:|---:|
| `results_rev2/` (all 8,901 runs) | 8,850 | 51 |
| `results_rev1/` configurations not re-run in rev2 | 2,350 | 11 |
| minus `FullB_GE_B0` (rev1; not used by the study) | −30 | |
| **Total** | **11,170** | **62** |

`results_rev1/` also holds configurations that rev2 re-ran with the same names;
the study uses the rev2 runs for those.

## Notes

- **Vector output is not included.** Only scalar output (`.sca`) is committed,
  which is what the analysis reads; vectors are regenerable from the committed
  configurations.
- `results/` is the first campaign (490 runs); the study's simulation numbers
  come from `results_rev1/` and `results_rev2/`.
- The `config description` lines inside the scalar files are free-text labels
  in Korean, written by the simulator at run time; no tool reads them.
- `results_rev1/figures/` are earlier versions of the figures; the article's
  Figures 3 and 4 come from `tools/plot_fig3_fig4.py`.
- All quantitative claims of the study are simulation-based and comparative.
  Hardware validation on an STM32/DroneCAN bench is future work; its protocol is
  Appendix I of the study.

## License

MIT — see [LICENSE](LICENSE).

## Citation

```bibtex
@misc{song2026ftddronecan,
  title  = {{FTD-DroneCAN}: Fault-Tolerant Dual-Channel {CAN} for Small-{UAV}
            Onboard Networks},
  author = {Song, Moogeun and Kim, Jiyeon and Lee, Dongik},
  year   = {2026},
  note   = {Manuscript submitted for publication}
}
```
