# HW2: CIC accumulation and race analysis. Variant 7, physical-core TMAX=14.
THREADS ?= 1,2,4,6,8,14,20,40
include ../common.mk
V ?= 7
TMAX ?= 14
NTEST ?= 200000
NBENCH ?= 5000000
AUDIT_N ?= 500000
HUNT := $(patsubst src/%.c,%,$(wildcard src/hunt*.c))
FIX := $(patsubst src/%.c,%,$(wildcard src/fix*.c))
BIGSTACK = ulimit -s 1048576 2>/dev/null || ulimit -s unlimited 2>/dev/null || true; export OMP_STACKSIZE=512M;

all: build/cic$(EXE) $(foreach h,$(HUNT) $(FIX),build/$(h)$(EXE))

build/cic$(EXE): src/cic.c src/review_adapter.c src/review_adapter.h review/external.c | build
	$(CC) $(CFLAGS) $(OMPFLAGS) src/cic.c src/review_adapter.c -o $@ $(OMPLIBS) $(LDLIBS)

build/cic_tsan$(EXE): src/cic.c src/review_adapter.c src/review_adapter.h review/external.c | build
	$(TSAN_CC) $(TSAN_CFLAGS) $(TSAN_OMPFLAGS) src/cic.c src/review_adapter.c -o $@ $(TSAN_OMPLIBS) $(LDLIBS)

test: all test-boundaries
	@$(BIGSTACK) set -e; for v in $(V) 2 9 10 12; do for t in 1 2 4; do \
	  OMP_DYNAMIC=FALSE OMP_NUM_THREADS=$$t ./build/cic$(EXE) $$v test $(NTEST) > build/test.log 2>&1 \
	    || { cat build/test.log; exit 1; }; echo "OK CIC V=$$v p=$$t"; \
	done; done
	@set -e; for f in $(FIX); do for n in 12 1003 20000; do for t in 1 2 4; do \
	  OMP_NUM_THREADS=$$t ./build/$$f$(EXE) $$n > build/fix-test.log 2>&1 \
	    || { echo "FAIL $$f N=$$n p=$$t"; cat build/fix-test.log; exit 1; }; \
	done; done; echo "OK $$f (self-checked)"; done
	@$(call check_result,./build/hunt8$(EXE) 1003,3.535533905932738,1e-8)

tsan: build/cic_tsan$(EXE) $(foreach f,$(FIX),build/$(f)_tsan$(EXE))
	@$(BIGSTACK) $(call run_tsan,./build/cic_tsan$(EXE) $(V) test 20000)
	@$(BIGSTACK) $(call run_tsan,./build/cic_tsan$(EXE) 10 test 20000)
	@$(foreach f,$(FIX),$(call run_tsan,./build/$(f)_tsan$(EXE) 1003) &&) true

# Deliberately faulty originals are excluded from make tsan and CI.
hunt-tsan: $(foreach h,$(HUNT),build/$(h)_tsan$(EXE))
	$(PYTHON) tools/hunt_matrix.py --archer "$(ARCHER_LIB)" --cc "$(TSAN_CC)" --cflags "$(TSAN_CFLAGS) $(TSAN_OMPFLAGS)" --ldflags "$(TSAN_OMPLIBS) $(LDLIBS)"

check-forecast:
	$(PYTHON) tools/require_forecast.py

bench: check-forecast bench-methods bench-sigma bench-merge bench-review bench-hunt2
bench-methods: check-forecast all
	@mkdir -p results
	$(BIGSTACK) $(PYTHON) ../tools/bench.py --cmd "./build/cic$(EXE) $(V) {method} {n}" --threads $(THREADS) --set method=seq,critical,atomic,private,reduction --set n=$(NBENCH) --repeat $(REPEAT) --warmup 1 --shuffle --out results/methods.csv
bench-sigma: check-forecast all
	@mkdir -p results
	$(BIGSTACK) $(PYTHON) ../tools/bench.py --cmd "./build/cic$(EXE) $(V) {method} {n} {sigma}" --threads $(TMAX) --set method=atomic,private,reduction --set n=$(NBENCH) --set sigma=0,0.1,0.01,0.001 --repeat $(REPEAT) --warmup 1 --shuffle --out results/sigma.csv
bench-merge: check-forecast all
	$(BIGSTACK) $(PYTHON) tools/collect_merge.py --variant $(V) --repeat $(REPEAT)
# custom is the required external TWO-dimensional kernel. All competitors use V=9/10.
bench-review: check-forecast all
	@mkdir -p results
	$(BIGSTACK) $(PYTHON) ../tools/bench.py --cmd "./build/cic$(EXE) {v} {method} {n}" --threads 1,$(TMAX) --set v=9,10 --set method=seq,atomic,private,reduction,custom --set n=$(AUDIT_N) --repeat $(REPEAT) --warmup 1 --shuffle --out results/review.csv

bench-hunt2: check-forecast all
	@mkdir -p results
	$(PYTHON) ../tools/bench.py --cmd "./build/{impl}$(EXE) {n}" --threads 1,2,4,8 --set impl=hunt2,fix2 --set n=1000000 --repeat $(REPEAT) --warmup 1 --shuffle --out results/hunt2_perf.csv

plots:
	@mkdir -p plots
	$(PYTHON) ../tools/plot.py results/methods.csv --kind time --group method --logy -o plots/methods_time.png
	$(PYTHON) ../tools/plot.py results/methods.csv --kind speedup --group method -o plots/methods_speedup.png
	$(PYTHON) ../tools/plot.py results/sigma.csv --kind time --x sigma --group method --no-ideal -o plots/sigma_time.png
	$(PYTHON) tools/analyze.py
clean: clean-common
.NOTPARALLEL: bench bench-methods bench-sigma bench-merge bench-review bench-hunt2
.PHONY: all test tsan hunt-tsan check-forecast bench bench-methods bench-sigma bench-merge bench-review bench-hunt2 plots clean

build/check_boundaries$(EXE): tools/check_boundaries.c src/cic.c src/review_adapter.c src/review_adapter.h review/external.c | build
	$(CC) $(CFLAGS) $(OMPFLAGS) tools/check_boundaries.c src/review_adapter.c -o $@ $(OMPLIBS) $(LDLIBS)

test-boundaries: build/check_boundaries$(EXE)
	@for t in 1 2 4; do OMP_DYNAMIC=FALSE OMP_NUM_THREADS=$$t ./build/check_boundaries$(EXE) || exit 1; done
.PHONY: test-boundaries
