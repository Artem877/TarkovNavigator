#!/usr/bin/env bash
# Compatibility entrypoint. Requires Python 3, Inkscape and installed IBM Plex Sans.
set -euo pipefail
cd "$(dirname "$0")"
python3 make_promo.py "$PWD" "$@"
