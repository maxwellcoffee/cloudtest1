#!/usr/bin/env bash
# Fetches everything build_human.py needs into $HUMAN_CACHE (default: ./.cache). Needs Python 3.13, dpkg-deb, unzip.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
C="${HUMAN_CACHE:-$HERE/.cache}"; mkdir -p "$C/dl"; cd "$C"
[ -d v ] || { python3.13 -m venv v; v/bin/pip install -q bpy==5.3.1 pillow scipy; }
get() { [ -s "dl/$1" ] || curl -fsSL -o "dl/$1" "$2"; }
# Base body, morph targets and rigs: MPFB (MakeHuman for Blender)
get mpfb.zip "https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip"
echo "c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad  dl/mpfb.zip" | sha256sum -c -
# Photographic skin, clothes, eyes, teeth: MakeHuman data package
get mh.deb "http://archive.ubuntu.com/ubuntu/pool/universe/m/makehuman/makehuman-data_1.1.1-1_all.deb"
[ -d mh ] || { mkdir mh; dpkg-deb -x dl/mh.deb mh; }
v/bin/python "$HERE/npz_to_obj.py" mh/usr/share/makehuman/data
export BLENDER_USER_RESOURCES="$C/bu"; mkdir -p bu
v/bin/python -c "
import bpy
bpy.ops.extensions.package_install_files(filepath='dl/mpfb.zip',repo='user_default',enable_on_install=True)
bpy.ops.wm.save_userpref()"
# Golden-hour light: Poly Haven (CC0)
get sky.hdr "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/goegap_road_4k.hdr"
