#!/usr/bin/env bash
# Run from the project root in the activated virtual environment.
set -euo pipefail
python -m unittest discover -s tests
node --experimental-strip-types --test frontend/tests/csv.test.mjs
npm --prefix frontend run build
python -m tools.benchmark_history
git diff --check
git status --short
