#!/usr/bin/env python3
"""Interleave three binding modes on p=14, preserving complete stdout logs."""
import csv
import json
import os
from pathlib import Path
import random
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
logs = ROOT / "results/bind-control"
logs.mkdir(exist_ok=True)
configurations = ["false", "close", "spread"]
rng = random.Random(7)
command = ["./build/heat", "7", "B", "strong", "50"]
with (ROOT / "results/bind_control.csv").open("w", newline="") as handle:
    writer = csv.writer(handle)
    writer.writerow(["threads", "OMP_PROC_BIND", "rep", "time", "result"])
    for rep in range(0, 6):
        order = configurations.copy()
        rng.shuffle(order)
        for binding in order:
            env = dict(os.environ, OMP_NUM_THREADS="14", OMP_DYNAMIC="FALSE",
                       OMP_PROC_BIND=binding, OMP_PLACES="cores")
            result = subprocess.run(command, cwd=ROOT, env=env, text=True,
                                    capture_output=True, timeout=120, check=True)
            (logs / f"{binding}-r{rep}.log").write_text(result.stdout + result.stderr)
            time = re.search(r"^TIME (\S+)$", result.stdout, re.M)[1]
            error = re.search(r"^RESULT (\S+)$", result.stdout, re.M)[1]
            if rep:
                writer.writerow([14, binding, rep, time, error])
                handle.flush()
            print(rep, binding, time, flush=True)
(logs / "method.json").write_text(json.dumps(dict(command=command, threads=14,
    repeats=5, warmup=1, shuffle_seed=7, interleave="binding modes within each rep",
    OMP_PLACES="cores", OMP_DYNAMIC="FALSE"), indent=2) + "\n")
