"""Per-flow deadline misses, transfers never delivered and application-visible failures for the
full message set under burst errors (the per-flow table of the article, Appendix F).

Receiver rules (columns): B0' single channel, time only, B2'' (frame level, T_switch = 1 ms),
FTD-DroneCAN.  Means per minute over 30 seeds with the 95% t interval.

usage:
  python tools/perflow_table.py --res <dir with results_rev2 .sca files> \
         [--ini simulation/generated/full_B_L1.ini] [--out results_rev2/summary/perflow_table.txt]
"""
import argparse, io, math, re
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--res", required=True)
ap.add_argument("--ini", default="simulation/generated/full_B_L1.ini")
ap.add_argument("--out", default="results_rev2/summary/perflow_table.txt")
A = ap.parse_args()
RES = Path(A.res)
T30 = 2.045
CFGS = [("B0'", "FullB_GE_B0_nodedup"), ("time only", "FullB_GE_FTD_time"),
        ("B2''", "R2_Full_sF1"), ("FTD-DroneCAN", "FullB_GE_FTD")]

# flow name, CAN ID and replication mode from the '# Fxx (canId n, ..., CH|single)' headers
FLOWS, SND = [], {}
for ln in io.open(A.ini, encoding="utf-8"):
    m = re.match(r"#\s*(F\w+)\s*\(canId (\d+),.*?,\s*(\w+)\)", ln)
    if m and not any(f[1] == int(m.group(2)) for f in FLOWS):
        FLOWS.append((m.group(1), int(m.group(2)), m.group(3)))
    m = re.match(r"\*\.snd\[(\d+)\]\.canId = (\d+)", ln.strip())
    if m:
        SND["snd[%s]" % m.group(1)] = int(m.group(2))


def load(cfg):
    out = []
    for fn in sorted(RES.glob(cfg + "-#*.sca")):
        d = {}
        for ln in io.open(fn, encoding="utf-8", errors="replace"):
            if ln.startswith("scalar "):
                _, mod, name, val = ln.split(None, 3)
                d[(mod.split(".", 1)[1], name)] = float(val)
        out.append(d)
    if not out:
        raise SystemExit("no data: " + cfg)
    return out


def st(v):
    n = len(v); m = sum(v) / n
    return m, T30 * math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)) / math.sqrt(n)


def lost(d, cid):
    return sum(x for (m, k), x in d.items() if k == "sent" and SND.get(m) == cid) - d.get(("rx", "f%d_uniq" % cid), 0.0)


data = {lab: load(cfg) for lab, cfg in CFGS}
rows = []
fmt = lambda mc: "%8.2f +- %5.2f" % mc
rows.append("%-14s %-6s " % ("flow", "mode") + " ".join("%-17s" % lab for lab, _ in CFGS))
rows.append("-- deadline misses per flow")
for name, cid, mode in FLOWS:
    rows.append("%-14s %-6s " % (name, mode) + " ".join(fmt(st([d.get(("rx", "f%d_dMiss" % cid), 0.0) for d in data[lab]])) for lab, _ in CFGS))
rep = [cid for _, cid, mode in FLOWS if mode == "CH"]
non = [cid for _, cid, mode in FLOWS if mode != "CH"]
for title, ids in (("replicated", rep), ("non-replicated", non)):
    rows.append("%-21s " % title + " ".join(fmt(st([sum(d.get(("rx", "f%d_dMiss" % c), 0.0) for c in ids) for d in data[lab]])) for lab, _ in CFGS))
rows.append("%-21s " % "never delivered" + " ".join(fmt(st([sum(lost(d, c) for _, c, _m in FLOWS) for d in data[lab]])) for lab, _ in CFGS))
rows.append("%-21s " % "app. failures" + " ".join(
    fmt(st([sum(d.get(("rx", "f%d_dMiss" % c), 0.0) + lost(d, c) for _, c, _m in FLOWS) for d in data[lab]])) for lab, _ in CFGS))
Path(A.out).parent.mkdir(parents=True, exist_ok=True)
io.open(A.out, "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
print("\n".join(rows))
