# verilog-adder-generator: tests, an example design, figures and PPA report.
# Needs python3 with pytest and matplotlib, and iverilog/vvp to simulate.
# On Windows use: make PY=python

PY ?= python3

.PHONY: all test example heap ppa-variants ppa-report clean
all: test

test:            ## pytest: tree arithmetic, Dadda heights, generated Verilog in Icarus
	$(PY) -m pytest -q tests

example:         ## generate and simulate a pipelined 8 x 8-bit Dadda adder
	$(PY) -m addergen -n 8 -w 8 -a dadda --pipeline --out-reg --sim

heap:            ## docs/img/heap_8x8.png and the counter table
	$(PY) scripts/plot_heap.py

ppa-variants:    ## regenerate and simulate ppa/generated/*.v
	$(PY) scripts/gen_ppa_variants.py --sim

ppa-report:      ## README table and docs/img/ppa.png from ppa/results/*.csv
	$(PY) scripts/ppa_report.py

clean:
	rm -rf build
