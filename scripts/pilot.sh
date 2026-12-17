#!/usr/bin/env bash
set -euo pipefail
# Print commands only. Review each configuration against the actual server log.
python3 -m contextlab plan --pilot --list | while read -r cell; do
  printf '\n# %s\n' "$cell"
  python3 -m contextlab launch "$cell" --pilot
  printf 'python3 -m contextlab run %s --pilot --limit 10 --tag pilot-v1\n' "$cell"
done
