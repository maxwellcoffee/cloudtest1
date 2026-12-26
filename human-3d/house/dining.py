"""The dining end: octagon table, yellow barrel chairs, straw fan, flower corner, lacquer screen, silk hanging, air conditioner, little chandelier."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kit import *
import clutter as X
from PIL import Image, ImageDraw, ImageFilter
start("dining"); rng = np.random.default_rng(7); F = .16; pi = math.pi; sin, cos = math.sin, math.cos
T0X, T0Z, TR = -1.80, 3.25, .645                                                         # table centre and corner radius
CH = {"a": (-1.80, 2.36, 2), "b": (-1.20, 2.79, -138), "c": (-1.16, 3.98, -139)}             # chairs: x, z, turn (0 looks south)
TOP = F + .745

# ---------------------------------------------------------------- textures
def fbm(h, w, f0, oct=5, seed=0, stretch=(1, 1)):
    """smooth noise in -1..1 roughly"""
    r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); a = 1.; tot = 0
    for o in range(oct):
        ny, nx = max(2, int(f0 * stretch[1] * 2 ** o) + 1), max(2, int(f0 * stretch[0] * 2 ** o) + 1); g = r.normal(0, 1, (ny + 3, nx + 3)).astype(np.float32)
        y, x = np.linspace(0, ny, h, endpoint=False) + 1, np.linspace(0, nx, w, endpoint=False) + 1; iy, ix_ = y.astype(int), x.astype(int); fy, fx = (y - iy)[:, None], (x - ix_)[None]; fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx); G = lambda j, i: g[np.clip(iy + j, 0, ny + 2)][:, np.clip(ix_ + i, 0, nx + 2)]
        out += a * ((G(0, 0) * (1 - fx) + G(0, 1) * fx) * (1 - fy) + (G(1, 0) * (1 - fx) + G(1, 1) * fx) * fy); tot += a * a; a *= .5
    return out / math.sqrt(tot) * 1.3
C = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def nrm(h, k):
    gy, gx = np.gradient(h); n = np.dstack([-gx * k, -gy * k, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5

def silk_art(n=512):
    """one quarter, painted with warped blobs, then mirrored both ways. a: 0 middle..1 side, b: 0 middle..1 top"""
    b, a = np.mgrid[0:n, 0:n].astype(np.float32) / (n - 1); w1, w2 = fbm(n, n, 4, 5, 1), fbm(n, n, 4, 5, 2); w3 = fbm(n, n, 14, 4, 3); A, B = a + .035 * w1 + .012 * w3, b + .035 * w2
    im = np.ones((n, n, 3), np.float32) * C("ece4de"); shade = fbm(n, n, 7, 5, 4)
    def put(m, c, v=.10): nonlocal im; c = C(c) * (1 + v * shade[..., None]); im = im * (1 - m[..., None]) + np.clip(c, 0, 1) * m[..., None]
    def blob(x, y, rx, ry, rot=0, soft=.10): c_, s_ = cos(rot), sin(rot); u, v = (A - x) * c_ + (B - y) * s_, -(A - x) * s_ + (B - y) * c_; return 1 - ss(1 - soft, 1 + soft, np.sqrt((u / rx) ** 2 + (v / ry) ** 2))
    # side: lavender, white and grey swirls
    sw = np.sin(9 * B + 5 * A + 2.6 * w1); put(ss(.35, .6, sw) * ss(.42, .55, A), "9f93cf", .22); put(ss(.75, .95, np.sin(13 * B - 6 * A + 3 * w2)) * ss(.5, .62, A), "8f909c", .2); put(blob(.92, .06, .30, .11), "f3efe8"); put(blob(.78, .27, .15, .055, .5), "8478c4", .2); put(blob(.93, .44, .11, .05, -.4), "7a70ba", .2); put(blob(.90, .56, .10, .06), "e9e4ee")
    # rust arches and pinks
    put(blob(.30, .28, .21, .27, .25), "ab5432", .22); put(blob(.36, .40, .20, .13, -.35), "bd6240", .25); put(blob(.42, .14, .15, .09, .3), "c96aa3", .2); put(blob(.24, .13, .10, .08), "d8629a", .15); put(blob(.30, .32, .06, .13, .5), "8e3d17", .3); put(blob(.40, .50, .15, .08, .2), "a48fae", .2); put(blob(.36, .46, .065, .05), "e0327c", .1); put(blob(.47, .44, .045, .05), "d6246c", .1); put(blob(.33, .52, .05, .04), "e0367f", .1); put(blob(.14, .40, .03, .06), "d9485a", .1); put(blob(.28, .55, .08, .05, .3), "8d8aa0", .2); put(blob(.22, .47, .05, .045), "e8456f"); put(blob(.45, .28, .05, .08, .8), "d9793f", .2)
    # middle column
    put(blob(0, .26, .145, .36, 0, .06), "b5532f", .2); put(blob(0, .25, .115, .33, 0, .08), "ee9a80", .15); put(blob(0, .24, .070, .22, 0, .3), "f3d8a6", .1); put(blob(.04, .36, .03, .05), "f7ecc4"); put(blob(.05, .10, .04, .05), "f3b78c"); put(blob(0, .47, .10, .045), "f0c27b"); put(blob(.10, .51, .05, .03), "e5485e")
    # crown: slate, mustard, white diamond
    put(blob(.20, .60, .22, .13, -.2), "bd6243", .2); put(blob(.08, .60, .11, .06), "f0a878", .15); put(blob(.30, .57, .07, .05, .3), "e58a7a", .15); put(blob(.40, .58, .07, .06), "cf7fa6", .15); put(blob(.11, .70, .13, .045, -.40), "7680a0", .14); put(blob(.27, .60, .035, .025), "7d84a6", .2); put(blob(.32, .71, .10, .045, -.35), "d2d162", .1); put(blob(.42, .65, .05, .035), "e3d88b"); put(blob(.22, .65, .04, .035, .4), "b9532f", .2); put(blob(.34, .56, .062, .05), "de3f80", .1); put(blob(.27, .50, .05, .035), "c98a95", .15)
    # the pink-red maze outside
    w4 = fbm(n, n, 26, 2, 6); maze = np.sin(7.5 * w4 + 30 * B + 9 * w1); lim = .74 - .12 * ss(.45, 1, A) + .03 * np.sin(20 * A) + .10 * (1 - ss(0, .2, A)); m = ss(-.02, .02, B - lim); put(m, "cf7389", .16); put(m * ss(.15, .45, maze), "f0dcdc", .08); put(m * ss(.80, .97, np.sin(8 * w4 - 24 * A + 6 * w2)), "ab1f3d", .08)
    d = np.abs(a + .006 * w3) / .062 + np.abs(b - .72) / .17; put(1 - ss(.92, 1.02, d), "f6f3f3", .03)
    # zebra bands falling from the corner to the middle
    t = ss(.05, .74, b); ax = .45 + .42 * t ** .8 + .035 * np.sin(9 * b + 1); q = (A - ax) / (.105 + .03 * np.sin(14 * b)); st = np.sin(205 * (B * .85 + .35 * A + .10 * q * q) + 5.5 * w1 + 1.6 * w3); m = (1 - ss(.80, 1.05, np.abs(q + .25 * w3))) * ss(.03, .07, b) * (1 - ss(.72, .80, B)); put(m, "8f8c98", .25); put(m * ss(-.75, -.25, st + .55 * w2), "26232b", .16)
    # beads along the mirror line
    m = (1 - ss(.9, 1.1, b / (.022 + .018 * np.abs(np.sin(31 * a))))) * (1 - ss(.50, .56, a)); put(m, "f6f3ec", .02)
    # border
    e = np.maximum(a, b); im *= (1 - .25 * ss(.03, .0, np.abs(e - .952)))[..., None]; put(ss(.951, .956, e), "b3122c", .06); im *= 1 + .010 * rng.normal(0, 1, (n, n, 1)); q = np.concatenate([im[:, ::-1], im], 1); return np.concatenate([q[::-1], q], 0)
silk_img = image("silk", silk_art())

def screen_art():
    """four lacquer panels side by side: gold branches, cream blossoms, green leaves, a few birds"""
    S = 2; W, H = 1024 * S, 1024 * S; im = Image.new("RGB", (W, H), (11, 10, 11)); d = ImageDraw.Draw(im); r = np.random.default_rng(21); gold = [(176, 130, 58), (202, 158, 84), (146, 102, 44)]; X, Y = 256 * S / .42, H / 1.80
    leafc = [(64, 126, 98), (92, 150, 112), (44, 96, 80), (150, 128, 62)]; pet = [(222, 208, 172), (204, 172, 112), (232, 224, 204), (206, 164, 140)]
    def leaf(x, y, a, L, c, w=.32):
        p = [(x + L * (t * cos(a) - s * w * sin(pi * t) * .5 * sin(a)) * X, y - L * (t * sin(a) + s * w * sin(pi * t) * .5 * cos(a)) * Y) for s, ts in ((1, np.linspace(0, 1, 7)), (-1, np.linspace(1, 0, 7))) for t in ts]; d.polygon(p, fill=c); d.line([(x, y), (x + L * cos(a) * X, y - L * sin(a) * Y)], fill=tuple(int(v * .6) for v in c), width=S)
    def bloom(x, y, R, c, n=5):
        a0 = r.random() * 6.28
        for k in range(n): a = a0 + k * 2 * pi / n; px, py = x + R * .55 * cos(a) * X, y + R * .55 * sin(a) * Y; q = R * .5; d.ellipse([px - q * X, py - q * Y, px + q * X, py + q * Y], fill=c, outline=tuple(int(v * .72) for v in c))
        d.ellipse([x - R * .2 * X, y - R * .2 * Y, x + R * .2 * X, y + R * .2 * Y], fill=(196, 140, 40))
    def branch(x, y, a, L, w, x0, x1, depth=0):
        n = int(L / .02); pts = [(x, y)]
        for k in range(n):
            a += r.normal(0, .13) + .035 * (pi / 2 - a); x += .02 * cos(a) * X; y -= .02 * sin(a) * Y
            if x < x0 + 10 * S or x > x1 - 10 * S: a = pi - a; x = min(max(x, x0 + 10 * S), x1 - 10 * S)
            pts.append((x, y))
            if depth < 2 and r.random() < .15: branch(x, y, a + r.choice([-1, 1]) * r.uniform(.5, 1.1), L * r.uniform(.25, .5), w * .6, x0, x1, depth + 1)
            if r.random() < .42: leaf(x, y, a + r.choice([-1, 1]) * r.uniform(.4, 1.3), r.uniform(.03, .06), leafc[r.integers(4)])
            if r.random() < (.05 + .07 * depth): bloom(x, y, r.uniform(.014, .034), pet[r.integers(4)])
        for i in range(len(pts) - 1): d.line([pts[i], pts[i + 1]], fill=gold[depth], width=max(S, int(w * (1 - .7 * i / len(pts)) * X)))
    def bird(x, y, s, fl):
        q = lambda P_: [(x + fl * px * s * X, y - py * s * Y) for px, py in P_]; d.polygon(q([(-.5, .02), (-.15, .16), (.2, .14), (.38, .22), (.46, .16), (.60, .13), (.45, .10), (.28, -.06), (-.05, -.10)]), fill=(232, 220, 190)); d.polygon(q([(-.10, .12), (.10, .62), (.22, .55), (.30, .12)]), fill=(206, 176, 110)); d.polygon(q([(-.12, .10), (-.34, .52), (-.18, .56), (.12, .12)]), fill=(224, 204, 160)); d.polygon(q([(-.5, .02), (-.95, -.12), (-.80, .02), (-.98, .10), (-.45, .10)]), fill=(178, 60, 40)); e = q([(.45, .17)])[0]; d.ellipse([e[0] - S, e[1] - S, e[0] + S, e[1] + S], fill=(10, 10, 10))
    for p in range(4):
        x0, x1 = p * W // 4, (p + 1) * W // 4; m = 7 * S
        base = H * .87                                                                    # rocks, then plants growing from them
        for k in range(5): cx, ry = x0 + r.uniform(.1, .9) * W / 4, r.uniform(.03, .09) * H; P_ = [(cx + (r.uniform(.8, 1.2) * .09 * X) * cos(t), base - max(0, ry * sin(t) * r.uniform(.8, 1.2))) for t in np.linspace(0, pi, 12)]; d.polygon(P_, fill=(58, 44, 26)); d.line(P_, fill=gold[0], width=S * 2)
        branch(x0 + r.uniform(.25, .75) * W / 4, base, pi / 2 + r.uniform(-.3, .3), 1.12, .011, x0, x1); branch(x0 + r.uniform(.2, .8) * W / 4, base, pi / 2 + r.uniform(-.5, .5), .55, .007, x0, x1, 1)
        for k in range(16): leaf(x0 + r.uniform(.08, .92) * W / 4, base, pi / 2 + r.normal(0, .5), r.uniform(.05, .13), leafc[r.integers(4)], .16)
        for k in range(5): bloom(x0 + r.uniform(.15, .85) * W / 4, base - r.uniform(0, .10) * H, r.uniform(.022, .04), pet[r.integers(4)], 6)
        bird(x0 + W / 8, H * .085, .16, 1 if p % 2 else -1); bird(x0 + r.uniform(.3, .7) * W / 4, r.uniform(.24, .36) * H, .11, r.choice([-1, 1]))
        d.rectangle([x0, H * .885, x1, H], fill=(11, 10, 11))
        for k in range(3): cx = x0 + (k + .5) * W / 12; leaf(cx, H * .925, 0, .05, gold[1]); leaf(cx, H * .925, pi, .05, gold[0]); bloom(cx, H * .925, .014, gold[1])
        for yy in (.012, .155, .163, .885, .955): d.line([(x0 + m, yy * H), (x1 - m, yy * H)], fill=gold[0], width=S * 2)
        d.line([(x0 + m, .012 * H), (x0 + m, .955 * H)], fill=gold[0], width=S * 2); d.line([(x1 - m, .012 * H), (x1 - m, .955 * H)], fill=gold[0], width=S * 2)
    a = np.asarray(im.resize((1024, 1024), Image.LANCZOS), np.float32)[::-1] / 255; return a * (1 + .10 * fbm(1024, 1024, 24, 3, 5)[..., None])
def straw_art(n=512):
    f = fbm(n, n, 90, 2, 11, (1, .05)); g = fbm(n, n, 24, 3, 12, (1, .12)); c = C("dcb283") * (1 + .10 * f + .13 * g)[..., None]; k = ss(1.0, 1.6, f)[..., None]; c = c * (1 - k * .4) + C("8a5a2c") * k * .4; v = np.linspace(0, 1, n)[:, None, None]; return c * (.92 + .16 * v)
def grain(n=256):
    h = np.zeros((n, n), np.float32); y, x = np.mgrid[0:n, 0:n] / n; best = np.full((n, n), 9., np.float32); r = np.random.default_rng(3)
    for px, py in r.random((420, 2)): dx, dy = np.abs(x - px), np.abs(y - py); q = np.minimum(dx, 1 - dx) ** 2 + np.minimum(dy, 1 - dy) ** 2; best = np.minimum(best, q)
    return nrm(np.sqrt(best) * n * .10, 1.4)
def atlas(n=1024):
    """top-left: quilt; top-right: pouch; bottom-left: tote print; bottom-right: wrapping paper, little pictures"""
    h = n // 2; r = np.random.default_rng(5); out = np.zeros((n, n, 3), np.float32)
    q = Image.new("RGB", (h, h), (92, 142, 58)); d = ImageDraw.Draw(q)
    for j in range(9):
        for i in range(9):
            cx, cy = (i + .5 * (j % 2) + .3) * h / 8.6, (j + .5) * h / 8.6; R = h / 24
            if (i + j) % 3 == 0: [d.ellipse([cx + R * .8 * cos(t) - R * .7, cy + R * .8 * sin(t) - R * .7, cx + R * .8 * cos(t) + R * .7, cy + R * .8 * sin(t) + R * .7], fill=(214, 200, 92)) for t in np.arange(5) * 1.257]; d.ellipse([cx - R * .4, cy - R * .4, cx + R * .4, cy + R * .4], fill=(150, 90, 40))
            else: d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(112, 84, 108)); d.ellipse([cx - R * .5, cy - R * .7, cx + R * .2, cy], fill=(160, 126, 148)); d.line([(cx, cy - R), (cx + R * .8, cy - R * 1.6)], fill=(56, 96, 40), width=4)
    out[h:, :h] = np.asarray(q, np.float32)[::-1] / 255
    a, b = fbm(h, h, 9, 4, 31), fbm(h, h, 8, 4, 32); c = np.ones((h, h, 3), np.float32) * C("9b8e8c"); [c.__setitem__(slice(None), c * (1 - m[..., None]) + C(k) * m[..., None]) for m, k in ((ss(-.55, -.35, -b) * 0 + ss(.35, .55, b), "cfc4bc"), (ss(-.20, -.03, a), "2b272b"), (ss(.62, .80, -b) * ss(-.3, 0, a), "5d4a52"))]; out[h:, h:] = c * (1 + .06 * fbm(h, h, 100, 1, 33)[..., None])
    q = Image.new("RGB", (h, h), (236, 231, 221)); d = ImageDraw.Draw(q)                # off-white cotton, one dark brush flower running off the corner
    for t_ in np.arange(9) * .698: d.ellipse([452 + 62 * cos(t_) - 34, 84 + 62 * sin(t_) - 34, 452 + 62 * cos(t_) + 34, 84 + 62 * sin(t_) + 34], fill=(42, 44, 56))
    d.ellipse([430, 62, 474, 106], fill=(236, 231, 221)); w = fbm(h, h, 128, 1, 9)[..., None]; out[:h, :h] = np.asarray(q.filter(ImageFilter.GaussianBlur(1.2)), np.float32)[::-1] / 255 * (1 + .035 * w)
    q = Image.new("RGB", (h, h), (228, 222, 214)); d = ImageDraw.Draw(q)                # four small painted cards: sun, moon, mountain, heart
    for k, bg in enumerate(((236, 178, 92), (52, 62, 106), (214, 142, 120), (238, 224, 204))): x, y = (k % 2) * h // 2, (k // 2) * h // 2; e = h // 2; d.rectangle([x + 8, y + 8, x + e - 8, y + e - 8], fill=bg)
    [d.line([(128 + 58 * cos(t), 128 + 58 * sin(t)), (128 + 92 * cos(t), 128 + 92 * sin(t))], fill=(196, 74, 40), width=9) for t in np.arange(12) * pi / 6]; d.ellipse([80, 80, 176, 176], fill=(206, 84, 44)); d.ellipse([310, 60, 446, 196], fill=(238, 226, 178)); d.ellipse([350, 46, 474, 170], fill=(52, 62, 106)); [d.ellipse([x, y, x + 9, y + 9], fill=(238, 226, 178)) for x, y in ((300, 60), (440, 200), (460, 120), (420, 90))]
    d.polygon([(12, 470), (100, 330), (150, 400), (190, 350), (244, 470)], fill=(110, 60, 82)); d.ellipse([150, 280, 200, 330], fill=(250, 226, 160)); d.ellipse([320, 310, 390, 385], fill=(188, 40, 58)); d.ellipse([378, 310, 448, 385], fill=(188, 40, 58)); d.polygon([(326, 368), (442, 368), (384, 446)], fill=(188, 40, 58)); out[:h, h:] = np.asarray(q, np.float32)[::-1] / 255; return out

# ---------------------------------------------------------------- materials
def chair_relief(W_=1024, H_=512):
    """how the yellow vinyl is drawn in along its seams. Upper half: the shell, u from arm front to arm front, v up the inside, over the roll, down to the seam. Lower half: the seat, u round its edge, v from its foot to the middle"""
    from scipy.ndimage import gaussian_filter as gf
    r = np.random.default_rng(21); h = np.zeros((H_, W_)); M = H_ // 2; px, ps, pt = 1.42 / W_, .62 / (M * .92), .46 / (M * .92); u = np.arange(W_) + .5
    def pull(y0, sgn, n, reach, deep, w, base, per=False, where=None):       # tucks that start at a seam (row y0), run away from it (sgn) and fade; no two alike
        for _ in range(n):
            x = r.uniform(0, W_) if where is None else np.clip(r.normal(*where), 6, W_ - 6); L = reach * r.lognormal(0, .55); k = w * r.uniform(.6, 1.6); d = deep * r.uniform(.35, 1.25); bend = r.normal(0, 7); jj = np.arange(max(2, int(L * 2.4)))
            for j in jj:
                y = y0 + sgn * j
                if not base <= y < base + M: break
                t = j / L; dx = u - x - bend * t * t; dx = (dx + W_ / 2) % W_ - W_ / 2 if per else dx; h[y] += d * np.exp(-t * t * 1.6) * (1 - math.exp(-j / 1.5)) * (np.exp(-(dx / k) ** 2) - .55 * np.exp(-((dx - k * 1.5) / (k * 1.1)) ** 2))
    sy = lambda v: M + int(M * (.04 + .92 * v)); ty = lambda v: int(M * (.04 + .92 * v))
    pull(sy(.985), -1, 96, 15, .00075, 3.6, M); pull(sy(.66), 1, 30, 16, .0005, 5.5, M); pull(sy(.02), 1, 44, 24, .0008, 5, M)
    for c in (.31, .69): pull(sy(.70), 1, 13, 34, .0011, 6, M, where=(c * W_, 34)); pull(sy(.60), -1, 9, 60, .0009, 9, M, where=(c * W_, 40))      # the vinyl gathers where the round back turns into the arms
    pull(ty(.36), 1, 120, 13, .00075, 3.6, 0, True); pull(ty(.30), -1, 70, 8, .0005, 3.4, 0, True)
    for c in (.02, .72, .985, .70): pull(ty(.36), 1, 9, 40, .0012, 6, 0, True, where=(c * W_ % W_, 16))
    big = gf(r.normal(0, 1, (H_, W_)), (15, 26), mode="wrap"); h += big / np.abs(big).max() * .0014; fine = gf(r.normal(0, 1, (H_, W_)), (.8, 1.3), mode="wrap"); h += fine / fine.std() * .000010
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px); gy = np.gradient(h, axis=0); gy[M:] /= ps; gy[:M] /= pt; gx[M:, [0, -1]] = 0; flat = np.zeros(H_, bool); flat[int(M * .975):int(M * 1.03)] = True; gx[flat] = gy[flat] = 0; q = np.stack([-gx, -gy, np.ones_like(h)], -1); q /= np.linalg.norm(q, axis=-1, keepdims=True); return (q * .5 + .5).astype(np.float32)
yel = mat("vinyl_yellow", (.86, .585, .0025), .36, normal=image("creases", chair_relief(), True)); wht = mat("vinyl_white", (.74, .70, .60), .42, normal=image("grain", grain(), True), scale=9)
for m_, k_ in ((yel, 1.), (wht, .30)): [setattr(n.inputs["Strength"], "default_value", k_) for n in m_.node_tree.nodes if n.type == "NORMAL_MAP"]   # smooth vinyl: the grain only just breaks the highlight
lam = mat("laminate", (.62, .455, .265), .22); edge = mat("edge", (.80, .50, .008), .30); blk = mat("lacquer", (.010, .009, .010), .22); scr = mat("screen", rough=.28, image=image("screen", screen_art()))
fan = mat("straw", rough=.85, image=image("straw", straw_art())); sil = mat("silk", rough=.48, image=silk_img, two=True); prt = mat("print", rough=.8, image=image("print", atlas()), two=True)
met = mat("steel", (.62, .60, .57), .25, 1); glass = mat("jar_glass", (.86, .93, .92), .06, alpha=.22); cry = mat("crystal", (.92, .95, 1.), .05, alpha=.62, emit=(1, .82, .55, .0001)); mir = mat("mirror", (.80, .72, .60), .06, 1); gilt = mat("gilt", (.36, .19, .062), .45, .55)
vc, sat, leafy = vcol(), vcol("props_satin", .32), vcol("petals", .7, two=True)

# ---------------------------------------------------------------- helpers
class Soup:
    """many little painted shapes in one mesh; points in house metres"""
    def __init__(s): s.v, s.f, s.c, s.uv = [], [], [], []
    def add(s, v, f, col, uv=None): k = len(s.v); s.v += [(p[0], -p[2], p[1]) for p in v]; s.f += [tuple(i + k for i in q) for q in f]; s.c += [col] * len(f)
    def out(s, name, m, smooth=True):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); me.validate(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); at = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); a = np.ones((len(me.loops), 4), np.float32); k = 0
        for p, c in zip(me.polygons, s.c): a[p.loop_start:p.loop_start + p.loop_total, :3] = c
        a[:, :3] = np.where(a[:, :3] <= .0031308, a[:, :3] * 12.92, 1.055 * np.maximum(a[:, :3], 1e-6) ** (1 / 2.4) - .055); at.data.foreach_set("color_srgb", a.ravel()); smooth and me.shade_smooth(); me.materials.append(m); return o
def frame_(d):
    d = np.array(d, float); d /= np.linalg.norm(d); s = np.cross(d, (0, 1, 0) if abs(d[1]) < .95 else (1, 0, 0)); s /= np.linalg.norm(s); return d, s, np.cross(s, d)
def stem(S, pts, r, col, n=4, r1=None):
    pts = [np.array(p, float) for p in pts]; V = []
    for i, p in enumerate(pts): d, a, b = frame_(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); rr = r + ((r1 if r1 is not None else r) - r) * i / (len(pts) - 1); V += [p + rr * (cos(t) * a + sin(t) * b) for t in np.arange(n) * 2 * pi / n]
    S.add(V, [((i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n, i * n + k) for i in range(len(pts) - 1) for k in range(n)], col)
def petal(S, p, d, up, L, w, cup, col, tip=.35, lo=False):
    d = np.array(d, float); up = np.array(up, float); s = np.cross(d, up); s /= max(1e-6, np.linalg.norm(s)); V = []
    if lo: q = [np.array(p) + d * L * t + up * L * cup * t * t + s * w * k / 2 for t, k in ((0, 0), (.6, -1), (1, 0), (.6, 1))]; return S.add(q, [(0, 3, 2, 1)], col)
    for t, ww in ((0, .25), (.35, .8), (.7, 1), (1, tip)): c = np.array(p) + d * L * t + up * L * cup * t * t; V += [c - s * w * ww / 2, c + up * -.08 * w * ww, c + s * w * ww / 2]
    S.add(V, [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(3) for k in range(2)], col)
def bloom(S, p, d, R, cols, n=5, cup=.35, layers=1, eye=(.55, .30, .03), w=.75, lo=False):
    d, a, b = frame_(d); p = np.array(p, float)
    for l in range(layers):
        for k in range(n): t = 2 * pi * (k + .5 * l) / n + rng.normal(0, .08); q = cos(t) * a + sin(t) * b; e = .25 + .55 * l; dd = q * cos(e) + d * sin(e); petal(S, p + d * .004 * l, dd, d * cos(e) - q * sin(e), R * (1 - .18 * l) * rng.uniform(.9, 1.08), R * w, cup * rng.uniform(.6, 1.3), np.array(cols[rng.integers(len(cols))]) * rng.uniform(.85, 1.1), lo=lo)
    pebble(S, p + d * R * .12, R * .20, eye, lo=lo)
def pebble(S, p, r, col, sq=1., lo=False):
    if lo: return S.add([(p[0] + r * x, p[1] + r * y, p[2] + r * z) for x, y, z in ((1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 0, -1), (0, 1, 0), (0, -1, 0))], [(k, (k + 1) % 4, 4)[::-1] for k in range(4)] + [(k, (k + 1) % 4, 5) for k in range(4)], col)
    V = [(p[0] + r * cos(t) * sin(f), p[1] + r * sq * cos(f), p[2] + r * sin(t) * sin(f)) for f in (.02, .8, 1.57, 2.35, 3.12) for t in np.arange(6) * pi / 3]; S.add(V, [(i * 6 + k, i * 6 + (k + 1) % 6, i * 6 + 6 + (k + 1) % 6, i * 6 + 6 + k) for i in range(4) for k in range(6)], col)
def sheet_uv(o, u0, v0, u1, v1):
    d = o.data.uv_layers.active.data; a = np.zeros(len(d) * 2, np.float32); d.foreach_get("uv", a); a = a.reshape(-1, 2); a = (a - a.min(0)) / (np.ptp(a, 0) + 1e-6); a[:, 0] = u0 + a[:, 0] * (u1 - u0); a[:, 1] = v0 + a[:, 1] * (v1 - v0); d.foreach_set("uv", a.ravel())
def rumple(o, amp, f, seed=0):
    from mathutils import noise; n = [v.normal.copy() for v in o.data.vertices]
    for v, q in zip(o.data.vertices, n): p = v.co * f + Vector((seed, 2.7 * seed, 0)); v.co += q * amp * (1 - 2.2 * abs(noise.noise(p)) + .5 * noise.noise(p * 2.7))
    o.data.update(); return o

chair_a, chair_b = [], []
# ---------------------------------------------------------------- the yellow barrel chairs
def flat_uv(o):
    o.data.uv_layers or o.data.uv_layers.new(name="UVMap"); d = o.data.uv_layers.active.data; d.foreach_set("uv", np.full(len(d) * 2, .5, np.float32)); return o
def chair(x, z, ry):
    """local frame: front looks +z; built around the origin on the floor, then moved"""
    M = Matrix.Translation(P(x, F, z)) @ Matrix.Rotation(math.radians(ry), 4, "Z"); parts = []; N = 46
    # plan curve of the shell: straight arms, round back. returns point and outward direction
    def U(s, w=.265, back=.235, front=.235):
        a = abs(s); sg = 1 if s > 0 else -1; k = .36                                      # first k of each half is the round back
        if a < k: t = a / k * pi / 2; return Vector((sg * w * sin(t) ** .92, -back * cos(t) ** .92 - .02, 0)), Vector((sg * sin(t), -cos(t), 0)).normalized()
        t = (a - k) / (1 - k); return Vector((sg * (w + .012 * sin(pi * t) + .012 * t), -.02 + (front + .02) * t, 0)), Vector((sg, .05 * sg * 0, 0))
    crown = lambda s: 1 - ss(.04, .45, abs(s)); Hh = lambda s: .556 + .222 * crown(s) - .016 * ss(.72, 1, abs(s))   # a rounded crown that sweeps down to low arms
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); rows = []; lowI, lowO = .36, .325; colr = []
    # cross-section: up the inside, over the padded roll, down the outside
    for i in range(N + 1):
        s = -1 + 2 * i / N; p, n = U(s); p.y *= -1; n = Vector((n.x, -n.y, 0)); h = Hh(s); lean = .16 * (h - .556) + .020; row = []; T = .041 + .021 * crown(s)
        sec = [(0, lowI + (h - .045 - lowI) * q_, float(np.interp(q_, (0, .38, .76, 1), (0, .010, .012, .004)))) for q_ in np.linspace(0, 1, 11)] + [(-.004, h - .018, 0)] + [(T / 2 - (T / 2 + .006) * cos(t), h - .012 + .026 * sin(t), 0) for t in (.5, 1.1, 1.75, 2.4)] + [(T + .008, h - .030, 0), (T + .009, h - .058, 0), (T + .004, h - .078, 0), (T - .004, h - .082, 0), (T - .001, h - .092, 0), (T, lowO + (h - lowO) * .55, .004), (T - .010, lowO + (h - lowO) * .25, 0), (T - .022, lowO + .03, -.006), (T - .026, lowO, 0)]
        for o, y, puff in sec: k = (y - lowI) / (h - lowI); q = p + n * (o + (-puff if o < T * .4 else puff) + lean * max(0, k) * (1.0 if abs(s) < .5 else 1 - ss(.5, .95, abs(s)) * .8)); q.x *= 1 - .17 * float(ss(.53, .80, y)); row.append(bm.verts.new((q.x, q.y, y)))
        rows.append(row)
    vs_ = np.array([0.] + [(rows[N // 2][j + 1].co - rows[N // 2][j].co).length for j in range(20)]).cumsum(); vs_ /= vs_[-1]
    for i in range(N):
        for j in range(len(rows[0]) - 1): f = bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1])); f.material_index = 1 if j >= 20 else 0; [setattr(l[uv], "uv", (a * .035, l.vert.co.z) if j >= 20 else (a / N, .5 + .5 * (.04 + .92 * vs_[j + b]))) for l, a, b in zip(f.loops, (i, i + 1, i + 1, i), (0, 0, 1, 1))]
    for row in (rows[0], rows[-1]):                                                        # arm fronts, slightly pillowed
        c = sum((v.co for v in row), Vector()) / len(row); c.z -= .02; cv = bm.verts.new(c + Vector((0, -.012, 0))); mid = [bm.verts.new(v.co.lerp(c, .16) + Vector((0, -.010, 0))) for v in row]; L = len(row)
        for j in range(L): k = (j + 1) % L; f = bm.faces.new((row[j], row[k], mid[k], mid[j])); g = bm.faces.new((mid[j], mid[k], cv)); [setattr(l[uv], "uv", (.5, .5)) for q in (f, g) for l in q.loops]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("shell"); bm.to_mesh(me); me.shade_smooth(); me.materials.append(yel); me.materials.append(wht); o = bpy.data.objects.new("chair_shell", me); bpy.context.collection.objects.link(o); o = subsurf(o, 1); parts.append(o)
    piping = lambda pts, closed=False, r=.0045: parts.append(flat_uv(tube("piping", [(q[0], q[2], -q[1]) for q in pts], r, yel, 6, closed, res=2))); lo = [tuple(r[-1].co) for r in rows]; piping([(a, b, c + .004) for a, b, c in lo[::2]], r=.008); piping([tuple(r[20].co) for r in rows[::2]], r=.004)
    for row in (rows[0], rows[-1]): piping([(v.co.x, v.co.y - .004, v.co.z) for v in row[::2]] + [(row[-1].co.x, row[-1].co.y - .004, row[-1].co.z)])
    bm.free()
    # seat: a boxy cushion that follows the shell
    out = [U(s, .262, .232, .262)[0] for s in np.linspace(-1, 1, 34)]; out = [Vector((q.x, -q.y, 0)) for q in out]; a, b = out[-1], out[0]; out += [a.lerp(b, t) + Vector((0, -.018 * sin(pi * t), 0)) for t in np.linspace(.06, .94, 12)]; ctr = Vector((0, 0, 0)); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); prof = [(.90, .314), (.985, .320), (1., .336), (1., .372), (.988, .378), (1.002, .386), (1.004, .415), (.995, .436), (.97, .447), (.90, .456), (.76, .462), (.56, .462), (.34, .460), (.14, .459)]; R = [[bm.verts.new((q.x * k, q.y * k, y)) for q in out] for k, y in prof]; L = len(out); cv = bm.verts.new((0, 0, .459)); cb = bm.verts.new((0, 0, .314))
    for j in range(len(R) - 1): [bm.faces.new((R[j][i], R[j][(i + 1) % L], R[j + 1][(i + 1) % L], R[j + 1][i])) for i in range(L)]
    [bm.faces.new((R[-1][i], R[-1][(i + 1) % L], cv)) for i in range(L)]; [bm.faces.new((R[0][(i + 1) % L], R[0][i], cb)) for i in range(L)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); sl = np.array([0.] + [math.hypot((k1 - k0) * .25, y1 - y0) for (k0, y0), (k1, y1) in zip(prof, prof[1:])]).cumsum(); sl = np.r_[sl, sl[-1] + .035] / (sl[-1] + .035); bm.verts.index_update(); ix_ = {q: (j, i) for j, w_ in enumerate(R) for i, q in enumerate(w_)}; ix_[cv] = (len(R), None); ix_[cb] = (0, None)
    for f in bm.faces:
        I = [ix_[l.vert] for l in f.loops]; js = [i for _, i in I if i is not None]; hi = max(js) == L - 1 and min(js) == 0
        for l, (j, i) in zip(f.loops, I): l[uv].uv = ((sum((q + L if hi and q == 0 else q) for q in js) / len(js) if i is None else L if hi and i == 0 else i) / L, .5 * (.04 + .92 * sl[j]))
    parts.append(from_bm("seat", bm, yel)); piping([(q.x * 1.003, q.y * 1.003, .440) for q in out[33:] + out[:1]], r=.0045); piping([(q.x * 1.003, q.y * 1.003, .380) for q in out[33:] + out[:1]], r=.0045)
    # tapered white legs on casters
    for sx in (-1, 1):
        for sz in (-1, 1):
            a, b = np.array((sx * .185, .33, sz * .175)), np.array((sx * .238, .070, sz * .232)); S = Soup(); d = b - a; sx_, sz_ = np.array((1, 0, 0)), np.array((0, 0, 1)); V = []
            for t, w in ((0, .025), (.86, .0165), (.87, .0185), (1, .0185)): c = a + d * t; V += [c + w * (i * sx_ + j * sz_) for i, j in ((-1, -.55), (-.55, -1), (.55, -1), (1, -.55), (1, .55), (.55, 1), (-.55, 1), (-1, .55))]
            S.add(V, [(i * 8 + k, i * 8 + (k + 1) % 8, i * 8 + 8 + (k + 1) % 8, i * 8 + 8 + k) for i in range(3) for k in range(8)] + [tuple(range(24, 32))], (.72, .68, .58)); o = S.out("leg", sat); sharp(o, 30); parts.append(o)
            parts.append(tint(cyl("cast_stem", .010, .022, (b[0], .052, b[2]), vc, n=10, bevel=0), (.03, .03, .03), sat)); parts.append(tint(ball("cast", .025, (b[0] + .006 * sx, .027, b[2] + .004), vc, 2, (.8, 1, 1)), (.025, .024, .024), sat)); parts.append(tint(cyl("cast_hub", .009, .046, (b[0] + .006 * sx - .023, .027, b[2] + .004), vc, n=10, bevel=0, rz=-90), (.45, .40, .30), sat))
    for o in parts: o.matrix_world = M @ o.matrix_world
    return parts
for k, (x, z, r) in CH.items(): q = chair(x, z, r); k in "ab" and {"a": chair_a, "b": chair_b}[k].extend(q)

# ---------------------------------------------------------------- the table
def octa(R, y0, y1, m, name, bev=.004, inset=0):
    bm = bmesh.new(); V = [bm.verts.new((R * sin(pi / 4 * k), R * cos(pi / 4 * k), 0)) for k in range(8)]; f = bm.faces.new(V); r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, y1 - y0), verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=2, affect="EDGES"); uvbox(bm); o = from_bm(name, bm, m, (T0X, y0, T0Z), -3); return sharp(o)
octa(TR, TOP - .052, TOP - .003, edge, "table_edge", .006); octa(TR - .007, TOP - .02, TOP, lam, "table_top", .0025); octa(TR - .05, TOP - .075, TOP - .05, wht, "table_under", .003)
lathe("pedestal", [(0, F + .05), (.09, F + .05), (.075, F + .09), (.052, F + .16), (.046, F + .30), (.050, F + .52), (.075, F + .62), (.17, F + .665), (.18, F + .672), (0, F + .672)], (T0X, 0, T0Z), wht, 28)
for k in range(4):
    a = pi / 4 + k * pi / 2; dx, dz = cos(a), sin(a); tube("foot", [(T0X + dx * r, F + y, T0Z + dz * r) for r, y in ((.03, .11), (.13, .085), (.25, .052), (.33, .042))], .022, wht, 12); tint(ball("foot_cap", .024, (T0X + dx * .335, F + .024, T0Z + dz * .335), vc, 2), (.03, .03, .03), sat)

# what is on it (positions relative to the table)
tx, tz = lambda x: T0X + x, lambda z: T0Z + z
def mug(name, x, y, z, m, r=.040, h=.088, ry=0, handle=True, col=None, inside=(.16, .07, .025)):
    o = lathe(name, [(0, 0), (r * .80, 0), (r * .92, .004), (r, h * .3), (r, h - .003), (r - .002, h), (r - .005, h - .003), (r - .006, h * .6), (r * .8, .010), (0, .009)], (x, y, z), m, 28); q = [o]; tint(o, col or (.75, .72, .66), m)
    if handle: a = math.radians(ry); q.append(tint(tube(name + "_h", [(x + cos(a) * d, y + yy * h, z + sin(a) * d) for d, yy in ((r - .004, .80), (r + .022, .82), (r + .028, .5), (r + .018, .24), (r - .004, .22))], .0052, m, 8), col or (.75, .72, .66), m))
    if inside: q.append(tint(cyl(name + "_t", r - .006, .002, (x, y + h * .78, z), m, n=24, bevel=0), inside, sat))
    return q
# tea: pot, two cups on saucers
px, pz = tx(.04), tz(-.10)
pot = [tint(lathe("pot", [(0, 0), (.045, 0), (.050, .006), (.075, .035), (.082, .062), (.072, .092), (.045, .108), (.036, .110), (.034, .108), (.0, .108)], (px, TOP + .008, pz), sat, 32), (.055, .22, .20), sat), tint(lathe("lid", [(.038, .109), (.036, .116), (.018, .124), (.006, .127), (.006, .132), (.011, .138), (.010, .146), (0, .149)], (px, TOP + .008, pz), sat, 24), (.055, .22, .20), sat), tint(tube("spout", [(px + .066, TOP + .055, pz + .010), (px + .100, TOP + .072, pz + .016), (px + .118, TOP + .105, pz + .019), (px + .134, TOP + .122, pz + .021)], .0105, sat, 10), (.055, .22, .20), sat), tint(tube("pothandle", [(px - .050, TOP + .110, pz - .010), (px - .05, TOP + .165, pz - .008), (px, TOP + .200, pz), (px + .05, TOP + .165, pz + .008), (px + .050, TOP + .110, pz + .010)], .0055, sat, 8), (.34, .17, .06), sat)]
ix("teapot", *pot); tint(cyl("trivet", .085, .008, (px, TOP, pz), vc, n=32), (.36, .20, .09))
cups = {"cup_a": (tx(-.02), tz(-.36), (.70, .66, .58)), "cup_b": (tx(.36), tz(-.13), (.60, .28, .22))}
for n, (x, z, c) in cups.items(): tint(lathe(n + "_s", [(0, 0), (.035, 0), (.062, .009), (.064, .011), (.040, .006), (0, .005)], (x, TOP, z), sat, 32), c, sat); ix(n, *mug(n, x, TOP + .006, z, sat, .036, .062, 20 if n == "cup_a" else -60, True, c, (.30, .12, .02)))
# flowers in the red pot, in three loose bunches
fx, fz = tx(.17), tz(.27); tint(lathe("flowerpot", [(0, 0), (.040, 0), (.046, .004), (.066, .045), (.070, .080), (.062, .110), (.056, .122), (.058, .130), (.054, .131), (.051, .122), (.056, .090), (0, .088)], (fx, TOP, fz), sat, 32), (.42, .035, .035), sat)
def bunch(seed, base, n, cols):
    S = Soup(); r = np.random.default_rng(seed)
    for k in range(n):
        a = base + r.uniform(-.9, .9); lean = r.uniform(.12, .55); L = r.uniform(.17, .30); p0 = np.array((fx + .02 * cos(a), TOP + .09, fz + .02 * sin(a))); tip = p0 + np.array((cos(a) * L * lean, L * math.sqrt(1 - lean ** 2 * .7), sin(a) * L * lean)); mid = (p0 + tip) / 2 + np.array((cos(a), .2, sin(a))) * -.012; g = np.array((.10, .22, .05)) * r.uniform(.7, 1.2); stem(S, [p0, mid, tip], .0022, g, 5); kind = r.integers(3); d = np.array((cos(a) * lean, .9, sin(a) * lean)) + r.normal(0, .15, 3)
        if kind == 0: bloom(S, tip, d, .034, cols, 9, .15, 2, (.50, .24, .02), .42)
        elif kind == 1: bloom(S, tip, d, .030, cols, 6, .55, 3, cols[0], .95)
        else: bloom(S, tip, d, .024, cols, 5, .3, 1)
        for t in (.45, .7): q = p0 + (tip - p0) * t; b = r.uniform(0, 6.28); petal(S, q, np.array((cos(b) * .8, .5, sin(b) * .8)), (0, 1, 0), r.uniform(.035, .06), .016, -.5, g * 1.2, .05)
    for k in range(3): a = base + r.uniform(-1, 1); q = np.array((fx + .035 * cos(a), TOP + .115, fz + .035 * sin(a))); L = r.uniform(.16, .24); S_ = [q + np.array((cos(a) * t * L, .11 * sin(2.6 * t) - .10 * t * t, sin(a) * t * L)) for t in np.linspace(0, 1, 7)]; [S.add([S_[i] + np.array((-sin(a), 0, cos(a))) * w0, S_[i] - np.array((-sin(a), 0, cos(a))) * w0, S_[i + 1] - np.array((-sin(a), 0, cos(a))) * w1, S_[i + 1] + np.array((-sin(a), 0, cos(a))) * w1], [(0, 1, 2, 3)], (.09, .23, .07)) for i in range(6) for w0, w1 in [(.010 * sin(pi * (.15 + .8 * i / 6)), .010 * sin(pi * (.15 + .8 * (i + 1) / 6)))]]
    return S.out("bunch", leafy)
for i, cols in enumerate(([(.78, .26, .05), (.82, .40, .10)], [(.74, .22, .28), (.80, .45, .42)], [(.80, .72, .55), (.82, .62, .20)])): b = ix(f"bunch{i}", bunch(40 + i, i * 2.1 + .4, 6, cols)); pivot(b, fx, TOP + .09, fz)
# snips of stem, scissors
S = Soup(); [stem(S, [(tx(.02 + .03 * k), TOP + .003, tz(.33 + .02 * k)), (tx(.05 + .035 * k), TOP + .004, tz(.36 + .015 * (k % 2)))], .0022, (.10, .22, .05), 5) for k in range(4)]; bloom(S, (tx(-.05), TOP + .012, tz(.36)), (.3, .9, .2), .026, [(.78, .26, .05)], 6, .3, 2); S.out("snips", leafy)
sx, sz = tx(.08), tz(-.44)
for s in (-1, 1):
    a = math.radians(38 + 9 * s); d = np.array((cos(a), 0, sin(a))); n = np.array((-d[2], 0, d[0])); c = np.array((sx, TOP + .004 + .002 * (s > 0), sz)); S = Soup(); S.add([c - d * .008 - n * .005, c - d * .008 + n * .005, c + d * .075, c - d * .008 - n * .005 + (0, .002, 0), c - d * .008 + n * .005 + (0, .002, 0), c + d * .075 + (0, .001, 0)], [(3, 4, 5), (0, 2, 1), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], (1, 1, 1)); S.out("blade", met, False); h = c - d * .052 - n * .011 * s; tube("ring", [tuple(h + .018 * cos(t) * d + .012 * sin(t) * n) for t in np.arange(8) * pi / 4], .0032, met, 6, True); tube("shank", [tuple(c), tuple(c - d * .018 + n * s * .001), tuple(c - d * .034 - n * .011 * s)], .003, met, 6)
# papers, the shared drawing, pencils, little cards
paper = lambda n, x, z, w, h, ry, c=(.66, .63, .72), y=.0012: tint(grid(n, w, h, 8, 6, vc, (tx(x), TOP + y, tz(z)), ry, lambda a, b: (0, .0035 * abs(a / w) ** 2 * 4 * (1 if b > 0 else .3), 0), .0004), c)
MAIL = []
def mail(x, z, ry, y, c=(.80, .79, .77), w=.225, h=.103, win=True, stripe=None, tear=False):
    """a long envelope: flap seam, a clear window over grey print, a stamp mark; nothing on it can be read"""
    def B(a, b, w_, h_, dy, col): q = grid("mail", w_, h_, 6, 3, vc, (0, 0, 0), 0, lambda u, v: (0, .0022 * abs((u + a) / w * 2) ** 3 * (1 if v + b > 0 else .5), 0)); q.matrix_world = Matrix.Translation(P(tx(x), TOP + y + dy, tz(z))) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Translation(P(a, 0, b)); return tint(q, col)
    B(0, 0, w, h, 0, c); B(0, h * .5 - .001, w, .002, .0004, tuple(v * .72 for v in c))
    if win: B(-w * .20, h * .12, w * .40, h * .30, .0005, (.60, .61, .62)); [B(-w * .20 - w * .03 * k, h * (.05 + .075 * k), w * (.26 - .05 * k), .0022, .0009, (.22, .22, .25)) for k in range(3)]
    [B(-w * .33, -h * (.36 - .06 * k), w * (.20 - .06 * k), .0022, .0005, (.30, .31, .40)) for k in range(2)]
    if stripe: B(w * .36, -h * .28, w * .15, h * .26, .0005, stripe)
mail(.300, -.405, 24, .0012); mail(.318, -.392, 33, .0034, (.70, .69, .76), stripe=(.12, .20, .42)); mail(.345, -.352, 47, .0058, (.82, .80, .76), .205, .098, stripe=(.55, .10, .08)); mail(.395, .325, -38, .0012, (.78, .77, .75)); mail(.372, .345, -22, .0036, (.62, .50, .34), .20, .125, False)
paper("receipt", -.055, -.245, .058, .165, -14, (.80, .79, .77)); paper("slip", .175, -.505, .075, .05, 8, (.80, .70, .28))
dr = grid("drawing", .30, .215, 8, 6, mat("sheet", (.86, .85, .80), .85), (tx(-.27), TOP + .0015, tz(-.24)), 38, lambda a, b: (0, .004 * (abs(a / .15) ** 3) * (b > 0), 0)); ix("drawing", dr)
for i, (x, z, r, c) in enumerate(((-.42, -.05, 70, (.55, .06, .05)), (-.40, -.09, 82, (.045, .045, .055)), (-.385, .01, 40, (.62, .34, .03)))): ry = math.radians(r); a = np.array((tx(x), TOP + .0045, tz(z))); d = np.array((cos(ry), 0, sin(ry))); S = Soup(); stem(S, [a, a + d * .13], .0038, c, 6); stem(S, [a + d * .13, a + d * .146], .0038, (.62, .42, .24), 6, .0012); stem(S, [a + d * .146, a + d * .150], .0012, c, 6, .0003); stem(S, [a, a - d * .008], .0038, (.50, .20, .18), 6, .003); q = S.out("pencil", vc); i < 2 and pivot(ix(f"pencil{i}", q), *(a + d * .150))
for i, (x, z, r) in enumerate(((-.36, .24, 12), (-.29, .27, -18), (-.40, .30, 40), (-.31, .345, 5))): c = grid("card", .062, .062, 1, 1, prt, (tx(x), TOP + .0015 + .0012 * i, tz(z)), r); sheet_uv(c, .5 + .25 * (i % 2), .25 * (1 - i // 2), .75 + .25 * (i % 2), .25 + .25 * (1 - i // 2))
# banana, clementines, two jars, white mug, red mug, the patterned pouch
S = Soup(); bp = [np.array((tx(.235) + .085 * cos(t), TOP + .021 + .004 * abs(t - 1.57), tz(-.265) + .085 * sin(t) * .8)) for t in np.linspace(.35, 2.55, 11)]; R_ = [.005, .010, .0155, .0175, .018, .018, .0175, .016, .012, .007, .0045]
V = []
for i, p in enumerate(bp): d, a, b = frame_(bp[min(i + 1, 10)] - bp[max(i - 1, 0)]); V += [p + R_[i] * (cos(t) * a + sin(t) * b) for t in np.arange(12) * 2 * pi / 12]
for i in range(10): S.add(V[i * 12:i * 12 + 24], [(12 + k, 12 + (k + 1) % 12, (k + 1) % 12, k) for k in range(12)], (.80, .55, .035) if 0 < i < 9 else (.16, .10, .035))
S.out("banana", sat)
tint(lathe("bowl", [(0, 0), (.045, 0), (.05, .006), (.085, .035), (.098, .055), (.095, .056), (.080, .038), (.045, .012), (0, .010)], (tx(.42), TOP, tz(.13)), sat, 36), (.52, .60, .58), sat)
for i, (x, z, y) in enumerate(((-.035, .01, .038), (.032, .028, .038), (.012, -.038, .038), (.002, .004, .078))): tint(ball("clem", .032, (tx(.42) + x, TOP + y, tz(.13) + z), sat, 3, (1, .88, 1)), (.75, .23, .02), sat); tint(ball("clem_b", .004, (tx(.42) + x, TOP + y + .027, tz(.13) + z), vc, 1), (.12, .18, .04))
for x, z, c in ((-.37, .10, (.10, .02, .035)), (-.445, .17, (.42, .16, .02))):
    lathe("jar", [(0, 0), (.032, 0), (.036, .004), (.037, .02), (.037, .072), (.031, .080), (.031, .088)], (tx(x), TOP, tz(z)), glass, 28); tint(cyl("jam", .0335, .060, (tx(x), TOP + .005, tz(z)), sat, n=24), c, sat); cyl("jarlid", .0335, .014, (tx(x), TOP + .083, tz(z)), met, n=32, bevel=.002)
mug("wmug", tx(-.20), TOP, tz(-.03), sat, .042, .095, 130, True, (.76, .73, .67)); mug("rmug", tx(-.005), TOP, tz(.485), sat, .038, .085, 200, True, (.44, .035, .035))
# what piles up in the middle: a ribbed green squash, a tub with a lid, a pill bottle, a sauce bottle, a crumpled snack bag, crumbs
def squash(x, z, r=.070):
    o = lathe("squash", [(0, .012), (r * .45, 0), (r * .85, r * .22), (r, r * .62), (r * .92, r * 1.02), (r * .55, r * 1.24), (r * .16, r * 1.20), (0, r * 1.14)], (tx(x), TOP, tz(z)), sat, 48); v = np.array([q.co for q in o.data.vertices]); a = np.arctan2(v[:, 1], v[:, 0]); h = v[:, 2] / r; f = 1 - .075 * np.abs(np.cos(a * 5 + .15 * np.sin(h * 3))) ** 5; [setattr(q, "co", (c[0] * k, c[1] * k * 1.03, c[2])) for q, c, k in zip(o.data.vertices, v, f)]
    co = o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER") if not o.data.color_attributes.get("Col") else o.data.color_attributes["Col"]; li = np.array([l.vertex_index for l in o.data.loops]); g = np.clip((np.abs(np.cos(a * 5)) ** 5) * .8 + .35 * np.sin(a * 23 + h * 14) * np.sin(h * 31 + a * 3), 0, 1)[li, None]; c = np.array((.050, .085, .035)) * (1 - g) + np.array((.20, .22, .085)) * g; c = np.where((np.sin(a[li] - 1) > .55)[:, None] & (h[li, None] < .7), c * .4 + np.array((.36, .17, .03)) * .6, c); co.data.foreach_set("color", np.c_[c, np.ones(len(c))].astype(np.float32).ravel()); return o
squash(.012, .345, .084); stem(S := Soup(), [(tx(.012), TOP + .094, tz(.345)), (tx(.016), TOP + .108, tz(.343)), (tx(.028), TOP + .118, tz(.337))], .0075, (.20, .17, .08), 7, .0055); S.out("squash_stem", vc)
def label(x, z, r, y, h, c, bands=(), n=30): tint(cyl("label", r, h, (tx(x), TOP + y, tz(z)), sat, n=n, bevel=0), c, sat); [tint(cyl("label", r + .0002, h * hh, (tx(x), TOP + y + h * yy, tz(z)), sat, n=n, bevel=0), cc, sat) for yy, hh, cc in bands]
x, z = -.480, -.190; tint(lathe("tub", [(0, 0), (.040, 0), (.043, .004), (.049, .086), (.050, .090), (0, .090)], (tx(x), TOP, tz(z)), sat, 40), (.80, .79, .75), sat); tint(lathe("tub_lid", [(.0505, .082), (.0525, .083), (.0530, .095), (.0515, .099), (.047, .0985), (.045, .096), (0, .096)], (tx(x), TOP, tz(z)), sat, 40), (.84, .83, .80), sat)
tint(lathe("tub_band", [(.0438, .012), (.0482, .066)], (tx(x), TOP, tz(z)), sat, 40), (.72, .69, .60), sat); tint(lathe("tub_band", [(.0441, .014), (.0452, .026)], (tx(x), TOP, tz(z)), sat, 40), (.20, .07, .12), sat); [tint(ball("berry", .010, (tx(x) + .0462 * cos(a), TOP + yy, tz(z) + .0462 * sin(a)), sat, 2, (1, 1, 1)), cc, sat) for a, yy, cc in ((-1.55, .036, (.05, .05, .14)), (-1.25, .034, (.32, .03, .05)), (-1.85, .040, (.30, .03, .04)), (.9, .036, (.05, .05, .14)), (1.25, .038, (.32, .03, .05)))]
x, z = -.105, .235; tint(lathe("pills", [(0, 0), (.024, 0), (.0255, .003), (.0255, .062), (.020, .071), (.0165, .073), (.0165, .076), (0, .076)], (tx(x), TOP, tz(z)), sat, 28), (.80, .80, .78), sat); tint(lathe("pills_cap", [(.0190, .075), (.0195, .077), (.0192, .094), (.0175, .096), (0, .096)], (tx(x), TOP, tz(z)), sat, 28), (.78, .78, .76), sat); label(x, z, .0257, .012, .042, (.74, .75, .70), ((0, .30, (.16, .34, .10)), (.62, .10, (.20, .22, .20)), (.80, .06, (.30, .32, .30))))
x, z = -.080, .085; tint(lathe("sauce", [(0, 0), (.021, 0), (.023, .003), (.023, .085), (.016, .102), (.0095, .118), (.009, .130), (0, .130)], (tx(x), TOP, tz(z)), sat, 26), (.32, .030, .012), sat); tint(cyl("sauce_cap", .0105, .024, (tx(x), TOP + .128, tz(z)), sat, n=18, bevel=.002), (.09, .22, .07), sat); label(x, z, .0233, .022, .048, (.76, .70, .52), ((.06, .10, (.42, .05, .03)), (.42, .30, (.42, .05, .03)), (.86, .07, (.10, .20, .06))))
def snack(x, z, ry, w=.150, h=.115):      # foil-lined paper bag, half empty, lying on its side; folded edge, soft dents
    o = grid("snack", w, h, 26, 20, vc, (0, 0, 0), 0); q = [o]; n1 = fbm(21, 27, 4, 3, 71); n2 = fbm(21, 27, 9, 2, 72); v = np.array([k.co for k in o.data.vertices]); u, t = v[:, 0] / w * 2, v[:, 1] / h * 2; i = np.clip(((u + 1) * 13).round().astype(int), 0, 26); j = np.clip(((t + 1) * 10).round().astype(int), 0, 20); e = np.clip((1 - np.abs(u) ** 6) * (1 - np.abs(t) ** 4), 0, 1); y = .002 + e ** .7 * (.036 + .005 * n1[j, i] + .0022 * n2[j, i] + .0018 * np.sin(u * 26 + 3 * t)) * (1 - .45 * np.clip(u, 0, 1)); v[:, 2] = np.maximum(y, .0015); v[:, 0] += .004 * n2[j, i]; v[:, 1] *= 1 - .10 * np.abs(u) ** 3; [setattr(k, "co", c) for k, c in zip(o.data.vertices, v)]
    co = tint(o, (.5, .3, .2)).data.color_attributes["Col"]; li = np.array([l.vertex_index for l in o.data.loops]); a, b = u[li, None], t[li, None]; c = np.where(np.abs(a) > .86, (.62, .60, .56), np.where(np.abs(b + .1) < .34, (.70, .58, .40), (.44, .16, .055))); c = np.where((np.hypot(a - .25, b + .1) < .27), (.30, .16, .06), c); co.data.foreach_set("color", np.c_[c * (1 + .12 * n1[j, i][li, None]), np.ones(len(c))].astype(np.float32).ravel()); o.matrix_world = Matrix.Translation(P(tx(x), TOP + .0004, tz(z))) @ Matrix.Rotation(math.radians(ry), 4, "Z"); return o
snack(.215, .075, 28)
for x, z, s, c in [(.02 + rng.normal(0, .16), -.05 + rng.normal(0, .20), rng.uniform(.0009, .0024), ((.42, .24, .09), (.55, .38, .18), (.20, .10, .04))[rng.integers(3)]) for _ in range(12)]: math.hypot(x + .27, z + .24) > .17 and tint(ball("crumb", s, (tx(x), TOP + s * .55, tz(z)), vc, 1, (1.2, .7, .9), rng.uniform(0, 360)), c)
tint(cyl("cork", .011, .028, (tx(-.300), TOP + .011, tz(-.420)), vc, n=12, rz=90, base=False), (.42, .27, .14)); tint(tube("band", [(tx(-.20) + .024 * cos(t) * (1 + .3 * sin(2 * t)), TOP + .0016, tz(-.47) + .019 * sin(t)) for t in np.arange(12) * pi / 6], .0010, vc, 5, True, res=2), (.50, .22, .08))
def pouch(x, z, ry, L=.30, nu=30, nv=24):
    """a long soft bag lying open: a sagging tube, slit along the top, with a metal zip on each lip"""
    n1, n2 = fbm(nv + 1, nu + 1, 3, 3, 51), fbm(nv + 1, nu + 1, 7, 2, 52); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); R = []; Q = Matrix.Rotation(math.radians(ry), 4, "Z")
    for i in range(nu + 1):
        u = 2 * i / nu - 1; e = 1 - abs(u) ** 5 * .45; W, H = .068 * e, .098 * (1 - abs(u) ** 6 * .30) * (1 - .24 * cos(u * pi / 2) ** 2 + .05 * sin(5 * u)); g = .60 * cos(u * pi / 2) ** .8 + .04; row = []
        for j in range(nv + 1):
            a = pi / 2 + g + (2 * pi - 2 * g) * j / nv; c, k = cos(a), sin(a); sq = lambda v: math.copysign(abs(v) ** .72, v); f = .5 + .5 * k; px_ = W * sq(c) * (1 + .10 * (1 - f)) + .010 * f * sin(4 * u + 1) + .005 * n1[j, i]; py_ = max(.0015, H * (.5 + .5 * sq(k)) + (.006 * n1[j, i] + .003 * n2[j, i]) * min(1, f * 3)); row.append(bm.verts.new((u * L / 2 + .004 * n2[j, i] * f, px_, py_)))
        R.append(row)
    for i in range(nu):
        for j in range(nv): f = bm.faces.new((R[i][j], R[i + 1][j], R[i + 1][j + 1], R[i][j + 1])); [setattr(l[uv], "uv", (.52 + .46 * a / nu, .52 + .46 * b / nv)) for l, a, b in zip(f.loops, (i, i + 1, i + 1, i), (j, j, j + 1, j + 1))]
    for row in (R[0], R[-1]): f = bm.faces.new(row); [setattr(l[uv], "uv", (.55 + .3 * k / nv, .55)) for k, l in enumerate(f.loops)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); lips = [[tuple(r_[k].co) for r_ in R[::3]] for k in (0, nv)]; o = from_bm("pouch", bm, prt, (x, TOP + .001, z), ry); w = lambda p: (lambda v: (x + v.x, TOP + .003 + v.z, z - v.y))(Q @ Vector(p)); [tube("zip", [w(p) for p in q], .0024, met, 6, res=3) for q in lips]
    tint(ball("pouch_in", .1, (x, TOP + .030, z), vc, 3, (1.25, .22, .46), ry), (.012, .010, .012)); return o
pouch(tx(-.25), tz(.43), 16)
# the heap at the window side: everything pushed together, one thing resting on the next
X.sack("bag", .125, .150, .075, (tx(.062), TOP + .0005, tz(.172)), (.62, .36, .22), sat, 5, 24, .72, ((.20, .10, .06), .16, .56, 3.5, 5.6), 44, 24, 5, 7)
X.crumple("bagfill", .036, (tx(.066), TOP + .108, tz(.172)), (.66, .55, .40), vc, 6, 3, (1.15, .7, .8)); X.cloth_heap("scarfheap", .25, .13, .062, (tx(-.170), TOP + .001, tz(.482)), (.022, .020, .026), vc, 8, -20)
X.crumple("onion", .040, (tx(-.098), TOP, tz(.322)), (.30, .030, .045), sat, 9, 3, (1.05, .92, 1), 60, .05); X.tangle("strap", tx(-.36), TOP + .003, tz(.352), .034, 2.4, .0030, (.020, .018, .022), sat, 4, ((tx(-.42), TOP + .004, tz(.30)), (tx(-.455), TOP + .003, tz(.27))))
X.sheaf("sheet", (tx(.215), TOP + .0012, tz(.425)), (.205, .285), 5, vc, 21, 62, ((.80, .79, .77), (.72, .74, .80), (.80, .77, .68)), .0012, 13, .020, .016, lines=5)
def leaning(name, x, y, z, w, h, ry, tilt, c, bow=.006): o = tint(grid(name, w, h, 8, 6, vc, (0, 0, 0), 0, lambda a, b: (0, bow * math.cos(a / w * 3) + bow * .8 * math.sin(b / h * 4 + 1), 0), .0004), c); o.matrix_world = Matrix.Translation(P(tx(x), TOP + y, tz(z))) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X"); return o
leaning("sheet", -.045, .066, .462, .215, .150, 172, 34, (.80, .80, .79)); leaning("sheet", .010, .078, .478, .200, .120, 158, 40, (.70, .73, .80)); leaning("sheet", -.235, .101, .425, .215, .105, 24, 5, (.82, .81, .78), .004); leaning("card", .105, .046, .470, .110, .085, 150, 62, (.46, .30, .17), .002)
X.spun(tint(box("folder", .036, .135, .009, (0, 0, 0), vc, bevel=.002, seg=1), (.60, .060, .015)), tx(.060), TOP + .002, tz(.520), 14, -14, 5)
X.sheaf("sheet", (tx(.125), TOP + .0006, tz(-.415)), (.145, .205), 3, vc, 23, 52, ((.70, .67, .77), (.78, .77, .79)), .0008, 9, .012, .008, lines=5); X.crumple("napkin", .030, (tx(.305), TOP, tz(-.030)), (.78, .76, .72), vc, 24, 3, (1.2, .75, 1))
for q, (x, z, w) in enumerate(((-.115, -.455, .036), (.245, -.150, .033), (-.330, -.090, .040))):      # where wet cups stood: a broken ring, hardly darker than the top
    g = np.random.default_rng(90 + q)
    for j in range(5): a0 = g.uniform(0, 6.28); L_ = g.uniform(.5, 1.5); hw = g.uniform(.0008, .0024); A_ = np.linspace(a0, a0 + L_, 8); me = bpy.data.meshes.new("ring"); me.from_pydata([tuple(P(tx(x) + (w + s_ * hw * sin(pi * t)) * cos(b), TOP + .0004, tz(z) + (w + s_ * hw * sin(pi * t)) * sin(b))) for t, b in zip(np.linspace(0, 1, 8), A_) for s_ in (-1, 1)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(7)]); o = bpy.data.objects.new("ring", me); bpy.context.collection.objects.link(o); me.polygons[0].normal.z < 0 and me.flip_normals(); tint(o, (.40, .275, .15), vc)

# things left on chairs: her canvas tote (settled with a cloth sim) and the folded green quilt
def tote():
    """a soft bag with something small in it, dropped on the seat; bag and both straps are one cloth"""
    cx, cz, ry = CH["b"]; w, h, nx, ny, ns = .40, .33, 30, 26, 28; V, Fc, T_ = [], [], []; tab = {}; rg = np.random.default_rng(12); n1 = [fbm(ny + 1, nx + 1, 4, 3, 60 + q) for q in (0, 1)]; dx = w / nx
    for side in (0, 1):
        sg = 1 if side else -1
        for j in range(ny + 1):
            for i in range(nx + 1):
                if side and (i in (0, nx) or j == 0): tab[1, i, j] = tab[0, i, j]; continue
                y = j / ny * h; d = .060 * min(1, y / .07) ** .5 * max(0, sin(pi * i / nx)) ** .6 * (1 - .35 * j / ny); tab[side, i, j] = len(V); V.append(((i / nx - .5) * w * .74, y, sg * d + .020 * sin(17 * i / nx + 2.2 * y / h + .8 * side) * sin(pi * i / nx) ** 2 * min(1, y / .10) + .010 * n1[side][j, i]))
        for j in range(ny):
            for i in range(nx): q = (tab[side, i, j], tab[side, i + 1, j], tab[side, i + 1, j + 1], tab[side, i, j + 1]); Fc.append(q if side else q[::-1]); T_.append((side, [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)] if side else [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)]))
        c0, c1 = 8, 22; prev = [tab[side, c0 + k - 1, ny] for k in range(3)]; end = [tab[side, c1 + 1 - k, ny] for k in range(3)]; X0, X1 = (c0 / nx - .5) * w * .74, (c1 / nx - .5) * w * .74; zz = V[prev[1]][2]
        for q in range(1, ns + 1):                                                            # a strap: three points wide, up and over, sewn to the rim
            t = pi * q / ns; mx, my, r_ = (X0 + X1) / 2, h, (X1 - X0) / 2; c_, s_ = -cos(t), sin(t); cur = end if q == ns else [len(V) + k for k in range(3)]
            if q < ns: V.extend([(mx + (r_ + dx * (1 - k)) * c_, my + (.165 + dx * (1 - k)) * s_, zz + sg * (.012 * s_ + .02 * s_ * side)) for k in range(3)])
            for k in range(2): f = (prev[k], prev[k + 1], cur[k + 1], cur[k]); Fc.append(f if side else f[::-1]); T_.append((side, None))
            prev = cur
    me = bpy.data.meshes.new("tote"); me.from_pydata(V, [], Fc); uv = me.uv_layers.new(name="UVMap")
    for f, (side, q) in zip(me.polygons, T_):
        for m, li in enumerate(f.loop_indices): uv.data[li].uv = (.02 + .46 * q[m][0] / nx, .02 + .46 * q[m][1] / ny) if q else (.06 + .02 * (m in (1, 2)), .06 + .02 * (m > 1))
    o = bpy.data.objects.new("tote", me); bpy.context.collection.objects.link(o); o.data.materials.append(prt); fr_ = np.array((sin(math.radians(ry)), cos(math.radians(ry)))); ox, oz = np.array((cx, cz)) - fr_ * .13; M = Matrix.Translation(P(ox, F + .510, oz)) @ Matrix.Rotation(math.radians(ry - 12), 4, "Z"); o.matrix_world = M @ Matrix.Rotation(math.radians(140), 4, "X")
    S = bpy.context.scene; W0 = P(cx, F, cz); cols = [q for q in S.objects if q.type == "MESH" and (q.name.startswith("chair_shell") or q.name.startswith("seat")) and (q.matrix_world.translation - W0).length < .1]; inner = ball("inner", .055, (ox + fr_[0] * .085, F + .527, oz + fr_[1] * .085), None, 3, (1.5, .80, .9), ry); cols.append(inner)
    for q in cols: q.modifiers.new("col", "COLLISION"); q.collision.thickness_outer = .004; q.collision.cloth_friction = 12
    cs = o.modifiers.new("c", "CLOTH"); st = cs.settings; st.quality = 7; st.mass = .12; st.tension_stiffness = st.compression_stiffness = 9; st.shear_stiffness = 3; st.bending_stiffness = .06; st.air_damping = 1.6; c2 = cs.collision_settings; c2.collision_quality = 3; c2.distance_min = .004; c2.use_self_collision = True; c2.self_distance_min = .0035; c2.self_friction = 6; END = 70; S.frame_start = 1; S.frame_end = END; cs.point_cache.frame_end = END
    for f in range(1, END + 1): S.frame_set(f)
    me2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me2; [q.modifiers.clear() for q in cols]; bpy.data.objects.remove(inner); S.frame_set(1); me2.shade_smooth(); H_ = [(o.matrix_world @ v.co) for v in o.data.vertices]; log("tote low/high above floor", round(min(v.z for v in H_) - F, 3), round(max(v.z for v in H_) - F, 3)); return ix("tote", o)
tote()
cx, cz, ry = CH["c"]
for k in range(3): q = box("quilt", .40 - .012 * k, .034, .33 - .01 * k, (cx + .02 * k * .5, F + .472 + .030 * k, cz + .01), prt, ry=ry + 6 + 2 * k, bevel=.015, seg=2); q = subsurf(q, 1); rumple(q, .004, 14, k); sheet_uv(q, .02, .52, .48, .98)

for k, q in (("a", chair_a), ("b", chair_b)): pivot(ix("chair_" + k, *q), CH[k][0], F, CH[k][1])

# ---------------------------------------------------------------- the giant pleated fan on the east wall
WX = -.07; fy, fz_ = 1.50, 4.66; NP, Rf = 68, .765; a0, a1 = math.radians(-138), math.radians(128); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); rows = []   # angle from straight up, + towards the south corner
radii = (.030, .12, .28, .46, .62, 1.)
for i in range(NP * 2 + 1):
    t = a0 + (a1 - a0) * i / (NP * 2); R = Rf + (.010 if i % 2 else -.004) + rng.normal(0, .006); row = []
    for q in radii: r = q if q < 1 else R; dep = .014 + .018 * (r / Rf) + (.036 * (r / Rf) ** .8 if i % 2 else 0) + .012 * sin(t * 2.3 + 1) * r; row.append(bm.verts.new((WX - dep, -(fz_ + r * sin(t)), fy + r * cos(t))))
    rows.append(row)
for i in range(NP * 2):
    for j in range(len(radii) - 1):
        f = bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1])); [setattr(l[uv], "uv", ((a * .11) % 40, b)) for l, a, b in zip(f.loops, (i, i + 1, i + 1, i), (j / 5, j / 5, (j + 1) / 5, (j + 1) / 5))]
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
if sum(f.normal.x for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
fo = from_bm("fan", bm, fan, smooth=False); fr = Soup()
for i in range(170): t = rng.uniform(a0, a1); r = Rf - .01; L = rng.uniform(.012, .045); dt = rng.normal(0, .02); x = WX - .04 - rng.uniform(0, .03); fr.add([(x, fy + r * cos(t), fz_ + r * sin(t)), (x - .001, fy + r * cos(t + .003), fz_ + r * sin(t + .003)), (x - .004, fy + (r + L) * cos(t + dt), fz_ + (r + L) * sin(t + dt))], [(0, 1, 2), (0, 2, 1)], (.52, .31, .12))
hub = [tint(tube("fan_grip", [(WX - .035, fy + .01, fz_), (WX - .042, fy - .12, fz_ + .004), (WX - .040, fy - .26, fz_ + .010)], .025, vc, 14), (.58, .47, .31)), tint(tube("fan_bind", [(WX - .038 - .027 * cos(t), fy - .06 - .013 * t / 6.28, fz_ + .003 + .027 * sin(t)) for t in np.linspace(0, 50, 100)], .0040, vc, 5, res=2), (.66, .60, .48)), tint(ball("fan_hub", .032, (WX - .040, fy + .004, fz_), vc, 3, (.8, 1, 1)), (.50, .32, .15))]
for i in range(70): a, b = rng.normal(0, .017, 2); fr.add([(WX - .040 + a * .6, fy - .25, fz_ + .009 + b), (WX - .040 + a * .6, fy - .25, fz_ + .012 + b), (WX - .042 + a, fy - .32 - rng.uniform(0, .05), fz_ + .016 + b * 1.6)], [(0, 1, 2), (0, 2, 1)], (.62, .50, .32))
ix("fan", fo, fr.out("fan_fray", vc), *hub); pivot(bpy.data.objects["fan"], WX, fy + .80, fz_)
tube("fan_string", [(WX - .012, fy + .735, fz_ + .02), (WX - .010, fy + .83, fz_ + .006), (WX - .012, fy + .86, fz_), (WX - .010, fy + .83, fz_ - .006), (WX - .012, fy + .735, fz_ - .02)], .0018, tint and mat("string", (.45, .38, .28), .9), 5); cyl("nail", .004, .02, (WX, fy + .858, fz_), met, n=10, rz=90, bevel=0)

# ---------------------------------------------------------------- the flower corner: pink stand, aqua picket box, dried flowers, small shrine
ax, az, ay = -.33, 5.24, .82
tint(lathe("stand", [(0, F), (.115, F), (.12, F + .012), (.105, F + .03), (.045, F + .055), (.028, F + .10), (.024, F + .20), (.038, F + .26), (.026, F + .32), (.022, F + .46), (.036, F + .54), (.060, ay - .045), (.20, ay - .030), (.212, ay - .022), (.215, ay - .010), (.208, ay - .001), (.0, ay)], (ax, 0, az), sat, 40), (.70, .42, .43), sat); tint(lathe("stand_rim", [(.2135, ay - .016), (.219, ay - .012), (.219, ay - .004), (.2135, ay)], (ax, 0, az), sat, 40), (.76, .70, .66), sat)
bx, bz = ax + .065, az + .035; aqua = (.32, .57, .49)
for i in range(6):
    for s in (0, 1):
        o = (i / 5 - .5) * .17; [tint(box("picket", .011, .20 + .012 * (i % 2), .011, p, vc, bevel=.002), np.array(aqua) * rng.uniform(.85, 1.1)) for p in ((bx + o, ay, bz + (s - .5) * .17), (bx + (s - .5) * .17, ay, bz + o))]
for y in (.02, .15): [tint(box("rail", *d, p, vc, bevel=.002), aqua) for d, p in (((.18, .014, .007), (bx, ay + y, bz - .092)), ((.18, .014, .007), (bx, ay + y, bz + .092)), ((.007, .014, .18), (bx - .092, ay + y, bz)), ((.007, .014, .18), (bx + .092, ay + y, bz)))]
tint(cyl("pail", .060, .17, (bx, ay, bz), vc, r2=.07, n=20), (.30, .36, .33)); S = Soup()
for k in range(46):
    a, l = rng.uniform(0, 6.28), rng.uniform(.10, .62); L = rng.uniform(.26, .44); p0 = np.array((bx + .03 * cos(a), ay + .12, bz + .03 * sin(a))); tip = p0 + np.array((cos(a) * l * L, L, sin(a) * l * L)); tip[0] = min(tip[0], -.095); tip[2] = min(tip[2], 5.505); m_ = (p0 + tip) / 2 + rng.normal(0, .012, 3); m_[0] = min(m_[0], -.095); m_[2] = min(m_[2], 5.505); g = np.array((.24, .25, .17)) * rng.uniform(.7, 1.3); stem(S, [p0, m_, tip], .0014, g, 3)
    for j in range(rng.integers(3, 7)):
        t = rng.uniform(.55, 1.); b = p0 + (tip - p0) * t; e = b + np.array((rng.normal(0, .035), rng.uniform(.01, .05), rng.normal(0, .035))); e[0] = min(e[0], -.09); e[2] = min(e[2], 5.51); stem(S, [b, e], .0009, g, 3); c = [(.62, .58, .55), (.46, .36, .46), (.60, .46, .50), (.66, .64, .56), (.60, .42, .10)][rng.choice(5, p=[.32, .24, .18, .2, .06])]
        if rng.random() < .55: bloom(S, e, rng.normal(0, .6, 3) + (0, .8, 0), rng.uniform(.010, .017), [c], 5, .4, 1, (.35, .28, .12), .9, True)
        else: pebble(S, e, rng.uniform(.004, .007), c, 1., True)
S.out("dried", leafy)
# the shrine: a painted arch with a pale quiet figure inside, a candle in front
nx_, nz_ = ax - .10, az - .05; ry = 205
def arch(w, h, d, m, col, z0, name):
    bm = bmesh.new(); pts = [(-w / 2, 0), (w / 2, 0)] + [(w / 2 * cos(t), h - w / 2 + w / 2 * sin(t) * 1.15) for t in np.linspace(0, pi, 15)]; f = bm.faces.new([bm.verts.new((x, -z0, y)) for x, y in pts]); r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, d, 0), verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.0015, segments=1, affect="EDGES"); uvbox(bm); return tint(sharp(from_bm(name, bm, m, (nx_, ay + .035, nz_), ry)), col, m)
arch(.118, .165, .020, sat, (.72, .52, .40), .0, "arch0"); arch(.100, .148, .010, sat, (.44, .03, .06), .008, "arch1"); arch(.074, .120, .006, sat, (.62, .16, .20), .013, "arch2"); tint(box("plinth", .125, .035, .07, (nx_, ay, nz_), sat, ry=ry, bevel=.004), (.78, .72, .62), sat)
Q = Matrix.Rotation(math.radians(ry), 4, "Z"); f_ = lambda x, y, z: (lambda v: (nx_ + v.x, ay + .035 + y, nz_ - v.y))(Q @ Vector((x, -z, 0)))
tint(lathe("fig", [(0, 0), (.020, 0), (.021, .010), (.015, .030), (.0125, .050), (.0145, .062), (.006, .072), (.005, .076), (.0085, .083), (.0088, .091), (.006, .099), (0, .103)], f_(0, 0, .020), sat, 18), (.72, .66, .56), sat); tint(lathe("fig_hood", [(.0095, .070), (.0112, .084), (.0105, .096), (.0060, .1045), (0, .108)], f_(0, 0, .0185), sat, 16), (.46, .27, .07), sat); tint(tube("halo", [f_(.020 * cos(t), .101 + .020 * sin(t), .0125) for t in np.arange(10) * pi / 5], .0014, sat, 5, True, res=2), (.62, .38, .10), sat)
for q in (bpy.data.objects["fig"], bpy.data.objects["fig_hood"]): q.scale = (1.22, 1.22, 1.16)
S = Soup(); [bloom(S, f_(x, .004, z), (0, 1, .15), .012, [(.62, .10, .20), (.75, .55, .50)], 6, .5, 2) for x, z in ((-.044, .030), (.044, .030), (-.032, .044), (.034, .043))]; S.out("offering", leafy)
cdl = (ax - .140, ay + .046, az - .110); tint(lathe("candle_foot", [(0, 0), (.030, 0), (.031, .004), (.012, .010), (.009, .026), (.014, .036), (.036, .042), (.040, .047), (.038, .048), (.026, .046), (0, .046)], (cdl[0], ay, cdl[2]), sat, 28), (.74, .66, .52), sat); tint(lathe("candle_cup", [(0, 0), (.020, 0), (.024, .006), (.026, .030), (.024, .030), (.022, .010), (0, .010)], cdl, sat, 24), (.48, .20, .24), sat); ix("candle", tint(cyl("wax", .0215, .012, (cdl[0], cdl[1] + .010, cdl[2]), sat, n=20, bevel=.002), (.80, .74, .60), sat), tint(cyl("wick", .0012, .010, (cdl[0], cdl[1] + .021, cdl[2]), vc, n=6, bevel=0), (.03, .02, .02), sat))
# diamond mirror
mx, my, sd = -.70, 1.80, .275; q = picture("diamond", sd, sd, mir, (mx, my, 5.53 - .020), 180); q.matrix_world = Matrix.Translation(P(mx, my, 5.53 - .018)) @ Matrix.Rotation(pi, 4, "Z") @ Matrix.Rotation(pi / 4, 4, "Y")
for k in range(4):
    a = pi / 4 + k * pi / 2; d = sd / 2 + .016; b = box("dframe", sd + .064, .034, .022, (0, 0, 0), gilt, base=False, bevel=.007, seg=2); b.matrix_world = Matrix.Translation(P(mx + d * cos(a), my + d * sin(a), 5.53 - .014)) @ Matrix.Rotation(-a + pi / 2, 4, "Y"); 
    for j in range(5): t = (j - 2) * .066; tint(ball("bead", .0062, (mx + d * cos(a) - t * sin(a), my + d * sin(a) + t * cos(a), 5.53 - .026), vc, 1), (.42, .24, .09), vc)

# ---------------------------------------------------------------- lacquer screen by the doorway
pts = [(-.10, 1.475), (-.395, 1.665), (-.10, 1.855), (-.395, 2.045), (-.10, 2.235)]; ph = 1.80
for k in range(4):
    (x0, z0), (x1, z1) = pts[k], pts[k + 1]; L = math.hypot(x1 - x0, z1 - z0); ux, uz = (x1 - x0) / L, (z1 - z0) / L; w = L - .012; y0 = F; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    out = [(0, 0), (.035, 0), (.045, .035), (.075, .075), (.13, .085), (w / 2 - .045, .062), (w / 2, .048), (w / 2 + .045, .062), (w - .13, .085), (w - .075, .075), (w - .045, .035), (w - .035, 0), (w, 0), (w, ph), (0, ph)]
    for side in (0, 1):
        pp = out if not side else out[::-1]; f = bm.faces.new([bm.verts.new((u - w / 2, -.010 if not side else .010, y)) for u, y in pp]); f.material_index = 0; [setattr(l[uv], "uv", ((k if not side else (k + 2) % 4) * .25 + .25 * (.02 + .96 * (u if not side else w - u) / w), .985 * y / ph + .01)) for l, (u, y) in zip(f.loops, pp)]
    bm.faces.ensure_lookup_table(); a, b = bm.faces[0], bm.faces[1]; A, B = [l.vert for l in a.loops], [l.vert for l in b.loops][::-1]; n = len(A)
    for i in range(n): g = bm.faces.new((A[(i + 1) % n], A[i], B[i], B[(i + 1) % n])); g.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("panel"); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(me); bm.free(); me.materials.append(scr); me.materials.append(blk); o = bpy.data.objects.new("panel", me); bpy.context.collection.objects.link(o); th = math.atan2(-uz, ux)
    o.matrix_world = Matrix.Translation(P((x0 + x1) / 2, y0, (z0 + z1) / 2)) @ Matrix.Rotation(th, 4, "Z")
    for e in (0, 1): box("stile", .016, ph + .008, .028, ((x0 + ux * (.004 + (L - .008) * e)), y0, z0 + uz * (.004 + (L - .008) * e)), blk, ry=math.degrees(th), bevel=.004)
    box("toprail", w, .016, .026, ((x0 + x1) / 2, y0 + ph - .006, (z0 + z1) / 2), blk, ry=math.degrees(th), bevel=.004)
    if k: [cyl("hinge", .007, .07, (x0, y0 + h, z0), gilt, n=12) for h in (.25, .9, 1.55)]

# ---------------------------------------------------------------- silk hanging (inside the movement room), air conditioner, plates on the wall
SZ, SY, SW = -.31, 1.88, .92; N = 40; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); G_ = []
for j in range(N + 1):
    row = []
    for i in range(N + 1):
        u, v = i / N, j / N; e = 1 - v; sag = .014 * (1 - (2 * u - 1) ** 2) * (1 - .5 * e); pin = min(1, abs(2 * u - 1)) ** 6 * v ** 10; dx = .012 + (.006 + .020 * e) * (.5 + .5 * sin(5.2 * u * pi + 1.2 * v + .5)) + .010 * e * sin(2.3 * pi * u + 3 * v) ** 2 + .004 * sin(17 * u + 9 * v) * e; dz = .012 * (2 * u - 1) * e * sin(2.5 * v + .6) * -1; row.append(bm.verts.new((WX - dx * (1 - pin * .6), -(SZ + (u - .5) * SW + dz), SY + (v - .5) * SW - sag - .006 * sin(6.3 * u) * e)))
    G_.append(row)
for j in range(N):
    for i in range(N): f = bm.faces.new((G_[j][i], G_[j][i + 1], G_[j + 1][i + 1], G_[j + 1][i])); [setattr(l[uv], "uv", (a / N, b / N)) for l, a, b in zip(f.loops, (i, i + 1, i + 1, i), (j, j, j + 1, j + 1))]
bm.normal_update()
if sum(f.normal.x for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
so = from_bm("silk", bm, sil); ix("silk", so); pivot(bpy.data.objects["silk"], WX, SY + SW / 2, SZ)
[tint(ball("pin", .006, (WX - .012, SY + SW / 2 - .008, SZ + s * (SW / 2 - .010)), sat, 2), (.70, .66, .60), sat) for s in (-1, 1)]
# air conditioner: an extruded rounded profile with a dark slot and louvres
acm = vcol("ac", .34); ivory = (.765, .795, .62); aw, ay0 = 1.06, 2.465; pr = [(0, 0), (.10, .0), (.165, .018), (.190, .060), (.205, .125), (.207, .240), (.196, .272), (.170, .288), (0, .290)]; bm = bmesh.new(); f = bm.faces.new([bm.verts.new((WX - x, 0, ay0 + y)) for x, y in pr]); r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, aw, 0), verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.translate(bm, vec=(0, -(SZ + aw / 2), 0), verts=bm.verts); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6], offset=.012, segments=3, affect="EDGES"); uvbox(bm); tint(sharp(from_bm("ac", bm, acm), 25), ivory, acm)
sl = math.degrees(math.atan2(.025, .042 + .02)); V0 = np.array((WX - .1690, ay0 + .020)); V1 = np.array((WX - .2065, ay0 + .112)); d_ = (V1 - V0); tilt = math.atan2(-d_[0], d_[1])
S = Soup(); n_ = np.array((-d_[1], d_[0])) / np.linalg.norm(d_); n_ = n_ if n_[0] < 0 else -n_; z0, z1 = SZ - aw / 2 + .055, SZ + aw / 2 - .085
qd = lambda a, b, off, za, zb: [(a[0] + n_[0] * off, a[1] + n_[1] * off, za), (a[0] + n_[0] * off, a[1] + n_[1] * off, zb), (b[0] + n_[0] * off, b[1] + n_[1] * off, zb), (b[0] + n_[0] * off, b[1] + n_[1] * off, za)]
S.add(qd(V0 - d_ * .02, V1, .005, z0, z1), [(0, 1, 2, 3)], (.017, .017, .0175)); o = S.out("ac_slot", acm, False)      # deep in there it is dark grey, not a hole
if sum(p.normal.x for p in o.data.polygons) > 0: o.data.flip_normals()
AN = -math.degrees(math.atan2(d_[0], d_[1])) * -1
for t in (.0, 1.0): c = V0 + d_ * t + n_ * .010; tint(box("louvre", .013, .007, z1 - z0 + .02, (c[0], c[1], (z0 + z1) / 2), acm, bevel=.002, base=False), tuple(v * .93 for v in ivory), acm)          # the rim above and below
for z in (z0 - .007, z1 + .007): c = (V0 + V1) / 2 + n_ * .009; tint(box("louvre", .013, np.linalg.norm(d_) + .006, .010, (c[0], c[1], z), acm, bevel=.002, base=False, rz=AN), tuple(v * .93 for v in ivory), acm)
for t, g in ((.20, .115), (.44, .155), (.69, .18)): c = V0 + d_ * t + n_ * .0085; tint(box("slat", .021, .0045, z1 - z0 - .006, (c[0], c[1], (z0 + z1) / 2), acm, bevel=.0016, base=False, rz=-24), (g, g * .995, g * .96), acm)
for k in (1, 2, 3): c = (V0 + V1) / 2 + n_ * .0105; tint(box("div", .012, np.linalg.norm(d_) - .006, .0035, (c[0], c[1], z0 + (z1 - z0) * k / 4), acm, bevel=.001, base=False, rz=AN), (.19, .188, .175), acm)
tint(box("ac_seam", .004, .0022, aw - .01, (WX - .206, ay0 + .150, SZ), acm, bevel=0), (.46, .44, .36), acm); tint(box("ac_eye", .010, .030, .040, (WX - .203, ay0 + .045, SZ + aw / 2 - .045), acm, bevel=.003), (.66, .64, .54), acm)
for z, w in ((SZ - aw / 2 + .090, .034), (SZ + aw / 2 - .10, .040)): [tint(box("ac_mark", .0012, .0045, w * f, (WX - .2068, ay0 + .172 + .008 * q, z + w * (f - 1) / 2), acm, bevel=0), (.40, .39, .35), acm) for q, f in ((0, 1), (1, .55))]                # maker's plate, unreadable
for z in (SZ + .16, SZ + .33): tint(tube("ac_pin", [(WX - .10, ay0 + .286, z), (WX - .115, ay0 + .312, z + .004)], .003, acm, 6), (.32, .315, .29), acm)
tint(box("ac_lamp", .045, .040, .20, (WX - .055, ay0 - .046, SZ + .05), acm, bevel=.010, seg=3), (.90, .90, .885), acm); tint(box("ac_lamp_b", .05, .012, .05, (WX - .045, ay0 - .010, SZ + .05), acm), (.70, .68, .60), acm)
tint(box("duct", .085, .60, .11, (WX - .045, 2.35, SZ - aw / 2 - .075), vc, bevel=.004), (.80, .79, .76)); tint(box("duct_gap", .05, .05, .024, (WX - .04, ay0 + .02, SZ - aw / 2 - .010), vc, bevel=0), (.02, .02, .02))
tint(box("thermo", .028, .150, .095, (WX - .014, 1.622, .30), sat, bevel=.006), (.50, .50, .48), sat); tint(box("thermo_d", .003, .045, .062, (WX - .029, 1.707, .30), sat, bevel=0), (.06, .075, .065), sat); [tint(box("thermo_b", .004, .010, .016, (WX - .029, 1.662 - .016 * (k // 2), .287 + .026 * (k % 2)), sat, bevel=.001), (.66, .66, .62), sat) for k in range(4)]
sw = ix("switch", tint(box("toggle", .020, .028, .013, (WX - .015, 1.490, .30), sat, bevel=.002), (.74, .70, .57), sat)); pivot(sw, WX - .006, 1.504, .30)   # sits on the shell's switch plate

# ---------------------------------------------------------------- the little chandelier
hx, hz, hy = -1.74, 3.27, 2.95; tint(lathe("rose", [(0, -.030), (.012, -.030), (.030, -.022), (.052, -.008), (.055, 0), (0, 0)], (hx, hy, hz), sat, 28), (.66, .60, .46), sat); tube("chain", [(hx, hy - .025, hz), (hx, hy - .10, hz), (hx, hy - .185, hz)], .003, met, 6)
rings, S = [], Soup()
def drop(S, x, y, z, L, r): V = [(x, y, z)] + [(x + r * k * cos(t), y - L * h, z + r * k * sin(t)) for h, k in ((.12, .45), (.70, .85), (.88, 1.)) for t in np.arange(5) * 2 * pi / 5 + x * 50] + [(x, y - L, z)]; S.add(V, [(0, 1 + (k + 1) % 5, 1 + k) for k in range(5)] + [(1 + j * 5 + k, 1 + j * 5 + (k + 1) % 5, 6 + j * 5 + (k + 1) % 5, 6 + j * 5 + k) for j in range(2) for k in range(5)] + [(11 + k, 11 + (k + 1) % 5, 16) for k in range(5)], (1, 1, 1))
for R, y, n, L in ((.150, hy - .20, 26, .085), (.125, hy - .235, 22, .105), (.092, hy - .27, 17, .12), (.055, hy - .30, 10, .135), (.018, hy - .33, 4, .15)):
    rings.append(tube("cring", [(hx + R * cos(t), y, hz + R * sin(t)) for t in np.arange(10) * pi / 5], .0032, met, 5, True, res=2)); [drop(S, hx + R * cos(t), y - rng.uniform(0, .008), hz + R * sin(t), L * rng.uniform(.9, 1.1), .0085) for t in np.arange(n) * 2 * pi / n]
    rings += [tube("spoke", [(hx, hy - .185, hz), (hx + R * .6 * cos(t), hy - .188, hz + R * .6 * sin(t)), (hx + R * cos(t), y, hz + R * sin(t))], .0018, met, 5) for t in (.3, 2.4, 4.5)]
c = S.out("crystals", cry, False); ix("chandelier", c, *rings); pivot(bpy.data.objects["chandelier"], hx, hy - .03, hz)
for b in ("bulb",): B_ = ix("bulb", ball("bulb", .026, (hx, hy - .235, hz), mat("bulb", (.85, .82, .75), .4, emit=(1, .72, .40, .0001)), 2, (1, 1.2, 1)))

if __name__ == "__main__":
    if "draft" in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
    else:
        for o in bpy.context.scene.objects:                                                  # no data nobody reads: UVs of plain colours, paint on plain materials
            if o.type != "MESH" or o.get("context"): continue
            ms = {m.name for m in o.data.materials if m}
            if not ms & {"vinyl_yellow", "vinyl_white", "screen", "straw", "silk", "print", "sheet"}: [o.data.uv_layers.remove(l) for l in list(o.data.uv_layers)]
            if not ms & {vc.name, sat.name, leafy.name, "ac"}: [o.data.color_attributes.remove(l) for l in list(o.data.color_attributes)]
        from contact import contact
        contact([("table", TOP, T0X - TR, T0X + TR, T0Z - TR, T0Z + TR)], window=(-.3, 1), skip=("chair_a", "chair_b"))
        finish(quality=74)
