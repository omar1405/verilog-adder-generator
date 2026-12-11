"""verilog-adder-generator: multi-operand adders and population counters as
Verilog, with self-checking testbenches."""
from .bitheap import reduce_heap, operand_heap
from .generate import AdderSpec, generate_adder, generate_testbench, generate_vectors

__all__ = ["AdderSpec", "generate_adder", "generate_testbench", "generate_vectors",
           "reduce_heap", "operand_heap"]
__version__ = "2.0.0"
