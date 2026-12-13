# Verilog adder generator

[![ci](https://github.com/omar1405/verilog-adder-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/omar1405/verilog-adder-generator/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

A Python tool that writes multi-operand adders and population counters in
Verilog, as Wallace or Dadda compressor trees, together with random test vectors
and a self-checking testbench. One command generates, simulates and checks a
design.

```bash
python -m addergen --operands 8 --width 8 --arch dadda --pipeline --out-reg --sim
```

```
generated build/add_8x8_dadda_p.v (multi-operand adder: 8 operands x 8 bit -> 11 bit, arch=dadda, pipeline=1, out_reg=1)
[add_8x8_dadda_p] PASS: 1002 vectors, latency 5
```

![Wallace and Dadda reduction of 8 operands of 8 bits](docs/img/heap_8x8.png)

## Features

- Any number of operands of any width. A width of 1 gives a population count
  (the number of 1 bits in a vector).
- Three architectures: `behavioral` (a `+` chain, left to the synthesis tool),
  `wallace`, and `dadda`.
- Optional pipeline registers after every compression level, and an optional
  output register. The testbench knows the latency and checks every cycle.
- Plain Verilog-2005 output with readable net names and a comment per level.
- Simulates with Icarus Verilog, or with Questa or ModelSim.
- 57 pytest cases, and post-route PPA of 17 variants on AMD UltraScale+,
  Altera Agilex 3 and ASAP7.

## How it works

A multi-operand addition is a *bit heap*: column *c* holds every input bit of
weight 2^*c*. The generator reduces the heap level by level with full adders (3
bits in, a sum and a carry out) and half adders (2 bits in), until each column
has at most two bits. A final `+` adds the last two rows, so the synthesis tool
picks the carry-propagate adder for the target (carry chains on FPGAs, a fast
adder on ASICs).

The two schedules differ in how much they compress per level:

- **Wallace** compresses as much as it can in every level: a full adder on every
  group of three bits and a half adder on any pair left over.
- **Dadda** compresses only as much as it needs to reach the next height in the
  sequence 2, 3, 4, 6, 9, 13, ..., counting the carries that arrive from the
  column to the right. It uses fewer half adders.

`python scripts/plot_heap.py` draws the figure above and prints this table:

| Operands × bits | Wallace levels | Wallace FA / HA | Dadda levels | Dadda FA / HA |
|---|--:|--:|--:|--:|
| 10 × 1 | 2 | 5 / 0 | 5 | 4 / 4 |
| 16 × 1 | 4 | 10 / 4 | 6 | 9 / 5 |
| 64 × 1 | 7 | 55 / 9 | 10 | 53 / 11 |
| 256 × 1 | 10 | 245 / 13 | 13 | 241 / 18 |
| 8 × 8 | 4 | 46 / 10 | 4 | 44 / 4 |
| 16 × 16 | 6 | 220 / 37 | 6 | 218 / 8 |
| 32 × 32 | 8 | 955 / 73 | 8 | 952 / 11 |

For wide operands both trees have the same depth, and Dadda saves most of the
half adders. For population counts, all bits start in one column and the carries
leave it, so Wallace's greedy schedule needs fewer levels. Dadda's fixed heights
assume a heap where every column also receives carries. With pipelining, the
number of levels is the latency, so `wallace` is the better choice for a
pipelined population count.

## Using the generator

```
python -m addergen [-n OPERANDS] [-w WIDTH] [-a {behavioral,wallace,dadda}]
                   [--pipeline] [--out-reg] [--name NAME] [-o OUTDIR]
                   [--vectors N] [--seed S] [--sim] [--simulator {icarus,questa,modelsim}]
```

| Option | Default | Description |
|---|---|---|
| `-n`, `--operands` | 10 | Number of operands. |
| `-w`, `--width` | 1 | Bits per operand. 1 is a population count. |
| `-a`, `--arch` | `dadda` | `behavioral`, `wallace` or `dadda`. |
| `--pipeline` | off | Register after every compression level. |
| `--out-reg` | off | Register the output. |
| `--name` | from the options | Module name, for example `add_8x8_dadda_p`. |
| `-o`, `--outdir` | `build/` | Output folder. |
| `--vectors` | 1000 | Number of random test vectors. |
| `--seed` | 1 | Seed for the vectors. |
| `--sim` | off | Run the testbench after generating. |
| `--simulator` | `icarus` | `icarus`, `questa` or `modelsim`. |

The tool writes three files to the output folder:

| File | Content |
|---|---|
| `<module>.v` | The adder. Inputs `x[N*W-1:0]` (operand *i* is `x[i*W +: W]`), output `sum`, and `clk` when registered. |
| `<module>.vec` | Random vectors, plus all-zeros and all-ones. |
| `tb_<module>.v` | Testbench that reads the vectors and compares `sum` after the latency. Prints `PASS` or the mismatches. |

You can also call the generator from Python:

```python
from addergen import AdderSpec, generate_adder

spec = AdderSpec(operands=16, width=1, arch="wallace", pipeline=True, out_reg=True)
open(f"{spec.module}.v", "w").write(generate_adder(spec))
```

## Results

Post-route FPGA and post-synthesis ASIC results for the 17 variants in
[`ppa/configs.txt`](ppa/configs.txt), produced by the scripts in [`ppa/`](ppa/) on
the CMC Microsystems VCAD cloud. Every variant has a registered output, so the
tools time the whole tree. `_p` variants also register every level.
`python scripts/gen_ppa_variants.py --sim` regenerates and simulates them.

![PPA summary](docs/img/ppa.png)

<!-- PPA-TABLE:BEGIN -->
| Config | Parameters | Vivado LUT | Vivado FF | Vivado Fmax (MHz) | Agilex 3 ALM | Agilex 3 FF | Agilex 3 Fmax (MHz) | ASAP7 area (µm²) | ASAP7 Fmax (MHz) | ASAP7 power (µW) |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| `add_16x1_behavioral_r` | (defaults) | 20 | 5 | 775 | 25 | 5 | 307 | 4.7 | 3,125 | 26.8 |
| `add_16x1_wallace_r` | (defaults) | 19 | 5 | 773 | 24 | 5 | 270 | 5.8 | 2,813 | 30.1 |
| `add_16x1_dadda_r` | (defaults) | 18 | 5 | 775 | 27 | 5 | 304 | 6.5 | 2,004 | 36.5 |
| `add_64x1_behavioral_r` | (defaults) | 78 | 7 | 550 | 97 | 7 | 277 | 15.8 | 2,031 | 96.3 |
| `add_64x1_wallace_r` | (defaults) | 76 | 7 | 586 | 97 | 15 | 213 | 23.8 | 2,001 | 140.3 |
| `add_64x1_dadda_r` | (defaults) | 82 | 7 | 507 | 100 | 7 | 267 | 31.5 | 2,001 | 180.2 |
| `add_256x1_behavioral_r` | (defaults) | 318 | 9 | 395 | 393 | 13 | 185 | 89.7 | 1,860 | 529.2 |
| `add_256x1_wallace_r` | (defaults) | 347 | 9 | 414 | 366 | 25 | 193 | 102.3 | 2,000 | 558.2 |
| `add_256x1_dadda_r` | (defaults) | 389 | 9 | 379 | 370 | 23 | 207 | 132.4 | 1,510 | 825.8 |
| `add_8x8_behavioral_r` | (defaults) | 38 | 11 | 505 | 74 | 11 | 294 | 16.3 | 2,016 | 101.2 |
| `add_8x8_wallace_r` | (defaults) | 59 | 11 | 575 | 91 | 31 | 229 | 22.9 | 2,024 | 119.4 |
| `add_8x8_dadda_r` | (defaults) | 60 | 11 | 725 | 83 | 11 | 273 | 24.9 | 2,007 | 126.6 |
| `add_16x16_behavioral_r` | (defaults) | 144 | 20 | 367 | 277 | 20 | 207 | 71.0 | 2,013 | 453.1 |
| `add_16x16_wallace_r` | (defaults) | 273 | 20 | 472 | 360 | 57 | 182 | 104.3 | 2,004 | 557.1 |
| `add_16x16_dadda_r` | (defaults) | 262 | 20 | 470 | 345 | 20 | 205 | 104.1 | 2,003 | 558.3 |
| `add_256x1_wallace_p` | (defaults) | 267 (6 as RAM) | 529 | 775 | 393 | 551 | 324 | 239.1 | 5,402 | 2,028.6 |
| `add_16x16_wallace_p` | (defaults) | 276 (3 as RAM) | 563 | 775 | 404 | 574 | 317 | 249.9 | 2,003 | 2,083.4 |

- **Vivado**: Vivado 2025.2, part `xczu7ev-ffvc1156-2-e`, out-of-context, placed and routed. Fmax is the lowest of three limits: the worst logic path, 1 / (clock period − WNS); the minimum clock period of the cells used, from the pulse-width checks of the timing report; and the 775 MHz limit of the clock buffer (DS925, speed grade -2), which an out-of-context run does not contain.
- **Agilex 3**: Quartus Pro 26.1.0 Build 110, part `A3CU135BB23CE6S`, all ports except the clock as virtual pins, restricted Fmax from the timing analyzer.
- **ASAP7**: Design Compiler `compile_ultra`, ASAP7 7.5T RVT TT 0.7V 25C predictive 7 nm library. Synthesis only (no placement or wires), so the Fmax is optimistic. Power uses the tool's default switching activity, so treat it as a relative figure.
- n/a means the run is missing or failed. Raw reports stay on the VM; the CSV files are in [`ppa/results/`](ppa/results/).
<!-- PPA-TABLE:END -->

## Verification

`make test` runs 57 pytest cases:

- The reduced heap adds up to the right value for both schedules, for ten
  sizes from 2 × 1 to 64 × 1 and 5 × 8, with all-zero, all-one and random inputs.
- The Dadda schedule follows the Dadda height sequence (8 × 8 takes 4 levels).
- Generated Verilog for 10 × 1, 16 × 1, 5 × 8 and 4 × 16 simulates in Icarus
  Verilog and passes its own testbench, for all three architectures, with no
  registers, an output register, and full pipelining. A corrupted vector makes the
  testbench fail, so the check does catch errors.

## Getting started

You need Python 3.10 or later with `pytest` and `matplotlib`, and
[Icarus Verilog](https://github.com/steveicarus/iverilog) 12 to simulate.

```bash
git clone https://github.com/omar1405/verilog-adder-generator.git
cd verilog-adder-generator
pip install pytest matplotlib
make test
python -m addergen -n 64 -w 1 -a wallace --pipeline --out-reg --sim
```

## Repository layout

```
addergen/   the generator: bit heap, Verilog writer, command line
tests/      pytest suite
scripts/    heap diagram, PPA variants, PPA report
ppa/        Vivado, Quartus and Design Compiler scripts, generated variants, results
docs/img/   figures used in this README
```

## History

I wrote the first version during a 2022 internship, as a set of interactive
Python scripts that wrote a population counter, its test data and a ModelSim
testbench, driven by a Makefile. It was published as `Parameterized-n-bit-adder`
and is still in this repository under the tag
[`v1.0-2022`](https://github.com/omar1405/verilog-adder-generator/tree/v1.0-2022).

The 2026 version is a Python package with a command line, any operand width,
Wallace and Dadda trees, pipelining, and Icarus Verilog support. See
[CHANGELOG.md](CHANGELOG.md).

## References

- C. S. Wallace, "A suggestion for a fast multiplier", *IEEE Transactions on
  Electronic Computers*, 1964.
- L. Dadda, "Some schemes for parallel multipliers", *Alta Frequenza*, 1965.

## License

MIT. See [LICENSE](LICENSE).

---

Omar Elsayed · [omarelsayed1.com](https://omarelsayed1.com)
