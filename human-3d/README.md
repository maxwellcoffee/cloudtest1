# Digital human

A rigged, clothed 3D human in a concrete hall, rendered in real time in the browser with three.js r184
(WebGPU, falling back to WebGL 2). He stands or walks; the camera, HDRI, exposure and every effect are live controls.

```bash
cd human-3d && python3 -m http.server 8000
```

Then open <http://localhost:8000>. Add `?webgl` to force the WebGL 2 backend. Press `h` to hide the interface.

## Frame

| Stage | What it does | Where |
| --- | --- | --- |
| Image-based lighting | Real HDRIs, exposure-matched. The brightest emitter is removed from the panorama and becomes the shadow-casting key light with the same energy, so nothing is lit twice | `src/environment.js` |
| Materials | One `surface()` builder for skin, cloth, leather, hair, eyes, concrete, wood and metals: albedo, normal, packed AO / roughness / metal, plus micro-normals on skin and cloth | `src/materials.js` |
| Prepass | Normals, roughness, depth, per-object and skinned velocity | `src/pipeline.js` |
| Occlusion | GTAO on ambient light only; screen-space contact shadows on the key light only; rotating soft shadow map | |
| Reflections | GGX-distributed screen-space rays that replace the HDRI specular they block | |
| Skin | Screen-space subsurface diffusion of diffuse light, red travelling furthest | |
| Atmosphere | Exponential height fog coloured by the HDRI, and shadow-mapped light shafts | |
| Post | Temporal anti-aliasing, depth of field focused on the eyes, 180-degree-shutter motion blur, bloom, lens fringing and falloff, AgX film curve, grade, grain | |

All passes run on whole-frame buffers, so every object gets the same treatment.
`src/figure.js` animates the figure: ground contact drives his forward motion.

Automatic quality lowers internal resolution when frames are slow. It never drops effects.

## Rebuild the assets

Needs `numpy scipy pillow`, a [MakeHuman](https://github.com/makehumancommunity/makehuman) checkout, its
[system asset pack](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html), and the Poly Haven 1K JPG sets named in `tools/build_textures.py`.

```bash
python3 tools/build_human.py <makehuman>/makehuman/data <asset pack> assets/human.glb
```

```bash
python3 tools/build_textures.py <asset pack> <poly haven jpgs> assets/tex
```

`tools/shoot.cjs` renders headless stills and buffer views with Playwright, on either backend.

## Sources

Body, clothes, hair and skin: MakeHuman, CC0. HDRIs (`studio_small_09`, `photo_studio_loft_hall`, `brown_photostudio_02`) and surface textures: Poly Haven, CC0. Renderer: three.js, MIT.
