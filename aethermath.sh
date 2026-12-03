#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ "$#" -eq 0 ]; then set -- serve; fi
exec .venv/bin/python -m aethermathstudio "$@"
