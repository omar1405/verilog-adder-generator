"""Command line: generate an adder, its vectors and testbench, and optionally
simulate it.

    python -m addergen --operands 10 --width 1 --arch dadda --sim
    python -m addergen -n 8 -w 8 --arch wallace --pipeline --out-reg --sim --simulator questa
"""
from __future__ import annotations

import argparse
import pathlib
import shutil
import subprocess
import sys

from .generate import (AdderSpec, generate_adder, generate_testbench,
                       generate_vectors, write_vectors)


def build(spec: AdderSpec, outdir: pathlib.Path, count: int, seed: int) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    rtl = outdir / f"{spec.module}.v"
    vec = outdir / f"{spec.module}.vec"
    tb = outdir / f"tb_{spec.module}.v"
    rtl.write_text(generate_adder(spec), newline="\n")
    write_vectors(str(vec), spec, generate_vectors(spec, count, seed))
    tb.write_text(generate_testbench(spec, vec.as_posix(), count), newline="\n")
    return {"rtl": rtl, "tb": tb, "vec": vec}


def simulate(files: dict, spec: AdderSpec, simulator: str = "icarus") -> bool:
    out = files["rtl"].parent
    top = f"tb_{spec.module}"
    if simulator == "icarus":
        vvp = out / f"{top}.vvp"
        subprocess.run(["iverilog", "-g2005", "-o", str(vvp), str(files["rtl"]), str(files["tb"])], check=True)
        log = subprocess.run(["vvp", "-n", str(vvp)], capture_output=True, text=True).stdout
    elif simulator in ("questa", "modelsim"):
        lib = out / "work"
        if lib.exists():
            shutil.rmtree(lib)
        subprocess.run(["vlib", str(lib)], check=True)
        subprocess.run(["vlog", "-work", str(lib), str(files["rtl"]), str(files["tb"])], check=True)
        log = subprocess.run(["vsim", "-c", "-lib", str(lib), top, "-do", "run -all; quit -f"],
                             capture_output=True, text=True).stdout
    else:
        raise ValueError(simulator)
    (out / f"{top}.log").write_text(log)
    result = [l.strip() for l in log.splitlines() if "PASS" in l or "FAIL" in l or "MISMATCH" in l]
    print(f"[{spec.module}] " + (result[-1] if result else "no result"))
    return any(l.lstrip("# ").startswith("PASS") for l in result)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="addergen", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-n", "--operands", type=int, default=10, help="number of operands (default 10)")
    ap.add_argument("-w", "--width", type=int, default=1, help="bits per operand (1 = popcount)")
    ap.add_argument("-a", "--arch", choices=["behavioral", "wallace", "dadda"], default="dadda")
    ap.add_argument("--pipeline", action="store_true", help="register after every compression level")
    ap.add_argument("--out-reg", action="store_true", help="register the output")
    ap.add_argument("--name", default="", help="module name (default derived from the options)")
    ap.add_argument("-o", "--outdir", default="build", help="output directory (default build/)")
    ap.add_argument("--vectors", type=int, default=1000, help="random test vectors (default 1000)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--sim", action="store_true", help="run the testbench after generating")
    ap.add_argument("--simulator", choices=["icarus", "questa", "modelsim"], default="icarus")
    a = ap.parse_args(argv)
    if a.operands < 1 or a.width < 1:
        ap.error("operands and width must be >= 1")
    spec = AdderSpec(a.operands, a.width, a.arch, a.pipeline, a.out_reg, a.name)
    files = build(spec, pathlib.Path(a.outdir), a.vectors, a.seed)
    print(f"generated {files['rtl']} ({spec.describe()})")
    if a.sim:
        return 0 if simulate(files, spec, a.simulator) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
