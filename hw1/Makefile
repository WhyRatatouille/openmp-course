# ДЗ1. Цели: all, test, tsan, bench, plots, clean
# Компилятор, флаги OpenMP и правила сборки - в ../common.mk (шаблон репозитория курса).
# В репозитории студента common.mk лежит уровнем выше; в материалах курса - в templates/.
THREADS ?= 1,2,4,6,8,14,20,40
COMMON_MK := $(firstword $(wildcard ../common.mk ../../../templates/student-repo/common.mk))
include $(COMMON_MK)

# Ваш вариант (номер в журнале):
V      ?= 7
# Сетка newton для замеров:
NX     ?= 4000
# Выбрано по экспериментам расписаний и порций:
BEST   ?= dynamic,16
# По умолчанию максимум исследуемого ряда, включая переподписку.
TMAX   ?= $(lastword $(subst $(comma), ,$(THREADS)))
SCHEDS ?= static;static,1;static,16;dynamic,1;dynamic,16;dynamic,256;guided
# THREADS (список потоков для замеров) и REPEAT задаются в common.mk; переопределите:
#   make bench THREADS=1,2,4,6,8,12,16
MAXT    = $(TMAX)
comma  := ,

PROGS := newton particles

all: $(foreach p,$(PROGS),build/$(p)$(EXE))

build/particles$(EXE): src/particles.c src/review_adapter.c src/review_adapter.h src/thread_stats.h review/external.c | build
	$(CC) $(CFLAGS) $(OMPFLAGS) src/particles.c src/review_adapter.c -o $@ $(OMPLIBS) $(LDLIBS)

build/particles_tsan$(EXE): src/particles.c src/review_adapter.c src/review_adapter.h src/thread_stats.h review/external.c | build
	$(TSAN_CC) $(TSAN_CFLAGS) $(TSAN_OMPFLAGS) src/particles.c src/review_adapter.c -o $@ $(TSAN_OMPLIBS) $(LDLIBS)

review-test: build/particles$(EXE)
	@$(call check_result,./build/particles$(EXE) 7 check-external 8,0,1e-10)

review-tsan: build/particles_tsan$(EXE)
	@$(call run_tsan,./build/particles_tsan$(EXE) 7 check-external 6)


# Корректность: параллельные версии против последовательных на 1, 2, 4 потоках
# и при разных расписаниях. newton: число несовпавших точек = 0;
# particles: относительное расхождение энергии и сил <= 1e-10.
test: all review-test
	@for s in static static,3 dynamic,1 dynamic,7 guided; do \
	  echo "== OMP_SCHEDULE=$$s"; export OMP_SCHEDULE=$$s; \
	  $(call check_result,./build/newton$(EXE) $(V) 300 300 check,0,0); \
	  $(call check_result,./build/particles$(EXE) $(V) check-full 12,0,1e-10); \
	  $(call check_result,./build/particles$(EXE) $(V) check-tri 12,0,1e-10); \
	done

# Гонки: clang + ThreadSanitizer + Archer, уменьшенные размеры
tsan: build/newton_tsan$(EXE) build/particles_tsan$(EXE) review-tsan
	@$(call run_tsan,./build/newton_tsan$(EXE) $(V) 120 120 check)
	@$(call run_tsan,./build/particles_tsan$(EXE) $(V) check-full 7)
	@$(call run_tsan,./build/particles_tsan$(EXE) $(V) check-tri 7)

bench: bench-sched bench-chunk bench-scaling bench-particles

bench-sched: all
	@mkdir -p results
	# Эксперимент 1: расписания на максимальном числе потоков
	$(PYTHON) ../tools/bench.py --cmd "./build/newton$(EXE) $(V) {nx} {nx} par" --threads $(MAXT) \
	    --set nx=$(NX) --env OMP_SCHEDULE="$(SCHEDS)" --repeat $(REPEAT) --shuffle --out results/newton_sched.csv

bench-chunk: all
	@mkdir -p results
	# Эксперимент 2: размер порции для dynamic
	$(PYTHON) ../tools/bench.py --cmd "./build/newton$(EXE) $(V) {nx} {nx} par" --threads $(MAXT) \
	    --set nx=$(NX) --env OMP_SCHEDULE="dynamic,1;dynamic,4;dynamic,16;dynamic,64;dynamic,256;dynamic,1024" \
	    --repeat $(REPEAT) --shuffle --out results/newton_chunk.csv

bench-scaling: all
	@mkdir -p results
	# Эксперимент 3: масштабирование static и лучшего расписания
	$(PYTHON) ../tools/bench.py --cmd "./build/newton$(EXE) $(V) {nx} {nx} par" --threads $(THREADS) \
	    --set nx=$(NX) --env OMP_SCHEDULE="static;$(BEST)" --repeat $(REPEAT) --shuffle --out results/newton_scaling.csv

bench-particles: all
	@mkdir -p results
	# Эксперимент 4: частицы, full против tri
	$(PYTHON) ../tools/bench.py --cmd "./build/particles$(EXE) $(V) {mode}" --threads $(THREADS) \
	    --set mode=full,tri --env OMP_SCHEDULE="static;dynamic,16;guided" --repeat $(REPEAT) --shuffle --out results/particles.csv

plots:
	@mkdir -p plots
	$(PYTHON) ../tools/plot.py results/newton_sched.csv --kind time --x OMP_SCHEDULE -o plots/newton_sched.png
	$(PYTHON) ../tools/plot.py results/newton_chunk.csv --kind time --x OMP_SCHEDULE -o plots/newton_chunk.png
	$(PYTHON) ../tools/plot.py results/newton_scaling.csv --kind speedup --group OMP_SCHEDULE -o plots/newton_speedup.png
	$(PYTHON) ../tools/plot.py results/newton_scaling.csv --kind efficiency --group OMP_SCHEDULE -o plots/newton_eff.png
	$(PYTHON) ../tools/plot.py results/particles.csv --kind time --group mode --group OMP_SCHEDULE --logy -o plots/particles_time.png
	$(PYTHON) ../tools/plot.py results/particles.csv --kind speedup --group mode --group OMP_SCHEDULE -o plots/particles_speedup.png

# Таблицы для REPORT.md
tables:
	@for f in newton_sched newton_chunk; do echo "### $$f"; $(PYTHON) ../tools/plot.py results/$$f.csv --kind time --x OMP_SCHEDULE --table; done
	@echo "### newton_scaling"; $(PYTHON) ../tools/plot.py results/newton_scaling.csv --kind speedup --group OMP_SCHEDULE --table
	@echo "### particles"; $(PYTHON) ../tools/plot.py results/particles.csv --kind time --group mode --group OMP_SCHEDULE --table

clean: clean-common
	rm -f basins.bmp

.PHONY: all test tsan bench bench-sched bench-chunk bench-scaling bench-particles review-test review-tsan review-bench plots tables clean

# Timings of the adapter include packing, allocation and the original force().
review-bench: all
	@mkdir -p results
	$(PYTHON) ../tools/bench.py --cmd "./build/particles$(EXE) $(V) {mode}" --threads $(TMAX) --set mode=full,tri,external --env OMP_SCHEDULE="static;dynamic,16;guided" --repeat $(REPEAT) --shuffle --out results/review.csv

# Performance experiments must not run simultaneously with make -j.
.NOTPARALLEL: bench

analysis-tools: build/row_profile$(EXE) build/merge_probe$(EXE)

build/row_profile$(EXE): tools/row_profile.c src/newton.c src/thread_stats.h | build
	$(CC) $(CFLAGS) $(OMPFLAGS) tools/row_profile.c -o $@ $(OMPLIBS) $(LDLIBS)

build/merge_probe$(EXE): tools/merge_probe.c | build
	$(CC) $(CFLAGS) $(OMPFLAGS) tools/merge_probe.c -o $@ $(OMPLIBS) $(LDLIBS)

.PHONY: analysis-tools
