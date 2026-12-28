#!/bin/sh
# Runs the package's tests with coverage: ./test.sh [binx test arguments]
#
# Every line must run (100%). The files in tests/data/ are what Python answers
# (tools/vectors.py made them): the tests compare bignum with them.
set -eu
cd "$(dirname "$0")"

"${BINX:-binx}" test --coverage --min 100 --timeout 60 "$@"
