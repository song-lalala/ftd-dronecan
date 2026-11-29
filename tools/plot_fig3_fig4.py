"""Figures 3 and 4 of the article, drawn at final size from the scalar results.

Fig. 3  transfer loss under i.i.d. bit errors, single channel vs FTD-DroneCAN, with the
        theory lines p_f and p_f^2 (p_f = 1 - (1 - BER)^160) and a 95% Poisson upper
        bound where no transfer was lost.       configs SW_BER_B0_nodedup, SW_BER_FTD_tid
Fig. 4  deadline misses plus transfers never delivered for the seven replicated flows of
        the full message set under burst errors, four receiver rules.
                                                configs FullB_GE_B0_nodedup, FullB_GE_FTD_time,
                                                R2_Full_sF1 (B2''), FullB_GE_FTD

Final width 3.4 in (one column), 8 pt text (7.5 pt ticks and legend), vector PDF plus PNG.
The per-flow numbers of Fig. 4 are printed to stdout.

usage:
  python tools/plot_fig3_fig4.py --sca <dir with results_rev2 .sca files> \
         --ini simulation/generated/full_B_L1.ini --out <output dir>
(unpack results_rev2/scalars_*.tar.xz into one directory first)
"""
import argparse, io, math, re, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--sca", required=True, help="directory holding the results_rev2 .sca files")
ap.add_argument("--ini", default="simulation/generated/full_B_L1.ini", help="sender-to-CAN-ID map (default: %(default)s)")
ap.add_argument("--out", required=True, help="output directory for the figures")
A = ap.parse_args()

BLUE, AQUA, YELLOW, PURPLE = "#2a78d6", "#1baf7a", "#eda100", "#8a63c9"
GRAY, INK, SUB, SURF = "#9a9891", "#0b0b0b", "#52514e", "#ffffff"
SCA = Path(A.sca)
OUT = Path(A.out)
T30 = 2.045  # two-sided 95% t quantile, 29 degrees of freedom
plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
    "legend.fontsize": 7.5, "axes.edgecolor": SUB, "axes.labelcolor": INK,
    "xtick.color": SUB, "ytick.color": SUB, "axes.linewidth": 0.7,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e7e6e1", "grid.linewidth": 0.5,
    "axes.axisbelow": True, "legend.frameon": False, "pdf.fonttype": 42,
})


def load(pattern):
    out = []
    for fn in sorted(SCA.glob(pattern)):
        d = {}
        for ln in io.open(fn, encoding="utf-8", errors="replace"):
            if ln.startswith("scalar "):
                p = ln.split(None, 3)
                d[(p[1].split(".")[-1], p[2])] = float(p[3])
        out.append(d)
    if not out:
        raise SystemExit("no data: " + pattern)
    return out


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / (name + "." + ext), bbox_inches="tight", pad_inches=0.02, dpi=300)
    print("saved", OUT / (name + ".pdf"))
    plt.close(fig)


# ------------------------------------------------------------------ Fig. 3
POIS_UP = {0: 3.0, 1: 4.744, 2: 6.296, 3: 7.754}  # 95% one-sided Poisson upper limits for k events


def pois_upper(k, n):
    return POIS_UP.get(int(k), int(k) + 2.0 * math.sqrt(int(k) + 1) + 2.0) / n


def fig3():
    bers = ["1e-6", "1e-5", "1e-4"]; bv = [1e-6, 1e-5, 1e-4]

    def totals(cfg):
        out = []
        for b in bers:
            ds = load("%s-ber=%s-#*.sca" % (cfg, b))
            n = sum(d[("nodeA", "sent")] for d in ds)
            k = n - sum(d[("nodeB", "uniqueDelivered")] for d in ds)
            out.append((int(round(k)), int(n)))
        return out

    # Measured values are markers with 95% upper bars; theory is drawn as lines over the whole
    # x range so that both stay visible. A point without events is an open triangle at its
    # 95% upper bound and is listed in the legend.
    b0, ft = totals("SW_BER_B0_nodedup"), totals("SW_BER_FTD_tid")
    xs = [10 ** (-6.5 + i * 0.05) for i in range(64)]
    th = [1 - (1 - b) ** 160 for b in xs]
    fig, ax = plt.subplots(figsize=(3.4, 2.75))
    ax.plot(xs, th, "-", color=BLUE, alpha=0.45, lw=1.0, label=r"theory $p_f$ (single)")
    ax.plot(xs, [t * t for t in th], "--", color=AQUA, alpha=0.7, lw=1.0, label=r"theory $p_f^2$ (dual)")
    ax.errorbar(bv, [k / n for k, n in b0], yerr=[[0] * 3, [pois_upper(k, n) - k / n for k, n in b0]],
                color=BLUE, marker="o", ms=4.5, ls="none", capsize=2, elinewidth=0.8,
                label="single channel, measured")
    meas = [(x, k / n, pois_upper(k, n) - k / n) for x, (k, n) in zip(bv, ft) if k > 0]
    ax.errorbar([m[0] for m in meas], [m[1] for m in meas], yerr=[[0] * len(meas), [m[2] for m in meas]],
                color=AQUA, marker="s", ms=4.5, ls="none", capsize=2, elinewidth=0.8,
                label="FTD-DroneCAN, measured")
    zero = [(x, pois_upper(0, n)) for x, (k, n) in zip(bv, ft) if k == 0]
    if zero:
        ax.plot([z[0] for z in zero], [z[1] for z in zero], marker="v", ms=6, ls="none",
                markerfacecolor="none", markeredgecolor=AQUA, markeredgewidth=1.1,
                label="FTD-DroneCAN, 0 lost:\n95% upper bound")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(5e-7, 2.2e-4); ax.set_ylim(1e-8, 6e-2)
    ax.set_xlabel("Bit error rate (i.i.d.)"); ax.set_ylabel("Transfer loss ratio")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=7.5,
              handlelength=1.6, columnspacing=0.8, handletextpad=0.4)
    fig.tight_layout()
    save(fig, "figA_ber_sweep")
    print("  Fig. 3 (lost, sent) per BER 1e-6/1e-5/1e-4: single", b0, " FTD-DroneCAN", ft)


# ------------------------------------------------------------------ Fig. 4
SNDMAP = {}
for ln in io.open(A.ini, encoding="utf-8"):
    m = re.match(r"\*\.snd\[(\d+)\]\.canId = (\d+)", ln.strip())
    if m:
        SNDMAP["snd[%s]" % m.group(1)] = int(m.group(2))
FLOWS = [(0, "F01"), (1, "F09"), (2, "F02"), (4, "F03"), (8, "F04"), (9, "F05"), (10, "F06")]
FNAME = {"F01": "ESC", "F09": "arming", "F02": "attitude", "F03": "IMU 2", "F04": "mag.", "F05": "baro.", "F06": "GNSS"}
CFGS = [("FullB_GE_B0_nodedup", "single channel", BLUE), ("FullB_GE_FTD_time", "time only", YELLOW),
        ("R2_Full_sF1", r"B2$''$", PURPLE), ("FullB_GE_FTD", "FTD-DroneCAN", AQUA)]
YMAX = 110


def stat(v):
    n = len(v); m = sum(v) / n
    return m, T30 * math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)) / math.sqrt(n)


def lost_of(d, cid):
    s = sum(x for (mod, k), x in d.items() if k == "sent" and SNDMAP.get(mod) == cid)
    return s - d.get(("rx", "f%d_uniq" % cid), 0.0)


def fig4():
    fig, ax = plt.subplots(figsize=(3.4, 2.5))
    w = 0.2
    for k, (cfg, lab, col) in enumerate(CFGS):
        ds = load(cfg + "-#*.sca")
        dm = [stat([d.get(("rx", "f%d_dMiss" % c), 0.0) for d in ds])[0] for c, _ in FLOWS]
        lo = [stat([lost_of(d, c) for d in ds])[0] for c, _ in FLOWS]
        tot = [stat([d.get(("rx", "f%d_dMiss" % c), 0.0) + lost_of(d, c) for d in ds]) for c, _ in FLOWS]
        xs = [i + (k - 1.5) * w for i in range(len(FLOWS))]
        ax.bar(xs, [min(v, YMAX) for v in dm], width=w * 0.92, color=col, label=lab)
        ax.bar(xs, lo, bottom=[min(v, YMAX) for v in dm], width=w * 0.92, color=INK,
               label="never delivered" if k == len(CFGS) - 1 else None)
        ax.errorbar(xs, [min(m, YMAX) for m, _ in tot], yerr=[c if m < YMAX else 0 for m, c in tot],
                    fmt="none", ecolor=SUB, lw=0.6, capsize=1.2)
        for x, (m, _) in zip(xs, tot):
            if m > YMAX:
                ax.annotate("%.0f" % m, xy=(x, YMAX), xytext=(0, 1.5), textcoords="offset points",
                            ha="center", fontsize=7.5, color=INK)
        print("  %-14s " % lab.replace("$''$", "''") + " ".join("%s %.1f+%.1f" % (n, a, b) for (_, n), a, b in zip(FLOWS, dm, lo)))
    ax.set_ylim(0, YMAX * 1.1)
    ax.set_xticks(range(len(FLOWS))); ax.set_xticklabels([n for _, n in FLOWS])
    ax.set_ylabel("Failures / min")
    ax.grid(axis="x", visible=False)
    h, l = ax.get_legend_handles_labels()
    order = [0, 3, 1, 4, 2]  # legend in bar order: row 1 single, time only, B2''; row 2 FTD-DroneCAN, never delivered
    ax.legend([h[i] for i in order], [l[i] for i in order], loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=7.5,
              handlelength=1.0, columnspacing=0.8, handletextpad=0.3)
    fig.tight_layout()
    save(fig, "figD_fullb_perflow")


fig3(); fig4()
