#!/usr/bin/env python3
"""The best of each program's runs, side by side: called by run.sh."""
import glob
import os
import sys

best, answers, names = {}, {}, []
for path in sorted(glob.glob(os.path.join(sys.argv[1], "*.*"))):
    program = os.path.basename(path).split(".")[0]
    for line in open(path, encoding="utf-8"):
        name, ns, answer = line.split()
        if name not in names:
            names.append(name)
        key = (name, program)
        best[key] = min(best.get(key, 1e18), float(ns))
        answers.setdefault(name, {})[program] = answer


def shown(ns):
    if ns is None:
        return "-"
    for unit, size in (("s", 1e9), ("ms", 1e6), ("us", 1e3)):
        if ns >= size:
            return f"{ns / size:.3g} {unit}" if ns / size < 1000 else f"{ns / size:.0f} {unit}"
    return f"{ns:.0f} ns"


programs = ["binx", "tuned", "go", "rust"]
print(f"{'':20}" + "".join(f"{p:>12}" for p in programs))
for name in names:
    print(f"{name:20}" + "".join(f"{shown(best.get((name, p))):>12}" for p in programs), end="")
    print("   answers differ: " + str(answers[name]) if len(set(answers[name].values())) > 1 else "")
