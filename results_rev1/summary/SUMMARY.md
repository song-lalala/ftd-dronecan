# Second campaign summary (independent RNG per bus, 808 runs)

> **How to read this file.** It was written for the second campaign,
> before the final one. The 808 runs in the heading are the base campaign
> (the sections before E1); the sections marked E1, E2 and E6
> were added later from further runs in the same folder. `results_rev1/`
> holds 3,148 runs in all; `tools/jobs_rev1.json` lists every configuration.
>
> Names are those in use at the time: **"+TID"** is FTD-DroneCAN (window plus
> transfer-ID guard); **"FTD-CAN (time only)" / "Time only"** is
> reception-time identification alone; **B0** is a single channel with the
> time-based dedup layer and **B0'** a single channel without it. Table and
> figure numbers of the published study differ; the top-level README maps
> the study's tables to their data, most of which now come from
> `results_rev2/`.

## Paired verification — identical bus A error sequence across configurations

| Configuration | Seeds | Identical to FTD | busA errors (mean) | busA utilization | busB utilization |
|---|---|---|---|---|---|
| B0' single channel (no dedup) | 30 | **YES** | 12779.2 | 0.3112 | 0.0000 |
| B0 single channel | 30 | **YES** | 12779.2 | 0.3112 | 0.0000 |
| FTD-CAN (time only) | 30 | **YES** | 12779.2 | 0.3112 | 0.2408 |
| FTD-DroneCAN (+TID) | 30 | **YES** | 12779.2 | 0.3112 | 0.2408 |

## Deadline misses per flow (per minute, 30 seeds ± 95% CI)

| Flow | Criticality | Replication | B0' | B0 | Time only | +TID |
|---|---|---|---|---|---|---|
| F01 | A | CH | 69.23 ± 5.57 | 69.23 ± 5.57 | 2.63 ± 0.64 | 0.23 ± 0.19 |
| F09 | B | CH | 0.00 | 0.00 | 0.00 | 0.00 |
| F02 | A | CH | 438.80 ± 32.11 | 438.80 ± 32.11 | 58.03 ± 6.54 | 17.57 ± 5.24 |
| F03 | B | CH | 100.13 ± 8.62 | 100.13 ± 8.62 | 4.20 ± 1.20 | 4.37 ± 1.54 |
| F10 | C | SC | 4.80 ± 1.03 | 4.80 ± 1.03 | 4.80 ± 1.03 | 4.80 ± 1.03 |
| F04 | B | CH | 8.83 ± 1.70 | 8.83 ± 1.70 | 0.13 ± 0.13 | 0.03 ± 0.07 |
| F05 | B | CH | 12.03 ± 1.96 | 12.03 ± 1.96 | 0.37 ± 0.25 | 0.10 ± 0.15 |
| F06 | B | CH | 0.40 ± 0.23 | 0.40 ± 0.23 | 0.00 | 0.00 |
| F06A | C | SC | 0.00 | 0.00 | 0.00 | 0.00 |
| F07 | C | SC | 22.03 ± 4.14 | 22.03 ± 4.14 | 22.03 ± 4.14 | 22.03 ± 4.14 |
| F08 | C | SC | 0.40 ± 0.23 | 0.40 ± 0.23 | 0.40 ± 0.23 | 0.40 ± 0.23 |
| F11 | D | SC | 0.00 | 0.00 | 0.00 | 0.00 |
| F12 | D | — | 0.00 | 0.00 | 0.00 | 0.00 |
| F13 | D | — | 0.00 | 0.00 | 0.00 | 0.00 |
| CH flow total |  |  | 629.43 ± 47.87 | 629.43 ± 47.87 | 65.37 ± 8.05 | 22.30 ± 6.90 |
| Non-CH flow total |  |  | 27.23 ± 5.28 | 27.23 ± 5.28 | 27.23 ± 5.28 | 27.23 ± 5.28 |
| Overall total |  |  | 656.67 ± 52.33 | 656.67 ± 52.33 | 92.60 ± 11.28 | 49.53 ± 9.89 |

## Burst · identification policy (single 400Hz flow, 30 seeds)

| Configuration | Unique deliveries | Duplicates | False suppressions | Losses | Deadline misses | App failures = deadline + loss |
|---|---|---|---|---|---|---|
| B0' single (no dedup) | 24000.00 | 0.00 | 0.00 | 0.00 | 51.83 ± 4.07 | **51.83 ± 4.07** |
| B0 single (with dedup) | 23920.37 ± 5.89 | 0.00 | 79.63 ± 5.89 | 79.63 ± 5.89 | 49.43 ± 3.88 | **129.07 ± 9.46** |
| FTD-CAN (time only) | 23900.70 ± 5.32 | 455.73 ± 16.59 | 309.53 ± 15.52 | 99.30 ± 5.32 | 2.73 ± 0.75 | **102.03 ± 5.66** |
| FTD-DroneCAN (+TID) | 24000.00 | 630.43 ± 23.92 | 0.00 | 0.00 | 0.17 ± 0.14 | **0.17 ± 0.14** |
| Ideal sequence filter (reference) | 24000.00 | 489.40 ± 18.53 | 0.00 | 0.00 | 0.17 ± 0.14 | **0.17 ± 0.14** |
| Time only + skew instrumentation | 23900.70 ± 5.32 | 455.73 ± 16.59 | 309.53 ± 15.52 | 99.30 ± 5.32 | 2.73 ± 0.75 | **102.03 ± 5.66** |
| +TID + skew instrumentation | 24000.00 | 630.43 ± 23.92 | 0.00 | 0.00 | 0.17 ± 0.14 | **0.17 ± 0.14** |
| Time only + analytic window 180us | 23993.40 ± 1.04 | 1357.20 ± 50.40 | 35.37 ± 3.07 | 6.60 ± 1.04 | 1.30 ± 0.33 | **7.90 ± 1.19** |
| Time only + Eq. (2) maximum window 1080us | 23859.00 ± 7.60 | 338.23 ± 12.10 | 424.77 ± 19.51 | 141.00 ± 7.60 | 3.47 ± 0.84 | **144.47 ± 8.08** |
| +TID + window 180us | 24000.00 | 1417.33 ± 52.75 | 0.00 | 0.00 | 0.17 ± 0.14 | **0.17 ± 0.14** |
| +TID + window 1080us | 24000.00 | 523.13 ± 19.91 | 0.00 | 0.00 | 0.17 ± 0.14 | **0.17 ± 0.14** |

## iid BER sweep (30 seeds x 3 BER)

| Configuration | BER | Sent | Lost | Loss rate | 95% upper bound | vs. B0' |
|---|---|---|---|---|---|---|
| B0' single (no dedup) | 1e-4 | 720,000 | 11,675 | 1.622e-02 | 1.652e-02 | 1.0 |
| B0' single (no dedup) | 1e-5 | 720,000 | 1,141 | 1.585e-03 | 1.681e-03 | 1.0 |
| B0' single (no dedup) | 1e-6 | 720,000 | 107 | 1.486e-04 | 1.803e-04 | 1.0 |
| B0 single | 1e-4 | 720,000 | 11,675 | 1.622e-02 | 1.652e-02 | 1.0 |
| B0 single | 1e-5 | 720,000 | 1,141 | 1.585e-03 | 1.681e-03 | 1.0 |
| B0 single | 1e-6 | 720,000 | 107 | 1.486e-04 | 1.803e-04 | 1.0 |
| FTD-CAN (time) | 1e-4 | 720,000 | 203 | 2.819e-04 | 3.244e-04 | 57.5 |
| FTD-CAN (time) | 1e-5 | 720,000 | 2 | 2.778e-06 | 8.744e-06 | 570.5 |
| FTD-CAN (time) | 1e-6 | 720,000 | 0 | 0.000e+00 | 4.167e-06 | >36 |
| FTD-DroneCAN (+TID) | 1e-4 | 720,000 | 203 | 2.819e-04 | 3.244e-04 | 57.5 |
| FTD-DroneCAN (+TID) | 1e-5 | 720,000 | 2 | 2.778e-06 | 8.744e-06 | 570.5 |
| FTD-DroneCAN (+TID) | 1e-6 | 720,000 | 0 | 0.000e+00 | 4.167e-06 | >36 |

## Full message set totals (30 seeds)

| Configuration | Unique deliveries | Duplicates | False suppressions | Losses | Deadline misses | App failures |
|---|---|---|---|---|---|---|
| B0' single (no dedup) | 55138.17 ± 2.69 | 0.00 | 0.00 | 1.83 ± 2.69 | 656.67 ± 52.33 | **658.50 ± 51.66** |
| B0 single | 55138.17 ± 2.69 | 0.00 | 0.00 | 1.83 ± 2.69 | 656.67 ± 52.33 | **658.50 ± 51.66** |
| FTD-CAN (time only) | 55082.23 ± 4.18 | 2635.30 ± 112.35 | 237.80 ± 13.98 | 57.77 ± 4.18 | 92.60 ± 11.28 | **150.37 ± 14.29** |
| FTD-DroneCAN (+TID) | 55138.80 ± 1.82 | 3268.00 ± 145.26 | 0.00 | 1.20 ± 1.82 | 49.53 ± 9.89 | **50.73 ± 9.82** |

## Model validity · multi-frame · deterministic scenarios

| Item | n | Value | ±95% | Note |
|---|---|---|---|---|
| FerreiraBER bits/error | 10 | 3.85e+06 | 2.5e+05 | Compared with Ferreira 2004: measured 3.6e6 / theory 3.85e6 |
| MF_BER_classic4 transfer loss rate | 30 | 5.820% | 0.091% | classic 4 frames (600 bit exposed) |
| MF_BER_fd1 transfer loss rate | 30 | 2.840% | 0.059% | CAN FD single frame (287 bit exposed) |
| B0_Single_Fail | 1 | uniq=1600 lost=400 dup=0 | - | 1s channel loss, single channel |
| B1_Parallel_Fail | 1 | uniq=2000 lost=0 dup=1600 | - | 1s channel loss, naive parallel |
| FTD_Fail | 1 | uniq=2000 lost=0 dup=0 | - | 1s channel loss, FTD-DroneCAN |
| S_IMD_B0 | 1 | uniq=2000 lost=0 dup=20 | - | last-bit IMD, standard CAN |
| S_IMD_FTDdedup | 1 | uniq=2000 lost=0 dup=0 | - | last-bit IMD, reception-time dedup |
| S_IMD_W180 | 1 | uniq=2000 lost=0 dup=0 | - | last-bit IMD, analytic window 180us |
| S_IMO_B0 | 1 | uniq=1980 lost=20 dup=0 | - | last-bit IMO, single channel (missed receiver) |
| S_IMO_FTD | 1 | uniq=2000 lost=0 dup=0 | - | last-bit IMO, FTD-DroneCAN |

## E1 — Common-cause failure beta sweep

beta = fraction of the bad-state loss intensity that is common-cause. The marginal loss probability of a single channel does not depend on beta (see the 'Single channel' column below).

| Experiment | beta | Shared duty | Single channel | Dual channel | Reduction | Analytic | Observed/predicted |
|---|---|---|---|---|---|---|---|
| iid BER=1e-4 | 0.0 | 0.000e+00 | 1.5957e-02 | 2.5972e-04 | 61.4 | 2.5197e-04 | 1.031 |
| iid BER=1e-4 | 0.01 | 1.587e-04 | 1.5612e-02 | 3.8750e-04 | 40.3 | 4.0569e-04 | 0.955 |
| iid BER=1e-4 | 0.02 | 3.175e-04 | 1.6251e-02 | 5.5556e-04 | 29.3 | 5.5946e-04 | 0.993 |
| iid BER=1e-4 | 0.05 | 7.937e-04 | 1.5886e-02 | 1.0056e-03 | 15.8 | 1.0211e-03 | 0.985 |
| iid BER=1e-4 | 0.1 | 1.587e-03 | 1.5874e-02 | 1.8583e-03 | 8.5 | 1.7914e-03 | 1.037 |
| iid BER=1e-4 | 0.2 | 3.175e-03 | 1.5817e-02 | 3.1542e-03 | 5.0 | 3.3360e-03 | 0.946 |
| iid BER=1e-4 | 0.5 | 7.937e-03 | 1.6158e-02 | 7.9722e-03 | 2.0 | 7.9997e-03 | 0.997 |
| iid BER=1e-4 | 1.0 | 1.587e-02 | 1.5858e-02 | 1.5858e-02 | 1.0 | 1.5873e-02 | 0.999 |
| GE burst (single 400Hz flow) | 0.0 | 0.000e+00 | appFail 51.83 ± 4.07 | appFail 0.17 ± 0.14 | 311.0 |  |  |
| GE burst (single 400Hz flow) | 0.01 | 3.808e-04 | appFail 57.03 ± 5.47 | appFail 6.87 ± 5.24 | 8.3 |  |  |
| GE burst (single 400Hz flow) | 0.02 | 7.616e-04 | appFail 61.53 ± 8.85 | appFail 10.57 ± 8.11 | 5.8 |  |  |
| GE burst (single 400Hz flow) | 0.05 | 1.904e-03 | appFail 98.03 ± 20.53 | appFail 44.27 ± 16.41 | 2.2 |  |  |
| GE burst (single 400Hz flow) | 0.1 | 3.808e-03 | appFail 100.23 ± 18.95 | appFail 91.73 ± 24.42 | 1.1 |  |  |
| GE burst (single 400Hz flow) | 0.2 | 7.616e-03 | appFail 205.43 ± 33.04 | appFail 183.50 ± 42.45 | 1.1 |  |  |
| GE burst (single 400Hz flow) | 0.5 | 1.904e-02 | appFail 454.20 ± 47.28 | appFail 499.17 ± 64.44 | 0.9 |  |  |
| GE burst (single 400Hz flow) | 1.0 | 3.808e-02 | appFail 870.27 ± 52.65 | appFail 870.27 ± 52.65 | 1.0 |  |  |
| GE burst (all 13 flows) | 0.0 | 0.000e+00 | appFail 658.50 ± 51.66 | appFail 50.73 ± 9.82 | 13.0 |  |  |
| GE burst (all 13 flows) | 0.05 | 1.904e-03 | appFail 603.57 ± 46.34 | appFail 123.60 ± 29.15 | 4.9 |  |  |
| GE burst (all 13 flows) | 0.2 | 7.616e-03 | appFail 488.27 ± 75.11 | appFail 320.87 ± 50.35 | 1.5 |  |  |
| GE burst (all 13 flows) | 0.5 | 1.904e-02 | appFail 826.10 ± 111.54 | appFail 818.20 ± 86.56 | 1.0 |  |  |
| GE burst (all 13 flows) | 1.0 | 3.808e-02 | appFail 1647.83 ± 178.78 | appFail 1647.03 ± 178.62 | 1.0 |  |  |

## E2 — GE parameter grid

| Configuration | tauB | BER_B | Deadline misses | Losses | False suppressions | App failures |
|---|---|---|---|---|---|---|
| B0' single (no dedup) | 10ms | 1e-1 | 203.90 ± 15.11 | 0.00 ± 0.00 | 0.00 ± 0.00 | **203.90 ± 15.11** |
| B0' single (no dedup) | 200ms | 1e-1 | 4403.97 ± 264.00 | 20.07 ± 31.17 | 0.00 ± 0.00 | **4424.03 ± 259.80** |
| B0' single (no dedup) | 50ms | 1e-1 | 1119.20 ± 79.83 | 0.00 ± 0.00 | 0.00 ± 0.00 | **1119.20 ± 79.83** |
| B0' single (no dedup) | 10ms | 1e-2 | 9.93 ± 1.70 | 0.03 ± 0.07 | 0.00 ± 0.00 | **9.97 ± 1.69** |
| B0' single (no dedup) | 200ms | 1e-2 | 215.10 ± 14.81 | 0.03 ± 0.07 | 0.00 ± 0.00 | **215.13 ± 14.83** |
| B0' single (no dedup) | 50ms | 1e-2 | 59.47 ± 5.45 | 0.03 ± 0.07 | 0.00 ± 0.00 | **59.50 ± 5.46** |
| B0' single (no dedup) | 10ms | 1e-3 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | **0.00 ± 0.00** |
| B0' single (no dedup) | 200ms | 1e-3 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | **0.00 ± 0.00** |
| B0' single (no dedup) | 50ms | 1e-3 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | **0.00 ± 0.00** |
| FTD-CAN (time only) | 10ms | 1e-1 | 0.97 ± 0.44 | 43.60 ± 2.43 | 90.30 ± 5.07 | **44.57 ± 2.61** |
| FTD-CAN (time only) | 200ms | 1e-1 | 251.70 ± 25.12 | 977.67 ± 75.61 | 2093.10 ± 166.29 | **1229.37 ± 99.34** |
| FTD-CAN (time only) | 50ms | 1e-1 | 25.50 ± 3.50 | 177.53 ± 10.86 | 380.93 ± 23.16 | **203.03 ± 13.88** |
| FTD-CAN (time only) | 10ms | 1e-2 | 0.43 ± 0.25 | 22.33 ± 1.99 | 64.37 ± 4.85 | **22.77 ± 2.04** |
| FTD-CAN (time only) | 200ms | 1e-2 | 14.23 ± 1.79 | 335.40 ± 13.51 | 1081.17 ± 41.35 | **349.63 ± 13.75** |
| FTD-CAN (time only) | 50ms | 1e-2 | 2.83 ± 0.77 | 98.00 ± 4.61 | 311.20 ± 14.57 | **100.83 ± 4.86** |
| FTD-CAN (time only) | 10ms | 1e-3 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | **0.00 ± 0.00** |
| FTD-CAN (time only) | 200ms | 1e-3 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | **0.00 ± 0.00** |
| FTD-CAN (time only) | 50ms | 1e-3 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | **0.00 ± 0.00** |
| FTD-DroneCAN (+TID) | 10ms | 1e-1 | 1.60 ± 0.98 | 0.00 ± 0.00 | 0.00 ± 0.00 | **1.60 ± 0.98** |
| FTD-DroneCAN (+TID) | 200ms | 1e-1 | 801.33 ± 97.46 | 4.83 ± 9.88 | 9.73 ± 1.02 | **806.17 ± 95.94** |
| FTD-DroneCAN (+TID) | 50ms | 1e-1 | 60.43 ± 11.03 | 0.00 ± 0.00 | 1.63 ± 0.37 | **60.43 ± 11.03** |
| FTD-DroneCAN (+TID) | 10ms | 1e-2 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | **0.00 ± 0.00** |
| FTD-DroneCAN (+TID) | 200ms | 1e-2 | 2.00 ± 0.48 | 0.00 ± 0.00 | 0.00 ± 0.00 | **2.00 ± 0.48** |
| FTD-DroneCAN (+TID) | 50ms | 1e-2 | 0.03 ± 0.07 | 0.00 ± 0.00 | 0.00 ± 0.00 | **0.03 ± 0.07** |
| FTD-DroneCAN (+TID) | 10ms | 1e-3 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | **0.00 ± 0.00** |
| FTD-DroneCAN (+TID) | 200ms | 1e-3 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | **0.00 ± 0.00** |
| FTD-DroneCAN (+TID) | 50ms | 1e-3 | 0.00 ± 0.00 | 0.00 ± 0.00 | 0.00 ± 0.00 | **0.00 ± 0.00** |

## E6 — Additional traffic profiles

| Profile | Configuration | Deadline misses | Policy-induced losses | App failures | vs. single | busA/busB |
|---|---|---|---|---|---|---|
| P1 frozen 13 flows @1Mb/s (31.1%) | Single channel (no dedup) | 656.67 ± 52.33 | 1.83 ± 2.69 | **658.50 ± 51.66** | 1.0 | 0.311/0.000 |
| P1 frozen 13 flows @1Mb/s (31.1%) | FTD-CAN (time only) | 92.60 ± 11.28 | 57.77 ± 4.18 | **150.37 ± 14.29** | 4.4 | 0.311/0.241 |
| P1 frozen 13 flows @1Mb/s (31.1%) | FTD-DroneCAN (+TID) | 49.53 ± 9.89 | 1.20 ± 1.82 | **50.73 ± 9.82** | 13.0 | 0.311/0.241 |
| P2 hexa 14 flows @1Mb/s (55.4%) | Single channel (no dedup) | 1817.30 ± 116.29 | 0.53 ± 0.90 | **1817.83 ± 116.22** | 1.0 | 0.554/0.000 |
| P2 hexa 14 flows @1Mb/s (55.4%) | FTD-CAN (time only) | 273.83 ± 24.23 | 214.70 ± 11.57 | **488.53 ± 35.03** | 3.7 | 0.554/0.441 |
| P2 hexa 14 flows @1Mb/s (55.4%) | FTD-DroneCAN (+TID) | 150.30 ± 22.69 | 0.53 ± 0.90 | **150.83 ± 22.76** | 12.1 | 0.554/0.441 |
| P3 frozen 13 flows @500kb/s (62.2%) | Single channel (no dedup) | 1476.87 ± 103.38 | 1.33 ± 2.02 | **1478.20 ± 103.12** | 1.0 | 0.622/0.000 |
| P3 frozen 13 flows @500kb/s (62.2%) | FTD-CAN (time only) | 349.53 ± 27.45 | 330.03 ± 16.87 | **679.57 ± 42.95** | 2.2 | 0.622/0.482 |
| P3 frozen 13 flows @500kb/s (62.2%) | FTD-DroneCAN (+TID) | 142.27 ± 19.82 | 1.07 ± 1.84 | **143.33 ± 19.87** | 10.3 | 0.622/0.482 |
