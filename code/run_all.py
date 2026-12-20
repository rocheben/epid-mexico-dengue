#!/usr/bin/env python3
"""Cross-platform equivalent of run_all.sh (Windows, macOS, Linux): python run_all.py"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ("results", "figures"): os.makedirs(os.path.join(ROOT, d), exist_ok=True)
run = lambda script, **kw: subprocess.run([sys.executable, os.path.join(HERE, script)], cwd=HERE, check=True, **kw)
run("epid_scoring.py")                                                          # self-check of inputs and rules
with open(os.path.join(ROOT, "results", "console_log.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for script in ("epid_generate_all.py", "realtime.py", "epid_cutoff_sensitivity.py", "make_main_figures.py", "make_supp_figures.py"):
        fh.flush(); run(script, stdout=fh)
run("check_outputs.py")                                                         # asserts every number quoted in the manuscript
print("done: results/ and figures/")
