"""Bake the skin textures for the head from the same field head.py sculpts.

skin_col.webp   base colour (sRGB)
skin_nrm.webp   tangent-space detail: pores, lip creases, expression lines
skin_mrt.webp   R = cavity occlusion, G = roughness, B = thinness (drives subsurface scatter)
head_uv.json    warp tables, so the viewer can turn a direction into (u, v)
pore_nrm.webp   small tiling normal for hands and ears
"""
import json, pathlib, sys
import numpy as np
from PIL import Image
import head as H

OUT = pathlib.Path(sys.argv[1])
SIZE = 2048
rng = np.random.default_rng(4)
LAT = rng.random((64, 64, 64)).astype(np.float32)


def noise(p, f):
    """Trilinear lattice value noise, -1..1."""
    q = p * f
    i = np.floor(q).astype(int)
    t = (q - i).astype(np.float32)
    t = t * t * (3 - 2 * t)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = np.abs(1 - dx - t[..., 0]) * np.abs(1 - dy - t[..., 1]) * np.abs(1 - dz - t[..., 2])
                out = out + w * LAT[(i[..., 0] + dx) % 64, (i[..., 1] + dy) % 64, (i[..., 2] + dz) % 64]
    return out * 2 - 1


def up(a):
    """Bilinear resize of a (rows, cols) map; columns wrap."""
    r, c = a.shape
    y = (np.arange(SIZE) + 0.5) / SIZE * (r + 1) - 1
    x = (np.arange(SIZE) + 0.5) / SIZE * c
    y = np.clip(y, 0, r - 1.001)
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = (y - y0)[:, None], (x - x0)[None]
    g = lambda i, j: a[np.minimum(i, r - 1)][:, j % c]
    return ((g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy)
            + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy).astype(np.float32)


def g(d, s):
    return np.exp(-(d / s) ** 2)


u, v = H.grid()
U, V = np.meshgrid(u, v)
P = H.cast(U, V)
e = 0.05
N = np.stack([H.field(P + e * np.eye(3)[i]) - H.field(P - e * np.eye(3)[i]) for i in range(3)], -1)
N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
ao = np.ones(P.shape[:2])
for r, w in ((0.35, .35), (0.9, .35), (2.0, .3)):
    ao -= w * np.clip(1 - H.field(P + N * r) / r, 0, 1)
ao = np.clip(ao, 0, 1)
thin = np.clip(H.field(P - N * 1.1) / 1.1 + 1.0, 0, 1)
# world size of a texel along u and v, for a height map with real slopes
du = np.linalg.norm(np.roll(P, -1, 1) - P, axis=-1) * H.NU / SIZE
dv = np.linalg.norm(np.roll(P, -1, 0) - P, axis=-1)
dv[-1] = dv[-2]
dv = dv * (H.NV + 1) / SIZE
p = np.stack([up(P[..., i]) for i in range(3)], -1)
du, dv, ao, thin = up(du), up(dv), up(ao), up(thin)

x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
front = np.clip((y - 1) / 4, 0, 1)
seam = -7.02 - 0.10 * g(x, .5) + 0.09 * g(x - 1.0, .6) + 0.028 * x * x
w = np.clip(1 - (x / 2.72) ** 2, 0, 1)
top = seam + 0.80 * w ** 0.62 - 0.12 * g(x, .28)
bot = seam - 0.98 * w ** 0.62
S = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(np.clip((t - a) / (b - a), 0, 1))
lips = S(-.10, .12, z - bot) * S(-.10, .12, top - z) * front * (x < 2.75) * S(0, .12, w)

# --- height (cm) -------------------------------------------------------------
n1, n2, n3 = noise(p, 14.0), noise(p + 7.3, 26.0), noise(p + 3.1, 5.0)
h = 0.0045 * -np.abs(n1) ** 0.6 * -1 + 0.0030 * n2 + 0.004 * n3
h = h * (1 - lips) + lips * 0.016 * np.abs(np.sin(p[..., 0] * 13 + 2.5 * noise(p, 1.6))) * (0.6 + 0.4 * n3)
for zc, amp in ((4.1, .013), (5.2, .015), (6.3, .012)):              # forehead
    h -= amp * g(z - zc - .25 * np.sin(x * 1.1) - .12 * n3, .07) * g(x, 3.6) * front
crow = sum(g((z - .1) - s * (x - 4.7) - .05 * n3, .05) for s in (-.5, 0.02, .5)) * S(4.6, 5.0, x) * S(6.4, 5.6, x)
h -= .012 * crow * front
hx, hy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.zeros_like(h)
hy[1:-1] = h[2:] - h[:-2]
nx, ny = np.clip(-hx / (2 * np.maximum(du, 1e-3)), -1, 1), np.clip(-hy / (2 * np.maximum(dv, 1e-3)), -1, 1)
nrm = np.stack([nx, ny, np.ones_like(nx)], -1)
nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)

# --- colour --------------------------------------------------------------------
col = np.zeros(p.shape, np.float32) + np.array([206, 160, 134.])
mix = lambda c, t, m: c + (np.array(t, np.float32) - c) * np.clip(m, 0, 1)[..., None]
mott = noise(p, 1.1) * .5 + noise(p, 2.7) * .3 + noise(p, 7) * .2
col = mix(col, [196, 128, 108], .30 + .35 * mott)
col = mix(col, [198, 116, 98], .34 * g(x - 4.0, 1.8) * g(z + 3.4, 1.8) * front)     # cheeks
col = mix(col, [192, 100, 86], .46 * g(x, 1.6) * g(z + 4.0, 1.2) * S(8, 10, y))      # nose
col = mix(col, [212, 170, 138], .40 * S(1.8, 4, z) * front)                          # forehead
col = mix(col, [146, 92, 84], .42 * g(x - 3.1, 1.5) * g(z + .3, 1.1) * S(6, 7.2, y))  # eye sockets
beard = S(-3.4, -6.0, z) * S(-13.5, -11.0, z) * S(-2.0, 1.0, y) * (1 - .55 * g(x - 4.2, 1.5) * g(z + 4.8, 1.3))
beard = np.maximum(beard * (1 - .8 * g(x, .3) * g(z + 5.7, .5)), 0) * (1 - lips)
hair_dots = S(.18, .62, noise(p + 1.7, 17.0))
col = mix(col, [120, 100, 94], .34 * beard)
col = mix(col, [74, 58, 52], .34 * beard * hair_dots)
col = mix(col, [168, 88, 82], .86 * lips)
col = mix(col, [104, 48, 46], .75 * g(z - seam, .11) * (w > 0) * front)
col = mix(col, [168, 104, 92], .4 * g(np.hypot((x - 3.15) / 1.7, z / .62) - 1, .16) * S(6, 7, y))   # lid rims
line = 5.7 - .10 * x * x + .0009 * x ** 4                                              # hairline
scalp = np.maximum(S(-.5, .7, z - line), S(5.9, 6.4, x) * S(.1, .9, z) * S(5.0, 4.2, y))
burn = S(5.0, 5.6, x) * S(-2.6, -1.4, z) * S(.4, 1.0, y) * S(3.3, 2.6, y)              # sideburns
scalp = np.maximum(scalp, .75 * burn)
scalp = np.maximum(scalp, S(1.5, -.5, y) * S(-6.5, -5.0, z))
col = mix(col, [52, 38, 31], .86 * scalp)
col = col * (0.72 + 0.28 * ao)[..., None] * (1 - .05 * np.abs(n1))[..., None]

rough = .50 + .07 * mott + .06 * n1 - .10 * g(x, 1.6) * g(z + 2, 3.5) * S(8, 9.5, y) - .06 * S(2, 4, z) * front
rough = rough * (1 - lips) + lips * .36 + .10 * beard + .25 * scalp

save = lambda a, n, q: Image.fromarray(np.clip(np.flipud(a) + .5, 0, 255).astype(np.uint8)).save(OUT / n, quality=q, method=6)
save(col, "skin_col.webp", 88)
save((nrm * .5 + .5) * 255, "skin_nrm.webp", 92)
save(np.stack([ao, np.clip(rough, .2, 1), thin], -1) * 255, "skin_mrt.webp", 86)

# tiling pores: sum of lattice noise on a torus
s = 512
ang = np.arange(s) / s * 64
X, Y = np.meshgrid(ang, ang)
q = np.stack([X, Y, X * 0 + 3.5], -1)
h2 = .8 * np.abs(noise(q, 1.0)) + .4 * noise(q + 5, 2.0) + 1.1 * np.abs(noise(q + 9, .5))
n = np.stack([-(np.roll(h2, -1, 1) - np.roll(h2, 1, 1)), -(np.roll(h2, -1, 0) - np.roll(h2, 1, 0)), np.full_like(h2, 1.2)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
save((n * .5 + .5) * 255, "pore_nrm.webp", 88)

json.dump({"origin": H.C.tolist(), "u": np.round(u, 6).tolist(), "v": np.round(v, 6).tolist()},
          open(OUT / "head_uv.json", "w"))
