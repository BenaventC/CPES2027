#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
tectonic --only-cached toxicity_gemma4b_article.tex
