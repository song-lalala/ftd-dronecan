# -*- coding: utf-8 -*-
"""
campaign_agg v1.0 - aggregation of the second campaign (results_rev1/)

Reads results_rev1/ produced by campaign_runner v0.2 and builds its summary tables.
Items that the v0.1 aggregation (campaign_runner agg) did not cover:
  - per-flow deadline misses (f<prio>_dMiss) - win/loss table over all flows
  - per-bus utilization/frames/bits      - bandwidth cost of the margin
  - paired check (identical busA error sequences across configurations) - evidence for paired comparison
  - zero-event upper bound (rule of three)
  - 'application-level failure rate' including policy-induced losses

Output: <out>/rev1_*.csv + rev1_summary.md
Usage: python tools/campaign_agg.py --res simulation/results_rev1 --out <dir>
"""
import argparse, csv, glob, io, math, os, re, sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# frozen message set v1.2 - scalar keys are by priority (canId), so a reverse mapping is needed
PRIO2FLOW = [(0,"F01","ESC command","A","CH"), (1,"F09","Safety/arming status","B","CH"),
             (2,"F02","Attitude/angular-rate solution","A","CH"), (4,"F03","Backup raw IMU","B","CH"),
             (6,"F10","Time sync","C","SC"),      (8,"F04","Magnetometer","B","CH"),
             (9,"F05","Barometer","B","CH"),          (10,"F06","GNSS navigation solution","B","CH"),
             (11,"F06A","GNSS auxiliary","C","SC"),   (12,"F07","ESC status (x4)","C","SC"),
             (14,"F08","Battery","C","SC"),       (20,"F11","Heartbeat (x8)","D","SC"),
             (24,"F12","Telemetry","D","-"),    (28,"F13","Service/DNA","D","-")]

T = {1:0.0, 10:2.262, 30:2.045}   # Student t, 95% two-sided


def parse_sca(fn):
    sca, itv = {}, {}
    for line in io.open(fn, encoding="utf-8", errors="replace"):
        if line.startswith("scalar "):
            p = line.split(None, 3)
            if len(p) >= 4:
                try:
                    sca[(p[1].split(".")[-1], p[2])] = float(p[3])
                except ValueError:
                    pass
        elif line.startswith("itervar "):
            p = line.split()
            itv[p[1]] = p[2]
    return sca, itv


def load(resdir, cfg):
    """configuration name -> {itervar combination: [scalar dict per seed]}"""
    out = defaultdict(list)
    pat = os.path.join(resdir, f"{cfg}-*.sca")
    for fn in sorted(glob.glob(pat)):
        base = os.path.basename(fn)
        # supports both CFG-ber=1e-4-#0.sca and CFG-#0.sca; checked so another config sharing the prefix does not match
        m = re.match(re.escape(cfg) + r"(-.*?)?-#(\d+)\.sca$", base)
        if not m:
            continue
        sca, itv = parse_sca(fn)
        key = tuple(sorted(itv.items()))
        out[key].append(sca)
    return out


def stat(vals):
    n = len(vals)
    if n == 0:
        return 0.0, 0.0, 0
    m = sum(vals) / n
    if n < 2:
        return m, 0.0, n
    sd = math.sqrt(sum((v - m) ** 2 for v in vals) / (n - 1))
    t = T.get(n, 1.96 if n > 30 else 2.262)
    return m, t * sd / math.sqrt(n), n


def g(scas, mod, name):
    return [s.get((mod, name), 0.0) for s in scas]


def sent_total(s):
    return sum(v for (m, n), v in s.items()
               if n == "sent" and (m == "nodeA" or m.startswith("snd[")))


def fmt(m, ci):
    return f"{m:.2f} +/- {ci:.2f}" if ci else f"{m:.2f}"


def poisson_upper95(k, n):
    """95% upper bound of the probability for k observed events in n trials.
       k=0 uses the rule of three (3/n), k=1 uses 4.744/n (exact Poisson)."""
    if n <= 0:
        return float("nan")
    tab = {0: 3.0, 1: 4.744, 2: 6.296, 3: 7.754, 4: 9.154, 5: 10.513}
    return tab.get(int(k), int(k) + 2.0 * math.sqrt(int(k) + 1) + 2.0) / n


# ----------------------------------------------------------------------------- Table 1
def table_perflow(res, writer):
    cfgs = [("FullB_GE_B0_nodedup", "B0' single channel (no dedup)"),
            ("FullB_GE_B0",         "B0 single channel"),
            ("FullB_GE_FTD_time",   "FTD-CAN (time only)"),
            ("FullB_GE_FTD",        "FTD-DroneCAN (+TID)")]
    data = {c: load(res, c)[()] for c, _ in cfgs}
    rows = []
    for prio, fid, nm, crit, rep in PRIO2FLOW:
        row = {"flow": fid, "name": nm, "prio": prio, "crit": crit, "repl": rep}
        for c, _ in cfgs:
            m, ci, n = stat(g(data[c], "rx", f"f{prio}_dMiss"))
            row[c + "_mean"] = round(m, 3); row[c + "_ci95"] = round(ci, 3)
        rows.append(row)
    # summary rows
    for label, sel in [("CH flows total", lambda r: r["repl"] == "CH"),
                       ("non-CH flows total", lambda r: r["repl"] != "CH"),
                       ("all flows total", lambda r: True)]:
        prios = [p for p, f, n, c, rp in PRIO2FLOW if sel({"repl": rp})]
        row = {"flow": label, "name": "", "prio": "", "crit": "", "repl": ""}
        for c, _ in cfgs:
            per_seed = [sum(s.get(("rx", f"f{p}_dMiss"), 0.0) for p in prios) for s in data[c]]
            m, ci, n = stat(per_seed)
            row[c + "_mean"] = round(m, 3); row[c + "_ci95"] = round(ci, 3)
        rows.append(row)
    writer("rev1_perflow_deadline_miss", rows,
           ["flow", "name", "prio", "crit", "repl"] +
           [k + s for c, _ in cfgs for k, s in [(c, "_mean"), (c, "_ci95")]])
    return rows, cfgs, data


# ----------------------------------------------------------------------------- Table 2
def table_paired(data, cfgs, writer):
    """Whether busA error sequences are identical per seed across configurations - basis for paired comparison"""
    ref = "FullB_GE_FTD"
    rows = []
    for c, label in cfgs:
        a = g(data[c], "busA", "frameErrors")
        b = g(data[ref], "busA", "frameErrors")
        same = (len(a) == len(b) and all(x == y for x, y in zip(a, b)))
        rows.append({"config": c, "label": label, "n_seeds": len(a),
                     "busA_err_mean": round(sum(a) / len(a), 1),
                     "identical_to_FTD": "YES" if same else "no",
                     "busA_util": round(stat(g(data[c], "busA", "utilization"))[0], 4),
                     "busB_util": round(stat(g(data[c], "busB", "utilization"))[0], 4),
                     "busA_frames": round(stat(g(data[c], "busA", "deliveredFrames"))[0], 1),
                     "busB_frames": round(stat(g(data[c], "busB", "deliveredFrames"))[0], 1)})
    writer("rev1_paired_check_bus_load", rows,
           ["config", "label", "n_seeds", "identical_to_FTD", "busA_err_mean",
            "busA_util", "busB_util", "busA_frames", "busB_frames"])
    return rows


# ----------------------------------------------------------------------------- Table 3
def table_ber(res, writer):
    cfgs = [("SW_BER_B0_nodedup", "B0' single (no dedup)"), ("SW_BER_B0", "B0 single"),
            ("SW_BER_FTD", "FTD-CAN (time)"), ("SW_BER_FTD_tid", "FTD-DroneCAN (+TID)")]
    rows = []
    base = {}
    for c, label in cfgs:
        for key, scas in sorted(load(res, c).items()):
            ber = dict(key).get("ber", "-")
            sent = sum(sent_total(s) for s in scas)
            uniq = sum(s.get(("nodeB", "uniqueDelivered"), 0.0) for s in scas)
            lost = sent - uniq
            r = {"config": c, "label": label, "ber": ber, "n_seeds": len(scas),
                 "sent_total": int(sent), "lost_total": int(round(lost)),
                 "loss_rate": lost / sent if sent else 0,
                 "upper95": poisson_upper95(round(lost), sent)}
            if c == "SW_BER_B0_nodedup":
                base[ber] = lost
            rows.append(r)
    for r in rows:
        b = base.get(r["ber"])
        r["reduction_vs_B0p"] = (round(b / r["lost_total"], 1)
                                 if b and r["lost_total"] > 0 else
                                 (f">{b/3:.0f}" if b else "-"))
    writer("rev1_BER_sweep", rows,
           ["config", "label", "ber", "n_seeds", "sent_total", "lost_total",
            "loss_rate", "upper95", "reduction_vs_B0p"])
    return rows


# ----------------------------------------------------------------------------- Table 4
def table_burst(res, writer):
    cfgs = [("GE_B0_nodedup", "B0' single (no dedup)"), ("GE_B0", "B0 single (with dedup)"),
            ("GE_FTD", "FTD-CAN (time only)"), ("GE_FTD_tid", "FTD-DroneCAN (+TID)"),
            ("GE_FTD_ideal", "ideal sequence filter (reference)"),
            ("GE_FTD_skew", "time only + skew measurement"),
            ("GE_FTD_tid_skew", "+TID + skew measurement"),
            ("GE_FTD_W180", "time only + analytic window 180us"),
            ("GE_FTD_W1080", "time only + Eq. (2) max window 1080us"),
            ("GE_FTD_tid_W180", "+TID + window 180us"),
            ("GE_FTD_tid_W1080", "+TID + window 1080us")]
    rows = []
    for c, label in cfgs:
        scas = load(res, c)[()]
        if not scas:
            continue
        sent = [sent_total(s) for s in scas]
        uniq = g(scas, "nodeB", "uniqueDelivered")
        loss = [a - b for a, b in zip(sent, uniq)]
        dmiss = g(scas, "nodeB", "deadlineMiss")
        comb = [a + b for a, b in zip(dmiss, loss)]
        r = {"config": c, "label": label, "n_seeds": len(scas),
             "sent": int(sum(sent) / len(sent))}
        for nm, vals in [("unique", uniq), ("dup", g(scas, "nodeB", "dupDelivered")),
                         ("supFalse", g(scas, "nodeB", "suppressedFalse")),
                         ("stale", g(scas, "nodeB", "staleDropped")),
                         ("loss", loss), ("dMiss", dmiss), ("appFail", comb),
                         ("skewMax_us", g(scas, "nodeB", "skewMax_us")),
                         ("skewOverW22", g(scas, "nodeB", "skewOverW22"))]:
            m, ci, n = stat(vals)
            r[nm + "_mean"] = round(m, 3); r[nm + "_ci95"] = round(ci, 3)
        r["skewMax_worstseed"] = round(max(g(scas, "nodeB", "skewMax_us")), 1)
        rows.append(r)
    cols = ["config", "label", "n_seeds", "sent"]
    for nm in ["unique", "dup", "supFalse", "stale", "loss", "dMiss", "appFail",
               "skewMax_us", "skewOverW22"]:
        cols += [nm + "_mean", nm + "_ci95"]
    cols += ["skewMax_worstseed"]
    writer("rev1_burst_discrimination_policy", rows, cols)
    return rows


# ----------------------------------------------------------------------------- Table 5
def table_fullset_totals(res, writer):
    cfgs = [("FullB_GE_B0_nodedup", "B0' single (no dedup)"), ("FullB_GE_B0", "B0 single"),
            ("FullB_GE_FTD_time", "FTD-CAN (time only)"), ("FullB_GE_FTD", "FTD-DroneCAN (+TID)")]
    rows = []
    for c, label in cfgs:
        scas = load(res, c)[()]
        sent = [sent_total(s) for s in scas]
        uniq = g(scas, "rx", "uniqueDelivered")
        loss = [a - b for a, b in zip(sent, uniq)]
        dmiss = [sum(s.get(("rx", f"f{p}_dMiss"), 0.0) for p, *_ in PRIO2FLOW) for s in scas]
        comb = [a + b for a, b in zip(dmiss, loss)]
        r = {"config": c, "label": label, "n_seeds": len(scas)}
        for nm, vals in [("unique", uniq), ("dup", g(scas, "rx", "dupDelivered")),
                         ("supFalse", g(scas, "rx", "suppressedFalse")),
                         ("loss", loss), ("dMiss", dmiss), ("appFail", comb)]:
            m, ci, n = stat(vals)
            r[nm + "_mean"] = round(m, 3); r[nm + "_ci95"] = round(ci, 3)
        rows.append(r)
    cols = ["config", "label", "n_seeds"]
    for nm in ["unique", "dup", "supFalse", "loss", "dMiss", "appFail"]:
        cols += [nm + "_mean", nm + "_ci95"]
    writer("rev1_fullset_totals", rows, cols)
    return rows


# ----------------------------------------------------------------------------- Table 6
def table_misc(res, writer):
    rows = []
    # model validity
    scas = load(res, "FerreiraBER")[()]
    if scas:
        m, ci, n = stat(g(scas, "busA", "bitsPerError"))
        rows.append({"item": "FerreiraBER bits/error", "n": n,
                     "value": f"{m:.4g}", "ci95": f"{ci:.3g}",
                     "note": "vs. Ferreira 2004 measured 3.6e6 / theory 3.85e6"})
    # multi-frame BER
    for c, note in [("MF_BER_classic4", "classic 4 frames (600 bit exposed)"),
                    ("MF_BER_fd1", "CAN FD single frame (287 bit exposed)")]:
        scas = load(res, c)[()]
        if not scas:
            continue
        sent = [sent_total(s) for s in scas]
        uniq = g(scas, "nodeB", "uniqueDelivered")
        rate = [(a - b) / a for a, b in zip(sent, uniq)]
        m, ci, n = stat(rate)
        rows.append({"item": f"{c} transfer loss rate", "n": n,
                     "value": f"{m*100:.3f}%", "ci95": f"{ci*100:.3f}%", "note": note})
    # deterministic scenarios
    for c, mod, note in [("B0_Single_Fail", "nodeB", "1 s channel loss, single channel"),
                         ("B1_Parallel_Fail", "nodeB", "1 s channel loss, naive parallel"),
                         ("FTD_Fail", "nodeB", "1 s channel loss, FTD-DroneCAN"),
                         ("S_IMD_B0", "nodeB", "last-bit IMD, standard CAN"),
                         ("S_IMD_FTDdedup", "nodeB", "last-bit IMD, reception-time dedup"),
                         ("S_IMD_W180", "nodeB", "last-bit IMD, analytic window 180us"),
                         ("S_IMO_B0", "nodeC", "last-bit IMO, single channel (missing receiver)"),
                         ("S_IMO_FTD", "nodeC", "last-bit IMO, FTD-DroneCAN")]:
        scas = load(res, c)[()]
        if not scas:
            continue
        s = scas[0]
        sent = sent_total(s)
        uniq = s.get((mod, "uniqueDelivered"), 0.0)
        rows.append({"item": c, "n": 1,
                     "value": f"uniq={uniq:.0f} lost={sent-uniq:.0f} dup={s.get((mod,'dupDelivered'),0):.0f}",
                     "ci95": "-", "note": note})
    writer("rev1_misc_validity_deterministic", rows, ["item", "n", "value", "ci95", "note"])
    return rows


# ----------------------------------------------------------------------------- Table 7 (E1)
def table_cm(res, writer):
    """Common-cause failure beta sweep"""
    pf = 1 - (1 - 1e-4) ** 160          # iid BER=1e-4, nominal 160-bit frame
    rows = []
    b0, ftd = load(res, "CM_BER_B0"), load(res, "CM_BER_FTD")
    for key in sorted(b0, key=lambda k: float(dict(k)["beta"])):
        beta = float(dict(key)["beta"])
        s0, sf = b0[key], ftd[key]
        n0 = sum(sent_total(x) for x in s0)
        l0 = n0 - sum(x.get(("nodeB", "uniqueDelivered"), 0.0) for x in s0)
        nf = sum(sent_total(x) for x in sf)
        lf = nf - sum(x.get(("nodeB", "uniqueDelivered"), 0.0) for x in sf)
        r0, rf = l0 / n0, lf / nf
        pred = beta * pf + ((1 - beta) * pf) ** 2          # standard beta-factor
        rows.append({"experiment": "iid BER=1e-4", "beta": beta,
                     "cmDuty": f'{sf[0].get(("busA","cmDuty"),0):.3e}',
                     "n_msgs": int(n0), "single_lost": int(round(l0)), "single_rate": f"{r0:.4e}",
                     "dual_lost": int(round(lf)), "dual_rate": f"{rf:.4e}",
                     "reduction": round(r0 / rf, 1) if rf > 0 else "",
                     "analytic": f"{pred:.4e}",
                     "obs_over_pred": round(rf / pred, 3) if pred > 0 else ""})
    # GE burst - the gain is read correctly only when paired with the single-channel baseline at the same beta.
    # (Common-cause intervals act on the single channel too, so comparing with the beta=0 baseline underestimates it.)
    def appfail(scas, mod, prios=None):
        snt = [sent_total(x) for x in scas]
        uq = g(scas, mod, "uniqueDelivered")
        loss = [a - b for a, b in zip(snt, uq)]
        dm = (g(scas, mod, "deadlineMiss") if prios is None
              else [sum(x.get((mod, f"f{p}_dMiss"), 0.0) for p in prios) for x in scas])
        return stat([a + b for a, b in zip(dm, loss)]), stat(dm), stat(loss)

    ALLP = [p for p, *_ in PRIO2FLOW]
    for label, c0, cf, mod, prios in [
            ("GE burst (single 400Hz flow)", "CM_GE_B0", "CM_GE_FTD", "nodeB", None),
            ("GE burst (all 13 flows)", "CM_FullB_B0", "CM_FullB_FTD", "rx", ALLP)]:
        d0, df = load(res, c0), load(res, cf)
        for key in sorted(df, key=lambda k: float(dict(k)["beta"])):
            beta = float(dict(key)["beta"])
            (a0, a0c, _), (d0m, d0c, _), _ = appfail(d0[key], mod, prios)
            (af, afc, _), (dfm, dfc, _), (lfm, lfc, _) = appfail(df[key], mod, prios)
            rows.append({"experiment": label, "beta": beta,
                         "cmDuty": f'{df[key][0].get(("busA","cmDuty"),0):.3e}',
                         "n_msgs": "", "single_lost": "",
                         "single_rate": f"appFail {a0:.2f} +/- {a0c:.2f}",
                         "dual_lost": f"dMiss {dfm:.2f} +/- {dfc:.2f}",
                         "dual_rate": f"appFail {af:.2f} +/- {afc:.2f}",
                         "reduction": round(a0 / af, 1) if af > 0 else "",
                         "analytic": "", "obs_over_pred": ""})
    writer("rev1_E1_common_cause_beta_sweep", rows,
           ["experiment", "beta", "cmDuty", "n_msgs", "single_lost", "single_rate",
            "dual_lost", "dual_rate", "reduction", "analytic", "obs_over_pred"])
    return rows


# ----------------------------------------------------------------------------- Table 9 (E6)
def table_profiles(res, writer):
    """Additional traffic profiles

    P1 frozen 13 flows @1Mb/s (31.1%) / P2 hexa 14 flows @1Mb/s (55.4%) /
    P3 frozen 13 flows @500kb/s (62.2%, F07 violates Eq. (2)).
    """
    ALLP = [p for p, *_ in PRIO2FLOW] + [5]        # P2 adds F03B (prio 5)
    rows = []
    for pfx, b0, prof in [("FullB_GE", "FullB_GE_B0_nodedup", "P1 frozen 13 flows @1Mb/s (31.1%)"),
                          ("P2_GE", "P2_GE_B0", "P2 hexa 14 flows @1Mb/s (55.4%)"),
                          ("P3_GE", "P3_GE_B0", "P3 frozen 13 flows @500kb/s (62.2%)")]:
        base_af = None
        for cfg, label in [(b0, "single channel (no dedup)"),
                           (pfx + "_FTD_time", "FTD-CAN (time only)"),
                           (pfx + "_FTD", "FTD-DroneCAN (+TID)")]:
            scas = load(res, cfg)[()]
            if not scas:
                continue
            snt = [sent_total(x) for x in scas]
            uq = g(scas, "rx", "uniqueDelivered")
            loss = [a - b for a, b in zip(snt, uq)]
            dm = [sum(x.get(("rx", f"f{p}_dMiss"), 0.0) for p in ALLP) for x in scas]
            dmm, dmc, _ = stat(dm); lm, lc, _ = stat(loss)
            am, ac, _ = stat([a + b for a, b in zip(dm, loss)])
            if base_af is None:
                base_af = am
            rows.append({"profile": prof, "config": cfg, "label": label, "n_seeds": len(scas),
                         "dMiss": f"{dmm:.2f} +/- {dmc:.2f}", "loss": f"{lm:.2f} +/- {lc:.2f}",
                         "appFail": f"{am:.2f} +/- {ac:.2f}", "appFail_mean": round(am, 3),
                         "gain_vs_single": round(base_af / am, 1) if am > 0 else "",
                         "busA_util": round(stat(g(scas, "busA", "utilization"))[0], 4),
                         "busB_util": round(stat(g(scas, "busB", "utilization"))[0], 4)})
    writer("rev1_E6_traffic_profiles", rows,
           ["profile", "config", "label", "n_seeds", "dMiss", "loss", "appFail",
            "appFail_mean", "gain_vs_single", "busA_util", "busB_util"])
    return rows


# ----------------------------------------------------------------------------- Table 8 (E2)
def table_gep(res, writer):
    """GE parameter grid"""
    rows = []
    for cfg, label in [("GEP_B0", "B0' single (no dedup)"),
                       ("GEP_FTD_time", "FTD-CAN (time only)"),
                       ("GEP_FTD_tid", "FTD-DroneCAN (+TID)")]:
        d = load(res, cfg)
        for key in sorted(d, key=lambda k: (dict(k).get("berB", ""), dict(k).get("tauB", ""))):
            kv = dict(key)
            scas = d[key]
            snt = [sent_total(x) for x in scas]
            uq = g(scas, "nodeB", "uniqueDelivered")
            loss = [a - b for a, b in zip(snt, uq)]
            dm = g(scas, "nodeB", "deadlineMiss")
            lm, lc, _ = stat(loss); dmm, dmc, _ = stat(dm)
            am, ac, _ = stat([a + b for a, b in zip(dm, loss)])
            sf, sfc, _ = stat(g(scas, "nodeB", "suppressedFalse"))
            dup, dupc, _ = stat(g(scas, "nodeB", "dupDelivered"))
            rows.append({"config": cfg, "label": label,
                         "tauB": kv.get("tauB", ""), "berB": kv.get("berB", ""),
                         "n_seeds": len(scas),
                         "dMiss": f"{dmm:.2f} +/- {dmc:.2f}",
                         "loss": f"{lm:.2f} +/- {lc:.2f}",
                         "supFalse": f"{sf:.2f} +/- {sfc:.2f}",
                         "dup": f"{dup:.2f} +/- {dupc:.2f}",
                         "appFail": f"{am:.2f} +/- {ac:.2f}",
                         "appFail_mean": round(am, 3)})
    writer("rev1_E2_GE_parameter_grid", rows,
           ["config", "label", "tauB", "berB", "n_seeds", "dMiss", "loss",
            "supFalse", "dup", "appFail", "appFail_mean"])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    made = []

    def writer(name, rows, cols):
        p = out / f"{name}.csv"
        with io.open(p, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader(); w.writerows(rows)
        made.append(p.name)
        print(f"  saved {p.name}  ({len(rows)} rows)")

    print(f"Aggregating: {a.res}")
    pf, cfgs, data = table_perflow(a.res, writer)
    pr = table_paired(data, cfgs, writer)
    be = table_ber(a.res, writer)
    bu = table_burst(a.res, writer)
    ft = table_fullset_totals(a.res, writer)
    mi = table_misc(a.res, writer)
    cm = table_cm(a.res, writer)
    gp = table_gep(a.res, writer)
    pr6 = table_profiles(a.res, writer)

    md = io.StringIO()
    md.write("# Second campaign summary (independent RNG per bus, 808 runs)\n\n")
    md.write("## Paired check - identical bus A error sequences across configurations\n\n")
    md.write("| Configuration | Seeds | Same as FTD | busA errors (mean) | busA utilization | busB utilization |\n|---|---|---|---|---|---|\n")
    for r in pr:
        md.write(f"| {r['label']} | {r['n_seeds']} | **{r['identical_to_FTD']}** | {r['busA_err_mean']} "
                 f"| {r['busA_util']:.4f} | {r['busB_util']:.4f} |\n")
    md.write("\n## Per-flow deadline misses (per minute, 30 seeds +/- 95% CI)\n\n")
    md.write("| Flow | Criticality | Replication | B0' | B0 | Time only | +TID |\n|---|---|---|---|---|---|---|\n")
    for r in pf:
        md.write(f"| {r['flow']} | {r['crit']} | {r['repl']} "
                 f"| {fmt(r['FullB_GE_B0_nodedup_mean'], r['FullB_GE_B0_nodedup_ci95'])} "
                 f"| {fmt(r['FullB_GE_B0_mean'], r['FullB_GE_B0_ci95'])} "
                 f"| {fmt(r['FullB_GE_FTD_time_mean'], r['FullB_GE_FTD_time_ci95'])} "
                 f"| {fmt(r['FullB_GE_FTD_mean'], r['FullB_GE_FTD_ci95'])} |\n")
    md.write("\n## Burst / discrimination policy (single 400Hz flow, 30 seeds)\n\n")
    md.write("| Configuration | Unique delivered | Duplicates | False suppression | Loss | Deadline misses | App failure = deadline + loss |\n|---|---|---|---|---|---|---|\n")
    for r in bu:
        md.write(f"| {r['label']} | {fmt(r['unique_mean'], r['unique_ci95'])} | {fmt(r['dup_mean'], r['dup_ci95'])} "
                 f"| {fmt(r['supFalse_mean'], r['supFalse_ci95'])} | {fmt(r['loss_mean'], r['loss_ci95'])} "
                 f"| {fmt(r['dMiss_mean'], r['dMiss_ci95'])} | **{fmt(r['appFail_mean'], r['appFail_ci95'])}** |\n")
    md.write("\n## iid BER sweep (30 seeds x 3 BER)\n\n")
    md.write("| Configuration | BER | Sent | Lost | Loss rate | 95% upper bound | vs. B0' |\n|---|---|---|---|---|---|---|\n")
    for r in be:
        md.write(f"| {r['label']} | {r['ber']} | {r['sent_total']:,} | {r['lost_total']:,} "
                 f"| {r['loss_rate']:.3e} | {r['upper95']:.3e} | {r['reduction_vs_B0p']} |\n")
    md.write("\n## Full message set totals (30 seeds)\n\n")
    md.write("| Configuration | Unique delivered | Duplicates | False suppression | Loss | Deadline misses | App failure |\n|---|---|---|---|---|---|---|\n")
    for r in ft:
        md.write(f"| {r['label']} | {fmt(r['unique_mean'], r['unique_ci95'])} | {fmt(r['dup_mean'], r['dup_ci95'])} "
                 f"| {fmt(r['supFalse_mean'], r['supFalse_ci95'])} | {fmt(r['loss_mean'], r['loss_ci95'])} "
                 f"| {fmt(r['dMiss_mean'], r['dMiss_ci95'])} | **{fmt(r['appFail_mean'], r['appFail_ci95'])}** |\n")
    md.write("\n## Model validity / multi-frame / deterministic scenarios\n\n")
    md.write("| Item | n | Value | +/-95% | Note |\n|---|---|---|---|---|\n")
    for r in mi:
        md.write(f"| {r['item']} | {r['n']} | {r['value']} | {r['ci95']} | {r['note']} |\n")
    NL = chr(10)
    md.write(NL + "## E1 - Common-cause failure beta sweep" + NL + NL)
    md.write("beta = share of the bad-state loss intensity that is common-cause. "
             "The marginal loss probability of a single channel is invariant in beta (the 'single channel' column below)." + NL + NL)
    md.write("| Experiment | beta | Shared duty | Single channel | Dual channel | Reduction | Analytic | Observed/predicted |" + NL
             + "|---|---|---|---|---|---|---|---|" + NL)
    for r in cm:
        md.write(f"| {r['experiment']} | {r['beta']} | {r['cmDuty']} | {r['single_rate'] or r['single_lost']} "
                 f"| {r['dual_rate']} | {r['reduction']} | {r['analytic']} | {r['obs_over_pred']} |" + NL)
    md.write(NL + "## E2 - GE parameter grid" + NL + NL)
    md.write("| Configuration | tauB | BER_B | Deadline misses | Loss | False suppression | App failure |" + NL
             + "|---|---|---|---|---|---|---|" + NL)
    for r in gp:
        md.write(f"| {r['label']} | {r['tauB']} | {r['berB']} | {r['dMiss']} | {r['loss']} "
                 f"| {r['supFalse']} | **{r['appFail']}** |" + NL)
    md.write(NL + "## E6 - Additional traffic profiles" + NL + NL)
    md.write("| Profile | Configuration | Deadline misses | Policy-induced loss | App failure | vs. single | busA/busB |" + NL
             + "|---|---|---|---|---|---|---|" + NL)
    for r in pr6:
        md.write(f"| {r['profile']} | {r['label']} | {r['dMiss']} | {r['loss']} "
                 f"| **{r['appFail']}** | {r['gain_vs_single']} | {r['busA_util']:.3f}/{r['busB_util']:.3f} |" + NL)
    (out / "rev1_summary.md").write_text(md.getvalue(), encoding="utf-8")
    print(f"  saved rev1_summary.md\nDone: {len(made)+1} files -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
