#!/usr/bin/env python3
"""Draw the bit-heap reduction of one adder as dot diagrams, and print a
table of counter and level counts for Wallace and Dadda trees.

    python scripts/plot_heap.py [-n 8] [-w 8] [--out docs/img/heap_8x8.png]
"""
from __future__ import annotations

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from addergen.bitheap import operand_heap, reduce_heap  # noqa: E402

INPUT, SUM, CARRY = "#9ca3af", "#257de0", "#f47230"
INK, INK2 = "#191919", "#666666"


def kind(bit: str) -> str:
    if bit.startswith("x["):
        return INPUT
    return SUM if bit.startswith("ns") else CARRY


def stats(n, w, schedule):
    levels, _ = reduce_heap(operand_heap(n, w), schedule)
    fa = sum(c.kind == "fa" for lv in levels for c in lv.counters)
    ha = sum(c.kind == "ha" for lv in levels for c in lv.counters)
    return len(levels), fa, ha


def draw(ax, n, w, schedule):
    heap0 = operand_heap(n, w)
    levels, _ = reduce_heap(heap0, schedule)
    stages = [("operands", heap0)] + [
        (f"level {i + 1}: {sum(c.kind == 'fa' for c in lv.counters)} FA, "
         f"{sum(c.kind == 'ha' for c in lv.counters)} HA", lv.heap)
        for i, lv in enumerate(levels)]
    ncols = max(len(h) for _, h in stages)
    y0 = 0.0
    for title, heap in stages:
        height = max(len(c) for c in heap)
        ax.text(-0.6, y0 + 0.2, title, fontsize=9, color=INK2, ha="left", va="bottom")
        for c, col in enumerate(heap):
            x = ncols - 1 - c                      # MSB on the left
            for r, bit in enumerate(col):
                ax.scatter(x, y0 - 0.6 - r * 0.55, s=46, color=kind(bit), edgecolors="white",
                           linewidths=1.5, zorder=3)
        y0 -= 0.6 + height * 0.55 + 0.5
    ax.set_xlim(-0.8, ncols - 0.2)
    ax.set_ylim(y0 + 0.2, 0.9)
    ax.axis("off")
    ax.set_title(f"{schedule.capitalize()} tree", loc="left", fontsize=12, color=INK)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=8, help="operands")
    ap.add_argument("-w", type=int, default=8, help="bits per operand")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    print("| Operands x bits | Wallace levels | Wallace FA / HA | Dadda levels | Dadda FA / HA |")
    print("|---|--:|--:|--:|--:|")
    for n, w in ((10, 1), (16, 1), (64, 1), (256, 1), (8, 8), (16, 16), (32, 32)):
        lw, fw, hw = stats(n, w, "wallace")
        ld, fd, hd = stats(n, w, "dadda")
        print(f"| {n} x {w} | {lw} | {fw} / {hw} | {ld} | {fd} / {hd} |")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(1, 2, figsize=(12, 7.5))
    for ax, sch in zip(axes, ("wallace", "dadda")):
        draw(ax, a.n, a.w, sch)
    handles = [Line2D([], [], marker="o", linestyle="", markersize=8, color=c, label=l)
               for c, l in ((INPUT, "operand bit"), (SUM, "full/half-adder sum"),
                            (CARRY, "carry (moves one column left)"))]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=9, labelcolor=INK2)
    fig.suptitle(f"Reducing {a.n} operands of {a.w} bits to two rows (then one carry-propagate adder)",
                 fontsize=11, color=INK2, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.04, 1, 0.97))
    out = pathlib.Path(a.out or ROOT / "docs" / "img" / f"heap_{a.n}x{a.w}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
