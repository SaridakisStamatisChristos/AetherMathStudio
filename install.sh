#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/python -m pip install -c requirements.lock .
.venv/bin/python -m aethermathstudio doctor
