"""Headless simulator trace: run the firmware in Renode for N seconds (default 1)
and print the peripheral access log (gpioPortA = LED toggles, rcc = clocks).

Usage: python sim/verify.py [seconds]      (from the project root)
Exit code 0 if the firmware produced GPIO activity, 1 otherwise.
"""
import subprocess
import sys

from run_sim import ROOT, find_renode

secs = int(sys.argv[1]) if len(sys.argv) > 1 else 1
cmd = [
    find_renode(), "--disable-gui", "--plain", "-P", "-1",
    "-e", "include @sim/verify.resc",
    "-e", 'emulation RunFor "00:00:%02d"' % secs,
    "-e", "quit",
]
p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=60 + secs * 10)
lines = p.stdout.splitlines() + p.stderr.splitlines()
noise = ("   at ", "--- End", "Exception")
for ln in lines:
    if any(n in ln for n in noise):
        continue
    if "gpioPortA" in ln or "rcc:" in ln or "WARNING" in ln or "Loading block" in ln or "paused" in ln:
        print(ln)
sys.exit(0 if any("gpioPortA" in ln for ln in lines) else 1)
