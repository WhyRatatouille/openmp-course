set -eu
cd /home/dimin/openmp/hw2-experiment-lT9NMu6j
cp /mnt/d/openmp/student-repo-preliminary/hw2/tools/audit_precision.c hw2/tools/
cd hw2
ulimit -s 1048576
export OMP_STACKSIZE=512M OMP_DYNAMIC=FALSE OMP_PROC_BIND=FALSE
make info > ../evidence/hw2-2026-12-08/build-info.log
gcc -O2 -std=c11 -Wall -Wextra -Werror -fopenmp tools/audit_precision.c src/review_adapter.c -o build/audit_precision -lm
printf 'variant,threads,n,float_vs_double_ref,float_vs_quantized_ref,double_adapter_error,tolerance\n' > results/review_precision.csv
for v in 9 10; do for p in 1 14; do
 OMP_NUM_THREADS=$p ./build/audit_precision $v 20000 >> results/review_precision.csv
done; done
clang -g -O1 -std=c11 -fsanitize=thread -fopenmp tools/audit_precision.c src/review_adapter.c -o build/audit_precision_tsan -lm
for v in 9 10; do
 OMP_NUM_THREADS=4 TSAN_OPTIONS='ignore_noninstrumented_modules=1 halt_on_error=1 exitcode=66 history_size=4' OMP_TOOL_LIBRARIES=/usr/lib/llvm-18/lib/libarcher.so ./build/audit_precision_tsan $v 20000 >> ../evidence/hw2-2026-12-08/native-float-tsan.log 2>&1
done
OMP_NUM_THREADS=14 ./build/cic 7 test 5000000 > ../evidence/hw2-2026-12-08/test-full-size.log
OMP_NUM_THREADS=14 ./build/cic 10 test 500000 >> ../evidence/hw2-2026-12-08/test-full-size.log
for target in bench-methods bench-sigma bench-merge bench-review bench-hunt2; do
 echo START_$target
 make "$target" > "../evidence/hw2-2026-12-08/$target.log" 2>&1
 echo COMPLETE_$target
done
python3 - <<'PY'
import re,math,pathlib
text=pathlib.Path('../evidence/hw2-2026-12-08/calibration.log').read_text()
t=float(re.search(r'^TIME (\S+)',text,re.M).group(1))
n=min(200000000,max(20000000,math.ceil(0.65/t)*5000000))
pathlib.Path('../evidence/hw2-2026-12-08/long-n.txt').write_text(str(n))
print('LONG_N',n,'initial seq time',t)
PY
n=$(cat ../evidence/hw2-2026-12-08/long-n.txt)
python3 ../tools/bench.py --cmd './build/cic 7 {method} {n}' --threads 1,14 --set method=seq,atomic,private,reduction --set n="$n" --repeat 5 --warmup 1 --shuffle --out results/methods_long.csv > ../evidence/hw2-2026-12-08/bench-long.log 2>&1
make plots > ../evidence/hw2-2026-12-08/plots.log 2>&1
echo ALL_BENCHMARKS_COMPLETE