#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
tectonic --only-cached annotation_reussite_mistral.tex
