set -eu
run=$(mktemp -d /home/dimin/openmp/hw3-experiment-XXXXXXXX)
printf '%s' "$run" > /mnt/d/openmp/hw3-run-path.txt
git clone --quiet --no-hardlinks --branch main /mnt/d/openmp/student-repo-preliminary "$run"
cd "$run"
mkdir -p evidence/hw3-2026-12-08
date -Iseconds > evidence/hw3-2026-12-08/start-time.txt
git log -1 --format='%H %aI %s' > evidence/hw3-2026-12-08/prediction-commit.txt
cp hw3/REPORT.md evidence/hw3-2026-12-08/report-before.md
make -C hw3 CC=gcc WERROR=-Werror all verify > evidence/hw3-2026-12-08/test-gcc.log 2>&1
make -C hw3 clean > evidence/hw3-2026-12-08/clean.log 2>&1
make -C hw3 CC=clang-18 WERROR=-Werror all test > evidence/hw3-2026-12-08/test-clang.log 2>&1
make -C hw3 TSAN_CC=clang-18 tsan > evidence/hw3-2026-12-08/tsan.log 2>&1
make -C hw3 clean >> evidence/hw3-2026-12-08/clean.log 2>&1
make -C hw3 CC=gcc WERROR=-Werror all > evidence/hw3-2026-12-08/build-gcc.log 2>&1
make -C hw3 info > evidence/hw3-2026-12-08/build-info.log 2>&1
OMP_DYNAMIC=FALSE OMP_NUM_THREADS=14 ./hw3/build/heat 7 test 3072 50 > evidence/hw3-2026-12-08/test-full-size.log 2>&1
echo CHECKS_COMPLETE
