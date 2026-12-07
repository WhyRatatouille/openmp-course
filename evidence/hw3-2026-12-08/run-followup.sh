set -eu
run=$(cat /mnt/d/openmp/hw3-run-path.txt)
cp /mnt/d/openmp/student-repo-preliminary/hw3/tools/repeat_noisy.py "$run/hw3/tools/"
cp /mnt/d/openmp/student-repo-preliminary/hw3/tools/check_external.py "$run/hw3/tools/"
cp /mnt/d/openmp/student-repo-preliminary/hw3/Makefile "$run/hw3/Makefile"
cd "$run/hw3"
python3 tools/repeat_noisy.py > ../evidence/hw3-2026-12-08/repeats.log 2>&1
python3 tools/check_external.py > ../evidence/hw3-2026-12-08/native-audit.log 2>&1
make diagnostics > ../evidence/hw3-2026-12-08/diagnostics.log 2>&1
make plots > ../evidence/hw3-2026-12-08/plots-final.log 2>&1
echo FOLLOWUP_COMPLETE
