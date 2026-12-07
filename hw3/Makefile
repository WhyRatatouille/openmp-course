# HW3: variant 7; both p-1 and p logical processors.
THREADS ?= 1,2,4,6,8,14,19,20
include ../common.mk
V ?= 7
STEPS ?= 50
SMALL_STEPS ?= 5000
OVERHEAD_REPS ?= 2000
BENCH_ARGS = --threads $(THREADS) --repeat $(REPEAT) --warmup 1 --shuffle --env OMP_DYNAMIC=FALSE
BASE_ENV = --env OMP_PROC_BIND=FALSE --env OMP_PLACES=cores

all: build/heat$(EXE) build/stream$(EXE)

test: build/heat$(EXE)
	@set -e; for v in $(V) 9 12 17; do for t in $(TEST_THREADS); do \
	  for st in 1 2 51; do \
	    OMP_DYNAMIC=FALSE OMP_NUM_THREADS=$$t ./build/heat$(EXE) $$v test 33 $$st > build/test.log 2>&1 \
	      || { cat build/test.log; exit 1; }; \
	  done; echo "OK V=$$v p=$$t: A/B bitwise, external tolerance, convergence"; \
	done; done

tsan: build/heat_tsan$(EXE)
	@OMP_DYNAMIC=FALSE; export OMP_DYNAMIC; $(call run_tsan,./build/heat_tsan$(EXE) $(V) test 33 51)
	@OMP_DYNAMIC=FALSE; export OMP_DYNAMIC; $(call run_tsan,./build/heat_tsan$(EXE) 12 test 33 50)

build/stability$(EXE): tools/stability.c src/heat.c | build
	$(CC) $(CFLAGS) $(OMPFLAGS) $< -o $@ $(OMPLIBS) $(LDLIBS)
build/overhead$(EXE): tools/overhead.c | build
	$(CC) $(CFLAGS) $(OMPFLAGS) $< -o $@ $(OMPLIBS) $(LDLIBS)
build/affinity$(EXE): tools/affinity.c | build
	$(CC) $(CFLAGS) $(OMPFLAGS) $< -o $@ $(OMPLIBS) $(LDLIBS)
build/paired$(EXE): tools/paired.c src/heat.c | build
	$(CC) $(CFLAGS) $(OMPFLAGS) $< -o $@ $(OMPLIBS) $(LDLIBS)

verify: test build/stability$(EXE)
	@mkdir -p results
	OMP_DYNAMIC=FALSE OMP_NUM_THREADS=1 ./build/heat$(EXE) $(V) conv 32 > results/convergence.log
	@cat results/convergence.log
	OMP_DYNAMIC=FALSE OMP_NUM_THREADS=1 ./build/stability$(EXE) > results/stability.log
	@cat results/stability.log

check-forecast:
	$(PYTHON) tools/require_forecast.py

bench: check-forecast verify bench-stream bench-strong bench-weak bench-small bench-bind
bench-stream: check-forecast verify all
	@mkdir -p results
	$(PYTHON) ../tools/bench.py --cmd "./build/stream$(EXE)" $(BENCH_ARGS) $(BASE_ENV) --out results/stream.csv
bench-strong: check-forecast verify all
	@mkdir -p results
	$(PYTHON) ../tools/bench.py --cmd "./build/heat$(EXE) $(V) {method} strong $(STEPS)" --set method=seq,A,B,external $(BENCH_ARGS) $(BASE_ENV) --out results/strong.csv
bench-weak: check-forecast verify all
	@mkdir -p results
	$(PYTHON) ../tools/bench.py --cmd "./build/heat$(EXE) $(V) {method} weak $(STEPS)" --set method=A,B $(BENCH_ARGS) $(BASE_ENV) --out results/weak.csv
bench-small: check-forecast verify all
	@mkdir -p results
	$(PYTHON) ../tools/bench.py --cmd "./build/heat$(EXE) $(V) {method} 128 $(SMALL_STEPS)" --set method=A,B,external $(BENCH_ARGS) $(BASE_ENV) --out results/small.csv
bench-bind: check-forecast verify all
	@mkdir -p results
	$(PYTHON) ../tools/bench.py --cmd "./build/heat$(EXE) $(V) B strong $(STEPS)" $(BENCH_ARGS) --env OMP_PROC_BIND="false;close;spread" --env OMP_PLACES=cores --out results/bind.csv

# Native seminar output retains timings for each OpenMP construct.
diagnostics: check-forecast verify build/overhead$(EXE) build/affinity$(EXE)
	@mkdir -p results
	@set -e; for t in $$(echo $(THREADS) | tr ',' ' '); do \
	  for rep in 1 2 3 4 5; do \
	    OMP_DYNAMIC=FALSE OMP_PROC_BIND=FALSE OMP_NUM_THREADS=$$t ./build/overhead$(EXE) $(OVERHEAD_REPS) > results/overhead-p$$t-r$$rep.log; \
	  done; \
	  for bind in false close spread; do \
	    OMP_DYNAMIC=FALSE OMP_NUM_THREADS=$$t OMP_PLACES=cores OMP_PROC_BIND=$$bind ./build/affinity$(EXE) > results/affinity-p$$t-$$bind.log; \
	  done; \
	done

plots:
	$(PYTHON) tools/analyze.py --variant $(V) --steps $(STEPS) --small-steps $(SMALL_STEPS)
audit-original: check-forecast
	$(PYTHON) tools/check_external.py
control-small: check-forecast build/paired$(EXE)
	@mkdir -p results
	@set -e; for t in $$(echo $(THREADS) | tr ',' ' '); do \
	  OMP_DYNAMIC=FALSE OMP_PROC_BIND=FALSE OMP_PLACES=cores OMP_NUM_THREADS=$$t ./build/paired$(EXE) > results/paired-small-p$$t.csv; \
	done
clean: clean-common
.NOTPARALLEL: bench bench-stream bench-strong bench-weak bench-small bench-bind verify diagnostics
.PHONY: all test tsan verify check-forecast bench bench-stream bench-strong bench-weak bench-small bench-bind diagnostics plots audit-original control-small clean
