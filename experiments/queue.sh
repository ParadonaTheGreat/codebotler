#!/usr/bin/env bash
# Usage: experiments/queue.sh "<variant1> <variant2>" "<model1> <model2>" [n]
set -u
cd "$(dirname "$0")/.."
N=${3:-5}
for v in $1; do for m in $2; do
  echo "=== $(date) $v $m"
  .venv/bin/python -m experiments.run_experiment --model "$m" --variant "$v" -n "$N" 2>&1 \
    | grep -E "^\[|Error|Traceback" | tail -3
done; done
