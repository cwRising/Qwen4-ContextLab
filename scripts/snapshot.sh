#!/usr/bin/env bash
set -euo pipefail
date -u '+%Y-%m-%dT%H:%M:%SZ'
git rev-parse HEAD
python3 -V
llama-server --version 2>&1
nvidia-smi --query-gpu=name,memory.total,driver_version,power.limit --format=csv
if [ "$#" -gt 0 ]; then sha256sum -- "$@"; fi
