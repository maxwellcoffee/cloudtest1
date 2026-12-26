"""Painted textures for living_s: every picture, weave and print is made here from scratch. Each function returns an HxWx3 sRGB array, row 0 at the TOP."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
rgb = lambda *c: np.array(c, np.float32) / 255
def arr(im): return np.asarray(im.convert("RGB"), np.float32) / 255
def pil(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def noise(h, w, cell, seed, octaves=4, wrap=True):
    """smooth tiling noise, about -1..1"""
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1; tot = 0; cy, cx = (cell if hasattr(cell, "__len__") else (cell, cell))
    for _ in range(octaves):
        gy, gx = max(1, round(h / cy)), max(1, round(w / cx)); g = rng.normal(0, 1, (gy, gx)); y, x = np.arange(h) / h * gy, np.arange(w) / w * gx; y0, x0 = y.astype(int), x.astype(int); fy, fx = y - y0, x - x0; fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a = g[y0 % gy][:, x0 % gx] * (1 - fx) + g[y0 % gy][:, (x0 + 1) % gx] * fx; b = g[(y0 + 1) % gy][:, x0 % gx] * (1 - fx) + g[(y0 + 1) % gy][:, (x0 + 1) % gx] * fx; out += amp * (a * (1 - fy)[:, None] + b * fy[:, None]); tot += amp * amp; amp *= .55; cy = max(1, cy / 2); cx = max(1, cx / 2)
    return out / tot ** .5
def normal(hgt, k=2.):
    gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * k; gy = (np.roll(hgt, 1, 0) - np.roll(hgt, -1, 0)) * k; n = np.stack([-gx, -gy, np.ones_like(gx)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
def strokes(target, detail=None, seed=1, sizes=((26, 1500), (12, 4200), (5, 7000)), jitter=.045):
    """repaints a picture with brush strokes that follow its forms; detail (0..1 map) draws the small strokes there"""
    rng = np.random.default_rng(seed); h, w = target.shape[:2]; im = pil(target).filter(ImageFilter.GaussianBlur(5)); d = ImageDraw.Draw(im); g = np.asarray(pil(target).filter(ImageFilter.GaussianBlur(3)).convert("L"), np.float32); gy, gx = np.gradient(g); flow = noise(h, w, 90, seed + 5, 2)
    for wd, n in sizes:
        src = np.asarray(pil(target).filter(ImageFilter.GaussianBlur(max(.6, wd / 7))), np.float32); p = None
        if detail is not None and wd < 9: q = (detail + .04).ravel(); idx = rng.choice(h * w, n, p=q / q.sum()); ys, xs = idx // w, idx % w
        else: ys, xs = rng.integers(0, h, n), rng.integers(0, w, n)
        for y, x in zip(ys, xs):
            a = np.arctan2(gx[y, x], -gy[y, x]) if abs(gx[y, x]) + abs(gy[y, x]) > 1.2 else flow[y, x] * 1.6; L = wd * rng.uniform(1.0, 2.4); c = np.clip(src[y, x] * (1 + rng.normal(0, jitter)) + rng.normal(0, jitter * 90, 3), 0, 255).astype(int); dx, dy = np.cos(a) * L / 2, np.sin(a) * L / 2; r = wd / 2 * rng.uniform(.6, 1); d.line((x - dx, y - dy, x + dx, y + dy), fill=tuple(c), width=max(1, int(2 * r)))
            if wd > 6: d.ellipse((x - dx - r, y - dy - r, x - dx + r, y - dy + r), fill=tuple(c)); d.ellipse((x + dx - r, y + dy - r, x + dx + r, y + dy + r), fill=tuple(c))
    return arr(im.filter(ImageFilter.GaussianBlur(.7)))
def canvas_tex(a, seed=3): h, w = a.shape[:2]; return np.clip(a * (1 + .02 * noise(h, w, 2, seed, 1)[..., None]), 0, 1)

def dog(w=384, h=490):
    im = Image.new("RGB", (w, h), (24, 158, 196)); d = ImageDraw.Draw(im); cx = w * .52
    for i, c in enumerate(((232, 74, 60), (244, 150, 50), (250, 222, 70), (96, 190, 90), (70, 110, 200), (150, 84, 180))): r = 178 - i * 15; d.ellipse((cx - r, 196 - r * 1.05, cx + r, 196 + r * 1.05), fill=c)
    d.ellipse((cx - 88, 100, cx + 88, 330), fill=(60, 176, 214)); W = (246, 246, 250)
    def fluff(pts, r, n, seed, col=W, sh=(205, 208, 226)):
        rng = np.random.default_rng(seed)
        for x, y in pts:
            for _ in range(n): a = rng.uniform(0, 6.283); q = r * rng.random() ** .5; px, py = x + np.cos(a) * q, y + np.sin(a) * q; s = rng.uniform(7, 17); f = (py - y) / r + rng.normal(0, .35); c = sh if f > .75 else (252, 252, 255) if f < .1 else col; d.ellipse((px - s, py - s, px + s, py + s), fill=c)
    fluff([(190, 420), (290, 400), (100, 455), (340, 455), (240, 450)], 78, 120, 1); fluff([(60, 482), (120, 462)], 34, 40, 6); fluff([(cx, 205)], 92, 330, 2); fluff([(cx - 104, 190), (cx - 112, 250)], 40, 80, 3); fluff([(cx + 104, 190), (cx + 112, 250)], 40, 80, 4); fluff([(cx, 118)], 46, 70, 5); fluff([(cx - 26, 258), (cx + 26, 258)], 34, 70, 7)
    for s in (-1, 1): x = cx + s * 38; d.ellipse((x - 15, 182, x + 15, 212), fill=(22, 18, 24)); d.ellipse((x - 2, 187, x + 7, 196), fill=(250, 250, 255)); bx = cx + s * 78; d.polygon([(bx, 138), (bx - 26, 120), (bx - 26, 158)], fill=(40, 190, 206)); d.polygon([(bx, 138), (bx + 26, 120), (bx + 26, 158)], fill=(60, 206, 218)); d.ellipse((bx - 7, 131, bx + 7, 145), fill=(20, 140, 170))
    d.ellipse((cx - 19, 222, cx + 19, 250), fill=(24, 20, 26)); d.ellipse((cx - 10, 226, cx - 1, 233), fill=(150, 150, 165)); d.pieslice((cx - 42, 228, cx + 42, 326), 10, 170, fill=(58, 20, 32)); d.ellipse((cx - 25, 280, cx + 25, 338), fill=(226, 88, 122)); d.line((cx, 286, cx, 326), fill=(190, 60, 96), width=3)
    a = arr(im); det = np.zeros((h, w)); det[165:345, int(cx - 90):int(cx + 90)] = 1; return canvas_tex(strokes(a, det, 4, ((14, 900), (7, 2500), (4, 5000)), .02))

def portrait(w=640, h=600):
    """a loose magenta painting of a dark-haired woman with raised hands"""
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w]).reshape(2, 1, 1); bg = rgb(92, 14, 66) * (1 - y[..., None]) + rgb(140, 26, 84) * y[..., None]; bg = bg * (1 - .5 * np.clip(np.hypot(x - .45, (y - .5) * .8) - .2, 0, 1)[..., None]) + rgb(70, 0, 40) * .35 * np.clip(noise(h, w, 120, 3, 3), 0, 1)[..., None]
    S = 3; im = pil(bg).resize((w * S, h * S)); d = ImageDraw.Draw(im); P = lambda pts: [(a * S, b * S) for a, b in pts]; E = lambda x, y, rx, ry, c: d.ellipse(((x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S), fill=c)
    def blob(pts, c, n=90):   # closed Catmull-Rom shape
        p = np.array(pts, float); out = []
        for i in range(len(p)):
            a, b, e, f = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
            for t in np.linspace(0, 1, 12, endpoint=False): out.append(tuple((.5 * (2 * b + (e - a) * t + (2 * a - 5 * b + 4 * e - f) * t * t + (3 * b - a - 3 * e + f) * t ** 3)) * S))
        d.polygon(out, fill=c)
    hair, blue, skin, lit, shade, rose = (26, 18, 52), (44, 44, 104), (206, 124, 128), (240, 178, 160), (140, 58, 100), (188, 62, 112)
    E(306, 92, 44, 36, hair); E(300, 84, 24, 15, (54, 40, 88))                                                     # bun
    blob([(306, 108), (384, 140), (400, 240), (412, 360), (418, 480), (400, 604), (330, 604), (306, 420), (282, 604), (214, 604), (208, 480), (216, 360), (222, 240), (238, 146)], hair)
    blob([(180, 610), (150, 520), (176, 440), (232, 406), (300, 440), (372, 402), (452, 430), (500, 500), (506, 610)], (226, 196, 200)); blob([(150, 610), (128, 540), (158, 462), (196, 430), (214, 520), (206, 610)], (200, 160, 176)); blob([(274, 312), (338, 312), (346, 418), (330, 470), (306, 496), (280, 470), (266, 420)], shade); blob([(282, 330), (322, 330), (326, 410), (306, 456), (284, 420)], (190, 104, 118)); blob([(276, 312), (340, 312), (330, 346), (306, 358), (284, 346)], (116, 40, 80))   # blouse, neck
    blob([(306, 134), (350, 150), (372, 200), (370, 252), (350, 300), (322, 328), (306, 332), (290, 328), (262, 300), (244, 252), (242, 200), (264, 150)], skin); blob([(284, 148), (318, 146), (326, 214), (316, 280), (304, 318), (284, 308), (258, 268), (248, 214), (262, 164)], lit); blob([(346, 168), (366, 208), (362, 256), (344, 298), (322, 322), (334, 280), (344, 226)], (178, 88, 112))    # face
    E(272, 262, 15, 10, (242, 164, 158)); E(342, 262, 12, 9, (198, 100, 122))
    for s, ex in ((-1, 278), (1, 336)): blob([(ex - 19, 224), (ex - 6, 215), (ex + 8, 215), (ex + 19, 223), (ex + 6, 230), (ex - 8, 230)], (246, 226, 224)); E(ex, 222, 8, 8, (44, 20, 34)); d.line(P([(ex - 21, 224), (ex - 8, 213), (ex + 8, 213), (ex + 21, 222)]), fill=(48, 18, 44), width=4 * S, joint="curve"); E(ex + 3, 219, 2.5, 2.5, (255, 246, 240)); d.line(P([(ex - 20 - 2 * s, 200 + s), (ex - 2, 192), (ex + 20 - 2 * s, 200 - s)]), fill=(66, 30, 52), width=5 * S, joint="curve")
    d.line(P([(312, 226), (316, 254), (312, 264)]), fill=(196, 112, 124), width=4 * S, joint="curve"); d.line(P([(296, 266), (306, 271), (317, 266)]), fill=(150, 62, 96), width=3 * S, joint="curve")
    blob([(284, 292), (298, 286), (307, 289), (316, 286), (330, 292), (318, 303), (307, 306), (295, 303)], (190, 48, 86)); d.line(P([(286, 292), (307, 295), (328, 292)]), fill=(110, 20, 56), width=2 * S)
    blob([(300, 118), (250, 140), (232, 200), (226, 300), (212, 420), (222, 540), (234, 604), (270, 604), (258, 500), (238, 400), (240, 290), (250, 210), (280, 156)], hair); blob([(312, 118), (362, 140), (384, 200), (388, 300), (402, 420), (396, 540), (380, 604), (344, 604), (362, 500), (374, 400), (374, 290), (364, 210), (334, 156)], hair)                                # hair falls in front, parted in the middle
    for k in range(18): t = k / 17; x0 = 222 + 24 * t; d.line(P([(290 - 30 * (1 - t), 140), (x0 + 8, 220), (x0 - 2, 330), (x0 - 8 + 18 * t, 470), (x0 + 8 + 20 * t, 600)]), fill=blue if k % 3 == 0 else (32, 26, 70), width=2 * S); x1 = 366 + 24 * t; d.line(P([(322 + 30 * t, 140), (x1 - 2, 220), (x1 + 4, 330), (x1 + 6 - 14 * (1 - t), 470), (x1 - 18, 600)]), fill=blue if k % 4 == 0 else (32, 26, 70), width=2 * S)
    d.arc((266 * S, 374 * S, 346 * S, 436 * S), 20, 160, fill=(250, 214, 150), width=3 * S)
    def hand(cx, cy, s, a, col, li, spread):   # palm and five fingers
        R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); T = lambda q: [tuple(np.array([cx, cy]) + R @ (np.array(v) * s)) for v in q]; blob(T([(-22, 60), (-24, 8), (-14, -16), (18, -18), (26, 6), (20, 60)]), col)
        for fx, L, q in ((-20, 46, -.5), (-8, 58, -.2), (6, 60, .05), (19, 50, .32)):
            q *= spread; tip = (fx + np.sin(q) * L, -12 - np.cos(q) * L); mid = (fx + np.sin(q) * L * .5 + 2, -12 - np.cos(q) * L * .5); pts = P(T([(fx, -6), mid, tip])); d.line(pts, fill=col, width=int(13 * s * S), joint="curve"); d.line(P(T([(fx - 3, -8), (mid[0] - 3, mid[1])])), fill=li, width=int(4 * s * S)); e = pts[-1]; r = 6.4 * s * S; d.ellipse((e[0] - r, e[1] - r, e[0] + r, e[1] + r), fill=col)
        pts = P(T([(-20, 26), (-44, 8), (-52, -14)])); d.line(pts, fill=col, width=int(14 * s * S), joint="curve"); e = pts[-1]; r = 6.8 * s * S; d.ellipse((e[0] - r, e[1] - r, e[0] + r, e[1] + r), fill=col)
    d.line(P([(556, 610), (530, 520), (506, 440)]), fill=rose, width=46 * S); d.line(P([(546, 610), (520, 520), (500, 440)]), fill=(224, 126, 140), width=14 * S); hand(494, 396, 1.12, -.12, (216, 122, 138), (246, 182, 170), 1.3)
    d.line(P([(168, 610), (232, 556), (286, 500)]), fill=rose, width=44 * S); hand(304, 474, .92, .95, (200, 78, 118), (240, 140, 150), .7)
    a = arr(im.resize((w, h), Image.LANCZOS)); det = np.full((h, w), .25); det[140:350, 245:370] = 1.; det[330:560, 230:590] = .5; return canvas_tex(strokes(a, det, 9, ((24, 900), (11, 2600), (5, 6500), (3, 6000)), .03))

def landscape(w=256, h=300):
    """the small framed picture: two riders on a white horse in the desert, far away"""
    im = Image.new("RGB", (w, h), (120, 172, 206)); d = ImageDraw.Draw(im); [d.line((0, y, w, y), fill=(int(96 + y * .5), int(150 + y * .35), 208)) for y in range(140)]; d.polygon([(0, 150), (50, 118), (110, 140), (170, 112), (256, 138), (256, 300), (0, 300)], fill=(150, 116, 104)); d.rectangle((0, 164, w, h), fill=(196, 142, 96))
    for k in range(60): x, y = (k * 97) % w, 170 + (k * 53) % 125; d.line((x, y, x + 22, y + 2), fill=(170 + k % 40, 116 + k % 30, 76), width=2)
    d.ellipse((96, 150, 170, 188), fill=(236, 232, 226)); [d.line((x, 178, x + s, 222), fill=(226, 220, 214), width=7) for x, s in ((106, -4), (118, 3), (150, -2), (162, 5))]; d.polygon([(160, 160), (188, 128), (200, 136), (176, 172)], fill=(240, 236, 230)); d.ellipse((122, 118, 148, 164), fill=(150, 40, 44)); d.ellipse((127, 100, 143, 120), fill=(60, 34, 28)); d.ellipse((104, 122, 126, 164), fill=(40, 44, 70)); d.ellipse((107, 104, 122, 122), fill=(40, 26, 24)); return strokes(arr(im), None, 2, ((10, 900), (4, 3000)), .03)
def riders(w=320, h=200):
    """photo-like picture in the cabinet: someone in a red shawl under a wooden ramada"""
    im = Image.new("RGB", (w, h), (176, 196, 200)); d = ImageDraw.Draw(im); d.rectangle((0, 120, w, h), fill=(150, 130, 104)); [d.line((x, 30, x - 20, 130), fill=(84, 60, 44), width=8) for x in (40, 130, 250)]; d.polygon([(0, 40), (w, 10), (w, 26), (0, 58)], fill=(110, 80, 58)); d.polygon([(150, 190), (165, 100), (200, 84), (232, 104), (250, 190)], fill=(176, 40, 44)); d.ellipse((182, 52, 214, 92), fill=(190, 130, 100)); d.pieslice((176, 42, 220, 92), 170, 370, fill=(36, 24, 22)); return strokes(arr(im), None, 6, ((12, 700), (5, 3500)), .03)
def bearded(w=320, h=300):
    """the naive pink and teal painting of a bearded man in the cabinet"""
    im = Image.new("RGB", (w, h), (232, 108, 172)); d = ImageDraw.Draw(im); [d.polygon([(x, 0), (x + 30, 0), (x + 18 + 12 * (-1) ** k, h), (x - 12, h)], fill=(52, 188, 184)) for k, x in enumerate((-10, 70, 236, 296))]; d.ellipse((92, 52, 232, 330), fill=(66, 34, 32)); d.ellipse((118, 82, 208, 226), fill=(206, 150, 128)); d.pieslice((112, 130, 214, 262), 0, 180, fill=(74, 40, 36)); d.ellipse((146, 206, 180, 222), fill=(196, 40, 60)); [d.ellipse((x - 8, 140, x + 8, 150), fill=(40, 30, 40)) for x in (142, 184)]; d.line((163, 146, 158, 184, 168, 186), fill=(160, 100, 90), width=4); d.rectangle((96, 262, 232, 300), fill=(60, 60, 110)); return strokes(arr(im), None, 8, ((12, 500), (5, 2600)), .03)

def card(kind, w=160, h=240):
    """little painted cards: 0-2 box fronts and backs, 3-7 the faces that can be drawn"""
    grounds = [(92, 78, 148), (74, 106, 88), (150, 160, 120), (246, 200, 120), (92, 140, 190), (60, 48, 104), (236, 160, 130), (120, 170, 130)]; im = Image.new("RGB", (w, h), grounds[kind]); d = ImageDraw.Draw(im); g = (236, 210, 140); cx, cy = w / 2, h / 2; rng = np.random.default_rng(kind)
    [d.line((0, y, w, y), fill=tuple(int(c * (1.15 - .4 * y / h)) if c * 1.15 < 255 else 250 for c in grounds[kind])) for y in range(h)]
    if kind == 0:
        for r in range(66, 10, -9): d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=g if r % 2 else (180, 160, 220), width=2)
        [d.line((cx, cy, cx + 74 * np.cos(a), cy + 74 * np.sin(a)), fill=(200, 170, 230), width=2) for a in np.linspace(0, 6.283, 13)]; d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(150, 220, 160))
    elif kind == 1:
        d.ellipse((cx - 46, cy - 46, cx + 46, cy + 46), outline=(150, 190, 230), width=4); [d.arc((cx - r, cy - r, cx + r, cy + r), 40 + r * 5, 240 + r * 5, fill=(170, 200, 240), width=3) for r in (12, 22, 32)]
    elif kind == 2:
        for k in range(40): a = k * 2.4; r = k * 2.1; d.ellipse((cx + r * np.cos(a) - 7, cy + r * np.sin(a) - 7, cx + r * np.cos(a) + 7, cy + r * np.sin(a) + 7), fill=[(120, 90, 160), (200, 190, 120), (90, 140, 110)][k % 3])
    elif kind == 3: d.ellipse((cx - 34, cy - 60, cx + 34, cy + 8), fill=(252, 236, 170)); [d.line((cx + 42 * np.cos(a), cy - 26 + 42 * np.sin(a), cx + 62 * np.cos(a), cy - 26 + 62 * np.sin(a)), fill=(250, 226, 140), width=4) for a in np.linspace(0, 6.283, 14)[:-1]]; d.polygon([(0, 190), (60, 156), (w, 186), (w, h), (0, h)], fill=(196, 104, 66))   # sun
    elif kind == 4: [d.arc((cx - 90 + k * 5, 110 + k * 22, cx + 90 + k * 5, 170 + k * 22), 200 + 8 * k, 340 + 6 * k, fill=(220, 240, 250), width=5) for k in range(5)]; d.polygon([(cx - 34, 122), (cx + 34, 122), (cx + 22, 140), (cx - 22, 140)], fill=(150, 80, 50)); d.polygon([(cx, 50), (cx, 118), (cx + 38, 112)], fill=(250, 240, 220))   # boat
    elif kind == 5: [d.ellipse((x - 1.5, y - 1.5, x + 1.5, y + 1.5), fill=(255, 250, 220)) for x, y in zip(rng.uniform(8, w - 8, 50), rng.uniform(8, h - 8, 50))]; d.ellipse((cx - 40, 62, cx + 40, 142), fill=(250, 240, 200)); d.ellipse((cx - 18, 54, cx + 56, 132), fill=(62, 50, 106))   # moon
    elif kind == 6: d.ellipse((cx - 40, 72, cx + 4, 118), fill=(206, 60, 80)); d.ellipse((cx - 4, 72, cx + 40, 118), fill=(206, 60, 80)); d.polygon([(cx - 38, 104), (cx + 38, 104), (cx, 164)], fill=(206, 60, 80)); [d.arc((cx - r, 116 - r, cx + r, 116 + r), 0, 360, fill=(250, 220, 190), width=2) for r in (62, 70)]   # heart
    else: d.line((cx, 210, cx, 110), fill=(60, 90, 50), width=6); [d.ellipse((cx + 30 * np.cos(a) - 17, 92 + 30 * np.sin(a) - 17, cx + 30 * np.cos(a) + 17, 92 + 30 * np.sin(a) + 17), fill=(250, 236, 220)) for a in np.linspace(0, 6.283, 9)]; d.ellipse((cx - 15, 77, cx + 15, 107), fill=(240, 180, 60)); d.ellipse((cx + 4, 150, cx + 44, 170), fill=(70, 110, 60))   # flower
    d.rectangle((4, 4, w - 5, h - 5), outline=g, width=3); return strokes(arr(im), None, kind + 20, ((5, 700), (3, 2500)), .02)
def holo(w=128, h=90): y, x = np.mgrid[0:h, 0:w] / 90.; n = noise(h, w, 40, 7, 2); t = x * 1.4 + n * .5 + y; return np.stack([.55 + .45 * np.sin(6.28 * t), .62 + .38 * np.sin(6.28 * t + 2.3), .66 + .34 * np.sin(6.28 * t + 4.2)], -1)

ATLAS = {"portrait": (0, 0, 560, 525), "dog": (560, 0, 384, 490), "bearded": (0, 525, 280, 262), "riders": (280, 525, 280, 175), "landscape": (560, 490, 205, 240), "holo": (765, 490, 128, 90), **{f"card{k}": (k * 128, 830, 128, 192) for k in range(8)}}
def atlas():
    a = np.full((1024, 1024, 3), .5, np.float32); make = {"portrait": portrait, "dog": dog, "bearded": bearded, "riders": riders, "landscape": landscape, "holo": holo, **{f"card{k}": (lambda k=k: card(k)) for k in range(8)}}
    for n, (x, y, w, h) in ATLAS.items(): a[y:y + h, x:x + w] = arr(pil(make[n]()).resize((w, h), Image.LANCZOS))
    return a

def textile(cw=112, ch=288):
    """red handwoven panel: three registers of tall banded birds, with little animals between, borders of thread stitches. One cell = one woven stitch."""
    C = {k: rgb(*v) for k, v in dict(red=(198, 44, 30), deep=(152, 24, 26), rust=(206, 84, 44), nav=(44, 26, 86), teal=(76, 164, 150), pine=(44, 100, 78), org=(232, 130, 40), yel=(244, 196, 78), lime=(166, 180, 34), mar=(100, 18, 46), lil=(176, 92, 160), pnk=(214, 36, 108), blu=(66, 92, 150), sky=(108, 160, 184), pur=(120, 52, 118), cream=(240, 220, 190)).items()}; rng = np.random.default_rng(4); a = np.empty((ch, cw, 3), np.float32); a[:] = C["red"]; stitch = np.zeros((ch, cw))
    def rect(x0, x1, y0, y1, c, st=1): a[max(0, y0):y1, max(0, x0):x1] = C[c]; stitch[max(0, y0):y1, max(0, x0):x1] = st
    def bitmap(rows, x, y, c, s=2, c2=None):
        for j, r in enumerate(rows):
            for i, q in enumerate(r):
                if q != ".": rect(x + i * s, x + i * s + s, y + j * s, y + j * s + s, c2 if q == "o" and c2 else c)
    def column(x, y, bands, head, m):   # a tall bird: head on top, banded body like an arch with two legs. m mirrors it
        X = lambda a, b: (x + a, x + b) if not m else (x + 30 - b, x + 30 - a); h = 0
        rect(*X(-6, 26), y, y + 4, head); rect(*X(-3, 27), y + 4, y + 8, head); rect(*X(18, 27), y - 6, y + 9, head); rect(*X(27, 33), y - 1, y + 2, head); rect(*X(20, 25), y - 3, y + 3, "teal"); rect(*X(21, 24), y - 2, y + 1, "nav"); y += 8
        for k, (c, hh) in enumerate(bands):
            if k < 2: rect(*X(4 - k, 27), y, y + hh, c)
            else: rect(*X(0, 11), y, y + hh, c); rect(*X(17, 27), y, y + hh, c); rect(*X(11, 17), y, y + min(hh, 3) if k == 2 else y, c)
            y += hh
        for t in range(6): rect(*X(t, 11 + t // 2), y + t, y + t + 1, "pnk"); rect(*X(17 + t // 2, 27 - t // 2), y + t, y + t + 1, "pnk")
    def zig(y, x0, x1, c, amp=4):
        for x in range(x0, x1): v = abs((x - x0) % (2 * amp) - amp); rect(x, x + 1, y + v, y + v + 2, c)
    def line(y, c, c2=None, h=1): rect(0, cw, y, y + h, c); [rect(x, x + 1, y, y + h, c2) for x in range(0, cw, 2)] if c2 else None
    deer = ["o.......o", ".o.....o.", "..xx.xx..", ".xxxxxxx.", "xxxxxxxxx", "x.xxoxx.x", "x.xxxxx.x", "..x.x.x..", "..x.x.x.."]; bird = ["..oo......", ".oxxo.....", "xxoxx....x", ".xxxxx..xx", "..xxxxxxxx", "..xoxoxxx.", "...xoxxx..", "....xxx...", "....x.x...", "...xx.xx.."]; diamond = ["..x..", ".xxx.", "xx.xx", ".xxx.", "..x.."]
    line(34, "nav", "cream"); line(36, "pur"); line(33, "pur")
    zig(42, 3, 30, "yel"); zig(42, 80, 108, "yel"); [bitmap(diamond, 40 + 8 * k, 41, "pur", 1) for k in range(4)]
    B1 = [("pine", 5), ("teal", 8), ("org", 9), ("lime", 12), ("pine", 8), ("mar", 10), ("lil", 9)]; column(10, 54, B1, "nav", False); column(72, 54, B1, "nav", True); bitmap(deer, 46, 54, "pnk", 2, "deep"); bitmap([r.replace("o", "x") for r in deer[4:7]], 46, 68, "mar", 2); bitmap(bird, 44, 86, "blu", 3, "nav")
    line(132, "mar", "org"); line(134, "org", "mar"); line(136, "mar"); [bitmap(diamond, 38 + 8 * k, 141, "nav", 1) for k in range(5)]; zig(143, 4, 26, "teal", 3); zig(143, 88, 108, "lime", 3)
    B2 = [("yel", 5), ("org", 8), ("yel", 7), ("mar", 6), ("blu", 9), ("sky", 7)]; column(10, 156, B2, "pnk", False); column(72, 156, B2, "pnk", True); bitmap(deer, 47, 152, "pine", 2, "teal"); bitmap(bird, 44, 176, "lil", 3, "mar")
    line(210, "pnk", "cream"); line(212, "pur", "red"); column(10, 226, [("lime", 5), ("pine", 4), ("mar", 7), ("lil", 6), ("yel", 7), ("org", 6)], "teal", False); column(72, 226, [("lime", 5), ("pine", 4), ("mar", 7), ("lil", 6), ("yel", 7), ("org", 6)], "teal", True); bitmap(deer, 47, 218, "yel", 2, "org"); bitmap(bird, 44, 238, "pur", 3, "pnk"); line(272, "blu", "red", 2); line(275, "red")
    for y in range(40, 268): [rect(x, x + 1, y, y + 1, "org", .5) for x in range(1 + y % 5 * 3 % 11, cw, 11) if not stitch[y, x] and y % 4 == 0]                                                            # stray stitches
    a[:32] = a[:32] * (.94 + .06 * noise(32, cw, 6, 2)[..., None]); S = 4; b = np.repeat(np.repeat(a, S, 0), S, 1); H, W = b.shape[:2]; y, x = np.mgrid[0:H, 0:W]; st = np.repeat(np.repeat(stitch, S, 0), S, 1); warp = np.sin(x * np.pi / 2 + .4) ; weft = np.sin(y * np.pi / S)
    b = b * (1 + .10 * warp[..., None] * (st[..., None] > 0) - .06 + .07 * weft[..., None]) * (1 + .05 * noise(H, W, (4, 60), 3)[..., None]); rows = np.repeat(rng.normal(1, .035, ch), S); b *= rows[:, None, None]; return np.clip(b, 0, 1)

def fabric(base, s=512, seed=1, k=.06):
    """fine woven upholstery, tiling; returns colour and height"""
    y, x = np.mgrid[0:s, 0:s]; w = np.sin(x * np.pi / 2) * np.sin(y * np.pi / 2); n = noise(s, s, (3, 24), seed, 2) * .5 + noise(s, s, (24, 3), seed + 1, 2) * .5; big = noise(s, s, 170, seed + 2, 3); a = base * (1 + k * (.5 * w + .6 * n) + .006 * big)[..., None]; return np.clip(a, 0, 1), w * .5 + n * .5
def rug(w=400, h=1024):
    """cream quilt with sewn coloured bands and dark red dots: v runs along its length"""
    a = np.empty((h, w, 3), np.float32); a[:] = rgb(214, 202, 172); hg = np.zeros((h, w), np.float32); y, x = np.mgrid[0:h, 0:w]; rng = np.random.default_rng(3); bands = [(0, 40, None), (40, 190, (150, 132, 132)), (190, 330, (186, 172, 142)), (330, 480, (146, 150, 134)), (480, 610, (196, 184, 152)), (610, 760, (152, 138, 134)), (760, 880, (190, 178, 148)), (880, 1024, None)]
    for y0, y1, c in bands:
        if c: a[y0:y1] = rgb(*c); r = .5 + .5 * np.sin((x[y0:y1] + 2.2 * np.sin(y[y0:y1] * .33)) * 2 * np.pi / 13); hg[y0:y1] = r * 1.0; a[y0:y1] *= (.86 + .2 * r)[..., None]
        a[y1 - 2:y1] *= .8; hg[y1 - 2:y1] = -.6
    a *= (1 + .05 * noise(h, w, 3, 5, 2) + .04 * noise(h, w, 90, 6))[..., None]; hg += .22 * noise(h, w, 4, 8, 2); im = pil(a); d = ImageDraw.Draw(im)
    for k in range(9):
        for i in range(2 + k % 2): X = 64 + (i + .5 * (k % 2 == 0)) * 118 + 40 + rng.normal(0, 5); Y = 90 + k * 94 + (i % 2) * 34; d.ellipse((X - 8.5, Y - 8.5, X + 8.5, Y + 8.5), fill=(120, 24, 34)); hg[int(Y) - 7:int(Y) + 7, int(X) - 7:int(X) + 7] += 1.2
    a = arr(im); e = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y]); a = np.where((e < 9)[..., None], rgb(226, 216, 190) * (1 + .04 * noise(h, w, 3, 9))[..., None], a); hg = np.where(e < 9, .8 * np.sin(np.clip(e, 0, 9) / 9 * np.pi), hg); return np.clip(a, 0, 1), hg
def floral(s=1024):
    """washed cream cotton with loose ink and watercolour flowers"""
    rng = np.random.default_rng(12); S = 2; im = Image.new("RGB", (s, s), (232, 224, 204)); lay = Image.new("RGBA", (s * S, s * S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    def leaf(x, y, a, L, c): p = [(x + t * L * np.cos(a) - q * L * .2 * np.sin(np.pi * t) * np.sin(a), y + t * L * np.sin(a) + q * L * .2 * np.sin(np.pi * t) * np.cos(a)) for q, ts in ((1, np.linspace(0, 1, 9)), (-1, np.linspace(1, 0, 9))) for t in ts]; d.polygon([(u * S, v * S) for u, v in p], fill=c); d.line((x * S, y * S, (x + L * np.cos(a)) * S, (y + L * np.sin(a)) * S), fill=(74, 70, 78, 170), width=3)
    for gx in range(5):
        for gy in range(4):
            cx, cy = (gx + .5 * (gy % 2) + .3) * s / 4.6 + rng.normal(0, 34), (gy + .5) * s / 4 + rng.normal(0, 46)
            for k in range(7): leaf(cx + rng.normal(0, 14), cy + rng.normal(0, 14), rng.uniform(0, 6.28), rng.uniform(70, 130), [(104, 124, 108, 190), (150, 160, 110, 170), (96, 104, 128, 180), (120, 98, 110, 170)][k % 4])
            for f in range(2 + gx % 2):
                fx, fy, r = cx + rng.normal(0, 40), cy + rng.normal(0, 40), rng.uniform(32, 52); col = [(172, 120, 140), (122, 126, 160), (206, 186, 110), (110, 96, 132)][rng.integers(4)]
                for p in range(7): a = p * 6.283 / 7 + rng.normal(0, .15); X, Y = fx + r * .62 * np.cos(a), fy + r * .62 * np.sin(a); q = r * .5; d.ellipse(((X - q) * S, (Y - q) * S, (X + q) * S, (Y + q) * S), fill=(*col, 150), outline=(70, 62, 80, 200), width=3)
                d.ellipse(((fx - r * .24) * S, (fy - r * .24) * S, (fx + r * .24) * S, (fy + r * .24) * S), fill=(80, 62, 74, 230))
    lay = lay.resize((s, s), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.8)); im.paste(lay, (0, 0), lay); a = arr(im); return np.clip(a * (1 + .03 * noise(s, s, 3, 4, 2) + .03 * noise(s, s, 140, 5))[..., None], 0, 1)
def plush_mat(w=512, h=768):
    """dusky purple plush mat with embossed lines and a lighter lilac hem"""
    y, x = np.mgrid[0:h, 0:w]; e = np.minimum.reduce([x, y, w - 1 - x, h - 1 - y]); a = np.empty((h, w, 3), np.float32); a[:] = rgb(92, 78, 102); hg = .35 * noise(h, w, 3, 2, 2); em = (np.abs(((x + y) % 128) - 64) < 5) | (np.abs(((x - y) % 128) - 64) < 5); inn = e > 74; a = np.where((em & inn)[..., None], rgb(66, 54, 78), a); hg = np.where(em & inn, hg - .8, hg); ring = (np.abs(e - 58) < 7) | (np.abs(e - 40) < 3); a = np.where(ring[..., None], rgb(70, 56, 84), a); hg = np.where(ring, hg - .7, hg); a = np.where((e < 20)[..., None], rgb(128, 100, 160), a); a *= (1 + .10 * noise(h, w, 4, 5, 2) + .07 * noise(h, w, 120, 6))[..., None]; return np.clip(a, 0, 1), hg
def wood(base, dark, s=(512, 1024), seed=2, rings=9, k=1.):
    """grain runs along u"""
    h, w = s; n = noise(h, w, (90, 700), seed, 3); y = np.arange(h)[:, None] / h; f = .5 + .5 * np.sin(2 * np.pi * (rings * y + 1.1 * n)); g = noise(h, w, (3, 160), seed + 1, 3); p = np.clip(noise(h, w, (2, 40), seed + 2, 1) - 1.4, 0, 1); a = base * (1 - (f ** 3 * .5 * k)[..., None]) + dark * (f ** 3 * .5 * k)[..., None]; a = a * (1 + .07 * g - .3 * p + .05 * noise(h, w, 300, seed + 3, 2))[..., None]; return np.clip(a, 0, 1), g * .4 - p
def straw(s=1024, rows=12, seed=5):
    """seagrass braid: rows of plump twisted cords, tiling. Each cord is a bundle of thin blades that turn round it; the gaps between rows and turns are really dark. Colour, height 0..1"""
    y, x = np.mgrid[0:s, 0:s]; p = s / rows; r = (y // p).astype(int); v = (y % p) / p; rng = np.random.default_rng(seed); turns = 7; sg = 1 - 2 * (r % 2); ph = rng.random(rows)[r]; t = x / s * turns + (v - .5) * .95 * sg + ph + .10 * noise(s, s, (30, 90), seed + 6); c = t % 1; st = np.sin(np.pi * c); k = (np.floor(t).astype(int) % turns)
    round_ = np.sin(np.pi * np.clip(v, 0, 1)); hg = np.clip(round_, 0, 1) ** .62 * (.42 + .58 * st ** .55); gap = np.clip(1 - round_ / .42, 0, 1) ** 1.2 * .9 + np.clip(1 - st / .34, 0, 1) ** 1.4 * .62; gap = np.clip(gap, 0, 1)
    along = (c * 9 + v * 1.5 * sg) ; blade = .5 + .5 * np.cos(2 * np.pi * (along + .25 * noise(s, s, (14, 26), seed + 2))); fib = noise(s, s, (2, 9), seed + 3, 2); lot = rng.normal(0, 1, (rows, turns)); tone = 1 + .10 * lot[r, k] + .09 * noise(s, s, (6, 26), seed) + .05 * noise(s, s, 120, seed + 1)
    warm = np.clip(.5 + .33 * rng.normal(0, 1, (rows, turns))[r, k] + .22 * noise(s, s, 40, seed + 4), 0, 1)[..., None]; a = rgb(186, 146, 96) * (1 - warm) + rgb(214, 184, 138) * warm; a = a * (tone * (.80 + .20 * blade) * (1 + .09 * fib) * (.66 + .40 * hg))[..., None]; g = gap[..., None]; a = a * (1 - g) + rgb(42, 27, 15) * g
    return np.clip(a, 0, 1), np.clip(hg + .05 * blade + .02 * fib, 0, 1.1) - .35 * gap
def leather(s=512, seed=8):
    """pebbled black leather: colour and height"""
    rng = np.random.default_rng(seed); n = 900; p = rng.random((n, 2)) * s; from scipy.spatial import cKDTree; q = np.concatenate([p + np.array([i, j]) * s for i in (-1, 0, 1) for j in (-1, 0, 1)]); y, x = np.mgrid[0:s, 0:s]; d, _ = cKDTree(q).query(np.stack([y.ravel(), x.ravel()], 1), k=2); e = np.clip((d[:, 1] - d[:, 0]).reshape(s, s) / 5, 0, 1) ** .5; b = noise(s, s, 130, seed); return np.clip(rgb(23, 23, 26) * (.72 + .3 * e + .08 * b)[..., None], 0, 1), e * 1.2
def fur_cards(s=512, seed=4):
    """RGBA. u 0..0.19 is solid pile for the skin under the fur; the rest holds four locks, v = 0 root .. 1 tip: fine single hairs with gaps between them that start side by side, wave together and part at the end into thin points of their own length"""
    S = 4; rng = np.random.default_rng(seed); root, tip = np.array((158, 141, 112)), np.array((250, 245, 232)); im = Image.new("RGBA", (s * S, s * S), (206, 194, 172, 0)); d = ImageDraw.Draw(im); x0, cw = .2 * s * S, .2 * s * S
    for c in range(4):
        ng = 3 + c % 2; pts = np.linspace(-.24, .24, ng) + rng.normal(0, .04, ng); long = np.array([1., .80, .92, .70])[:ng][rng.permutation(ng)]; bow = (.13, -.12, .08, -.14)[c]; n = 52
        for k in np.argsort(rng.random(n)):
            f = (k + .5) / n - .5; g = int(np.argmin(np.abs(pts - f * .72 - rng.normal(0, .05)))); L = long[g] * (rng.uniform(.45, .80) if rng.random() < .35 else rng.uniform(.80, 1.)); tone = rng.normal(.97, .075); w = rng.uniform(0, 1); t = np.linspace(rng.uniform(0, .12), 1, 30); u = f * .84 + (pts[g] - f * .84) * t ** 1.3 * rng.uniform(.5, 1.0) + bow * np.sin(np.pi * t * .95) * (.7 + .4 * w) + .022 * np.sin(t * 7 + w * 6.3) * t + rng.normal(0, .05) * t ** 2; px = x0 + cw * (c + .5 + np.clip(u, -.47, .47)); py = s * S * (1 - L * t)
            for i in range(29): q = t[i]; col = np.clip((root + (tip - root) * q ** .65) * tone, 0, 255).astype(int); d.line((px[i], py[i], px[i + 1], py[i + 1]), fill=(*col, 255), width=max(3, int(7.5 * (1 - q) ** .6)))
    a = np.asarray(im.resize((s, s), Image.LANCZOS), np.float32) / 255; v = (1 - np.arange(s) / s)[:, None, None]; a = a.copy(); fill = (root + (tip - root) * v ** .65) / 255; a[..., :3] = np.where(a[..., 3:] > .5, a[..., :3], fill); w = int(.19 * s); pile = Image.new("RGB", (w * 3, s * 3), (150, 134, 108)); pd = ImageDraw.Draw(pile)   # the skin itself: short strands every which way, so a bare spot is still wool, in the shade of the locks above it
    for k in range(5200):
        x, y, t = rng.uniform(0, w * 3), rng.uniform(0, s * 3), rng.normal(0, .75); l = rng.uniform(18, 60); q = k / 5200; col = np.clip((root * .92 + (tip - root) * (.05 + .50 * q)) * rng.normal(1, .06), 0, 255).astype(int); px = [(x + l * u * np.sin(t + .7 * u * np.cos(k)), y - l * u * np.cos(t)) for u in (0, .35, .7, 1)]; pd.line(px, fill=tuple(int(c) for c in col), width=3)
    a[:, :w, :3] = np.asarray(pile.resize((w, s), Image.LANCZOS), np.float32) / 255; a[:, :w, 3] = 1; return a
def mink(s=512):
    """short dense plush in a warm off-white: fine nap that lies a little this way and that. Colour and height, tiling"""
    fine = noise(s, s, (9, 4), 5, 2); lie = noise(s, s, (100, 64), 6, 3); st = noise(s, s, (32, 9), 7, 2); return np.clip(rgb(210, 200, 180) * (1 + .040 * fine + .022 * lie + .018 * st)[..., None], 0, 1), fine * .8 + st * .35
def quilt(s=512):
    a, h = fabric(rgb(150, 21, 76), s, 5, .05); return a, h * .3
def knit(s=512):
    """cream slubby cotton throw"""
    y, x = np.mgrid[0:s, 0:s]; w = np.sin(x * np.pi / 4) * np.sin(y * np.pi / 4 + np.pi / 2 * ((x // 4) % 2)); n = noise(s, s, (5, 60), 4, 2); return np.clip(rgb(226, 214, 186) * (1 + .06 * w + .05 * n)[..., None], 0, 1), w + n * .5
def leaf(w=128, h=512):
    y, x = np.mgrid[0:h, 0:w]; u = np.abs(x / (w - 1) - .5) * 2; n = noise(h, w, (16, 60), 3, 3); f = np.clip(.5 + .9 * n, 0, 1); a = rgb(40, 74, 44) * (1 - f[..., None]) + rgb(92, 126, 84) * f[..., None]; e = np.clip((u - .84) / .1, 0, 1)[..., None]; return np.clip(a * (1 - e) + rgb(150, 160, 84) * e, 0, 1)
def stripes(w=256, h=256):
    """the pink striped scarf"""
    cs = [(236, 40, 120), (250, 120, 170), (60, 60, 130), (150, 190, 170), (232, 60, 90), (40, 30, 60), (246, 200, 210), (150, 60, 140), (230, 40, 120), (100, 140, 190)]; rng = np.random.default_rng(8); a = np.empty((h, w, 3), np.float32); y = 0; k = 0
    while y < h: t = int(rng.integers(6, 20)); a[y:y + t] = rgb(*cs[k % len(cs)]); y += t; k += 1
    return np.clip(a * (1 + .09 * noise(h, w, 3, 3, 2))[..., None], 0, 1)
def garments(D, w=1024, h=768):
    """one picture for the two garments on the mat: left the striped summer dress (.58 x 1.02 m), right the plum jersey; with their small folds and hems. Colours, normals."""
    col, nor = np.zeros((h, w, 3), np.float32), np.zeros((h, w, 3), np.float32) + (.5, .5, 1); k = int(w * .665); size = (.58, 1.02); y, x = np.mgrid[0:h, 0:k]
    cs = [(228, 62, 128), (240, 146, 178), (74, 72, 132), (150, 186, 176), (236, 226, 218), (214, 74, 96), (70, 60, 96), (238, 204, 208), (146, 84, 148), (232, 100, 142), (112, 146, 186), (236, 226, 218)]; rng = np.random.default_rng(8); ys = (y + 15 * D.slow(h, k, 90, 21) + 4 * D.slow(h, k, 22, 22)) ; e = 0; a = np.empty((h, k, 3)); a[:] = rgb(*cs[0]); i = 0
    while e < h + 40: t = rng.uniform(9, 34); m = np.clip((ys - e) / 1.6 + .5, 0, 1)[..., None]; a = a * (1 - m) + rgb(*cs[i % len(cs)]) * m; e += t; i += 1
    H = D.creases(h, k, size, 150, (.05, .26), (.004, .012), .34, 31, bend=4) + D.creases(h, k, size, 420, (.015, .06), (.0016, .004), .30, 32, bend=8) + D.hem(h, k, size, inset=.014, depth=.0016, pucker=.0010); col[:, :k] = D.shade(H, size, a, (.4, -.9), k=.55, tone=.05 * D.slow(h, k, 6, 33)); nor[:, :k] = D.normal(H + D.weave(h, k, size, .003, .00008), size)
    j = w - k; size = (.60, .56); H = D.creases(h, j, size, 70, (.06, .28), (.007, .016), .34, 41, bend=3) + D.creases(h, j, size, 150, (.02, .08), (.0025, .006), .28, 42, bend=6) + D.hem(h, j, size, inset=.022, depth=.0022, pucker=.0010); yy, xx = np.mgrid[0:h, 0:j]; rib = np.sin(xx * 2 * np.pi / 4.2)
    col[:, k:] = D.shade(H, size, np.array((112., 64., 84.)), (.4, -.9), k=.5, tone=.05 * rib + .06 * D.slow(h, j, 9, 43)); nor[:, k:] = D.normal(H + .0002 * rib, size); return np.clip(col, 0, 1), np.clip(nor, 0, 1)
if __name__ == "__main__":
    import sys, time
    out = sys.argv[1]
    for n, f in dict(atlas=atlas, textile=textile, rug=lambda: rug()[0], floral=floral, mat=lambda: plush_mat()[0], wood=lambda: wood(rgb(196, 132, 72), rgb(150, 88, 42))[0], straw=lambda: straw()[0], leather=lambda: leather()[0], fur=lambda: fur_cards()[..., :3] * fur_cards()[..., 3:], orange=lambda: fabric(rgb(226, 84, 22))[0], leaf=leaf, stripes=stripes).items(): t = time.time(); pil(f()).save(f"{out}/{n}.png"); print(n, round(time.time() - t, 1))
