#!/usr/bin/env bash
set -euo pipefail
# Redirect stdout to a fresh file. Interrupt after shutting down llama-server.
exec nvidia-smi --query-gpu=timestamp,index,memory.used,utilization.gpu,power.draw,temperature.gpu --format=csv -l 2
