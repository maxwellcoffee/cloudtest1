"""Custom image pipeline: python post.py <frames-dir> <out-dir> [frame,frame,...]

linear EXR -> temporal denoise -> light shafts -> dust -> eye (tears, blur, lids) -> glow -> grade
"""
import math
import os
import sys
import cv2
import numpy as np
import OpenEXR
from timeline import FPS, FRAMES, WIN, SUN, lid, ss, wob

OUT, SENSOR, HW, HH = (1280, 720), 36., .30, .40
S = np.array(SUN) / np.linalg.norm(SUN)
src, dst = sys.argv[1], sys.argv[2]
only = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
os.makedirs(dst, exist_ok=True)
lum = lambda c: c @ np.array([.2126, .7152, .0722], 'f')
G = lambda x, s: cv2.GaussianBlur(x, (0, 0), s) if s > .3 else x
rng = np.random.default_rng(5)


def load(f):
    p = f'{src}/{f:04d}'
    if not os.path.exists(p + '.exr'): return None
    ch = {k: v.pixels for part in OpenEXR.File(p + '.exr').parts for k, v in part.channels.items()}
    d = np.load(p + '.npz')
    return ch['ViewLayer.Combined'][..., :3].astype('f'), ch['ViewLayer.Depth.Z'].reshape(ch['ViewLayer.Combined'].shape[:2]).astype('f'), d


# ---------------------------------------------------------------- temporal denoise

def temporal(cur, hist):
    """Reproject history along optical flow (which, unlike motion vectors, also tracks the
    reflection), then clamp it to the current neighbourhood so nothing ghosts."""
    if hist is None: return cur
    g = [(np.clip(lum(x) / (lum(x) + .35), 0, 1) * 255).astype('u1') for x in (cur, hist)]
    flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(g[0], g[1], None)
    h, w = g[0].shape; X, Y = np.meshgrid(np.arange(w, dtype='f'), np.arange(h, dtype='f'))
    old = cv2.remap(hist, X + flow[..., 0], Y + flow[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    m = cv2.blur(cur, (5, 5)); sd = np.sqrt(np.maximum(cv2.blur(cur * cur, (5, 5)) - m * m, 0)) * 1.1 + .006
    cl = np.clip(old, m - sd, m + sd)
    trust = np.exp(-(lum(np.abs(cl - old)) / (lum(m) * .10 + .004)) ** 2) * np.exp(-np.hypot(flow[..., 0], flow[..., 1]) / 14)
    return cur + (cl - cur) * (.68 * trust)[..., None].astype('f')


# ---------------------------------------------------------------- sunlight in the air

def lit(p):
    """Is a point in the air inside the sunbeam? Trace back along the sun to the window."""
    k = (WIN['x'] - p[..., 0]) / -S[0]
    y, z = p[..., 1] - S[1] * k, p[..., 2] - S[2] * k
    e = .02 + .012 * k                                  # penumbra widens with distance
    edge = lambda v, a, b: np.clip((v - a) / e + .5, 0, 1) * np.clip((b - v) / e + .5, 0, 1)
    m = edge(y, WIN['y0'], WIN['y1']) * edge(z, WIN['z0'], WIN['z1'])
    for lo, hi, n, v in ((WIN['y0'], WIN['y1'], WIN['bars_y'], y), (WIN['z0'], WIN['z1'], WIN['bars_z'], z)):
        for i in range(1, n):
            c = lo + (hi - lo) * i / n; m = m * (1 - edge(v, c - .03, c + .03))
    return m * (p[..., 0] < WIN['x'])


def swirl(p, t):
    q = np.sin(p[..., 0] * 9 + t * .5 + 3 * np.sin(p[..., 2] * 5 - t * .3)) * np.sin(p[..., 1] * 8 - t * .4 + 2 * np.sin(p[..., 0] * 4)) 
    return .75 + .35 * q


def rays(M, lens, w, h):
    X, Y = np.meshgrid((np.arange(w) + .5) / w - .5, .5 - (np.arange(h) + .5) / h)
    d = np.stack([X * SENSOR / lens, Y * SENSOR / lens * h / w, -np.ones_like(X)], -1)
    return d @ M[:3, :3].T     # per unit of depth


def shafts(z, d, t):
    w, h = 192, 108
    M = d['M']; o = M[:3, 3]; r = rays(M, float(d['lens']), w, h); zz = np.minimum(cv2.resize(z, (w, h), interpolation=cv2.INTER_AREA), 6.)
    n = 40; j = rng.random((h, w, 1)); s = (np.arange(n) + j) / n
    L = np.linalg.norm(r, axis=-1)
    p = o + r[:, :, None] * (zz[..., None] * s)[..., None]
    a = (lit(p) * swirl(p, t)).mean(-1) * zz * L
    hit = o + r * zz[..., None]; my = float(d['my'])      # paths that continue inside the mirror
    onm = (np.abs(hit[..., 1] - my) < .012) & (np.abs(hit[..., 0]) < HW + .01)
    q = r.copy(); q[..., 1] *= -1; far = 2.2
    p = hit[:, :, None] + (q / L[..., None])[:, :, None] * (far * s)[..., None]
    b = (lit(p) * swirl(p, t)).mean(-1) * far * onm * .8
    cos = (r @ S) / L; g = .45; phase = (1 - g * g) / (1 + g * g - 2 * g * cos) ** 1.5
    I = G(((a + b) * phase).astype('f'), 1.6)
    return cv2.resize(I, (z.shape[1], z.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0)[..., None] * np.array([1, .78, .54], 'f')


N = 2600
P0 = rng.uniform([-1.0, -.72, .9], [1.3, 1.9, 2.2], (N, 3)); SZ = rng.lognormal(0, .5, N); PH = rng.uniform(0, 6.28, (N, 3))


def dust(im, z, d, t):
    """Motes drift through the room; each is seen directly and again in the mirror."""
    h, w = z.shape; M, lens, foc, my = d['M'], float(d['lens']), float(d['focus']), float(d['my'])
    p = P0 + .035 * np.sin(t * np.array([.5, .4, .6]) + PH) + t * np.array([-.012, .004, -.006])
    b = lit(p); R = np.linalg.inv(M); lay = np.zeros_like(im)
    for mir in (0, 1):
        q = p.copy()
        if mir: q[:, 1] = 2 * my - q[:, 1]
        c = q @ R[:3, :3].T + R[:3, 3]; dep = -c[:, 2]
        with np.errstate(divide='ignore', invalid='ignore'):
            x = (c[:, 0] / dep * lens / SENSOR + .5) * w; y = h / 2 - c[:, 1] / dep * lens / SENSOR * w
        ok = (dep > .12) & (b > .03) & (x > -20) & (x < w + 20) & (y > -20) & (y < h + 20)
        for i in np.where(ok)[0]:
            xi, yi = int(np.clip(x[i], 0, w - 1)), int(np.clip(y[i], 0, h - 1))
            hit = z[yi, xi]
            if mir:   # must be looking at glass, and not be hidden behind the figure
                r = M[:3, 3] + (q[i] - M[:3, 3]) * hit / dep[i]
                if abs(r[1] - my) > .015 or abs(r[0]) > HW or p[i, 1] > -.10: continue
            elif dep[i] > hit: continue
            coc = (lens / 1000) ** 2 / 2.8 * abs(dep[i] - foc) / (dep[i] * max(foc - lens / 1000, .05)) / .036 * w / 2
            rad = math.hypot(coc, .55 + .10 * SZ[i] / dep[i])
            if rad > 14: continue
            e = b[i] * SZ[i] ** 2 * .10 / dep[i] ** 1.2 / rad ** 1.6 * (.6 + .4 * math.sin(t * 3 + PH[i, 0] * 5))
            k = int(rad * 2 + 2); x0, x1, y0, y1 = max(xi - k, 0), min(xi + k + 1, w), max(yi - k, 0), min(yi + k + 1, h)
            yy, xx = np.mgrid[y0:y1, x0:x1]; rr = np.hypot(xx + .5 - x[i], yy + .5 - y[i])
            lay[y0:y1, x0:x1] += (np.clip(rad - rr + .5, 0, 1) * e)[..., None] * np.array([1, .82, .6], 'f')
    return im + lay.astype('f')


# ---------------------------------------------------------------- the eye itself

def eye(im, t):
    o = lid(t); h, w = im.shape[:2]; wake = 1 - ss(t, 1.2, 2.6)
    im = G(im, 7 * wake ** 1.5 + 3.5 * (1 - o))
    # tear film: a faint displaced double image that clears with blinking
    k = .35 * wake
    if k > .01: im = im * (1 - k) + k * cv2.warpAffine(im, np.float32([[1.01, 0, 5 * wake], [0, 1.01, -9 * wake]]), (w, h), borderMode=cv2.BORDER_REFLECT)
    im = im * (1 + 1.1 * wake * o)                      # pupils still wide open
    X, Y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(1, -1, h))
    top = -.14 + (o * 1.62) * (1 - .34 * X ** 2) - .05 * X * (1 - o); bot = -.16 - (o * 1.30) * (1 - .22 * X ** 2)
    soft = .10 + .16 * o
    a = np.clip((top - Y) / soft + .5, 0, 1); b = np.clip((Y - bot) / soft + .5, 0, 1)
    m = (a * a * (3 - 2 * a) * b * b * (3 - 2 * b)).astype('f')
    skin = np.array([.050, .0075, .0025], 'f') * (1.2 + .5 * X[..., None] + .1 * wob(t, 4, 2)) * (.5 + .5 * ss(t, 0, .7)) * (1 - .8 * ss(t, 11.5, 11.95))   # sun through closed lids
    lash = 1 - .5 * np.exp(-((a + b - 1) / .3) ** 2)[..., None] * (1 - o)
    return (im * m[..., None] + skin * (1 - m[..., None]) * lash).astype('f')


# ---------------------------------------------------------------- lens and grade

def finish(im, t):
    im = cv2.resize(im, OUT, interpolation=cv2.INTER_LANCZOS4).clip(0)
    im = im + .35 * (im - G(im, 1.1)); im = im.clip(0)
    hi = np.maximum(im - .75, 0); im = im * .95 + .05 * G(im, 22) + .22 * G(hi, 9) + .12 * G(hi, 40)
    h, w = im.shape[:2]; X, Y = np.meshgrid(np.linspace(-1, 1, w, dtype='f'), np.linspace(-1, 1, h, dtype='f')); r2 = X * X + Y * Y
    for c, s in ((0, .0011), (2, -.0011)):              # lateral chromatic aberration
        im[..., c] = cv2.remap(im[..., c].copy(), (X * (1 - s * r2) + 1) * (w - 1) / 2, (Y * (1 - s * r2) + 1) * (h - 1) / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    im = im * (1 - .20 * r2)[..., None] * 1.15
    x = np.clip(im, 0, None); x = x * (2.51 * x * .62 + .03) / (x * (2.43 * x * .62 + .59) + .14)   # filmic curve
    x = x.clip(0, 1) ** (1 / 2.2)
    L = lum(x)[..., None]; x = L + (x - L) * (1.04 - .25 * np.clip(L - .7, 0, 1))
    x = x + (1 - L) ** 2 * np.array([-.004, .001, .008], 'f') + L * (1 - L) * np.array([.016, .003, -.014], 'f')
    g = G(rng.standard_normal((h, w)).astype('f'), .7)[..., None]
    x = x + g * .017 * (.35 + (1 - np.abs(2 * L - .8)).clip(0, 1))
    return (x.clip(0, 1) * 255 + rng.random(x.shape)).clip(0, 255).astype('u1')


hist, last = None, None
for f in only or range(FRAMES):
    t = f / FPS; got = load(f)
    if got:
        c, z, d = got; c = np.minimum(c, 12); hist = c = temporal(c, hist)
        c = c * 1.0 + shafts(z, d, t) * .075; last = dust(c, z, d, t)
    im = last if last is not None else np.full((432, 768, 3), .05, 'f')
    cv2.imwrite(f'{dst}/{f:04d}.png', finish(eye(im.astype('f'), t), t)[..., ::-1])
