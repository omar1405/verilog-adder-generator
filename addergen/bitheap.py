"""Bit-heap model and compressor-tree builder.

A multi-operand addition is a *bit heap*: column c holds every bit of weight
2^c. Full adders (3:2 counters) and half adders (2:2) reduce the heap level by
level until at most two bits remain per column; a final carry-propagate adder
(`+` in Verilog, so the synthesis tool picks the architecture) finishes the sum.

Two reduction schedules are provided:
  * wallace: compress as much as possible in every level: a full adder on
             every group of three bits and a half adder on a leftover pair.
  * dadda:   compress only as much as needed to reach the next Dadda height
             (2, 3, 4, 6, 9, 13, ...), counting the carries that arrive from
             the column to the right. Fewer half adders; on multiplier-shaped
             heaps it takes the same number of levels as Wallace.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Counter:
    kind: str                 # "fa" or "ha"
    col: int
    ins: list[str]
    sum: str
    carry: str


@dataclass
class Level:
    counters: list[Counter] = field(default_factory=list)
    heap: list[list[str]] = field(default_factory=list)   # heap after this level


def dadda_target(height: int) -> int:
    """Largest Dadda height d_j (2, 3, 4, 6, 9, 13, ...) below `height`."""
    d = 2
    while (d * 3) // 2 < height:
        d = (d * 3) // 2
    return d


def reduce_heap(heap: list[list[str]], schedule: str = "dadda", prefix: str = "n"):
    """Reduce a heap (list of columns, LSB first) to height <= 2.

    Returns (levels, final_heap). Signal names are generated as <prefix><k>.
    """
    heap = [list(c) for c in heap]
    levels: list[Level] = []
    uid = [0]

    def new(tag):
        uid[0] += 1
        return f"{prefix}{tag}{uid[0]}"

    while max((len(c) for c in heap), default=0) > 2:
        lv = Level()
        nxt: list[list[str]] = [[] for _ in range(len(heap) + 1)]
        target = dadda_target(max(len(c) for c in heap))
        carry_in = 0
        for c, col in enumerate(heap):
            bits = list(col)
            if schedule == "wallace":
                while len(bits) >= 3:
                    a, b, d = bits.pop(0), bits.pop(0), bits.pop(0)
                    s, co = new("s"), new("c")
                    lv.counters.append(Counter("fa", c, [a, b, d], s, co))
                    nxt[c].append(s)
                    nxt[c + 1].append(co)
                if len(bits) == 2:
                    a, b = bits.pop(0), bits.pop(0)
                    s, co = new("s"), new("c")
                    lv.counters.append(Counter("ha", c, [a, b], s, co))
                    nxt[c].append(s)
                    nxt[c + 1].append(co)
            else:   # dadda: reduce column height (incl. incoming carries) to target
                h = len(bits) + carry_in
                carry_in = 0
                while h > target and len(bits) >= 2:
                    if h - target >= 2 and len(bits) >= 3:
                        a, b, d = bits.pop(0), bits.pop(0), bits.pop(0)
                        s, co = new("s"), new("c")
                        lv.counters.append(Counter("fa", c, [a, b, d], s, co))
                        h -= 2
                    else:
                        a, b = bits.pop(0), bits.pop(0)
                        s, co = new("s"), new("c")
                        lv.counters.append(Counter("ha", c, [a, b], s, co))
                        h -= 1
                    nxt[c].append(s)
                    nxt[c + 1].append(co)
                    carry_in += 1
            nxt[c].extend(bits)
        while nxt and not nxt[-1]:
            nxt.pop()
        heap = nxt
        lv.heap = [list(c) for c in heap]
        levels.append(lv)
    return levels, heap


def operand_heap(n_ops: int, width: int, name: str = "x") -> list[list[str]]:
    """Heap of n_ops unsigned operands of `width` bits, named name[i][b]."""
    return [[f"{name}[{i * width + b}]" for i in range(n_ops)] for b in range(width)]
