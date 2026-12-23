# Sculta human

A clothed, rigged 3D figure modelled with [Sculta](https://github.com/wrong-nebula/sculta) and
shown in a real-time three.js viewer (WebGPU, with a WebGL 2 fallback).

![Full figure](renders/full.png)

## View it

The viewer is static files. Serve `web/` and open it; three.js 0.188.0 loads from jsDelivr.

```bash
python3 -m http.server 8000 --directory sculta-human/web
```

## How the model is made

| File | Makes |
| --- | --- |
| `sculpt/figure.sculta` | sweater, trousers, boots, laces, hands, ears and eyes, as lofts, SDF blends and booleans; imports the head |
| `sculpt/set.sculta` | plinth, marble block, vase, gyroscope, columns, light tubes |
| `sculpt/head.py` | the face, a signed-distance field written as a mesh for Sculta (its blend grid stops at 96 cells per axis, too coarse for eyelids and lips) |
| `sculpt/bake_skin.py` | skin colour, pore normals, roughness, occlusion and thinness from that same field |
| `tools/bake_knit.py` | the stockinette stitch maps |
| `tools/fetch_assets.py` | HDRI and PBR texture sets from Poly Haven |

All parts pass Sculta's `--strict` check (watertight, no non-manifold edges). Hair, brows and
lashes are grown from the head mesh in the browser (`web/src/hair.js`), as is the skeleton
(`web/src/rig.js`).

Rebuild with Python 3, numpy and Pillow. `smooth_add` is newer than the 0.4.7 npm package, so
build the Sculta binary from source; this was made with commit `88c2e18`.

```bash
SCULTA=/path/to/sculta ./sculta-human/build.sh
```

## Rendering

`web/src/materials.js` is the only place materials are made, and `web/src/pipeline.js` is the frame graph.

| Asked for | What runs |
| --- | --- |
| HDRI image-based lighting | prefiltered 1k studio HDRI, plus a shadowed key and rim light |
| PBR materials | physical materials with colour, normal, roughness and occlusion on every textured surface; sheen on cloth, clearcoat on leather and eyes, subsurface scatter on skin |
| Contact shadows | screen-space ray-marched shadows on the key light, plus GTAO |
| Atmospheric depth | exponential height fog with light in-scatter |
| Reflections | stochastic GGX screen-space reflections, denoised over time, shaded by each material's BRDF; the HDRI fills rays that miss |
| Tone mapping | AgX, then contrast, split-tone and saturation |
| Bloom | thresholded, HDR |
| Temporal anti-aliasing | jittered, velocity-reprojected |
| Motion blur | per-pixel velocity (camera, skinning, rings), 180 degree shutter |
| Also | depth of field, sharpening, lateral colour, vignette, grain |

The Rendering panel switches each effect and shows the intermediate buffers. Quality steps down
by itself if the frame rate stays under 24 fps.

Limits: reflections are screen-space, so objects outside the frame reflect only as the HDRI.
The face does not blink or speak.

## Credits

Poly Haven (CC0): `monochrome_studio_02`, `concrete_floor_02`, `brushed_concrete`, `clay_plaster`,
`poly_wool_herringbone`, `brown_leather`. three.js (MIT). Sculta: see its repository.
