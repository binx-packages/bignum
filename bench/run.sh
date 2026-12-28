#!/bin/sh
# The README's speed table: the BinX, Go and Rust programs in turns, five
# times, and the best run of each. Needs Go, Rust and Python.
set -eu
cd "$(dirname "$0")"
BINX="${BINX:-binx}"

mkdir -p data/runs
"$BINX" build bench.bx -o data/bench-binx >&2
"$BINX" build --unchecked --no-preempt bench.bx -o data/bench-tuned >&2
(cd go && go build -o ../data/bench-go .)
(cd rust && cargo build --release --quiet --target-dir ../data/target)

for turn in 1 2 3 4 5; do
  data/bench-binx > data/runs/binx.$turn
  data/bench-tuned > data/runs/tuned.$turn
  data/bench-go > data/runs/go.$turn
  data/target/release/bench-rust > data/runs/rust.$turn
done
python3 -I table.py data/runs
