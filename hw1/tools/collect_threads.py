#!/usr/bin/env python3
"""Collect per-thread diagnostics; run from hw1 after choosing the schedule."""
import argparse
import csv
import os
import re
import subprocess

ap = argparse.ArgumentParser()
ap.add_argument("--best", required=True)
ap.add_argument("--nx", type=int, default=4000)
ap.add_argument("--threads", type=int, default=40)
ap.add_argument("--repeat", type=int, default=5)
args = ap.parse_args()
thread_re = re.compile(r"^THREAD (\S+) (\d+) TIME (\S+) WORK (\d+)$", re.M)
region_re = re.compile(r"^REGION \S+ TIME (\S+) LOOP_MAX \S+ OVERHEAD_ESTIMATE (\S+)$", re.M)
for label, cases in [
    ("newton_threads", [("newton", s) for s in dict.fromkeys(["static", args.best])]),
    ("particle_threads", [(m, s) for m in ["full", "tri"] for s in ["static", "dynamic,16", "guided"]]),
]:
    with open("results/"+label+".csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["kernel", "schedule", "threads", "rep", "thread", "time", "work", "total_time", "region_time", "overhead_estimate"])
        for kernel, schedule in cases:
            env = dict(os.environ, OMP_NUM_THREADS=str(args.threads), OMP_SCHEDULE=schedule,
                       OMP_DYNAMIC="FALSE", OMP_PROC_BIND="FALSE")
            cmd = (["./build/newton", "7", str(args.nx), str(args.nx), "par"] if kernel == "newton"
                   else ["./build/particles", "7", kernel])
            subprocess.run(cmd, env=env, capture_output=True, check=True)
            for rep in range(1, args.repeat+1):
                out = subprocess.run(cmd, env=env, capture_output=True, text=True, check=True).stdout
                total = re.search(r"^TIME (\S+)$", out, re.M).group(1)
                region = region_re.search(out)
                threads = thread_re.findall(out)
                assert len(threads) == args.threads
                for _, tid, seconds, work in threads:
                    writer.writerow([kernel, schedule, args.threads, rep, tid, seconds, work, total,
                                     region.group(1), region.group(2)])
                f.flush()
                print(label, kernel, schedule, rep, flush=True)
