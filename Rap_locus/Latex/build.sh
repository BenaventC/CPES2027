#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
PYTHON="${PYTHON:-/home/cbenavent/envs/vllm312/bin/python}"
"$PYTHON" synthese.py
"$PYTHON" rendre_pipeline.py
tectonic --keep-logs lieux_rap_mistral.tex
