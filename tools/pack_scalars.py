"""Pack the OMNeT++ scalar files (.sca) of a campaign into per-family tar.xz archives.

Vector files (.vec/.vci) are not packed: the analysis reads only scalars and the
vectors are regenerable from the committed configurations.

usage: python tools/pack_scalars.py --src <dir with .sca files> --out results_rev2
Archives are written as <out>/scalars_<family>.tar.xz; the members are the bare
.sca file names. A SHA256SUMS file is written next to them.
"""
import argparse, hashlib, lzma, os, re, sys, tarfile

FAMILIES = [  # (archive suffix, regex on the configuration name)
    ("deadline", r"^D4_"),
    ("grid", r"^GEP2_"),
    ("receivers", r"^R2_"),
    ("base", r".*"),
]


def family(name):
    for suf, rx in FAMILIES:
        if re.match(rx, name):
            return suf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    files = sorted(f for f in os.listdir(a.src) if f.endswith(".sca"))
    groups = {}
    for f in files:
        groups.setdefault(family(f), []).append(f)
    os.makedirs(a.out, exist_ok=True)
    sums = []
    for suf, _ in FAMILIES:
        fs = groups.get(suf, [])
        if not fs:
            continue
        path = os.path.join(a.out, "scalars_%s.tar.xz" % suf)
        with tarfile.open(path, "w:xz", preset=9 | lzma.PRESET_EXTREME) as t:
            for f in fs:
                ti = t.gettarinfo(os.path.join(a.src, f), arcname=f)
                ti.uid = ti.gid = 0; ti.uname = ti.gname = ""; ti.mtime = 0
                with open(os.path.join(a.src, f), "rb") as fh:
                    t.addfile(ti, fh)
        h = hashlib.sha256(open(path, "rb").read()).hexdigest()
        sums.append("%s  %s" % (h, os.path.basename(path)))
        print("%-28s %5d files  %6.1f MB  %s" % (os.path.basename(path), len(fs), os.path.getsize(path) / 1e6, h[:16]))
    open(os.path.join(a.out, "SHA256SUMS"), "w", newline="\n").write("\n".join(sums) + "\n")
    print("total files", len(files))


if __name__ == "__main__":
    main()
