"""Seed-paired comparisons of receiver rules on the final campaign (results_rev2), per-flow
transfers never delivered, and the false-suppression count.

Every receiver rule of a configuration family runs on the same seeds, so rules are compared
per seed: mean difference with its 95% t interval, and the number of seeds where the first
rule is better / tied / worse. Failure = deadline misses + transfers never delivered.

usage:
  python tools/paired_stats.py --res <dir with results_rev2 .sca files> \
         [--gen simulation/generated] [--out results_rev2/summary/paired_stats.txt]
"""
import argparse, io, math, re, sys
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--res", required=True)
ap.add_argument("--gen", default="simulation/generated", help="generated ini files (sender-to-CAN-ID map)")
ap.add_argument("--out", default="results_rev2/summary/paired_stats.txt")
A = ap.parse_args()
RES = Path(A.res)
buf = []


def say(*a):
    s = " ".join(str(x) for x in a); print(s); buf.append(s)


def load(cfg):
    out = {}
    for fn in RES.glob(cfg + "-#*.sca"):
        r = int(re.search(r"#(\d+)\.sca$", fn.name).group(1))
        d = {}
        for ln in io.open(fn, encoding="utf-8", errors="replace"):
            if ln.startswith("scalar "):
                _, mod, name, val = ln.split(None, 3)
                d[(mod.split(".", 1)[1], name)] = float(val)
        out[r] = d
    if not out:
        raise SystemExit("no data: " + cfg)
    return out


def node_of(d):
    return "rx" if any(m == "rx" for m, _ in d) else "nodeB"


def fail(d):
    n = node_of(d)
    sent = (sum(x for (m, k), x in d.items() if m.startswith("snd[") and k == "sent")
            if n == "rx" else d[("nodeA", "sent")])
    return d[(n, "deadlineMiss")] + sent - d[(n, "uniqueDelivered")], sent - d[(n, "uniqueDelivered")], d[(n, "deadlineMiss")]


def tq(df):   # two-sided 95% t quantile (small table)
    return {29: 2.045, 269: 1.969}.get(df, 2.0)


def paired(la, a, lb, b, key=0):
    A_, B_ = load(a), load(b)
    rs = sorted(set(A_) & set(B_))
    da = [fail(A_[r])[key] for r in rs]; db = [fail(B_[r])[key] for r in rs]
    diff = [x - y for x, y in zip(da, db)]
    n = len(diff); m = sum(diff) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in diff) / (n - 1)) if n > 1 else 0
    se = sd / math.sqrt(n) if n else 0
    better = sum(x < -1e-9 for x in diff); worse = sum(x > 1e-9 for x in diff); tie = n - better - worse
    t = m / se if se > 0 else float("inf") if m else 0
    ci = tq(n - 1) * se
    say("%-44s %8.2f vs %8.2f  diff %+8.2f (%+.2f, %+.2f)  better/tie/worse %d/%d/%d  t=%.1f"
        % (la + " vs " + lb, sum(da) / n, sum(db) / n, m, m - ci, m + ci, better, tie, worse, t))
    return m, ci, better, tie, worse


say("== Paired comparison: failures per minute (FTD-DroneCAN vs B2'' and others; nodl = no transmit deadline, D4 = deadline 4p)")
for P, ftd, d4 in [("P1", "FullB_GE_FTD", "Full"), ("P2", "P2_GE_FTD", "P2"), ("P3", "P3_GE_FTD", "P3")]:
    paired(P + " nodl FTD", ftd, "B2''", "R2_%s_sF1" % d4)
    paired(P + " nodl FTD", ftd, "B2'", "R2_%s_sAF" % d4)
    paired(P + " D4 FTD", "D4_%s_tid" % d4, "B2''", "D4_%s_sF1" % d4)
    paired(P + " D4 FTD", "D4_%s_tid" % d4, "B2'", "D4_%s_sAF" % d4)
    paired(P + " D4 B2''", "D4_%s_sF1" % d4, "B2'", "D4_%s_sAF" % d4)
    paired(P + " D4 FTD_F", "D4_%s_fwd" % d4, "FTD", "D4_%s_tid" % d4)
    paired(P + " D4 FTD lost", "D4_%s_tid" % d4, "B2'' lost", "D4_%s_sF1" % d4, key=1)
    paired(P + " D4 FTD dMiss", "D4_%s_tid" % d4, "B2'' dMiss", "D4_%s_sF1" % d4, key=2)
for ber in ("1e-1", "1e-2"):
    for tau in ("10ms", "50ms", "200ms"):
        paired("grid %s %s nodl FTD" % (ber, tau), "GEP2_tid-tauB=%s,berB=%s" % (tau, ber), "B2''", "GEP2_spec1ms-tauB=%s,berB=%s" % (tau, ber))
        paired("grid %s %s D4 FTD" % (ber, tau), "D4_GEP2_tid-tauB=%s,berB=%s" % (tau, ber), "B2''", "D4_GEP2_spec1ms-tauB=%s,berB=%s" % (tau, ber))
paired("ablation FTD", "GE_FTD_tid_W180", "B2''", "R2_GE_spec1ms")

say("\n== Transfers never delivered, per flow (sent on that CAN ID minus unique deliveries)")


# The CAN ID of each sender snd[i] is not in the scalars; read it from the generated ini.
def snd_map(ini):
    mp = {}
    for ln in io.open(ini, encoding="utf-8"):
        m = re.match(r"\*\.snd\[(\d+)\]\.canId = (\d+)", ln.strip())
        if m:
            mp[int(m.group(1))] = int(m.group(2))
    return mp


GEN = Path(A.gen)
MAPS = {"Full": snd_map(GEN / "full_B_L1.ini"), "P2": snd_map(GEN / "p2_L1.ini"), "P3": snd_map(GEN / "p3_L1.ini")}


def per_flow_lost(cfg, mp):
    D = load(cfg); acc = {}
    for d in D.values():
        sent = {}
        for (m, k), x in d.items():
            mm = re.match(r"snd\[(\d+)\]", m)
            if mm and k == "sent":
                c = mp[int(mm.group(1))]; sent[c] = sent.get(c, 0) + x
        for c, s in sent.items():
            acc.setdefault(c, []).append(s - d.get(("rx", "f%d_uniq" % c), 0))
    return {c: sum(v) / len(v) for c, v in acc.items()}


for P, a, b in [("Full", "FullB_GE_FTD", "R2_Full_sF1"), ("Full", "D4_Full_tid", "D4_Full_sF1"),
                ("P2", "D4_P2_tid", "D4_P2_sF1"), ("P3", "D4_P3_tid", "D4_P3_sF1"), ("P2", "P2_GE_FTD", "R2_P2_sF1")]:
    la, lb = per_flow_lost(a, MAPS[P]), per_flow_lost(b, MAPS[P])
    diffs = {c: lb[c] - la[c] for c in la if abs(lb[c] - la[c]) > 0.01}
    say("%-12s vs %-12s lost FTD %.2f B2'' %.2f  | by canId (B2''-FTD): %s" % (
        a, b, sum(la.values()), sum(lb.values()), ", ".join("%d:%+.2f" % kv for kv in sorted(diffs.items()))))

say("\n== Profile P2 without transmit deadline: mechanism")
for c in ["P2_GE_FTD", "R2_P2_sF1", "R2_P2_tidFwd"]:
    D = load(c)
    n = len(D)
    g = lambda k: sum(d.get(("rx", k), 0) for d in D.values()) / n
    say("%-14s dMiss %.1f  dup %.1f  ooo %.1f  supFalse(sum) %d  F02(can2) dMiss %.1f  chanAborted %.1f"
        % (c, g("deadlineMiss"), g("dupDelivered"), g("oooDelivered"),
           sum(d.get(("rx", "suppressedFalse"), 0) for d in D.values()), g("f2_dMiss"), g("chanTransferAborted")))
say("\n== False suppression with the transmit deadline: FTD-DroneCAN and variants H, F (total)")
tot = 0; runs = 0
for c in ["D4_Full_tid", "D4_Full_H16", "D4_Full_fwd", "D4_P2_tid", "D4_P2_H16", "D4_P2_fwd", "D4_P3_tid", "D4_P3_H16", "D4_P3_fwd",
          "D4_GE_tid", "D4_GE_H16", "D4_GE_fwd"] + ["D4_GEP2_%s-tauB=%s,berB=%s" % (p, t, b) for p in ("tid", "H16", "fwd")
                                                    for t in ("10ms", "50ms", "200ms") for b in ("1e-3", "1e-2", "1e-1")]:
    D = load(c); runs += len(D)
    tot += sum(d.get((node_of(d), "suppressedFalse"), 0) for d in D.values())
say("runs %d  suppressedFalse total %d" % (runs, tot))
D = load("R2_Full_sF1"); say("P1 nodl B2'' chanTransferAborted/min %.1f" % (sum(d[("rx", "chanTransferAborted")] for d in D.values()) / len(D)))
D = load("FullB_GE_FTD"); say("P1 nodl FTD  chanTransferAborted/min %.1f" % (sum(d[("rx", "chanTransferAborted")] for d in D.values()) / len(D)))
Path(A.out).parent.mkdir(parents=True, exist_ok=True)
io.open(A.out, "w", encoding="utf-8", newline="\n").write("\n".join(buf) + "\n")
print("saved", A.out)
