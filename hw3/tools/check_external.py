#!/usr/bin/env python3
"""TSan the preserved CSC application with PNG I/O stubbed, then its init fix."""
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "build/native-audit"
CODE = DEST / "c/solution"
COMMON = DEST / "common"
CODE.mkdir(parents=True, exist_ok=True)
COMMON.mkdir(parents=True, exist_ok=True)
# setup.c includes this header but never calls its functions; no PNG dependency
# is needed for initialization, evolve and swap. The original source is intact.
(COMMON / "pngwriter.h").write_text("/* No PNG calls in the tested setup.c. */\n")
mapping = {"external.c": "main.c", "external_core.c": "core.c",
           "external_utilities.c": "utilities.c", "external_setup.c": "setup.c",
           "heat.h": "heat.h"}
for source, target in mapping.items():
    shutil.copyfile(ROOT / "review" / source, CODE / target)
(CODE / "io_stubs.c").write_text('''#include "heat.h"
#include <stdlib.h>
void write_field(field *value, int iter) { (void)value; (void)iter; }
void read_field(field *a, field *b, char *name) {
    (void)a; (void)b; (void)name; abort();
}
''')
original = (CODE / "setup.c").read_text()
fixed = original.replace("    *nsteps = NSTEPS;",
                         "#pragma omp single\n    { *nsteps = NSTEPS; }")
fixed = fixed.replace("        *nsteps = atoi(argv[2]);",
                      "#pragma omp single\n        { *nsteps = atoi(argv[2]); }")
fixed = fixed.replace("        *nsteps = atoi(argv[3]);",
                      "#pragma omp single\n        { *nsteps = atoi(argv[3]); }")
(CODE / "setup_fixed.c").write_text(fixed)
logs = ROOT / "results/native-audit"
logs.mkdir(parents=True, exist_ok=True)
records = []
for kind in ("original", "fixed"):
    binary = DEST / (kind + "_tsan")
    setup = "setup.c" if kind == "original" else "setup_fixed.c"
    command = ["clang-18", "-g", "-O1", "-std=c11", "-fsanitize=thread", "-fopenmp",
               *[str(CODE / name) for name in ("main.c", "core.c", "utilities.c", setup, "io_stubs.c")],
               "-o", str(binary), "-lm"]
    subprocess.run(command, check=True)
    for threads in (2, 4):
        for rep in range(1, 6):
            env = dict(os.environ, OMP_NUM_THREADS=str(threads), OMP_DYNAMIC="FALSE",
                       OMP_TOOL_LIBRARIES="/usr/lib/llvm-18/lib/libarcher.so",
                       TSAN_OPTIONS="ignore_noninstrumented_modules=1 halt_on_error=1 exitcode=66 history_size=4")
            result = subprocess.run([str(binary), "32", "32", "50"], env=env,
                                    capture_output=True, text=True, timeout=60)
            text = result.stdout + result.stderr
            (logs / f"{kind}-p{threads}-r{rep}.log").write_text(text)
            race = "WARNING: ThreadSanitizer: data race" in text
            if kind == "original" and (result.returncode != 66 or not race):
                raise RuntimeError(f"Original audit did not confirm expected race: {result.returncode}")
            if kind == "fixed" and (result.returncode != 0 or race):
                raise RuntimeError(f"Fixed audit failed: {result.returncode}")
            records.append(dict(kind=kind, threads=threads, rep=rep,
                                returncode=result.returncode, race=race))
            print(kind, threads, rep, result.returncode, "race=" + str(race), flush=True)
(logs / "summary.json").write_text(json.dumps(records, indent=2) + "\n")
