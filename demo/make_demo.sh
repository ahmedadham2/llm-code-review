#!/usr/bin/env bash
# Builds a throwaway git repo with a base commit and a feature commit that contains
# real bugs, then runs the reviewer on the feature branch. No model needed.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
WORK="$(mktemp -d)"
cd "$WORK"
git init -q -b main
git config user.email demo@example.com && git config user.name demo
cp "$HERE/sample_repo_files/base_orders.py" orders.py
git add . && git commit -q -m "orders: base"
git checkout -q -b feature/discounts
cp "$HERE/sample_repo_files/feature_orders.py" orders.py
git add . && git commit -q -m "orders: discounts and customer lookup"
echo "\$ python -m diffreview --base main --provider rules"
PYTHONPATH="$ROOT" python3 -m diffreview --base main --provider rules || true
