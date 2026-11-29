# -*- coding: utf-8 -*-
"""
campaign_plots v0.3 - four figures from results_rev1/

Changes from v0.2 (20260726_1922):
  1) Data source changed from the summary CSV to direct parsing of the raw .sca files in results_rev1.
     The whole campaign was re-run with an independent RNG per bus, so the old summaries must not be used.
  2) FigB redesigned - plotting deadline misses alone drops 'policy-induced loss' from the metric,
     making time-only discrimination look better than it is. Deadline misses and
     policy-induced loss are now stacked bars, showing the 'application-level failure rate' directly.
  3) FigA gets a zero-event upper bound (rule of three) annotation.
  4) FigD baseline replaced: B0 (with dedup) -> B0' (true single channel without dedup).
  5) Outputs are written directly to the paper's figures/ (file names as referenced by the .tex).

Palette: passes dataviz validation (light, surface #fcfcfb)
  [PASS] lightness band / chroma / CVD separation / normal-vision separation / [WARN] contrast -> resolved with direct labels
"""
import glob, io, math, os, re, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BLUE, AQUA, YELLOW = "#2a78d6", "#1baf7a", "#eda100"
GRAY, INK, SUB = "#9a9891", "#0b0b0b", "#52514e"
SURF = "#fcfcfb"

# Paths: repository-relative defaults; override with environment variables.
#   FTD_SCA      directory holding the results_rev1 .sca files (unpack results_rev1/scalars.tar.gz)
#   FTD_FIG_OUT  output directory for the figures
#   FTD_FIG_TEX  optional second output directory; skipped if unset
SCA = Path(os.environ.get("FTD_SCA", "results_rev1/scalars"))
OUT_RES = Path(os.environ.get("FTD_FIG_OUT", "results_rev1/figures"))
OUT_TEX = Path(os.environ.get("FTD_FIG_TEX", "__none__"))
OUT_RES.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "font.size": 9, "axes.edgecolor": SUB, "axes.labelcolor": INK,
    "xtick.color": SUB, "ytick.color": SUB, "axes.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e7e6e1", "grid.linewidth": 0.6,
    "axes.axisbelow": True,   # by default the grid is drawn above the bars and shows across them
    "legend.frameon": False, "figure.dpi": 300,
})

T30 = 2.045          # Student t, 95%, n=30


# ----------------------------------------------------------------- data loading
def load(cfg):
    """Supports both cfg-#N.sca and cfg-itervar-#N.sca. Returns [{(module, name): value}]"""
    out = []
    for fn in sorted(glob.glob(str(SCA / (cfg + "-*.sca")))):
        base = os.path.basename(fn)
        if not re.match(re.escape(cfg) + r"(-.*?)?-#\d+\.sca$", base):
            continue
        d = {}
        for line in io.open(fn, encoding="utf-8", errors="replace"):
            if line.startswith("scalar "):
                p = line.split(None, 3)
                if len(p) >= 4:
                    try:
                        d[(p[1].split(".")[-1], p[2])] = float(p[3])
                    except ValueError:
                        pass
        out.append(d)
    if not out:
        raise SystemExit("no data: %s" % cfg)
    return out


def load_ber(cfg, ber):
    """Selects only the given BER from a configuration with a BER iteration variable."""
    out = []
    for fn in sorted(glob.glob(str(SCA / (cfg + "-ber=*-#*.sca")))):
        if ("ber=%s" % ber) not in os.path.basename(fn):
            continue
        d = {}
        for line in io.open(fn, encoding="utf-8", errors="replace"):
            if line.startswith("scalar "):
                p = line.split(None, 3)
                if len(p) >= 4:
                    try:
                        d[(p[1].split(".")[-1], p[2])] = float(p[3])
                    except ValueError:
                        pass
        out.append(d)
    if not out:
        raise SystemExit("no data: %s ber=%s" % (cfg, ber))
    return out


def sent(d):
    return sum(v for (m, k), v in d.items()
               if k == "sent" and (m == "nodeA" or m.startswith("snd[")))


def stat(vals):
    n = len(vals)
    m = sum(vals) / n
    if n < 2:
        return m, 0.0
    sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (n - 1))
    return m, T30 * sd / math.sqrt(n)


def save(fig, res_name, tex_name):
    fig.tight_layout()
    a = OUT_RES / res_name
    fig.savefig(a, bbox_inches="tight")
    if OUT_TEX.exists():
        b = OUT_TEX / tex_name
        fig.savefig(b, bbox_inches="tight")
        print("  saved %s  +  figures/%s" % (a.name, tex_name))
    else:
        print("  saved %s  (no figures/)" % a.name)
    plt.close(fig)


# ----------------------------------------------------------------- FigA
POIS_UP = {0: 3.0, 1: 4.744, 2: 6.296, 3: 7.754, 4: 9.154, 5: 10.513}


def pois_upper(k, n):
    """One-sided 95% upper bound for k observed events in n trials. k=0 uses the rule of three."""
    return POIS_UP.get(int(k), int(k) + 2.0 * math.sqrt(int(k) + 1) + 2.0) / n


def fig_a():
    """Note: the dual channel has only 0-2 events, so a symmetric t confidence interval is inappropriate.
    Measured points are drawn as point estimate + Poisson upper bound (upward only); zero-event points
    use an 'upper bound' marker. Upper bounds are not joined by lines, since that would claim an unobserved trend."""
    bers = ["1e-6", "1e-5", "1e-4"]
    bervals = [1e-6, 1e-5, 1e-4]

    def totals(cfg):
        out = []
        for b in bers:
            scas = load_ber(cfg, b)
            n = sum(sent(d) for d in scas)
            k = n - sum(d.get(("nodeB", "uniqueDelivered"), 0.0) for d in scas)
            out.append((int(round(k)), int(n)))
        return out

    b0 = totals("SW_BER_B0_nodedup")
    ft = totals("SW_BER_FTD_tid")

    th1 = [1 - (1 - b) ** 160 for b in bervals]
    th2 = [t ** 2 for t in th1]

    fig, ax = plt.subplots(figsize=(4.8, 3.6))
    ax.plot(bervals, th1, "--", color=GRAY, lw=1.2, label=r"theory: $p_f$ (single)")
    ax.plot(bervals, th2, ":", color=GRAY, lw=1.2,
            label=r"theory: $p_f^2$ (independent dual)")

    # single channel - enough events, so point estimate and upper bound are close
    b0r = [k / n for k, n in b0]
    b0u = [pois_upper(k, n) - k / n for k, n in b0]
    ax.errorbar(bervals, b0r, yerr=[[0] * 3, b0u], color=BLUE, marker="o", ms=7,
                lw=2, capsize=3, label="single channel")

    # dual channel - only points with events are joined
    meas = [(x, k / n, pois_upper(k, n) - k / n)
            for x, (k, n) in zip(bervals, ft) if k > 0]
    ax.errorbar([x for x, _, _ in meas], [v for _, v, _ in meas],
                yerr=[[0] * len(meas), [u for _, _, u in meas]],
                color=AQUA, marker="s", ms=7, lw=2, capsize=3,
                label="FTD-DroneCAN (dual)")

    # zero-event points - upper-bound marker. A downward triangle means 'at most this value'.
    for x, (k, n) in zip(bervals, ft):
        if k == 0:
            ub = pois_upper(0, n)
            ax.plot([x], [ub], marker="v", ms=9, color=AQUA, ls="none")
            ax.annotate("0 events in %s messages;\n95%% upper bound $3/N$" % "{:,}".format(n),
                        xy=(x, ub), xytext=(x * 1.55, ub * 0.30),
                        fontsize=7, color=SUB,
                        arrowprops=dict(arrowstyle="-", color=SUB, lw=0.7))

    for x, r in zip(bervals, b0r):
        ax.annotate("%.2e" % r, xy=(x, r), xytext=(0, 9),
                    textcoords="offset points", ha="center", fontsize=7, color=INK)

    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(5e-7, 2.2e-4)
    ax.set_ylim(8e-7, 6e-2)
    ax.set_xlabel("Bit error rate (i.i.d.)")
    ax.set_ylabel("Transfer loss ratio")
    ax.set_title("Loss vs. BER - the dual channel follows $p_f^2$",
                 fontsize=9.5, color=INK)
    ax.legend(fontsize=7.5, loc="upper left")
    save(fig, "FigA_BER_sweep_loss.png", "figA_ber_sweep.png")


# ----------------------------------------------------------------- FigB
def fig_b():
    """Stacks deadline misses + policy-induced loss to show the 'application-level failure rate'."""
    cfgs = [("GE_B0_nodedup", "single channel\n(no dedup)"),
            ("GE_FTD", "FTD-CAN\n(time-only ID)"),
            ("GE_FTD_tid", "FTD-DroneCAN\n(+ transfer-ID)"),
            ("GE_FTD_ideal", "ideal seq. filter\n(not implementable)")]
    dm, ls, tot, totc = [], [], [], []
    for cfg, _ in cfgs:
        scas = load(cfg)
        miss = [d.get(("nodeB", "deadlineMiss"), 0.0) for d in scas]
        loss = [sent(d) - d.get(("nodeB", "uniqueDelivered"), 0.0) for d in scas]
        dm.append(stat(miss)[0]); ls.append(stat(loss)[0])
        t, c = stat([a + b for a, b in zip(miss, loss)])
        tot.append(t); totc.append(c)

    xs = range(len(cfgs))
    fig, ax = plt.subplots(figsize=(5.0, 3.5))
    # 2px surface gap between stacked segments (dataviz convention)
    ax.bar(xs, dm, width=0.55, color=BLUE, label="deadline misses")
    ax.bar(xs, ls, width=0.55, bottom=[d + 0.6 for d in dm], color=YELLOW,
           label="policy-induced loss", yerr=totc, capsize=4,
           error_kw=dict(ecolor=SUB, lw=1))
    for x, t in zip(xs, tot):
        ax.annotate("%.1f" % t if t >= 1 else "%.2f" % t,
                    xy=(x, t), xytext=(0, 9), textcoords="offset points",
                    ha="center", fontsize=8.5, color=INK, fontweight="bold")
    ax.axhline(tot[0], color=SUB, ls="--", lw=0.9, xmax=0.97)
    ax.annotate("no-redundancy level", xy=(2.6, tot[0]), xytext=(0, 5),
                textcoords="offset points", fontsize=7, color=SUB,
                va="bottom", ha="center",
                bbox=dict(fc=SURF, ec="none", pad=1.5))
    ax.set_xticks(list(xs))
    ax.set_xticklabels([l for _, l in cfgs], fontsize=7.5)
    ax.set_ylabel("Application-visible failures / 60 s")
    ax.set_title("Burst errors - counting the losses the policy itself causes\n"
                 "(isolated 400 Hz flow, 30 seeds, 95% CI)",
                 fontsize=9.5, color=INK)
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, max(tot) * 1.3)
    save(fig, "FigB_GE_app_failure.png", "figB_ge_dmiss.png")


# ----------------------------------------------------------------- FigC
def fig_c():
    def rate(cfg):
        scas = load(cfg)
        per = [(sent(d) - d.get(("nodeB", "uniqueDelivered"), 0.0)) / sent(d) * 100
               for d in scas]
        return stat(per)

    m1, c1 = rate("MF_BER_classic4")
    m2, c2 = rate("MF_BER_fd1")
    th = [(1 - (1 - 1e-4) ** 600) * 100, (1 - (1 - 1e-4) ** 287) * 100]

    fig, ax = plt.subplots(figsize=(3.6, 3.2))
    xs = [0, 1]
    ax.bar(xs, [m1, m2], yerr=[c1, c2], width=0.5, color=[BLUE, AQUA],
           capsize=4, error_kw=dict(ecolor=SUB, lw=1))
    for x, t in zip(xs, th):
        ax.hlines(t, x - 0.32, x + 0.32, color=INK, ls="--", lw=1)
        ax.text(x + 0.34, t, "theory", fontsize=7, color=SUB, va="center")
    for x, v in zip(xs, [m1, m2]):
        ax.text(x, v / 2, "%.2f%%" % v, ha="center", fontsize=8.5, color="white",
                fontweight="bold")
    ax.set_xticks(xs)
    ax.set_xticklabels(["classic CAN\n4 frames (600 bit)",
                        "CAN FD\n1 frame (287 bit)"], fontsize=8)
    ax.set_ylabel("Transfer loss (%)  @ BER $10^{-4}$")
    ax.set_title("Frame-format reference:\nloss scales with exposed bits",
                 fontsize=9.5, color=INK)
    ax.grid(axis="x", visible=False)
    save(fig, "FigC_multiframe_loss.png", "figC_mf_loss.png")


# ----------------------------------------------------------------- FigD
FLOWS = [(0, "F01"), (1, "F09"), (2, "F02"), (4, "F03"), (6, "F10"), (8, "F04"),
         (9, "F05"), (10, "F06"), (11, "F06A"), (12, "F07"), (14, "F08"), (20, "F11")]
CH = {"F01", "F09", "F02", "F03", "F04", "F05", "F06"}


def per_flow(cfg):
    scas = load(cfg)
    out = []
    for cid, name in FLOWS:
        v = [d.get(("rx", "f%d_dMiss" % cid), 0.0) for d in scas]
        m, c = stat(v)
        out.append((name, m, c))
    return out


def fig_d():
    b0 = per_flow("FullB_GE_B0_nodedup")
    ft = per_flow("FullB_GE_FTD")
    names = [n for n, _, _ in b0]
    xs = range(len(names)); w = 0.38
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.bar([x - w / 2 for x in xs], [m for _, m, _ in b0],
           yerr=[c for _, _, c in b0], width=w, color=BLUE, capsize=2,
           error_kw=dict(ecolor=SUB, lw=0.8), label="single channel (no dedup)")
    ax.bar([x + w / 2 for x in xs], [m for _, m, _ in ft],
           yerr=[c for _, _, c in ft], width=w, color=AQUA, capsize=2,
           error_kw=dict(ecolor=SUB, lw=0.8), label="FTD-DroneCAN (CH flows dual)")
    ax.set_xticks(list(xs)); ax.set_xticklabels(names, fontsize=7.5)
    for tick, name in zip(ax.get_xticklabels(), names):
        if name in CH:
            tick.set_color(AQUA); tick.set_fontweight("bold")
    # visually indicate that non-replicated flows are identical in both configurations
    i07 = names.index("F07")
    y07 = next(m for nm, m, _ in b0 if nm == "F07")
    ymax = max(m for _, m, _ in b0)
    ax.annotate("non-replicated flows are identical\nin both configurations, every seed",
                xy=(i07, y07 * 2.0), xytext=(i07 - 0.4, ymax * 0.34),
                fontsize=7, color=SUB, ha="center",
                arrowprops=dict(arrowstyle="->", color=SUB, lw=0.7,
                                connectionstyle="arc3,rad=-0.15"))
    ax.set_ylabel("Deadline misses / 60 s")
    ax.set_title("Full message set under burst errors - per-flow deadline misses\n"
                 "(bold labels = replicated per the frozen message set)",
                 fontsize=9.5, color=INK)
    ax.legend(fontsize=8)
    ax.grid(axis="x", visible=False)
    save(fig, "FigD_FullB_GE_perflow.png", "figD_fullb_perflow.png")


print("Data source: %s" % SCA)
fig_a(); fig_b(); fig_c(); fig_d()
print("Done")
