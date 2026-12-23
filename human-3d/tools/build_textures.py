#!/usr/bin/env python3
"""Bake every runtime map: <part>_diff, <part>_nor (OpenGL normals) and <part>_orm (AO, roughness, metal).

  python3 tools/build_textures.py <system assets dir> <polyhaven jpg dir> assets/tex

Sources ship colour (and sometimes normal / AO) only. Missing normals are derived from
high-passed albedo; roughness is derived per material from albedo detail around a
measured base value. Poly Haven sets are already complete and are only resized.
"""
import sys, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, grey_dilation

Image.MAX_IMAGE_PIXELS = None
PACK, PH, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)

def load(p, size, mode='RGB'):
    return np.asarray(Image.open(p).convert(mode).resize((size, size), Image.LANCZOS), np.float32) / 255
def save(name, a, q=86):
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    p = f'{OUT}/{name}'
    Image.fromarray(a).save(p, **({'quality': q, 'subsampling': 0 if '_nor' in name else 2} if p.endswith('jpg') else {'quality': q, 'method': 4}))
lum = lambda a: a[..., :3] @ np.array([.2126, .7152, .0722], np.float32)
def height_normal(h, k, wrap=False):
    m = 'wrap' if wrap else 'edge'
    p = np.pad(h, 1, mode=m)
    dx, dy = (p[1:-1, 2:] - p[1:-1, :-2]) * k, (p[2:, 1:-1] - p[:-2, 1:-1]) * k
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
def orm(ao, rough, metal=0):
    s = np.broadcast_shapes(np.shape(ao), np.shape(rough)); return np.stack([np.broadcast_to(np.float32(x), s) for x in (ao, rough, metal)], -1)
def hp(l, s): return l - blur(l, s)

def skin():
    d = load(f'{PACK}/skins/middleage_caucasian_male/middleage_lightskinned_male_diffuse.png', 2048)
    l = lum(d); pores = hp(l, 5); folds = hp(l, 24)
    save('skin_diff.jpg', d, 90)
    save('skin_nor.jpg', height_normal(blur(pores, .7) + .12 * blur(folds, 2), 8), 88)
    red = np.clip((d[..., 0] - d[..., 1] - .22) * 5, 0, 1)             # lips and flushed skin read glossier
    r = .50 - 1.1 * blur(pores, 1) - .10 * blur(red, 4)
    save('skin_orm.jpg', orm(np.clip(1 + 2.2 * np.minimum(blur(folds, 2), 0), .55, 1), np.clip(r, .3, .72)))

def outfit():
    p = f'{PACK}/clothes/male_casualsuit05/male_casualsuit05_'
    d = load(p + 'diffuse.png', 2048, 'RGBA'); d = d[..., :3] * d[..., 3:]
    # bleed colour into the black gutters so mip levels do not darken seams
    mask = lum(d) > .012
    fill = np.stack([grey_dilation(d[..., i], 17) for i in range(3)], -1)
    d = np.where(mask[..., None], d, fill)
    l = lum(d); denim = np.clip((d[..., 2] - d[..., 0]) * 9, 0, 1)
    save('outfit_diff.jpg', d, 90); save('outfit_nor.jpg', load(p + 'normal.png', 2048), 88)
    r = np.where(denim > .4, .82, .66) - 1.2 * hp(l, 6)
    save('outfit_orm.jpg', orm(load(p + 'ao.png', 2048)[..., 0], np.clip(r, .4, .95)))
    save('outfit_mask.jpg', blur(denim, 3)[::2, ::2])                 # 1 = denim weave, 0 = jacket shell

def shoes():
    p = f'{PACK}/clothes/shoes01/shoes01_'
    d = load(p + 'diffuse.png', 1024); l = lum(d)
    save('shoes_diff.jpg', d, 90); save('shoes_nor.jpg', load(p + 'normal.png', 1024), 90)
    save('shoes_orm.jpg', orm(1.0, np.clip(.46 - 1.3 * hp(l, 8) + .25 * (l < .06), .25, .9)))

def hair():
    p = f'{PACK}/hair/short02/short02_'
    d = load(p + 'diffuse.png', 2048, 'RGBA'); l = lum(d)
    save('hair_diff.webp', d, 88); save('hair_nor.jpg', load(p + 'normal.png', 1024), 88)
    save('hair_orm.jpg', orm(np.clip(.45 + 2.2 * l, .4, 1), np.clip(.5 - .9 * hp(l, 5), .3, .75))[::2, ::2])
    for n, s in (('brows', 'eyebrows/eyebrow012/eyebrow012'), ('lashes', 'eyelashes/eyelashes01/eyelashes01')):
        save(f'{n}_diff.webp', load(f'{PACK}/{s}.png', 512, 'RGBA'), 92)

def eyes():
    d = load(f'{PACK}/eyes/materials/brownlight_eye.png', 1024, 'RGBA')
    save('eyes_diff.webp', d, 92)

def pores():
    """Tileable micro-detail for skin: jittered cellular pores plus cross-hatched fine lines."""
    rng = np.random.default_rng(4); N, C = 512, 46
    pts = (np.stack(np.meshgrid(np.arange(C), np.arange(C), indexing='ij'), -1) + rng.random((C, C, 2))) / C
    y, x = np.mgrid[0:N, 0:N] / N
    f1 = np.full((N, N), 9.); f2 = f1.copy()
    cy, cx = (y * C).astype(int), (x * C).astype(int)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            q = pts[(cy + i) % C, (cx + j) % C]; dy, dx = np.abs(q[..., 0] - y), np.abs(q[..., 1] - x)
            r = np.hypot(np.minimum(dy, 1 - dy), np.minimum(dx, 1 - dx)) * C
            f2 = np.where(r < f1, f1, np.minimum(f2, r)); f1 = np.minimum(f1, r)
    h = np.clip((f2 - f1) * 1.6, 0, 1) - .6 * np.exp(-(f1 / .16) ** 2)
    save('pores_nor.jpg', height_normal(blur(h, 1, mode='wrap').astype(np.float32), 1.6, True), 88)

def scene():
    for out, src, diff, size in (('floor', 'concrete_floor_worn_001', 'diff', 1024), ('column', 'brushed_concrete', 'diff', 1024), ('leather', 'brown_leather', 'albedo', 1024),
                                 ('wood', 'dark_wood', 'diff', 1024), ('denim', 'denim_fabric_06', 'diff', 512), ('shell', 'cotton_jersey', 'diff', 512)):
        save(f'{out}_nor.jpg', load(f'{PH}/{src}_nor_gl_1k.jpg', size), 84)
        if out in ('denim', 'shell'): continue                        # weave detail: normals only
        save(f'{out}_diff.jpg', load(f'{PH}/{src}_{diff}_1k.jpg', size), 84); save(f'{out}_orm.jpg', load(f'{PH}/{src}_arm_1k.jpg', size), 84)

with ThreadPoolExecutor(4) as ex:
    for f in [ex.submit(j) for j in (skin, outfit, shoes, hair, eyes, pores, scene)]: f.result()
print(f'{sum(os.path.getsize(f"{OUT}/{f}") for f in os.listdir(OUT)) / 1e6:.1f} MB in {len(os.listdir(OUT))} maps')
