# The Traveller: a photoreal 3D human in Blender

Built entirely from Python, rendered in Cycles. The desert-scene prompt was turned around so the *person* is the subject and the desert is only light and backdrop.

| Prompt asked for | What it became here |
|---|---|
| Survival suit, cape | Field jacket, linen shirt, worn denim, leather shoes, and a scarf draped by a real cloth simulation |
| Motion capture, IK | Hand-keyed idle on a full body + face rig: breathing, weight sway, blinks, a glance that leads with the eyes |
| PBR materials | Photographic skin with pores, wrinkles, redness and random-walk subsurface; refractive corneas over a separate iris; about 90,000 modelled hairs |
| Footprints, sand ripples | Rippled ground with the trail he walked in on |
| Golden-hour backlight, AgX, adaptive sampling, denoise | Same |
| Smooth camera with inertia | Spring-damped orbit and push-in |
| Spacecraft, ruins, machinery, sandstorm, heat haze | Dropped: they compete with the character |

## Files
- `human.blend`: the posed character with textures packed and the 5 s, 60 fps performance and camera keyed. Open it and press Space, or F12 to render.
- `renders/`: stills at 2560 px on the long edge, and the clip.

## Rebuild
```bash
./setup_assets.sh
```
```bash
BLENDER_USER_RESOURCES=$PWD/.cache/bu .cache/v/bin/python build_human.py
```
```bash
.cache/v/bin/python render.py portrait portrait.png 100 128
```
```bash
.cache/v/bin/python animate.py bake && .cache/v/bin/python animate.py render frames 100 128 1
```
Face shape is the `FACE` table in `build_human.py`; age, build and height are `macro`; colours are in `materials.py`; shots are in `render.py`.

## Sources
Body, skin photos and base clothes: MakeHuman / MPFB (their licence releases exported characters as CC0). Sky: Poly Haven "Goegap Road" (CC0). The face is invented, not a likeness of anyone.
