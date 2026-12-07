set -eu
run=$(mktemp -d /home/dimin/openmp/hw2-experiment-XXXXXXXX)
printf '%s' "$run" > /mnt/d/openmp/hw2-run-path.txt
git clone --quiet --no-hardlinks --branch main /mnt/d/openmp/student-repo-preliminary "$run"
cd "$run"
mkdir -p evidence/hw2-2026-12-08
date -Iseconds > evidence/hw2-2026-12-08/start-time.txt
git log -1 --format='%H %aI %s' > evidence/hw2-2026-12-08/prediction-commit.txt
cp hw2/REPORT.md evidence/hw2-2026-12-08/report-before.md
make -C hw2 clean > evidence/hw2-2026-12-08/clean.log 2>&1
make -C hw2 CC=gcc WERROR=-Werror all test > evidence/hw2-2026-12-08/test-gcc.log 2>&1
make -C hw2 clean >> evidence/hw2-2026-12-08/clean.log 2>&1
make -C hw2 CC=clang WERROR=-Werror all test > evidence/hw2-2026-12-08/test-clang.log 2>&1
make -C hw2 tsan > evidence/hw2-2026-12-08/tsan.log 2>&1
make -C hw2 hunt-tsan > evidence/hw2-2026-12-08/hunt-matrix.log 2>&1
make -C hw2 clean >> evidence/hw2-2026-12-08/clean.log 2>&1
make -C hw2 CC=gcc WERROR=-Werror all > evidence/hw2-2026-12-08/build-gcc.log 2>&1
cd hw2
ulimit -s 1048576
export OMP_STACKSIZE=512M OMP_DYNAMIC=FALSE OMP_PROC_BIND=FALSE
OMP_NUM_THREADS=1 ./build/cic 7 seq 5000000 > ../evidence/hw2-2026-12-08/calibration.log
echo CHECKS_AND_HUNT_COMPLETE