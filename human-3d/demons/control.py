"""Control: a lacquered face built like a violin and strung like a puppet, working its own strings. The jaw is the tailpiece, held shut by tension."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import *
DRAFT = os.environ.get('DRAFT'); H = float(os.environ.get('VOX', .0026))
PROF = spline([  # y, half width, front z, back z : waisted like a violin
    (-.215, .016, .050, .000), (-.203, .043, .086, -.025), (-.165, .064, .108, -.055), (-.120, .078, .103, -.080), (-.075, .080, .097, -.100), (-.035, .076, .098, -.112), (.005, .084, .104, -.122), (.050, .101, .108, -.130), (.095, .114, .108, -.132), (.135, .112, .096, -.122), (.170, .092, .070, -.100), (.195, .058, .034, -.066), (.207, .020, -.005, -.030)], 200)
def prof(y): return [np.interp(y, PROF[:, 0], PROF[:, i]).astype(F4) for i in (1, 2, 3)]
def shell(p, grow=0.):
    w, f, b = prof(p[1]); e = np.maximum(p[1] - .206, -.213 - p[1]); m, h = (f + b) / 2, (f - b) / 2; q = (np.abs(p[0]) / w) ** 2.3 + (np.abs(p[2] - m) / h) ** 2.3; return np.maximum((np.maximum(q, 1e-9) ** (1 / 2.3) - 1) * np.minimum(w, h) * .92, e) - grow
def zf(x, y):
    """Front surface depth."""
    w, f, b = prof(np.asarray(y, float)); return (f + b) / 2 + (f - b) / 2 * np.maximum(1 - (np.abs(x) / w) ** 2.3, 0) ** (1 / 2.3)
MY, JW_, HY, HZ = -.092, .056, -.030, -.030      # lip line, half width of the jaw block, hinge
EYE = [(sx * .046, .020, .078) for sx in (1, -1)]; ER = .0285
def jawbox(p, g=0): x, y, z = p; return np.maximum(np.maximum(np.abs(x) - JW_ - g, y - MY - .55 * np.abs(x) ** 1.5 * 0 - g), np.maximum(-.012 - z - g, -y - .4))
def vol(lo, hi, h=H): return Vol(lo, hi, h)

def head():
    V = vol((-.15, -.24, -.16), (.15, .24, .17)); V.do(shell); t, e = V.tube, V.ell
    for y, a in ((.062, .0), ): pass
    t([(.018, .052, .112, .008), (.044, .058, .108, .012), (.078, .044, .082, .013), (.098, .016, .040, .010)], k=.03, sym=True)       # orbit shelf
    t([(.026, -.018, .100, .010), (.056, -.022, .092, .016), (.078, -.010, .060, .013), (.088, .012, .02, .008)], k=.03, sym=True)       # cheek, turned like a carved bout
    t([(0, .06, .110, .013), (0, .02, .118, .014), (0, -.02, .130, .015), (0, -.046, .140, .0145)], k=.022); e((0, -.050, .140), (.013, .010, .013), k=.010); e((.016, -.050, .122), (.010, .009, .013), k=.010, sym=True); e((.008, -.060, .133), (.0045, .006, .008), k=.003, op='sub', sym=True)
    e((.062, -.056, .097), (.017, .032, .014), k=.026, op='sub', sym=True); e((.050, .096, .118), (.034, .012, .016), k=.03, op='sub', sym=True)
    for c in EYE:
        V.local(lambda p: np.sqrt(p[0] ** 2 + (p[1] * 1.12) ** 2 + p[2] ** 2) - .042, (c[0], c[1], c[2] + .035), .045, k=.012, op='sub')
        V.local(lambda p: np.sqrt((np.sqrt(p[0] ** 2 + p[1] ** 2) - .0345) ** 2 + (p[2] - .012) ** 2) - .0042, c, .042, k=.004)          # turned ring
        V.ell(c, (ER * 1.16,) * 3, k=.0, op='sub')
    V.do(lambda p: jawbox(p, .0028), (0, -.19, .06), (.07, .11, .11), k=.002, op='sub'); V.do(lambda p: box([p[0], p[1] + .0925, p[2] - .035], (.045, .0155, .048), .006), (0, -.085, .035), (.06, .035, .06), k=.003, op='sub')
    zl = zf(np.linspace(-.054, .054, 9), MY + .004); t(np.c_[np.linspace(-.054, .054, 9), np.full(9, MY + .009) + .010 * (np.linspace(-1, 1, 9) ** 2) * -.6, zl - .001, .0072 * (1 - .35 * np.linspace(-1, 1, 9) ** 2)], k=.006)   # upper lip
    for y, k in ((.150, 1), (.137, .96)): x = np.linspace(-1, 1, 15) * .080 * k; V.tube(np.c_[x, y - .018 * (x / .08) ** 2, zf(x, y - .018 * (x / .08) ** 2) + .0005, np.full(15, .0026)], k=.002, op='sub', n=28)   # gouge lines on the brow
    V.do(lambda p: np.abs(p[1] - .118 + .25 * np.maximum(-p[2], 0)) - .0016, (0, .118, 0), (.15, .035, .16), k=.001, op='sub')                                                       # where the crown lifts off
    return V.mesh()
def cut(p): return p[1] - .118 + .25 * np.maximum(-p[2], 0)
def fingerboard(V):
    V.do(lambda p: box([p[0] / (1 - 1.5 * (p[1] - .04)), p[1], p[2]], (.0125, .001, .001), 0), None) if False else None
def cap():
    V = vol((-.17, .08, -.16), (.17, .37, .20)); t = V.tube
    t([(0, .150, .098, .016), (0, .195, .082, .0165), (0, .235, .070, .0155), (0, .268, .064, .014)], k=.03)            # pegbox
    a = np.linspace(-.6, 4.4 * np.pi, 60); r = .0365 * np.exp(-a * .098); c = np.array([0, .302, .078]); s = np.c_[0 * a, c[1] - r * np.cos(a), c[2] - r * np.sin(a) * 1.0, .0098 * np.exp(-a * .075)]
    for x in (-.013, -.0065, 0, .0065, .013): q = s.copy(); q[:, 0] = x * (1.0 + .28 * a / a.max()); q[:, 3] *= 1 - .12 * abs(x) / .013; t(q, k=.003, n=56)
    V.do(lambda p: capsule(p, (-.019, c[1], c[2]), (.019, c[1], c[2]), .0085, .0085), c, (.03, .012, .012), k=.004)
    V.do(lambda p: box([p[0], p[1] - .222, p[2] - .094], (.0085, .036, .014), .003), (0, .222, .094), (.01, .04, .016), k=.002, op='sub')              # slot the strings wind in
    for i, (y, sx) in enumerate(((.200, 1), (.215, -1), (.232, 1), (.247, -1))):
        z = .078 - .3 * (y - .2); t([(-sx * .022, y, z, .0052), (sx * .03, y, z, .0056), (sx * .062, y + .002, z, .0064)], k=.002, n=8); V.ell((sx * .080, y + .003, z), (.021, .0165, .0062), k=.006, R=rot(roll=0)); V.ell((sx * .103, y + .003, z), (.0042,) * 3, k=.003); V.ell((sx * .060, y + .002, z), (.0035, .0095, .0095), k=.002)
    return V.mesh()
def skullcap():
    V = vol((-.15, .08, -.16), (.15, .24, .15)); V.do(shell); V.do(lambda p: -(cut(p) - .0020), k=.002, op='and'); x = 0
    for i in range(-3, 4):      # combed ridges carved front to back
        y = np.linspace(.150, .20, 4); th = np.linspace(.35, 2.6, 16); X = i * .026; w = np.interp(.15, PROF[:, 0], PROF[:, 1]); f = np.sqrt(max(1 - (X / .118) ** 2, .05)); pts = np.c_[np.full(16, X), .092 + .118 * f * np.sin(th) * .985, -.010 + .118 * f * np.cos(th), np.full(16, .0030)]; V.tube(pts, k=.003, op='sub', n=28)
    return V.mesh()
def brow(sx):
    p = np.array([(.013, .047, .126, .0070), (.030, .063, .127, .0120), (.056, .080, .113, .0125), (.082, .080, .086, .0100), (.104, .060, .050, .0055), (.112, .046, .026, .0022)]) * [sx, 1, 1, 1]; V = vol(p[:, :3].min(0) - .02, p[:, :3].max(0) + .02, .0022); V.tube(p, k=.001, n=24)
    V.do(lambda q: capsule(q, p[2][:3] * [1, 1, 1] + [0, .000, .006], p[2][:3] + [0, 0, .020], .0062, .0062), p[2][:3] + [0, 0, .01], .02, k=.001) if False else None; return V.mesh()
def lid(c, up):
    V = vol(np.array(c) - .040, np.array(c) + .040, .0021); a0 = .34 if up else -.44; V.local(lambda p: np.maximum(np.abs(np.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2) - ER * 1.115) - .0017, np.maximum(((a0 - np.arctan2(p[1], p[2])) if up else (np.arctan2(p[1], p[2]) - a0)) * np.sqrt(p[1] ** 2 + p[2] ** 2), np.where(p[1] > 0, -p[2] - .026, -p[2] - .001) if up else -p[2] - .001)), c, .036, k=.0)
    a = np.linspace(-.93, .93, 15); r = ER * 1.125; V.tube(np.c_[c[0] + r * np.sin(a), c[1] + r * np.cos(a) * np.sin(a0), c[2] + r * np.cos(a) * np.cos(a0), np.full(15, .0024)], k=.002, n=24); return V.mesh()
def jaw():
    V = vol((-.075, -.25, -.03), (.075, -.07, .18)); V.do(shell); V.do(lambda p: -jawbox(p, 0) * -1, k=.003, op='and')
    x = np.linspace(-.052, .052, 9); u = x / .052; V.tube(np.c_[x, np.full(9, MY - .009) + .002 * u ** 2, zf(x, MY - .009) - .0005, .0078 * (1 - .35 * u ** 2)], k=.006); V.ell((0, -.170, .104), (.026, .022, .016), k=.018)
    V.do(lambda p: box([p[0], p[1] - MY + .004, p[2] - .035], (.041, .012, .046), .006), (0, MY, .035), (.05, .02, .055), k=.002, op='sub')
    V.do(lambda p: box([p[0] / (1 + 5.5 * (p[1] + .15)), p[1] + .148, p[2] - .121 + .25 * (p[1] + .148)], (.0170, .034, .0055), .003), (0, -.150, .121), (.036, .040, .018), k=.0015)        # tailpiece
    for s in (1, -1): V.do(lambda p: np.maximum(np.abs(np.abs(p[0]) - .040) - .0012, np.maximum(shell(p, .001), -shell(p, -.0024))), (0, -.15, .06), (.05, .07, .08), op='sub', k=.001) if s > 0 else None
    return V.mesh()
def teeth(up):
    V = vol((-.055, -.125, .02), (.055, -.07, .12), .0016)
    for i in range(8):
        x = (i - 3.5) * .0118; z = zf(x, MY) - .0175; w = .0052
        V.do(lambda p: box([p[0] - x, p[1] - (MY + (.0045 if up else -.0065)), p[2] - z], (w, .0085 if up else .0075, .0045), .0018), (x, MY, z), (.007, .02, .006), k=0)
    return V.mesh(keep=60, smooth=1)
def board():
    """Ebony fingerboard down the nose, nut and bridge."""
    V = vol((-.035, -.09, .05), (.035, .175, .185), .0018); p0, p1 = np.array([0, .150, .108]), np.array([0, -.030, .152]); d = p1 - p0; L = np.linalg.norm(d); d /= L; y = np.cross(d, (1, 0, 0)); R = np.c_[(1, 0, 0), y, d]
    V.do(lambda p: box((lambda q: [q[0] / (1 + 2.0 * q[2]), q[1] + 28 * q[0] ** 2 * 0, q[2]])([sum(F4(R[i, j]) * (p[i] - F4((p0 + p1)[i] / 2)) for i in range(3)) for j in range(3)]), (.0100, .0030, L / 2), .0016), (p0 + p1) / 2, (.02, .10, .03), k=0)
    V.do(lambda p: box([p[0], p[1] - .150, p[2] - .111], (.0105, .0028, .0052), .0015), (0, .15, .111), (.012, .004, .006), k=.001)
    b = (0, -.074, .147)                                                           # bridge: two feet, a heart cut out, a low arch
    V.do(lambda p: np.maximum(np.maximum(np.abs(p[2] - b[2]) - .0030 + .12 * np.maximum(p[1] - b[1], -.02), np.maximum(p[1] - b[1] - .0165 + 14 * p[0] ** 2, b[1] - .0165 - p[1])), np.maximum(np.abs(p[0]) - .024 + .25 * (p[1] - b[1]), .0075 - np.sqrt(p[0] ** 2 + (p[1] - b[1] + .0185) ** 2))), b, (.028, .02, .008), k=0)
    for s in (1, -1): V.do(lambda p: np.sqrt((p[0] - s * .0165) ** 2 + (p[1] - b[1] + .001) ** 2) - .0042, (s * .0165, b[1], b[2]), (.006, .006, .01), op='sub', k=.0006)
    V.do(lambda p: np.sqrt(p[0] ** 2 + ((p[1] - b[1] - .003) * .8) ** 2) - .0032, b, (.006, .008, .01), op='sub', k=.0006); return V.mesh(keep=60, smooth=1)
def brass():
    V = vol((-.15, -.09, -.10), (.15, .10, .13), .0021)
    for s in (1, -1):
        c = np.array([s * .083, HY, HZ]); 
        def wheel(p, s=s): x, y, z = p[0] * s - .088, p[1] - HY, p[2] - HZ; r = np.sqrt(y * y + z * z); a = np.arctan2(z, y); return np.maximum(r - .0345 - .0045 * (((a * 14 / 2 / np.pi) % 1) - .3), np.abs(x) - .0038)
        V.do(wheel, c + [s * .005, 0, 0], (.012, .043, .043), k=0); V.do(lambda p: cyl([p[1] - HY, p[0] * s - .094, p[2] - HZ], .0165, .0065, .002), c + [s * .011, 0, 0], (.01, .02, .02), k=.003); V.do(lambda p: np.minimum(np.sqrt((p[1] - HY - .004) ** 2 + (p[2] - HZ) ** 2) - .0042, np.maximum(np.abs(p[2] - HZ) - .0020, np.abs(p[1] - HY + .005) - .008)), c + [s * .02, 0, 0], (.012, .016, .01), op='sub', k=0)
        for k in range(5): a = k * 1.2566 + .3; V.do(lambda p: np.sqrt((p[1] - HY - .025 * np.cos(a)) ** 2 + (p[2] - HZ - .025 * np.sin(a)) ** 2) - .0052, c + [s * .005, .025 * np.cos(a), .025 * np.sin(a)], (.01, .007, .007), op='sub', k=.0008)
        V.tube([(s * .096, HY + .046, HZ + .030, .0040), (s * .097, HY + .036, HZ + .022, .0036), (s * .092, HY + .026, HZ + .0245, .0016)], k=.001, n=8)       # pawl
    return V.mesh(keep=60, smooth=1)
def bar():
    V = vol((-.21, .39, -.14), (.21, .45, .15), .0026); y = .418
    def beam(p): u = p[0] / .19; return box([p[0], p[1] - y - .010 * u ** 2, p[2] - .055], (.19, .0085 - .003 * u ** 2, .0125), .004)
    V.do(beam, (0, y, .055), (.20, .02, .02), k=.002); V.do(lambda p: box([p[0], p[1] - y - .014, p[2] - .005], (.0115, .0075, .115), .004), (0, y + .014, .005), (.015, .01, .12), k=.002); V.do(lambda p: box([p[0], p[1] - y - .002, p[2] + .075], (.105, .0065, .0105), .004), (0, y, -.075), (.11, .01, .015), k=.002)
    for x, z in ((.180, .055), (-.180, .055), (.095, .055), (-.095, .055), (.097, -.075), (-.097, -.075)): V.do(lambda p: np.sqrt((np.sqrt((p[0] - x) ** 2 + (p[1] - y + .010) ** 2) - .0052) ** 2 + (p[2] - z) ** 2) - .0019, (x, y - .008, z), .012, k=.002)
    V.do(lambda p: capsule(p, (0, y - .008, .055), (0, y + .028, .055), .0085, .0085), (0, y + .01, .055), (.01, .03, .01), k=.002); return V.mesh(keep=60)

PARTS = ['head', 'crown', 'scroll', 'browR', 'browL', 'lidRU', 'lidRL', 'lidLU', 'lidLL', 'jaw', 'teethU', 'teethL', 'board', 'brass', 'bar']; ID = {n: i for i, n in enumerate(PARTS)}
OX, RED, BLK, GOLD, WOOD = map(np.array, ((.030, .0035, .004), (.120, .0060, .0042), (.006, .005, .006), (.95, .62, .22), (.36, .165, .062)))
def grain(P, k=1.): W = P + .006 * np.c_[noise(P, 13, 1), 0 * P[:, 0], noise(P, 13, 2)]; r = np.sqrt((W[:, 0] - .02) ** 2 + (W[:, 2] + .25) ** 2) * 190 * k + 1.5 * noise(P, (9, 2.2, 9), 3); return .5 + .5 * np.sin(r * 2 * np.pi), fbm(P, (420, 22, 420), 2, 4)
def lacquer(P, N, base, worn=.0, gold=None, d=0., rough=.22, edge=0.):
    """Coats of lacquer over wood; wear shows the wood on proud edges, crazing in the coat."""
    g, f = grain(P); w = np.clip(step(.20, .42, fbm(P, 22, 4, 7) + .9 * edge + worn - .08), 0, 1); _, e, _ = worley(P + .003 * np.c_[noise(P, 60, 11), noise(P, 60, 12), noise(P, 60, 13)], .0125, 8); cr = np.exp(-(e / .00030) ** 2) * step(-.1, .3, noise(P, 13, 14)) * (1 - w); coat = base * (1 + .35 * fbm(P, 12, 3, 6))[:, None] * (.80 + .20 * g)[:, None]; wood = WOOD * (.55 + .6 * g + .35 * f)[:, None]; c = lerp(coat, wood, (w * .85)[:, None]) * (1 - .5 * cr)[:, None]; r = lerp(rough + .07 * fbm(P, 30, 3, 9), .55, w) + .15 * cr; m = 0 * w
    d = d - .00035 * w - .0004 * cr + .00025 * (g - .5) * (.35 + w) + .0002 * f
    if gold is not None: q = np.clip(gold * (1 - step(.50, .85, fbm(P, 45, 3, 21) + worn)), 0, 1); c = lerp(c, GOLD * (.75 + .3 * f)[:, None], q[:, None]); r = lerp(r, .30, q); m = q
    return dict(d=d, col=c, rough=r, metal=m)
def lines(v, w): return np.exp(-(v / w) ** 4)
FH = spline(np.array([(.0640, -.020), (.0695, -.025), (.0680, -.036), (.0640, -.050), (.0600, -.064), (.0570, -.076), (.0630, -.082), (.0680, -.077)]) * [1, .86] + [-.0125, -.011], 60)
def fhole(x, y):
    """Signed distance in the front plane to the f-hole beside the mouth."""
    t = np.linspace(0, 1, len(FH)); w = .0017 + .0022 * np.sin(np.pi * t); d = np.full(len(x), 9.)
    for q, r in zip(FH, w): d = np.minimum(d, np.hypot(x - q[0], y - q[1]) - r)
    for q, o in ((FH[0], -.0035), (FH[-1], .0035)): d = np.minimum(d, np.hypot(x - q[0] - o, y - q[1] + o * .6) - .0048)
    return np.minimum(d, np.maximum(np.abs(y + .054 - .3 * (x - .0515)) - .0010, np.abs(x - .0515) - .0080))
def paint_head(P, N):
    a = _paint_head(P, N); f = fhole(np.abs(P[:, 0]), P[:, 1]); on = step(.045, .055, P[:, 2]) * step(.0, .25, N[:, 2]); k = step(.0005, -.0005, f) * on; g = lines(f - .0019, .0009) * on; a['d'] = a['d'] - .0022 * k; a['col'] = lerp(lerp(a['col'], GOLD, g[:, None]), np.array([.004, .002, .002]), k[:, None]); a['metal'] = np.maximum(a['metal'] * 1., g) * (1 - k); a['rough'] = lerp(a['rough'] * 1., .8, k); return a
def _paint_head(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; w, f, b = prof(y); m = (f + b) / 2; seam = z - (m + .030 + .012 * step(-.05, .1, y)); purf = lines(seam, .0011) + lines(seam - .0052, .0011); inlay = lines(seam - .0026, .0010); er = np.min([np.linalg.norm(P - c, axis=1) for c in EYE], 0); ring = lines(er - .0385, .0022) * (z > .07)
    fan = 0 * x; ang = np.arctan2(y - .02, x - .046); rr = np.hypot(y - .02, x - .046); fan = np.exp(-(np.abs((ang * 34 / 2 / np.pi) % 1 - .5) / .13) ** 2) * step(.041, .046, rr) * step(.075, .056, rr) * step(.0, .5, -np.sin(ang) + .55) * (z > .03) * step(.020, .028, x) * step(.004, .010, fhole(x, y))
    front = step(-.004, .004, seam); base = lerp(BLK * 1.4, lerp(RED, OX, (step(.02, .10, y) * .55 + .45 * step(.06, .09, x) + .2 * noise(P, 9, 31)).clip(0, 1)[:, None]), front[:, None]); slot = np.abs(cut([x, y, z])) < .004; ins = (shell([P[:, 0], y, z]) < -.0095) | (er < ER * 1.24) & (z < EYE[0][2] + .026) & (er < ER * 1.2); lip = step(.015, .009, np.abs(y - MY - .008)) * (z > .05) * step(.062, .054, x); edge = .55 * lines(z - zf(0 * x, y) - .02, .012) * (x < .02) + .3 * step(.105, .12, x)
    a = lacquer(P, N, lerp(base, np.array([.115, .004, .006]), lip[:, None]), worn=.02, gold=np.clip(inlay * .95 + ring + .9 * fan * front + .7 * lines(y - MY - .0155 + .1 * x * 0, .0012) * (x < .054) * (z > .05), 0, 1), d=-.0006 * purf - .0011 * fan * front, edge=edge); c = lerp(a['col'], BLK, np.clip(purf, 0, 1)[:, None] * .9); a['col'] = np.where((ins | slot)[:, None], np.array([.012, .005, .004]), c); a['rough'] = np.where(ins | slot, .8, a['rough']); a['metal'] = np.where(ins | slot, 0, a['metal']); return a
def paint_cap(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; k = (P[:, 0] / .026 + .5) % 1 - .5; e = cut([x, y, z]); a = lacquer(P, N, BLK * 1.6, worn=-.02, gold=np.clip(lines(e - .0085, .0016) + lines(e - .0135, .0008) + .55 * lines(np.abs(k) * .026 - .013, .0007) * step(.02, .035, e), 0, 1), edge=.35 * lines(e - .002, .002)); return a
def paint_scroll(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; peg = step(.022, .026, x); inn = (x < .0092) & (z > .078) & (y < .262) & (N[:, 2] < .9) & (np.abs(y - .222) < .037); a = lacquer(P, N, lerp(RED * .8, BLK * 1.4, peg[:, None]), worn=.06, gold=np.clip(lines(x - .0605, .003) * (peg > .5) + (np.linalg.norm(np.c_[x - .103, P[:, 1] * 0, P[:, 2] * 0], axis=1) < .0052) + lines(np.hypot(y - .302, z - .078), .0062) * step(.017, .0185, x), 0, 1), edge=.6 * step(.011, .017, x) * (1 - peg) * step(.25, .27, y)); a['col'] = np.where(inn[:, None], BLK, a['col']); return a
def paint_brow(P, N):
    x = np.abs(P[:, 0]); mid = np.interp(x, [.013, .030, .056, .082, .104, .112], [.047, .063, .080, .080, .060, .046]); s = np.sin((P[:, 1] - mid + .35 * (P[:, 2] - .1)) * 1500 + 1.2 * noise(P, 30, 3)); e = np.clip(lines(x - .020, .0022) + lines(x - .098, .0018), 0, 1)
    return dict(d=.00045 * s * (1 - e) + .0004 * e, col=lerp(BLK * (1.5 + .5 * s)[:, None], GOLD * .9, e[:, None]), rough=.24 + .06 * s, metal=e)
def paint_lid(P, N):
    c = np.array([EYE[0 if P[:, 0].mean() > 0 else 1]]); a = P - c; el = np.arctan2(a[:, 1], a[:, 2]); up = a[:, 1].mean() > 0; e = (el - .34) if up else (-.44 - el); rim = step(.13, .10, e) * (a[:, 2] > -.004); f = fbm(P, 60, 3, 4); s = lines(((e - .10) * 5.5) % 1 - .5, .10) * (1 - rim)
    return dict(d=-.0004 * s + .0002 * rim, col=lerp(np.array([.095, .0055, .005]) * (1 + .3 * f)[:, None] * (1 - .6 * s)[:, None], GOLD * .85, rim[:, None]), rough=.22 + .05 * f, metal=rim * 1.)
def paint_jaw(P, N):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; tail = (x < .0187 * (1 + 5.5 * (y + .15))) & (z > zf(x, y) + .001) & (np.abs(y + .148) < .036) & (z > .09); lip = step(.018, .010, np.abs(y - MY + .009)) * (z > .05); f = lines(x - .040, .0016) * (z > .02); ins = (y > MY - .018) & (z < zf(x, MY) - .012); base = lerp(lerp(RED, OX, step(-.13, -.2, y)[:, None]), np.array([.115, .004, .006]), lip[:, None]); base = np.where(tail[:, None], BLK * 1.3, base)
    a = lacquer(P, N, base, worn=.03, gold=np.clip(f + tail * lines(np.abs(y + .148) - .0312, .0012) + .8 * lines(y - MY + .0215, .0012) * ~tail * (z > .03) * (x < .040), 0, 1), edge=.4 * step(.052, .0555, x)); a['col'] = np.where(ins[:, None], np.array([.010, .004, .004]), a['col']); return a
def paint_teeth(P, N): i = np.round(P[:, 0] / .0118 - .5); s = fbm(P, (40, 300, 40), 2, 3); gold = np.isin(i, (-3, 2)) * 1.; c = np.array([.60, .50, .32]) * (.9 + .25 * s + .12 * np.sin(i * 7))[:, None]; return dict(d=.0002 * s, col=lerp(c, GOLD * .9, gold[:, None]), rough=.30, metal=gold)
def paint_board(P, N): br = P[:, 1] < -.05; g, f = grain(P, 1.6); fr = lines((np.sqrt(np.maximum(.158 - P[:, 1], 0)) * 24) % 1 - .5, .07) * (P[:, 1] < .143) * ~br; dot = 0 * g; c = np.where(br[:, None], WOOD * 1.25 * (.75 + .35 * g)[:, None], BLK * 1.3 * (1 + .4 * f)[:, None]); m = fr * .9; return dict(d=.0002 * f, col=lerp(c, GOLD, m[:, None]), rough=np.where(br, .5, .28), metal=m)
def paint_brass(P, N): f = fbm(P, 40, 4, 2); t = step(.15, .55, f + .2 * fbm(P, 160, 2, 5)); return dict(d=.0002 * f, col=lerp(np.array([.80, .50, .17]), np.array([.10, .055, .025]), t[:, None]), rough=.28 + .3 * t, metal=1 - .5 * t)
def paint_bar(P, N): e = lines(np.abs(P[:, 0]) - .176, .004) + lines(np.abs(P[:, 0]) - .060, .0015); ring = P[:, 1] < .4085; a = lacquer(P[:, [1, 0, 2]] * [1, 1, 1], N, BLK * 1.8, worn=.05, gold=np.clip(e, 0, 1), edge=.15); a['col'] = np.where(ring[:, None], GOLD * .8, a['col']); a['metal'] = np.where(ring, 1, a['metal']); return a

def turn(P, c, R): return (P - c) @ np.asarray(R).T + c
def pose(P, part, jaw=0., out=0., lid=(0, 0), low=(0, 0), slant=0, brow=((0, 0, 0, 0),) * 2, cap=(0, 0, 0, 0), bar=(0, 0, 0, 0, 0, 0), brush=(), twist=0.):
    """jaw degrees open; brow: (roll, dx, dy, dz) each; cap: (lift, yaw, pitch, roll); bar: (x, y, z, yaw, pitch, roll)."""
    Q = P.copy(); is_ = lambda *n: np.isin(part, [ID[i] for i in n]); r = np.array([0, HY, HZ]); soft = sum((push(P, *b) for b in brush), 0 * P); m = is_('head', 'jaw', 'teethU', 'teethL', 'board', 'browR', 'browL'); guard = np.min([step(1.2, 1.7, np.linalg.norm(P - c, axis=1) / ER) for c in EYE], 0)[:, None]; Q[m] += (soft * guard)[m]
    m = is_('jaw', 'teethL'); Q[m] = turn(Q[m], r, rot(pitch=jaw, roll=twist)) + [0, 0, out]
    for i, (a, b, c) in enumerate((('browR', 'lidRU', 'lidRL'), ('browL', 'lidLU', 'lidLL'))):
        sx = 1 - 2 * i; m = is_(a); q = brow[i]; Q[m] = turn(Q[m], np.array([sx * .056, .078, .1]), rot(roll=q[0] * sx)) + [q[1] * sx, q[2], q[3]]; m = is_(b); Q[m] = turn(Q[m], np.array(EYE[i]), rot(roll=slant * sx) @ rot(pitch=lid[i])); m = is_(c); Q[m] = turn(Q[m], np.array(EYE[i]), rot(roll=slant * sx * .4) @ rot(pitch=-low[i]))
    m = is_('crown', 'scroll'); Q[m] = turn(Q[m], np.array([0, .12, -.02]), rot(*cap[1:])) + [0, cap[0], 0]; m = is_('bar'); Q[m] = turn(Q[m], np.array([0, .418, .0]), rot(*bar[3:])) + np.array(bar[:3]); return Q
POSES = dict(base={}, open=dict(jaw=25), blink=dict(lid=(45, 45), low=(8, 8)),
    snarl=dict(jaw=9, out=.012, lid=(1, 1), low=(6, 6), slant=17, brow=((9, -.006, -.012, .005),) * 2, cap=(.016, 0, -5, 0), bar=(0, .020, .012, 0, -9, 0), brush=[((.05, -.03, .09), .04, (.002, .010, .006)), ((.05, -.085, .09), .022, (.004, .008, .002))]),
    hurt=dict(jaw=17, twist=9, lid=(28, 4), low=(4, 0), slant=-10, brow=((-26, .002, .010, .0), (-14, .003, .018, 0)), cap=(.013, 12, 4, 9), bar=(.035, -.012, 0, 16, 6, -22)),
    soft=dict(jaw=3.5, out=-.006, lid=(12, 12), low=(3, 3), slant=-13, brow=((-36, .003, .013, -.002),) * 2, cap=(0, 0, 0, 0), bar=(0, -.075, -.150, 0, 24, 0), brush=[((.052, -.090, .08), .026, (.006, .016, 0)), ((.055, -.02, .09), .04, (0, .007, .005))]))
IRIS = iris(256, (.70, .30, .04), (.12, .008, .006), (.004, .002, .002), (.46, .38, .25), (.30, .17, .08), pupil=.040, r=.118, glow=.9, seed=7, veins=.35)
# strings: (from, to) as (part, point): pegs to nut, over the board, down to the tailpiece; then six cords up to the cross bar.
_x = (-.0072, -.0024, .0024, .0072)
STR = [(('scroll', (x * .5, .206 + .008 * i, .090)), ('board', (x, .150, .1185))) for i, x in enumerate(_x)] + [(('board', (x, .150, .1185)), ('board', (x * 1.25, -.031, .1590))) for x in _x] + [(('board', (x * 1.25, -.031, .1590)), ('jaw', (x * 1.3, -.123, .1245))) for x in _x] \
    + [(('bar', (sx * .095, .408, .055)), (b, (sx * .060, .092, .118))) for sx, b in ((1, 'browR'), (-1, 'browL'))] + [(('bar', (sx * .180, .418, .055)), ('jaw', (sx * .050, -.110, .078))) for sx in (1, -1)] + [(('bar', (sx * .097, .408, -.075)), ('brass', (sx * .094, HY + .034, HZ))) for sx in (1, -1)]

class _E: 
    def __init__(s, c): s.c, s.R, s.M = np.array(c), ER, np.eye(3)
if __name__ == '__main__':
    J, S = ID, []; B = dict(head=(head, paint_head, 7000, 1.), crown=(skullcap, paint_cap, 1700, .8), scroll=(cap, paint_scroll, 3000, .9), browR=(lambda: brow(1), paint_brow, 900, 1), browL=(lambda: brow(-1), paint_brow, 900, 1), lidRU=(lambda: lid(EYE[0], 1), paint_lid, 420, .8), lidRL=(lambda: lid(EYE[0], 0), paint_lid, 380, .8), lidLU=(lambda: lid(EYE[1], 1), paint_lid, 420, .8), lidLL=(lambda: lid(EYE[1], 0), paint_lid, 380, .8), jaw=(jaw, paint_jaw, 2800, 1), teethU=(lambda: teeth(1), paint_teeth, 500, .8), teethL=(lambda: teeth(0), paint_teeth, 500, .8), board=(board, paint_board, 900, 1), brass=(brass, paint_brass, 2200, .8), bar=(bar, paint_bar, 1300, .7))
    ps = [Part(n, *B[n][0](), *B[n][1:], sub=2 if n in ('head', 'jaw', 'browR', 'browL') else 1, K=dict(head=26, crown=8, scroll=26, jaw=16, brass=20, bar=14, board=10).get(n, 6), soft=2) for n in PARTS]; log('meshed', {p.name: len(p.V) for p in ps}); nm = PARTS
    if DRAFT: look('control', ps, [(_E(c), IRIS) for c in EYE], lambda v, n: v if not os.environ.get('POSE') else pose(v, np.full(len(v), nm.index(n)), **POSES[os.environ['POSE']]), aim=(0, .07, 0), width=.80)
    else:
        def extra(g, b, Ps, m):   # anchors for the strings, with where each shape key takes them
            A = []
            for a in [e for s in STR for e in s]: I = ID[a[0]]; p = np.array(a[1])[None]; A.append([[round(float(v), 5) for v in pose(p, np.array([I]), **k)[0]] for k in POSES.values()])
            g.g['nodes'][0]['extras'] = dict(keys=list(POSES), anchors=A)
        deliver('control', ps, pose, POSES, [_E(c) for c in EYE], IRIS, extra=extra)
