"""pytest suite: the compressor tree is checked in Python (fast, exhaustive for
small sizes) and the generated Verilog is simulated with Icarus Verilog."""
import itertools
import pathlib
import random
import shutil

import pytest

from addergen.__main__ import build, simulate
from addergen.bitheap import operand_heap, reduce_heap
from addergen.generate import AdderSpec


def eval_tree(n, w, schedule, x):
    """Evaluate the reduced bit heap in Python for operand bus value x."""
    val = {f"x[{i}]": (x >> i) & 1 for i in range(n * w)}
    levels, heap = reduce_heap(operand_heap(n, w), schedule)
    for lv in levels:
        for c in lv.counters:
            bits = [val[i] for i in c.ins]
            val[c.sum] = sum(bits) & 1
            val[c.carry] = 1 if sum(bits) >= 2 else 0
    return sum(val[b] << col for col, bits in enumerate(heap) for b in bits), levels, heap


@pytest.mark.parametrize("schedule", ["wallace", "dadda"])
@pytest.mark.parametrize("n,w", [(2, 1), (3, 1), (7, 1), (10, 1), (16, 1), (33, 1),
                                 (3, 4), (5, 8), (9, 3), (64, 1)])
def test_tree_matches_sum(schedule, n, w):
    rng = random.Random(n * 100 + w)
    xs = [0, (1 << (n * w)) - 1] + [rng.getrandbits(n * w) for _ in range(200)]
    for x in xs:
        got, _, heap = eval_tree(n, w, schedule, x)
        exp = sum((x >> (i * w)) & ((1 << w) - 1) for i in range(n))
        assert got == exp
        assert max((len(c) for c in heap), default=0) <= 2


def test_dadda_levels_follow_the_dadda_sequence():
    # 8 rows of 8 bits: heights 8 -> 6 -> 4 -> 3 -> 2, i.e. 4 levels.
    levels, _ = reduce_heap(operand_heap(8, 8), "dadda")
    assert len(levels) == 4


needs_icarus = pytest.mark.skipif(shutil.which("iverilog") is None, reason="iverilog not on PATH")

SIM_CASES = list(itertools.product(
    [(10, 1), (16, 1), (5, 8), (4, 16)],
    ["behavioral", "wallace", "dadda"],
    [(False, False), (False, True), (True, True)],
))


@needs_icarus
@pytest.mark.parametrize("nw,arch,regs", SIM_CASES)
def test_generated_verilog_simulates(tmp_path: pathlib.Path, nw, arch, regs):
    spec = AdderSpec(nw[0], nw[1], arch, pipeline=regs[0], out_reg=regs[1])
    files = build(spec, tmp_path, count=300, seed=3)
    assert simulate(files, spec, "icarus")
