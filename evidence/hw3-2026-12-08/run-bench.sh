set -eu
run=$(cat /mnt/d/openmp/hw3-run-path.txt)
cd "$run"
make -C hw3 bench REPEAT=5 > evidence/hw3-2026-12-08/bench.log 2>&1
make -C hw3 plots > evidence/hw3-2026-12-08/plots.log 2>&1
echo BENCH_COMPLETE
