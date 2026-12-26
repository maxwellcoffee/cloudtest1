"""Painted pictures and cloth for the office: the forest, the paper atlas, oak, quilted pink cotton, crumpled cotton, sheepskin strands. No text anywhere."""
import math, os, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
CACHE = pathlib.Path(os.environ.get("HUMAN_CACHE", pathlib.Path(__file__).resolve().parent.parent / ".cache")) / "w_house" / "office" / "cache"; CACHE.mkdir(parents=True, exist_ok=True)

def keep(name, ver, f):
    p = CACHE / f"{name}_{ver}.npy"
    if p.exists(): return np.load(p)
    a = np.asarray(f(), np.float32); np.save(p, a); return a
def nse(h, w, lo, hi, seed, ax=1., ay=1.):
    """tiling noise with waves lo..hi pixels long"""
    f = np.fft.fft2(np.random.default_rng(seed).normal(size=(h, w))); r = np.hypot(np.fft.fftfreq(w)[None] * ax, np.fft.fftfreq(h)[:, None] * ay); r[0, 0] = 1e-9
    f *= np.exp(-(r * lo) ** 2 * 2) * (1 - np.exp(-(r * hi) ** 2 * 2)); a = np.fft.ifft2(f).real; return (a - a.mean()) / a.std()
def nrm(h, k):
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k / 2; n = np.stack([-dx, -dy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
def tone(c, k): return np.clip(np.array(c)[None, None] / 255 * k[..., None], 0, 1)
arr = lambda im: np.asarray(im.convert("RGB"), np.float32) / 255
flip = lambda a: a[::-1].copy()                                 # pictures are painted top row first, bpy wants the bottom row first

# ------------------------------------------------------------------ the forest: boughs of leaves laid from the dark at the back to the sunlit front
def forest():
    W, H = 2048, 1376; r = np.random.default_rng(12)
    blobs = [(.52, .22, .20, .20, .85), (.68, .16, .16, .18, 1.0), (.82, .30, .15, .16, .95), (.60, .45, .16, .10, .62), (.50, .66, .13, .10, .60), (.36, .80, .14, .10, .70), (.72, .62, .16, .08, .55), (.08, .60, .12, .22, .48), (.05, .16, .10, .2, .42), (.30, .10, .10, .12, .45), (.93, .10, .06, .10, .40), (.18, .86, .12, .08, .5), (.70, .82, .12, .10, .5), (.90, .52, .10, .12, .6)]
    dark = [(.86, .86, .10, .09, .8), (.30, .42, .08, .10, .7), (.45, .38, .06, .06, .5), (.20, .05, .06, .1, .5), (.97, .62, .05, .12, .6)]
    g = lambda L, x, y: sum(a * math.exp(-((x - cx) / sx) ** 2 - ((y - cy) / sy) ** 2) for cx, cy, sx, sy, a in L); light = lambda x, y: max(.02, min(1, .13 + g(blobs, x, y)) * (1 - min(.97, g(dark, x, y))))
    stops = np.array([[7, 15, 10], [18, 34, 18], [32, 54, 26], [62, 92, 38], [104, 134, 58], [150, 172, 88], [205, 212, 146]], float)
    def col(k, cool=0.):
        k = min(.999, max(0, k)) * 6; i = int(k); c = stops[i] + (stops[i + 1] - stops[i]) * (k - i); return tuple(int(min(255, max(0, v))) for v in (c[0] * (1 - .34 * cool), c[1] * (1 + .02 * cool), c[2] * (1 + .24 * cool)))
    im = Image.new("RGB", (W, H), (6, 13, 9)); d = ImageDraw.Draw(im)
    for x in (300, 640, 905, 1480, 1700, 1930):                     # trunks in the shade
        a = r.normal(0, 30); w = r.uniform(12, 30); d.polygon([(x - w, H), (x + w, H), (x + a + w * .6, 0), (x + a - w * .6, 0)], fill=(20, 18, 14))
    def leaf(x, y, L, a, k, cool, star=False):
        ca, sa = math.cos(a), math.sin(a); q = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
        if star:                                                    # a hand of five leaflets, like the pale vine in the light
            for i, (t, m) in enumerate(((-1.25, .62), (1.25, .62), (-.62, .86), (.62, .86), (0, 1.))): c_, s_ = math.cos(a + t), math.sin(a + t); LL = L * m; w = LL * .20; e = lambda u, v: (x + u * c_ - v * s_, y + u * s_ + v * c_); kk = k * (.80 + .07 * i); d.polygon([e(0, 0), e(LL * .45, -w), e(LL, 0)], fill=col(kk * 1.08, cool)); d.polygon([e(0, 0), e(LL * .45, w), e(LL, 0)], fill=col(kk * .86, cool))
            return
        w = L * r.uniform(.26, .40); d.polygon([q(-L / 2, 0), q(-L * .2, -w * .8), q(L * .15, -w), q(L / 2, 0)], fill=col(k * 1.10, cool)); d.polygon([q(-L / 2, 0), q(-L * .2, w * .8), q(L * .15, w), q(L / 2, 0)], fill=col(k * .84, cool))
    layers = 7
    for k in range(layers):
        z = k / (layers - 1); n = int(130 + 40 * z)
        for _ in range(n):
            cx, cy = r.random(), r.random(); L = light(cx, cy)
            if r.random() > .30 + L * 1.0: continue
            cool = min(1, .15 + .85 * math.exp(-((cx - .36) / .16) ** 2 - ((cy - .80) / .15) ** 2) + r.uniform(-.1, .2)); big = cx > .60 and cy < .5 and r.random() < .30 and z > .5
            R = r.uniform(50, 130) * (1.2 - .35 * z) * (1.15 if big else 1); m = int(r.uniform(38, 80) * (.45 if big else 1.4)); tilt = r.uniform(-.7, .7); down = r.uniform(.2, .9); s0 = r.uniform(15, 25) * (1.9 if big else 1) * (.75 + .35 * z); wh = r.random() < .35 and big
            P = r.normal(0, 1, (m, 2)); P /= np.maximum(1, np.linalg.norm(P, axis=1) / 1.4)[:, None]; P = P[np.argsort(-P[:, 1])]            # lowest first, sunlit tops last
            for u, v in P[::3]:                                     # its own shade, thrown on what lies behind
                leaf(cx * W + R * (u * 1.25 + .10), cy * H + R * (v * .62 + .34), s0 * 1.3, r.uniform(0, 6), L * .10 * (.4 + z), cool)
            for u, v in P:
                x, y = cx * W + R * (u * math.cos(tilt) - v * .55 * math.sin(tilt)) * 1.25, cy * H + R * (u * math.sin(tilt) + v * .62); top = .5 - .42 * v; k_ = L * (.34 + .86 * z) * (.30 + 1.05 * top) * r.uniform(.62, 1.3) + (.16 if wh else 0) * top
                leaf(x, y, s0 * r.uniform(.6, 1.35), math.atan2(v * .6 + down, u) + r.normal(0, .45), k_, cool if not wh else .25, big)
        if k < layers - 1: im = im.filter(ImageFilter.GaussianBlur((4.2, 3.2, 2.2, 1.4, .8, .4)[k])); d = ImageDraw.Draw(im)
    a = arr(im.resize((1024, 688), Image.LANCZOS)); y, x = np.mgrid[0:688, 0:1024]; sh = 1 + .10 * nse(688, 1024, 60, 300, 5); v = 1 - .28 * (((x / 1024 - .5) * 2) ** 2 * .7 + ((y / 688 - .5) * 2) ** 2 * .5); a = a * sh[..., None] * v[..., None]
    haze = np.exp(-((x / 1024 - .62) / .16 - (y / 688 - .2) * .8) ** 2 * 1.5) * np.exp(-(y / 688) * 2.2); a = np.clip(a + haze[..., None] * np.array([.08, .08, .045]), 0, 1) ** .84; return arr(Image.fromarray((a * 255).astype(np.uint8)).resize((768, 516), Image.LANCZOS))     # small: the real picture is laid over it (play/house/art.js)

# ------------------------------------------------------------------ everything flat on one sheet. ATLAS: cell -> (x, y, w, h) in pixels, y from the top
ATLAS = dict(poster=(0, 0, 300, 660), sketch=(304, 0, 300, 400), chalk=(608, 0, 412, 300), card_pink=(608, 304, 160, 220), card_red=(772, 304, 160, 220), page=(304, 404, 300, 390), cover=(608, 528, 220, 300), book_l=(0, 664, 300, 360), book_r=(304, 798, 300, 226), plain=(832, 528, 188, 300), pads=(608, 832, 412, 190))
def atlas():
    S = 2; im = Image.new("RGB", (1024 * S, 1024 * S), (236, 232, 224)); d = ImageDraw.Draw(im); r = np.random.default_rng(4)
    def cell(n): x, y, w, h = ATLAS[n]; return x * S, y * S, w * S, h * S
    def wavy(P, f, w): d.line([tuple(p) for p in P], fill=f, width=w, joint="curve")
    # the yellow hanging: a string of pale blossoms and clouds
    x, y, w, h = cell("poster"); d.rectangle((x, y, x + w, y + h), fill=(238, 212, 22)); cx = x + w / 2
    def flower(px, py, R, n, c1, c2):
        for ring, rr in ((n, 1.), (n - 2, .62)):
            for i in range(ring): t = i / ring * 2 * math.pi + ring * .3; qx, qy = px + math.cos(t) * R * rr * .62, py + math.sin(t) * R * rr * .56; e = R * .40 * rr; d.ellipse((qx - e, qy - e, qx + e, qy + e), fill=c1 if (i + ring) % 2 else c2, outline=(226, 170, 150), width=3)
        d.ellipse((px - R * .2, py - R * .2, px + R * .2, py + R * .2), fill=(244, 196, 120))
    flower(cx, y + h * .15, w * .26, 9, (250, 232, 222), (242, 205, 200))
    for i, fy in enumerate((.33, .435, .54)):
        for s in range(-5, 6): e = w * (.085 - .006 * abs(s)) * (1.1 if s % 2 else .85); qx, qy = cx + s * w * .072, y + h * fy + (6 if s % 2 else -6); d.ellipse((qx - e, qy - e * .72, qx + e, qy + e * .72), fill=(248, 226, 216) if s % 2 else (240, 200, 196))
        d.line((cx - w * .40, y + h * fy, cx + w * .40, y + h * fy), fill=(206, 150, 140), width=3)
    flower(cx, y + h * .73, w * .30, 11, (246, 220, 212), (232, 186, 184)); flower(cx, y + h * .73, w * .13, 6, (250, 236, 226), (244, 206, 190))
    for s in range(-6, 7): t = s / 6; qx, qy = cx + t * w * .36, y + h * (.92 - .03 * (1 - t * t)); e = w * .05; d.ellipse((qx - e, qy - e, qx + e, qy + e), fill=(246, 222, 214), outline=(214, 160, 150), width=3)
    d.rectangle((x + 8, y + 8, x + w - 8, y + h - 8), outline=(250, 232, 90), width=5)
    # a sketch barely begun: a shell in ochre
    x, y, w, h = cell("sketch"); d.rectangle((x, y, x + w, y + h), fill=(244, 243, 240)); t = np.linspace(0, 5.6 * math.pi, 260); R = np.exp(t * .11) * w * .035; wavy(np.stack([x + w * .55 + R * np.cos(t), y + h * .42 + R * .78 * np.sin(t)], 1), (196, 176, 128), 5)
    for a in np.linspace(.3, 2.4, 7): wavy([(x + w * .55 + math.cos(a) * w * .10, y + h * .42 + math.sin(a) * w * .08), (x + w * .55 + math.cos(a + .2) * w * .24, y + h * .42 + math.sin(a + .2) * w * .18)], (214, 198, 160), 3)
    # green chalk swirls on grey board
    x, y, w, h = cell("chalk"); d.rectangle((x, y, x + w, y + h), fill=(134, 126, 112))
    for k in range(26):
        t = np.linspace(0, 2 * math.pi, 60); a, b = r.uniform(.12, .40) * w, r.uniform(.14, .42) * h; f = r.uniform(0, 6); q = np.stack([x + w * .5 + a * np.cos(t + f) * (1 + .12 * np.sin(3 * t + k)), y + h * .5 + b * np.sin(t + f) * (1 + .10 * np.cos(4 * t + k))], 1); wavy(q[: int(r.uniform(28, 60))], (int(96 + r.uniform(0, 40)), int(176 + r.uniform(0, 40)), int(84 + r.uniform(0, 30))), int(r.uniform(4, 9)))
    # two little cards: pink brush marks; a blue border round a red-haired figure
    x, y, w, h = cell("card_pink"); d.rectangle((x, y, x + w, y + h), fill=(246, 240, 238))
    for k in range(9): px, py = x + r.uniform(.2, .8) * w, y + r.uniform(.12, .88) * h; q = r.normal(0, 1, (5, 2)).cumsum(0) * 13 + (px, py); wavy(q, (232, 120 + k * 7, 150 + k * 5), int(r.uniform(5, 13)))
    x, y, w, h = cell("card_red"); d.rectangle((x, y, x + w, y + h), fill=(58, 96, 196)); d.rectangle((x + 26, y + 26, x + w - 26, y + h - 26), fill=(238, 176, 150)); d.ellipse((x + w * .2, y + h * .16, x + w * .8, y + h * .74), fill=(196, 44, 30)); d.ellipse((x + w * .34, y + h * .30, x + w * .66, y + h * .62), fill=(236, 190, 160)); d.polygon([(x + w * .24, y + h * .88), (x + w * .5, y + h * .58), (x + w * .76, y + h * .88)], fill=(40, 66, 150))
    x, y, w, h = cell("page"); d.rectangle((x, y, x + w, y + h), fill=(246, 246, 246))
    for k in range(18): yy = y + h * (.09 + .048 * k); d.line((x + w * .07, yy, x + w * .95, yy), fill=(222, 228, 236), width=2)
    x, y, w, h = cell("cover"); d.rectangle((x, y, x + w, y + h), fill=(34, 62, 120)); d.ellipse((x + w * .2, y + h * .25, x + w * .8, y + h * .25 + w * .6), outline=(214, 178, 92), width=9)
    for n in ("book_l", "book_r"):
        x, y, w, h = cell(n); d.rectangle((x, y, x + w, y + h), fill=(240, 234, 220))
        for k in range(int(h / 30) - 4):                             # grey dashes where words would be
            px = x + w * .12
            while px < x + w * (.86 if k % 6 != 5 else .5): q = r.uniform(14, 52); d.line((px, y + 50 + k * 30, min(px + q, x + w * .9), y + 50 + k * 30), fill=(168, 162, 154), width=6); px += q + 12
    x, y, w, h = cell("plain"); d.rectangle((x, y, x + w, y + h), fill=(242, 236, 222))
    x, y, w, h = cell("pads"); d.rectangle((x, y, x + w, y + h), fill=(176, 146, 104))
    a = arr(im.resize((1024, 1024), Image.LANCZOS)); return np.clip(a * (1 + .010 * nse(1024, 1024, 2, 6, 6) + .012 * nse(1024, 1024, 20, 90, 7))[..., None], 0, 1)

# ------------------------------------------------------------------ wood and cloth, all tiling
def oak(n=768, seed=31, c=(204, 176, 146), q=.55):                         # grain along x; one tile = 1 m
    a, b, e = nse(n, n, 2, 12, seed, 22, 1), nse(n, n, 9, 60, seed + 1, 10, 1), nse(n, n, 30, 160, seed + 2, 5, 1); ring = np.sin(e * 5 + b * .7); k = 1 + q * (.035 * a + .040 * b + .045 * ring); col = tone(c, k); col[..., 2] *= (1 - .03 * ring); pore = nse(n, n, 1.6, 5, seed + 3, 30, 1) > 1.7; col[pore] *= .90; return np.clip(col, 0, 1)
def pine(n=512): return oak(n, 77, (222, 172, 104), 1.)
def pink(n=512):                                                    # 0.30 m: damask scrolls woven tone on tone
    y, x = np.mgrid[0:n, 0:n] / n * 2 * math.pi; s = np.sin(2 * x + 1.3 * np.sin(3 * y)) + np.sin(3 * y + 1.5 * np.cos(2 * x + 1)) + .8 * np.sin(4 * x - 2 * y + 1.1 * np.sin(2 * x)); m = 1 / (1 + np.exp(-(np.abs(s) - .75) * 9)); th = np.sin(x * 64) * np.sin(y * 64); k = 1 + .022 * (m - .5) + .018 * th * m + .02 * nse(n, n, 40, 200, 3); c = tone((226, 186, 170), k); return np.concatenate([c, nrm(m * .9 + nse(n, n, 30, 90, 4) * .7 + th * .25, .7)], -1)
def cotton(n=512): h = nse(n, n, 16, 90, 21) * 1.1 + .12 * nse(n, n, 5, 14, 22) + 1.3 * (1 - np.abs(nse(n, n, 34, 110, 23, 1, 1.7))); th = nse(n, n, 1.5, 3, 24) * .10; return nrm(h * .9 + th, .75)       # 0.5 m of soft creases
def fur(h=256, w=512):                                              # solid pile on the left fifth, then four locks of hair. RGBA
    r = np.random.default_rng(9); S = 3; c = Image.new("RGB", (w * S, h * S), (214, 202, 176)); a = Image.new("L", (w * S, h * S), 0); dc, da = ImageDraw.Draw(c), ImageDraw.Draw(a); da.rectangle((0, 0, w * S * .2, h * S), fill=255)
    for _ in range(1500): x, y = r.uniform(0, .19) * w * S, r.uniform(0, 1) * h * S; v = r.uniform(.78, 1.1); dc.line((x, y, x + r.normal(0, 14), y + r.uniform(20, 60)), fill=tuple(int(min(255, q * v)) for q in (232, 222, 198)), width=4)
    for k in range(4):
        x0 = (.2 + .2 * k + .1) * w * S
        for _ in range(70):
            o = r.normal(0, .35) * .2 * w * S * .5; o = np.clip(o, -.075 * w * S, .075 * w * S); L = r.uniform(.65, 1.) * h * S; ph, am = r.uniform(0, 6), r.uniform(2, 9) * S * .5; t = np.linspace(0, 1, 26); xs = x0 + o * (1 - .45 * t ** 2) + am * np.sin(t * 7 + ph) * t; ys = h * S - t * L; v = r.uniform(.80, 1.14)
            for i in range(25): kk = v * (.74 + .30 * t[i]); f = tuple(int(min(255, q * kk)) for q in (240, 231, 208)); wd = max(2, int((1 - t[i]) * 9 + 2)); q = (xs[i], ys[i], xs[i + 1], ys[i + 1]); dc.line(q, fill=f, width=wd); da.line(q, fill=255, width=wd)
    c, a = c.resize((w, h), Image.LANCZOS), a.resize((w, h), Image.LANCZOS); return np.concatenate([arr(c), np.asarray(a, np.float32)[..., None] / 255], -1)

if __name__ == "__main__":
    import sys, time
    out = pathlib.Path(sys.argv[1])
    for n, f in dict(forest=forest, atlas=atlas, oak=oak, pine=pine, pink=lambda: pink()[..., :3], cotton=cotton, fur=lambda: fur()[..., :3] * fur()[..., 3:]).items():
        if len(sys.argv) > 2 and n not in sys.argv[2:]: continue
        t = time.time(); Image.fromarray((np.clip(f(), 0, 1) * 255).astype(np.uint8)).save(out / f"{n}.png"); print(n, round(time.time() - t, 1), flush=True)
