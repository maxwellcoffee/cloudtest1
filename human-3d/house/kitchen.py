"""The kitchen: painted cabinets, gas stove, the long white counter with the pink sink, the dark island with the steel water filter, fridge, broom, bottles."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kit import *
import clutter as X, things as TH
start("kitchen"); F = room("kitchen")["y"]; WX, SZ = -4.93, 5.53            # floor, west wall face, south wall face
rng = np.random.default_rng(7)
def C(h): c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]); return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))   # "a09a88" -> linear

# ---------------------------------------------------------------- painted textures
def noise(h, w, sy, sx, seed=0, oct=4):
    """smooth tiling noise about 0..1; sy, sx = feature size in pixels"""
    r = np.random.default_rng(seed); fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]; o = 0
    for k in range(oct):
        s = 2. ** k; q = np.fft.irfft2(np.fft.rfft2(r.standard_normal((h, w))) * np.exp(-2 * (np.pi * .5) ** 2 * ((fy * sy / s) ** 2 + (fx * sx / s) ** 2)), (h, w)); o = o + q / q.std() / 1.8 ** k
    return np.clip(.5 + .2 * o, 0, 1)
S3 = lambda a: a[..., None]; mix = lambda a, b, k: a + (b - a) * k; hexs = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]); step = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
def pane(h, w, seed, metres, wear=1., knob=None):
    """one painted board: brush marks, rubbed corners, grime round the pull"""
    base = np.ones((h, w, 3)) * hexs("c0b6a0"); br = noise(h, w, h * .5, 2.2, seed, 3); cloud = noise(h, w, h * .4, w * .5, seed + 1); base *= S3(1 + .012 * (br - .5) + .03 * (cloud - .5))
    y, x = np.mgrid[0:h, 0:w]; mw, mh = metres; dx = np.minimum(x + .5, w - x - .5) / w * mw; dy = np.minimum(y + .5, h - y - .5) / h * mh; d = np.minimum(dx, dy); n = noise(h, w, 22, 18, seed + 2); n2 = noise(h, w, 5, 4, seed + 3)
    grime = np.exp(-d / .018) * (.25 + .75 * n); base = mix(base, base * hexs("a08a68") * 1.05, S3(np.clip(grime * .17 * wear, 0, 1))); bare = step(.66, .80, n * .75 + n2 * .35) * np.exp(-(d / .0042) ** 1.4) * wear * .85; base = mix(base, hexs("5d4a35"), S3(np.clip(bare * .55, 0, .42)))
    low = step(.10, 0., y / h * mh) * noise(h, w, 8, 30, seed + 5); base = mix(base, hexs("7d705c"), S3(low * .20 * wear)); chips = step(.90, .96, noise(h, w, 5, 5, seed + 6, 2)) * step(.12, .0, d); base = mix(base, hexs("6b5a44"), S3(chips * .16 * wear))
    if knob: kx, ky = knob; g = np.exp(-(((x / w - kx) * mw / .06) ** 2 + ((y / h - ky) * mh / .10) ** 2)); base = mix(base, base * hexs("a3907a") * 1.1, S3(g * .30 * (.5 + n * .6)))
    if knob and wear:
        q = np.random.default_rng(seed + 8)      # fingers: small greasy ovals beside the pull and where a door is pushed shut; a few old runs under it
        for _ in range(11): cx, cy, a = kx * mw + q.normal(0, .045), ky * mh + q.normal(0, .085), q.uniform(-.7, .7); X, Y = x / w * mw - cx, y / h * mh - cy; u, v = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a); f = np.exp(-((u / .008) ** 2 + (v / .013) ** 2) ** 2) * (.6 + .4 * np.sin(v * 5200)); base = mix(base, base * hexs("8f7d66") * 1.15, S3(np.clip(f * q.uniform(.10, .26), 0, 1)))
        for _ in range(3): cx, y1, L = q.uniform(.08, .92) * mw, q.uniform(.35, .95) * mh, q.uniform(.08, .22); X, Y = x / w * mw - cx - .0015 * np.sin(y * .05), y / h * mh; base = mix(base, base * hexs("b09a78") * 1.1, S3(np.exp(-(X / .0022) ** 2) * step(y1 - L, y1, Y) * (Y < y1) * .30))
    return base
A = np.zeros((1024, 1024, 3)); CAB = {}
def put(name, r, c, h, w, a): A[r:r + h, c:c + w] = a; CAB[name] = (c / 1024, r / 1024, (c + w) / 1024, (r + h) / 1024)
for i, k in enumerate(((.86, .40), (.14, .82), (.86, .80), (.14, .30))): put(f"door{i}", 0, i * 256, 512, 256, pane(512, 256, 20 + i * 9, (.42, .72), 1, k))
for i in range(2): put(f"drawer{i}", 512, i * 512, 160, 512, pane(160, 512, 70 + i * 9, (.55, .15), 1, (.5, .5)))
put("side", 672, 0, 352, 512, pane(352, 512, 95, (.62, .8), .7)); put("plain", 672, 512, 352, 512, pane(352, 512, 104, (1.6, 1.2), .0))
def bump(h, w, field, k): gy, gx = np.gradient(field); n = np.stack([-gx * k, -gy * k, np.ones((h, w))], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return n * .5 + .5
cab = mat("cab", rough=.52, image=image("k_cab", A), normal=image("k_brush", bump(256, 256, noise(256, 256, 90, 2.5, 5, 3) + .35 * noise(256, 256, 6, 6, 6, 2), .14), True), scale=None)

def wood(h, w, a, b, seed, rings=9):
    y, x = np.mgrid[0:h, 0:w] / h; wob = noise(h, w, h * .5, w * .8, seed) * 1.2; g = .5 + .5 * np.sin((y * rings + wob * 3) * 2 * np.pi); f = noise(h, w, 2, w * .2, seed + 1, 3); return mix(hexs(a), hexs(b), S3(np.clip(.35 * g + .75 * f, 0, 1)))
def butcher():
    h, w = 512, 512; o = np.zeros((h, w, 3)); k = 0
    for r in range(12):
        c = 0; y0, y1 = r * h // 12, (r + 1) * h // 12
        while c < w: L = int(rng.integers(120, 260)); e = min(w, c + L); p = wood(y1 - y0, e - c, "b98a52", "d9b17a", 200 + k, 1.4) * (.88 + .22 * rng.random()); p[0] *= .75; p[:, :1] *= .8; o[y0:y1, c:e] = p; c = e; k += 1
    st = noise(h, w, 60, 60, 41); return mix(o, o * hexs("d9b98c"), S3(step(.55, .85, st) * .5))
def dark_top():
    h, w = 1024, 512; b = mix(hexs("2b1d17"), hexs("43302a"), S3(noise(h, w, 260, 6, 50))); y, x = np.mgrid[0:h, 0:w]; seams = np.zeros((h, w))
    for s in (.25, .5, .75): seams += np.exp(-((x - s * w) / 1.3) ** 2)
    b *= S3(1 - .55 * np.clip(seams, 0, 1)); dust = noise(h, w, 90, 70, 51); b = mix(b, hexs("6d615a"), S3(.16 * step(.45, .9, dust))); sp = step(.80, .86, noise(h, w, 4, 4, 52, 1)) * step(.45, .8, noise(h, w, 40, 40, 53)); b = mix(b, hexs("8f857c"), S3(sp * .45))
    d = np.minimum(np.minimum(x, w - x) / w * .8, np.minimum(y, h - y) / h * 2.0); e = np.exp(-d / .006) * noise(h, w, 20, 12, 54); b = mix(b, hexs("8d7c69"), S3(np.clip(e * 1.4, 0, .85)))
    for _ in range(70):
        p, q = rng.random(2) * (w, h), rng.normal(0, 1, 2) * (60, 90); n = 160; xs, ys = (p[0] + q[0] * np.linspace(0, 1, n)).astype(int), (p[1] + q[1] * np.linspace(0, 1, n)).astype(int); ok = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h); b[ys[ok], xs[ok]] = mix(b[ys[ok], xs[ok]], hexs("85766a"), .30)
    return b
def wicker():
    n = 512; y, x = np.mgrid[0:n, 0:n]; cw, ch = 32, 16; u, v = (x / cw), (y / ch); odd = (np.floor(v) % 2); s = (u + odd * .5) % 1; hgt = np.sin(np.pi * s) ** .6 * np.sin(np.pi * (v % 1)) ** .7; id = np.floor(u + odd * .5) * 7.3 + np.floor(v) * 3.1; r = (np.sin(id * 12.9898) * 43758.5) % 1; f = noise(n, n, 3, 14, 60, 2)
    return mix(hexs("6e5442"), mix(hexs("b4957a"), hexs("d2b89c"), S3(r * .6 + f * .4)), S3(np.clip(hgt * 1.25, 0, 1))), hgt
wk, wh = wicker()
wick = mat("wicker", rough=.85, image=image("k_wick", wk), normal=image("k_wickn", bump(512, 512, wh, 3.2), True), scale=5)
butch = mat("butcher", rough=.55, image=image("k_butch", butcher()), scale=1.6); top = mat("islandtop", rough=.38, image=image("k_top", dark_top()))
def counter():
    b = np.ones((512, 512, 3)) * hexs("ebe9e4"); b *= S3(1 + .05 * (noise(512, 512, 150, 150, 71) - .5)); b = mix(b, hexs("c9b79c"), S3(step(.62, .95, noise(512, 512, 70, 90, 72)) * .16)); return b * S3(1 + .025 * (noise(512, 512, 2, 2, 73, 1) - .5))
lam = mat("laminate", rough=.32, image=image("k_lam", counter()), scale=.8)
def brushed(): f = noise(256, 512, 400, 1.6, 80, 2); g = noise(256, 512, 60, 40, 81); u = np.arange(512)[None] / 512 * 2 * np.pi; return np.ones((256, 512, 3)) * hexs("e4dfd6") * S3(.93 + .05 * (f - .5) + .05 * (g - .5) + .055 * np.sin(u * 3 + .6) + .045 * np.sin(u * 7 + 2) + .03 * np.sin(u * 13))
steel = mat("steel", rough=.28, metal=1., image=image("k_steel", brushed()))

# decor atlas, 4 x 4
D = np.ones((1024, 1024, 3)); N = 256; yy, xx = np.mgrid[0:N, 0:N] / N; cl = lambda i: (slice(i // 4 * N, i // 4 * N + N), slice(i % 4 * N, i % 4 * N + N))
def blobs(b, cols, count, r0, r1, seed, petals=0):
    r = np.random.default_rng(seed)
    for _ in range(count):
        cx, cy, q, c = *r.random(2), r.uniform(r0, r1), hexs(cols[r.integers(len(cols))]); dx = (xx - cx + .5) % 1 - .5; dy = (yy - cy + .5) % 1 - .5; d = np.hypot(dx, dy); a = np.arctan2(dy, dx) + r.random() * 6; e = q * (1 if not petals else .72 + .28 * np.cos(a * petals)); k = step(e, e * .82, d); b = mix(b, c * (.92 + .16 * r.random()), S3(k))
        if petals: b = mix(b, hexs("f3e6b0"), S3(step(q * .24, q * .18, d)))
    return b
D[cl(0)] = blobs(blobs(np.ones((N, N, 3)) * hexs("e2c93c"), ["9fae48", "c4a92c"], 34, .03, .06, 1), ["d995b8", "c66f9c", "efc9d6"], 26, .05, .10, 2, 5)                    # yellow flowered cloth
g = np.minimum(np.abs((xx * 9) % 1 - .5), np.abs((yy * 9) % 1 - .5)); D[cl(1)] = mix(np.ones((N, N, 3)) * hexs("1f2028"), hexs("5b5c66"), S3(step(.05, .02, g) * .8)) * S3(.85 + .3 * noise(N, N, 3, 3, 3, 1))   # dark checked towel
D[cl(2)] = blobs(blobs(np.ones((N, N, 3)) * hexs("e9ded6"), ["4f8a86", "2f5e60", "88a89a"], 60, .02, .05, 4, 3), ["d88f86", "e9b3a4", "b85a5a"], 24, .04, .09, 5, 6)     # flowered paper
rr = np.hypot(xx - .5, yy - .5) * 2; pl = np.ones((N, N, 3)) * hexs("efe9df"); rim = step(.60, .66, rr) * step(1., .94, rr); pl = blobs(blobs(pl, ["e8b3a4", "d98f86", "e9c9b4"], 70, .010, .034, 6), ["5c4b46", "8a4a44", "3f4a48", "c26a5c"], 120, .004, .011, 16); pl = mix(pl, hexs("cfd3d2"), S3(step(.46, .44, rr))); pl *= S3(1 - .30 * np.exp(-((rr - .455) / .022) ** 2)); D[cl(3)] = pl    # ring of terrazzo round a little mirror
rb = np.ones((N, N, 3)) * hexs("f1eef0"); rb = blobs(rb, ["e58aa8", "c84a66", "b9a4d8", "f0b64a"], 34, .010, .026, 8); ra = np.hypot(xx - .62, (yy - .18) * .95); wob = .012 * np.sin(np.arctan2(yy - .18, xx - .62) * 9)
for k, c in enumerate(("e0342c", "f28a28", "f4d53a", "4db14e", "3a8fd0", "7a53b5")): r0 = .50 - k * .032; rb = mix(rb, hexs(c), S3(step(.019, .013, np.abs(ra + wob - r0)) * (yy > .15) * (.75 + .25 * noise(N, N, 3, 9, 9 + k, 1))))
hx, hy = (xx - .62) * 9, (yy - .34) * 9; heart = (hx ** 2 + hy ** 2 - 1) ** 3 - hx ** 2 * hy ** 3; rb = mix(rb, hexs("d2415c"), S3(heart < 0)); D[cl(4)] = rb                       # a child's rainbow
q = noise(N, N, 60, 40, 21); D[cl(5)] = mix(mix(hexs("2a0905"), hexs("d8431a"), S3(step(.25, .6, q))), hexs("ffcf52"), S3(step(.55, .85, q) * step(.9, .2, yy)))                 # fire
hill = .34 + .10 * np.sin(xx * 7 + 1) + .05 * np.sin(xx * 17); D[cl(6)] = mix(mix(hexs("d9b48c"), hexs("7f97ad"), S3(yy)), hexs("3b3a42"), S3((yy < hill) * 1.)) * S3(.92 + .16 * noise(N, N, 5, 5, 22, 1))     # hills at dusk
sun = np.hypot(xx - .5, yy - .55); D[cl(7)] = mix(mix(hexs("e9c4a0"), hexs("9fb2b8"), S3(yy)), hexs("fbeec2"), S3(step(.16, .13, sun))) * S3(np.where(yy < .3 + .04 * np.sin(xx * 9), .42, 1)) * S3(.9 + .2 * noise(N, N, 6, 30, 23))       # sun over water
def leaves(b, cols, count, r0, r1, seed):                            # a printed sprig pattern: pointed leaves with a midrib, one half a little darker, small veins
    r = np.random.default_rng(seed)
    for _ in range(count):
        cx, cy, a, q, c = *r.random(2), r.random() * 6.28, r.uniform(r0, r1), hexs(cols[r.integers(len(cols))]); dx = (xx - cx + .5) % 1 - .5; dy = (yy - cy + .5) % 1 - .5; u = (dx * np.cos(a) + dy * np.sin(a)) / q; v = (-dx * np.sin(a) + dy * np.cos(a)) / q + .10 * u * u; wd = .40 * np.sqrt(np.clip(1 - u * u, 0, 1)) * (1 - .35 * u); k = step(0, .06, wd - np.abs(v)); vein = np.maximum(step(.035, .012, np.abs(v)), .6 * step(.10, .02, np.abs((u * 5 - np.abs(v) * 4) % 1 - .5)))
        b = mix(b, mix(c * np.where(v > 0, 1.06, .88)[..., None], np.minimum(c * 1.45, 1), S3(vein * .55)), S3(k))
    return b
pr_ = np.ones((N, N, 3)) * hexs("3f9aa2") * S3(.93 + .14 * noise(N, N, 40, 40, 24)); pr_ = leaves(leaves(leaves(pr_, ["2c7480", "357f86"], 30, .09, .16, 24), ["d9b58a", "c98f66", "b8704f"], 20, .08, .14, 26), ["efe3cd", "e6c9a4"], 14, .05, .09, 27); eg = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy)); D[cl(8)] = mix(pr_, hexs("d8d0bf"), S3(step(.040, .016, eg + .02 * noise(N, N, 4, 4, 28)) * .55)) * S3(.95 + .08 * noise(N, N, 2, 2, 29, 1))      # a printed tin, its edges worn pale
lab = np.ones((N, N, 3)) * hexs("e8e2d0"); lab[(yy > .62) & (yy < .84)] = hexs("5f8a4a"); lab[(yy > .30) & (yy < .34)] = hexs("5f8a4a"); lab = blobs(lab, ["6f9a52"], 1, .12, .13, 25); D[cl(9)] = lab
lab = np.ones((N, N, 3)) * hexs("efe6d2"); lab[(yy > .80)] = hexs("a03428"); lab[(yy < .10)] = hexs("a03428"); lab = mix(lab, hexs("c9a04a"), S3(step(.20, .18, np.abs(np.hypot(xx - .5, yy - .48) - .02) + .0))); D[cl(10)] = lab
D[cl(11)] = np.ones((N, N, 3)) * hexs("c79b6c") * S3(.88 + .10 * np.sin(xx * 2 * np.pi * 28) * .4 + .2 * (noise(N, N, 30, 30, 26) - .3))                                                # cardboard
D[cl(12)] = mix(hexs("a9713b"), hexs("e0bb84"), S3(noise(N, N, 18, 18, 27))) * S3(.9 + .2 * noise(N, N, 3, 3, 28, 1))                                                               # crust
stripe = np.abs(np.sin(xx * np.pi * 10)); D[cl(13)] = mix(mix(hexs("2c4a2a"), hexs("56763f"), S3(stripe)), hexs("c4b86a"), S3(step(.66, .8, noise(N, N, 10, 5, 29)) * .55 * stripe))     # squash skin
D[cl(14)] = mix(hexs("6f3b34"), hexs("8d5247"), S3(noise(N, N, 40, 40, 30))); D[cl(14)][(yy > .72)] = hexs("d9cfc2")
D[cl(15)] = np.ones((N, N, 3)) * hexs("ece8df") * S3(.94 + .1 * noise(N, N, 60, 60, 31))
im_decor = image("k_decor", D); decor = mat("decor", rough=.6, image=im_decor); cloth = mat("decorcloth", rough=.9, image=im_decor, two=True)
flat = vcol("flat", .78); gloss = vcol("gloss", .22); chrome = mat("chrome", (.72, .71, .69), .18, 1.); iron = mat("iron", (.018, .018, .02), .55)
def vglass(name, a, rough=.06):
    m = vcol(name, rough); m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = a; return m
fl2 = vcol("straw", .9, True); tubm = vglass("tub_noshadow", .46, .25); clear, blue = vglass("clear_noshadow", .24), vglass("bottle", .58, .12)

# ---------------------------------------------------------------- little helpers
_tint = tint
def tint(o, color, m=None): return _tint(o, color, m or flat)
def bx(x0, x1, y0, y1, z0, z1, m, color=None, bevel=.003, seg=1, **k):
    o = box("b", abs(x1 - x0), y1 - y0, abs(z1 - z0), ((x0 + x1) / 2, F + y0, (z0 + z1) / 2), m, bevel=bevel, seg=seg, **k)
    if color: tint(o, color, m)
    if m is cab: u = uvget(o.data); u = np.abs((u * .28 + 1) % 2 - 1); c = CAB["plain"]; o.data.uv_layers.active.data.foreach_set("uv", (np.array(c[:2]) + .02 + u * (np.array(c[2:]) - np.array(c[:2]) - .04)).ravel())
    return o
def paint(o, fn, m=flat):
    """vertex colours from a function (house positions Nx3) -> linear colours Nx3"""
    me = o.data; v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; c = fn(np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)); c = np.clip(np.broadcast_to(c, (len(v), 3)), 0, 1); c = np.where(c <= .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)
    li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); a = me.color_attributes.get("Col") or me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); a.data.foreach_set("color_srgb", np.concatenate([c[li], np.ones((len(li), 1))], 1).astype(np.float32).ravel()); return setm(o, m)
def uvget(me): u = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get("uv", u); return u.reshape(-1, 2)
def cell(o, i, fit=False, inset=.03, m=None, rep=None):
    """squeeze an object's UVs into one square of the decor atlas"""
    u = uvget(o.data)
    if fit: lo, hi = u.min(0), u.max(0); u = (u - lo) / np.maximum(hi - lo, 1e-6)
    if rep: u = np.abs((u * rep + 1) % 2 - 1)
    u = inset + np.clip(u, 0, 1) * (1 - 2 * inset); u = (u + (i % 4, i // 4)) / 4; o.data.uv_layers.active.data.foreach_set("uv", u.ravel()); return setm(o, m or decor)
def hang(o, turn):
    """opens a door about its hinge; a worn hinge also lets it tilt in its own plane and sink a little"""
    hx, hz, a, tilt, drop = (*turn, 0, 0)[:5]; M = Matrix.Translation(P(hx, F + .10, hz)); o.matrix_world = Matrix.Translation((0, 0, -drop)) @ M @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X") @ M.inverted() @ o.matrix_world
def panel(x0, x1, y0, y1, z0, z1, face, name="plain", bevel=.004, flip=False, turn=None):
    """a painted board; `face` is the side that carries the worn front. turn=(hinge x, z, degrees) opens it."""
    o = bx(x0, x1, y0, y1, z0, z1, cab, bevel=bevel, seg=2); me = o.data; u0, v0, u1, v1 = CAB[name]; P0, P1, Q0, Q1 = CAB["plain"][0], CAB["plain"][2], CAB["plain"][1], CAB["plain"][3]; uv = me.uv_layers.active.data; n = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "-z": (0, 1, 0), "+z": (0, -1, 0)}[face]; w, h, d = abs(x1 - x0), y1 - y0, abs(z1 - z0); wide = d if face[1] == "x" else w
    for f in me.polygons:
        on = sum(a * b for a, b in zip(f.normal, n)) > .5
        for li in f.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co; s = {"+x": c.y, "-x": -c.y, "-z": -c.x, "+z": c.x}[face] / wide + .5; t = c.z / h; s = 1 - s if flip else s
            uv[li].uv = (u0 + (u1 - u0) * min(1, max(0, s)), v0 + (v1 - v0) * min(1, max(0, t))) if on else (u0 + (u1 - u0) * (.012 + .03 * (t % .3)), v0 + (v1 - v0) * min(1, max(0, t))) if name != "plain" and name != "side" else (P0 + (P1 - P0) * min(1, abs(c.x + c.y) / 2.2 + .05), Q0 + (Q1 - Q0) * min(1, c.z / 2.4))
    if turn: hang(o, turn)
    elif name[:4] in ("door", "draw"):      # old hinges: no two gaps are the same
        q = np.random.default_rng(int(abs(x0 * 7919 + y0 * 104729 + z0 * 1299709)) % 99991); a = math.radians(q.uniform(-.30, .30) * (.6 if name[:4] == "draw" else min(1, .55 / h))); c = P((x0 + x1) / 2, F + (y0 + y1) / 2, (z0 + z1) / 2); o.matrix_world = Matrix.Translation(P(0, q.uniform(-.0014, .0014), 0) + c) @ Matrix.Rotation(a, 4, "X" if face[1] == "x" else "Y") @ Matrix.Translation(-c) @ o.matrix_world
    return o
def ring(at, face, tall=True, turn=None):
    """the old chrome bow pulls"""
    x, y, z = at; k = .042; out = {"+x": (1, 0), "-z": (0, -1)}[face]; al = (0, 1) if face == "+x" else (1, 0); f = lambda a, b, c: (x + out[0] * c + al[0] * b, F + y + a, z + out[1] * c + al[1] * b)
    p = [f(k, 0, .002), f(k * .8, 0, .020), f(0, 0, .027), f(-k * .8, 0, .020), f(-k, 0, .002)] if tall else [f(0, k, .002), f(-.004, k * .8, .020), f(-.006, 0, .026), f(-.004, -k * .8, .020), f(0, -k, .002)]
    os_ = [tube("pull", p, .0043, chrome, 6, res=4)] + [ball("pp", .008, q, chrome, 1, (1, 1, 1)) for q in (p[0], p[-1])]
    if turn: [hang(o, turn) for o in os_]
    return os_
def sheet(fn, nu, nv, m, i=None, rep=None, thick=0):
    """a surface through fn(u, v) -> house point"""
    V = [P(*fn(a / nu, b / nv)) for b in range(nv + 1) for a in range(nu + 1)]; me = bpy.data.meshes.new("sheet"); me.from_pydata(V, [], [(b * (nu + 1) + a, b * (nu + 1) + a + 1, (b + 1) * (nu + 1) + a + 1, (b + 1) * (nu + 1) + a) for b in range(nv) for a in range(nu)]); uv = me.uv_layers.new(name="UVMap").data
    for f in me.polygons:
        for li in f.loop_indices: k = me.loops[li].vertex_index; uv[li].uv = (k % (nu + 1) / nu, k // (nu + 1) / nv)
    me.shade_smooth(); o = bpy.data.objects.new("sheet", me); bpy.context.collection.objects.link(o); o.data.materials.append(m)
    if i is not None: cell(o, i, m=m, rep=rep)
    if thick: mod(o, "SOLIDIFY", thickness=thick, offset=0)
    return o
def lt(name, pts, at, m, color=None, n=28, **k):
    n = max(10, int(n * .8))
    o = lathe(name, pts, (at[0], F + at[1], at[2]), m, n, **k); return tint(o, color, m) if color else o
def rot(o, axis, deg, about=None):
    a = P(about[0], F + about[1], about[2]) if about else o.matrix_world.translation.copy(); ax = P(*axis); M = Matrix.Translation(a); o.matrix_world = M @ Matrix.Rotation(math.radians(deg), 4, ax) @ M.inverted() @ o.matrix_world; return o
def bottle(at, r, h, color, m=gloss, neck=.33, cap=None, label=None, lab=(.18, .55), n=22):
    q = h * (1 - neck); os_ = [lt("bot", [(0, 0), (r * .94, 0), (r, .006), (r, q * .92), (r * .86, q * 1.02), (r * .42, q * 1.16), (r * .34, q * 1.24), (r * .33, h * .97), (r * .40, h * .975), (r * .40, h), (0, h)], at, m, color, n)]
    if cap: os_.append(lt("cap", [(0, 0), (r * .46, 0), (r * .46, h * .10), (0, h * .10)], (at[0], at[1] + h * .93, at[2]), flat, cap, 14))
    if label is not None: a, b = q * lab[0], q * lab[1] + q * .2; os_.append(cell(lt("lab", [(r * 1.012, a), (r * 1.012, b)], at, decor, None, n), label, rep=(3, 1)))
    return os_
def mug(at, color, r=.040, h=.088, ry=0, handle=True):
    o = [lt("mug", [(0, .004), (r * .8, 0), (r * .96, .010), (r, h), (r * .9, h), (r * .86, .012), (0, .010)], at, gloss, color, 24)]
    if handle: a = math.radians(ry); c, s = math.cos(a), math.sin(a); o.append(tint(tube("mh", [(at[0] + c * (r + d), F + at[1] + y, at[2] + s * (r + d)) for d, y in ((-.004, h * .82), (.022, h * .74), (.026, h * .45), (-.003, h * .22))], .0055, gloss, 6, res=4), color, gloss))
    return o
def scatter(c, r, n, size, cols, seed, m=flat, sq=(1, .7, 1), sub=1, heap=.0, rough=0):
    q = np.random.default_rng(seed); out = []
    for _ in range(n):
        a, d = q.random() * 6.28, math.sqrt(q.random()) * r; s = size * q.uniform(.7, 1.25); at_ = (c[0] + d * math.cos(a), F + c[1] + s * .5 + heap * (1 - (d / r) ** 2) * q.random(), c[2] + d * math.sin(a)); o = ball("bit", s, at_, m, sub, sq, q.random() * 360)
        if rough:                                                    # cut fruit: rounded, dented and fibrous instead of faceted; darker low down between the pieces
            me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); k_ = q.normal(0, 1, (9, 3)); k_ /= np.linalg.norm(k_, axis=1)[:, None]; u = v / s; f = np.sin(u @ k_.T * q.uniform(1.5, 5, 9) + q.uniform(0, 6, 9)).sum(1) / 3; me.vertices.foreach_set("co", (v * (1 + rough * f)[:, None]).astype(np.float32).ravel()); me.update(); me.shade_smooth()
        rot(o, (1, 0, .3), q.uniform(-50, 50)); k = np.array(cols[q.integers(len(cols))])
        if rough: mod(o, "DECIMATE", ratio=.35); paint(o, lambda p, k=k: k * (np.clip(.42 + (p[:, 1] - F - c[1]) / .030, .42, 1.) * (.90 + .16 * np.sin(p[:, 0] * 700 + p[:, 2] * 420) * np.sin(p[:, 2] * 610)))[:, None], m); out.append(o)
        else: out.append(tint(o, tuple(k), m))
    return out

WHITE, CREAM, BLACK, DARK, STEELC = C("e9e7e2"), C("e4dccb"), C("141314"), C("0b0a09"), C("8d9094")
# ---------------------------------------------------------------- SOUTH WALL: stove, hood, wall cabinets, small counter, tall cabinet
sx0, sx1, sf = -3.60, -2.84, SZ - .66
bx(sx0, sx1, .06, .895, SZ - .02, sf + .035, gloss, WHITE, .006, 2)
for x in (sx0 + .06, sx1 - .06): [tint(cyl("foot", .02, .06, (x, F, z), flat, n=10), DARK) for z in (sf + .10, SZ - .10)]
bx(sx0 + .006, sx1 - .006, .075, .245, sf + .034, sf + .006, gloss, WHITE, .010, 3)                                                                                             # drawer
bx(sx0 + .006, sx1 - .006, .258, .752, sf + .034, sf, gloss, WHITE, .012, 3)                                                                                                    # oven door
def oval_plate(w, h, r, x, y, z, c, dz=.004):      # a flat plate with round corners on the oven door, facing the room
    bm = bmesh.new(); pts = [(sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in np.radians(np.linspace(a0, a0 + 90, 7))]; A_ = [bm.verts.new(P(x + a, F + y + b, z)) for a, b in pts]; B_ = [bm.verts.new(P(x + a, F + y + b, z + dz)) for a, b in pts]; f = bm.faces.new(A_); [bm.faces.new((A_[k], B_[k], B_[(k + 1) % len(A_)], A_[(k + 1) % len(A_)])) for k in range(len(A_))]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()
    if f.normal.y < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    uvbox(bm); return tint(from_bm("plate", bm, gloss, smooth=False), c, gloss)
mx_ = (sx0 + sx1) / 2; oval_plate(.372, .196, .030, mx_, .530, sf - .0006, C("bdbab2")); oval_plate(.360, .184, .025, mx_, .530, sf - .0016, C("8a8983")); oval_plate(.300, .124, .012, mx_, .532, sf - .0022, C("6d6c69"))      # frosted border, grey glass, the darker clear field
tint(box("oh", sx1 - sx0 - .050, .026, .021, ((sx0 + sx1) / 2, F + .704, sf - .042), gloss, bevel=.009, seg=3), WHITE, gloss); [tint(box("ohp", .030, .024, .044, (x, F + .705, sf - .020), gloss, bevel=.006, seg=2), WHITE, gloss) for x in (sx0 + .040, sx1 - .040)]
o = bx(sx0 + .002, sx1 - .002, .765, .895, sf + .06, sf + .004, gloss, WHITE, .010, 3); rot(o, (1, 0, 0), 10, ((sx0 + sx1) / 2, .765, sf + .02)); bx(sx0 + .01, sx1 - .01, .752, .768, sf + .05, sf + .020, flat, DARK, 0)
for x in (.09, .19, .38, .57, .67):
    M = Matrix.Translation(P(sx0 + x, F + .832, sf + .006)) @ Matrix.Rotation(math.radians(-80), 4, "X") @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.radians({.09: 0, .19: 4, .38: -38, .57: 0, .67: -3}[x]), 4, "Z"); q = [tint(lathe("knob", [(0, 0), (.0275, 0), (.0285, .002), (.0275, .006), (.0215, .009), (.0195, .024), (.018, .0265), (0, .0265)], (0, 0, 0), gloss, 28), WHITE, gloss), tint(box("grip", .0105, .036, .044, (0, .001, 0), gloss, bevel=.0045, seg=3), WHITE, gloss), tint(box("mark", .0022, .0012, .013, (0, .0368, -.012), gloss, bevel=0), C("5c5a58"), gloss)]      # skirt, stem and a bar to turn it by
    for o in q: o.matrix_world = M @ o.matrix_world
    [tint(box("tick", .0016 if k else .0045, .0045, .0006, (sx0 + x + .040 * math.sin(a), F + .832 + .040 * math.cos(a), sf + .0052 - .176 * .040 * math.cos(a) * -1), gloss, bevel=0, base=False), C("8b8985"), gloss) for k, a in enumerate(np.radians((0, 60, 120, 180, 240)))] if False else None
bx(sx0, sx1, .895, .912, SZ - .05, sf + .015, gloss, WHITE, .007, 3)                                                                                                            # cooktop
def guard(u, v): x = sx0 + u * (sx1 - sx0); h = .155 + .075 * (1 - abs(2 * u - 1) ** 3.2); return x, F + .905 + v * h, SZ - .075 + .035 * v
sheet(lambda u, v: guard(1 - u, v), 24, 3, gloss); tint(bpy.context.scene.objects[-1], WHITE, gloss)
o = sheet(lambda u, v: (guard(1 - u, 1)[0], guard(1 - u, 1)[1] + .006 * math.sin(math.pi * v), SZ - .040 + .035 * v), 24, 2, gloss); tint(o, WHITE, gloss)
for s in (sx0, sx1): bx(s - .001, s + .001, .905, 1.058, SZ - .07, SZ, gloss, WHITE, 0)
bx(sx0 + .02, sx1 - .02, .945, .949, SZ - .076, SZ - .070, flat, C("3a3a3c"), 0)
BUR = [(sx0 + .205, sf + .185), (sx0 + .205, sf + .43), (sx1 - .205, sf + .185), (sx1 - .205, sf + .43)]
for k in (0, 2):                                                                                                                                                     # grates and burners
    cx = BUR[k][0]; z0, z1 = sf + .065, sf + .55; y = .945
    for a, b, c, d in ((cx - .13, cx - .122, z0, z1), (cx + .122, cx + .13, z0, z1), (cx - .13, cx + .13, z0, z0 + .008), (cx - .13, cx + .13, z1 - .008, z1), (cx - .13, cx + .13, (z0 + z1) / 2 - .004, (z0 + z1) / 2 + .004)): bx(a, b, y - .009, y, c, d, iron, None, .002)
    for (bxx, bz) in BUR[k:k + 2]:
        for a in range(4): c, s = math.cos(a * math.pi / 2 + .0), math.sin(a * math.pi / 2); bx(*sorted((bxx + c * .035 - abs(s) * .0035, bxx + c * .125 + abs(s) * .0035)), y - .010, y + .003, *sorted((bz + s * .035 - abs(c) * .0035, bz + s * .118 + abs(c) * .0035)), iron, None, .0015)
        cyl("bc", .046, .010, (bxx, F + .911, bz), chrome, .040, 24); cyl("cap", .034, .008, (bxx, F + .922, bz), iron, .031, 24)
    for x in (cx - .126, cx + .126): [bx(x - .004, x + .004, .911, y, z - .004, z + .004, iron, None, 0) for z in (z0 + .004, z1 - .004)]
for cx, cz in BUR: lt("drip", [(.044, .003), (.080, .0012), (.094, .003), (.100, .0075), (.105, .0078), (.108, .003), (.109, 0)][::-1], (cx, .912, cz), chrome, None, 36)
qs = np.random.default_rng(31)
for _ in range(46):      # what boiled over and what fell off a spoon
    cx, cz = BUR[qs.integers(4)]; a, d = qs.uniform(0, 6.28), .115 + abs(qs.normal(0, .035)); x, z = cx + d * math.cos(a), cz + d * math.sin(a); r = qs.uniform(.0010, .0034)
    if sx0 + .02 < x < sx1 - .02 and sf + .04 < z < SZ - .09: tint(ball("spill", r, (x, F + .9124, z), gloss, 1, (qs.uniform(.8, 1.6), .22, 1), qs.uniform(0, 180)), C(("7a5230", "a8713a", "3c2a1c", "8a3a20")[qs.integers(4)]), gloss)
for k, (cx, cz) in enumerate(BUR):      # brown rings that no longer come off, thickest towards the front, and spills run down behind the knobs
    g = np.random.default_rng(70 + k)
    for j in range(9): a = g.uniform(0, 6.28); L = g.uniform(.5, 1.5); rr = .113 + g.uniform(-.002, .014) + .005 * (j % 3); w = g.uniform(.0012, .0040); A_ = np.linspace(a, a + L, 9); V = [P(cx + (rr + q * w * (.3 + math.sin(math.pi * t))) * math.cos(b), F + .9124, cz + (rr + q * w * (.3 + math.sin(math.pi * t))) * math.sin(b)) for t, b in zip(np.linspace(0, 1, 9), A_) for q in (-1, 1)]; me = bpy.data.meshes.new("burnt"); me.from_pydata([tuple(v) for v in V], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(8)]); o = bpy.data.objects.new("burnt", me); bpy.context.collection.objects.link(o); me.polygons[0].normal.z < 0 and me.flip_normals(); tint(o, C(("7a4e28", "a87c48", "4a3220", "c09a62")[g.integers(4)]), gloss)
    X.flakes("burnt", (cx, F + .9122, cz), .16, 7, .0034, [C("3a2618"), C("6b4424"), C("241a14")], gloss, 80 + k, lift=.05)
for k, (dx, h, L) in enumerate(((.115, .742, .05), (.29, .742, .11), (.302, .735, .06), (.47, .742, .035), (.64, .742, .08))): tint(tube("run", [(sx0 + dx, F + h, sf - .0006), (sx0 + dx + .002, F + h - L * .6, sf - .0006), (sx0 + dx + .001, F + h - L, sf - .0004)], .0011, gloss, 4, res=2), C(("b08a58", "9a6c3c")[k % 2]), gloss)
X.sack("rubbish", .36, .47, .27, (sx1 + .635, F, 5.33), C("ece9e4"), gloss, 11, 10, .50, (C("5d8f5a"), .30, .52, 3.6, 5.8), 30, 17, 0, -4); X.sack("rubbish", .30, .33, .26, (sx1 + .895, F, 5.35), C("c9cfd8"), gloss, 12, -20, .55, None, 26, 13, 0, 9); X.crumple("rubbish", .10, (sx1 + .62, F + .40, 5.32), C("d9c9a4"), flat, 13, 3, (1.2, .7, 1)); X.crumple("rubbish", .075, (sx1 + .865, F + .27, 5.33), C("8a6a4a"), flat, 14, 3, (1.2, .8, 1)); X.crumple("rubbish", .055, (sx1 + .77, F, 5.13), C("e6e3dc"), flat, 15, 3)
# saucepan, front left as you face it (east)
px, pz = BUR[2]; py = .949
lt("pan", [(0, .002), (.082, 0), (.090, .008), (.092, .098), (.097, .102), (.094, .105), (.089, .100), (.087, .011), (0, .009)], (px, py, pz), steel, None, 40); lt("soup", [(.0875, .055), (0, .055)], (px, py, pz), gloss, C("c08a4a"), 28)
tube("ph", [(px + .09, F + py + .085, pz + .01), (px + .13, F + py + .094, pz + .02), (px + .215, F + py + .100, pz + .035)], .0085, chrome, 8)
# kettle on the back left burner
kx, kz = BUR[1]; enam = C("355f63")
kt = [lt("k", [(0, .002), (.085, 0), (.098, .012), (.104, .045), (.096, .085), (.070, .118), (.046, .130), (.044, .133), (0, .134)], (kx, py, kz), gloss, enam, 40), lt("kl", [(.046, .131), (.044, .138), (.020, .148), (.006, .150), (.006, .156), (.014, .164), (.012, .174), (0, .176)], (kx, py, kz), gloss, enam, 28)]
kt += [tint(tube("ks", [(kx - .085, F + py + .055, kz - .030), (kx - .125, F + py + .078, kz - .044), (kx - .150, F + py + .118, kz - .053)], .0135, gloss, 10), enam, gloss)]
kt += [tube("kw", [(kx + .062, F + py + .115, kz), (kx + .070, F + py + .175, kz), (kx + .035, F + py + .222, kz), (kx - .035, F + py + .222, kz), (kx - .070, F + py + .175, kz), (kx - .062, F + py + .115, kz)], .0038, chrome, 6), tint(tube("kg", [(kx + .034, F + py + .223, kz), (kx, F + py + .228, kz), (kx - .034, F + py + .223, kz)], .0105, gloss, 10), C("5b3a22"), gloss)]
ix("kettle", *kt); pivot(bpy.data.objects["kettle"], kx, F + py, kz)
# black iron pan with its red handle sleeve
qx, qz = BUR[0]
ix("skillet", lt("sk", [(0, .003), (.098, 0), (.108, .006), (.124, .046), (.128, .047), (.126, .050), (.119, .046), (.104, .010), (0, .008)], (qx, py, qz), iron, None, 40), tube("sh", [(qx + .118, F + py + .038, qz - .035), (qx + .155, F + py + .044, qz - .062), (qx + .185, F + py + .046, qz - .085)], .009, iron, 8), tint(tube("sr", [(qx + .160, F + py + .044, qz - .065), (qx + .200, F + py + .047, qz - .095), (qx + .245, F + py + .050, qz - .128)], .0155, flat, 10), C("9d2234")))
sp = wood_sp = [box("sp", .052, .007, .085, (qx - .02, F + py + .013, qz + .01), butch, ry=40, bevel=.003), tube("sph", [(qx - .040, F + py + .020, qz + .028), (qx - .125, F + py + .062, qz + .088), (qx - .21, F + py + .104, qz + .148)], .0065, butch, 8)]
ix("spatula", *sp); pivot(bpy.data.objects["spatula"], qx - .02, F + py + .013, qz + .012)
# three dishes, one portion each: a flat sauce and what swims in it (the game sets them into the pan and both bowls)
def lump(at, r, c, sub=2, sq=(1, 1, 1), rough=.22, seed=0, m=None):
    o = ball("lump", r, (at[0], F + at[1], at[2]), m or gloss, sub, sq); q = np.random.default_rng(seed); a, b = q.normal(0, 1, (2, 3)); k = 1 / r
    for v in o.data.vertices: v.co *= 1 + rough * (math.sin(v.co.dot(Vector(a)) * k * 1.7 + 1) * .6 + math.sin(v.co.dot(Vector(b)) * k * 2.6) * .4)
    rot(o, (float(a[0]), float(a[1]), float(a[2])), float(q.uniform(0, 360))); return tint(o, c, m or gloss)
def cube(at, s, c, seed):
    q = np.random.default_rng(seed); o = box("dice", s * q.uniform(.8, 1.15), s * q.uniform(.7, 1), s * q.uniform(.8, 1.2), (at[0], F + at[1] - s * .35, at[2]), gloss, ry=q.uniform(0, 90), rx=q.uniform(-25, 25), rz=q.uniform(-25, 25), bevel=s * .22, seg=2); return tint(o, c, gloss)
def leaf(at, w, c, seed):
    q = np.random.default_rng(seed); a = q.uniform(0, 6.28); ca, sa = math.cos(a), math.sin(a); p, r = q.uniform(0, 6, 2); L = w * 1.6
    def f(u, v): x, z = (u - .5) * w * math.sin(math.pi * (.08 + .84 * v)), (v - .5) * L; return at[0] + ca * x - sa * z, F + at[1] + w * .16 * math.sin(u * 7 + p) * math.cos(v * 5 + r) + w * .05, at[2] + sa * x + ca * z
    return tint(sheet(f, 5, 7, fl2), c, fl2)
def portion(name, x, y, z, sauce, bits, seed):
    q = np.random.default_rng(seed); o = lt("sauce", [(0, .0335), (.030, .0335), (.055, .0325), (.068, .0305), (.0725, .0265)][::-1], (x, y, z), gloss, sauce, 40)
    for v in o.data.vertices: a = math.atan2(v.co.y, v.co.x); r = math.hypot(v.co.x, v.co.y); v.co.z += .0012 * math.sin(a * 3 + r * 90 + seed) + .0009 * math.sin(a * 5 - r * 140)
    L = [o]; pts = []
    for k, (kind, n, s, cols) in enumerate(bits):
        for i in range(n):
            for _ in range(40):
                a, d = q.uniform(0, 6.283), math.sqrt(q.random()) * (.060 - s * .4); p = (x + d * math.cos(a), z + d * math.sin(a))
                if all(math.hypot(p[0] - u[0], p[1] - u[1]) > (s + u[2]) * .55 for u in pts): break
            pts.append((*p, s)); at = (p[0], y + .0335 + s * .12, p[1]); c = C(cols[int(q.integers(len(cols)))]); L.append({"lump": lambda: lump(at, s * .55, c, 2, (1.15, .7, 1), .22, seed * 97 + k * 31 + i), "ball": lambda: lump(at, s * .5, c, 2, (1, .8, 1), .04, i), "cube": lambda: cube(at, s, c, seed * 53 + k * 17 + i), "leaf": lambda: leaf(at, s, c, seed * 11 + k * 7 + i)}[kind]())
    return ix(name, *L)
# towel over the oven handle
def towel(u, v):
    x = sx0 + .245 + (u - .5) * .165 * (1 - .10 * v) + .006 * math.sin(v * 7 + u * 3); L = .02 + .50 * v
    if v < .30: a = v / .30; y, z = F + .60 + .128 * a, sf - .016 - .002 * a
    elif v < .42: a = (v - .30) / .12 * math.pi; y, z = F + .728 + .016 * math.sin(a), sf - .042 + .026 * math.cos(a) - .000
    else: a = (v - .42) / .58; y, z = F + .728 - (.36 + .02 * math.sin(u * 5)) * a, sf - .064 - .016 * a - .010 * math.sin(u * 19 + a * 2) * (.3 + a)
    return x, y, z + .004 * math.sin(u * 40) * v
sheet(towel, 26, 34, cloth, 1, thick=0)
# hood
hz = SZ - .46; bm = bmesh.new(); pr = [(SZ, 1.60), (hz, 1.60), (hz - .005, 1.625), (hz, 1.665), (hz + .10, 1.725), (SZ, 1.725)]; a = [bm.verts.new(P(sx0, F + y, z)) for z, y in pr]; b = [bm.verts.new(P(sx1, F + y, z)) for z, y in pr]; bm.faces.new(a); bm.faces.new(b[::-1]); [bm.faces.new((a[i], b[i], b[(i + 1) % 6], a[(i + 1) % 6])[::-1]) for i in range(6)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); uvbox(bm); tint(from_bm("hood", bm, gloss, smooth=False), C("e6e0d0"), gloss)
bx(sx0 + .06, sx1 - .06, 1.590, 1.602, SZ - .08, hz + .05, flat, C("8a857a"), .001); bx(sx1 - .30, sx1 - .08, 1.632, 1.656, hz + .002, hz - .007, gloss, C("cfc7b4"), .002)
# wall cabinets
ud = .33; uz = SZ - ud; bx(sx0, sx1, 1.726, 2.26, SZ, uz + .004, cab, bevel=0); panel(sx0 - .002, sx0 + .016, 1.72, 2.262, SZ, uz, "-x" , "side"); panel(sx1 - .016, sx1 + .002, 1.72, 2.262, SZ, uz, "+x", "side"); bx(sx0, sx1, 1.72, 1.735, SZ, uz + .002, cab, bevel=0)
mid = (sx0 + sx1) / 2
panel(mid + .004, sx1 - .010, 1.745, 2.250, uz, uz - .020, "-z", "door2", flip=True); panel(sx0 + .010, mid - .004, 1.745, 2.250, uz, uz - .020, "-z", "door3", flip=True); ring((mid + .045, 1.86, uz - .020), "-z"); ring((mid - .045, 1.86, uz - .020), "-z")
rx0, rx1 = -4.07, sx0 - .004; bx(rx0, rx1, 1.43, 2.26, SZ, uz + .004, cab, bevel=0); panel(rx0 - .002, rx0 + .016, 1.425, 2.262, SZ, uz, "-x", "side"); panel(rx1 - .016, rx1 + .002, 1.425, 2.262, SZ, uz, "+x", "side"); panel(rx0 + .012, rx1 - .012, 1.445, 2.250, uz, uz - .020, "-z", "door0", flip=False); ring((rx1 - .06, 1.60, uz - .020), "-z")
for x, y0 in ((sx1 - .012, 1.80), (sx1 - .012, 2.18)): bx(x - .004, x + .010, y0, y0 + .05, uz - .008, uz - .0225, chrome, None, .002)
# small counter with the butcher block
bx0, bx1, bd = -4.235, sx0 - .010, .60; bz = SZ - bd; bx(bx0 + .012, bx1 - .012, 0, .07, SZ, bz + .07, flat, DARK, 0); bx(bx0, bx1, .07, .872, SZ, bz + .004, cab, bevel=0); panel(bx0 - .002, bx0 + .016, .07, .872, SZ, bz, "-x", "side"); panel(bx1 - .016, bx1, .07, .872, SZ, bz, "+x", "side")
panel(bx0 + .02, bx1 - .02, .695, .845, bz, bz - .020, "-z", "drawer0"); ring(((bx0 + bx1) / 2, .775, bz - .020), "-z", False); panel(bx0 + .02, bx1 - .02, .085, .672, bz, bz - .020, "-z", "door1", flip=True); ring((bx1 - .07, .575, bz - .020), "-z"); bx(bx0 + .02, bx1 - .02, .674, .693, bz + .002, bz - .001, flat, DARK, 0)
bx(bx0 - .015, bx1 + .006, .872, .912, SZ, bz - .032, butch, None, .006, 2); cty = .912
# tall cabinet in the corner
tx0, tx1, td = WX, -4.275, .40; tz = SZ - td; bx(tx0 + .01, tx1 - .012, 0, .06, SZ, tz + .05, flat, DARK, 0); bx(tx0, tx1, .06, 2.19, SZ, tz + .004, cab, bevel=0); panel(tx1 - .016, tx1 + .002, .06, 2.192, SZ, tz, "+x", "side"); bx(tx0, tx1 + .012, 2.19, 2.215, SZ, tz - .014, cab, None, .004)
panel(tx0 + .03, tx1 - .014, 1.135, 2.175, tz, tz - .021, "-z", "door0"); panel(tx0 + .03, tx1 - .014, .075, 1.105, tz, tz - .021, "-z", "door3", flip=False, turn=(tx0 + .03, tz, 2.2)); bx(tx0 + .03, tx1 - .014, 1.106, 1.134, tz + .002, tz - .002, flat, DARK, 0); ring((tx1 - .065, 1.27, tz - .021), "-z"); ring((tx1 - .065, .93, tz - .045), "-z")
# what stands on the butcher block
rcx, rcz = -3.80, SZ - .30
lt("rice", [(0, 0), (.100, 0), (.112, .012), (.122, .06), (.124, .13), (.120, .165), (.121, .172), (.116, .178), (.112, .200), (.090, .226), (.050, .238), (0, .240)], (rcx, cty, rcz), gloss, C("efede6"), 34); lt("rl", [(.1235, .163), (.1245, .168), (.1235, .173)], (rcx, cty, rcz), chrome, None, 34)
o = tint(tube("rh", [(rcx + .055, F + cty + .228, rcz), (rcx + .045, F + cty + .262, rcz), (rcx, F + cty + .275, rcz), (rcx - .045, F + cty + .262, rcz), (rcx - .055, F + cty + .228, rcz)], .012, gloss, 8), C("efede6"), gloss)
bx(rcx - .040, rcx + .040, cty + .045, cty + .125, rcz - .115, rcz - .1285, gloss, C("d5d2ca"), .008, 2); bx(rcx - .022, rcx + .022, cty + .092, cty + .112, rcz - .125, rcz - .130, gloss, C("2c3236"), .002); tint(cyl("rb", .010, .006, (rcx, F + cty + .068, rcz - .126), gloss, n=16, rx=90), C("d2622e"), gloss)
bottle((-3.655, cty, SZ - .075), .034, .30, C("1c1a12"), neck=.36, cap=C("2a1414")); bottle((-3.715, cty, SZ - .06), .031, .27, C("2c2410"), neck=.30, cap=C("b8a070")); bottle((-3.985, cty, SZ - .22), .036, .29, C("20301a"), neck=.34, cap=C("1f1f1f"), label=9, lab=(.12, .72))
lt("jug", [(0, .004), (.052, 0), (.060, .02), (.066, .17), (.070, .185), (.066, .186), (.060, .17), (.054, .022), (0, .012)], (-4.115, cty, SZ - .30), blue, C("35383c"), 28); lt("jugl", [(0, .19), (.070, .19), (.070, .205), (.02, .212), (0, .212)], (-4.115, cty, SZ - .30), gloss, C("1b1b1d"), 28); tint(tube("jh", [(-4.18, F + cty + .165, SZ - .30), (-4.222, F + cty + .150, SZ - .30), (-4.220, F + cty + .06, SZ - .30), (-4.175, F + cty + .04, SZ - .30)], .009, gloss, 8), C("1b1b1d"), gloss)
lt("crock", [(0, 0), (.046, 0), (.050, .01), (.050, .13), (.046, .13), (.045, .012), (0, .012)], (-4.06, cty, SZ - .09), gloss, C("a7a59c"), 24)
for i, (dx, dz, L, c, sq) in enumerate(((.03, .01, .30, "8a5a34", (1, 1.5, .35)), (-.03, .02, .28, "c79a62", (1, 1.6, .3)), (.0, -.02, .33, "2a2a2c", (1.1, 1.3, .3)), (-.012, .03, .31, "b4402f", (.9, 1.5, .3)))):
    b = (-4.06, F + cty + .02, SZ - .09); e = (-4.06 + dx * 2.4, F + cty + L, SZ - .09 - abs(dz) * 1.6); tint(tube("ut", [b, e], .0055, flat, 6, res=1), C(c)); tint(ball("uh", .026, (e[0], e[1] + .02, e[2]), flat, 2, sq), C(c))
lx, lz = -4.02, bz + .14; o1 = lt("lidg", [(.108, .006), (.095, .020), (.05, .032), (.008, .036)], (lx, cty, lz), clear, C("c9d3d2"), 36); lt("lidr", [(.104, .001), (.112, .001), (.113, .008), (.106, .010)], (lx, cty, lz), chrome, None, 36); lt("lidk", [(.007, .035), (.006, .047), (.017, .054), (.015, .064), (0, .066)], (lx, cty, lz), gloss, C("1b1b1d"), 18)
def outlet(x, y, z, face): d = .0055; s = (.036, d) if face == "-z" else (d, .036); bx(x - s[0], x + s[0], y - .058, y + .058, z - s[1], z + s[1], gloss, C("e8e2d2"), .003, 2); [bx(x - s[0] * .5 - (.004 if face == "+x" else 0), x + s[0] * .5 + (.004 if face == "+x" else 0), y + k - .015, y + k + .015, z - s[1] * (.5 if face == "+x" else 1.5), z + s[1] * .5, gloss, C("d4ccba"), .002) for k in (-.026, .026)]
outlet(-4.17, 1.32, SZ - .002, "-z"); outlet(-2.755, 1.05, SZ - .002, "-z"); tint(tube("cord", [(-2.755, F + 1.03, SZ - .012), (-2.752, F + .95, SZ - .03), (-2.775, F + .70, SZ - .022), (-2.745, F + .42, SZ - .03), (-2.80, F + .20, SZ - .03), (-2.88, F + .14, SZ - .04)], .0035, flat, 6), BLACK); tint(tube("cord2", [(-4.17, F + 1.30, SZ - .012), (-4.12, F + 1.20, SZ - .04), (-4.05, F + 1.10, SZ - .03), (-3.92, F + .96, SZ - .06), (-3.86, F + .93, SZ - .14)], .0035, flat, 6), C("d8d2c6"))
# bin and a white bag by the stove
lt("bin", [(0, 0), (.125, 0), (.130, .01), (.138, .34), (.140, .345), (.140, .365), (.10, .395), (.03, .41), (0, .412)], (-2.655, 0, SZ - .17), steel, None, 34)
def bag(u, v): a = u * 2 * math.pi; r = (.125 + .012 * math.sin(a * 5) * v + .006 * math.sin(a * 11 + v * 9)) * (1 - .10 * (1 - v) ** 3) * (1 + .10 * math.sin(v * 3.1)); return -2.545 + r * .9 * math.cos(a), F + .30 * v + .02 * math.sin(a * 3) * v, SZ - .47 + r * .95 * math.sin(a)
o = sheet(lambda u, v: bag(1 - u, v), 40, 12, cloth, 15); lt("bagt", [(0, .24), (.11, .25)], (-2.545, 0, SZ - .47), flat, C("6a7a58"), 20)

# ---------------------------------------------------------------- WEST WALL: the long counter
cd, cf = .60, WX + .60; cz0, cz1 = 1.0, 4.29; H = .872
bx(WX, cf - .07, 0, .07, cz0, cz1 - .01, flat, DARK, 0)
units = [(4.285, 3.72, "a"), (3.72, 3.235, "b"), (3.235, 2.72, "c"), (2.72, 1.86, "d"), (1.86, 1.0, "e")]
bx(WX, cf - .004, .07, .10, cz0, cz1, cab, bevel=0); bx(WX, WX + .02, .07, H, cz0, cz1, flat, DARK, 0)                                                                                  # carcass: open boxes, dark inside
for z in (4.285, 3.72, 3.235, 2.72, 1.86, 1.018): panel(WX, cf, .07, H if z in (4.285, 1.018) else .69, z - .018, z, "+z", "side"); bx(cf - .0195, cf + .001, .07, H, z - .040 if z < 4.2 else z - .030, z + .022 if z < 4.2 else z, cab, None, .002)
bx(cf - .02, cf, .825, H, cz0, cz1, cab, None, .001); bx(cf - .02, cf, .675, .700, cz0, cz1, cab, None, .001); bx(WX + .03, cf - .025, .10, .690, cz0 + .02, cz1 - .02, flat, DARK, 0); bx(WX + .03, cf - .06, .69, H - .02, cz0 + .02, 2.33, flat, DARK, 0); bx(WX + .03, cf - .06, .69, H - .02, 3.29, cz1 - .02, flat, DARK, 0)
def drawer_front(z1, z0, name, out=0.):
    panel(cf + out, cf + out + .020, .705, .835, z0 + .022, z1 - .022, "+x", name); ring((cf + out + .020, .775, (z0 + z1) / 2), "+x", False)
    if out > .02: bx(cf - .05, cf + out + .002, .725, .815, z0 + .035, z0 + .047, butch, None, 0); bx(cf - .05, cf + out + .002, .725, .815, z1 - .047, z1 - .035, butch, None, 0); bx(cf - .05, cf + out, .725, .735, z0 + .04, z1 - .04, butch, None, 0); [tint(tube("cut", [(cf - .04, F + .765 + .01 * (k % 3), z0 + .09 + k * .055), (cf + out * .9, F + .772 + .008 * (k % 2), z0 + .10 + k * .053)], .006, gloss, 6, res=1), C(("c9a13a", "7d8a3a", "b8b8ba", "8a5a34", "c9c9cb", "4a6a3c", "a33b2c")[k % 7]), gloss) for k in range(7)]
drawer_front(4.285, 3.72, "drawer0", .085); drawer_front(2.72, 1.86, "drawer1", .072); drawer_front(1.86, 1.0, "drawer0")
for z1, z0 in ((3.72, 3.235), (3.235, 2.72)): panel(cf, cf + .012, .705, .835, z0 + .015, z1 - .015, "+x", "drawer1")
def lowdoor(z1, z0, name, a=0, flip=False, pull="n", tilt=0, drop=0):
    h = (cf, z1 - .024) if pull == "n" else (cf, z0 + .024); t = (h[0], h[1], a, tilt, drop) if a else None; panel(cf + .001, cf + .021, .095, .672, z0 + .024, z1 - .024, "+x", name, flip=flip, turn=t); ring((cf + .021, .58, (z0 + .075) if pull == "n" else (z1 - .075)), "+x", True, t)
lowdoor(4.285, 3.72, "door1", 0, True); lowdoor(3.72, 3.235, "door2", 0); lowdoor(3.235, 2.72, "door0", 22, False, "s", -4.6, .046); lowdoor(2.72, 1.86, "door3", -1.5, True); lowdoor(1.86, 1.0, "door1", 0, True)
# top with a hole for the sink
kz0, kz1, kx0, kx1 = 2.38, 3.24, WX + .10, cf - .045; e = cf + .035
for a, b, c, d in ((WX, e, kz1, cz1 + .012), (WX, e, cz0 - .002, kz0), (WX, kx0, kz0, kz1), (kx1, e, kz0, kz1)): bx(a, b, H, .912, c, d, lam, bevel=0)
tube("nose", [(e, F + .892, cz0), (e, F + .892, 2.6), (e, F + .892, cz1 + .01)], .0205, lam, 12, res=2); tube("nose2", [(WX + .01, F + .892, cz1 + .012), (e, F + .892, cz1 + .012)], .0205, lam, 12, res=2); ball("nb", .0207, (e, F + .892, cz1 + .012), lam, 2)
bx(WX, WX + .012, .912, 1.425, cz0, cz1 - .03, gloss, C("f1efeb"), .002); bx(WX, WX + .022, .912, .975, cz0, cz1 - .03, lam, None, .004); tint(tube("wire", [(WX + .017, F + 1.045, cz1 - .05), (WX + .016, F + 1.040, 3.2), (WX + .017, F + 1.046, 2.4)], .003, flat, 6, res=8), C("2c2723"))
pink = C("e6cdbd")
def bowl(z0, z1):
    """a soft-cornered basin"""
    bm = bmesh.new(); rows = []; cx, cz, a, b = (kx0 + kx1) / 2, (z0 + z1) / 2, (kx1 - kx0) / 2, (z1 - z0) / 2
    for k, (s, y, p) in enumerate(((1.0, .9135, 13), (.945, .9130, 9), (.915, .902, 7), (.915, .86, 6), (.89, .785, 6), (.84, .752, 5), (.70, .742, 4), (.30, .736, 2), (.13, .734, 2))):
        row = []
        for i in range(56): t = i / 56 * 2 * math.pi; c, q = math.cos(t), math.sin(t); r = (abs(c) ** p + abs(q) ** p) ** (-1 / p); inset = (1 - s) * min(a, b) if s > .5 else 0; row.append(bm.verts.new(P(cx + c * r * (a - inset if s > .5 else a * s), F + y, cz + q * r * (b - inset if s > .5 else b * s))))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]): [bm.faces.new((r0[i], r0[(i + 1) % 56], r1[(i + 1) % 56], r1[i])) for i in range(56)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); uvbox(bm); o = from_bm("basin", bm, gloss); o.data.update()
    if sum(f.normal.z * f.area for f in o.data.polygons) < 0: o.data.flip_normals()
    def worn(p): d = np.hypot(p[:, 0] - cx, p[:, 2] - cz); y = p[:, 1] - F; n = X.n3(p, 38, int(z0 * 9)); rust = np.exp(-np.clip(d - .045, 0, 9) / (.035 + .012 * n)) * (y < .78); tide = np.exp(-((y - .848 - .004 * n) / .012) ** 2) * .34; run = np.exp(-(((p[:, 2] - cz) - .02 * n) / .022) ** 2) * (p[:, 0] < cx) * (y < .90) * .30; c = np.array(pink) * (1 - .12 * step(.80, .74, y) - .05 * np.clip(n, 0, 2) * (y < .85))[:, None]; k = np.clip(.62 * rust + tide + run, 0, .8)[:, None]; return c * (1 - k) + np.array(C("9a6a45")) * k
    paint(o, worn, gloss); red = lt("drain", [(.052, .7375), (.050, .744), (.034, .742), (.030, .730)], (cx, 0, cz), gloss, C("c43a1c"), 28); lt("dr2", [(.034, .7365), (.0, .7365)], (cx, 0, cz), flat, DARK, 20)
zm = (kz0 + kz1) / 2; bowl(kz0, zm); bowl(zm, kz1)
def corner(cx, cz, sx, sz, r=.044, n=9):
    """closes the square hole behind the rim's round corner"""
    A = [(cx + sx * r * (1 - math.cos(t)), cz + sz * r * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, n)]; V = [P(cx - sx * .004, F + .9124, cz - sz * .004)] + [P(x, F + .9124, z) for x, z in A]; me = bpy.data.meshes.new("cor"); me.from_pydata(V, [], [(0, k + 1, k) for k in range(1, n)]); u = me.uv_layers.new(name="UVMap").data
    for l in me.loops: c = me.vertices[l.vertex_index].co; u[l.index].uv = (c.x, c.y)
    o = bpy.data.objects.new("cor", me); bpy.context.collection.objects.link(o); o.data.materials.append(lam); (me.flip_normals() if sum(p.normal.z for p in me.polygons) < 0 else None)
rimp = []
for cx, cz, sx, sz, t0 in ((kx0, kz0, 1, 1, 180), (kx1, kz0, -1, 1, 270), (kx1, kz1, -1, -1, 0), (kx0, kz1, 1, -1, 90)):
    corner(cx, cz, sx, sz); r = .044; rimp += [(cx + sx * r + r * math.cos(math.radians(t0 + a)), F + .9130, cz + sz * r + r * math.sin(math.radians(t0 + a))) for a in (0, 30, 60, 90)]
rm = tube("rim", rimp, .0065, chrome, 8, True, res=5)
for z in (kx0 + .012, kx1 - .012): bx(z - .012, z + .012, .885, .9128, zm - .026, zm + .026, gloss, pink, .003, 2)
# corners of the basins where they leave the rectangle are closed by this plate, just below the rim
bx(kx0 + .004, kx1 - .004, .880, .9142, zm - .011, zm + .011, gloss, pink, .005, 3)
# tap: a wide base, arched spout, lever, sprayer
fx, fz = WX + .065, zm; bx(fx - .028, fx + .028, .912, .930, fz - .12, fz + .12, chrome, None, .012, 3); lt("tb", [(.026, 0), (.024, .02), (.022, .075), (.018, .09), (0, .094)], (fx, .928, fz), chrome, None, 24)
sa = math.radians(-42); sq_ = lambda d, y: (fx + d * math.cos(sa), F + y, fz - d * math.sin(sa))                      # swung out over the south basin, as they left it
ix("sink_spout", tube("spout", [sq_(.004, .995), sq_(.045, 1.062), sq_(.125, 1.088), sq_(.200, 1.062), sq_(.236, 1.012)], .0125, chrome, 12, res=8), lt("aer", [(.0135, -.004), (.0150, 0), (.0150, .024), (.0125, .028)], (sq_(.238, 0)[0], .990, sq_(.238, 0)[2]), chrome, None, 20))
ix("sink_lever", tube("lev", [(fx, F + 1.018, fz), (fx + .006, F + 1.05, fz), (fx + .030, F + 1.105, fz), (fx + .048, F + 1.130, fz)], .0085, chrome, 8), ball("levb", .020, (fx, F + 1.020, fz), chrome, 2, (1, .8, 1))); pivot(bpy.data.objects["sink_lever"], fx, F + 1.018, fz)
lt("spray", [(.018, 0), (.016, .02), (.013, .04), (.017, .07), (.014, .085), (0, .088)], (fx, .912, fz - .19), gloss, C("2a2a2c"), 18)
o = lt("soapd", [(0, 0), (.036, 0), (.038, .008), (.038, .125), (.030, .145), (.014, .155), (.014, .170), (0, .170)], (WX + .075, .912, 3.31), gloss, C("5a2608"), 26); tint(tube("pump", [(WX + .075, F + 1.08, 3.31), (WX + .075, F + 1.125, 3.31)], .005, gloss, 6, res=1), BLACK, gloss); bx(WX + .062, WX + .115, 1.122, 1.134, 3.302, 3.318, gloss, BLACK, .003)
lt("pcup", [(0, 0), (.026, 0), (.031, .066), (.028, .066), (.024, .006), (0, .006)], (WX + .055, .912, 3.13), gloss, C("d58a94"), 20); tint(ball("spg", .035, (WX + .06, F + .940, 2.33), flat, 2, (.9, .45, 1.3)), C("7fa455")); tint(ball("scr", .030, ((kx0 + kx1) / 2 + .10, F + .765, 2.52), flat, 2, (1, .6, 1.2)), C("3f8a5a"))
# upper cabinets
def upper(z1, z0, doors, y0=1.425, y1=2.27, dp=.33, gap=0):
    f = WX + dp; bx(WX, f - .004, y0, y1, z0, z1, cab, bevel=0); panel(WX, f, y0 - .004, y1 + .002, z1 - .016, z1 + .002, "+z", "side"); panel(WX, f, y0 - .004, y1 + .002, z0 - .002, z0 + .016, "-z", "side"); n = len(doors); w = (z1 - z0 - gap) / n
    if gap: bx(f - .003, f + .001, y0 + .02, y1 - .02, z0 + .004, z0 + gap, flat, DARK, 0)
    for k, (nm, fl, side) in enumerate(doors): a, b = z1 - k * w, z1 - (k + 1) * w; panel(f, f + .020, y0 + .015, y1 - .015, b + .006, a - .010, "+x", nm, flip=fl); ring((f + .020, y0 + .16, b + .055 if side == "n" else a - .06), "+x")
upper(4.215, 3.44, [("door0", False, "n")], gap=.045); upper(2.32, 1.0, [("door2", True, "s"), ("door1", False, "n")])
# galvanised gooseneck lamp
gz, gy = 2.88, 2.02; galv = mat("galv", (.50, .51, .50), .42, .55); cyl("gp", .048, .018, (WX, F + gy + .02, gz), galv, n=28, rz=-90); tube("goose", [(WX + .01, F + gy + .02, gz), (WX + .055, F + gy + .06, gz), (WX + .075, F + gy + .19, gz), (WX + .145, F + gy + .265, gz), (WX + .225, F + gy + .22, gz), (WX + .245, F + gy + .12, gz)], .0085, galv, 10)
S = (WX + .245, gy - .06, gz); ix("lamp", lt("shade", [(.024, .195), (.032, .19), (.034, .125), (.046, .112), (.095, .080), (.128, .040), (.132, .0), (.129, .0), (.124, .038), (.092, .074), (.044, .104), (.020, .11)][::-1], S, galv, None, 40))
warm = mat("bulb", (.95, .90, .78), .3); ix("lamp_bulb", lt("bulb", [(0, -.022), (.020, -.016), (.030, .004), (.030, .022), (.018, .05), (.014, .075), (.014, .10)], S, warm, None, 24))
# hanging plate with its cord, nail
pzz, pyy = 2.88, 1.66; o = lt("plate", [(0, .010), (.062, .010), (.064, .017), (.072, .024), (.120, .025), (.135, .020), (.139, .010), (.135, .002), (0, .002)][::-1], (0, 0, 0), decor, None, 48); me = o.data; uv = me.uv_layers.active.data
for f in me.polygons:
    for li in f.loop_indices: c = me.vertices[me.loops[li].vertex_index].co; uv[li].uv = ((3 + .5 + c.x / .139 * .485) / 4, (0 + .5 + c.y / .139 * .485) / 4)
o.matrix_world = Matrix.Translation(P(WX + .004, F + pyy, pzz)) @ Matrix.Rotation(math.radians(90), 4, "Y"); o = lt("plm", [(.0615, .0125), (0, .0125)], (0, 0, 0), chrome, None, 36); o.matrix_world = Matrix.Translation(P(WX + .004, F + pyy, pzz)) @ Matrix.Rotation(math.radians(90), 4, "Y"); tint(tube("cordp", [(WX + .012, F + pyy + .12, pzz + .05), (WX + .008, F + pyy + .235, pzz), (WX + .012, F + pyy + .12, pzz - .05)], .0016, flat, 4, res=2), C("8a6f50")); cyl("nail", .0035, .022, (WX, F + pyy + .236, pzz), chrome, n=8, rz=-90)
tint(tube("spoon", [(WX + .02, F + 1.40, 2.40), (WX + .02, F + 1.16, 2.405)], .0055, flat, 6, res=1), C("7a4a2c")); tint(ball("spoonb", .026, (WX + .024, F + 1.13, 2.405), flat, 2, (.35, 1.5, 1)), C("7a4a2c"))
# on the counter, south end to north end
cy = .912; ex, ez = cf - .16, 4.10
lt("enam", [(0, .004), (.105, 0), (.120, .012), (.128, .085), (.134, .092), (.1315, .0945)], (ex, cy, ez), gloss, C("1b5fae"), 34); lt("enami", [(.1315, .0945), (.123, .088), (.1155, .018), (.0, .0135)], (ex, cy, ez), gloss, C("e9e9e6"), 34)      # white inside; the points run inwards, so its faces look inwards already
for s in (-1, 1): tint(tube("eh", [(ex - .03, F + cy + .078, ez + s * .126), (ex - .026, F + cy + .080, ez + s * .160), (ex + .026, F + cy + .080, ez + s * .160), (ex + .03, F + cy + .078, ez + s * .126)], .0075, gloss, 8), C("1b5fae"), gloss)
gx_, gz_ = cf - .105, 3.835; lt("mc", [(0, .0030), (.056, .0010), (.0665, .0050), (.0725, .0160), (.0742, .0500), (.0750, .0860), (.0785, .0925), (.0800, .0955), (.0772, .0958), (.0735, .0880), (.0722, .0500), (.0700, .0175), (.0630, .0088), (0, .0075)], (gx_, cy, gz_), clear, C("dcd2cc"), 30); lt("mcr", [(.0790, .0948), (.0806, .0956), (.0797, .0968), (.0776, .0962)], (gx_, cy, gz_), gloss, C("cfd2d0"), 30); lt("mcf", [(.052, .0006), (.062, .0004), (.0665, .0030), (.0560, .0034)], (gx_, cy, gz_), gloss, C("a7a8a4"), 30)      # a small glass saucepan with this morning's tea in it
lt("mcl", [(0, .0085), (.0615, .0095), (.0685, .0180), (.0708, .0460)], (gx_, cy, gz_), blue, C("6e3a2c"), 30); TH.brew("mct", gx_, F + cy + .0452, gz_, .0709, C("6b3a2d"), gloss, 5, 30); hd = np.array([.50, 0, .866]); tint(tube("mch", [(gx_ + hd[0] * q_, F + cy + y_, gz_ + hd[2] * q_) for q_, y_ in ((.0755, .070), (.090, .0765), (.118, .080), (.165, .0835), (.198, .0845))], .0088, gloss, 10), C("2a1715"), gloss); tint(tube("mcb", [(gx_ + math.cos(t_) * .0768, F + cy + .079, gz_ + math.sin(t_) * .0768) for t_ in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .0016, chrome, 4, True, res=1), C("c8c8c8"), gloss)
bottle((WX + .10, cy, 4.12), .037, .30, C("120d10"), neck=.40, cap=C("3a1016"), label=10, lab=(.15, .60)); lt("grind", [(0, 0), (.026, 0), (.027, .01), (.022, .06), (.026, .12), (.024, .19), (.018, .215), (0, .218)], (WX + .11, cy, 4.02), gloss, BLACK, 22)
o = box("tin", .085, .155, .06, (WX + .08, F + cy, 3.90), decor, ry=80, bevel=.004); cell(o, 9, True); o = box("bagp", .075, .19, .13, (WX + .20, F + cy, 3.70), decor, ry=64, bevel=.010, seg=3); cell(o, 11, True); o = box("bagp2", .12, .16, .09, (WX + .10, F + cy, 3.62), decor, ry=100, bevel=.012, seg=3); cell(o, 11, True)
o = ball("loaf", .075, (WX + .30, F + cy + .052, 3.60), decor, 3, (.75, .72, 1.35), 24); cell(o, 12, True); lt("jar", [(0, 0), (.040, 0), (.042, .006), (.042, .10), (.036, .112), (.036, .118), (0, .118)], (WX + .11, cy, 3.46), clear, C("cfd8d4"), 24); lt("jarf", [(0, .003), (.039, .003), (.039, .078), (0, .082)], (WX + .11, cy, 3.46), flat, C("b9935a"), 20); lt("jarl", [(0, .117), (.038, .117), (.038, .134), (0, .135)], (WX + .11, cy, 3.46), gloss, C("b8b8b8"), 20)
mug((cf - .22, cy, 3.43), C("e7e4dc"), ry=60); ix("cup_a", *mug((-3.705, cty, bz + .085), C("ece8de"), ry=-120)); ix("cup_b", *mug((-3.815, cty, bz + .075), C("5f8a86"), ry=-60)); [pivot(bpy.data.objects[n], x, F + cty, z) for n, x, z in (("cup_a", -3.705, bz + .085), ("cup_b", -3.815, bz + .075))]
# plastic tub with cutlery and herbs, wok and lids drying, north of the sink
tb = (WX + .33, 2.13); pts = lambda y, k: [(tb[0] - .11 * k, y, tb[1] - .16 * k), (tb[0] + .11 * k, y, tb[1] - .16 * k), (tb[0] + .11 * k, y, tb[1] + .16 * k), (tb[0] - .11 * k, y, tb[1] + .16 * k)]
def tub_():
    rows = [(.86, .010, 1), (.98, .004, 1), (1.0, .012, 1), (1.09, .128, 1), (1.15, .131, 1), (1.155, .124, 1)]; n = 40; bm = bmesh.new(); V = []
    for k, y, _ in rows: V.append([bm.verts.new(P(tb[0] + .108 * k * math.copysign(abs(math.cos(t)) ** .28, math.cos(t)), F + cy + y, tb[1] + .158 * k * math.copysign(abs(math.sin(t)) ** .28, math.sin(t)))) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    for a, b in zip(V, V[1:]): [bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
    bm.faces.new(V[0][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); uvbox(bm); return tint(from_bm("tub", bm, tubm), C("e9eef0"), tubm)
tub_(); ring_ = [(tb[0] + .108 * 1.155 * math.copysign(abs(math.cos(t)) ** .28, math.cos(t)), F + cy + .129, tb[1] + .158 * 1.155 * math.copysign(abs(math.sin(t)) ** .28, math.sin(t))) for t in np.linspace(0, 2 * math.pi, 32, endpoint=False)]; tint(tube("tubr", ring_, .0034, gloss, 6, True, res=2), C("f3f5f5"), gloss)
def fryer(at, r, h, turns, hd, L):
    """a deep black pan, stood up to dry"""
    o = [lt("fry", [(0, 0), (r * .80, 0), (r * .86, .006), (r * .99, h), (r, h + .003), (r * .965, h + .001), (r * .84, .010), (0, .006)], (0, 0, 0), iron, None, 44), lt("fryb", [(0, -.0006), (r * .60, -.0006), (r * .60, -.0016), (0, -.0016)][::-1], (0, 0, 0), gloss, C("1b1b1d"), 32), tint(tube("fryh", [(r * .97 * hd[0], h * .7, r * .97 * hd[1]), ((r + .05) * hd[0], h * .95, (r + .05) * hd[1]), ((r + L) * hd[0], h * 1.1, (r + L) * hd[1])], .0095, flat, 8), C("141416"))]
    M = Matrix.Translation(P(at[0], F + at[1], at[2]))
    for ax, d in turns: M = M @ Matrix.Rotation(math.radians(d), 4, P(*ax))
    for q in o: q.matrix_world = M @ q.matrix_world
fryer((tb[0] - .095, cy + .190, 2.02), .160, .085, (((0, 1, 0), 18), ((0, 0, 1), -68)), (-.95, .30), .13); fryer((tb[0] - .045, cy + .175, 2.225), .140, .080, (((0, 1, 0), -14), ((0, 0, 1), -58)), (.2, .98), .12)
X.cloth_heap("dishcloth", .26, .20, .045, (cf - .13, F + cy, 1.735), C("d8d3c6"), flat, 31, 25, 20, 16, (C("8a3b34"), .034, .006)); X.crumple("spg2", .030, (WX + .115, F + cy, 2.99), C("5f9a62"), flat, 32, 3, (1.3, .6, .9), 22, .1); X.flakes("scum", ((kx0 + kx1) / 2 + .02, F + .7372, 2.59), .055, 14, .0045, [C("5a7a3a"), C("a8502a"), C("d8c8a0")], gloss, 33)
tint(ball("gsp", .032, (tb[0] + .075, F + cy + .150, 2.10), gloss, 3, (.9, .35, 1.4), 30), C("6fae62"), gloss)
for k in range(9): a = rng.uniform(-.06, .09); tint(tube("ck", [(tb[0] + a * .9, F + cy + .02, tb[1] - .10 + .02 * k), (tb[0] + a * 1.3 + .02, F + cy + .15 + .02 * (k % 3), tb[1] - .16 + .045 * k)], .0045, flat, 6, res=1), C(("c79a62", "8a5a34", "b9b9bb", "6f8a3c")[k % 4]))
o = box("cutb", .30, .40, .022, (WX + .055, F + cy, 1.52), butch, ry=90, rx=0, bevel=.012, seg=3); rot(o, (0, 0, 1), 5)
# the yellow flowered cloth that hangs over the edge, with a wooden plate
def ycloth(u, v):
    z = 1.60 - .52 * u + .008 * math.sin(v * 9); s = v * .60; L = .40; lip = e + .021
    if s < L: x, y = lip - L + s, F + cy + .0045 + .004 * max(0, math.sin(u * 14 + v * 9)) * (.4 + v)
    else: q = s - L; x, y = lip + min(q * .4, .007) + .010 * q / .2 * math.sin(u * 16), F + cy - q + .001 - .02 * math.sin(u * 4) * q / .2
    return x, y, z
sheet(ycloth, 26, 30, cloth, 0, rep=(1.6, 1.8)); lt("wpl", [(0, .004), (.07, 0), (.10, .012), (.125, .026), (.122, .029), (.095, .017), (0, .012)], (WX + .43, cy + .008, 1.32), gloss, C("6b3c22"), 32); scatter((WX + .43, cy + .018, 1.32), .055, 5, .026, [C("c8662a"), C("d38a35"), C("b9502a")], 3, gloss, (1, .95, 1), 2)

# ---------------------------------------------------------------- broom on the closet door
bzp, byp = 4.81, 1.23                                                                  # where the bristles are tied
hp = [(WX + .055, F + byp - .06, bzp - .007), (WX + .0545, F + byp + .36, bzp + .042), (WX + .054, F + byp + .78, bzp + .091)]; hd_ = tube("bh", hp, .0115, flat, 10, res=22); y0 = F + byp
paint(hd_, lambda p: np.where((p[:, 1] > y0 + .735)[:, None], np.array(C("2f8f4e")), np.where((((p[:, 1] - y0) * 34) % 1 < .30)[:, None], np.array(C("7c1a4a")), np.array(C("d5297c"))))); br = [hd_]
def bris(side):
    def f(u, v): a = (u - .5) * 1.05; L = .33 * v * (1 - .10 * abs(2 * u - 1)); w = 1 - .35 * v; r = .018 + .012 * v; return WX + .055 + side * r * math.cos((u - .5) * math.pi) * (1 - .55 * v) , F + byp + .02 - L * math.cos(a * v * 1.0), bzp - .02 * v + (u - .5) * .035 + math.sin(a) * L * .95
    return f
strawc = lambda p: np.array(C("a8925c")) * (.62 + .55 * ((np.sin(p[:, 2] * 900 + p[:, 1] * 40) * 43758.5) % 1))[:, None]
for s in (1, -1): o = sheet(bris(s), 40, 14, flat); (o.data.flip_normals() if s > 0 else None); paint(o, strawc); br.append(o)
V, Fc = [], []
for k in range(260):
    u = rng.random(); a = (u - .5) * 1.10; L = .33 * rng.uniform(.75, 1.10); x = WX + .055 + rng.normal(0, .010); b = (x, F + byp + .01, bzp + (u - .5) * .03); m_ = (x + rng.normal(0, .012), F + byp - .5 * L * math.cos(a), bzp - .01 + math.sin(a) * L * .55); t = (x + rng.normal(0, .016), F + byp - L * math.cos(a), bzp - .02 + math.sin(a) * L + rng.normal(0, .008)); i = len(V)
    for q, w in ((b, .0022), (m_, .0024), (t, .0008)): V += [P(q[0], q[1], q[2] - w), P(q[0], q[1], q[2] + w)]
    Fc += [(i, i + 1, i + 3, i + 2), (i + 2, i + 3, i + 5, i + 4)]
me = bpy.data.meshes.new("str"); me.from_pydata(V, [], Fc); me.uv_layers.new(name="UVMap"); o = bpy.data.objects.new("str", me); bpy.context.collection.objects.link(o); paint(o, lambda p: np.array(C("b39c63")) * (.55 + .7 * ((np.sin(np.floor(np.arange(len(p)) / 6) * 78.2) * 43758.5) % 1))[:, None], fl2); br.append(o)
for y in (.0, -.055, -.11): r = .020 + abs(y) * .55; br.append(tint(tube("tie", [(WX + .055 + (.020 + .02 * abs(y)) * math.cos(t), F + byp + y, bzp + y * .1 + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)], .0032, flat, 6, True, res=2), C("d5297c" if y else "7c1a4a")))
ix("broom", *br); pivot(bpy.data.objects["broom"], WX + .055, F + byp - .33, bzp)
cr = [X.flakes("crumbs", (-3.48, F, 4.47), .24, 26, .0040, [C("b99a6a"), C("8f7a5a"), C("d5c7a5"), C("7f7360"), C("e6dcc6")], flat, 12, lift=.10), X.flakes("crumbs", (-3.40, F, 4.40), .34, 22, .0020, [C("b99a6a"), C("8f7a5a"), C("6f6a5c")], flat, 13)]; ix("crumbs", *cr)

# ---------------------------------------------------------------- the island
ix0, ix1, iz0, iz1, ity = -3.47, -2.70, 2.0, 4.0, .915
t = box("top", ix1 - ix0, .045, iz1 - iz0, ((ix0 + ix1) / 2, F + ity - .045, (iz0 + iz1) / 2), top, bevel=.005, seg=2); me = t.data; uv = me.uv_layers.active.data
for f in me.polygons:
    for li in f.loop_indices: c = me.vertices[me.loops[li].vertex_index].co; uv[li].uv = (.5 + c.x / (ix1 - ix0) * .998, .5 + c.y / (iz1 - iz0) * .998)
olive = C("3c3a32")
for x, sx in ((ix0 + .012, 1), (ix1 - .012, -1)):
    for z, sz in ((iz0 + .012, 1), (iz1 - .012, -1)):
        bx(x, x + sx * .058, 0, ity - .045, z, z + sz * .005, flat, olive, .001); bx(x, x + sx * .005, 0, ity - .045, z, z + sz * .058, flat, olive, .001)
        for k in range(9): y = .06 + k * .088; cyl("hole", .0065, .0012, (x + sx * .036, F + y, z - sz * .0006), flat, n=8, rx=90 * sz if sz < 0 else 90, bevel=0); tint(bpy.context.scene.objects[-1], DARK); cyl("hole", .0065, .0012, (x - sx * .0006, F + y, z + sz * .036), flat, n=8, rz=90, bevel=0); tint(bpy.context.scene.objects[-1], DARK)
for x in (ix0 + .012, ix1 - .017): bx(x, x + .005, ity - .10, ity - .045, iz0 + .02, iz1 - .02, flat, olive, .001)
for x in (ix0 + .012, ix1 - .292): bx(x - .001, x + .006, .165, .205, iz0 + .02, iz1 - .02, flat, olive, .001)
for z in (iz0 + .012, iz1 - .017): bx(ix0 + .02, ix1 - .02, ity - .10, ity - .045, z, z + .005, flat, olive, .001); bx(ix0 + .02, ix1 - .02, .165, .205, z, z + .005, flat, olive, .001)
bx(ix0 + .03, ix1 - .285, .205, .225, iz0 + .03, iz1 - .03, flat, C("2a2320"), .002); bx(ix0 + .03, ix1 - .03, .545, .56, iz0 + .03, iz1 - .03, flat, C("2a2320"), .002)
def basket(x0, x1, y0, y1, z0, z1, open_=True, slot="+x"):
    t = .012; bx(x0, x1, y0, y0 + t, z0, z1, wick, None, .003); os_ = [bx(x1 - t, x1, y0, y1, z0, z1, wick, None, .005, 2), bx(x0, x0 + t, y0, y1, z0, z1, wick, None, .005, 2), bx(x0, x1, y0, y1, z0, z0 + t, wick, None, .005, 2), bx(x0, x1, y0, y1, z1 - t, z1, wick, None, .005, 2)]
    if slot == "+x": m_ = (z0 + z1) / 2; bx(x1 - .002, x1 + .0015, y1 - .055, y1 - .030, m_ - .045, m_ + .045, flat, DARK, .001)
    if slot == "-z": m_ = (x0 + x1) / 2; bx(m_ - .045, m_ + .045, y1 - .055, y1 - .030, z0 + .002, z0 - .0015, flat, DARK, .001)
for k in range(4): z = iz0 + .56 + k * .345; basket(ix1 - .43, ix1 - .022, .562, .838, z, z + .325)
basket(ix0 + .07, ix1 - .09, .562, .820, iz0 - .085, iz0 + .33, slot="-z")
for i, (x, c, h) in enumerate(((ix0 + .20, "7a1f1a", .22), (ix0 + .30, "d8cfb8", .24), (ix0 + .43, "8a5a1c", .21), (ix0 + .55, "3c5a34", .23))): bottle((x, .575, iz0 - .01), .036, h, C(c), cap=C("b3261e"), neck=.28)
for k, (x, z, r, h, c) in enumerate(((-3.30, 2.5, .11, .15, "8a8f92"), (-3.14, 2.86, .13, .11, "c8c2b4"), (-3.30, 3.3, .10, .20, "3a5f7a"), (-3.15, 3.62, .12, .14, "9a4a34"))): lt("low", [(0, 0), (r * .8, 0), (r, h * .3), (r, h), (r * .92, h), (r * .9, h * .3), (0, .02)], (x, .226, z), gloss, C(c), 28)
# --- on it, south to north
T = ity
# the steel water filter
flx, flz = -2.860, 2.93
lt("f1", [(r_ * 1.13, h_ * .955) for r_, h_ in [(0, .012), (.118, .012), (.120, 0), (.126, .002), (.131, .012), (.131, .345), (.136, .350), (.138, .358), (.136, .366), (.131, .370), (.131, .705), (.135, .709), (.135, .716), (0, .717)]], (flx, T, flz), steel, None, 64); lt("f2", [(r_ * 1.13, h_ * .955) for r_, h_ in [(.138, .706), (.1395, .712), (.1395, .732), (.136, .738), (.10, .748), (.05, .754), (0, .755)]], (flx, T, flz), steel, None, 64); lt("f3", [(r_, h_ - .034) for r_, h_ in [(.022, .752), (.014, .760), (.013, .772), (.030, .782), (.032, .792), (.024, .800), (0, .802)]], (flx, T, flz), gloss, BLACK, 28)
tube("sp1", [(flx + .125, F + T + .055, flz), (flx + .165, F + T + .055, flz), (flx + .182, F + T + .046, flz), (flx + .186, F + T + .020, flz)], .0095, chrome, 10); cyl("sp2", .017, .010, (flx + .146, F + T + .055, flz), chrome, n=20, rz=90)
ix("filter_tap", tube("ft", [(flx + .168, F + T + .062, flz), (flx + .170, F + T + .090, flz), (flx + .190, F + T + .104, flz)], .0052, chrome, 8), ball("ftb", .010, (flx + .168, F + T + .064, flz), chrome, 2)); pivot(bpy.data.objects["filter_tap"], flx + .168, F + T + .064, flz)
ix("glass", lt("gl", [(0, .006), (.026, 0), (.029, .004), (.036, .125), (.0345, .1255), (.0275, .010), (0, .010)], (-2.84, T, 2.62), clear, C("dde8ea"), 28))
lt("caraf", [(0, .004), (.055, 0), (.066, .012), (.070, .06), (.058, .115), (.036, .150), (.035, .180), (.046, .215), (.044, .215), (.033, .18), (.034, .15), (.055, .115), (.066, .06), (0, .012)], (-3.15, T, 2.68), clear, C("d5e2e4"), 32); lt("carw", [(0, .010), (.063, .014), (.066, .06), (.058, .095), (0, .095)], (-3.15, T, 2.68), clear, C("9fc0c8"), 28)
# white enamel bowl, squash, tomatoes
wx, wz = -3.02, 2.33
wbowl = lt("wb", [(0, .006), (.110, 0), (.130, .008), (.152, .070), (.158, .112), (.162, .116), (.158, .119), (.151, .113), (.145, .070), (.122, .016), (0, .012)], (wx, T, wz), gloss, C("efeeea"), 52)
sq = ball("sq", .078, (wx + .02, F + T + .085, wz + .045), decor, 4, (1, .80, 1)); me = sq.data
for v in me.vertices: a = math.atan2(v.co.y, v.co.x); r = math.hypot(v.co.x, v.co.y); k = 1 - .085 * abs(math.cos(a * 5)) ** 3 * min(1, r / .03); v.co.x *= k; v.co.y *= k; v.co.z *= 1 - .30 * math.exp(-(r / .022) ** 2)
uv = me.uv_layers.active.data
for f in me.polygons:
    A_ = [math.atan2(me.vertices[me.loops[li].vertex_index].co.y, me.vertices[me.loops[li].vertex_index].co.x) / (2 * math.pi) for li in f.loop_indices]
    for li, a in zip(f.loop_indices, A_): a = a + 1 if a < -.25 and max(A_) > .25 else a; uv[li].uv = ((1 + abs(((a + .5) * 2) % 2 - 1) * .92 + .04) / 4, (3 + .5 + me.vertices[me.loops[li].vertex_index].co.z * 5) / 4)
tint(tube("stem", [(wx + .02, F + T + .125, wz + .045), (wx + .024, F + T + .150, wz + .048), (wx + .036, F + T + .165, wz + .052)], .008, flat, 8), C("8a7a4a")); rot(sq, (1, 0, .4), 12)
for dx, dz, dy, s, c in ((-.07, -.03, .055, .038, "b8281c"), (.005, -.075, .058, .036, "c23a20"), (.08, -.045, .062, .032, "c8501f"), (-.085, .045, .055, .034, "b8281c"), (-.035, -.095, .080, .024, "d8a02a"), (-.03, -.035, .085, .030, "a8201c")): tint(ball("tom", s, (wx + dx, F + T + dy, wz + dz), gloss, 3, (1, .88, 1)), C(c), gloss)
# tins: yellow squash, garlic
def tray(x, z, w, d, h, c, ry, m=steel): o = box("tray", w, .004, d, (x, F + T + .001, z), m, ry=ry, bevel=.001); [box("ts", *((w, h, .004) if a else (.004, h, d)), (x + (0 if a else s * w / 2 * math.cos(math.radians(ry))) + (s * d / 2 * math.sin(math.radians(ry)) if a else 0), F + T + .002, z + (s * d / 2 * math.cos(math.radians(ry)) if a else -s * w / 2 * math.sin(math.radians(ry)))), m, ry=ry, bevel=.0015) for a in (0, 1) for s in (-1, 1)]
tray(-3.33, 2.17, .19, .24, .045, None, 12); scatter((-3.33, T + .008, 2.17), .085, 34, .021, [C("e0b13a"), C("ecc75a"), C("d79a2c"), C("e8d28a")], 21, gloss, (1.2, .6, .9), 3, .02, .16); gx, gz_ = -3.09, 2.095; tray(gx, gz_, .15, .165, .035, None, 0)
for dx, dz in ((-.036, -.042), (.033, -.030), (-.034, .028), (.036, .038), (.0, .0)):
    o = ball("gar", .027, (gx + dx, F + T + .028, gz_ + dz), gloss, 3, (1, .84, 1), 37 * dx * 900)
    for v in o.data.vertices: a = math.atan2(v.co.y, v.co.x); r = math.hypot(v.co.x, v.co.y); u = v.co.z / .0227; k = 1 - .085 * (.5 + .5 * math.cos(a * 6 + 1)) ** 4 * (1 - max(0, u) ** 4); k *= 1 - .28 * step(.45, 1, u); v.co.x *= k; v.co.y *= k; v.co.z += .017 * math.exp(-(r / .0085) ** 2) if u > 0 else .003 * math.exp(-(r / .010) ** 2)
    paint(o, lambda p, o=o: mix(np.array(C("e9dfd0")), np.array(C("b99a86")), (.35 * step(F + T + .040, F + T + .062, p[:, 1]))[:, None]), gloss); q = C("8f7f62")
# honey, its white lid, the dipper
hx_, hz_ = -2.80, 2.50; ix("honey", lt("hj", [(0, 0), (.036, 0), (.039, .006), (.039, .075), (.034, .088), (.031, .092), (.031, .100), (.028, .100), (.028, .090), (0, .088)], (hx_, T, hz_), gloss, C("8a3a06"), 30), cell(lt("hl", [(.0396, .018), (.0396, .062)], (hx_, T, hz_), decor, None, 30), 10, rep=(3, 1)))
ix("honey_lid", lt("hc", [(.030, 0), (.0345, .001), (.035, .004), (.035, .018), (.032, .021), (0, .022)], (hx_, T + .092, hz_), gloss, C("ece9e0"), 28))
ix("dipper", tint(lt("dh", [(0, 0), (.008, .002), (.013, .008), (.009, .012), (.014, .016), (.009, .020), (.014, .024), (.009, .028), (.013, .032), (.006, .040), (.0042, .05), (.0042, .15), (.006, .158), (0, .162)], (0, 0, 0), gloss, None, 16), C("b98a52"), gloss)); dp = bpy.data.objects["dipper"]; dp.matrix_world = Matrix.Translation(P(-2.79, F + T + .012, 2.36)) @ Matrix.Rotation(math.radians(78), 4, "Y") @ Matrix.Rotation(.4, 4, "X")
# chopping board, knife, vegetables
cbx, cbz = -3.24, 3.30; bdx = ix("board", box("cb", .27, .022, .38, (cbx, F + T, cbz), butch, ry=4, bevel=.008, seg=3)); bt = T + .022
kh = tint(box("kh", .118, .024, .017, (0, 0, 0), gloss, bevel=.006, seg=2, base=False), C("2a1c16"), gloss); kb = box("kbo", .012, .026, .018, (.062, 0, 0), chrome, bevel=.002, base=False)
bm = bmesh.new(); pr = [(.064, .012), (.066, -.028), (.120, -.031), (.180, -.024), (.222, -.008), (.246, .012), (.160, .014)]; va = [bm.verts.new((x, -.0011, y)) for x, y in pr]; vb = [bm.verts.new((x, .0011, y)) for x, y in pr]; bm.faces.new(va); bm.faces.new(vb[::-1]); [bm.faces.new((va[i], vb[i], vb[(i + 1) % 7], va[(i + 1) % 7])) for i in range(7)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); uvbox(bm)
kn = ix("knife", kh, kb, from_bm("blade", bm, chrome, smooth=False)); kn.data.transform(Matrix.Translation(kn.matrix_world.translation)); kn.matrix_world = Matrix.Translation(P(cbx - .135, F + bt + .0095, cbz + .140)) @ Matrix.Rotation(math.radians(2), 4, "Z") @ Matrix.Rotation(math.radians(88), 4, "X")
def carrot(x, z, L, ry, c="d2691e"): o = lt("car", [(0, 0), (.008, .002), (.015, .012), (.018, .03), (.0145, L * .5), (.007, L * .9), (0, L)], (x, bt + .017, z), gloss, C(c), 16); o.matrix_world = Matrix.Translation(P(x, F + bt + .017, z)) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "Y"); return o
vw = [carrot(cbx - .055, cbz + .020, .17, 84), carrot(cbx - .012, cbz + .005, .15, 97), tint(ball("on", .036, (cbx - .040, F + bt + .030, cbz + .070), gloss, 3, (1, .88, 1)), C("8a3550"), gloss), tint(ball("zz", .024, (cbx + .052, F + bt + .024, cbz - .055), gloss, 3, (1, 1, 3.0), 8), C("3f6a2a"), gloss)]; ix("veg", *vw)
vc = []
for k in range(24): o = cyl("sl", .016 * rng.uniform(.7, 1.1), .005, (cbx - .035 + rng.normal(0, .026), F + bt + .001 + .006 * (k % 3), cbz - .085 + rng.normal(0, .030)), gloss, n=10, bevel=0, rx=rng.uniform(-18, 18)); vc.append(tint(o, C(("d2691e", "e07a2a")[k % 2]), gloss))
for k in range(20): o = cyl("sl", .021 * rng.uniform(.8, 1.05), .005, (cbx + .045 + rng.normal(0, .022), F + bt + .001 + .006 * (k % 3), cbz - .045 + rng.normal(0, .034)), gloss, n=10, bevel=0, rx=rng.uniform(-18, 18)); vc.append(paint(o, lambda p, c=o.matrix_world.translation.copy(): np.where((np.hypot(p[:, 0] - c.x, p[:, 2] + c.y) > .017)[:, None], np.array(C("3f6a2a")), np.array(C("cdd59a"))), gloss))
vc += scatter((cbx - .040, bt, cbz + .060), .032, 18, .009, [C("b76a86"), C("e6cfd6"), C("8a3550")], 33, gloss, (1.3, .7, 1), 1); ix("veg_cut", *vc)
# a dinner bowl that appears when something has been cooked
mx, bz2 = -3.355, (3.015, 2.555)
for k, c in enumerate(("d9d2c2", "7c93a0")):
    ix("bowl_" + "ab"[k], lt("mb", [(0, .004), (.045, 0), (.052, .006), (.078, .050), (.084, .062), (.081, .064), (.074, .052), (.048, .012), (0, .010)], (mx, T, bz2[k]), gloss, C(c), 44))
    # spoon: +x runs to its bowl, the pivot is where the fingers hold it
    bw = ball("sb", .020, (.128, .001, 0), chrome, 3, (1.35, .34, .92)); [setattr(v.co, "z", v.co.z if v.co.z < 0 else -v.co.z * .62) for v in bw.data.vertices]
    so = ix("spoon_" + "ab"[k], tube("sh", [(-.060, .003, 0), (-.020, .006, 0), (.050, .001, 0), (.104, -.001, 0)], .0033, chrome, 8, res=8), bw); so.data.transform(Matrix.Translation(so.matrix_world.translation)); so.matrix_world = Matrix.Translation(P(mx - .072, F + T + .090, bz2[k] + (.030, -.030)[k])) @ Matrix.Rotation(math.radians((14, -14)[k]), 4, "Z") @ Matrix.Rotation(math.radians(33), 4, "Y")
portion("food_stew", qx, py - .022, qz, C("b04a14"), (("cube", 11, .021, ("e58a22", "d97a1c", "efa23a")), ("lump", 5, .017, ("8a3a1c", "7a2f18")), ("leaf", 7, .013, ("4f7a30", "6a9440")), ("ball", 6, .009, ("c22a18", "d8d0b0"))), 1)
portion("food_eggs", mx, T, bz2[0], C("d9a52a"), (("lump", 15, .027, ("f2cf5a", "f0c040", "f6dc86")), ("cube", 8, .018, ("c23420", "d2482a", "a82a18")), ("leaf", 8, .010, ("4c7a34", "6fa04a")), ("ball", 5, .008, ("efe4c8",))), 2)
portion("food_surprise", mx, T, bz2[1], C("6b7034"), (("leaf", 12, .026, ("4a6a2c", "38561f", "6f8a3c")), ("cube", 5, .018, ("a8a04c", "c9bd74")), ("ball", 9, .012, ("5a2436", "7a3348", "c9b48a")), ("lump", 4, .018, ("9a6a3a",))), 3)
# bottles, copper cup, little three-legged mortar, avocados, parcels, a bag of granola
bottle((-3.02, T, 3.44), .036, .20, C("5a1208"), neck=.22, cap=C("b8381c"), label=15, lab=(.10, .72)); bottle((-3.40, T, 3.56), .026, .165, C("b8742a"), neck=.30, cap=C("d8b02a"), label=10, lab=(.2, .55)); lt("cop", [(0, 0), (.036, 0), (.040, .006), (.043, .088), (.040, .088), (.037, .010), (0, .010)], (-3.375, T, 2.365), mat("copper", (.62, .26, .13), .32, 1.), None, 28)
lt("mort", [(0, .030), (.026, .026), (.042, .040), (.047, .068), (.043, .068), (.036, .046), (0, .040)], (-2.93, T, 3.27), gloss, C("e8e0d0"), 28); [tint(ball("leg", .011, (-2.93 + .026 * math.cos(a), F + T + .016, 3.27 + .026 * math.sin(a)), gloss, 2, (1, 1.5, 1)), C("e8e0d0"), gloss) for a in (0, 2.1, 4.2)]; lt("wcap", [(0, 0), (.030, 0), (.031, .003), (.031, .014), (0, .016)], (-2.80, T, 3.42), gloss, C("ece9e0"), 24)
for x, z, r in ((-2.95, 3.60, 20), (-2.86, 3.66, 70)): o = ball("avo", .036, (x, F + T + .031, z), gloss, 3, (1.32, .86, .92), r); paint(o, lambda p: np.array(C("2a331a")) * (.7 + .6 * ((np.sin(p[:, 0] * 911 + p[:, 2] * 733) * 43758.5) % 1))[:, None], gloss)
def parcel(u, v): a = u * 2 * math.pi; t_ = v; r = .047 * (math.sin(math.pi * min(1, .10 + t_ * .92)) ** .55) * (1 + .10 * math.sin(a * 4 + v * 17)) + .006 * math.sin(a * 7) * (1 if .1 < v < .9 else 3); return -3.20 + .06 * v + math.cos(a) * r * 1.15, F + T + .036 + math.sin(a) * r * .72, 3.50 + .30 * v
sheet(parcel, 34, 24, cloth, 2, rep=(1.7, 1.5))
for x, z, r, i in ((-3.355, 3.735, 24, 14), (-3.27, 3.90, 12, 14)): cell(box("bar", .075, .011, .165, (x, F + T + (.0 if r > 20 else .0), z), decor, ry=r, bevel=.003), i, True)
# walnuts in a turned bowl: every nut a real shell with its seam and wrinkles, piled until none sits in another
def walnuts(at, n=27, r=.0185, seed=17):
    from scipy.spatial import cKDTree
    q = np.random.default_rng(seed); X = np.stack([q.uniform(-.06, .06, n), .03 + .10 * q.random(n), q.uniform(-.06, .06, n)], 1); bowl = lambda p: .010 + 4.2 * (p[:, 0] ** 2 + p[:, 2] ** 2)      # the inside of the bowl
    for k in range(900):
        X[:, 1] -= .0009 * (1 - k / 1100); X[:, 0] *= .9994; X[:, 2] *= .9994
        for a, b in cKDTree(X).query_pairs(2 * r): d = X[b] - X[a]; l = np.linalg.norm(d) + 1e-9; X[a] -= d / l * (2 * r - l) * .5; X[b] += d / l * (2 * r - l) * .5
        rr_ = np.hypot(X[:, 0], X[:, 2]); X[:, [0, 2]] *= np.minimum(1, .082 / np.maximum(rr_, 1e-6))[:, None]; low = bowl(X) + r * .98; X[:, 1] = np.maximum(X[:, 1], low)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); V = np.array([v.co for v in bm.verts]); Fc = [[v.index for v in f.verts] for f in bm.faces]; bm.free(); out = []; top = X[:, 1].max()
    for k in range(n):
        g = np.random.default_rng(seed + k); d = g.normal(0, 1, (16, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; f = np.sin(V @ d.T * g.uniform(5, 13, 16) + g.uniform(0, 6.3, 16)).sum(1) / 4; rid = 1 - np.abs(np.clip(f, -1, 1)); rid = rid ** 2; seam = np.exp(-(V[:, 0] / .07) ** 2); groove = np.exp(-((np.abs(V[:, 0]) - .13) / .05) ** 2)
        R = 1 - .085 * rid + .055 * seam - .035 * groove + .10 * np.exp(-((1 - V[:, 1]) / .05)); p = V * R[:, None] * np.array([.95, 1.10, .95]) * r * g.uniform(.94, 1.05); A_, B_, C_ = g.uniform(0, 6.3, 3); c, s_ = np.cos, np.sin; M = np.array([[c(A_), 0, s_(A_)], [0, 1, 0], [-s_(A_), 0, c(A_)]]) @ np.array([[1, 0, 0], [0, c(B_), -s_(B_)], [0, s_(B_), c(B_)]]) @ np.array([[c(C_), -s_(C_), 0], [s_(C_), c(C_), 0], [0, 0, 1]]); w = p @ M.T + X[k]
        me = bpy.data.meshes.new("walnut"); me.from_pydata(np.stack([w[:, 0], -w[:, 2], w[:, 1]], 1).tolist(), [], Fc); me.update(); me.shade_smooth(); o = bpy.data.objects.new("walnut", me); bpy.context.collection.objects.link(o); o.matrix_world = Matrix.Translation(P(at[0], F + at[1], at[2])); me.uv_layers.new(name="UVMap")
        near = np.zeros(len(w))
        for j in range(n):
            if j != k: near = np.maximum(near, np.exp(-np.maximum(np.linalg.norm(w - X[j], axis=1) - r, 0) / .0045))      # dark where another nut is close
        base = np.array(C(("c69a66", "b98956", "d2aa78", "ad7c4a")[k % 4])); col = base * (1 - .58 * rid - .25 * groove + .10 * seam)[:, None] * (1 - .62 * near)[:, None] * (.55 + .45 * np.clip((w[:, 1] - bowl(w)) / .045, 0, 1))[:, None]; col = np.clip(col, 0, 1); col = np.where(col <= .0031308, 12.92 * col, 1.055 * col ** (1 / 2.4) - .055)
        li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li); me.color_attributes.new("Col", "BYTE_COLOR", "CORNER").data.foreach_set("color_srgb", np.concatenate([col[li], np.ones((len(li), 1))], 1).astype(np.float32).ravel()); setm(o, flat); mod(o, "DECIMATE", ratio=.30); out.append(o)
    return out
walnuts((-2.86, T, 3.83))
o = lathe("nutbowl", [(0, .0), (.052, 0), (.058, .003), (.085, .020), (.108, .044), (.116, .058), (.1145, .0615), (.111, .060), (.102, .042), (.080, .022), (.050, .011), (0, .009)], (-2.86, F + T, 3.83), butch, 48)
o = cell(box("tq", .16, .012, .22, (-3.05, F + T, 3.86), decor, ry=-24, bevel=.004, seg=3), 8, True)
# black ridged grill tray at the north end
bx(-2.93, -2.73, T, T + .010, 2.03, 2.21, iron, None, .004, 2); [bx(-2.925 + .024 * k, -2.916 + .024 * k, T + .009, T + .018, 2.04, 2.20, iron, None, .002) for k in range(8)]; [bx(*q, iron, None, .004, 2) for q in ((-2.94, -2.93, T, T + .024, 2.02, 2.22), (-2.73, -2.72, T, T + .024, 2.02, 2.22), (-2.94, -2.72, T, T + .024, 2.02, 2.03), (-2.94, -2.72, T, T + .024, 2.21, 2.22))]

# ---------------------------------------------------------------- floor by the island: stool and the big water bottles
def carboy(x, z, c, ry=0):
    R = .134; pr = [(0, .012), (.085, .010), (.120, 0), (.131, .012), (.134, .03)]; y = .05
    for k in range(4): pr += [(R, y), (R, y + .052), (R - .008, y + .060), (R - .008, y + .070)]; y += .078
    pr += [(R, y), (R, y + .015), (R - .012, y + .055), (.095, y + .088), (.050, y + .106), (.030, y + .114), (.0285, y + .150), (.031, y + .152)]; lt("bottle", pr, (x, 0, z), blue, C(c), 32); lt("bcap", [(.0325, y + .138), (.0335, y + .166), (.030, y + .170), (0, y + .171)], (x, 0, z), gloss, C("e7e9ec"), 20)
for x, z, c in ((-2.815, 3.785, "2f86c8"), (-2.818, 3.502, "2f8fd2"), (-2.815, 2.505, "2438a8"), (-2.820, 2.222, "6fb4d6"), (-3.335, 1.795, "8fb0b8")): carboy(x, z, c)
stx, stz = -2.865, 1.725; lt("seat", [(0, .600), (.15, .600), (.166, .608), (.172, .622), (.170, .636), (.155, .648), (.08, .653), (0, .652)], (stx, 0, stz), mat("vinyl", (.012, .012, .016), .38), None, 48)
for k in range(4): a = math.pi / 4 + k * math.pi / 2; c, s = math.cos(a), math.sin(a); tint(tube("sl", [(stx + c * .115, F + .602, stz + s * .115), (stx + c * .175, F + .003, stz + s * .175)], .0095, flat, 8, res=1), BLACK)
for y, r in ((.20, .158), (.42, .137)): q = [(stx + r * math.cos(math.pi / 4 + k * math.pi / 2), F + y, stz + r * math.sin(math.pi / 4 + k * math.pi / 2)) for k in range(4)]; [tint(tube("rg", [q[k], q[(k + 1) % 4]], .0068, flat, 6, res=1), BLACK) for k in range(4)]

# ---------------------------------------------------------------- woven pendant over the island
pnx, pnz, pny = -2.98, 2.55, 2.02
for pr in ([(.200, .30), (.215, .27), (.212, .17), (.195, .135), (.135, .125)], [(.135, .128), (.142, .10), (.132, .035), (.110, .0), (.105, .004), (.126, .04), (.135, .10)]): o = lt("pend", pr, (pnx, pny, pnz), wick, None, 44); me = o.data; [setattr(d, "uv", (d.uv[0] * .75, d.uv[1] * .12)) for d in me.uv_layers.active.data]
lt("pt", [(.200, .30), (.12, .335), (.03, .35), (0, .35)], (pnx, pny, pnz), wick, None, 44); tint(tube("pc", [(pnx, F + pny + .35, pnz), (pnx, 2.95, pnz)], .004, flat, 6, res=1), BLACK)

# ---------------------------------------------------------------- fridge
fz0, fz1, fx1 = .13, .87, WX + .66; fh = 1.70; WF = C("e4e2dd")
bx(WX + .02, fx1, .03, fh, fz0, fz1, gloss, WF, .008, 2); bx(WX + .05, fx1 - .02, 0, .03, fz0 + .03, fz1 - .03, flat, DARK, 0); bx(fx1 - .002, fx1 + .010, .06, fh - .01, fz0 + .012, fz1 - .012, flat, C("77756f"), 0)
bx(fx1 + .010, fx1 + .070, 1.165, fh, fz0, fz1, gloss, WF, .014, 3); hnd = lambda y0, y1: [bx(fx1 + .070, fx1 + .100, y0, y1, fz1 - .075, fz1 - .045, gloss, WF, .008, 2)]; hnd(1.19, 1.42)
def note(y, z, w, h, i, r=0, x=fx1 + .0712): o = picture("note", w, h, decor, (x, F + y, z), 90); rot(o, (1, 0, 0), r); return cell(o, i)
mag = lambda y, z, c, x=fx1 + .074: tint(ball("mag", .010, (x, F + y, z), gloss, 2, (.45, 1, 1)), C(c), gloss)
dr = [bx(fx1 + .010, fx1 + .070, .075, 1.155, fz0, fz1, gloss, WF, .014, 3)] + hnd(.88, 1.13) + [note(.80, .47, .28, .215, 4, 3), note(.56, .57, .11, .16, 15, -4), mag(.935, .42, "e0a92c"), mag(.93, .57, "d2415c")]
fd = ix("fridge_door", *dr); pivot(fd, fx1 + .010, F + .075, fz0)
for a in ((1.53, .70, .13, .17, 6, 3), (1.56, .50, .15, .11, 7, -4), (1.34, .52, .17, .13, 5, 5), (1.52, .30, .13, .16, 7, 2), (1.33, .29, .11, .15, 6, -3)): note(*a); mag(a[0] + a[3] / 2 - .01, a[1], ("d24a78", "3a9a5a", "e0a92c", "3a78c8", "d2622e")[int(a[1] * 100) % 5])
for y, x, i, r in ((1.30, WX + .33, 6, 4), (1.08, WX + .35, 7, -3), (1.22, WX + .18, 12, 2)): o = picture("sn", .10, .13, decor, (x, F + y, fz1 + .0012), 0); rot(o, (0, 0, 1), r); cell(o, i)
# inside, seen only when the door is open
bx(fx1 + .0098, fx1 + .0110, .10, 1.13, fz0 + .035, fz1 - .035, gloss, C("f2f1ec"), 0)
for k, y in enumerate((.14, .46, .76)): bx(fx1 + .008, fx1 + .050, y - .008, y, fz0 + .05, fz1 - .05, gloss, C("cfdadd"), .002); [bottle((fx1 + .032, y, fz0 + .10 + j * .085 + .01 * k), .017 + .002 * ((j + k) % 3), .13 + .03 * ((j * 3 + k) % 4), C(("c8342a", "e9e2cf", "4a7a34", "d8a02a", "7a3a1c", "e8e4da", "b85a2a")[(j * 2 + k * 3) % 7]), cap=C(("d8d4c8", "2f5a3a", "b3261e")[(j + k) % 3]), n=12) for j in range(7)]
# dried desert flowers on top
lt("vase", [(0, 0), (.05, 0), (.066, .03), (.060, .09), (.036, .12), (.040, .135), (.034, .135), (0, .02)], (WX + .33, fh, .42), gloss, C("7b5a48"), 28); V, Fc, K = [], [], []
for k in range(46):
    a, el, L = rng.random() * 6.28, rng.uniform(.5, 1.45), rng.uniform(.16, .30); d = np.array([math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)]); b0 = np.array([WX + .33, F + fh + .12, .42]); tip = b0 + d * L; i = len(V); w = np.array([-d[2], 0, d[0]]); w /= np.linalg.norm(w) + 1e-6; V += [P(*(b0 - w * .001)), P(*(b0 + w * .001)), P(*(tip + w * .001)), P(*(tip - w * .001))]; Fc.append((i, i + 1, i + 2, i + 3)); K += [C("7a6a45")] * 4; col = C(("b9a47a", "8f8a62", "a8653a", "d3c3a0", "c98a3a")[k % 5])
    for j in range(9): n = rng.normal(0, 1, 3); n /= np.linalg.norm(n); s = np.cross(n, rng.normal(0, 1, 3)); s /= np.linalg.norm(s); q = tip + n * .004; i = len(V); r = rng.uniform(.010, .022); V += [P(*q), P(*(q + n * r * .6 + s * .0045)), P(*(q + n * r)), P(*(q + n * r * .6 - s * .0045))]; Fc.append((i, i + 1, i + 2, i + 3)); K += [col] * 4
me = bpy.data.meshes.new("dry"); me.from_pydata(V, [], Fc); me.uv_layers.new(name="UVMap"); o = bpy.data.objects.new("dry", me); bpy.context.collection.objects.link(o); K = np.array(K); paint(o, lambda p: K, fl2); o = cell(box("tbx", .22, .11, .30, (WX + .36, F + fh, .70), decor, ry=4, bevel=.004), 15, True)

qs = np.random.default_rng(32)
for x0, x1, z0, z1, y, n, cs in ((bx0 + .03, bx1 - .03, bz, SZ - .12, cty, 26, ("6b4423", "d9b98a", "a87a45")), (ix0 + .06, ix1 - .06, iz0 + .10, iz1 - .10, ity, 60, ("caa77a", "8d6a44", "e0d3b8", "5f7a3a"))):      # none on the white counter: there they read as dots
    c0 = [(qs.uniform(x0, x1), qs.uniform(z0, z1)) for _ in range(4)]
    for _ in range(n): x, z = c0[qs.integers(4)] + qs.normal(0, .075, 2); r = qs.uniform(.0008, .0026); tint(ball("crumb", r, (x, F + y + r * .5, z), flat, 1, (1.2, .65, .9), qs.uniform(0, 180)), C(cs[qs.integers(len(cs))])) if x0 < x < x1 and z0 < z < z1 else None
if __name__ == "__main__":
    for o in bpy.context.scene.objects:                                                    # the vertex-coloured things need no UVs
        if o.type == "MESH" and o.data.materials and all(m.name in ("flat", "gloss", "straw", "bottle", "clear_noshadow", "chrome", "iron", "galv", "bulb", "vinyl", "copper") for m in o.data.materials):
            while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    from contact import contact
    contact([("island", F + ity, ix0, ix1, iz0, iz1), ("block", F + cty, bx0 - .015, bx1 + .006, bz - .032, SZ), ("counter", F + cy, WX + .024, cf + .035, cz0, cz1), ("board", F + bt, cbx - .16, cbx + .16, cbz - .21, cbz + .21)], window=(.15, 1))
    finish(quality=68)
