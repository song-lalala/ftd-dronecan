"""One row per configuration cell of a campaign: number of runs and the key receiver metrics.

A cell is a configuration plus its iteration-variable values (e.g. GEP2_tid with
tauB=10ms, berB=1e-1). The receiver is `rx` for the full-message-set and profile
configurations and `nodeB` otherwise (the deterministic IMO scenarios also report nodeC).

Columns (means over the runs of the cell; ci95 = 95% t half-width, blank for one run):
  sent            messages or transfers sent per run
  lost            sent minus unique deliveries (transfers never delivered)
  deadline_miss   deliveries after the application deadline
  app_fail        deadline_miss + lost (application-visible failures)
  dup, ooo        duplicate deliveries, deliveries after a newer instance
  false_supp      legitimate transfers suppressed by the receiver (total over runs)

usage:
  python tools/summarize_runs.py --res <dir with .sca files> --out results_rev2/summary/summary.csv
"""
import argparse, csv, io, math, os, re
from collections import defaultdict

T = {1: 12.706, 2: 4.303, 9: 2.262, 29: 2.045, 89: 1.987, 269: 1.969}


def tq(df):
    return T.get(df, 1.96 if df > 269 else 2.0)


def load(fn):
    d = {}
    for ln in io.open(fn, encoding="utf-8", errors="replace"):
        if ln.startswith("scalar "):
            _, mod, name, val = ln.split(None, 3)
            d[(mod.split(".", 1)[1], name)] = float(val)
    return d


def metrics(d):
    node = "rx" if any(m == "rx" for m, _ in d) else "nodeB"
    if node == "rx":
        sent = sum(x for (m, k), x in d.items() if m.startswith("snd[") and k == "sent")
    else:
        sent = d.get(("nodeA", "sent"), 0.0)
    g = lambda k: d.get((node, k), 0.0)
    lost = sent - g("uniqueDelivered")
    return node, dict(sent=sent, lost=lost, deadline_miss=g("deadlineMiss"), app_fail=g("deadlineMiss") + lost,
                      dup=g("dupDelivered"), ooo=g("oooDelivered"), false_supp=g("suppressedFalse"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cells = defaultdict(list)
    for f in sorted(os.listdir(a.res)):
        if f.endswith(".sca"):
            cells[re.sub(r"#\d+\.sca$", "", f).rstrip("-")].append(os.path.join(a.res, f))
    keys = ["sent", "lost", "deadline_miss", "app_fail", "dup", "ooo"]
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["config", "iteration", "runs", "receiver"] + sum([[k, k + "_ci95"] for k in keys], []) + ["false_supp"])
        total = 0
        for cell in sorted(cells):
            cfg, _, it = cell.partition("-")
            rows = [metrics(load(p)) for p in cells[cell]]
            node = rows[0][0]; ms = [m for _, m in rows]; n = len(ms); total += n
            out = [cfg, it, n, node]
            for k in keys:
                v = [m[k] for m in ms]; mean = sum(v) / n
                ci = tq(n - 1) * math.sqrt(sum((x - mean) ** 2 for x in v) / (n - 1)) / math.sqrt(n) if n > 1 else None
                out += ["%.4g" % mean, "" if ci is None else "%.3g" % ci]
            out.append("%d" % sum(m["false_supp"] for m in ms))
            w.writerow(out)
    print("%d cells, %d runs -> %s" % (len(cells), total, a.out))


if __name__ == "__main__":
    main()
