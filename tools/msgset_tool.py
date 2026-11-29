# -*- coding: utf-8 -*-
"""
msgset_tool v0.4 - common tool for the reference message-set CSV

Changes from v0.3 (20260720_1202):
  1) --bitrate is a parameter. v0.3 hard-coded 1 Mb/s. In the 500 kb/s profile (E6-P3)
     C_m doubles and the Eq. (2) margin halves, so this is needed for the generalization claim.
  2) --eps (clock/timestamp uncertainty). When receiver-side time comparison is imperfect the
     window must be widened by +/-eps, so W' = W + 2*eps is applied.
  3) --extra-hp N: inject one unexpected high-priority flow at the top priority
     (period N ms, 1 frame).
  4) New robust command - on an n_err x eps x extra-hp x bitrate grid, recompute the
     margin p/2W of every flow and mark the points that violate Eq. (2) (E7).
  5) geninit --prefix / --load generate arbitrary load levels and configuration names (E6).
  6) The window command also writes a CSV (machine-readable).

Usage:
  python tools/msgset_tool.py robust  --csv <csv> --out <dir>
  python tools/msgset_tool.py geninit --csv <csv> --bitrate 500000 \
         --prefix P3 --level L1 --out simulation/generated
"""
import argparse, csv, sys, io, math
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

FRAME_BITS = 160          # frozen message-set convention: classic 8B frame = 160 bit (conservative approximation)


class Timing:
    """Bundle of bitrate-dependent time constants (replaces the v0.3 globals)"""
    def __init__(self, bitrate):
        self.bitrate = float(bitrate)
        self.tau = 1.0 / self.bitrate
        self.frame_s = FRAME_BITS * self.tau


def load(csv_path):
    rows = []
    with io.open(csv_path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            r["rate_hz"] = float(r["rate_hz"] or 0)
            r["frames_classic"] = int(r["frames_classic"] or 0)
            r["busload_bps_classic"] = float(r["busload_bps_classic"] or 0)
            r["priority"] = int(r["priority"] or 0)
            try:
                r["deadline_ms"] = float(r["deadline_ms"])
            except (TypeError, ValueError):
                r["deadline_ms"] = -1
            rows.append(r)
    return rows


def in_profile(row, profile):
    p = row["profile"].strip().upper()
    return p == "AB" or p == profile.upper()


def periodic(row):
    return row["rate_hz"] > 0 and row["flow_id"] not in ("F14", "F15")


def calc_load(rows, profile):
    """Nominal load [bps] - absolute amount, independent of bitrate"""
    total = 0.0
    for r in rows:
        if not in_profile(r, profile):
            continue
        if periodic(r):
            total += r["rate_hz"] * r["frames_classic"] * FRAME_BITS
        elif r["flow_id"] == "F13":
            total += r["busload_bps_classic"]
    return total


def compute_windows(flows, n_err, errbits, T, eps=0.0, extra_hp_ms=0.0):
    """Eqs. (19)(20): W_m = R_m - r_m  (r_m = C_m, best case without contention)

    eps        : clock/timestamp uncertainty [s]. Acts on both sides, so W += 2*eps.
    extra_hp_ms: if >0, add one 1-frame flow with period extra_hp_ms [ms] at the top priority
                 and include it in the high-priority interference of every flow.
    Returns {flow_id: (W[s], R[s])}
    """
    E = n_err * (errbits * T.tau + T.frame_s)
    per_frame = getattr(T, "per_frame", False)
    hp_extra = []
    if extra_hp_ms > 0:
        hp_extra = [{"priority": -1, "rate_hz": 1000.0 / extra_hp_ms, "frames_classic": 1}]
    out = {}
    for f in flows:
        C = f["frames_classic"] * T.frame_s
        P = 1.0 / f["rate_hz"]
        hp = [x for x in flows if x["priority"] < f["priority"]] + hp_extra
        # v0.5 (2026-09-26): with --per-frame, re-arbitration is applied to every frame of a
        # multi-frame transfer. On CAN a higher-priority frame can slip in between frames, so
        # treating the transfer as a non-preemptive block makes R optimistic. Standard form:
        #   w = B + E + (f-1) C_frame + sum ceil((w+tau)/p_h) C_h,   R = w + C_frame,   W = R - C
        extra = (f["frames_classic"] - 1) * T.frame_s if per_frame else 0.0
        w = T.frame_s + E + extra
        for _ in range(10000):
            w_new = T.frame_s + E + extra + sum(
                math.ceil((w + T.tau) * x["rate_hz"]) * x["frames_classic"] * T.frame_s for x in hp)
            if abs(w_new - w) < 1e-12:
                break
            w = w_new
            if w > 10 * P:
                break
        if per_frame:
            R = w + T.frame_s
            out[f["flow_id"]] = (R - C + 2.0 * eps, R)
        else:
            out[f["flow_id"]] = (w + 2.0 * eps, w + C)
    return out


# --------------------------------------------------------------------------- validate
def cmd_validate(args):
    rows = load(args.csv)
    T = Timing(args.bitrate)
    T.per_frame = getattr(args, 'per_frame', False)
    ok = True
    for prof in ("A", "B"):
        tot = 0.0
        print(f"\n=== Profile {prof} ===")
        for r in rows:
            if not in_profile(r, prof):
                continue
            if periodic(r):
                bps = r["rate_hz"] * r["frames_classic"] * FRAME_BITS
                if abs(bps - r["busload_bps_classic"]) > 0.5:
                    print(f"  {r['flow_id']}: MISMATCH! computed {bps:.0f} vs CSV {r['busload_bps_classic']:.0f}")
                    ok = False
                tot += bps
            elif r["flow_id"] == "F13":
                tot += r["busload_bps_classic"]
        print(f"  Total {tot:,.0f} bps = {tot/T.bitrate*100:.2f}% @ {T.bitrate/1e3:.0f} kb/s")
    print("Validation:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


# --------------------------------------------------------------------------- window
def cmd_window(args):
    rows = load(args.csv)
    T = Timing(args.bitrate)
    T.per_frame = getattr(args, 'per_frame', False)
    flows = [r for r in rows if in_profile(r, args.profile) and periodic(r)]
    wins = compute_windows(flows, args.nerr, args.errbits, T, args.eps / 1e6, args.extra_hp)
    print(f"# W_m = R_m - r_m,  Eq. (2): p_m > 2W_m")
    print(f"# bitrate={T.bitrate/1e3:.0f}kb/s  n_err={args.nerr}  eps={args.eps}us  extra_hp={args.extra_hp}ms")
    print(f"{'ID':6s} {'P(ms)':>9s} {'C(us)':>8s} {'R(us)':>9s} {'W(us)':>9s} {'p/2W':>8s} {'(2)':>6s}")
    bad = 0
    out_rows = []
    for f in sorted(flows, key=lambda x: x["priority"]):
        W, R = wins[f["flow_id"]]
        P = 1.0 / f["rate_hz"]
        margin = P / (2 * W) if W > 0 else float("inf")
        ok = P > 2 * W
        if not ok:
            bad += 1
        print(f"{f['flow_id']:6s} {P*1e3:>9.2f} {f['frames_classic']*T.frame_s*1e6:>8.0f} "
              f"{R*1e6:>9.0f} {W*1e6:>9.0f} {margin:>8.2f} {'PASS' if ok else 'FAIL':>6s}")
        out_rows.append({"flow_id": f["flow_id"], "period_ms": round(P * 1e3, 3),
                         "C_us": round(f["frames_classic"] * T.frame_s * 1e6, 1),
                         "R_us": round(R * 1e6, 1), "W_us": round(W * 1e6, 1),
                         "margin": round(margin, 3), "cond2": "PASS" if ok else "FAIL"})
    print(f"Eq. (2) violated by {bad} flow(s)")
    if args.out:
        p = Path(args.out); p.parent.mkdir(parents=True, exist_ok=True)
        with io.open(p, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=list(out_rows[0].keys()))
            w.writeheader(); w.writerows(out_rows)
        print(f"Saved: {p}")
    return 0


# --------------------------------------------------------------------------- robust (E7)
def cmd_robust(args):
    """Grid of violations of the W_m synthesis assumptions

    Pushes the four directions in which the assumptions can break, individually and combined,
    and exposes the point where Eq. (2) starts to be violated. The point is not to hide the
    violation points - they are exactly why the transfer-ID augmentation is needed.
    """
    rows = load(args.csv)
    flows = [r for r in rows if in_profile(r, args.profile) and periodic(r)]
    grid = []
    for bitrate in [1_000_000, 500_000]:
        for nerr in [1, 2, 3]:
            for eps_us in [0, 10, 50]:
                for hp_ms in [0, 5]:
                    grid.append((bitrate, nerr, eps_us, hp_ms))
    out_rows = []
    print(f"{'bitrate':>9s} {'n_err':>5s} {'eps':>5s} {'hp':>4s} | {'viol':>4s} {'min_margin':>9s} {'worst_flow':>10s}")
    print("-" * 68)
    for bitrate, nerr, eps_us, hp_ms in grid:
        T = Timing(bitrate)
        T.per_frame = getattr(args, 'per_frame', False)
        wins = compute_windows(flows, nerr, args.errbits, T, eps_us / 1e6, hp_ms)
        worst_m, worst_f, bad = float("inf"), "", 0
        per_flow = {}
        for f in flows:
            W, _R = wins[f["flow_id"]]
            P = 1.0 / f["rate_hz"]
            m = P / (2 * W) if W > 0 else float("inf")
            per_flow[f["flow_id"]] = m
            if m < worst_m:
                worst_m, worst_f = m, f["flow_id"]
            if P <= 2 * W:
                bad += 1
        row = {"bitrate_kbps": bitrate // 1000, "n_err": nerr, "eps_us": eps_us,
               "extra_hp_ms": hp_ms, "violations": bad,
               "min_margin": round(worst_m, 3), "worst_flow": worst_f}
        row.update({f"m_{k}": round(v, 3) for k, v in per_flow.items()})
        out_rows.append(row)
        print(f"{bitrate//1000:>9d} {nerr:>5d} {eps_us:>5d} {hp_ms:>4d} | "
              f"{bad:>4d} {worst_m:>9.2f} {worst_f:>10s}")
    if args.out:
        p = Path(args.out); p.parent.mkdir(parents=True, exist_ok=True)
        with io.open(p, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=list(out_rows[0].keys()))
            w.writeheader(); w.writerows(out_rows)
        print(f"\nSaved: {p}  ({len(out_rows)} rows)")
    return 0


# --------------------------------------------------------------------------- geninit
def expand_senders(flows):
    out = []
    for f in sorted(flows, key=lambda x: x["priority"]):
        prod = f["producer"]
        n = 1
        if ";" in prod:
            n = len(prod.split(";"))
        elif "ALL" in prod.upper():
            n = 8
        for _k in range(n):
            out.append(dict(fid=f["flow_id"], canId=f["priority"], rate=f["rate_hz"] / n,
                            frames=f["frames_classic"],
                            dual=(f["redundancy_mode"].strip().upper() == "CH"),
                            deadlineS=(f["deadline_ms"] / 1e3 if f["deadline_ms"] > 0 else 0)))
    return out


def cmd_geninit(args):
    rows = load(args.csv)
    T = Timing(args.bitrate)
    T.per_frame = getattr(args, 'per_frame', False)
    flows = [r for r in rows if in_profile(r, args.profile) and periodic(r)]
    wins = compute_windows(flows, args.nerr, args.errbits, T, args.eps / 1e6, args.extra_hp)
    base = calc_load(rows, args.profile)
    targets = {"L1": None, "L2": 0.60, "L3": 0.85}
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    made = []
    for level, tgt in targets.items():
        if args.level != "ALL" and args.level != level:
            continue
        snd = expand_senders(flows)
        f13 = [r for r in rows if r["flow_id"] == "F13" and in_profile(r, args.profile)]
        if f13:
            snd.append(dict(fid="F13", canId=28, rate=f13[0]["busload_bps_classic"] / FRAME_BITS,
                            frames=1, dual=False, deadlineS=0))
        if tgt:
            pad = max(0.0, tgt * T.bitrate - base)
            if pad > 0:
                snd.append(dict(fid="F14", canId=31, rate=pad / FRAME_BITS,
                                frames=1, dual=False, deadlineS=0))
        cfg = f"{args.prefix}_{level}"
        buf = io.StringIO()
        buf.write(f"# generated by msgset_tool v0.4 - {Path(args.csv).name}, profile={args.profile}, "
                  f"n_err={args.nerr}, bitrate={T.bitrate:.0f}, eps={args.eps}us, extra_hp={args.extra_hp}ms\n")
        buf.write(f"[Config {cfg}]\n")
        buf.write(f'description = "{args.desc or ("Message set, all flows injected - " + cfg)}"\n')
        buf.write("network = FtdCanFullNetwork\n")
        buf.write(f"sim-time-limit = {args.simtime}\n")
        buf.write("cmdenv-express-mode = true\n")
        if T.bitrate != 1_000_000:
            buf.write(f"**.bitrate = {T.bitrate:.0f}\n")
        buf.write(f"*.numSenders = {len(snd)}\n")
        for i, s in enumerate(snd):
            W = wins[s["fid"]][0] if s["fid"] in wins else 0
            buf.write(f'# {s["fid"]} (canId {s["canId"]}, {s["rate"]:.3f} Hz x {s["frames"]}fr, '
                      f'{"CH" if s["dual"] else "single"})\n')
            buf.write(f"*.snd[{i}].sender = true\n")
            buf.write(f"*.snd[{i}].canId = {s['canId']}\n")
            buf.write(f"*.snd[{i}].period = {1.0/s['rate']:.9f}s\n")
            buf.write(f"*.snd[{i}].startTime = {0.001 + i*0.000213:.6f}s\n")
            if s["frames"] > 1:
                buf.write(f"*.snd[{i}].framesPerTransfer = {s['frames']}\n")
            if not s["dual"]:
                buf.write(f"*.snd[{i}].dualSend = false\n")
            if s["deadlineS"] > 0:
                buf.write(f"*.snd[{i}].deadline = {s['deadlineS']:.6f}s\n")
            buf.write(f"*.snd[{i}].dedupWindow = {W if s['dual'] else 0:.9f}s\n")
        fn = out / f"{args.prefix.lower()}_{level}.ini"
        fn.write_text(buf.getvalue(), encoding="utf-8")
        made.append(fn.name)
        load_pct = (base / T.bitrate * 100) if not tgt else tgt * 100
        print(f"Generated: {fn}  ({len(snd)} senders, load {load_pct:.1f}% @ {T.bitrate/1e3:.0f}kb/s)")
    return 0 if made else 1


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("validate", "window", "robust", "geninit"):
        p = sub.add_parser(name)
        p.add_argument("--csv", required=True)
        p.add_argument("--bitrate", type=float, default=1_000_000)
        p.add_argument("--profile", default="B")
        p.add_argument("--nerr", type=int, default=1)
        p.add_argument("--errbits", type=int, default=20)
        p.add_argument("--per-frame", action="store_true",
                       help="apply per-frame re-arbitration to multi-frame transfers (v0.5)")
        p.add_argument("--eps", type=float, default=0.0, help="clock uncertainty [us]")
        p.add_argument("--extra-hp", dest="extra_hp", type=float, default=0.0,
                       help="period of an unexpected top-priority flow [ms], 0=none")
        p.add_argument("--out", default="")
        if name == "geninit":
            p.add_argument("--level", default="ALL")
            p.add_argument("--prefix", default="FullB")
            p.add_argument("--desc", default="")
            p.add_argument("--simtime", default="60s")
    args = ap.parse_args()
    return {"validate": cmd_validate, "window": cmd_window,
            "robust": cmd_robust, "geninit": cmd_geninit}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
