"""Parallel OMNeT++ campaign runner.

Runs every (configuration, run number) pair of a job list against the compiled
simulation and writes the result files into --result-dir inside the simulation
directory (OMNeT++ `--result-dir`).

A job list is a JSON array of [configuration, number_of_runs]; number_of_runs is
the number of iteration-variable combinations times `repeat` for that
configuration, so run numbers 0 .. n-1 cover it completely.

  tools/jobs_rev2.json   the final campaign (results_rev2/, 8,901 runs)
  tools/jobs_rev1.json   the second campaign (results_rev1/, 3,148 runs;
                         produced by an earlier version of the simulator, see README)

usage:
  python tools/campaign_runner.py --sim simulation --jobs tools/jobs_rev2.json \
         --result-dir results_rev2 [--workers 24] [--only CFG1,CFG2] \
         [--exe out/clang-release/candemo.exe] [--opp <OMNeT++ install dir>]

--opp adds <opp>/bin and the bundled clang64 tool chain to PATH (Windows builds
need the OMNeT++ runtime DLLs); omit it when opp_run is already on PATH.
"""
import argparse, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sim", required=True, help="simulation directory (contains omnetpp.ini)")
    ap.add_argument("--jobs", required=True, help="JSON job list [[config, runs], ...]")
    ap.add_argument("--result-dir", required=True, help="result directory, relative to --sim")
    ap.add_argument("--exe", default=os.path.join("out", "clang-release", "candemo.exe"),
                    help="simulation executable, relative to --sim (default: %(default)s)")
    ap.add_argument("--opp", default=None, help="OMNeT++ install directory, prepended to PATH")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--only", default=None, help="comma-separated configuration names")
    a = ap.parse_args()

    sim = Path(a.sim).resolve()
    exe = (sim / a.exe).resolve()
    env = dict(os.environ)
    if a.opp:
        opp = Path(a.opp)
        env["PATH"] = os.pathsep.join([str(opp / "bin"), str(opp / "tools" / "win32.x86_64" / "clang64" / "bin"),
                                       env.get("PATH", "")])
    jobs = json.load(open(a.jobs, encoding="utf-8"))
    only = set(a.only.split(",")) if a.only else None
    todo = [(c, r) for c, n in jobs for r in range(n) if not only or c in only]

    def run(cfg, r):
        p = subprocess.run([str(exe), "-u", "Cmdenv", "-c", cfg, "-r", str(r), "--result-dir", a.result_dir],
                           cwd=sim, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return cfg, r, p.returncode, (p.stderr or "")[-300:]

    print("%d runs, %d workers" % (len(todo), a.workers), flush=True)
    t0, fail, done = time.time(), 0, 0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for fu in as_completed([ex.submit(run, c, r) for c, r in todo]):
            c, r, rc, err = fu.result()
            done += 1
            if rc:
                fail += 1
                print("  FAIL %s -r %d rc=%d  %s" % (c, r, rc, err.strip()), flush=True)
            if done % 100 == 0:
                print("  %d/%d  %.0fs" % (done, len(todo), time.time() - t0), flush=True)
    print("done: %d runs, %d failed, %.0fs" % (len(todo), fail, time.time() - t0))
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
