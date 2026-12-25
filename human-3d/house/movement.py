"""The movement room: aerial silk, trampoline, marbled mat, the wall of books, the red dancer, the red locker with its big pink lamp."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kit import *
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
import drape as D
start("movement"); F = room("movement")["y"]; N = -4.93; W = -4.93; rng = np.random.default_rng(7)
lin = lambda h: tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)); rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])

# ---- painting helpers
def noise(h, w, cy, cx, seed=0, octaves=4):
    r = np.random.default_rng(seed); out = np.zeros((h, w)); amp = 1; y = np.linspace(0, 1, h); x = np.linspace(0, 1, w)
    for o in range(octaves): a, b = int(cy * 2 ** o) + 2, int(cx * 2 ** o) + 2; g = r.random((a + 2, b + 2)); out += amp * map_coordinates(g, np.meshgrid(y * a, x * b, indexing="ij"), order=3, mode="nearest"); amp *= .5
    return (out - out.min()) / (np.ptp(out) + 1e-9)
def ramp(t, stops):
    ks = [k for k, _ in stops]; cs = np.array([rgb(c) for _, c in stops]); return np.stack([np.interp(t, ks, cs[:, i]) for i in range(3)], -1)
def birch():   # grain runs along u; one repeat is 1 m x 1 m
    n = 1024; g = noise(n, n, 26, 2, 1, 3); fine = noise(n, n, 200, 5, 2, 2); fl = noise(n, n, 5, 9, 3, 3); v = np.arange(n)[:, None] / n; ring = .5 + .5 * np.sin((v * 34 + 5 * noise(n, n, 3, 1.5, 4, 3)) * 2 * np.pi); t = .40 * g + .16 * fine + .20 * ring + .24 * fl
    a = ramp(t, [(.15, "c89d69"), (.45, "ddb886"), (.65, "e6c597"), (.95, "efd6ae")]); return a * (1 - .05 * (fine[..., None] > .8))
def marble():  # charcoal mat with poured white swirls running down its length
    h, w = 420, 1024; Y, X = np.meshgrid(np.linspace(0, .67, h), np.linspace(0, 1.83, w), indexing="ij"); a = noise(h, w, 2.2, 3.2, 11, 3); b = noise(h, w, 3, 5, 12, 4); zone = noise(h, w, 2.2, 2.4, 13, 2); wide = noise(h, w, 5, 9, 16, 3); base = np.ones((h, w, 3)) * rgb("22282b") * (.88 + .20 * noise(h, w, 90, 240, 14, 2))[..., None]
    q = Y * 9 + 5.2 * (a - .5) + 1.5 * (b - .5) + .55 * np.sin(X * 3.1 + 2 * a); gy, gx = np.gradient(q); gr = np.hypot(gy, gx) * 420 / .67 / 9 + .05
    d = np.abs(q * 1.5 - np.round(q * 1.5)) / 1.5 / gr / 9        # metres from the nearest vein, so width does not depend on the slope
    width = .0012 + .013 * np.clip((wide - .45) * 2.6, 0, 1) ** 1.5; mask = np.clip((zone - .40) * 6, 0, 1); k = np.clip(1.25 - d / width, 0, 1) * mask * (.45 + .55 * np.clip(wide * 1.7 - .3, 0, 1)); d2 = np.abs(q * 1.5 + .22 - np.round(q * 1.5 + .22)) / 1.5 / gr / 9; k = np.maximum(k, np.clip(1.2 - d2 / .0011, 0, 1) * mask * .55); wisp = np.clip((b - .66) * 5, 0, 1) * np.clip((zone - .5) * 5, 0, 1) * .35
    k = np.clip(np.maximum(k, wisp), 0, 1)[..., None]; out = base * (1 - k) + ramp(noise(h, w, 4, 9, 15), [(0, "8f8a84"), (.55, "cfc9c1"), (1, "eee9e2")]) * k; return gaussian_filter(out, (.7, .7, 0))
def yantra():
    n = 512; Y, X = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing="ij"); r = np.hypot(X, Y); th = np.arctan2(Y, X); m = np.maximum(abs(X), abs(Y)); rays = .5 + .5 * np.sign(np.sin(th * 12 + .4)); out = np.where(rays[..., None] > .5, rgb("2b2587"), rgb("4a2f9c")) * (.8 + .3 * noise(n, n, 5, 5, 21))[..., None]
    def put(mask, c): s = gaussian_filter(mask.astype(float), .7)[..., None]; out[:] = out * (1 - s) + (rgb(c) if isinstance(c, str) else c) * s
    ax, ay = abs(X), abs(Y); gate = (m < .70) | ((np.minimum(ax, ay) < .20) & (m < .80)) | ((np.minimum(ax, ay) < .34) & (m > .70) & (m < .745)); put(gate, "c08cc0"); put((m < .655) | ((np.minimum(ax, ay) < .15) & (m < .76)), "2f55b4"); put(m < .60, "3a3fa6")
    for R, c in ((.63, "3fb6b4"), (.585, "79c98a"), (.55, "e8b24e"), (.52, "df5a43")): put(r < R, c)
    petal = lambda k, a, b: r < a + (b - a) * np.abs(np.cos(th * k / 2)) ** .6
    put(petal(16, .43, .515), "f0a03c"); put(r < .42, "d9443f"); put(petal(8, .30, .41), "f2c64c"); put(r < .30, "58b9a0"); put(r < .275, "f6d65a")
    def tri(R, up): s = 1 if up else -1; return np.max([s * Y * -1 - R * .5, (s * Y * .5 + X * .866) - R * .5, (s * Y * .5 - X * .866) - R * .5], 0)
    for R, u, c in ((.27, 1, "c9502f"), (.24, 1, "f8e07c"), (.26, 0, "3b7fb0"), (.23, 0, "fbe88c"), (.16, 1, "d8433b"), (.135, 1, "ffe98f"), (.10, 0, "b04a9a"), (.075, 0, "fff2b0")): put(tri(R, u) < 0, c)
    put(r < .022, "b3202c"); put(m > .965, "231c6b"); return out
def rooster():  # a small oil sketch: a guide picture, then a few thousand brush strokes sampled from it
    n = 640; h = 576; im = Image.new("RGB", (n, h)); d = ImageDraw.Draw(im); g = noise(h, n, 4, 3, 31, 3); v = np.linspace(0, 1, h)[:, None]; bg = ramp(np.clip(g * .5 + v * .55, 0, 1), [(.1, "8fa389"), (.4, "5e7d57"), (.65, "4f7a35"), (.95, "4c8a24")]); L = np.clip(1.3 - np.hypot((np.linspace(0, 1, n)[None] - .08) / .22, (v - .55) / .3), 0, 1)[..., None]; bg = bg * (1 - L) + rgb("8aa51f") * L; im.paste(Image.fromarray((bg * 255).astype(np.uint8)))
    P_ = lambda pts, c: d.polygon([(x * n, y * h) for x, y in pts], fill="#" + c)
    P_([(.20, .09), (.29, .22), (.38, .30), (.47, .42), (.40, .55), (.26, .55), (.23, .40)], "4b3f3c"); P_([(.20, .09), (.26, .27), (.24, .40), (.21, .27)], "1f1a20"); P_([(.27, .24), (.38, .27), (.50, .44), (.42, .58), (.31, .46)], "a9774c"); P_([(.26, .42), (.40, .46), (.46, .60), (.36, .62), (.27, .55)], "5d4a48")
    P_([(.30, .58), (.44, .56), (.60, .60), (.66, .74), (.52, .77), (.36, .72)], "c98a3a"); P_([(.44, .40), (.60, .42), (.70, .52), (.70, .72), (.62, .84), (.55, .72), (.46, .60)], "74371f"); P_([(.60, .55), (.70, .56), (.70, .80), (.62, .86), (.57, .74)], "a04a22"); P_([(.46, .50), (.58, .48), (.57, .66), (.49, .64)], "3a1d1c")
    P_([(.52, .44), (.60, .24), (.66, .20), (.70, .32), (.70, .56), (.60, .56)], "1b1626"); P_([(.62, .20), (.66, .13), (.76, .13), (.78, .24), (.77, .38), (.72, .42), (.67, .34)], "a81f2b"); P_([(.63, .20), (.62, .14), (.68, .16), (.72, .11), (.78, .15), (.76, .22)], "c8283a"); P_([(.765, .245), (.81, .265), (.765, .285)], "3a3038"); P_([(.705, .23), (.72, .23), (.72, .25), (.705, .25)], "f2d9b0")
    for x in (.44, .50): d.line([(x * n, .75 * h), ((x - .01) * n, .87 * h)], fill="#c8b04a", width=7)
    guide = np.asarray(im.filter(ImageFilter.GaussianBlur(3))).astype(float); out = im.filter(ImageFilter.GaussianBlur(7)); d = ImageDraw.Draw(out); r = np.random.default_rng(5); ang = noise(h, n, 5, 5, 33, 2) * 5
    for count, ln, wd in ((2600, 44, 17), (4000, 28, 12), (2600, 18, 7)):
        for _ in range(count):
            x, y = r.random() * n, r.random() * h; c = guide[int(y), int(x)] * (1 + r.normal(0, .07)) + r.normal(0, 5, 3); a = ang[int(y), int(x)] + r.normal(0, .5) + (1.2 if y < .5 * h else .3); dx, dy = np.cos(a) * ln / 2, np.sin(a) * ln / 2; d.line([(x - dx, y - dy), (x + dx, y + dy)], fill=tuple(int(q) for q in np.clip(c, 0, 255)), width=int(wd * (.6 + .7 * r.random())))
    a = np.asarray(out).astype(float)[::-1] / 255; return (a * .86 + a.mean(-1, keepdims=True) * .14) * .93
def basket():
    n = 256; k = 8; Y, X = np.meshgrid(np.arange(n) / n * k, np.arange(n) / n * k, indexing="ij"); fy, fx = Y % 1, X % 1; odd = (np.floor(X) + np.floor(Y)) % 2; a = np.where(odd > 0, np.sin(fy * np.pi) * (.6 + .4 * np.sin(fx * np.pi)), np.sin(fx * np.pi) * (.6 + .4 * np.sin(fy * np.pi))); return ramp(np.clip(a * .8 + .25 * noise(n, n, 40, 40, 41, 2), 0, 1), [(0, "1c1410"), (.4, "57412f"), (1, "9a7d5d")])
# spines: 64 columns by 4 rows of invented, wordless book backs; row 0 also holds paper
CC, CR, AT = 48, 4, 1024
def spines(cols):
    im = Image.new("RGB", (AT, AT), "#e9e1cf"); d = ImageDraw.Draw(im); r = np.random.default_rng(9); cw, ch = AT / CC, AT / CR
    for i, c in enumerate(cols):
        x0, y0 = (i % CC) * cw, (i // CC) * ch; c = np.array(c) * 255; T_ = lambda q: tuple(int(v) for v in np.clip(q, 0, 255)); d.rectangle([x0, y0, x0 + cw, y0 + ch], fill=T_(c)); L = c.mean(); ink = c * .35 if L > 130 else c * .4 + 150; alt = c * (.7 if L > 120 else 1.5) + r.normal(0, 14, 3); style = r.integers(5)
        if style in (0, 3): [d.rectangle([x0, y0 + ch * q, x0 + cw, y0 + ch * (q + .012)], fill=T_(ink)) for q in (.07, .10, .86, .89)]
        if style in (1, 4): d.rectangle([x0, y0 + ch * .70, x0 + cw, y0 + ch * (.80 + .1 * r.random())], fill=T_(alt))
        if style == 2: d.rectangle([x0, y0, x0 + cw, y0 + ch * .18], fill=T_(alt)); d.ellipse([x0 + cw * .3, y0 + ch * .90, x0 + cw * .7, y0 + ch * .90 + cw * .4], fill=T_(ink))
        if r.random() < .7:                                            # a faint rubbed streak where a title would be, never letters
            q = r.uniform(.25, .65); a = r.uniform(.2, .4); b = a + r.uniform(.12, .32); x = x0 + cw * r.uniform(.40, .52); d.line([(x, y0 + ch * a), (x, y0 + ch * b)], fill=T_(ink * q + c * (1 - q)), width=int(r.integers(2, 6)))
            if r.random() < .4: d.line([(x0 + cw * .3, y0 + ch * (b + .06)), (x0 + cw * .3, y0 + ch * (b + .14))], fill=T_(ink * .4 + c * .6), width=2)
        d.rectangle([x0, y0, x0 + 1.5, y0 + ch], fill=T_(c * .72)); d.rectangle([x0 + cw - 2, y0, x0 + cw, y0 + ch], fill=T_(c * .8))
    y0 = (CR - 1) * ch; d.rectangle([0, y0, AT, AT], fill="#e7dfcd"); [d.line([(0, y), (AT * .24, y)], fill="#d4cab4", width=1) for y in range(int(y0), AT, 4)]    # page edges, left quarter
    for px in (.27, .62):                                                                                                                                           # two printed-looking pages: only grey dashes
        x0, x1 = AT * px, AT * (px + .33); d.rectangle([x0, y0, x1, AT], fill="#f3ecdc"); y = y0 + 26
        while y < AT - 24:
            x = x0 + 28
            while x < x1 - 28: s = r.integers(8, 34); d.line([(x, y), (min(x + s, x1 - 28), y)], fill="#b9b1a2", width=2); x += s + 7
            y += 12 if r.random() < .85 else 24
    return np.asarray(im.filter(ImageFilter.GaussianBlur(.5))).astype(float)[::-1] / 255

wood = mat("birch", image=image("birch", birch()), rough=.42); matte = vcol(); gloss = vcol("gloss", .20); mats = mat("yogamat", image=image("yogamat", marble()), rough=.82); silkm = mat("silk", (.0135, .013, .0155), .50, two=True); nylon = mat("nylon", (.014, .014, .016), .8); steel = mat("steel", (.40, .43, .46), .34, .75); chrome = mat("chrome", (.75, .75, .74), .16, 1.); red = mat("locker", (.64, .028, .021), .36)
dancem = mat("dancer", (.36, .0012, .018), .36, .20); yan = mat("yantra", image=image("yantra", yantra()), rough=.6); oil = mat("rooster", image=image("rooster", rooster()), rough=.5); fur = mat("fur", (.80, .77, .72), 1., two=True); shade = mat("shade", (.80, .72, .58), .9, two=True, emit=(1, .62, .30, 0.)); brass = mat("brass", (.62, .40, .13), .26, 1.); weave = mat("basket", image=image("basket", basket()), rough=.85, scale=7)
def mesh(name, v, f, m, uv=None, smooth=True, fix=True):
    bm = bmesh.new(); V = [bm.verts.new(P(*p)) for p in v]; L = bm.loops.layers.uv.new("UVMap")
    for q in f:
        try: g = bm.faces.new([V[i] for i in q])
        except ValueError: continue
        if uv is not None: [setattr(l[L], "uv", uv[i]) for l, i in zip(g.loops, q)]
    if fix: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bm(name, bm, m, smooth=smooth)
def spline(p, step):      # Catmull-Rom through points, resampled evenly
    p = np.asarray(p, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(q) - 2): t = np.linspace(0, 1, 14, endpoint=False)[:, None]; a, b, c, d = q[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [p[-1:]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]; k = max(2, int(s[-1] / step)); t = np.linspace(0, s[-1], k + 1); return np.stack([np.interp(t, s, out[:, i]) for i in range(p.shape[1])], 1), t
def sweep(name, pts, r, m, n=8, step=.012, lay=0., strands=3, flat=1., up=None):   # rope, straps, tails: radius may be a function of 0..1
    p, s = spline(pts, step); K = len(p); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12; u = np.array(up if up else ([0, 1, 0] if abs(T[0][1]) < .9 else [1, 0, 0]), float); V = []
    for i in range(K):
        u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u) + 1e-12; w = np.cross(T[i], u); rr = r(i / (K - 1)) if callable(r) else r
        for j in range(n): a = 2 * np.pi * j / n; q = rr * (1 + (.22 * np.cos(strands * a - lay * s[i]) if lay else 0)); V.append(p[i] + q * (np.cos(a) * u * flat + np.sin(a) * w))
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(K - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((K - 1) * n, K * n))]; return mesh(name, V, f, m)
def across(o):            # turn the wood grain upright
    for l in o.data.uv_layers.active.data: u, v = l.uv; l.uv = (v, u + .37)
    return o
def soften(o, amp, scale, seed=0):
    r = np.random.default_rng(seed); ph = r.random((6, 3)) * 6.28; fr = r.normal(0, 1, (6, 3)) * scale
    for v in o.data.vertices: c = np.array(v.co); s = np.sin(fr @ c + ph[:, 0]); v.co += v.normal * float(amp * s.mean() * 2)
    return o

# ---- the bookcase and its desk, in the north-west corner
X0, X1 = -4.86, -3.60; XM = (X0 + X1) / 2; BW = X1 - X0; DEEP = .285; TOP = F + .745; ZB = N + .012; LEV = [TOP, F + 1.085, F + 1.395, F + 1.715, F + 2.045]
for x in (X0 + .011, X1 - .011): across(box("side", .022, LEV[4] + .045 - TOP, DEEP, (x, TOP, ZB + DEEP / 2), wood, bevel=.003))
box("back", BW - .04, LEV[4] - TOP, .008, (XM, TOP, ZB + .004), wood, bevel=0)
for y in LEV[1:]: box("shelf", BW - .044, .020, DEEP - .012, (XM, y - .020, ZB + DEEP / 2 + .006), wood, bevel=.002); box("lip", BW - .044, .046, .018, (XM, y - .044, ZB + DEEP - .010), wood, bevel=.003)
box("desk", BW + .09, .028, .64, (XM + .005, TOP - .028, ZB + .322), wood, bevel=.004)
for x in (X0 + .0125, X1 - .0125): across(box("leg", .025, TOP - .028 - F, .56, (x, F, ZB + .29), wood, bevel=.003))
box("rail", BW - .05, .13, .02, (XM, TOP - .16, ZB + .05), wood, bevel=.002)
for k in (0, 1): y = LEV[4] + .02 - .06 * k; sweep("hook", [(X1, y, ZB + .20), (X1 + .035, y - .004, ZB + .205), (X1 + .06, y + .02, ZB + .215), (X1 + .085, y + .05, ZB + .22)], .005, chrome, n=6)
# books: (count, colours, height range, thickness range)
def jig(c, a): q = rgb(c); q = q * .84 + q.mean() * .16; return np.clip(q * rng.uniform(.88, 1.08) + rng.normal(0, a, 3), .02, .97)
ROWS = [
 (LEV[3], 0, .05, 1.10, [(5, ["b01a20", "8c1420", "c22a2a"], (.19, .23)), (3, ["a03a3c", "b5383a", "7e2028"], (.20, .235)), (3, ["d9604a", "e2703f", "d88a72"], (.17, .22)), (4, ["efe2b0", "e8d9a0", "d9c98a"], (.19, .24)), (4, ["e6cf2e", "efdb3a", "d8bd3a"], (.18, .24)), (4, ["dcc0a0", "e3cdb2", "d9b79a"], (.23, .27)), (3, ["6f9a6a", "4a8a5e"], (.19, .23)), (3, ["3fae8c", "2f9a86"], (.23, .29)), (6, ["2f7f86", "2a6f7d", "3a8791"], (.21, .26)), (5, ["2b6fa0", "33649a", "2e4f86"], (.22, .27)), (4, ["5a4a92", "4a3b80", "6b57a0"], (.22, .26))]),
 (LEV[2], 1, .07, 1.17, [(4, ["1c2540", "16203a", "232c50"], (.23, .27)), (4, ["27508a", "2f64a4", "24457a"], (.22, .26)), (3, ["6fa3cf", "8fb8d8"], (.22, .25)), (5, ["3a3a56", "4c4766", "5b4f74"], (.20, .245)), (3, ["b84a72", "cc6488", "a83e62"], (.21, .25)), (2, ["c9a6bd", "b893b4"], (.21, .24)), (6, ["e8e4dc", "dedad2", "f0ece4"], (.21, .26)), (6, ["bdbab4", "a7a49e", "8f8d88"], (.21, .27)), (5, ["5b5f5c", "717570", "d6d3cc"], (.21, .26))]),
 (LEV[1], 2, .11, 1.17, [(10, ["17171a", "1f1f23", "111114", "2a262a"], (.19, .25)), (8, ["1c1c20", "262a2c", "33222a", "101013"], (.20, .245)), (16, ["ece9e2", "f3f0ea", "dcd8d0", "cfccc6"], (.19, .27)), (4, ["2a2a2e", "b9b6b0"], (.18, .23))]),
 (TOP, 3, .06, .40, [(3, ["d8c9b0", "a33a3a", "e6e2d8"], (.21, .24)), (6, ["1a1a1f", "242433", "2b2b2f"], (.21, .26))]),
 (TOP, 4, .47, .95, [(3, ["1c2a4a", "18181c"], (.22, .25)), (2, ["a02c38", "dfe3ea"], (.22, .25)), (3, ["d9cf5a", "2f5f4a", "3d7a5e"], (.22, .255)), (4, ["24483e", "1f3a34", "e9e6de"], (.22, .25))])]
LEAN = {0: lambda q: 0, 1: lambda q: -.26 * max(0, (q - .52) / .48) ** .7 if q > .52 else 0, 2: lambda q: -.16 if .47 < q < .86 else 0, 3: lambda q: -.10 if q < .3 else -.52, 4: lambda q: .10 if q < .25 else .42}
cols, BK = [], []; special = {(0, 1): "book_red", (1, 6): "book_blue", (2, 26): "book_white"}
for y, rid, a, b, groups in ROWS:
    L = [(jig(cs[rng.integers(len(cs))], .022), rng.uniform(*hr), rng.uniform(.014, .036)) for n, cs, hr in groups for _ in range(n)]; tot = sum(t / math.cos(LEAN[rid]((i + .5) / len(L))) for i, (_, _, t) in enumerate(L)); k = (b - a) / tot; x = X0 + a
    for i, (c, h, t) in enumerate(L):
        q = LEAN[rid]((i + .5) / len(L)); t *= k; cols.append(c); BK.append((special.get((rid, i)), x, y, q, h, t * .97, rng.uniform(.145, .185), ZB + DEEP - .035 - rng.uniform(0, .022), len(cols) - 1)); x += t / math.cos(q)
cols.append(np.array([.55, .74, .80]))
assert len(cols) <= CC * (CR - 1), len(cols)
bookm = mat("books", image=image("books", spines(cols)), rough=.6)
def book(h, t, d, i):      # stands on y=0, back towards +z at z=0, x 0..t; returns verts, faces, uvs
    V, Fc, U = [], [], []; cx, cy = i % CC / CC, 1 - (i // CC + 1) / CR; cu = lambda u, v: (cx + (.03 + .94 * u) / CC, cy + (.004 + .992 * v) / CR)
    def slab(x0, x1, y0, y1, z0, z1, kind):
        b = len(V); V.extend([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)):
            Fc.append([b + j for j in q]); U.append([cu((V[b + j][0] - x0) / (x1 - x0), (V[b + j][1] - y0) / (y1 - y0)) if kind == "s" else cu(.12, (V[b + j][1]) / h) if kind == "c" else (.02 + .2 * (V[b + j][2] - z0) / (z1 - z0), .02 + .2 * (V[b + j][0] - x0) / (x1 - x0)) for j in q])
    e = .0022; slab(0, e, 0, h, -d, -.002, "c"); slab(t - e, t, 0, h, -d, -.002, "c"); slab(e, t - e, .003, h - .004, -d + .005, -.003, "p")
    b = len(V); n = 5
    for yy in (0, h):
        for j in range(n): a = j / (n - 1); V.append((a * t, yy, -.002 + .22 * min(t, .03) * math.sin(math.pi * a)))
    for j in range(n - 1): Fc.append([b + j, b + j + 1, b + n + j + 1, b + n + j]); U.append([cu(j / (n - 1), 0), cu((j + 1) / (n - 1), 0), cu((j + 1) / (n - 1), 1), cu(j / (n - 1), 1)])
    for r in (0, n): Fc.append([b + r + j for j in range(n)][::(-1 if r == 0 else 1)]); U.append([cu(.1, .5)] * n)
    return np.array(V), Fc, U
def bookmesh(name, parts, flat_open=False):
    bm = bmesh.new(); L = bm.loops.layers.uv.new("UVMap")
    for V, Fc, U in parts:
        vs = [bm.verts.new(P(*p)) for p in V]
        c0 = sum((v.co for v in vs), Vector()) / len(vs)      # a book is convex: every face looks away from its middle
        for q, u in zip(Fc, U):
            g = bm.faces.new([vs[i] for i in q]); [setattr(l[L], "uv", c) for l, c in zip(g.loops, u)]; g.normal_update()
            if not flat_open and g.normal.dot(g.calc_center_median() - c0) < 0: g.normal_flip()
    if flat_open: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bm(name, bm, bookm, smooth=False)
allb = []
for name, x, y, q, h, t, d, z, i in BK:
    V, Fc, U = book(h, t, d, i); c, s = math.cos(q), math.sin(q); V = np.stack([x + V[:, 0] * c + V[:, 1] * s + (t * 0 if q >= 0 else -h * s * 0), y + (V[:, 1] * c - V[:, 0] * s) + max(0, t * s) + .0005, z + V[:, 2]], 1)
    if q < 0: V[:, 0] += 0
    (ix(name, bookmesh(name, [(V, Fc, U)])) if name else allb.append((V, Fc, U)))
def flatbook(x, y, z, ry, c_i, h=.24, t=.02, d=.17):   # lying down
    V, Fc, U = book(h, t, d, c_i); V = np.stack([V[:, 2] + d / 2, V[:, 0], V[:, 1] - h / 2], 1); a = math.radians(ry); allb.append((np.stack([x + V[:, 0] * math.cos(a) + V[:, 2] * math.sin(a), y + V[:, 1], z - V[:, 0] * math.sin(a) + V[:, 2] * math.cos(a)], 1), Fc, U))
flatbook(X0 + .10, LEV[3], ZB + .235, 97, 2, .25, .012, .05); flatbook(X1 - .13, TOP, ZB + .50, 8, len(cols) - 1, .30, .010, .22)
bookmesh("books", allb)
# an open book, hidden until somebody reads: node origin at its spine
def openbook():
    V, Fc, U = [], [], []; n = 10; D, H = .155, .23
    for sd, pu in ((-1, .27), (1, .62)):
        b = len(V); prof = [(D * k / n, .004 + .017 * math.sin(math.pi * min(1, (k / n) ** .55 * 1.02)) * (1 - .55 * k / n) + .006) for k in range(n + 1)]
        for k, (x, y) in enumerate(prof): V += [(sd * x, y, -H / 2), (sd * x, y, H / 2)]
        for k in range(n): Fc.append([b + 2 * k, b + 2 * k + 1, b + 2 * k + 3, b + 2 * k + 2]); f0, f1 = (k / n, (k + 1) / n) if sd > 0 else (1 - k / n, 1 - (k + 1) / n); U.append([(pu + .33 * f0, .245), (pu + .33 * f0, .005), (pu + .33 * f1, .005), (pu + .33 * f1, .245)])
        b2 = len(V); V += [(sd * x, .003, zz) for x in (0, D) for zz in (-H / 2, H / 2)]; e = b + 2 * n
        for q in ([e, e + 1, b2 + 3, b2 + 2], [b2, b2 + 1, b2 + 3, b2 + 2]): Fc.append(q); U.append([(.02, .02), (.2, .02), (.2, .03), (.02, .03)])
        for zz in (0, 1): Fc.append([b + 2 * k + zz for k in range(n + 1)] + [b2 + 2 + zz, b2 + zz]); U.append([(.02 + .18 * k / n, .05) for k in range(n + 1)] + [(.2, .02), (.02, .02)])
    return V, Fc, U
ob = bookmesh("ob", [openbook()], True); ob.data.shade_smooth(); sharp(ob, 50); cover = box("obc", .325, .004, .245, (0, -.0015, 0), gloss, bevel=.0012); tint(cover, (.35, .02, .03), gloss); o = ix("open_book", ob, cover); pivot(o, 0, 0, 0); o.matrix_world = Matrix.Translation(P(X0 + .3, TOP - .3, ZB + .3))
# on top: three red string pictures and the white gourd
for k in range(3):
    cx, w, h, y0, z0 = X0 + .30 + k * .315, .265, .335, LEV[4] + .001, ZB + .10; lean = .16; pt = lambda u, v, o=0: (cx + u * w / 2, y0 + v * h * math.cos(lean), z0 - v * h * math.sin(lean) + o)
    for a, b in (((-1, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, 0))): tint(sweep("sf", [pt(*a), pt((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), pt(*b)], .0085, matte, n=4, step=.2, up=[.6, .6, .5]), (.36, .010, .022))
    r = np.random.default_rng(50 + k); T_ = lambda a, b, s=0., rr=.0014: tint(sweep("st", [pt(*a, .004), pt((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - s, .006), pt(*b, .004)], rr, matte, n=3, step=.03), (.40, .012, .028))
    tx = (-.05, -.15, .25)[k]; hub = (tx, (.5, .42, .48)[k]); [T_((tx + r.normal(0, .025), 0), (tx + r.normal(0, .03), 1), 0, .0022) for _ in range(4 if k else 3)]
    for j in range((8, 15, 13)[k]): sd = 1 if j % 2 else -1; e = (sd, r.random()) if j % 3 else (sd * r.random(), 1 if r.random() < .5 else 0); T_((hub[0], hub[1] + r.normal(0, .10)) if k else (tx, .95 - .1 * j), e, .06 * r.random())
    if k == 2: tint(ball("knot", .017, pt(*hub, .008), matte, 2, (1.3, 1, .7)), (.42, .012, .03))
g = lathe("gourd", [(.001, 0), (.06, .004), (.090, .035), (.098, .080), (.086, .130), (.064, .168), (.055, .195), (.055, .225), (.046, .252), (.026, .272), (.009, .284), (.007, .305), (.001, .307)], (X0 + .30 + 2 * .315 - .055, LEV[4] + .001, ZB + .175), matte, n=40)
g = subsurf(g, 1); soften(g, .006, 90, 3); tint(g, (.74, .69, .56)); tint(cyl("stem", .005, .03, (X0 + .872, LEV[4] + .305, ZB + .178), matte, r2=.003, n=8, rz=18), (.36, .27, .14))
# small things on the shelves
yarn = lambda at, r, c, seed: [tint(soften(ball("yarn", r, at, matte, 3), r * .05, 160, seed), c)] + [tint(sweep("yw", [(at[0] + r * 1.01 * (math.cos(a) * u[0] + math.sin(a) * v[0]), at[1] + r * 1.01 * (math.cos(a) * u[1] + math.sin(a) * v[1]), at[2] + r * 1.01 * (math.cos(a) * u[2] + math.sin(a) * v[2])) for a in np.linspace(0, 6.3, 12)], .0022, matte, n=3, step=.02), tuple(np.array(c) * q)) for s in range(9) for q in [(.75 + .5 * ((s * 7) % 5) / 5)] for M in [np.linalg.qr(np.random.default_rng(seed * 31 + s).normal(size=(3, 3)))[0]] for u, v in [(M[0], M[1])]]
yarn((X0 + .70, LEV[3] + .044, ZB + DEEP - .040), .046, (.50, .012, .022), 1)
for dx, dep in ((-.02, .10), (.025, .13)): x = X0 + .70 + dx; tint(sweep("thread", [(x, LEV[3] + .03, ZB + DEEP + .004), (x - .003, LEV[3] - .03, ZB + DEEP + .006), (x + .004, LEV[3] - dep, ZB + DEEP + .005), (x + .02 + dx, LEV[3] - dep - .02, ZB + DEEP + .004)], .0012, matte, n=3, step=.02), (.5, .012, .022))
tint(ball("lilac", .042, (X0 + .735, LEV[2] + .038, ZB + DEEP - .036), gloss, 3, (1, .95, 1)), (.34, .20, .56), gloss); tint(lathe("figure", [(.001, 0), (.016, .001), (.018, .02), (.010, .035), (.014, .048), (.010, .064), (.001, .070)], (X0 + .045, LEV[2] + .001, ZB + DEEP - .04), gloss, n=14), (.24, .40, .38), gloss)
q = box("snap", .10, .135, .008, (X0 + .07, LEV[1] + .002, ZB + .215), matte, ry=28, rx=-12, bevel=.002); tint(q, (.20, .11, .06)); q = box("snap2", .078, .110, .003, (X0 + .0725, LEV[1] + .015, ZB + .2195), matte, ry=28, rx=-12, bevel=0); tint(q, (.42, .33, .27))
tint(cyl("polish", .010, .035, (X0 + .47, LEV[1] + .001, ZB + .245), gloss, n=14), (.62, .50, .48), gloss); tint(cyl("cap", .007, .032, (X0 + .47, LEV[1] + .036, ZB + .245), gloss, n=12), (.03, .02, .02), gloss)
def tape(at, r, h, c, rx=0): return tint(lathe("tape", [(r * .62, 0), (r, 0), (r, h), (r * .62, h), (r * .62, 0)], at, gloss, n=28), c, gloss)
tape((X0 + .54, LEV[1] + .001, ZB + .235), .038, .030, (.80, .47, .07))
for k in range(9): x, z = X0 + .80 + .034 * k + rng.normal(0, .006), ZB + .245 + rng.normal(0, .009); tint(box("bit", .012 + .02 * rng.random(), .006 + .008 * rng.random(), .012, (x, LEV[1] + .001, z), matte, ry=rng.random() * 180, bevel=.002, seg=1), [(.05, .05, .05), (.45, .43, .40), (.20, .22, .16), (.55, .40, .2)][k % 4])
tint(cyl("vial", .009, .045, (X0 + .93, LEV[1] + .001, ZB + .235), gloss, n=12), (.05, .06, .04), gloss)
# the desk in use
def fallen(name, w, d, at, c, seed, ry=0, gather=.78, amp=.03, on=(), thick=.004, n=44, under=(), bend=.12):
    """a piece of cloth or soft leather let go of just above the desk: it falls in its own folds. A real hem all round; its hollows are painted a little darker"""
    m = max(12, int(round(n * d / w))); U, V_ = np.meshgrid(np.linspace(-.5, .5, n + 1), np.linspace(.5, -.5, m + 1)); q = lambda k: D.slow(m + 1, n + 1, 6, seed + k); a, b = U * w * gather, V_ * d * gather; t = U * np.cos(seed) + V_ * d / w * np.sin(seed); h = amp * (1 + np.sin(2 * math.pi * (3.4 * t + .45 * q(1)))) + amp * .6 * (1 + np.sin(2 * math.pi * (1.9 * (U * np.sin(seed) - V_ * np.cos(seed)) + .3 * q(2)))) * .5
    ca, sa = math.cos(math.radians(ry)), math.sin(math.radians(ry)); a, b = a + .012 * q(3), b + .012 * q(4); X = np.stack([at[0] + a * ca + b * sa, at[1] + .012 + max([0] + [o[1] for o in on]) + h, at[2] - a * sa + b * ca], -1)
    desk = D.sd_box((at[0], at[1] - .05, ZB + .32), (1, .05, .32), .004); rr = X[..., 1]; X[..., 1] = rr - .010; V = D.drop(X, (w, d), [desk] + [D.sd_height(o[0], base=at[1] - .01, lift=thick + .006) for o in on] + list(under), BUILD.parent / "w_house" / "movement", name.replace(" ", "_"), steps=36, bend=bend * .15, thick=.008, dist=thick * .9, mu=1., damp=.86)
    a_, b_ = np.meshgrid(np.linspace(-1, 1, n + 1), np.linspace(-1, 1, m + 1)); L = D.gsmooth(D.sample(V, .5 + a_ / 2 * (1 - .03 * np.abs(b_) ** 7), .5 + b_ / 2 * (1 - .03 * np.abs(a_) ** 7)), 1); L = D.above(L, [o_[0] for o_ in on], thick + .004) if on else L; o = D.sheet(name, D.B(L), matte, thick=thick, lip=1, back=.010); o.data.materials.clear(); tint(o, c); D.hollows(o, L, .7, .009, 8); return L, float(V[..., 1].max() - at[1])
bagv = fallen("canvas bag", .34, .23, (X0 + .20, TOP, ZB + .45), (.74, .70, .60), 3, 14, .60, .030, thick=.006, n=26); tint(sweep("handle", [(X0 + .10, TOP + .02, ZB + .50), (X0 + .055, TOP + .010, ZB + .56), (X0 + .09, TOP + .008, ZB + .60), (X0 + .15, TOP + .018, ZB + .545)], .006, matte, n=6, flat=.35), (.70, .66, .55))
silk1 = fallen("silk scrap", .40, .26, (X0 + .53, TOP, ZB + .45), (.62, .46, .10), 8, -16, .70, .020, thick=.005, n=28); silk2 = fallen("scrap2", .23, .16, (X0 + .54, TOP, ZB + .47), (.72, .60, .20), 9, -8, .70, .016, on=[silk1], thick=.005, n=26)
fallen("leaf", .27, .17, (X0 + .48, TOP, ZB + .345), (.20, .11, .04), 12, 25, .62, .036, on=[silk1, silk2], thick=.007, n=28, bend=.35); fallen("clear", .20, .13, (X0 + .78, TOP, ZB + .40), (.40, .34, .33), 14, 12, .74, .014, thick=.004, n=16)
tint(lathe("glue", [(.001, 0), (.021, .001), (.022, .010), (.022, .085), (.017, .102), (.009, .110), (.008, .122), (.0035, .142), (.001, .143)], (X0 + .74, TOP, ZB + .50), gloss, n=20), (.78, .74, .62), gloss); tint(cyl("gluecap", .0225, .016, (X0 + .74, TOP + .004, ZB + .50), gloss, n=20), (.10, .06, .22), gloss)
q = tape((X0 + .845, TOP, ZB + .475), .055, .038, (.46, .28, .66)); tint(cyl("tapehole", .034, .030, (X0 + .845, TOP + .001, ZB + .475), gloss, n=20), (.62, .50, .72), gloss); tape((X0 + .255, TOP, ZB + .325), .036, .045, (.72, .55, .05))
wb = lambda w, h, d, at, ry: tint(box("wb", w, h, d, at, gloss, ry=ry, bevel=.004), (.72, .71, .69), gloss); wb(.165, .075, .10, (X0 + .955, TOP, ZB + .345), 3); tint(box("wbin", .10, .002, .055, (X0 + .955, TOP + .0745, ZB + .34), matte, ry=3, bevel=0), (.16, .15, .15))
for dx, dz, k in ((1.055, .245, 1.), (1.135, .30, 1.1), (1.09, .20, .8)): tint(lathe("bottle", [(.001, 0), (.034 * k, .002), (.036 * k, .012), (.036 * k, .11 * k), (.028 * k, .135 * k), (.013, .155 * k), (.012, .185 * k), (.014, .187 * k), (.014, .205 * k), (.001, .206 * k)], (X0 + dx, TOP, ZB + dz), gloss, n=22), (.012, .016, .05), gloss)
for c, dx, dz in (((.30, .55, .62), -.05, 0), ((.62, .45, .60), .04, .05), ((.70, .66, .40), .05, -.07), ((.66, .30, .30), -.03, .09)): tint(box("patchw", .055, .0006, .05, (X1 - .13 + dx, TOP + .0101, ZB + .50 + dz), matte, ry=8, bevel=0), c)
tint(sweep("keys", [(X0 + 1.02, TOP + .003, ZB + .47), (X0 + 1.035, TOP + .004, ZB + .49), (X0 + 1.02, TOP + .003, ZB + .505), (X0 + 1.005, TOP + .004, ZB + .49), (X0 + 1.02, TOP + .003, ZB + .47)], .0016, matte, n=4, step=.006), (.3, .4, .5))
def mug(at, c, ry=0, r=.038, h=.088): x, y, z = at; o = tint(lathe("mug", [(.001, .004), (r * .82, .001), (r * .95, .006), (r, .03), (r, h), (r - .004, h), (r - .005, .012), (.001, .010)], at, gloss, n=30), c, gloss); a = math.radians(ry); H_ = [(x + math.cos(a) * d, y + v, z - math.sin(a) * d) for d, v in ((r - .003, h * .82), (r + .022, h * .80), (r + .028, h * .5), (r + .014, h * .24), (r - .003, h * .2))]; tint(sweep("mh", H_, .005, gloss, n=6, step=.012), c, gloss); return tint(cyl("tea", r - .005, .002, (x, y + h * .72, z), gloss, n=24, bevel=0), (.09, .035, .012), gloss)
mug((X0 + .36, TOP, ZB + .565), (.10, .25, .27), 200)
# under the desk
bag = ball("bag", .19, (X0 + .33, F, ZB + .26), matte, 4, (1.15, .72, .9))
for v in bag.data.vertices: v.co.z = max(v.co.z, -.115) + .115
bag = soften(bag, .022, 34, 5) or bag; bag = mod(bag, "DECIMATE", ratio=.30); tint(bag, (.016, .016, .018)); [tint(sweep("bagh", [(X0 + .22, F + .21, ZB + .26 + s), (X0 + .28, F + .30, ZB + .27 + s), (X0 + .38, F + .30, ZB + .27 + s), (X0 + .44, F + .21, ZB + .26 + s)], .008, matte, n=6, flat=.4), (.015, .015, .018)) for s in (-.03, .05)]
bs = box("basket", .30, .27, .27, (X1 - .25, F, ZB + .24), weave, bevel=.03, seg=3); sweep("brim", [(X1 - .25 + a * .145, F + .272, ZB + .24 + b * .13) for a, b in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))], .012, weave, n=6, step=.03); tint(box("binside", .25, .004, .22, (X1 - .25, F + .272, ZB + .24), matte, bevel=0), (.02, .015, .012)); D.hollows(tint(D.sheet("cloth in basket", D.B(D.gsmooth(np.stack(np.broadcast_arrays(*(lambda U, V_: (X1 - .25 + U * .24, F + .275 + .016 * np.sin(11 * U * 2 + 5 * V_ * 2 + 1) + .014 * np.sin(17 * V_ - 9 * U) + .035 * np.clip(1 - 4 * (U ** 2 + V_ ** 2), 0, 1), ZB + .24 + V_ * .21))(*np.meshgrid(np.linspace(-.5, .5, 25), np.linspace(.5, -.5, 23)))), -1), 1)), matte, thick=.006, lip=1, back=.015), (.10, .09, .16)), np.stack(np.broadcast_arrays(*(lambda U, V_: (U, F + .275 + .016 * np.sin(22 * U + 10 * V_ + 1) + .014 * np.sin(17 * V_ - 9 * U), V_))(*np.meshgrid(np.linspace(-.5, .5, 25), np.linspace(.5, -.5, 23)))), -1))

# ---- the red rope in its pail, spilling over the floor
px, pz = -4.70, -3.42; tint(lathe("pail", [(.001, .002), (.105, .002), (.110, .01), (.128, .26), (.136, .268), (.136, .280), (.126, .280), (.118, .262), (.100, .02), (.001, .02)], (px, F, pz), gloss, n=36), (.016, .016, .018), gloss); tint(lathe("label", [(.1155, .07), (.1245, .19)], (px, F, pz), matte, n=36), (.52, .52, .53)); RED = (.46, .008, .028)
r = np.random.default_rng(12)
def loops(n, rad, y0, y1, seed, k=7): rr = np.random.default_rng(seed); a = rr.random() * 6.28; return [(px + math.cos(a + i * 6.28 / k) * rad * rr.uniform(.68, 1.08), F + y0 + (y1 - y0) * i / (n * k) + rr.normal(0, .012), pz + math.sin(a + i * 6.28 / k) * rad * rr.uniform(.68, 1.08)) for i in range(n * k)]
for s, (n, rad, y0, y1) in enumerate(((2, .10, .22, .25), (3, .115, .25, .30), (3, .118, .28, .33), (3, .10, .31, .37), (2, .07, .35, .40))): tint(sweep("rope", loops(n, rad, y0, y1, 60 + s), .0105, matte, n=6, step=.014, lay=170, strands=2), tuple(np.array(RED) * r.uniform(.8, 1.15)))
for s in range(3): d = .035 * (s - 1); tint(sweep("ropeend", [(px + .03, F + .365, pz + .02 + d), (px + .10, F + .35 + .01 * s, pz + .11 + d * .6), (px + .125, F + .24, pz + .155 + d), (px + .13 + d, F + .10, pz + .185 + d), (px + .11 + d * .7, F + .013, pz + .24 + d), (px + .02 + d, F + .012, pz + .33 + .5 * d), (px + .06 - d, F + .012, pz + .42 - d), (px - .03 + 1.5 * d, F + .012, pz + .47 + d), (px + .05, F + .012 + .012 * s, pz + .52 + d)], .0105, matte, n=6, step=.014, lay=170, strands=2), tuple(np.array(RED) * (.9 + .12 * s)))

# ---- the leaning mirror's black frame (the glass is the engine's)
mr = next(m for m in PLAN["mirrors"] if m["id"] == "m_movement"); mx, my, mz = mr["at"]; mw, mh = mr["w"], mr["h"]; Mm = Matrix.Translation(P(mx, my, mz)) @ Matrix.Rotation(math.radians(mr["yaw"]), 4, "Z") @ Matrix.Rotation(math.radians(-mr["tilt"]), 4, "X")
foot = my - math.cos(math.radians(3)) * mh / 2 - F - .002
for u, v, w, h in ((0, mh / 2 + .010, mw + .044, .022), (0, -mh / 2 - foot / 2 + .001, mw + .044, foot), (mw / 2 + .010, 0, .022, mh), (-mw / 2 - .010, 0, .022, mh)): q = box("mf", w, h, .026, (0, 0, 0), gloss, bevel=.003, base=False); q.matrix_world = Mm @ Matrix.Translation((u, .004, v)); tint(q, (.010, .010, .011), gloss)
q = box("mback", mw, mh, .006, (0, 0, 0), matte, bevel=0, base=False); q.matrix_world = Mm @ Matrix.Translation((0, .010, 0)); tint(q, (.02, .02, .02))

# ---- the dancer: a red metal cut-out standing a finger's width off the wall
def cut(name, pts, step=12, holes=()):
    p = np.array(pts, float); q, _ = spline(np.vstack([p, p[:1]]), step); cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = .0012; cu.bevel_depth = .0014; cu.bevel_resolution = 0; K = .00118
    for ring in [q] + [spline(np.vstack([h, h[:1]]).astype(float), 5)[0] for h in holes]:
        sp = cu.splines.new("POLY"); sp.points.add(len(ring) - 2); sp.use_cyclic_u = True
        for a, b in zip(sp.points, ring[:-1]): a.co = ((b[0] - 680) * K, (770 - b[1]) * K, 0, 1)
    t = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(t); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); return np.array([v.co[:] for v in me.vertices]), [tuple(f.vertices) for f in me.polygons]
DY, DZ, DX = 1.832, mz, W + .020
def welded(name, v, f, m):
    bm = bmesh.new(); V = [bm.verts.new(P(*q)) for q in v]
    for q in f:
        if len(set(q)) > 2: bm.faces.new([V[i] for i in q])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return from_bm(name, bm, m)
def hang(name, V, Fc, bulge=0): return sharp(welded(name, [(DX + z + bulge * math.exp(-((x + .06) / .22) ** 2 - ((y - .33) / .2) ** 2), DY + y, DZ - x) for x, y, z in V], Fc, dancem), 30)
body = [(572, 278), (545, 285), (500, 300), (440, 318), (340, 322), (270, 318), (210, 300), (165, 284), (138, 270), (122, 276), (140, 290), (106, 284), (100, 296), (128, 306), (98, 312), (100, 326), (130, 330), (112, 344), (128, 356), (160, 356), (200, 348), (270, 343), (340, 360), (385, 395), (430, 412), (470, 400), (515, 380), (548, 382), (520, 420), (499, 480), (492, 528), (440, 520), (380, 490), (320, 472), (276, 470), (262, 490), (275, 535), (305, 575), (350, 605), (376, 622), (396, 662), (396, 704), (362, 724), (348, 748), (356, 768), (424, 768), (430, 720), (414, 680), (402, 636), (392, 596), (430, 605), (470, 640), (520, 670), (588, 679), (590, 700), (600, 718), (616, 727), (640, 727), (656, 716), (664, 698), (664, 672), (740, 662), (810, 645), (868, 622), (878, 660), (886, 705), (880, 735), (912, 755), (950, 768), (985, 772), (952, 735), (930, 706), (912, 698), (908, 650), (915, 600), (922, 548), (905, 528), (870, 535), (830, 545), (780, 535), (720, 510), (695, 485), (664, 452), (648, 400), (652, 386), (674, 408), (706, 425), (735, 397), (790, 376), (850, 376), (900, 386), (945, 384), (960, 394), (972, 384), (990, 392), (978, 372), (996, 366), (974, 354), (992, 338), (970, 338), (984, 322), (950, 326), (900, 325), (820, 325), (740, 318), (690, 300), (652, 280), (630, 280), (622, 330), (626, 385), (640, 430), (650, 468), (625, 488), (590, 495), (615, 545), (655, 590), (640, 602), (605, 580), (575, 530), (560, 490), (575, 468), (606, 460), (600, 430), (580, 390), (576, 330)]
hair = [(545, 140), (585, 136), (620, 152), (648, 192), (662, 238), (656, 262), (628, 262), (622, 225), (606, 185), (582, 163), (552, 156), (532, 178), (530, 225), (538, 245), (512, 260), (492, 240), (490, 200), (512, 180), (528, 160)]
braid = [[(601, 679), (616, 686), (636, 686), (652, 678), (655, 686), (638, 696), (614, 696), (598, 688)], [(604, 700), (618, 706), (636, 706), (650, 699), (648, 709), (636, 717), (618, 717), (607, 710)]]
K = .00118; hp = lambda L, o=.002: [(DX + o, DY + (770 - y) * K, DZ - (x - 680) * K) for x, y in L]; parts = [hang("body", *cut("body", body, 11, braid), bulge=.006), hang("hair", *cut("hair", hair, 10))]
rib = lambda L, r=.0045: sweep("ribbon", hp(L), r, dancem, n=5, step=.010); parts += [rib([(536, 244), (556, 256), (574, 284)], .004), rib([(642, 258), (640, 270), (642, 288)], .004), rib([(668, 128), (695, 128), (705, 175), (722, 218), (770, 210), (815, 212), (812, 245), (790, 262), (800, 280), (850, 272), (855, 295), (838, 324)]), rib([(880, 382), (915, 405), (920, 430), (900, 455), (915, 480), (960, 490), (1010, 472), (1042, 470), (1045, 510), (1030, 560), (1030, 590), (1045, 597)])]
ix("dancer", *parts)

# ---- the trampoline by the north window
tx, tz, R = -2.55, -4.02, .50; H = F + .245; seg = 420; th = np.linspace(0, 2 * np.pi, seg, endpoint=False); rf = np.random.default_rng(4); wob_ = 1.6 * np.sin(th * 5) + 1.1 * np.sin(th * 11 + 1) + .7 * np.sin(th * 17 + 2)
ruf = 1 - np.abs(np.sin(th * 41 + wob_)) ** .6 * (.7 + .3 * np.sin(th * 9 + 1)); ruf2 = 1 - np.abs(np.sin(th * 21 + 2 + .8 * wob_)) ** .7      # gathered pleats, uneven like elastic pulls them
prof = [(.374, .003, 0), (.378, .011, .25), (.390, .010, .9), (.412, .007, 1.1), (.438, .003, 1.1), (.464, -.002, 1), (.486, -.008, .8), (.497, -.018, .7), (.4985, -.040, 1.1), (.493, -.060, 1.5), (.482, -.064, 1)]; V = []
for j, (rr, y, k) in enumerate(prof): out_ = min(1, max(0, (rr - .47) / .03)); q = .6 * ruf + .4 * np.roll(ruf2, j * 2); rad = rr + .014 * k * (q - .5) * out_; V += [(tx + a_ * math.cos(t), H + y + .017 * k * (b_ - .45) * (1 - .8 * out_), tz + a_ * math.sin(t)) for a_, b_, t in zip(rad, q, th)]
mesh("skirt", V, [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(prof) - 1) for i in range(seg)], nylon, fix=False); bpy.data.objects["skirt"].data.flip_normals()
if bpy.data.objects["skirt"].data.polygons[seg * 3].normal.z < 0: bpy.data.objects["skirt"].data.flip_normals()
tint(lathe("bluering", [(.380, .006), (.374, .0085), (.356, .0075), (.352, .004)], (tx, H, tz), gloss, n=96), (.009, .060, .56), gloss)
rings, V, Fc = 9, [(tx, H - .010, tz)], []
for j in range(1, rings + 1): q = j / rings; V += [(tx + .356 * q * math.cos(a), H + .004 - .014 * (1 - q * q), tz + .356 * q * math.sin(a)) for a in np.linspace(0, 6.2832, 48, endpoint=False)]
Fc += [(0, 1 + (i + 1) % 48, 1 + i) for i in range(48)] + [(1 + j * 48 + i, 1 + j * 48 + (i + 1) % 48, 1 + (j + 1) * 48 + (i + 1) % 48, 1 + (j + 1) * 48 + i) for j in range(rings - 1) for i in range(48)]; bed = tint(mesh("bed", V, Fc, matte, fix=False), (.032, .033, .036))
if bed.data.polygons[0].normal.z < 0: bed.data.flip_normals()
pivot(ix("tramp_bed", bed), tx, H + .004, tz)
tint(cyl("under", .47, .004, (tx, F + .10, tz), matte, n=40, bevel=0), (.01, .01, .011)) if 0 else None
sweep("ring", [(tx + .472 * math.cos(a), H - .034, tz + .472 * math.sin(a)) for a in np.linspace(0, 6.2832, 25)], .013, steel, n=8, step=.05)
for k in range(6): a = k * math.pi / 3 + .32; c, s = math.cos(a), math.sin(a); sweep("tleg", [(tx + .468 * c, H - .034, tz + .468 * s), (tx + .478 * c, F + .10, tz + .478 * s), (tx + .485 * c, F + .02, tz + .485 * s)], .0125, steel, n=10, step=.06); tint(cyl("tfoot", .018, .03, (tx + .485 * c, F, tz + .485 * s), matte, n=14), (.012, .012, .013))
for k in range(4): a = k * math.pi / 2 + .95; q = box("tag", .045, .002, .026, (tx + .465 * math.cos(a), H + .0245, tz + .465 * math.sin(a)), matte, ry=-math.degrees(a) + 80, rx=0, bevel=0); tint(q, (.55, .56, .57))
hb = F + 1.10; hz = tz - .36
for sx in (-1, 1):
    sweep("pole", [(tx + sx * .38, F + .02, hz), (tx + sx * .385, F + .40, hz), (tx + sx * .39, F + .84, hz), (tx + sx * .388, F + 1.0, hz), (tx + sx * .345, hb - .015, hz), (tx + sx * .25, hb, hz)], .0135, steel, n=12, step=.03); sweep("sleeve", [(tx + sx * .38, F + .02, hz), (tx + sx * .383, F + .25, hz), (tx + sx * .386, F + .50, hz)], .0165, steel, n=12, step=.1); tint(ball("knob", .017, (tx + sx * .386, F + .47, hz + .026), matte, 2), (.012, .012, .013)); tint(cyl("pf", .021, .03, (tx + sx * .38, F, hz), matte, n=14), (.012, .012, .013)); sweep("brace", [(tx + sx * .38, F + .16, hz), (tx + sx * .34, H - .03, tz - .335)], .009, steel, n=8, step=.1)
tint(sweep("foam", [(tx - .30, hb + .0, hz), (tx, hb, hz), (tx + .30, hb, hz)], .021, matte, n=14, step=.03), (.017, .018, .021)); sweep("bar", [(tx - .31, hb, hz), (tx, hb, hz), (tx + .31, hb, hz)], .0125, steel, n=8, step=.1)
picture("yantra", .35, .35, yan, (-2.30, F + 1.02, N + .012), 0, frame=None); tint(box("yb", .35, .35, .010, (-2.30, F + 1.02, N + .006), matte, bevel=.001, base=False), (.05, .03, .20))

# ---- the marbled mat, a water bottle and a folded blanket beside it
def slabmat(L, W_, t, rr):
    bm = bmesh.new(); pts = [(sx * (L / 2 - rr) + rr * math.cos(a), sz * (W_ / 2 - rr) + rr * math.sin(a)) for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in np.radians(np.linspace(a0, a0 + 90, 7))]; lo = [bm.verts.new((x, y, 0)) for x, y in pts]; f = bm.faces.new(lo); top = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, t), verts=[v for v in top["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / L + .5, l.vert.co.y / W_ + .5)
    return bm
from_bm("mat", slabmat(1.83, .67, .006, .035), mats, (-1.36, F + .0008, -2.93), ry=-13, smooth=False)
bx, bz = -.52, -3.30; tint(lathe("wbottle", [(.001, 0), (.034, .001), (.036, .008), (.036, .175), (.030, .195), (.020, .204), (.020, .210)], (bx, F, bz), gloss, n=28), (.05, .30, .32), gloss); tint(cyl("wcap", .021, .035, (bx, F + .208, bz), matte, n=20), (.03, .03, .03))

# ---- the silk: one long black cloth gathered at both ends into carabiners, and its straps
SX, SZ, HW = -2.60, -2.325, .475; BEAM = 2.79; YT, YB = 2.10, F + .54; k_ = 5.2
def centre(q): z = HW * q; return z, YB + (YT - YB) * (math.cosh(k_ * z) - 1) / (math.cosh(k_ * HW) - 1)
O_ = spline([(0, .540), (.10, .543), (.172, .566), (.222, .630), (.250, .78), (.290, 1.09), (.352, 1.44), (.415, 1.79), (.455, 2.01), (HW, YT - F)], .01)[0]; O_[:, 1] += F; OL = np.r_[0, np.cumsum(np.hypot(*np.diff(O_, axis=0).T))]; OL /= OL[-1]; V_ = []; jn = .44; back = lambda a: np.array([np.interp(a, OL, O_[:, i]) for i in (0, 1)]) if a >= jn else np.array([np.interp(a / jn, BL, BK_[:, i]) for i in (0, 1)])      # the upper edge behind the back meets the sides at jn
BK_ = spline([(0, F + .860), (.07, F + .864), (.150, F + .895), (.205, F + .965), (.243, F + 1.05), (.272, F + 1.15), tuple(back(jn))], .01)[0]; BL = np.r_[0, np.cumsum(np.hypot(*np.diff(BK_, axis=0).T))]; BL /= BL[-1]
qs = np.linspace(-1, 1, 2001); C = np.array([centre(q) for q in qs]); S_ = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; NS, NU = 88, 150; ss = np.linspace(0, S_[-1], NS + 1); rs = np.random.default_rng(3); V = []; edge = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a)))); U_ = np.linspace(-1, 1, NU + 1); ph = rs.random((2, 6)) * 6.28
for i, s in enumerate(ss):   # low down an open scoop, higher up the cloth closes into a pleated bundle
    z, y = np.interp(s, S_, C[:, 0]), np.interp(s, S_, C[:, 1]); q = 2 * s / S_[-1] - 1; a = abs(q); e = 1e-3; tz_, ty_ = np.interp(s + e, S_, C[:, 0]) - np.interp(s - e, S_, C[:, 0]), np.interp(s + e, S_, C[:, 1]) - np.interp(s - e, S_, C[:, 1]); l = math.hypot(tz_, ty_) or 1; tz_, ty_ = tz_ / l, ty_ / l; nz, ny = -ty_, tz_; w = .5 + .5 * math.tanh(q * 9); P_ = ph[0] * (1 - w) + ph[1] * w
    g = edge(.05, .52, a); r_ = .104 - .058 * edge(.30, 1, a); wx, wn = r_ * (.92 + .16 * w), r_ * 1.06; an = U_ * math.pi * .95
    x_ = (1 - g) * (.275 * U_ * (1 - .16 * U_ ** 2)) + g * wx * np.sin(an); n_ = (1 - g) * (.185 * np.abs(U_) ** 2.3 - .04) - g * wn * np.cos(an); ox, on = g * np.sin(an) + (1 - g) * .5 * U_, -g * np.cos(an) - (1 - g); l = np.hypot(ox, on) + 1e-6; ox, on = ox / l, on / l
    f = U_ * 15.5 * math.pi / 2 + .9 * np.sin(U_ * 5 + P_[0] + 1.3 * a) + .7 * np.sin(U_ * 11 + P_[1] - 2 * a) + .25 * math.sin(a * 5 + P_[2]); big = np.sin(U_ * 3.1 * math.pi + P_[3] + 1.5 * a); pl = 1 - np.abs(np.sin(f)) ** .75; pl2 = 1 - np.abs(np.sin(f * 2.3 + P_[4] + 2.2 * a)) ** .8
    am = (.011 + .017 * edge(.04, .4, a)) * (1 - .45 * edge(.55, 1, a)); d = am * (1.25 * pl * (.75 + .35 * np.sin(U_ * 7 + P_[5])) + .40 * pl2 + .55 * big - .7) + (1 - g) * .009 * np.sin(24 * U_ * np.sign(q) + 20 * a + 2.5 * np.sin(8 * U_)) * edge(0, .15, a)
    V += [(SX + X_, y + ny * n__, z + SZ + nz * n__) for X_, n__ in zip(x_ + ox * d, n_ + on * d + .012)]
    sg = 1 if q >= 0 else -1; z, y = np.interp(a, OL, O_[:, 0]), np.interp(a, OL, O_[:, 1]); tz_, ty_ = np.interp(a + e, OL, O_[:, 0]) - np.interp(max(0, a - e), OL, O_[:, 0]), np.interp(a + e, OL, O_[:, 1]) - np.interp(max(0, a - e), OL, O_[:, 1]); l = math.hypot(tz_, ty_) or 1; tz_, ty_ = (tz_ / l, ty_ / l) if a > 1e-4 else (1, 0); nz, ny = -ty_ * sg, tz_
    g = edge(.13, .70, a); t = np.clip((U_ - .25) / .75, 0, 1); h_ = (1 - np.cos(t * math.pi / 2)) ** .85 * (1 - g); lift = back(a) - (z, y)      # in front it carries the thighs, behind it climbs the small of the back
    x_ = (1 - g) * (np.where(U_ < .25, -.250 + .465 * (U_ + 1) / 1.25, .215 + .065 * np.sin(np.minimum(1, 1.35 * t) * math.pi / 2)) - .02) + g * wx * np.sin(an); n_ = -(1 - g) * .012 * np.clip((-U_ - .7) / .3, 0, 1) - g * wn * np.cos(an)
    ox, on = g * np.sin(an) + (1 - g) * edge(0, .6, 1) * np.sin(t * math.pi / 2), -g * np.cos(an) - (1 - g) * np.cos(t * math.pi / 2); l = np.hypot(ox, on) + 1e-6; ox, on = ox / l, on / l; d = d * (.55 + .45 * edge(.25, .6, a)) + (1 - g) * .006
    V_ += [(X_, y + ny * n__ - BEAM + lift[1] * h, (z + lift[0] * h) * sg + nz * n__) for X_, n__, h in zip(x_ + ox * d, n_ + on * d, h_)]
Fc = [(i * (NU + 1) + j, i * (NU + 1) + j + 1, (i + 1) * (NU + 1) + j + 1, (i + 1) * (NU + 1) + j) for i in range(NS) for j in range(NU)]; hammock = mesh("hammock", V_ if "open" in sys.argv else V, Fc, silkm, fix=False); OPEN = (np.array(V) - (SX, BEAM, SZ), np.array(V_));
if "open" in sys.argv: hammock.data.transform(Matrix.Translation(P(SX, BEAM, SZ)))
web_ = mat("webbing", (.010, .010, .011), .8); sp = [hammock]
for sg in (-1, 1):
    z = SZ + sg * HW; o = lambda dz: z + sg * dz
    sp.append(sweep("bunch", [(SX, YT - .16, o(-.012)), (SX, YT - .07, o(-.004)), (SX + .002, YT + .01, o(0)), (SX, YT + .055, o(0)), (SX, YT + .068, o(0))], lambda t: .062 - .030 * t ** 1.5 - .02 * (t > .92), silkm, n=28, step=.016, lay=60, strands=7))
    sp.append(sweep("krab", [(SX, YT + .035, o(.012)), (SX, YT + .075, o(.030)), (SX, YT + .125, o(.026)), (SX, YT + .145, o(0)), (SX, YT + .120, o(-.022)), (SX, YT + .065, o(-.022)), (SX, YT + .035, o(.012))], .0058, chrome, n=8, step=.008))
    wob = np.random.default_rng(8 + sg); st = []; y = YT + .135; k = 0
    while y < BEAM - .03: st.append((SX + .004 * (-1) ** k, y, o(.003 * (-1) ** k))); y += .05; k += 1
    st.append((SX, BEAM - .004, o(0))); sp.append(sweep("strap", st, .0115, web_, n=8, step=.012, flat=.18, up=[0, 0, 1]))
    for c in range(8): y = YT + .19 + c * .068; b = .016 + .008 * wob.random(); s2 = (-1) ** c; sp.append(sweep("pocket", [(SX, y, o(.002)), (SX + .004, y + .018, o(s2 * b)), (SX + .002, y + .040, o(s2 * b * .8)), (SX, y + .056, o(.002))], .0105, web_, n=6, step=.010, flat=.16, up=[0, 0, 1]))
    for y_, sd in ((YT + .155, 1), (BEAM - .10, -1)): sp.append(sweep("tailend", [(SX, y_, o(0)), (SX + sd * .025, y_ - .03, o(.018)), (SX + sd * .030, y_ - .09, o(.024)), (SX + sd * .018, y_ - .15, o(.016))], .0105, web_, n=6, step=.015, flat=.16, up=[0, 0, 1]))
    for d1, d2 in ((-1, 0), (1, 0)): box("wrapside", .026, .158, .003, (SX, BEAM + .001, z + d1 * .0525), web_, bevel=0)
    box("wrapunder", .026, .003, .111, (SX, BEAM - .0035, z), web_, bevel=.001)
    # the padded handles and foot loops that hang along each side
    x = SX + .062; L_ = 1.0 if sg > 0 else .40; top = YT - .10; pts = [(SX + .03, YT - .03, o(.02)), (x - .008, top, o(.036)), (x + .006, top - .25 * L_, o(.052)), (x, top - .5 * L_, o(.048)), (x + .012, top - .78 * L_, o(.058)), (x, top - L_, o(.050))]
    sp.append(sweep("tail", pts, lambda t: .0115 + .0016 * math.sin(t * 19) + .0012 * math.sin(t * 41), silkm, n=40, step=.03, lay=11, strands=10, flat=2.7, up=[0, 0, 1]))
    for hy in ((top - .50 * L_, top - L_) if sg > 0 else (top - L_,)): sp += [sweep("loop", [(x + k * d_, hy + v_, o(.052 + k)) for k, v_ in ((0, .01), (.027, -.035), (.033, -.10), (.004, -.148), (-.026, -.12), (-.024, -.04), (-.001, .01))], .0075, silkm, n=12, step=.010, flat=3.4, up=[1, 0, -.8 * sg]) for d_ in (.8,)] + [sweep("knot", [(x - .004, hy + .035, o(.050)), (x, hy + .012, o(.052)), (x, hy - .012, o(.053))], lambda t: .021 + .009 * math.sin(math.pi * t), silkm, n=16, step=.006, lay=90, strands=5)]
    sp.append(box("stitch", .016, .006, .002, (SX + .052, YT - .24, o(.028)), chrome, ry=70, rz=12, bevel=0))
pivot(ix("silk", *sp), SX, BEAM, SZ)

# ---- the red locker across the north-east corner, its fur runner and the big pink lamp
cx, cz, CW, CH, CD, RY = -.512, -4.482, .84, .99, .37, -45; Mc = Matrix.Translation(P(cx, F, cz)) @ Matrix.Rotation(math.radians(RY), 4, "Z")
def onc(o): o.matrix_world = Mc @ o.matrix_world; return o      # local frame: x right, z to the front (towards the room)
L0 = .13; onc(box("carcass", CW, CH - L0, CD, (0, L0, 0), red, bevel=.006))
for sx in (-1, 1):
    onc(box("cdoor", CW / 2 - .024, CH - L0 - .060, .010, (sx * (CW / 4 - .004), L0 + .032, CD / 2 + .002), red, bevel=.004)); onc(box("grip", .016, .11, .020, (sx * .030, L0 + .40, CD / 2 + .014), red, bevel=.006, seg=3))
    for k in range(5): onc(box("louvre", .125, .005, .006, (sx * .245, CH - .135 + k * .014, CD / 2 + .0075), red, rx=25, bevel=.0015, seg=1))
    for sz in (-1, 1): onc(box("cleg", .026, L0 + .01, .026, (sx * (CW / 2 - .014), 0, sz * (CD / 2 - .014)), red, bevel=.003))
def runner(n=64, m=22):   # over the top, short over the front, long over the right end
    V = []; ew = .20; er = .40; el = .10; W2 = CW / 2 + .012
    for j in range(m + 1):
        w = j / m; z = -CD / 2 + .02 + w * (CD + .10)
        for i in range(n + 1):
            s = -W2 - el + (2 * W2 + el + er) * i / n; wav = .022 * math.sin(z * 17 + s * 5) + .012 * math.sin(s * 31 + z * 9); y = CH + .010 + .003 * math.sin(s * 23 + z * 14); x = s; zz = z
            if s < -W2: y -= (-W2 - s) * (.9 + 3 * wav); x = -W2 - .012 - .1 * wav
            elif s > W2: y -= (s - W2) * (1 + 2 * wav); x = W2 + .012 + .12 * wav * (1 + s); zz = z * (1 - .25 * (s - W2) / er) - .02 * (s - W2) / er
            over = zz - (CD / 2 + .012)
            if over > 0 and -W2 <= s <= W2: y -= over * (1.0 + 7 * wav + .25 * math.sin(s * 14)); zz = CD / 2 + .014 + .15 * abs(wav)
            V.append((x, y, zz))
    f = [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(m) for i in range(n)]; return mesh("runner", V, f, fur, fix=False)
ru = onc(runner())
if (ru.matrix_world.to_3x3() @ ru.data.polygons[len(ru.data.polygons) // 2].normal).z < 0: ru.data.flip_normals()
def blades(base, count, L0_, width, seed=2):
    r = np.random.default_rng(seed); me = base.data; me.calc_loop_triangles(); M = np.array(base.matrix_world); co = np.array([v.co[:] for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]; T3 = co[np.array([t.vertices[:] for t in me.loop_triangles])]; nn = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]); A = np.linalg.norm(nn, axis=1); k = r.choice(len(A), count, p=A / A.sum()); up = nn[k] / A[k, None]; q = r.random((count, 2)); f = q.sum(1) > 1; q[f] = 1 - q[f]; p = T3[k, 0] + q[:, :1] * (T3[k, 1] - T3[k, 0]) + q[:, 1:] * (T3[k, 2] - T3[k, 0])
    lay = np.stack([np.sin(p[:, 1] * 19 + 4 * p[:, 2]), np.cos(p[:, 0] * 23 + 2), np.full(count, -.75)], 1) + r.normal(0, .55, (count, 3)); lay -= up * (lay * up).sum(1, keepdims=True); d = up * .55 + lay * .75; d /= np.linalg.norm(d, axis=1, keepdims=True); s_ = np.cross(d, up + r.normal(0, .5, (count, 3))); s_ /= np.linalg.norm(s_, axis=1, keepdims=True); L = L0_ * (.55 + .8 * r.random((count, 1))); tip = p + d * L; tip[:, 2] -= L[:, 0] * .28
    v = np.stack([p - s_ * width / 2 - up * .003, p + s_ * width / 2 - up * .003, tip], 1).reshape(-1, 3); m2 = bpy.data.meshes.new("tufts"); m2.from_pydata(v.tolist(), [], np.arange(count * 3).reshape(-1, 3).tolist()); m2.shade_smooth(); nk = cKDTree(p).query(p, k=60)[1]; hull = up[nk].mean(1); hull /= np.linalg.norm(hull, axis=1, keepdims=True); nr = np.stack([hull + r.normal(0, .05, (count, 3))] * 2 + [hull + .16 * d + r.normal(0, .05, (count, 3))], 1); nr = (nr / np.linalg.norm(nr, axis=2, keepdims=True)).reshape(-1, 3); m2.normals_split_custom_set(nr.tolist()); o = bpy.data.objects.new("tufts", m2); bpy.context.collection.objects.link(o); o.data.materials.append(fur); return o
blades(ru, 11500, .042, .0094)
R_ = .228; lb = CH + .018; lx, lz = .05, -.005; ang = np.linspace(-1.36, 1.44, 26); pinkball = onc(tint(lathe("lampball", [(.001, 0), (.05, 0)] + [(R_ * math.cos(a), R_ + R_ * .985 * math.sin(a) - .004) for a in ang] + [(.030, 2 * R_ + .000), (.030, 2 * R_ + .012), (.012, 2 * R_ + .014), (.012, 2 * R_ + .05), (.001, 2 * R_ + .05)], (lx, lb, lz), gloss, n=64), (.70, .235, .25), gloss)); onc(lathe("lampneck", [(.031, 0), (.033, .003), (.033, .010), (.014, .013), (.0125, .045), (.018, .048), (.018, .085), (.001, .086)], (lx, lb + 2 * R_ + .001, lz), brass, n=24))
sh0 = lb + 2 * R_ + .035; sc = [(.352, 0), (.350, .004), (.105, .385), (.102, .389), (.100, .385), (.345, .004), (.352, 0)]
S1 = onc(lathe("sh", sc, (lx, sh0, lz), shade, n=72)); S2 = onc(lathe("shrim", [(.3535, -.002), (.3545, .010), (.351, .012)], (lx, sh0, lz), shade, n=72)); ix("lamp_shade", S1, S2); [onc(sweep("spider", [(lx, sh0 + .33, lz), (lx + .06 * math.cos(a), sh0 + .345, lz + .06 * math.sin(a)), (lx + .115 * math.cos(a), sh0 + .345, lz + .115 * math.sin(a))], .002, brass, n=4, step=.05)) for a in (0, 2.1, 4.2)]; onc(sweep("harp", [(lx, sh0 + .04, lz), (lx + .06, sh0 + .13, lz), (lx + .055, sh0 + .26, lz), (lx, sh0 + .335, lz), (lx - .055, sh0 + .26, lz), (lx - .06, sh0 + .13, lz), (lx, sh0 + .04, lz)], .002, brass, n=4, step=.03)); bl = onc(ball("bulb", .032, (lx, sh0 + .13, lz), shade, 3, (1, 1.25, 1))); ix("lamp_bulb", bl)
for x, z, ry, h, c in ((-.285, .02, 24, .030, (.012, .012, .014)), (-.24, .125, 60, .006, (.42, .40, .36))): onc(tint(box("case", .15 if h > .01 else .10, h, .11 if h > .01 else .07, (x, lb + .006, z), gloss, ry=ry, bevel=.006), c, gloss))
onc(tint(box("caselid", .152, .006, .112, (-.285, lb + .034, .02), gloss, ry=24, bevel=.003), (.02, .02, .022), gloss)); onc(lathe("bowl", [(.001, .002), (.022, .001), (.040, .012), (.050, .034), (.050, .050), (.052, .053), (.047, .053), (.046, .036), (.036, .016), (.001, .008)], (-.155, lb + .004, .075), brass, n=36)); onc(tint(sweep("striker", [(-.205, lb + .012, .150), (-.15, lb + .016, .160), (-.095, lb + .012, .150)], .007, matte, n=8, step=.02), (.20, .09, .04)))
picture("rooster", .52, .45, oil, (-1.02, F + 1.78, N + .026)); tint(box("canvas", .52, .45, .024, (-1.02, F + 1.78, N + .0125), matte, bevel=.002, base=False), (.33, .38, .22))
# the turquoise pedestal with the white swan on a coil of red cord
sx, sz = -1.36, -4.70; TQ = (.075, .37, .37); prof = [(.001, 0), (.105, 0), (.112, .012), (.112, .035), (.098, .050), (.088, .068), (.092, .082), (.080, .100), (.063, .125), (.056, .20), (.052, .30), (.053, .40), (.062, .455), (.078, .480), (.110, .500), (.118, .515)]; tint(lathe("ped", prof, (sx, F, sz), gloss, n=48), TQ, gloss)
V = []; fl = 48
for j, (rr, y) in enumerate(((.112, .505), (.130, .530), (.136, .560), (.138, .578), (.120, .584), (.001, .584))): V += [(sx + rr * (1 + (.045 * (.5 + .5 * math.cos(24 * a)) if j < 3 else 0)) * math.cos(a), F + y, sz + rr * (1 + (.045 * (.5 + .5 * math.cos(24 * a)) if j < 3 else 0)) * math.sin(a)) for a in np.linspace(0, 6.28319, fl * 2, endpoint=False)]
fl *= 2; tint(mesh("cap", V, [(j * fl + i, j * fl + (i + 1) % fl, (j + 1) * fl + (i + 1) % fl, (j + 1) * fl + i) for j in range(5) for i in range(fl)], gloss), TQ, gloss)
for s in range(3): tint(sweep("coil", [(sx + (.148 - .019 * s + .006 * math.sin(5 * a + s)) * math.cos(a), F + .592 + .007 * s + .003 * math.sin(4 * a), sz + (.148 - .019 * s + .006 * math.sin(5 * a + s)) * math.sin(a)) for a in np.linspace(0, 6.2832, 30)], .0105, matte, n=6, step=.014, lay=170, strands=2), (.42, .03 + .03 * (s == 1), .06 + .05 * (s == 1)))
sy = F + .600; WH = (.74, .72, .67); tint(ball("swanb", .062, (sx - .005, sy + .045, sz + .0), gloss, 3, (1.25, .80, .85)), WH, gloss); fc = -1
tint(sweep("neck", [(sx - .055, sy + .05, sz), (sx - .092, sy + .085, sz), (sx - .080, sy + .13, sz), (sx - .062, sy + .165, sz), (sx - .070, sy + .190, sz), (sx - .086, sy + .194, sz)], lambda t: .024 - .0135 * min(1, t * 1.6), gloss, n=10, step=.012), WH, gloss); tint(ball("swanhead", .0165, (sx - .090, sy + .192, sz), gloss, 2, (1.35, .9, .85)), WH, gloss); tint(cyl("beak", .007, .028, (sx - .106, sy + .189, sz), gloss, r2=.002, n=10, rz=-110), (.50, .16, .03), gloss)
for s in (-1, 1):
    for k in range(8): a = .42 + k * .125; L_ = .128 - .009 * abs(k - 2); b = (sx + .000 + .010 * k, sy + .065 - .003 * k, sz + s * .038); tint(sweep("feather", [b, (b[0] + math.sin(a) * L_ * .5, b[1] + math.cos(a) * L_ * .55, b[2] + s * .020), (b[0] + math.sin(a) * L_ * 1.05, b[1] + math.cos(a) * L_, b[2] + s * (.030 + .003 * k))], lambda t: .0205 * math.sin(math.pi * (.20 + .74 * t)) ** .6, gloss, n=6, step=.022, flat=.22, up=[0, 0, 1]), WH, gloss)
for k in range(4): tint(sweep("tailf", [(sx + .055, sy + .045, sz + .012 * (k - 1.5)), (sx + .10, sy + .062, sz + .016 * (k - 1.5))], lambda t: .012 * (1 - .7 * t), gloss, n=6, step=.01, flat=.35), WH, gloss)

# ---- a magenta floor cushion by the way to the hall
c = ball("pouf", .27, (-4.62, F + .135, .22), matte, 4, (1.08, .52, 1)); soften(c, .012, 13, 8); [setattr(v.co, "z", max(v.co.z, -.128)) for v in c.data.vertices]; tint(c, (.55, .010, .20)); tint(ball("button", .02, (-4.62, F + .268, .22), matte, 2, (1, .4, 1)), (.40, .008, .15))

T_ = (300, 534); CAMS = {"h103": ((-.70, F + 1.55, -1.95), (-4.2, F + .98, -3.0), 78, T_), "h111": ((-1.95, F + 1.6, -3.15), (-3.05, F + .35, -4.45), 78, T_), "h119": ((-1.95, F + 1.6, -2.0), (-.86, F + .92, -4.9), 72, T_), "h187": ((-3.35, F + 1.5, -.9), (-3.95, F + .92, -4.9), 74, T_), "h191": ((-3.7, F + 1.6, -2.75), (-4.20, F + .98, -4.9), 76, T_), "h195": ((-4.0, F + 1.6, -3.25), (-4.22, F + .95, -4.8), 78, T_), "h099": ((.25, F + 1.5, -1.6), (-4.6, F + 1.05, -2.35), 74, T_),
 "wide": ((-.5, F + 1.6, .2), (-3.6, F + .8, -4.2), 62, (700, 440)), "dancer": ((-3.4, F + 1.7, -2.3), (-4.9, F + 1.75, -2.5), 50, (440, 340)), "desk": ((-4.05, F + 1.35, -3.75), (-4.25, F + .8, -4.8), 62, (560, 480)), "swan": ((-1.75, F + 1.15, -3.9), (-1.3, F + .62, -4.75), 40, (420, 440)), "top": ((-.9, F + 1.75, -3.9), (-.5, F + 1.05, -4.5), 50, (440, 400)), "pail": ((-3.9, F + 1.0, -2.6), (-4.7, F + .2, -3.3), 50, (440, 400)), "sling": ((-3.75, F + 1.15, -1.15), (-2.6, F + .95, -2.33), 58, (440, 560)), "slingb": ((-1.2, F + 1.25, -1.5), (-2.6, F + .95, -2.33), 58, (440, 560)), "silk": ((-1.0, F + 1.35, -1.9), (-2.6, F + 1.1, -2.33), 66, (400, 560))}
def pack(path):   # normals as bytes, colours as shorts: a third of the size, read natively by three.js
    b = path.read_bytes(); n = int.from_bytes(b[12:16], "little"); j = json.loads(b[20:20 + n]); D = b[28 + n:]; acc, bv = j["accessors"], j["bufferViews"]; sharpn = {i for i, m in enumerate(j["materials"]) if m["name"] in ("gloss", "locker", "brass")}; redo = {}
    for m in j["meshes"]:
        for p in m["primitives"]:
            for k, i in p["attributes"].items():
                if k == "NORMAL": redo[i] = "h" if p["material"] in sharpn or redo.get(i) == "h" else "b"
                if k == "COLOR_0": redo[i] = "c"
    out = bytearray(); views = []
    def put(raw, src=None, stride=0): v = {q: w for q, w in (src or {}).items() if q == "target"}; v.update(buffer=0, byteOffset=len(out), byteLength=len(raw)); stride and v.update(byteStride=stride); out.extend(raw + bytes(-len(raw) % 4)); views.append(v); return len(views) - 1
    seen = {}
    for i, a in enumerate(acc):
        v = bv[a["bufferView"]]; raw = D[v["byteOffset"]:v["byteOffset"] + v["byteLength"]]; kind = redo.get(i)
        if kind and a["componentType"] == 5126:
            x = np.frombuffer(raw, np.float32).reshape(a["count"], -1); z = np.zeros((len(x), 4)); z[:, 3] = kind == "c"; z[:, :x.shape[1]] = x
            if kind == "c": raw = np.round(np.clip(z, 0, 1) * 65535).astype(np.uint16).tobytes(); a.update(componentType=5123, type="VEC4", normalized=True); st = 8
            elif kind == "h": raw = np.round(np.clip(z, -1, 1) * 32767).astype(np.int16).tobytes(); a.update(componentType=5122, normalized=True); st = 8
            else: raw = np.round(np.clip(z, -1, 1) * 127).astype(np.int8).tobytes(); a.update(componentType=5120, normalized=True); st = 4
            a["bufferView"] = put(raw, v, st); a.pop("min", 0), a.pop("max", 0)
        else: a["bufferView"] = seen[a["bufferView"]] if a["bufferView"] in seen else seen.setdefault(a["bufferView"], put(raw, v))
    for nd in j["nodes"]:      # where each corner of the sling goes when somebody sits in it: metres, as shorts
        if nd["name"] != "silk": continue
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            if j["materials"][p["material"]]["name"] != "silk": continue
            a = acc[p["attributes"]["POSITION"]]; o = views[a["bufferView"]]; X = np.frombuffer(bytes(out[o["byteOffset"]:o["byteOffset"] + o["byteLength"]]), np.float32).reshape(-1, 3); q, k = cKDTree(OPEN[0]).query(X); m = np.zeros((len(X), 4)); m[:, :3] = np.where(q[:, None] < 2e-4, OPEN[1][k] - X, 0); assert abs(m).max() < 1 and (q < 2e-4).sum() >= len(OPEN[0]), (abs(m).max(), (q < 2e-4).sum())
            acc.append(dict(bufferView=put(np.round(m * 32767).astype(np.int16).tobytes(), {}, 8), componentType=5122, normalized=True, count=len(X), type="VEC4")); p["attributes"]["_OPEN"] = len(acc) - 1; log("open sling", int((q < 2e-4).sum()), "of", len(X))
    for im in j.get("images", []): v = bv[im["bufferView"]]; im["bufferView"] = put(D[v["byteOffset"]:v["byteOffset"] + v["byteLength"]])
    j["bufferViews"] = views; j["buffers"] = [{"byteLength": len(out)}]; [j.setdefault(k, []).append("KHR_mesh_quantization") for k in ("extensionsUsed", "extensionsRequired")]; js = json.dumps(j, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4); path.write_bytes(b"glTF" + b"".join(int(q).to_bytes(4, "little") for q in (2, 28 + len(js) + len(out), len(js))) + b"JSON" + js + len(out).to_bytes(4, "little") + b"BIN\0" + bytes(out)); log("packed", round(path.stat().st_size / 1e6, 2), "MB")
if "draft" not in sys.argv:
    for o in bpy.data.objects:      # texture coordinates only where there is a texture
        if o.type == "MESH" and not any(n.type == "TEX_IMAGE" for m in o.data.materials for n in m.node_tree.nodes): [o.data.uv_layers.remove(l) for l in list(o.data.uv_layers)]
    finish(small=False); pack(PLAY / "movement.glb")
else:
    for a in list(bpy.data.objects):
        if a.name.startswith("open_book"): a.hide_render = True
    context("shell"); want = [a for a in sys.argv if a in CAMS] or list(CAMS); sm = int(next((a[2:] for a in sys.argv if a.startswith("s=")), 12))
    for k in want: preview(BUILD.parent / "w_house/movement" / f"d_{k}.png", *CAMS[k][:3], size=CAMS[k][3], samples=sm, exposure=4.2)
    log("tris", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and not o.get("context")))
