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

## Playable version (`play/`)

Two people walk a Joshua Tree style desert together in the browser. One controller moves both at once.

| | Gamepad | Keyboard and mouse | Touch |
|---|---|---|---|
| Walk | left stick or D-pad | WASD or arrows | drag on the left half |
| Look | right stick | drag, or click to capture the mouse | drag on the right half |
| Jog | A, B, RB, R2 or stick click | Shift or Space | push the drag further |
| Close or open the eyes | right stick click | X | flick down / up, or tap the third eye |

- `play/him.glb` and `play/her.glb`: the two people, built as described below. Their light copies are in `play/lite/`.
- `play/character.js`: procedural gait. Feet lock where they land and legs are solved with inverse kinematics; it is not motion capture. Also blinks, smiles, and simulates the long hair and sash. `play/skin.js`: light under the skin, pores, eyes.
- `play/feel.js`: six feelings per person, moved by what they do. `play/third.js`: the third eye and the tint. `play/mind.js`: eyes closed. `play/dream.js`: the engine for the seven dream places, `play/dream_<name>.js`: one place each, three layers deep. `play/talk.js`: talking to a feeling by voice or typing; the words stay in the browser's storage. `play/partner_face.js`: the partner's face before a demon. `play/trade.js`: trading places.
- `play/world.js`: terrain, sky, sun, footprints, wreck, ruins and collisions.
- `play/plants.js`: Joshua trees, boulder piles, yucca, creosote, cholla, ocotillo, barrel cactus, blackbrush and bunch grass, all generated at load.
- `play/game.js`: walking the pair side by side, and the camera. `play/input.js`: controls.

### Rebuild the characters

After `./setup_assets.sh` (see Rebuild above):

```bash
export BLENDER_USER_RESOURCES=$PWD/.cache/bu
WHO=her .cache/v/bin/python build_couple.py
WHO=him .cache/v/bin/python build_couple.py
.cache/v/bin/python dog.py tex && .cache/v/bin/python dog.py
```

They write `play/her.glb`, `play/him.glb` and `play/dog.glb`. Each person takes several minutes on two cores; `FAST=1` makes a quick draft with small textures. `dog.py tex` renders the tile of the dog's coat and is needed only once.

- `build_couple.py`: body, clothes, eyes, skeleton, baking and export for both. What is only hers is in `her.py` and `skin_her.py` (face, hair, skin), what is only his in `him.py`, `face_him.py` (the last steps of his face) and `skin_him.py`. Soles, collars and socks of both are in `feet.py`.
- `dog.py`: Pearl, the poodle. `play/dog.js` moves the dog, `play/pearl.js` holds the lines.
- The mesh shapes `smile` and `smileclosed` belong to `play/character.js`: a new `her.glb` or `him.glb` needs the `character.js` of the same version.

### Phones: the light road

A phone, or a computer on which the page was closed in the middle of the game last time, takes the light road: small models from `play/lite/`, plain shading, thirty pictures a second. `#lite` or `#full` at the end of the address forces one or the other.

- `play/lite.js`: the choice, and what each road may spend. `play/load.js`: loads every model and picture and frees the unpacked copies. `play/plain.js`: the cheap shaders. `play/house/merge.js` and `play/squeeze.js`: fewer and smaller things to draw.
- `pack/`: makes `play/lite/` from the full models. Run it again after any `.glb` changed:

```bash
cd pack && npm install && node pack.mjs
```

### The house

The game starts indoors, in first person, in front of a mirror.

- `play/house.js` and `play/house/`: loads the floor plan (`plan.json`) and each room (`<room>.glb` plus `<room>.js` for the things you can touch). Handles walls, mirrors and which rooms are drawn.
- `play/demons/`: nine emotions as floating heads.
- `play/moves.js`, `play/arms.js`: body movement, and swords and magic. `play/interact.js`, `play/ui.js`: touching things, captions and choices.

The Blender scripts that modelled the rooms and the demons are not needed to play and were taken out once their models were finished. To change one, bring them back from commit 3270ff8:

```bash
git checkout 3270ff8 -- house demons
```

They run in the same environment as `build_couple.py`, for example `.cache/v/bin/python house/kitchen.py`.

To run it locally:

```bash
python3 -m http.server -d human-3d/play 8000
```

