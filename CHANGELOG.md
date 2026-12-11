# Changelog

## 2.0.0 (2026)

- Renamed the repository from `Parameterized-n-bit-adder` to
  `verilog-adder-generator`.
- Rewritten as the `addergen` Python package with a command line
  (`python -m addergen`) and a Python API.
- Any number of operands of any width (width 1 is a population count).
- Wallace and Dadda compressor trees, or a behavioral `+` chain.
- Optional pipeline registers per level and an output register; the testbench
  follows the latency.
- Icarus Verilog support in addition to Questa and ModelSim.
- pytest suite, CI, a bit-heap figure, and Vivado, Quartus and Design Compiler
  PPA scripts for 17 variants.

## 1.0.0 (2022)

- First version, written during an internship: interactive Python scripts that
  generate a population counter, test data and a ModelSim testbench, driven by a
  Makefile.
