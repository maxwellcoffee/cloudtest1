#!/usr/bin/env bash
# Rebuild every model and texture. SCULTA=/path/to/sculta selects the binary.
set -euo pipefail
cd "$(dirname "$0")"
SCULTA=$(command -v "${SCULTA:-sculta}")
mkdir -p build web/assets
[ -f web/assets/studio.hdr ] || python3 tools/fetch_assets.py
python3 tools/bake_knit.py
python3 sculpt/head.py build/head.obj & a=$!
python3 sculpt/bake_skin.py web/assets & b=$!
(cd build && "$SCULTA" eval --strict --scene --out set.glb ../sculpt/set.sculta) & c=$!
wait $a; wait $b; wait $c
(cd build && "$SCULTA" eval --strict --scene --out figure.glb ../sculpt/figure.sculta)
cp build/figure.glb build/set.glb web/assets/
