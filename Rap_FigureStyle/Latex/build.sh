#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
tectonic --only-cached figurestyle_mistral.tex
