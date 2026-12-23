"""Download the CC0 HDRI and PBR texture sets from Poly Haven and pack them for the viewer.

<name>_col.webp  base colour (sRGB)      <name>_nrm.webp  tangent-space normal (OpenGL)
<name>_arm.webp  R = occlusion, G = roughness, B = metalness
"""
import io, json, pathlib, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

OUT = pathlib.Path(__file__).resolve().parent.parent / "web" / "assets"
HDRI = ("monochrome_studio_02", "1k")
SETS = {                      # name: (Poly Haven id, size in px)
    "floor": ("concrete_floor_02", 1024),
    "concrete": ("brushed_concrete", 1024),
    "clay": ("clay_plaster", 512),
    "wool": ("poly_wool_herringbone", 1024),
    "leather": ("brown_leather", 1024),
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"})
    return urllib.request.urlopen(req, timeout=60).read()


def files(name):
    return json.loads(get(f"https://api.polyhaven.com/files/{name}"))


def pack(item):
    name, (pid, size) = item
    f = files(pid)
    diffuse = f.get("Diffuse") or f.get("diffuse") or f[next(k for k in f if k.lower().startswith("col"))]
    for src, dst, q in ((diffuse, "col", 82), (f["nor_gl"], "nrm", 90), (f["arm"], "arm", 82)):
        im = Image.open(io.BytesIO(get(src["1k"]["jpg"]["url"]))).convert("RGB")
        im.resize((size, size), Image.LANCZOS).save(OUT / f"{name}_{dst}.webp", quality=q, method=6)
    return name


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "studio.hdr").write_bytes(get(files(HDRI[0])["hdri"][HDRI[1]]["hdr"]["url"]))
    with ThreadPoolExecutor(4) as ex:
        for n in ex.map(pack, SETS.items()):
            print("packed", n)
