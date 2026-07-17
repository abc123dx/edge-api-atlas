#!/usr/bin/env sh
set -eu

python -m compileall -q src tests
python -m unittest discover -s tests -v

if command -v node >/dev/null 2>&1; then
  python -m edge_api_atlas probe --runtime node --strict >/dev/null
fi
