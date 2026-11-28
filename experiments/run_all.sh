#!/usr/bin/env bash
# Full experiment schedule used for docs/REPORT.md (~5-6 h on an M4 Pro).
#   baseline: 5 samples per paraphrase (400 programs / model)
#   variants: 3 samples per paraphrase (240 programs / model / variant)
set -u
cd "$(dirname "$0")/.."
MODELS=${MODELS:-"qwen2.5-coder:1.5b llama3.2:3b mistral:7b-instruct qwen2.5-coder:7b qwen3-vl:8b-instruct gemma3:12b"}
mkdir -p results/logs
experiments/queue.sh baseline "$MODELS" 5
experiments/queue.sh "typos distractor hints steps" "$MODELS" 3
.venv/bin/python -m experiments.analyze > /dev/null
