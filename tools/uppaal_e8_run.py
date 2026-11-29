# -*- coding: utf-8 -*-
"""
uppaal_e8_run v1.0 - batch runner for the E8 verification jobs

Runs the (model x query) matrix sequentially and aggregates the results into CSV/MD.
Why sequential: 2-message models use 18-39 GB and the 3-message model uses 73 GB, so
running them concurrently would push the machine into swap (this machine has 93.6 GB).

Queries
  P1 Validity        : a correctly transmitted instance is correctly received
  P2 Agreement       : if one receiver receives it, the other receivers receive it too
  P3 AtMostOnce      : no duplicate delivery
  P4 NoFalseSuppress : a new instance is never suppressed (E8 instrumentation, machine check of Theorem 1)
  W1 FalseSupReach   : is false suppression reachable (E&lt;&gt; - counterexample search, fast)

Usage:
  python tools/uppaal_e8_run.py --dir <E8 dir> [--only MD_tid_open] [--timeout 7200]
"""
import argparse, csv, io, os, re, subprocess, sys, time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

VERIFYTA = os.environ.get("VERIFYTA", "verifyta")  # UPPAAL 5.0.0 verifyta; set VERIFYTA or put it on PATH

QUERIES = {
    "P1_Validity":
        "A[] forall(nthMtxReq:int[0, MAX_MSG_REQ]) "
        "( hasCorrectMtx(nthMtxReq) imply hasCorrectMrx(nthMtxReq) )",
    "P2_Agreement":
        "A[] forall(numRcvNode:int[1, NUM_NODES])( forall(nthMtxReq:int[0, MAX_MSG_REQ])( "
        "hasCorrectMrxFinished(numRcvNode, nthMtxReq) imply "
        "hasCorrectMrxAtOtherNode(numRcvNode, nthMtxReq) ) )",
    "P3_AtMostOnce":
        "A[] forall(numRcvNode:int[1, NUM_NODES]) !hasDupMsg(numRcvNode)",
    "P4_NoFalseSuppress":
        "A[] !sawFalseSuppress",
    "W1_FalseSupReach":
        "E<> sawFalseSuppress",
}

# (model tag, query key, expected, search options, budget [s])
#
# Rationale for the options - in the first run, MD P4 exceeded the 90 min budget with the default options (BFS).
# The log shows the BFS frontier grew to 4.7 million states (Load: 4,726,773) and memory
# exceeded 41 GB. Exhaustive safety (A[]) search must cover the whole space regardless of order, so
#   -o1 (depth first)      : the frontier is a stack instead of a queue, so resident memory drops sharply
#   -S2 (aggressive reduce): compresses the state representation
# are used. For counterexample search, -t1 (fastest trace) is the right choice.
# Lesson from measurement: -o1 (DFS) + -S2 (aggressive reduction) was slower and used more memory than the
# default options on this model (M-B Validity: 25 GB at 33 min, 51 GB at 65 min). The original model proved the
# same properties with default options in 27,718,819 states / 1,325 s CPU / 18 GB, and the E8 model has the same
# state vector as the original, so the default options are the right choice. -S trades time for memory,
# but memory was not the constraint here (43 GB spare).
EXH = []                      # exhaustive proof - same default options as the original model
CEX = ["-t1"]                 # counterexample search

EXT = ["-o1", "-S3"]          # extreme reduction - for large state spaces such as the envelope-released model

# In the second run, MD P4 reached 45.9 GB at 55 min and only 11 GB spare at 85 min, and was stopped.
# Releasing the envelope lets the sender issue the next instance much earlier, so interleavings explode.
# Jobs are reordered by necessity, and MD is attempted last with -S3.
#   required : MB (does the TID augmentation preserve the 3 properties)
#   required : ME (is there no false suppression even with wrap-around)
#   done     : MC (time-only breaks outside the envelope - counterexample obtained)
#   optional : MD (stronger claim than Theorem 1; only if resources remain)
JOBS = [
    # --- priority 1: does the TID guard preserve the 3 properties - envelope enforced, same scale as the original model ---
    ("MB_tid_env",   "P1_Validity",        "holds",       EXH, 10800),
    ("MB_tid_env",   "P2_Agreement",       "holds",       EXH, 10800),
    ("MB_tid_env",   "P3_AtMostOnce",      "holds",       EXH, 10800),
    ("MB_tid_env",   "P4_NoFalseSuppress", "holds",       EXH, 10800),
    # --- priority 2: key contrast. time-only breaks outside the envelope (counterexample, cheap) ---
    ("MC_time_open", "W1_FalseSupReach",   "cex reachable",   CEX, 1800),
    ("MC_time_open", "P1_Validity",        "cex",       CEX, 1800),
    # --- priority 3: TID wrap-around (3 instances x domain 2) ---
    ("ME_tid_wrap",  "P4_NoFalseSuppress", "holds",       EXH, 28800),
    ("ME_tid_wrap",  "P3_AtMostOnce",      "holds",       EXH, 28800),
    ("ME_tid_wrap",  "P1_Validity",        "holds",       EXH, 28800),
    # --- priority 4 (optional): stronger claim than Theorem 1. only if resources remain ---
    ("MD_tid_open",  "P4_NoFalseSuppress", "holds",       EXT, 28800),
    ("MD_tid_open",  "P1_Validity",        "holds",       EXT, 28800),
]

# The M-A (time only + envelope enforced) regression was removed from the queue.
# This model now has the same state vector as the original and differs only in how the guard is expressed,
# so quoting the baseline figures from the earlier verification log (verify_v367_20260705_1114.txt - 27,718,819 states,
# 1,325/1,413/1,208 s) gives the same information while saving 4 verification jobs.


def parse_log(txt):
    t = txt.replace("\r", "\n")
    verdict = ""
    if "Formula is satisfied" in t:
        verdict = "satisfied"
    if "Formula is NOT satisfied" in t:
        verdict = "NOT satisfied"
    def grab(pat):
        m = re.search(pat, t)
        return m.group(1) if m else ""
    return {
        "verdict": verdict,
        "states": grab(r"States stored\s*:\s*(\d+)"),
        "cpu_ms": grab(r"CPU user time used\s*:\s*(\d+)"),
        "res_kib": grab(r"Resident memory used\s*:\s*(\d+)"),
        "virt_kib": grab(r"Virtual memory used\s*:\s*(\d+)"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--only", default="", help="comma-separated model tags")
    ap.add_argument("--timeout", type=int, default=0,
                    help="additional cap on the per-job budget [s]. 0 = use per-job values")
    a = ap.parse_args()

    d = Path(a.dir)
    only = set(x.strip() for x in a.only.split(",")) if a.only else None
    csv_p = d / "E8_results.csv"

    # resume - skip (model, query) pairs that are already decided. One verification takes tens of minutes to hours,
    # so re-running is costly when runs are repeatedly stopped and resumed. TIMEOUT rows are retried.
    rows, done = [], set()
    if csv_p.exists():
        with io.open(csv_p, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                rows.append(r)
                if r.get("verdict") in ("satisfied", "NOT satisfied"):
                    done.add((r["model"], r["query"]))
        if done:
            print("Resume: skipping %d already decided" % len(done))

    jobs = [j for j in JOBS if not only or j[0] in only]
    print("E8 verification: %d jobs (per-job budget, capped by --timeout if given)" % len(jobs))
    print()

    for n, (tag, qk, expect, opts, budget) in enumerate(jobs, 1):
        budget = min(budget, a.timeout) if a.timeout > 0 else budget
        if (tag, qk) in done:
            print("  [%d/%d] %-14s %-20s SKIP (already decided)" % (n, len(jobs), tag, qk))
            continue
        # instrumentation variables (lastData + 2 flags) enlarge the state vector and raise verification cost a lot.
        # Only P4/W1 need instrumentation, so the instrumented variant (_i) is used only for those two queries.
        suffix = "_i" if qk in ("P4_NoFalseSuppress", "W1_FalseSupReach") else ""
        xml = d / ("FTD-DroneCAN_E8_%s%s.xml" % (tag, suffix))
        if not xml.exists():
            print("  [%d/%d] %-14s %-20s SKIP (no model)" % (n, len(jobs), tag, qk))
            continue
        qf = d / ("q_%s.q" % qk)
        io.open(qf, "w", encoding="utf-8").write(QUERIES[qk] + "\n")
        log = d / ("log_%s__%s.txt" % (tag, qk))

        print("  [%d/%d] %-14s %-20s expect=%-9s opt=%-10s budget=%5ds ..."
              % (n, len(jobs), tag, qk, expect, " ".join(opts), budget),
              end="", flush=True)
        t0 = time.time()
        try:
            p = subprocess.run([VERIFYTA, "-u"] + opts + [str(xml), str(qf)],
                               capture_output=True, timeout=budget)
            out = (p.stdout or b"").decode("utf-8", "replace") + \
                  (p.returncode and (p.stderr or b"").decode("utf-8", "replace") or "")
            timed_out = False
        except subprocess.TimeoutExpired as e:
            out = ((e.stdout or b"").decode("utf-8", "replace") if e.stdout else "")
            timed_out = True
        dt = time.time() - t0
        io.open(log, "w", encoding="utf-8").write(out)
        r = parse_log(out)
        r.update({"model": tag, "query": qk, "expect": expect,
                  "wall_s": round(dt, 1), "timeout": "YES" if timed_out else "",
                  "opts": " ".join(opts), "budget_s": budget})
        if timed_out:
            r["verdict"] = "TIMEOUT"
        rows.append(r)
        print(" %-13s %8.0fs  states=%-12s mem=%s GB"
              % (r["verdict"] or "?", dt, r["states"] or "-",
                 (("%.1f" % (int(r["res_kib"]) / 1048576)) if r["res_kib"] else "-")))

        cols = ["model", "query", "expect", "verdict", "wall_s", "budget_s", "states",
                "cpu_ms", "res_kib", "virt_kib", "timeout", "opts"]
        with io.open(csv_p, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader(); w.writerows(rows)

    print()
    print("Saved: %s (%d rows)" % (csv_p, len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
