#!/usr/bin/env python3
"""Regenerate ppa/generated/*.v and ppa/files.txt from the names in ppa/configs.txt.

Names follow the generator's own scheme, add_<N>x<W>_<arch>_<r|p>:
_r registers the output, _p also registers every compression level.
With --sim, every variant is simulated against random vectors first.
"""
import argparse
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from addergen.__main__ import build, simulate  # noqa: E402
from addergen.generate import AdderSpec  # noqa: E402

NAME = re.compile(r"add_(\d+)x(\d+)_(behavioral|wallace|dadda)_([rp])$")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", action="store_true")
    a = ap.parse_args()
    out = ROOT / "ppa" / "generated"
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for line in (ROOT / "ppa" / "configs.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        name = line.split()[1]
        m = NAME.match(name)
        if not m:
            sys.exit(f"cannot parse {name}")
        n, w, arch, kind = int(m[1]), int(m[2]), m[3], m[4]
        spec = AdderSpec(operands=n, width=w, arch=arch, pipeline=(kind == "p"), out_reg=True)
        assert spec.module == name, (spec.module, name)
        tmp = ROOT / "build" / "ppa_variants"
        files_ = build(spec, tmp, 500, 1)
        if a.sim and not simulate(files_, spec, "icarus"):
            sys.exit(f"{name}: simulation FAILED")
        shutil.copy2(tmp / f"{name}.v", out / f"{name}.v")
        files.append(f"ppa/generated/{name}.v")
        print(f"{name}: ok")
    (ROOT / "ppa" / "files.txt").write_text("\n".join(files) + "\n", newline="\n")


if __name__ == "__main__":
    main()
