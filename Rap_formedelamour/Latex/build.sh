#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

PYTHON="${PYTHON:-/home/cbenavent/envs/vllm312/bin/python}"
"$PYTHON" chiffres.py "$@"

if command -v mmdc >/dev/null 2>&1; then
    mmdc -i pipeline.mmd -o pipeline.pdf -b white --pdfFit
else
    "$PYTHON" rendre_mermaid.py
fi

tectonic rap_forme_de_l_amour.tex
