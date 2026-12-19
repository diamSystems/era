#!/usr/bin/env bash
# Build the grade tracker with the erac from this repository.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
ERAC="../../../bin/erac"

"$ERAC" src/App.era -o grade-tracker "$@"
echo "Built ./grade-tracker  (try: echo 2 | ./grade-tracker)"
