"""Painted textures for the bedroom, all made from scratch. HxWx3 sRGB arrays, row 0 at the TOP."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter
from living_s_art import rgb, arr, pil, noise, normal, strokes, canvas_tex, fabric
blur = lambda a, r: arr(pil(a).filter(ImageFilter.GaussianBlur(r)))
def field(im, r=0): return np.asarray((im.filter(ImageFilter.GaussianBlur(r)) if r else im).convert("L"), np.float32) / 255

def blanket(w=1460, h=1900, out=(840, 1088)):
    """crimson fleece, one unit a millimetre: star flowers with leaves strewn over the field, a clover lattice band and a stepped fret around them, a mauve hem. The cloth is the same in all four quarters, so only one is stored: twice as sharp"""
    S = 2.; W, H = int(w / 2 * S), int(h / 2 * S); red, dark, cream, pink, rose, mauve = (132, 6, 38), (108, 2, 30), (226, 184, 182), (192, 92, 116), (160, 36, 66), (142, 48, 94)
    im = Image.new("RGB", (W, H), red); d = ImageDraw.Draw(im); L = lambda p, c, k: d.line([(x * S, y * S) for x, y in p], fill=c, width=max(1, int(k * S)), joint="curve"); R = lambda a, b, c, e, f: d.rectangle((a * S, b * S, c * S, e * S), fill=f); D = lambda x, y, r, c, q=1: d.ellipse(((x - r) * S, (y - r * q) * S, (x + r) * S, (y + r * q) * S), fill=c); rg = np.random.default_rng(5); w2, h2 = w / 2, h / 2
    def clover(x, y, r, c, a=0):
        for k in range(4): t = a + k * np.pi / 2; D(x + np.cos(t) * r * .60, y + np.sin(t) * r * .60, r * .40, c)
        D(x, y, r * .30, c)
        for k in range(4): t = a + (k + .5) * np.pi / 2; L([(x, y), (x + np.cos(t) * r, y + np.sin(t) * r)], c, r * .16)
    def lattice(x0, y0, x1, y1, n, m):   # wavy bars with a clover in every window
        cw, ch = (x1 - x0) / n, (y1 - y0) / m; t = np.linspace(0, 1, 13)
        for i in range(n):
            for j in range(m):
                x, y = x0 + (i + .5) * cw, y0 + (j + .5) * ch; clover(x, y, min(cw, ch) * .36, cream if (i + j) % 2 else pink, 0 if (i + j) % 2 else np.pi / 4)
                for (px, py) in (((-.5, 0), (0, -.5)), ((0, -.5), (.5, 0)), ((.5, 0), (0, .5)), ((0, .5), (-.5, 0))): L([(x + cw * (px[0] * (1 - q) + py[0] * q) + 3 * np.sin(q * 6.28), y + ch * (px[1] * (1 - q) + py[1] * q) + 3 * np.sin(q * 6.28)) for q in t], cream, 5)
    def leaf(x, y, a, l, c, fat=.23):
        t = np.linspace(0, 1, 14); u = np.stack([t * l, np.sin(t * np.pi) * l * fat], 1); v = np.stack([t[::-1] * l, -np.sin(t[::-1] * np.pi) * l * fat], 1); q = np.concatenate([u, v]); ca, sa = np.cos(a), np.sin(a); d.polygon([((x + p * ca - r * sa) * S, (y + p * sa + r * ca) * S) for p, r in q], fill=c)
    def flower(x, y, r, a, turn=1):
        t = np.linspace(0, 1, 9); pts = [(x + np.cos(a + turn * (.7 + .9 * q)) * r * (.3 + 1.9 * q), y + np.sin(a + turn * (.7 + .9 * q)) * r * (.3 + 1.9 * q)) for q in t]; L(pts, pink, 3.4)
        for k, (px, py) in enumerate(pts[3:]): th = np.arctan2(pts[k + 3][1] - pts[k + 2][1], pts[k + 3][0] - pts[k + 2][0]); leaf(px, py, th + (.8 if k % 2 else -.8), r * (.72 - .05 * k), (cream, pink, (208, 140, 150))[k % 3], .26)
        for k in range(6): leaf(x, y, a + k * np.pi / 3 + rg.normal(0, .05), r * rg.uniform(.92, 1.10), cream, .30)
        D(x, y, r * .13, red); [L([(x + np.cos(a + (k + .5) * np.pi / 3) * r * .18, y + np.sin(a + (k + .5) * np.pi / 3) * r * .18), (x + np.cos(a + (k + .5) * np.pi / 3) * r * .42, y + np.sin(a + (k + .5) * np.pi / 3) * r * .42)], rose, 2.2) for k in range(6)]
    # the band of lattice right round, between cream lines
    a, b = 176, 286; R(a, a, w, h, cream); R(a + 6, a + 6, w, h, dark); lattice(a + 8, a + 8, a + 8 + (w2 - a - 8), b, 8, 2); lattice(a + 8, b, b, h2, 2, 11); R(b, b, w, h, cream); R(b + 6, b + 6, w, h, red)
    # the stepped fret outside it, a flower bud in every bay
    def fret(inset, amp, c, k):
        for hz in (0, 1):
            LL = (w2 if hz == 0 else h2) - inset; n = 3 if hz == 0 else 4; p = LL / n; pts = []
            for i in range(n): s = inset + i * p; pts += [(s, 0), (s + p * .16, 0), (s + p * .16, amp * .5), (s + p * .30, amp * .5), (s + p * .30, amp), (s + p * .70, amp), (s + p * .70, amp * .5), (s + p * .84, amp * .5), (s + p * .84, 0)]
            pts.append((inset + LL, 0)); q = [(x, inset + y) for x, y in pts]; L(q if hz == 0 else [(y, x) for x, y in q], c, k)
    fret(78, 74, pink, 15); fret(78, 74, cream, 7)
    for i in range(4): x = 78 + (i + .5) * (h2 - 78) / 4; clover(100, x, 17, cream, np.pi / 4); x = 78 + (i + .5) * (w2 - 78) / 3; clover(x, 100, 17, cream, np.pi / 4)
    # the field: star flowers, no two turned alike; in the middle of the blanket the lattice again, in a stepped shield
    for x, y, r, q, t in ((372, 380, 50, .2, 1), (560, 356, 44, 2.2, -1), (470, 520, 52, 1.1, -1), (668, 500, 46, 4.0, 1), (356, 640, 46, 3.4, 1), (560, 660, 50, 5.2, 1), (404, 806, 52, .6, -1), (566, 838, 40, 2.6, 1), (350, 924, 42, 4.4, 1)): flower(x, y, r, q, t)
    q = [(w2 + 5, 700), (662, 700), (662, 762), (612, 762), (612, h2 + 5), (w2 + 5, h2 + 5)]; d.polygon([(x * S, y * S) for x, y in q], fill=dark); L(q[:5], pink, 14); L(q[:5], cream, 6); lattice(668, 770, w2, h2, 1, 3); clover(w2 - 22, 735, 20, cream); clover(638, 800, 17, pink); clover(638, 860, 17, cream); clover(638, 920, 17, pink)
    for k, c in ((40, dark), (37, mauve)): [d.rectangle(q, fill=c) for q in ((0, 0, W, k * S), (0, 0, k * S, H))]
    w, h = out; a = arr(im.resize((w, h), Image.LANCZOS))
    # the pile: the drawing frays by a hair, and the nap lies one way here and the other way there
    from scipy.ndimage import map_coordinates
    yy, xx = np.mgrid[0:h, 0:w]; jx, jy = (gaussian_filter(rg.normal(0, 1, (h, w)), 1.2) * 3.2 + gaussian_filter(rg.normal(0, 1, (h, w)), 9) * 26 for _ in range(2)); a = np.stack([map_coordinates(a[..., k], [yy + jy, xx + jx], order=1, mode="nearest") for k in range(3)], -1)
    a = blur(a, .4); fib = gaussian_filter(rg.normal(0, 1, (h, w)), .7); fib = fib / fib.std(); lie = noise(h, w, (70, 34), 6, 3); st = noise(h, w, (26, 5), 7, 2)
    return np.clip(a * (1 + .060 * fib + .085 * lie + .045 * st)[..., None], 0, 1)
def fleece_n(s=256): return normal(noise(s, s, 5, 3, 3), .55)
def linen_n(s=256):
    y, x = np.mgrid[0:s, 0:s]; w = np.sin(x * np.pi / 2) * np.sin(y * np.pi / 2); return normal(w * .35 + noise(s, s, (3, 30), 2, 2) * .35 + noise(s, s, (30, 3), 3, 2) * .35 + noise(s, s, 60, 4, 2) * .3, .45)
def quilt_n(s=512):
    """diamond quilting"""
    y, x = np.mgrid[0:s, 0:s] / s; f = lambda q: np.abs(((q * 4) % 1) - .5) * 2; a, b = 1 - f(x + y), 1 - f(x - y); hgt = np.minimum(np.clip(a * 3, 0, 1), np.clip(b * 3, 0, 1)) ** .6 * 6 + noise(s, s, 14, 5, 3) * .5; return normal(hgt, .5)

def sweater(w=512, h=512):
    """hand-knitted stripes; left half colour bands for the body, every row a row of stitches"""
    cols = [(-.1, .05, (22, 132, 160)), (.05, .30, (160, 86, 156)), (.30, .46, (70, 88, 90)), (.46, .62, (236, 232, 226)), (.62, .80, (92, 98, 108)), (.80, .93, (216, 58, 116)), (.93, 1.01, (22, 126, 158))]
    a = np.zeros((h, w, 3), np.float32); y, x = np.mgrid[0:h, 0:w]; v = y / h + .004 * noise(h, w, 9, 4, 2)
    for p, q, c in cols: a[(v >= p) & (v < q)] = rgb(*c)
    p = 8; st = np.abs(((x + p / 2 * 0) % p) - p / 2) / (p / 2); ch = np.sin((y + st * 6) * 2 * np.pi / 8); g = .5 + .5 * ch; g = g * (1 - .5 * (st > .85)); fz = noise(h, w, (2, 5), 6, 2); a = a * (.80 + .22 * g + .035 * fz)[..., None]; m = (v > .46) & (v < .62); a[m] = np.clip(a[m] * (1.02 + .05 * fz[m][:, None]), 0, 1); return np.clip(a, 0, 1), normal(g * 1.2 + fz * .12, .50)

# ---------------------------------------------------------------- the small pictures
def drawing(w=512, h=640):
    """a pencil drawing of two people, cheek to cheek"""
    S = 2; ink = np.zeros((h, w), np.float32); layer = lambda: Image.new("L", (w * S, h * S), 0)
    def spline(p, n=14):
        p = np.array(p, float); out = []
        for i in range(len(p)):
            a, b, c, e = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
            for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3))
        return np.array(out)
    def open_(p, n=14): p = np.array(p, float); return spline(np.concatenate([p, p[::-1][1:-1]]), n)[: (len(p) - 1) * n + 1] if len(p) > 2 else p
    def add(kind, p, k, r=0, wd=3, mask=None):
        nonlocal ink; im = layer(); d = ImageDraw.Draw(im); q = [tuple(v * S) for v in (spline(p) if kind == "fill" else open_(p))]
        d.polygon(q, fill=255) if kind == "fill" else d.line(q, fill=255, width=int(wd * S), joint="curve"); f = field(im.resize((w, h), Image.LANCZOS), r) * k; f = f * mask if mask is not None else f; ink = 1 - (1 - ink) * (1 - f) if k > 0 else ink * (1 + f)
    def shape(p, r=0): im = layer(); ImageDraw.Draw(im).polygon([tuple(v * S) for v in spline(p)], fill=255); return field(im.resize((w, h), Image.LANCZOS), r)
    def face(cx, cy, s, rot, him):
        c, n = np.cos(rot), np.sin(rot); T = lambda pts: [(cx + (x * c - y * n) * s, cy + (x * n + y * c) * s) for x, y in pts]
        oval = [(0, -62), (30, -55), (45, -28), (45, 6), (36, 36), (18, 58), (0, 64), (-18, 58), (-36, 36), (-45, 6), (-45, -28), (-30, -55)] if him else [(0, -60), (30, -52), (43, -26), (42, 6), (33, 32), (14, 54), (0, 59), (-14, 54), (-33, 32), (-42, 6), (-43, -26), (-30, -52)]
        nonlocal ink; m = shape(T(oval), .8); ink = ink * (1 - m)
        # modelling: one cheek in shade, under the brow, nose, lip, chin
        add("fill", T([(20, -50), (48, -30), (48, 10), (36, 40), (12, 62), (22, 40), (30, 10), (24, -24)]), .34 if him else .24, 7, mask=m); add("fill", T([(-46, -20), (-34, -10), (-30, 24), (-16, 54), (-36, 38)]), .22, 6, mask=m); add("fill", T([(-32, -20), (-8, -18), (8, -18), (32, -20), (28, -6), (-28, -6)]), .20, 5, mask=m)
        for sd in (-1, 1):
            ex = sd * 19; add("fill", T([(ex - 11, -8), (ex - 3, -13), (ex + 5, -13), (ex + 11, -8), (ex + 3, -4), (ex - 5, -4)]), -.5); add("line", T([(ex - 12, -7), (ex - 4, -13), (ex + 5, -13), (ex + 12, -7)]), .85, .5, 2.6 * s); add("fill", T([(ex - 5, -12), (ex + 4, -12), (ex + 5, -6), (ex, -3), (ex - 5, -6)]), .88, .6); add("line", T([(ex - 9, -4), (ex, -2.5), (ex + 9, -5)]), .35, .7, 1.4 * s)
            add("line", T([(ex - 13, -20 + 2 * (sd > 0)), (ex, -25), (ex + 13, -20 + 2 * (sd < 0))]), .82 if him else .62, .9, (5.4 if him else 3.6) * s)
        add("line", T([(4, -14), (7, 6), (9, 14)]), .30, 1.6, 3 * s); add("line", T([(-8, 16), (-3, 19), (3, 19), (9, 16)]), .6, .8, 2.4 * s); add("fill", T([(-8, 20), (8, 20), (6, 26), (-6, 26)]), .22, 2)
        add("fill", T([(-16, 34), (-5, 30), (0, 32), (5, 30), (17, 33), (8, 37), (-8, 37)]), .55 if him else .66, .8); add("fill", T([(-13, 37), (0, 39), (14, 36), (7, 43), (-6, 43)]), .30 if him else .42, 1); add("line", T([(-17, 34), (-4, 36), (4, 36), (18, 33)]), .7, .5, 1.5 * s); add("fill", T([(-9, 46), (9, 46), (5, 50), (-5, 50)]), .25, 2.5)
        if him: add("fill", T([(-34, 20), (-26, 44), (0, 64), (26, 44), (36, 20), (24, 28), (14, 27), (0, 25), (-14, 27), (-24, 28)]), .20, 4, mask=m)
        add("line", T(oval[2:11]), .5, .8, 1.8 * s)
        return T
    # him, behind and higher
    hx, hy, hs = 322, 208, 1.42
    add("fill", [(262, 280), (372, 270), (380, 350), (330, 380), (270, 350)], .34, 4); add("fill", [(230, 372), (290, 336), (350, 340), (420, 330), (476, 392), (482, 560), (210, 560)], .80, 7); ink *= (1 - shape([(282, 300), (356, 296), (362, 336), (322, 352), (288, 338)], 3) * .55)
    T = face(hx, hy, hs, .06, True)
    add("fill", T([(-46, -14), (-49, -44), (-36, -72), (-6, -84), (28, -80), (48, -56), (49, -14), (42, -28), (36, -48), (18, -56), (2, -44), (-16, -56), (-34, -50), (-42, -30)]), .84, 1.6); [add("line", T([(-40 + 9 * k, -48 - 3 * (k % 3)), (-36 + 9 * k, -70), (-22 + 8 * k, -80 + abs(k - 4) * 2)]), .5, .8, 1.4) for k in range(9)]
    # her, in front, hair up in a knot
    cx, cy, s = 206, 356, 1.36
    add("fill", [(150, 300), (120, 380), (124, 470), (100, 560), (190, 560), (176, 440)], .72, 5); ink *= 1 - shape([(140, 446), (270, 440), (330, 480), (352, 560), (90, 560), (100, 500)], 5) * .92; add("fill", [(168, 420), (246, 420), (256, 470), (210, 492), (160, 474)], .26, 5)
    T = face(cx, cy, s, -.10, False)
    add("fill", T([(-46, 10), (-49, -30), (-34, -66), (0, -78), (34, -66), (49, -30), (46, 12), (40, -14), (32, -36), (12, -50), (0, -52), (-14, -49), (-32, -34), (-40, -12)]), .88, 1.8); add("fill", T([(-24, -92), (-12, -110), (10, -112), (24, -96), (20, -78), (0, -70), (-20, -78)]), .86, 1.6); [add("line", T([(-20 + 6 * k, -80), (-14 + 5 * k, -100), (-4 + 3 * k, -110)]), .5, .8, 1.4) for k in range(7)]
    for k in range(10): add("line", [(148 - k * 3, 380 + k * 4), (138 - k * 2, 450), (128 - k * 2, 550)], .45, .9, 1.6)
    add("line", [(140, 470), (190, 500), (236, 498), (300, 474)], .35, 1.5, 2.4); add("line", [(236, 498), (262, 540), (268, 580)], .28, 1.5, 2); add("fill", [(108, 500), (150, 486), (130, 560), (96, 560)], .25, 6)
    y, x = np.mgrid[0:h, 0:w]; fade = np.clip((575 - y) / 70., 0, 1); hatch = .5 + .5 * np.sin((x + y * .8) * 1.15 + 1.6 * noise(h, w, 30, 3, 2)); g = noise(h, w, 2, 8, 2); ink = np.clip(ink * fade * (.84 + .22 * hatch * (ink < .7) + .10 * g), 0, .95)
    pap = np.clip(.955 + .008 * g, 0, 1); return np.repeat((pap * (1 - ink) + .10 * ink)[..., None], 3, 2) * np.array([1, .995, .98])

def kaleido(w=256, h=384):
    """blue and pink, the same on both sides"""
    S = 2; hw = w // 2; im = Image.new("RGB", (hw * S, h * S), (30, 104, 176)); d = ImageDraw.Draw(im); r = np.random.default_rng(11); pal = [(44, 150, 206), (24, 70, 150), (232, 90, 160), (246, 168, 196), (250, 212, 92), (98, 66, 160), (20, 170, 190), (28, 40, 108)]
    for k in range(120):
        x, y = r.random() * hw * S, r.random() * h * S; q = (16 + 52 * r.random() * (1 - k / 170)) * S / 2; c = pal[int(r.choice(8, p=[.24, .18, .13, .08, .08, .10, .14, .05]))]
        if k % 3: d.ellipse((x - q, y - q * .8, x + q, y + q * .8), fill=c)
        else: a = r.random() * 6.28; d.polygon([(x + np.cos(a + t) * q * 1.2, y + np.sin(a + t) * q * 1.2) for t in (0, 2.1, 4.2)], fill=c)
    for cy, R in ((.24, 60), (.52, 74), (.80, 56)):
        for i, c in enumerate(((20, 52, 130), (56, 170, 216), (236, 104, 170), (252, 220, 110), (30, 90, 170))): q = R * S * (1 - i * .19); d.ellipse((-q, cy * h * S - q, q, cy * h * S + q), fill=c)
        for t in np.linspace(-1.4, 1.4, 7): x, y = np.cos(t) * R * S * 1.15, cy * h * S + np.sin(t) * R * S * 1.15; d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(250, 190, 210))
    a = arr(im.resize((hw, h), Image.LANCZOS)); a = np.concatenate([a[:, ::-1], a], 1); a = strokes(a, None, 5, ((9, 900), (5, 2600)), .03); a[:4] = a[-4:] = .92; a[:, :4] = a[:, -4:] = .92; return a
def inkpad(w=512, h=384):
    """red brush marks on a sketch pad"""
    im = Image.new("RGB", (w, h), (244, 242, 238)); r = np.random.default_rng(4); lay = Image.new("L", (w, h), 0); d2 = ImageDraw.Draw(lay)
    for k in range(30): x, y = r.normal(.5, .11) * w, r.normal(.5, .10) * h; a = r.normal(-.5, .5); l = r.uniform(40, 130); d2.line((x - np.cos(a) * l, y - np.sin(a) * l, x + np.cos(a) * l * .3, y + np.sin(a) * l * .4, x + np.cos(a) * l, y + np.sin(a) * l), fill=int(r.uniform(90, 255)), width=int(r.uniform(3, 11)), joint="curve")
    f = field(lay, .8); y, x = np.mgrid[0:h, 0:w]; dry = np.clip(.75 + .35 * noise(h, w, (3, 14), 5, 2), 0, 1); f = (f * dry)[..., None]; wash = field(lay, 16)[..., None] * .35; a = arr(im); a = a * (1 - wash) + rgb(244, 150, 160) * wash; return a * (1 - f) + rgb(206, 22, 44) * f
def photo(w=224, h=288):
    """a faded little photograph: a small child in white with a red sash"""
    im = Image.new("RGB", (w, h), (96, 60, 52)); d = ImageDraw.Draw(im); E = lambda x, y, a, b, c: d.ellipse((x - a, y - b, x + a, y + b), fill=c)
    d.rectangle((0, 0, w, 120), fill=(70, 58, 62)); d.rectangle((150, 20, 210, 150), fill=(124, 84, 60)); E(112, 236, 86, 92, (236, 226, 216)); E(112, 190, 58, 50, (244, 236, 228)); d.polygon([(70, 150), (112, 210), (154, 150), (170, 172), (112, 240), (54, 172)], fill=(196, 40, 44)); E(112, 104, 46, 52, (222, 164, 136)); E(112, 66, 54, 34, (242, 236, 230)); E(112, 44, 24, 16, (250, 246, 242)); E(96, 104, 4.5, 4, (50, 32, 30)); E(128, 104, 4.5, 4, (50, 32, 30)); d.arc((102, 112, 122, 128), 25, 155, fill=(170, 84, 74), width=3); E(60, 246, 22, 16, (222, 164, 136)); E(164, 246, 22, 16, (222, 164, 136)); d.rectangle((0, 262, w, h), fill=(168, 44, 48))
    det = np.full((h, w), .3); det[88:134, 78:146] = 3.; a = strokes(arr(im), det, 3, ((12, 700), (5, 3000), (3, 9000)), .02); return np.clip(a * rgb(255, 240, 220) * .92 + .05, 0, 1)
def cover(w=256, h=352):   # the dark book with two moons
    a = np.ones((h, w, 3), np.float32) * rgb(52, 56, 66); y, x = np.mgrid[0:h, 0:w]; a *= (.8 + .5 * y / h + .10 * noise(h, w, 50, 2, 3))[..., None]
    for cy in (118, 226): r = np.hypot((x - 150) / 1.25, y - cy); k = np.clip(44 - r, 0, 1)[..., None]; a = a * (1 - k) + (rgb(18, 18, 24) + .05 * noise(h, w, 12, 5, 2)[..., None]) * k; k = np.clip(2.2 - np.abs(r - 44), 0, 1)[..., None] * .7; a = a * (1 - k) + rgb(200, 200, 196) * k
    return np.clip(a, 0, 1)
def teal(w=256, h=352):    # the notebook under the bed
    a = np.ones((h, w, 3), np.float32) * rgb(56, 146, 152); y, x = np.mgrid[0:h, 0:w]; a *= (1 + .05 * noise(h, w, 40, 3, 3))[..., None]; a[int(h * .68):] = rgb(232, 232, 226); r = np.hypot(x - 150, y - 112); a[r < 20] = rgb(30, 60, 74); a[r < 9] = rgb(230, 220, 190)
    for k in range(5): a[40 + k * 9: 43 + k * 9, 30:110 - 12 * (k % 3)] = rgb(150, 206, 206)
    return a
def dial(s=192):           # the clock's glowing face: a ring of ticks and two hands, no numbers
    im = Image.new("RGB", (s * 2, s * 2), (12, 18, 20)); d = ImageDraw.Draw(im); c = s; P = lambda t, r: (c + np.sin(t) * r, c - np.cos(t) * r)
    for k in range(60): t = k * np.pi / 30; d.line([P(t, s * .84), P(t, s * (.70 if k % 5 == 0 else .78))], fill=(70, 226, 200) if k % 5 == 0 else (30, 100, 96), width=8 if k % 5 == 0 else 3)
    d.line([(c, c), P(3.9, s * .42)], fill=(110, 250, 224), width=14); d.line([(c, c), P(1.05, s * .62)], fill=(110, 250, 224), width=9); d.ellipse((c - 12, c - 12, c + 12, c + 12), fill=(160, 255, 236)); return arr(im.resize((s, s), Image.LANCZOS))
CELLS = {"drawing": (0, 0, 512, 640), "kaleido": (512, 0, 256, 384), "photo": (768, 0, 224, 288), "ink": (512, 640, 512, 384), "cover": (0, 640, 256, 352), "teal": (256, 640, 256, 352), "dial": (768, 288, 192, 192), "photo2": (512, 384, 176, 224)}
def small(w=176, h=224):   # two far figures under a big sky
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w]).reshape(2, 1, 1); a = rgb(246, 196, 150) * (1 - y[..., None]) + rgb(214, 120, 110) * y[..., None]; g = y > .66 + .03 * np.sin(x * 9); a[g] = rgb(120, 84, 66); im = pil(a); d = ImageDraw.Draw(im)
    for cx, k, c in ((78, 1, (50, 60, 80)), (100, .92, (200, 90, 110))): t = 160 - 60 * k; d.ellipse((cx - 7, t - 14, cx + 7, t), fill=(60, 36, 34)); d.polygon([(cx - 9, t), (cx + 9, t), (cx + 11, 160), (cx - 11, 160)], fill=c)
    return strokes(arr(im), None, 8, ((9, 500), (4, 1500)), .03)
def atlas():
    a = np.ones((1024, 1024, 3), np.float32) * .5
    for k, f in (("drawing", drawing), ("kaleido", kaleido), ("photo", photo), ("ink", inkpad), ("cover", cover), ("teal", teal), ("dial", dial), ("photo2", small)): x, y, w, h = CELLS[k]; a[y:y + h, x:x + w] = f()
    return a
if __name__ == "__main__":
    import sys; o = sys.argv[1]; pil(atlas()).save(o + "/x_atlas.png"); pil(blanket()).save(o + "/x_blanket.png"); s, n = sweater(); pil(np.concatenate([s, n], 1)).save(o + "/x_sweater.png")
