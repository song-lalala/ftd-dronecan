"""Article numbers from the final campaign (results_rev2): standard receivers at frame level,
the designer-configured B2'' (T_switch = 1 ms), dual-channel multi-frame transfers, and the
transmit-deadline campaign.

Application-visible failure = deadline misses + transfers never delivered (per minute).
Means are over the 30 seeds of a configuration, with the 95% t interval (29 d.o.f.).

usage:
  python tools/table_numbers.py --res <dir with results_rev2 .sca files> \
         [--out results_rev2/summary/table_numbers.txt]
"""
import argparse, io, math, re, sys
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--res", required=True)
ap.add_argument("--out", default="results_rev2/summary/table_numbers.txt")
A = ap.parse_args()
RES = Path(A.res)
T30 = 2.045
buf = []


def say(*a):
    s = " ".join(str(x) for x in a); print(s); buf.append(s)


def load(cfg):
    fs = sorted(RES.glob(cfg + "-#*.sca"), key=lambda p: int(re.search(r"#(\d+)\.sca$", p.name).group(1)))
    out = []
    for fn in fs:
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
    if n < 2:
        return m, 0.0
    return m, T30 * math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)) / math.sqrt(n)


def met(d, node):
    if node == "rx":
        sent = sum(x for (m, n), x in d.items() if m.startswith("snd[") and n == "sent")
    else:
        sent = d[("nodeA", "sent")]
    g = lambda k: d.get((node, k), 0.0)
    return dict(fail=g("deadlineMiss") + sent - g("uniqueDelivered"), lost=sent - g("uniqueDelivered"),
                dup=g("dupDelivered"), ooo=g("oooDelivered"), sent=sent)


def summ(cfg, node):
    ms = [met(d, node) for d in load(cfg)]
    return {k: st([m[k] for m in ms]) for k in ms[0]}, len(ms)


def line(lab, cfg, node):
    s, n = summ(cfg, node)
    say("%-30s n=%3d fail %8.2f +- %6.2f  lost %8.2f  dup %8.1f  ooo %8.1f"
        % (lab, n, s["fail"][0], s["fail"][1], s["lost"][0], s["dup"][0], s["ooo"][0]))
    return s


def rate(cfg, node="nodeB"):
    ds = load(cfg)
    lost = sum(d[("nodeA", "sent")] - d[(node, "uniqueDelivered")] for d in ds)
    sent = sum(d[("nodeA", "sent")] for d in ds)
    return lost, sent


say("== Deterministic scenarios, standard receivers (nodeC = the receiver that misses the frame)")
for c in ["R2_FailB_spec1ms", "R2_IMOB_spec1ms", "R2_MFIMOB_spec1ms",
          "R2_FailB_sF", "R2_IMOB_sF", "R2_MFIMOB_sF", "R2_FailB_sF1", "R2_IMOB_sF1", "R2_MFIMOB_sF1",
          "R2_FailB_sAF", "R2_IMOB_sAF", "R2_MFIMOB_sAF"]:
    d = load(c)[0]
    say("%-22s B lost %4d  C lost %4d  dupB %d" % (c, d[("nodeA", "sent")] - d[("nodeB", "uniqueDelivered")],
                                                d[("nodeA", "sent")] - d[("nodeC", "uniqueDelivered")],
                                                d[("nodeB", "dupDelivered")]))

say("\n== i.i.d. bit errors, standard receivers vs FTD-DroneCAN")
for c in ["R2_SW_spec1ms", "R2_SW_sF1", "R2_SW_sAF", "SW_BER_FTD_tid"]:
    for ber in ("1e-4", "1e-5", "1e-6"):
        l, s = rate("%s-ber=%s" % (c, ber))
        say("%-16s %s lost %5d / %d = %.3e" % (c, ber, l, s, l / s))

say("\n== Dual-channel multi-frame transfers, i.i.d. (BER 1e-4, retransmission off)")
for nf in (4, 10):
    for suf in ("B0", "spec", "specA", "spec1ms", "sF", "sAF", "sF1", "FTD", "H16", "fwd"):
        c = "MFD%d_%s" % (nf, suf)
        l, s = rate(c)
        ds = load(c)
        dup = sum(d[("nodeB", "dupDelivered")] for d in ds) / len(ds)
        v = [(d[("nodeA", "sent")] - d[("nodeB", "uniqueDelivered")]) / d[("nodeA", "sent")] for d in ds]
        m, ci = st(v)
        say("%-14s loss %.4f%% +- %.4f%% (%d/%d)  dup/min %.1f" % (c, 100 * m, 100 * ci, l, s, dup))

say("\n== Ablation and burst-parameter grid, B2'' (transfer level)")
line("GE spec1ms", "R2_GE_spec1ms", "nodeB")
for ber in ("1e-2", "1e-1"):
    for tau in ("10ms", "50ms", "200ms"):
        line("GEP2 spec1ms %s %s" % (ber, tau), "GEP2_spec1ms-tauB=%s,berB=%s" % (tau, ber), "nodeB")

say("\n== Full message set and profiles: transfer-level vs frame-level baselines")
for P, extra in [("Full", "FullB_GE_FTD"), ("P2", "P2_GE_FTD"), ("P3", "P3_GE_FTD")]:
    for tag in ("spec", "specA", "spec1ms", "sF", "sAF", "sF1"):
        line("%s %s" % (P, tag), "R2_%s_%s" % (P, tag), "rx")
    line("%s FTD" % P, extra, "rx")

say("\n== Full message set, deadline misses of the replicated flows (frame-level baselines)")
CH = [0, 1, 2, 4, 8, 9, 10]
for c in ["R2_Full_sF", "R2_Full_sAF", "R2_Full_sF1", "R2_Full_spec1ms", "FullB_GE_FTD"]:
    ds = load(c)
    say("%-18s repl dMiss %s   F02 %s  F03 %s  F06 %s" % (
        c, "%.1f+-%.1f" % st([sum(d.get(("rx", "f%d_dMiss" % i), 0) for i in CH) for d in ds]),
        "%.1f" % st([d.get(("rx", "f2_dMiss"), 0) for d in ds])[0],
        "%.1f" % st([d.get(("rx", "f4_dMiss"), 0) for d in ds])[0],
        "%.1f" % st([d.get(("rx", "f10_dMiss"), 0) for d in ds])[0]))

say("\n== Transmit deadline 4p")
for tag in ("B0", "spec", "specA", "spec1ms", "time", "tid", "H16", "fwd"):
    line("D4 GE " + tag, "D4_GE_" + tag, "nodeB")
for P in ("Full", "P2", "P3"):
    for tag in ("B0", "sF", "sAF", "sF1", "time", "tid", "H16", "fwd"):
        line("D4 %s %s" % (P, tag), "D4_%s_%s" % (P, tag), "rx")
for ber in ("1e-2", "1e-1"):
    for tau in ("10ms", "50ms", "200ms"):
        for tag in ("B0", "spec", "specA", "spec1ms", "time", "tid", "H16", "fwd"):
            line("D4 GEP2 %s %s %s" % (ber, tau, tag), "D4_GEP2_%s-tauB=%s,berB=%s" % (tag, tau, ber), "nodeB")

say("\n== Measured L_max with the transmit deadline (maximum age of the replicated flows)")
for P, periods in [("Full", {0: 2.5, 2: 5, 4: 20, 10: 200}), ("P2", None), ("P3", None)]:
    ds = load("D4_%s_tid" % P)
    ages = {}
    for d in ds:
        for (m, n), x in d.items():
            if m == "rx" and n.endswith("_ageMax_us"):
                ages[n] = max(ages.get(n, 0), x)
    say(P, " ".join("%s=%.0fus" % (k.replace("_ageMax_us", ""), v) for k, v in sorted(ages.items())))

Path(A.out).parent.mkdir(parents=True, exist_ok=True)
io.open(A.out, "w", encoding="utf-8", newline="\n").write("\n".join(buf) + "\n")
print("\nsaved", A.out)
