"""Max: everything that is only his. Face shape, own sculpted offsets, half smile, brows, swept-back hair, fair clean-shaven skin, tunic details.
Called from build_couple.py when WHO=him. All shapes and textures are made here from scratch."""
from common import *
import hair as HR, bmesh
from PIL import Image, ImageDraw, ImageFilter
unit = HR.unit; rng = np.random.default_rng(11)

# ---------------------------------------------------------------- morph targets ("@" = both sides)
FACE = {"head-oval": .42, "head-round": .22, "head-scale-depth-incr": .17, "head-scale-horiz-decr": .03, "head-scale-vert-decr": .07, "head-square": .34, "forehead-scale-vert-incr": .24,
 "nose-base-down": .056, "nose-curve-convex": .08, "nose-hump-incr": .06, "nose-nostrils-angle-down": .20, "nose-nostrils-width-incr": .15, "nose-point-up": .235, "nose-point-width-decr": .03, "nose-scale-depth-decr": .15, "nose-scale-horiz-incr": .057, "nose-septumangle-decr": .30, "nose-trans-down": .03, "nose-volume-decr": .10, "nose-width2-incr": .05, "nose-width3-incr": .06,
 "mouth-angles-up": .12, "mouth-lowerlip-height-decr": .20, "mouth-lowerlip-width-incr": .05, "mouth-scale-depth-incr": .22, "mouth-scale-horiz-incr": .22, "mouth-scale-vert-decr": .18, "mouth-trans-up": .33, "mouth-upperlip-height-incr": .16, "mouth-upperlip-volume-incr": .22, "mouth-upperlip-width-incr": .17, "mouth-cupidsbow-incr": .15, "mouth-laugh-lines-in": .22,
 "chin-bones-incr": .25, "chin-height-decr": .20, "chin-jaw-drop-decr": .12, "chin-prominent-incr": .28, "chin-triangle": .20, "chin-cleft-incr": .06,
 "eye-eyefold-angle-up@": .06, "eye-eyefold-down@": .30, "eye-push1-out@": .20, "eye-push2-out@": 1., "eye-scale-incr@": .27, "eye-bag-incr@": .10, "eyebrows-angle-down": .06, "eyebrows-trans-forward": .22, "eyebrows-trans-down": .10,
 "cheek-volume-incr@": .14, "ear-scale-depth-incr@": .07, "ear-scale-incr@": .27, "ear-trans-forward@": .20, "ear-wing-incr@": .10,
 # build: lean, natural shoulders
 "measure-shoulder-dist-decr": 1., "upperarm-shoulder-muscle-decr@": .75, "upperarm-muscle-decr@": .30, "upperarm-fat-decr@": .30, "torso-scale-horiz-decr": .55, "neck-scale-horiz-decr": .42, "neck-scale-depth-decr": .10, "torso-scale-depth-decr": .15}
MACRO = dict(gender=1., age=.60, muscle=.52, weight=.44, height=.58, proportions=.68, race=dict(asian=0., caucasian=1., african=0.))
def targets():
    out = {}
    for k, w in FACE.items():
        if k.endswith("@"): out["l-" + k[:-1]] = w; out["r-" + k[:-1]] = w
        else: out[k] = w
    return out

# ---------------------------------------------------------------- sculpting on top of the targets, in millimetres: centre, radii, push
GROW = 1.04   # the head is this much larger than the first fit
SCULPT = [((43, -148, 1729.5), (13, 12, 6), (0, -1.3, -1.6)),     # heavier outer brow, lids sit deeper
 ((0, -178, 1682), (9, 9, 7), (0, -.6, .5)), ((13.5, -163, 1679.5), (5, 7, 5), (1.2, -.8, -.2)), ((0, -165, 1700), (6, 9, 12), (0, -.6, 0)),   # rounder tip and wings
 ((41, -134, 1696), (15, 16, 13), (.6, -1.6, .6)),                 # cheek apples
 ((22, -148, 1679), (4.5, 7, 6), (0, .7, 0)), ((27, -144, 1668), (4.5, 7, 6), (0, .9, 0)), ((31, -139, 1657), (4.5, 7, 6), (0, .8, 0)),       # smile fold
 ((0, -160, 1622), (20, 14, 13), (0, 1.0, 0)), ((62, -88, 1642), (18, 26, 18), (-1.6, 0, .6)),   # softer chin and jaw corner
 ((28, -156, 1731), (20, 12, 7), (0, -1.5, -.5)),                  # brow ridge: deep-set eyes
 ((50, -118, 1667), (13, 20, 14), (-1.7, 1.0, 0)), ((38, -132, 1641), (15, 15, 12), (-1.0, 1.3, .3)), ((58, -118, 1700), (12, 16, 7), (.9, -.5, 0)),   # cheek hollow, no jowl, cheekbone
 ((60, -40, 1795), (26, 50, 30), (2.4, 0, 1.6)),
 ((0, -160, 1658.2), (22, 12, 2.6), (0, 0, -.55)), ((0, -160, 1652.6), (22, 12, 2.6), (0, 0, .55))]   # lips meet
def grown(c): return np.array([c[0] * GROW, c[1] * GROW + 2.2, 1712 + (c[2] - 1712) * GROW])
def sculpt(V, mask):
    V = V.copy(); P = V * 1000; D = np.zeros_like(V)
    for c, r, d in SCULPT:
        for sg in ((1, -1) if c[0] else (1,)):
            w = np.exp(-(((P - grown(c) * [sg, 1, 1]) / np.array(r) / GROW) ** 2).sum(1)); D += w[:, None] * np.array(d) * [sg, 1, 1]
    V[mask] += D[mask] / 1000; return V

# ---------------------------------------------------------------- hairline as elevation over azimuth, seen from the middle of the skull
HC = np.array([0, -.070, 1.738]); AZ = [0, 10, 20, 29, 36, 43, 53, 63, 68, 71, 75, 80, 86, 95, 106, 118, 134, 150, 180]; EL = [39.6, 39.7, 40.0, 39.0, 35.4, 29.6, 23.8, 16.0, 7.0, -1.0, -6.0, -11.5, -13, -9, -12, -30, -41, -44, -43]      # seen from the front: broad and high, square corners, the edge then runs almost straight down the temples
def hairline(p):   # degrees above the hairline (negative on bare skin), azimuth, elevation
    q = p - HC; sa = np.degrees(np.arctan2(q[:, 0], -q[:, 1])); az = abs(sa); el = np.degrees(np.arctan2(q[:, 2], np.hypot(q[:, 0], q[:, 1]))); wob = (1.1 * np.sin(sa * .15 + .8) + 1.0 * np.sin(sa * .33 + 2) + .8 * np.sin(sa * .83 + 1) + .5 * np.sin(sa * 1.9)) * smooth(66, 54, az)
    return el - np.interp(az, AZ, EL) - wob, az, el
def burn(p):   # sideburns: close in front of the ear, down to its middle, thinning out forwards and downwards
    return smooth(.056, .062, abs(p[:, 0])) * smooth(-.1005, -.0840, p[:, 1]) * smooth(-.0705, -.0760, p[:, 1]) * smooth(1.694, 1.724, p[:, 2] - .10 * (p[:, 1] + .080)) * smooth(1.756, 1.744, p[:, 2])
def scalp_masks(p, earT):   # how densely hair grows, and how dark the skin between the roots is painted
    d, az, el = hairline(p); ne = smooth(.0015, .006, earT.query(p)[0]); front = smooth(66, 40, az)
    dens = smooth(-1.2, 1.6, d) * (1 + 2.4 * smooth(14, 5, d)) * front + smooth(-1.5, 3.5, d) * (1 - front); return np.maximum(dens * (1 + 1.2 * smooth(.030, .012, earT.query(p)[0])), burn(p) * 5.) * ne, np.maximum(.80 * smooth(-1.2, 2.6, d) + .20 * smooth(2, 6, d), .30 * burn(p)) * ne

# ---------------------------------------------------------------- brows: thick, low, almost straight
BX = [8, 12, 18, 26, 34, 40, 46, 52, 57]; BT = [10.6, 12.4, 13.4, 13.9, 13.8, 12.7, 10.4, 7.2, 4.6]; BL = [5.2, 4.6, 4.8, 5.6, 6.6, 6.6, 5.4, 3.4, 2.4]   # mm from the middle and above the eye line: top edge, bottom edge
def brow_field(p, ez):
    x, z = abs(p[:, 0]) * 1000 / GROW, (p[:, 2] - ez) * 1000 / GROW; t, b = np.interp(x, BX, BT), np.interp(x, BX, BL); c, h = (t + b) / 2, (t - b) / 2 + .1; v = (z - c) / h
    return smooth(1.35, .30, abs(v)) * smooth(4.5, 17, x) * smooth(58, 47, x) * smooth(-.105, -.117, p[:, 1]), v, (x - 8) / 43
def brow_dir(ez):
    def f(p, n): _, v, u = brow_field(p, ez); s = np.sign(p[:, 0]); up = .42 * (1 - np.clip(u * 2.6, 0, 1)) ** 1.3; return np.c_[s * (.25 + np.clip(u, 0, 1) ** .5), 0 * u, up - 1.05 * smooth(.55, 1., u) - .55 * v * smooth(.1, .5, u)]
    return f

# ---------------------------------------------------------------- hair: painted lock texture, an undercoat, and loose curls in three dimensions
def lock_texture(path, W=1024, H=512, cols=8):   # two full locks, a looser one, a wisp; near-black brown, each hair its own shade. The second four are the same in shadow
    s = 3; A = Image.new("L", (W * s, H * s), 0); C = Image.new("L", (W * s, H * s), 110); da, dc = ImageDraw.Draw(A), ImageDraw.Draw(C); r = np.random.default_rng(4); cw = W * s / cols; t = np.linspace(0, 1, 60)
    for k in range(cols // 2):
        for i in range([36, 32, 26, 23][k]):
            x0 = r.uniform(.10, .90); x1 = .5 + (x0 - .5) * (r.uniform(.25, .8) if k < 3 else r.uniform(.7, 1.3)) + r.normal(0, .06); amp = r.uniform(.01, .05); ph = r.uniform(0, 6.3); end = r.uniform(.82, .995) if i % 3 else r.uniform(.55, .85); x = (x0 + (x1 - x0) * t ** 1.3 + amp * np.sin(t * r.uniform(4, 9) + ph)).clip(.05, .95); w = r.uniform(6.5, 11.5) * (1 if k < 3 else .82) * s / 3 * np.minimum(1, (1.02 - t) * 2.2) ** .8; v = int(np.clip(r.normal(92, 48), 8, 255)); st = (r.uniform(0, .05) if k < 3 else r.uniform(0, .30)); q = np.c_[(k + x) * cw, (st + t * (end - st)) * H * s]; w = w * np.minimum(1, .35 + t * 9)
            for a, b, wi in zip(q[:-1], q[1:], w): da.line((*a, *b), fill=255, width=max(3, int(round(wi)))); dc.line((*a, *b), fill=v, width=max(3, int(round(wi))) + 1)
    A = np.asarray(A.resize((W, H), Image.LANCZOS)); C = np.asarray(C.resize((W, H), Image.LANCZOS), float)[..., None] / 255; h = W // 2; A = np.c_[A[:, :h], A[:, :h]]; C = np.concatenate([C[:, :h], C[:, :h] * .30], 1); C = (np.array([.0030, .0022, .0018]) + C * np.array([.0380, .0258, .0196])) ** (1 / 2.2) * 255; Image.fromarray(np.dstack([C.round().astype(np.uint8), A])).save(path); return path
def along(G, u):   # G (m, k, 3) read at the parameters u (m, j) in 0..1
    k = G.shape[1] - 1; x = np.clip(u, 0, 1) * k; i = np.minimum(x.astype(int), k - 1); f = (x - i)[..., None]; m = np.arange(len(G))[:, None]; return G[m, i] * (1 - f) + G[m, i + 1] * f
def tidy(G, ez):   # hair at the sides stays within a hand's breadth of the skull: a soft limit, then the bends are evened out
    x = abs(G[..., 0]); lim = .078 + .010 * smooth(ez - .055, ez - .015, G[..., 2]); x2 = np.where(x > lim, lim + .010 * (1 - np.exp(-(x - lim) / .010)), x); G = G.copy(); k = (x > lim).any(1); G[..., 0] = np.sign(G[..., 0]) * x2
    for _ in range(5): G[k, 1:-1] = (G[k, :-2] + 2 * G[k, 1:-1] + G[k, 2:]) / 4
    q = G.reshape(-1, 3); v = q - HC; rr = np.linalg.norm(v, axis=1); u_ = v / rr[:, None]; j = HR.cKDTree(u_[::2]).query(u_, k=60)[1]; lim = np.percentile(rr[::2][j], 82, axis=1) + .0025; o = np.maximum(rr - lim, 0) * smooth(ez + .02, ez + .05, q[:, 2]); q = HC + u_ * (rr - o + .0030 * (1 - np.exp(-o / .0030)))[:, None]; return q.reshape(G.shape)      # and no tuft stands up from the crown
def heads_up(p, ez):   # 1 on top of the head, 0 at the sides and the back
    return smooth(ez + .022, ez + .072, p[:, 2])
EAR = np.array([-.0545, 1.6880]); ERY, ERZ = .0185, .0200      # the bare part of the ears: middle (y, z) and half size; hair falls over the top of them and tucks in behind
def comb(ez, turn, part):   # swept back from the forehead and the temples, over and behind the ears, down to the nape
    def f(p, n):
        d, az, el = hairline(p); x, y, z = p.T; o_ = np.ones(len(p)); s = .10 + .90 * np.tanh((x - part * .8) / .070); top = smooth(ez + .030, ez + .085, z); bk = smooth(.005, .075, y) * smooth(ez + .005, ez + .05, z) + smooth(-.040, .030, y) * smooth(ez + .05, ez + .005, z)
        t = np.c_[s * (.62 + .30 * smooth(-.12, -.03, y)) * top, 1.0 * o_, -.10 - .85 * (1 - top) * smooth(-.105, -.035, y)]; t = t * (1 - bk)[:, None] + np.c_[(.10 + .10 * smooth(ez + .02, ez - .05, z)) * np.sign(x) * smooth(.004, .03, abs(x)), .16 * o_, -1. * o_] * bk[:, None]
        q = np.c_[(y - EAR[0]) / ERY, (z - EAR[1]) / ERZ]; r = np.hypot(*q.T).clip(.2); tg = np.c_[0 * o_, q[:, 1] / r, -q[:, 0] / r] + np.c_[0 * o_, q / r[:, None]] * .75 * smooth(1.35, 1., r)[:, None]; w = smooth(2.1, 1.25, r) * (abs(x) > .045) * smooth(-1.25, -.65, q[:, 0]) * smooth(-1.15, -.45, q[:, 1]); t = unit(t) * (1 - w)[:, None] + tg * w[:, None]
        nape = smooth(ez - .045, ez - .075, z) * smooth(-.03, .0, y); t[:, 1] += .35 * nape; sb = (burn(p) * smooth(ez + .010, ez - .004, z))[:, None]; t = t * (1 - sb) + np.c_[0 * o_, .15 * o_, -o_] * sb
        t = unit(t - n * (t * n).sum(1, keepdims=True)); b = np.cross(n, t); return t * np.cos(turn)[:, None] + b * np.sin(turn)[:, None]
    return f
class Bare:   # nearest point of the head without its ears: hair slips in behind them
    def __init__(s, V, ids): s.t, s.ids = HR.cKDTree(V[ids]), ids
    def query(s, q): d, i = s.t.query(q); return d, s.ids[i]
def dodge(G):   # whatever would cross an ear is led round its edge
    q = (G[..., 1:] - EAR) / (ERY, ERZ); r = np.hypot(q[..., 0], q[..., 1]).clip(.05); k = np.where((abs(G[..., 0]) > .060) & (r < 1.04), 1.04 / r, 1.); G = G.copy(); G[..., 1:] = EAR + q * k[..., None] * (ERY, ERZ); return G
def drape(S1, G, gap=.0022):   # hair that crosses the top of an ear lies on it, not in it
    if not hasattr(S1, "rim"): e = S1.V[S1.earT.query(S1.V)[0] < .0025]; S1.rim = (HR.cKDTree(e[:, 1:]), abs(e[:, 0]))
    q = G.reshape(-1, 3).copy(); m = np.nonzero((abs(q[:, 0]) > .045) & (abs(q[:, 1] + .0535) < .034) & (abs(q[:, 2] - 1.71) < .042))[0]; d, i = S1.rim[0].query(q[m][:, 1:], k=24); need = (S1.rim[1][i] + gap - np.maximum(d - .0015, 0) * 1.6).max(1); q[m, 0] = np.sign(q[m, 0]) * np.maximum(abs(q[m, 0]), np.where(q[m, 2] > 1.7125, need, np.minimum(need, abs(q[m, 0])))); return q.reshape(G.shape)
def behind(S1, G, ez, cap=.0125):   # behind the ears the locks lie against the head instead of standing out
    i = S1.near.query(G)[1]; h = ((G - S1.V[i]) * S1.N[i]).sum(-1); w = smooth(-.026, -.004, G[..., 1]) * smooth(.070, .045, G[..., 1]) * smooth(ez - .085, ez - .045, G[..., 2]) * smooth(ez + .050, ez + .020, G[..., 2]) * smooth(.030, .045, abs(G[..., 0]))
    h2 = np.where(h > cap * .6, cap * .6 + cap * .4 * (1 - np.exp(-(h / cap - .6) * 2.5)), h); return G + S1.N[i] * ((h2 - h) * w)[..., None]
def corner(p, ez):   # the upper corners of the head, where hair lies flat so that the outline stays round
    return smooth(.030, .058, abs(p[..., 0])) * smooth(ez + .050, ez + .078, p[..., 2]) * smooth(ez + .135, ez + .110, p[..., 2])
def settle(S1, G, cap, floor=.0010):   # height over the scalp is squeezed softly below cap and kept above the floor
    dd, ii = S1.near.query(G); hh = ((G - S1.V[ii]) * S1.N[ii]).sum(-1); h2 = np.maximum(hh, 0); h2 = np.where(h2 > cap * .5, cap * .5 + cap * .5 * (1 - np.exp(-(h2 / cap - .5) * 2)), h2); h2 = np.maximum(h2, floor * np.minimum(1, np.arange(G.shape[1]) / 2)[None]); return G + S1.N[ii] * (h2 - hh)[..., None]
def thin(P, gap, n):   # keep points at least gap apart
    keep = []; cell = {}
    for i, (p, g) in enumerate(zip(P, gap)):
        k = tuple((p // .012).astype(int)); near = [j for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) for j in cell.get((k[0] + a, k[1] + b, k[2] + c), ())]
        if all(((P[j] - p) ** 2).sum() > g * g for j in near): keep.append(i); cell.setdefault(k, []).append(i)
        if len(keep) >= n: break
    return np.array(keep)
def inside(P):   # the same distance, but measured square to the hairline where that runs steeply down the temples
    d, az, _ = hairline(P); return d / np.hypot(1, .9 * np.interp(az, AZ, np.gradient(np.array(EL, float), np.array(AZ, float)))), az
def upright(P, N, earT_): k = 2.5 * smooth(.016, .006, earT_.query(P)[0])[:, None]; return unit(N + k * unit(P - HC))      # skin folds sharply behind the ears: hair there still leaves the skull squarely
PART = .024      # where it falls to either side, a little left of the middle
def reach(P, ez):   # how long the hair is: from the forehead back over the crown, from the back down past the nape
    d, az, el = hairline(P); up = heads_up(P, ez); back = smooth(-.02, .05, P[:, 1]); low = smooth(ez + .01, ez - .06, P[:, 2]); L = .085 + .050 * up; L = L * (1 - back) + (.104 - .052 * low) * back; return L * (1 - .30 * smooth(.036, .056, abs(P[:, 0])) * smooth(ez + .025, ez - .03, P[:, 2])), d, up
def undercoat(S1, ez, n):   # shorter hair lying close to the head: covers the scalp from every side
    P, N = S1.sample(n); N = upright(P, N, S1.earT); L, d, up = reach(P, ez); sb = burn(P) * (d < 6); L = np.minimum(L, .040 + .020 * smooth(-.01, .03, P[:, 1]) * smooth(ez, ez - .035, P[:, 2])) * rng.uniform(.75, 1.2, n) * (.55 + .45 * smooth(0, 10, d)) * (1 - sb) + .0092 * sb
    G = HR.grow(S1, P, N, comb(ez, rng.normal(0, .16, n), PART), L, pts=5, lift=.10, stiff=.5, minh=.0008 + .0022 * rng.random(n) * smooth(1, 9, d), frizz=.05, grav=.0); return P, drape(S1, dodge(settle(S1, G, (.004 + .003 * up[:, None]) * (1 - .5 * corner(G, ez))))), d, up, sb
def locks(S1, ez, spacing, n, pts):
    """soft swept-back locks: guide hairs spaced over the scalp, each with its own slow wave, and a handful of flat ribbons that follow it"""
    C, CN = S1.sample(9000); k = (burn(C) < .15) | (hairline(C)[0] > 7); C, CN = C[k], upright(C[k], CN[k], S1.earT); k = thin(C, np.full(len(C), spacing), 2000); C, CN = C[k], CN[k]; m = len(C); L, d, up = reach(C, ez); edge = smooth(0, 8, d); az = hairline(C)[1]; L = L * rng.uniform(.70, 1.18, m) * (1 + rng.uniform(-.34, .12, m) * smooth(.0, .05, C[:, 1])); lay = rng.random(m); fr = smooth(64, 40, az) * smooth(26, 6, d)
    tuck = smooth(-.062, -.040, C[:, 1]) * smooth(.060, .020, C[:, 1]) * smooth(ez + .040, ez + .010, C[:, 2]) * smooth(.040, .056, abs(C[:, 0])); q0 = smooth(0, 5, d) * smooth(52, 14, d) * smooth(74, 44, az); cap = (.0068 + .0095 * up + .0012 * up * smooth(.060, .0, abs(C[:, 0])) + .0022 * q0 + .0060 * smooth(ez + .100, ez + .055, C[:, 2]) * smooth(ez - .02, ez + .015, C[:, 2]) * smooth(-.095, -.050, C[:, 1]) - .0004 * smooth(-.03, .03, C[:, 1])) * (.62 + .38 * lay) * (1 - .10 * corner(C, ez)) + .0150 * tuck * lay ** 1.2      # how high it lies: layers over one another
    G = np.stack([HR.grow(S1, C[i:i + 1], CN[i:i + 1], comb(ez, rng.normal(0, .13, 1), PART + rng.normal(0, .007)), L[i:i + 1], pts=30, lift=float(.10 + .10 * fr[i]), stiff=.30, minh=float(cap[i] * .72), frizz=.02, grav=float(.012 + .20 * smooth(-.045, .01, C[i, 1]) * smooth(ez + .04, ez - .02, C[i, 2])))[0] for i in range(m)])
    P, N = S1.sample(int(n * 1.12)); k = np.nonzero((burn(P) < .15) | (hairline(P)[0] > 7))[0][:n]; P, N = P[k], N[k]; n = len(P); i = HR.cKDTree(C).query(P)[1]; g = G[i]; u = np.linspace(0, 1, pts)[None] * (1 - rng.random((n, 1)) ** 1.5 * (.30 + .22 * smooth(-.01, .03, P[:, 1:2]) * smooth(ez + .02, ez - .02, P[:, 2:3]))); Q = along(g, u); t = unit(np.gradient(Q, axis=1)); nn = unit(Q - HC); b = unit(np.cross(t, nn)); nb = np.cross(b, t)
    wl = rng.uniform(.040, .072, m) * (1 - .32 * smooth(ez + .03, ez - .03, C[:, 2])); ph = rng.uniform(0, 6.3, m); A = rng.uniform(.0028, .0082, m) * (.35 + .65 * edge) * (1 + .15 * smooth(ez + .03, ez - .03, C[:, 2])); s_ = u * L[i][:, None]; a = 2 * np.pi * s_ / wl[i][:, None] + (ph[i] + rng.normal(0, .25, n))[:, None]; am = (A[i] * rng.uniform(.7, 1.3, n))[:, None] * smooth(.004, .035, s_) * (1 + 1.1 * smooth(ez - .005, ez - .050, Q[..., 2]) * smooth(.4, 1, u))
    off = (P - C[i])[:, None] * (1 - .55 * smooth(0, 1, u))[..., None]; Q = Q + off + b * (am * (np.sin(a) - np.sin(a[:, :1])))[..., None] + nb * (am * .55 * np.cos(a * .8 + 1))[..., None] + rng.normal(0, .0006, (n, 1, 3)) * u[..., None] * 2
    dp = hairline(P)[0]; cp = (cap[i] * (rng.uniform(.62, 1.22, n) + .55 * (rng.random(n) < .10)))[:, None] * (.24 + .76 * smooth(0, .024, s_ + .010 * smooth(2, 20, dp)[:, None])) * (1 - .45 * smooth(.55, 1., u) * up[i][:, None]) * (1 - .10 * corner(Q, ez)); Q = drape(S1, dodge(settle(S1, Q, cp)))
    fl = smooth(ez - .050, ez - .085, Q[..., 2]) * smooth(.35, 1, u) * (.0005 + .0040 * rng.random(m)[i])[:, None]; Q = Q + (unit(nn * [1, 1, .15]) + [0, 0, .35]) * fl[..., None]      # ends flick out at the nape
    for _ in range(4): Q[:, 1:-1] = (Q[:, :-2] + 2 * Q[:, 1:-1] + Q[:, 2:]) / 4
    Q[:, 0] = P - N * .0008; return P, Q, i, dp, up[i] * 1., np.exp(rng.normal(0, .15, m))[i]
def side_locks(S1, ez, pts=13):
    """the hair he tucks back: locks that fall over the top of each ear, and wavy ones that hang behind it to between mouth and chin and flick out"""
    from scipy.interpolate import CubicSpline
    r = np.random.default_rng(31); e = ez * 1000; Q, sh, far = [], [], S1.near; allv = HR.cKDTree(S1.V)
    for sg in (1, -1):
        W = []
        for j in range(5): a = (j + r.uniform(-.3, .3)) / 4; y0 = -78 + 38 * a; W.append((([62, y0, e + 44 - 14 * a], [77, y0 + 12, e + 25 - 5 * a], [82 + r.uniform(-1, 1), y0 * .45 - 27, e + 8 - 4 * a], [79 + r.uniform(-1.5, 1.5), -29 + 9 * a, e - 15], [73 + r.uniform(-2, 2), -22 + 13 * a, e - 38 - r.uniform(0, 8)]), r.uniform(.95, 1.25), 26))
        for j in range(6): a = (j + r.uniform(-.3, .3)) / 5; y0 = -86 + 26 * a; W.append((([62, y0, e + 46 - 4 * a], [78, y0 + 9, e + 27 - 2 * a], [85 + r.uniform(-1, 1), -53 + 7 * a, e + 9], [83 + r.uniform(-1.5, 1.5), -42 + 10 * a, e - 7], [77 + r.uniform(-1.5, 2), -42 + 13 * a, e - 18 - r.uniform(0, 9)]), r.uniform(.8, 1.05), 24))      # over the top of the ear
        for j in range(7): a = (j + r.uniform(-.3, .3)) / 6; y0 = -48 + 64 * a; zt = e - r.uniform(28, 42) - 6 * a; fl = r.uniform(-3, 2); W.append((([64, y0, e + 30 - 10 * a], [75, y0 + 5, e + 11 - 6 * a], [77 - 7 * a + r.uniform(-1.5, 1.5), y0 + 10, e - 14], [71 - 8 * a + r.uniform(-2, 2), y0 + 11, e - 36], [68 - 8 * a + fl, y0 + 15 + r.uniform(0, 6), zt]), r.uniform(1.0, 1.3), 40))
        for P, wd, n in W:
            P = np.array(P, float) * ([1, 1, 1] if len(P) == 5 else [sg, 1, 1]); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = t[-1]; f = CubicSpline(t, P); wl, ph, A = r.uniform(32, 46), r.uniform(0, 6.3), r.uniform(1.6, 3.0)
            for _ in range(n):
                u = np.linspace(0, L * r.uniform(.72, 1.0) ** .8, pts); c = f(u); tg = unit(np.gradient(c, axis=0)); o = unit(c - [0, -60, e - 5] * np.ones(3)); b = unit(np.cross(tg, o)); o = np.cross(b, tg); w = smooth(8, 40, u) * A; ph2 = ph + r.normal(0, .22); k = (1 - .62 * smooth(.3 * L, L, u)) * wd
                c = c + b * (r.normal(0, 3.4) * k + w * np.sin(2 * np.pi * u / wl + ph2))[:, None] + o * (r.uniform(-4.5, 2.0) * k + .6 * w * np.cos(2 * np.pi * u / wl * .9 + ph2))[:, None] + r.normal(0, .5, 3) * (u / L)[:, None]; Q.append(c / 1000 * ([sg, 1, 1] if len(P) == 5 else [1, 1, 1])); sh.append(r.uniform(.8, 1.15) * (1 if len(P) == 5 else -1))
    Q = np.array(Q); d, i = S1.near.query(Q[:, 0]); Q = Q + (S1.V[i] - S1.N[i] * .0008 - Q[:, 0])[:, None] * smooth(.45, 0, np.linspace(0, 1, pts))[None, :, None]      # each one starts on the skin
    Q = drape(S1, Q); d, i = allv.query(Q); h = ((Q - S1.V[i]) * S1.N[i]).sum(-1); Q[:, 1:] += (S1.N[i] * np.where(d < .012, np.maximum(.0020 - h, 0), 0)[..., None])[:, 1:]
    for _ in range(2): Q[:, 1:-1] = (Q[:, :-2] + 2 * Q[:, 1:-1] + Q[:, 2:]) / 4
    return Q, np.array(sh)
def falling(S1, ez):   # what never stays combed back: single hairs and a few loose waves that lift off the front edge, tip over and lie on the forehead or the temple. Points, widths, shades
    r = np.random.default_rng(77); P, N = S1.sample(9000); d, az, _ = hairline(P); sa = np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - HC[1]))); front = S1.near; Q, W, S = [], [], []
    def one(p, n, side, rise, run, drop, w, sh, wave, ph):
        t = np.linspace(0, 1, 14); out = unit(p - HC); acr = unit(np.cross([0, 0, 1.], out)) * side; dn = unit(np.cross(out, acr) * side); dn = dn * -np.sign(dn[2]); back = -dn
        c = p + out * (rise * np.sin(np.pi * np.clip(t * 1.12, 0, 1)) ** .9)[:, None] + acr * (run * t ** 1.2)[:, None] + back * (.010 * np.sin(np.pi * np.clip(t * 1.6, 0, 1)))[:, None] + dn * (drop * t ** 1.7)[:, None] + acr * (wave * np.sin(6.0 * t + ph))[:, None]
        dd, ii = front.query(c); h = ((c - S1.V[ii]) * S1.N[ii]).sum(1); c = c + S1.N[ii] * (np.maximum(h, .0008 + .0016 * np.sin(np.pi * t)) - h)[:, None]; c[0] = p - n * .0008; Q.append(c); W.append(w); S.append(sh)
    for a, side, rise, run, drop, cnt in ((-34, -1, .007, .014, .020, 9), (-13, -1, .010, .018, .012, 8), (9, 1, .011, .022, .015, 9), (27, 1, .009, .015, .022, 9), (44, 1, .006, .006, .026, 7), (-49, -1, .005, .005, .026, 7)):      # loose waves
        k = np.nonzero((abs(sa - a) < 5) & (d > 2.5) & (d < 9))[0]; ph = r.uniform(0, 6)
        for i in k[:cnt - 1]: one(P[i], N[i], side, rise * r.uniform(.8, 1.2), run * r.uniform(.8, 1.2), drop * r.uniform(.75, 1.2), r.uniform(.0014, .0024), r.uniform(.45, .80), .0026, ph + r.normal(0, .2))
    k = np.nonzero((abs(sa) < 56) & (d > .5) & (d < 9))[0][:58]      # single hairs
    for i in k: one(P[i], N[i], np.sign(sa[i] - 5 + r.normal(0, 16)), r.uniform(.003, .012), r.uniform(.004, .026), r.uniform(.004, .030), r.uniform(.00022, .00036), r.uniform(.7, 1.3), r.uniform(.0005, .003), r.uniform(0, 6.3))
    return np.array(Q), np.array(W), np.array(S)
def cards(name, G, width, shade, uvcol, mat, root=None, tip=.30, wob=.22, tint=(1, 1, 1)):
    m, k = G.shape[:2]; s = np.linspace(0, 1, k); t = unit(np.gradient(G, axis=1)); n = unit(G - HC); sd = unit(np.cross(t, n + rng.normal(0, wob, (m, 1, 3)))); pr = np.interp(s, [0, .22, .75, 1], [.8, 1, .85, tip])[None].repeat(m, 0)
    if root is not None: pr = pr * (root[:, None] + (1 - root[:, None]) * smooth(0, .5, s)[None])
    w = (np.broadcast_to(width, m)[:, None] * pr)[..., None] * .5; vs = np.stack([G - sd * w, G + sd * w], 2).reshape(-1, 3); i = np.arange(m * k * 2).reshape(m, k, 2); fs = np.stack([i[:, :-1, 0], i[:, :-1, 1], i[:, 1:, 1], i[:, 1:, 0]], -1).reshape(-1, 4)
    c = np.asarray(uvcol)[:, None] / 8; uu = np.stack([np.repeat(c + .006, k, 1), np.repeat(c + .119, k, 1)], 2); flip = rng.random(m) < .5; uu[flip] = uu[flip][..., ::-1]; vv = np.repeat(1 - np.linspace(.01, .99, k)[None, :, None], m, 0).repeat(2, 2); o = mesh_obj(name, vs, fs.tolist(), np.stack([uu, vv], -1).reshape(-1, 2))
    nn = np.cross(sd, t); nn *= np.sign((nn * n).sum(-1, keepdims=True)); N_ = unit(n * .85 + .32 * nn); o.data.normals_split_custom_set_from_vertices(np.repeat(N_, 2, 1).reshape(-1, 3).tolist())
    g = (shade if np.ndim(shade) == 2 else np.asarray(shade)[:, None] * np.linspace(.6, 1.1, k)[None])[..., None] * np.array(tint); ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[np.repeat(g, 2, 1).reshape(-1, 3), np.ones(m * k * 2)].clip(0, 1).astype(np.float32).ravel()); o.data.materials.append(mat); return o
def hair_materials(tmp):   # "longhair" makes the game light it strand by strand, like hers
    n = NT("rt_longhair_curl"); im = n.img(lock_texture(tmp / "lock.png")); c = n.mix(1., im.outputs[0], n("ShaderNodeVertexColor", layer_name="Col").outputs[0], "MULTIPLY"); a = n.math("GREATER_THAN", im.outputs[1], .34)
    card = n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Alpha": a, "Roughness": .7, "Specular IOR Level": .09})); n = NT("rt_hair"); fine = n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n("ShaderNodeVertexColor", layer_name="Col").outputs[0], "Roughness": .6, "Specular IOR Level": .09})); return card, fine
def grow_hair(DV, DF, earT, ez, tmp):
    dens, _ = scalp_masks(DV, earT); dens = dens * smooth(.0015, .0050, earT.query(DV)[0]); S1 = HR.Surf(DV, DF, dens); S1.earT = earT; S1.near = S1.tree = Bare(DV, np.nonzero((DV[:, 2] > ez - .16) & (earT.query(DV)[0] > .002))[0]); card, fine = hair_materials(tmp); out = []
    def clear(G):   # nothing hangs over the ears or down on the forehead, nothing starts under an ear
        p = G[:, 0]; hid = (np.hypot((p[:, 1] - EAR[0]) / ERY, (p[:, 2] - EAR[1]) / ERZ) < 1.06) & (abs(p[:, 0]) > .050); q = G.reshape(-1, 3); d, az, _ = hairline(q); e = np.hypot((q[:, 1] - EAR[0]) / ERY, (q[:, 2] - EAR[1]) / ERZ); bad = ((abs(q[:, 0]) > .066) & (e < .90)) | ((q[:, 1] < -.022) & (q[:, 2] < ez - .036)) | ((d < -9) & (az < 58)) | ((abs(q[:, 0]) > .055) & (q[:, 1] < -.0600) & (q[:, 2] < ez + np.repeat(rng.uniform(-.004, .018, len(G)), G.shape[1]))); return ~bad.reshape(G.shape[:2]).any(1) & ~hid
    P, G, d, up, sb = undercoat(S1, ez, 2100); ok = clear(G) & (sb < .25); P, G, d, up, sb = P[ok], G[ok], d[ok], up[ok], sb[ok]; m = len(P); near = smooth(5, 0, d)
    out.append(cards("hairunder", G, .0062 * (1 - np.maximum(.62 * near, .30 * sb)) * rng.uniform(.8, 1.2, m), .50 * rng.uniform(.7, 1.2, m), np.where(sb > .3, rng.integers(1, 4, m), np.where(near > .5, 3, rng.integers(0, 2, m))) + 4, card, root=np.maximum(.45 + .5 * sb.clip(0, 1), 1 - near)))
    S3 = HR.Surf(DV, DF, np.exp(-((inside(DV)[0] - 1.6) / 3.8) ** 2) * (dens > 0) * smooth(90, 82, hairline(DV)[1]) * (1 + 1.2 * smooth(44, 54, hairline(DV)[1])) * (burn(DV) < .1)); P, N = S3.sample(3600); d = inside(P)[0]; m = len(P); L = rng.uniform(.018, .055, m) * (.40 + .60 * smooth(-1, 3, d))      # the first rows: single fine hairs, uneven, lying back
    G = dodge(settle(S1, HR.grow(S1, P, N, comb(ez, rng.normal(0, .20, m), PART), L, pts=6, lift=.20, stiff=.34, minh=.0006 + .0030 * rng.random(m) * smooth(-.5, 3, d), frizz=.07), .0110)); ok = clear(G); w_ = (.0006 + .0032 * smooth(.8, 6, d)) * rng.uniform(.7, 1.3, m); s_ = (1.05 - .30 * smooth(-1, 4, d)) * rng.uniform(.7, 1.1, m)
    B1 = HR.Surf(DV, DF, burn(DV) ** 1.2); Pb, Nb = B1.sample(3000); mb = len(Pb); Gb = Pb[:, None] + (unit(np.c_[0 * Pb[:, 0], .28 + rng.normal(0, .18, mb), -np.ones(mb)])[:, None] * np.linspace(0, 1, 6)[None, :, None]) * (rng.uniform(.006, .012, mb) * (1 - .45 * smooth(-.082, -.096, Pb[:, 1])))[:, None, None]; j_ = HR.cKDTree(DV).query(Gb)[1]; h_ = ((Gb - DV[j_]) * S1.N[j_]).sum(-1); Gb = Gb + S1.N[j_] * (np.array([-.0004, .0002, .0004, .0005, .0004, .0002])[None] - h_)[..., None]      # sideburns: short real hairs
    out.append(cards("hairfront", G[ok], w_[ok], s_[ok], np.full(ok.sum(), 3), card, root=np.full(ok.sum(), .75))); out.append(cards("hairburn", Gb[:, ::2] if Gb.shape[1] % 2 else Gb[:, [0, 2, 3, 5]], rng.uniform(.00020, .00034, mb), rng.uniform(.018, .042, mb) * (1 + .5 * smooth(-.080, -.094, Pb[:, 1])), np.zeros(mb, int), fine, root=np.full(mb, .8), tip=.12, tint=(1, .72, .58)))
    P, G, i, d, up, sh = locks(S1, ez, .0105, 2440, 13); ok = clear(G) & (d > rng.uniform(-.4, 1.8, len(d))); P, G, d, up, sh = P[ok], G[ok], d[ok], up[ok], sh[ok]; m = len(P); hh = ((G - S1.V[S1.near.query(G)[1]]) ** 2).sum(-1) ** .5; dep = .30 + .70 * smooth(.002, .008 + .007 * up[:, None], hh)      # darker down between the locks
    Gs, ss = side_locks(S1, ez); q_ = (Gs[..., 1:] - EAR) / (ERY, ERZ); k_ = ~((np.hypot(q_[..., 0], q_[..., 1]) < 1.50) & (abs(Gs[..., 0]) > .060) & (Gs[..., 1] < EAR[0] + .012) & (Gs[..., 2] < EAR[1] + .030)).any(1) & ~((Gs[..., 1] < -.018) & (Gs[..., 2] < ez - .034)).any(1); Gs, ss = Gs[k_], ss[k_]; q_ = S1.near.query(Gs)[1]; off_ = (((Gs - S1.V[q_]) * S1.N[q_]).sum(-1) * (abs(Gs[..., 2] - ez + .01) < .045) * (Gs[..., 1] > -.045)).max(1); Gs, ss = Gs[off_ < .0150], ss[off_ < .0150]
    Gw, Gs, ss = Gs[:0], Gs[ss > 0], ss[ss > 0]; wi = np.ones(m + len(Gs)); G, Gs = tidy(G, ez), tidy(Gs, ez); ms = len(Gs); dep = np.r_[dep, np.full((ms, 13), .85) * np.linspace(.6, 1, 13)[None]]; G = np.r_[G, Gs]; G = behind(S1, G, ez); d = np.r_[d, np.full(ms, 20.)]; up = np.r_[up, np.zeros(ms)]; sh = np.r_[sh, ss]; m += ms
    q_ = (G[..., 1:] - EAR) / (ERY, ERZ); k_ = ~(((np.hypot(q_[..., 0], q_[..., 1]) < 1.06) & (abs(G[..., 0]) > .062) & (G[..., 1] < EAR[0] + .010)).any(1) | ((G[..., 1] < -.018) & (G[..., 2] < ez - .036) & (abs(G[..., 0]) > .05)).any(1)); G, dep, wi, d, up, sh = G[k_], dep[k_], wi[k_], d[k_], up[k_], sh[k_]; m = len(G)      # nothing across an ear, no tuft under a lobe
    out.append(cards("hair", G, wi * (.0062 + .0016 * up) * rng.uniform(.7, 1.3, m) * (.55 + .45 * smooth(0, 4, d)), dep * (sh * rng.uniform(.75, 1.15, m))[:, None], np.where((d < rng.uniform(.8, 3.5, m)) | (wi < .5), 3, rng.choice(4, m, p=[.36, .34, .22, .08])) + 4 * (rng.random(m) > .15 + .9 * dep.mean(1)), card, root=np.maximum(.45, smooth(0, 6, d)), tip=.12))
    FG, FW, FS = falling(S1, ez); out.append(cards("hairfall", FG[FW > .001], FW[FW > .001], FS[FW > .001], rng.integers(2, 4, (FW > .001).sum()), card, root=np.full((FW > .001).sum(), .6), tip=.04)); out.append(cards("hairwisp", FG[FW < .001], FW[FW < .001], FS[FW < .001] * .034, np.zeros((FW < .001).sum(), int), fine, root=np.full((FW < .001).sum(), .8), tip=.3, tint=(1, .76, .64)))
    P, G, i, d, up, sh = locks(S1, ez, .0105, 300, 16); G = G + unit(G - HC) * (rng.uniform(.0010, .0050, len(G))[:, None] * np.linspace(0, 1, 16)[None] ** 1.5)[..., None] * up[:, None, None]; G = G + (unit(G - HC) * .0014 + rng.normal(0, .0013, (len(G), 1, 3))) * np.linspace(0, 1, 16)[None, :, None]; G = tidy(dodge(G), ez); ok = clear(G) & ~((abs(G[..., 0]) > .05) & (G[..., 1] < -.028) & (G[..., 2] < ez + .016)).any(1) & (G[..., 2].min(1) > ez + .004); G = G[ok]
    S4 = HR.Surf(DV, DF, np.exp(-((inside(DV)[0] - 1.2) / 2.6) ** 2) * (earT.query(DV)[0] > .004) * smooth(100, 80, hairline(DV)[1])); Pf, Nf = S4.sample(1150); mf = len(Pf); Gf = settle(S1, HR.grow(S1, Pf, Nf, comb(ez, rng.normal(0, .15, mf), PART), rng.uniform(.007, .019, mf), pts=4, lift=.06, stiff=.4, minh=.0008, frizz=.05), .002); Gf = Gf[clear(Gf)]      # baby hairs that blur the edge
    G = np.r_[G[:, np.r_[0:14:2, 15]], Gw[:, np.r_[0:12:2, 11, 12]]]; e_ = unit(np.diff(G, axis=1)); G = G[((e_[:, 1:] * e_[:, :-1]).sum(-1) > .80).all(1) & (((G - G[:, :1]) ** 2).sum(-1).max(1) ** .5 > .025)]; out.append(cards("hairfine", G, .00040, np.full(len(G), .040), np.zeros(len(G), int), fine, tint=(1, .76, .64))); out.append(cards("hairbaby", Gf, .00021, rng.uniform(.7, 1.3, (len(Gf), 1)) * np.array([[.19, .085, .034, .022]]), np.zeros(len(Gf), int), fine, root=np.full(len(Gf), .30), tint=(1, .74, .60)))      # flyaways      # none that bends sharply or curls into a loop
    return out

# ---------------------------------------------------------------- skin
FAIR = np.array([.345, .197, .157]); LIP = np.array([.270, .098, .088])      # linear colours: fair skin, his lips
def skin(tex, ez, uv, face):
    im = Image.open(tex).convert("RGB").resize((64, 64)); a = (np.asarray(im, float).reshape(-1, 3) / 255) ** 2.2; a = a[a[:, 0] > .15]; photo = FAIR / np.median(a, 0)      # brings the base texture to his tone
    n = NT("Skin"); co = n.attr("rest_co", "Vector"); im = n("ShaderNodeTexImage", {"Vector": n("ShaderNodeUVMap", uv_map=uv).outputs[0]}, image=bpy.data.images.load(str(tex), check_existing=True)); base = im.outputs[0]; at = n.attr; M = n.math
    big, mid, fine = n.noise(co, 38, 5), n.noise(co, 230, 4), n.noise(co, 1100, 3, .7)
    c = n("ShaderNodeHueSaturation", {"Saturation": .96, "Value": 1., "Color": base}).outputs[0]; c = n.mix(.55, n.mix(1., c, photo, "MULTIPLY"), FAIR)      # fair, one tone from the face to the hands
    c = n.mix(M("MULTIPLY", n.ramp(big, .35, .7), .22), c, FAIR * (.94, .83, .82)); c = n.mix(M("MULTIPLY", n.ramp(mid, .30, .72), .12), c, FAIR * (1.03, .84, .82)); c = n.mix(M("MULTIPLY", n.ramp(mid, .62, .25), .10), c, FAIR * (1.12, 1.12, 1.10))
    c = n.mix(M("MULTIPLY", at("redness"), .40), c, FAIR * (1.05, .72, .74))
    s = n("ShaderNodeSeparateXYZ", {0: co}).outputs; u = M("ADD", M("DIVIDE", M("ARCTAN2", s[0], M("MULTIPLY", M("SUBTRACT", s[1], float(HC[1])), -1.)), 2 * math.pi), .5); v = M("DIVIDE", M("SUBTRACT", s[2], MZ0), MZ1 - MZ0); uvw = n("ShaderNodeCombineXYZ", {0: u, 1: v, 2: 0.}).outputs[0]
    C, A, H = face; ims = []
    for k, d in (("face_col", np.dstack([C, A])), ("face_rel", np.dstack([H, H, H, np.ones_like(H)]))):
        i_ = bpy.data.images.new(k, MW, MH, alpha=True, float_buffer=True); i_.colorspace_settings.name = "Non-Color"; i_.alpha_mode = "CHANNEL_PACKED"; i_.pixels.foreach_set(d.astype(np.float32).ravel()); i_.pack(); ims.append(n("ShaderNodeTexImage", {"Vector": uvw}, image=i_, extension="EXTEND", interpolation="Cubic" if k == "face_rel" else "Linear"))
    ins = M("MULTIPLY", M("GREATER_THAN", v, .002), M("LESS_THAN", v, .998)); c = n.mix(M("MULTIPLY", ims[0].outputs[1], ins), c, ims[0].outputs[0])
    c = n.mix(M("MULTIPLY", at("liptint"), .62), c, LIP); c = n.mix(M("MULTIPLY", at("mouthin"), .94), c, (.050, .012, .011)); c = n.mix(M("MULTIPLY", at("hairshade"), n.ramp(fine, .2, .7, .86, .97)), c, (.015, .010, .0072))
    warp = n("ShaderNodeVectorMath", {0: co, 1: n.scale(n.noise(co, 500, 2, out=1), (.0012,)*3)}, operation="ADD").outputs[0]; pore = n("ShaderNodeTexVoronoi", {"Vector": warp, "Scale": 820}).outputs[0]; lum = n("ShaderNodeRGBToBW", {0: base}).outputs[0]
    body_ = n.ramp(s[2], 1.60, 1.56); nr = n.bump(M("MULTIPLY", lum, body_), .0022, .4); nr = n.bump(n.noise(co, 120, 4, .55), .0005, .22, nr); nr = n.bump(n.ramp(pore, 0, .45), .00022, .7, nr); nr = n.bump(M("MULTIPLY", ims[1].outputs[0], ins), .001, 1., nr)
    return n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .5, "Normal": nr}))
def paint(V, ez, noseT, mouthC, lips, ears, R, eyeC):
    P = V * 1000; g = lambda c, r: sum(np.exp(-(((P - np.array(c) * [s, 1, 1]) / np.array(r)) ** 2).sum(1)) for s in ((1, -1) if c[0] else (1,))); e = ez * 1000; nt = noseT * 1000
    red = .8 * ears
    k = np.nonzero((abs(P[:, 0]) < 32) & (abs(P[:, 2] - 1660) < 14) & (P[:, 1] < -118))[0]; q = P[k][:, [0, 2]]; nb = HR.cKDTree(q).query_ball_point(q, 3.4); dep = np.array([P[k[i], 1] - P[k[j], 1].min() for i, j in enumerate(nb)]); mi = np.zeros(len(P)); mi[k] = smooth(5.5, 8.5, dep) * smooth(31, 28, abs(P[k, 0]))      # whatever lies behind the lips
    return dict(mouthin=mi, redness=red, nostril=nostrils(P))
def nostrils(P):   # points of the nose that look into its own hollow
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    o = np.zeros(len(P))
    if not NOSE: return o
    b = NOSE["tree"]; N = NOSE["N"]; k = np.nonzero((abs(P[:, 0]) < 17) & (P[:, 2] > 1672) & (P[:, 2] < 1704) & (P[:, 1] < -138))[0]; r = np.random.default_rng(3)
    for i in k: n = Vector(N[i].tolist()); p = Vector(P[i].tolist()); hit = [b.ray_cast(p + n * .15, (n + Vector(r.normal(0, .45, 3).tolist())).normalized(), 11.)[0] is not None for _ in range(12)]; o[i] = smooth(.42, .80, np.mean(hit))
    return o
NOSE = {}
def repack_uv(o, eye_z, wrist):
    """second UV map in which the head gets most of the texture: hidden skin has already been cut away"""
    me = o.data; old = me.uv_layers.active; nl = len(me.loops); uv = np.empty(nl * 2, np.float32); old.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); vi = np.empty(nl, int); me.loops.foreach_get("vertex_index", vi); key = {}; par = list(range(nl))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    pol = [(p.loop_start, p.loop_total) for p in me.polygons]; seen = {}
    for s, t in pol:
        for l in range(s + 1, s + t): par[find(l)] = find(s)
        for l in range(s, s + t):
            m_ = s + (l - s + 1) % t; a, b = (l, m_) if vi[l] < vi[m_] else (m_, l); k = (vi[a], vi[b])
            if k in seen:
                c_, d_ = seen[k]
                if abs(uv[a] - uv[c_]).max() < 4e-4 and abs(uv[b] - uv[d_]).max() < 4e-4: par[find(a)] = find(c_)
            else: seen[k] = (a, b)
    cl = {}
    for l in range(nl): cl.setdefault((find(l), vi[l]), []).append(l)
    for ls in cl.values():      # subdivision leaves corners a hair apart: weld them so the packer keeps whole islands
        while ls: g_ = [l for l in ls if abs(uv[l] - uv[ls[0]]).max() < 4e-4]; uv[g_] = uv[g_].mean(0); ls = [l for l in ls if l not in g_]
    isl = np.array([find(l) for l in range(nl)]); c = coords(me); new = me.uv_layers.new(name="bake", do_init=True); out = uv.copy(); a2, a3 = {}, {}
    for (s, t), p in zip(pol, me.polygons):
        q = uv[s:s + t]; a2[isl[s]] = a2.get(isl[s], 0) + abs(np.dot(q[:, 0], np.roll(q[:, 1], 1)) - np.dot(q[:, 1], np.roll(q[:, 0], 1))) / 2; a3[isl[s]] = a3.get(isl[s], 0) + p.area
    for i in np.unique(isl): m = isl == i; w = c[vi[m]]; k = (2.8 if m.sum() > 7000 else .35) if w[:, 2].mean() > eye_z - .16 else .85 if abs(w[:, 0]).mean() > .3 else .55; f = k * (a3[i] / max(a2[i], 1e-12)) ** .5; cc = uv[m].mean(0); out[m] = (uv[m] - cc) * f + cc
    print('## uv islands', [(int((isl == i).sum()), c[vi[isl == i]].mean(0).round(2).tolist()) for i in np.unique(isl)][:14], flush=True)
    new.data.foreach_set("uv", out.ravel()); me.uv_layers.active = new; new.active_render = True; name = old.name
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=.004); bpy.ops.object.mode_set(mode="OBJECT"); return name

def ball(c, r, n=10):
    u, w = np.meshgrid(np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(0, np.pi, n // 2 + 2)); P = np.stack([np.sin(w) * np.cos(u), -np.cos(w), np.sin(w) * np.sin(u)], -1).reshape(-1, 3) * r + c; m = n // 2 + 2; i = np.arange(m * n).reshape(m, n); j = np.roll(i, -1, 1); return P, np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4).tolist()

# ---------------------------------------------------------------- tunic: natural shoulders, split neck with piping, buttons, woven bands that run all the way round
def slim(c, V, faces, B0, waist, aw, at, blur):
    """pull the garment in to a set distance from the body, tight over the shoulder and easier lower down"""
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    b = BVHTree.FromPolygons([tuple(q) for q in V.tolist()], faces); cz = B0["clavicle.L"][2]; q, nn, d = [], [], []
    for p in c: h = b.find_nearest(Vector(p.tolist())); q.append(h[0][:]); nn.append(h[1][:]); d.append(h[3])
    q, nn, d = np.array(q), np.array(nn), np.array(d); sgn = np.sign(((c - q) * nn).sum(1)); tor = .009 + .026 * smooth(cz - .02, waist + .06, c[:, 2]); arm = .0062 + .0085 * smooth(.35, 1.2, at); cap = tor * (1 - aw) + arm * aw
    want = np.minimum(np.where(sgn > 0, d, 0), cap); want = np.maximum(want, .0055); new = q + nn * want[:, None]; mv = (new - c) * np.maximum(smooth(waist - .02, waist + .12, c[:, 2]), aw)[:, None]; return c + blur(mv, 5)
def straight(c, cen, waist, tor, shorts=False):
    """the shirt falls straight from the shoulder blades instead of flaring over the seat; the shorts under it give way as much"""
    x, y, z = c.T.copy(); cy = cen[1]; w = smooth(waist + .10, waist - .10, z) * tor
    if shorts: w = np.maximum(smooth(waist + .06, waist - .16, z) * smooth(waist - .52, waist - .34, z), .38 * smooth(waist - .10, waist - .30, z))
    k = 1.06 if shorts else 1.; x = x * (1 - .145 * k * w); back = y > cy; y = np.where(back, cy + (y - cy) * (1 - .36 * k * w), cy + (y - cy) * (1 - .13 * k * w)); return np.c_[x, y, z]
def caps(c, k, rad, per, B0, blur):   # narrower shoulders: the cloth over the outside of the shoulder joint drawn in by a finger's breadth
    w = np.zeros(len(c))
    for s, sg in (("L", 1), ("R", -1)):
        u = B0[f"lowerarm01.{s}"] - B0[f"upperarm01.{s}"]; u = u / np.linalg.norm(u); e = np.array([sg, 0, .35]) - u * (np.array([sg, 0, .35]) @ u); e /= np.linalg.norm(e); m = c[:, 0] * sg > 0; w[m] = (smooth(-.05, .65, per @ e / rad.clip(1e-4)) * smooth(-.50, -.05, k) * smooth(.85, .25, k) * (rad > 0))[m]
    return c - per / rad.clip(1e-4)[:, None] * (.0115 * blur(w[:, None], 4))
def finer(o, armt, B0):   # twice the points over the shoulders and sleeves, on a rounded surface: no corners in the outline
    c = coords(o.data); k = armt(c)[0]; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); ok = (c[:, 2] > B0["clavicle.L"][2] - .075) | (k > -.3) & (k < 1.6); ed = [e for e in bm.edges if ok[e.verts[0].index] and ok[e.verts[1].index]]
    bmesh.ops.subdivide_edges(bm, edges=ed, cuts=1, smooth=1., smooth_falloff="SMOOTH", use_grid_fill=True); bm.to_mesh(o.data); bm.free(); print("## finer", len(c), len(o.data.vertices), flush=True)
def even_weights(o, w, blur):   # bones let go of the cloth gradually, so a hem bends in a curve and not in steps; w: how much, for each point
    W = np.zeros((len(w), len(o.vertex_groups)))
    for v in o.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W /= W.sum(1, keepdims=True).clip(1e-6); W = W + (blur(W, 9) - W) * .75 * w[:, None]; k = np.sort(W, 1)[:, -4][:, None]; W = np.where(W >= k, W, 0); W /= W.sum(1, keepdims=True)
    for i in np.nonzero(w > .01)[0]:
        for g in list(o.data.vertices[int(i)].groups): o.vertex_groups[g.group].remove([int(i)])
        for g in np.nonzero(W[i] > .002)[0]: o.vertex_groups[int(g)].add([int(i)], float(W[i, g]), "REPLACE")
def socks(c, sock, V, faces, ank, blur):   # the cuff stands a little clear of the leg all the way round
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    b = BVHTree.FromPolygons([tuple(q) for q in V.tolist()], faces); c = c.astype(float).copy()
    for _ in range(4):
        mv = np.zeros_like(c)
        for i in np.nonzero(sock & (c[:, 2] > ank))[0]: h = b.find_nearest(Vector(c[i].tolist())); n = np.array(h[1]); n[2] = 0; n /= max(np.linalg.norm(n), 1e-6); mv[i] = n * max(0, .0042 * smooth(ank, ank + .03, c[i, 2]) - (c[i] - np.array(h[0])) @ np.array(h[1]))
        c += np.maximum(abs(mv), abs(blur(mv, 2))) * np.sign(blur(mv, 2) + mv)
    return c
def split_neck(o, cz, midy):
    zb, zt, w = cz - .088, cz + .075, .070; bm = bmesh.new(); bm.from_mesh(o.data)
    front = lambda: [f for f in bm.faces if f.calc_center_median().y < midy and abs(f.calc_center_median().x) < .11 and f.calc_center_median().z > zb - .03]
    for co, no in (((0, 0, 0), (1, 0, 0)), ((0, 0, zb), (-(zt - zb), 0, w)), ((0, 0, zb), ((zt - zb), 0, w))):
        fs = front(); bmesh.ops.bisect_plane(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), plane_co=co, plane_no=no)
    k = (zt - zb) / w; dead = [f for f in front() if f.calc_center_median().z > zb + abs(f.calc_center_median().x) * k]; bmesh.ops.delete(bm, geom=dead, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context="VERTS"); bm.to_mesh(o.data); bm.free(); return zb
def neck_loop(o, cz, V, faces):
    bm = bmesh.new(); bm.from_mesh(o.data); ed = [e for e in bm.edges if e.is_boundary and all(v.co.z > cz - .13 and abs(v.co.x) < .13 for v in e.verts)]; nb = {}
    for e in ed: a, b = e.verts; nb.setdefault(a.index, []).append(b.index); nb.setdefault(b.index, []).append(a.index)
    pos = {v.index: np.array(v.co[:]) for v in bm.verts if v.index in nb}; bm.free(); st = min(pos, key=lambda i: pos[i][2] + 5 * abs(pos[i][0])); seen, cur, out = {st}, st, [st]
    while True:
        nx = [j for j in nb[cur] if j not in seen]
        if not nx: break
        cur = nx[0]; seen.add(cur); out.append(cur)
    p = np.array([pos[i] for i in out]); p0 = p.copy(); keep = smooth(.030, .070, p[:, 2] - p[:, 2].min())[:, None]
    for _ in range(40): p = p + keep * .5 * ((np.roll(p, 1, 0) + np.roll(p, -1, 0)) / 2 - p)      # iron the neckline, keep the sharp point of the slit
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    bv = BVHTree.FromPolygons([tuple(q) for q in V.tolist()], faces)
    for _ in range(9):     # stand clear of the skin all the way round
        push = np.zeros_like(p)
        for k, a in enumerate(p): h = bv.find_nearest(Vector(a.tolist())); d = (a - np.array(h[0])) @ np.array(h[1]); push[k] = np.array(h[1]) * (max(0, .0062 - d) - max(0, d - .0090) * float(smooth(cz + .012, cz + .035, a[2])))
        p = p + (push + np.roll(push, 1, 0) + np.roll(push, -1, 0)) / 3 * np.where(np.linalg.norm(push, axis=1) > 0, 1.3, 1)[:, None]
    c = coords(o.data).astype(float); d_, i_ = HR.cKDTree(p0).query(c); w_ = np.where(d_ < 1e-5, 1, smooth(.030, .002, d_) * .9); c = c + (p - p0)[i_] * w_[:, None]; e_ = np.array([q.vertices[:] for q in o.data.edges]); dg = np.bincount(e_.ravel(), minlength=len(c))[:, None].clip(1); near = (smooth(.050, .024, d_) * (d_ > 1e-5) * smooth(.035, .070, c[:, 2] - p0[:, 2].min()))[:, None]; near_ = np.nonzero(near[:, 0] > 0)[0]
    for _ in range(12):     # the cloth beside the piping is ironed flat too, and stays off the skin
        a_ = np.zeros_like(c); np.add.at(a_, e_[:, 0], c[e_[:, 1]]); np.add.at(a_, e_[:, 1], c[e_[:, 0]]); c = c + (a_ / dg - c) * .6 * near
        for k in near_: h = bv.find_nearest(Vector(c[k].tolist())); d = (c[k] - np.array(h[0])) @ np.array(h[1]); c[k] += np.array(h[1]) * max(0, .0056 - d)
    o.data.vertices.foreach_set("co", c.astype(np.float32).ravel()); o.data.update(); print('## neck loop', len(p), p.round(3).tolist()[::6], flush=True); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[p, p[:1]], axis=0), axis=1))]; u = np.linspace(0, L[-1], 120, endpoint=False); return np.stack([np.interp(u, L, np.r_[p[:, k], p[:1, k]]) for k in range(3)], 1)
DUMP = os.environ.get('TUNIC_DUMP', ''); ZB, TCELLS, ACELLS, CELL, ABAND = .115, 32, 11, .033, .175
def tunic_attrs(o, B0, waist, cen, armw):
    c = coords(o.data); sl = armw(o, 3); at = np.zeros(len(c)); sl2 = np.zeros(len(c)); ac, as_ = np.zeros(len(c)), np.zeros(len(c))
    for s, sg in (("L", 1), ("R", -1)):
        a, b = B0[f"upperarm01.{s}"], B0[f"lowerarm01.{s}"]; u = b - a; L = np.linalg.norm(u); ax = u / L; m = c[:, 0] * sg > 0; d = c - a; k = d @ ax; e1 = np.array([0, -1., 0]); e1 = e1 - ax * (e1 @ ax); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); an = np.arctan2(d @ e2, d @ e1); at[m] = k[m]; ac[m] = np.cos(an)[m]; as_[m] = np.sin(an)[m] * sg
        # the armhole as a smooth curve round the arm; the woven band runs parallel to it at a set distance
        q = m & (sl > .12) & (sl < .88) & (abs(k) < .16); tb, kb, wb = [], [], []
        for t0 in np.linspace(-np.pi, np.pi, 30, endpoint=False):     # where the cloth turns from body to sleeve, direction by direction
            w = q * np.exp(-((np.angle(np.exp(1j * (an - t0)))) / .16) ** 2)
            if w.sum() > .8: u1 = np.c_[np.ones(len(sl)), sl - .5]; g_ = np.linalg.solve((u1 * w[:, None]).T @ u1 + np.diag([1e-3, 2e-2]), (u1 * w[:, None]).T @ k); tb.append(t0); kb.append(np.clip(g_[0], -.03, .09)); wb.append(min(w.sum(), 4))
        tb, kb, wb = map(np.array, (tb, kb, wb)); f_ = lambda a_: np.stack([1 + 0 * a_] + [h(n_ * a_) for n_ in (1, 2, 3) for h in (np.cos, np.sin)], 1); co_ = np.linalg.solve((f_(tb) * wb[:, None]).T @ f_(tb) + np.diag([0, .1, .1, .5, .5, 1.5, 1.5]), (f_(tb) * wb[:, None]).T @ kb); seam = f_(an) @ co_ + .004; seam = np.where(seam > .008, .008 + .010 * np.tanh((seam - .008) / .010), seam); print("## armhole", list(zip(np.degrees(tb).round().astype(int).tolist(), (kb * 1000).round().astype(int).tolist(), ((f_(tb) @ co_) * 1000).round().astype(int).tolist())), flush=True)
        if DUMP: np.savez(DUMP + s + ".npz", c=c[m], k=k[m], sl=sl[m], an=an[m], seam=seam[m])
        at[m] = (k - seam)[m] - .0335; sl2[m] = np.where(sl > .22, np.clip(.38 + (k - seam) / .04, 0, 1), 0)[m]
    q = (abs(c[:, 2] - waist - ZB) < .05) & (sl < .3); th = np.arctan2(c[:, 0], -(c[:, 1] - cen[1])); r = np.hypot(c[:, 0], c[:, 1] - cen[1]); g = np.linspace(-np.pi, np.pi, 73); rr = np.array([np.median(r[q & (abs((th - t + np.pi) % (2 * np.pi) - np.pi) < .2)]) for t in g]); P = np.c_[np.sin(g) * rr, np.cos(g) * rr]; S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; ph = (np.interp(th, g, S) / S[-1]) * 2 * np.pi - np.pi
    for k, v in dict(sleeve=sl2, armt=at, ac=ac, as_=as_, tc=np.cos(ph), ts=np.sin(ph)).items(): set_attr(o.data, k, v)
def tunic(n, co, big, slub, ed, fold, waist, cen, zbot):
    M = n.math; s = n("ShaderNodeSeparateXYZ", {0: co}).outputs; ed = M("MULTIPLY", ed, M("LESS_THAN", s[2], float(zbot) - .02)); c = n.mix(n.ramp(big, .3, .7), (.074, .0006, .0036), (.112, .0010, .0055)); c = n.mix(n.ramp(slub, .8, 1.25, 0, .25), c, (.18, .004, .010)); wv = M("SUBTRACT", M("MULTIPLY", n.noise(n.scale(co, (90, 90, 520)), 1, 2), 4.), 2.); c = n.mix(n.ramp(wv, -1, 1, .10, 0), c, (.095, .0015, .005))
    isS = M("GREATER_THAN", n.attr("sleeve"), .38); isT = M("SUBTRACT", 1., isS); pick = lambda a, b: M("ADD", M("MULTIPLY", a, isS), M("MULTIPLY", b, isT)); an = lambda y, x, k: M("MULTIPLY", M("ARCTAN2", n.attr(y), n.attr(x)), k / (2 * math.pi))
    u = pick(an("as_", "ac", ACELLS), an("ts", "tc", TCELLS)); v = pick(M("DIVIDE", M("SUBTRACT", n.attr("armt"), 0.), CELL), M("DIVIDE", M("SUBTRACT", s[2], waist + ZB), CELL)); hh = pick(.92, 1.02); av = M("ABSOLUTE", v); top_ = M("ADD", M("MULTIPLY", n.attr("ac"), -.07), M("MULTIPLY", n.attr("as_"), -.9976)); win = M("MAXIMUM", isT, M("GREATER_THAN", top_, -.42)); bd = M("MULTIPLY", M("LESS_THAN", av, hh), win)
    K = 9.; U, W_ = M("ADD", M("MULTIPLY", u, K), 900.), M("ADD", M("MULTIPLY", v, K), 90.); uq, vq = M("DIVIDE", M("ADD", M("FLOOR", U), .5), K), M("DIVIDE", M("ADD", M("FLOOR", W_), .5), K); row = M("MULTIPLY", M("FLOOR", vq), .5); X = M("ABSOLUTE", M("SUBTRACT", M("FRACT", M("ADD", uq, row)), .5)); Z = M("ABSOLUTE", M("SUBTRACT", M("FRACT", vq), .5)); lt = lambda a, b: M("LESS_THAN", a, b); AND = lambda a, b: M("MULTIPLY", a, b)
    cross = M("MAXIMUM", AND(lt(X, .08), lt(Z, .36)), AND(lt(Z, .08), lt(X, .30))); white = M("MAXIMUM", AND(AND(M("GREATER_THAN", X, .36), lt(Z, .36)), lt(M("ABSOLUTE", M("SUBTRACT", Z, .20)), .19)), AND(lt(M("ABSOLUTE", M("SUBTRACT", X, .20)), .06), M("GREATER_THAN", Z, .28)))
    fu, fv = M("ABSOLUTE", M("SUBTRACT", M("FRACT", U), .5)), M("FRACT", W_); st = M("FRACT", M("ADD", fv, M("MULTIPLY", fu, .9))); h = M("MULTIPLY", M("SINE", M("MULTIPLY", st, math.pi)), n.ramp(fu, .50, .30)); r_ = n.noise(co, 420, 2)
    b = n.mix(n.ramp(r_, .3, .7), (.40, .270, .150), (.54, .385, .235)); b = n.mix(white, b, (.80, .745, .66)); b = n.mix(cross, b, (.50, .020, .150)); tooth = M("ABSOLUTE", M("SUBTRACT", M("FRACT", M("DIVIDE", U, 2.)), .5)); dark = M("GREATER_THAN", M("ADD", av, M("MULTIPLY", tooth, .16)), M("SUBTRACT", hh, .08)); b = n.mix(dark, b, (.045, .026, .018)); b = n.mix(n.ramp(h, .55, 0, 0, .50), b, (.10, .05, .03)); c = n.mix(bd, c, b)
    pipe = M("MULTIPLY", M("LESS_THAN", M("ABSOLUTE", M("SUBTRACT", av, M("ADD", hh, .055))), .055), win); pipe = M("MAXIMUM", pipe, M("MULTIPLY", isS, M("MULTIPLY", M("LESS_THAN", M("ABSOLUTE", M("ADD", top_, .44)), .022), M("LESS_THAN", av, M("ADD", hh, .11))))); tan = (.33, .205, .125); front = M("LESS_THAN", s[1], float(cen[1])); low = M("LESS_THAN", s[2], float(zbot) + .004); up = M("GREATER_THAN", s[2], waist + .03); pl = AND(AND(n.ramp(M("ABSOLUTE", M("SUBTRACT", M("ABSOLUTE", s[0]), .0075)), .0024, .0014), low), AND(front, up)); slit = AND(AND(n.ramp(M("ABSOLUTE", s[0]), .0020, .0008), low), AND(front, up)); pip = M("MAXIMUM", M("MAXIMUM", pl, pipe), ed)
    # drawn folds: rings that crowd the inside of the elbow, upright ones under and over the belt, slanting ones from the armpit
    ridge = lambda v_, lo, hi: n.ramp(M("ABSOLUTE", M("SUBTRACT", v_, .5)), hi, lo); sq = lambda v_, m_, w_: M("EXPONENT", M("MULTIPLY", M("POWER", M("ABSOLUTE", M("DIVIDE", M("SUBTRACT", v_, m_), w_)), 2.), -1.)); sleeve_ = n.ramp(n.attr("sleeve"), .5, .9); body_ = M("SUBTRACT", 1., sleeve_); plain = M("SUBTRACT", 1., bd)
    wob = n.noise(co, 9, 2, .5); rings = M("ADD", M("MULTIPLY", M("SINE", M("ADD", M("ADD", M("MULTIPLY", n.attr("armt"), 230.), M("MULTIPLY", wob, 22.)), M("MULTIPLY", n.attr("as_"), 2.6))), .5), .5)
    f1 = M("MULTIPLY", M("MULTIPLY", rings, sleeve_), M("ADD", M("MULTIPLY", sq(n.attr("armt"), .215, .055), M("ADD", .55, M("MULTIPLY", n.attr("ac"), .35))), M("MULTIPLY", sq(n.attr("armt"), .43, .045), .45)))
    f2 = M("MULTIPLY", M("MULTIPLY", ridge(n.noise(n.scale(co, (34, 34, 5)), 1, 1.5, .4), .0, .13), body_), M("ADD", sq(s[2], waist + ZB - .075, .060), M("MULTIPLY", sq(s[2], waist + ZB + .075, .045), .75)))
    sx = M("ABSOLUTE", s[0]); dg = n("ShaderNodeCombineXYZ", {0: M("ADD", sx, M("MULTIPLY", s[2], -.75)), 1: M("MULTIPLY", s[1], .4), 2: M("MULTIPLY", M("ADD", s[2], M("MULTIPLY", sx, .75)), .16)}).outputs[0]
    f3 = M("MULTIPLY", M("MULTIPLY", ridge(n.noise(dg, 30, 1.5, .4), .0, .13), body_), M("MULTIPLY", sq(sx, .150, .060), sq(s[2], waist + .235, .085)))
    creases = M("MULTIPLY", M("ADD", M("ADD", f1, f2), f3), plain); c = n.mix(n.ramp(creases, .12, .85, 0, .62), c, (.040, .0004, .0024))
    c = n.mix(pip, c, tan); c = n.mix(slit, c, (.07, .006, .010)); fold = M("SUBTRACT", fold, M("MULTIPLY", creases, 1.15)); bump = n.bump(slub, .0006, .5, n.bump(n.noise(n.scale(co, (150, 150, 34)), 1, 3, .6), .0030, .55, n.bump(n.noise(n.scale(co, (17, 17, 26)), 1, 3, .5), .010, .45, n.bump(fold, .015, .55)))); bump = n.bump(M("MULTIPLY", h, bd), .0016, .8, bump); bump = n.bump(pip, .0016, .7, bump); return c, bump, .92

def hang(o, ez):   # hair hangs from the head; the last few centimetres at the nape and behind the ears half follow the neck, so they lag softly when he turns
    c = coords(o.data); w = .38 * smooth(ez - .030, ez - .100, c[:, 2]); h, k = (o.vertex_groups.get(n) or o.vertex_groups.new(name=n) for n in ("head", "neck02"))
    for i, x in enumerate(w.tolist()):
        h.add([i], 1 - x, "REPLACE")
        if x > .004: k.add([i], x, "REPLACE")
def cap_mesh(body, thr=.86):
    """a thin dark shell over the scalp so nothing pale shows between the locks"""
    c = coords(body.data).astype(float); az_ = hairline(c)[1]; hl_ = np.maximum(inside(c)[0] - 9.5, hairline(c)[0] - 18) - 6 * smooth(46, 56, az_) * smooth(86, 74, az_); a = np.array([d.value for d in body.data.attributes["hairshade"].data]); nn = np.empty(len(c) * 3, np.float32); body.data.vertices.foreach_get("normal", nn); nn = nn.reshape(-1, 3); f = [p.vertices[:] for p in body.data.polygons if (a[list(p.vertices)] > thr).all() and hl_[list(p.vertices)].min() > 0]; ids = np.unique(np.concatenate(f)); m = {int(v): i for i, v in enumerate(ids)}
    o = mesh_obj("haircap", c[ids] + nn[ids] * .0010, [[m[v] for v in q] for q in f]); ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); r = np.random.default_rng(3).uniform(.7, 1.1, len(ids))[:, None]; ca.data.foreach_set("color", np.c_[np.array([[.0080, .0057, .0044]]) * r, np.ones(len(r))].astype(np.float32).ravel()); o.data.materials.append(bpy.data.materials["rt_hair"]); return o

def level_hem(o, cen, zlow):
    """even out the lower edge: the garment was cut along uneven rows of faces"""
    bm = bmesh.new(); bm.from_mesh(o.data); b = np.array([v.is_boundary for v in bm.verts]); bm.free(); c = coords(o.data).astype(float); th = np.arctan2(c[:, 0] - cen[0], -(c[:, 1] - cen[1])); q = b & (c[:, 2] < zlow + .045) & (np.hypot(c[:, 0], c[:, 1] - cen[1]) < .26); print("## hem", int(q.sum()), c[q, 2].min().round(3), c[q, 2].max().round(3), flush=True)
    i = np.argsort(th[q]); a, z = th[q][i], c[q, 2][i]; hz = np.interp(th, np.r_[a - 2 * np.pi, a, a + 2 * np.pi], np.r_[z, z, z]); goal = np.median(z) + .003 * np.sin(th * 2 + 1) + .002 * np.sin(th * 5); m = np.hypot(c[:, 0], c[:, 1] - cen[1]) < .26
    c[:, 2] += np.where(m, (goal - hz) * smooth(.09, 0., c[:, 2] - hz), 0); o.data.vertices.foreach_set("co", c.astype(np.float32).ravel()); o.data.update()

# ---------------------------------------------------------------- second pass on the head as it stands (true millimetres): a quiet smile, open deep-set eyes, a defined nose
def polyd(P, L):   # distance to a polyline, and which side (positive = outer / upper side)
    best = np.full(len(P), 1e9); t_ = np.zeros(len(P)); n = len(L) - 1
    for i in range(n):
        a, b = np.array(L[i], float), np.array(L[i + 1], float); u = b - a; k = np.clip((P - a) @ u / (u @ u), 0, 1); d = np.linalg.norm(P - a - k[:, None] * u, axis=1); m = d < best; best[m] = d[m]; t_[m] = (i + k[m]) / n
    return best, t_
FOLD = [(16.5, -158, 1696), (23.5, -154, 1689.5), (30.5, -147, 1680), (36, -140, 1668), (38, -134, 1656)]   # the smile line: nose wing to beside the mouth
def reproportion(P):   # measured against the distance between the eyes: narrower skull and ears, lower crown, slimmer mouth and nose
    x, y, z = P.T.copy(); ax = abs(x); k = .15 * smooth(1650, 1700, z); ax = np.where(ax > 46, 46 + (ax - 46) * (1 - k), ax); z = np.where(z > 1745, 1745 + (z - 1745) * .885, z) + 2.6 * smooth(1710, 1678, z) * smooth(1565, 1600, z)
    mo = np.exp(-(np.maximum(abs(z - 1654.6) - 7, 0) / 6) ** 2) * smooth(44, 28, ax) * (y < -128); ax = ax * (1 - .10 * mo)
    no = np.exp(-(np.maximum(abs(z - 1684) - 8, 0) / 7) ** 2) * smooth(27, 17, ax) * (y < -150); ax = ax * (1 - .085 * no); ear = smooth(-84, -74, y) * smooth(-10, -24, y) * smooth(1664, 1676, z) * smooth(1756, 1744, z); ax = np.where(ax > 65, 65 + (ax - 65) * (1 - .16 * ear), ax); return np.c_[np.sign(x) * ax, y, z]
# half widths of the face seen from the front, in distances between the eyes, at depths below the eye line: a long, lean oval
IPD = 60.6; EYEZ = 1722.
OVAL = np.array([(-1.3, .99), (-1.15, 1.06), (-1.0, 1.105), (-.7, 1.15), (-.3, 1.17), (0, 1.17), (.35, 1.155), (.6, 1.125), (.85, 1.085), (1.05, 1.05), (1.2, 1.015), (1.35, .97), (1.5, .91), (1.62, .80), (1.72, .67), (1.82, .49)])
def oval(P):
    x, y, z = P.T; ax = abs(x); zz = np.arange(1606, 1807, 3.); f = []
    for c in zz: m = (abs(z - c) < 3.2) & (y < np.interp(c, [1606, 1640, 1690], [-92, -66, -58])); f.append(ax[m].max() if m.sum() > 3 else np.nan)
    f = np.array(f); ok = ~np.isnan(f); f = np.interp(zz, zz[ok], f[ok]); t = np.interp((EYEZ - zz) / IPD, *OVAL.T) * IPD
    from scipy.ndimage import gaussian_filter1d as G1
    k = G1(t / f, 1.3, mode="nearest"); k = np.interp(z, zz, k); lo = smooth(1600, 1612, z) * smooth(1812, 1792, z); k = 1 + (k - 1) * lo; h = np.interp(z, zz, f)
    w = smooth(.30, .85, ax / h) * smooth(-26, -64, np.where(z < 1660, y + .30 * (1660 - z), y)); return np.c_[x * (1 + (k - 1) * w), y, z]
MOVES = [((0, -182, 1681), (10, 9, 7), (0, 2.6, 1.6)), ((0, -168, 1674), (13, 12, 6), (0, 0, 2.0)), ((0, -172, 1703), (5, 9, 9), (0, -.9, 0)), ((9.5, -165, 1707), (4.5, 9, 13), (-.9, .4, 0)),      # tip lifted a little, slight bump on a straight bridge
 ((14.5, -161, 1684), (4, 7, 6), (.2, -.5, .6)), ((9.5, -173, 1686), (3, 7, 5), (-.5, .7, 0)),                                          # wings and the crease before them
 ((26, -160, 1739), (22, 14, 6.5), (0, -1.9, -1.2)), ((40, -148, 1735), (12, 12, 6), (.4, -1.2, -1.0)), ((0, -165, 1737), (9, 10, 7), (0, -.7, 0)),      # brow ridge over deep-set eyes
 ((30, -152, 1722), (17, 13, 10), (0, 1.7, 0)), ((13, -154, 1722), (6, 9, 8), (0, 1.1, 0)),                                              # the lids go back with the eyeballs
 ((30.5, -151, 1729.6), (13, 9, 3.6), (0, -.2, 3.5)), ((31, -150, 1712.8), (17, 9, 4.2), (0, -.3, .2)), ((47, -141, 1721), (7, 9, 5), (.3, 0, -.6)),      # upper lid clears the pupil, outer corners slope a little
 ((50, -122, 1698), (13, 16, 9), (.8, -1.5, .6)), ((46, -124, 1668), (13, 18, 14), (-.4, 1.8, 0)),                                         # cheekbones, flat lean cheeks under them
 ((0, -165, 1661), (17, 10, 3.4), (0, .8, -1.2)), ((0, -164, 1642), (17, 10, 4), (0, .5, 1.7)), ((0, -159, 1635), (14, 9, 5), (0, .9, .6)),      # lips a little thinner, dip above the chin
 ((0, -160, 1617), (13, 13, 9), (0, -1.6, 0)), ((0, -128, 1600), (30, 24, 10), (0, 0, 4.6)), ((0, -104, 1598), (30, 22, 13), (0, 1.0, 3.2)), ((36, -92, 1614), (16, 26, 11), (-.5, 1.0, 2.2))]      # chin forward, nothing hangs under it
JAW = [((58, -62, 1650), (16, 24, 13), (.6, 0, -7.0)), ((56, -68, 1642), (15, 25, 10), (8.4, 0, 0)), ((44, -98, 1630), (15, 24, 10), (4.4, 0, -1.5)), ((63, -58, 1665), (12, 26, 10), (-3.6, 0, 0)), ((60, -46, 1677), (12, 16, 7), (2.4, 0, 0))]      # the corner of the jaw sits at the height of the lower lip
CREASE = [(17.5, -158, 1690), (23.5, -154, 1683.5), (30, -148, 1674), (35, -141, 1663), (37.5, -135, 1652)]
def bumps(P, L, up=False):
    D = np.zeros_like(P); L = [((c[0], c[1], UPZ(c[2])), r, d) for c, r, d in L] if up else L
    for c, r, d in L:
        for sg in ((1, -1) if c[0] else (1,)): D += np.exp(-(((P - np.array(c) * [sg, 1, 1]) / np.array(r)) ** 2).sum(1))[:, None] * np.array(d) * [sg, 1, 1]
    return D
SIDE = np.array([(1618, 45), (1626, 50.5), (1632, 54.4), (1638, 57.6), (1644, 60.1), (1650, 61.8), (1658, 63), (1671, 63.8), (1684, 64.3), (1698, 65.5)])      # half width of the jaw by height
def even(P):   # one calm line from the ear to the corner of the jaw: the few vertices there lie on a smooth surface, without dent or bulge
    x, y, z = P.T; ax = abs(x); t = np.interp(z, *SIDE.T) - np.interp(z, [1630, 1670], [6.2, 4.2]) * (np.maximum(-74 - y, 0) / 26) ** 2 - 1.2 * (np.maximum(y + 60, 0) / 20) ** 2; e = ax - t
    g = smooth(-107, -94, y) * smooth(-32, -46, y) * smooth(1620, 1630, z) * smooth(1692, 1676, z) * smooth(8.5, 6, abs(e)) * np.where((z > 1671) & (e > 1.5), 0, 1) * (ax > 40); P = P.copy(); P[:, 0] -= np.sign(x) * e * .92 * g; return P
def fold(P, L, depth, rise, wide=3.6):   # a soft line from the nose wing down beside the mouth: a groove, and the cheek standing a little proud of it
    s = np.where(P[:, 0] < 0, -1., 1.); Q = np.c_[abs(P[:, 0]), P[:, 1:]]; d, t = polyd(Q, L); out = np.array([.62, -.72, .30]) * np.c_[s, 1 + 0 * s, 1 + 0 * s]; side = Q[:, 0] - np.interp(-Q[:, 2], [-l[2] for l in L], [l[0] for l in L]); en = smooth(-.02, .15, t) * smooth(1.02, .7, t)
    return (en * (-depth * np.exp(-(d / wide) ** 2) * (1.25 - .6 * t) + rise * np.exp(-((side - 8) / 6) ** 2 - (np.maximum(d - 14, 0) / 4) ** 2) * (side > 0)) * (Q[:, 1] < -118))[:, None] * out
def resculpt(V, sel):
    sel = V[:, 2] > 1.55; P = reproportion(V[sel] * 1000); P = P + bumps(P, MOVES); P = oval(P); P = even(P + bumps(P, JAW)); P = P + fold(P, CREASE, .7, .5); V = V.copy(); V[sel] = P / 1000; V = V + face_units(REST, V.shape); V[sel] = fourth(third(refine(V[sel] * 1000))) / 1000; return meet(V)
NOSE_LINE = np.array([(1678, -177.5), (1682, -182.6), (1686, -184.6), (1690, -184.4), (1696, -182.2), (1704, -177.8), (1712, -172.6), (1720, -167.4), (1726, -164.8), (1734, -164.6)])      # his profile from under the tip to between the brows: long and straight, the tip looks a little down
def refine(P):   # second round of measuring, against the front views in daylight and the close three-quarter one
    x, y, z = P.T.copy(); s = np.sign(x); ax = abs(x); fr = smooth(-118, -130, y)
    # lips a quarter thinner, level at rest
    zl = CLOSED0(x); w = np.exp(-(np.maximum(abs(z - zl) - 7, 0) / 5) ** 2) * smooth(36, 26, ax) * smooth(-134, -141, y); z = z - (z - zl) * .24 * w
    # nose: bridge filled to a straight line, tip lower, wings wider
    z = z - 2.6 * np.exp(-(x / 9) ** 2 - ((z - 1682) / 7) ** 2) * smooth(-158, -168, y) - 1.2 * np.exp(-((ax - 13) / 6) ** 2 - ((z - 1681) / 6) ** 2) * smooth(-148, -156, y)
    m = (ax < 3) & (y < -140); zs = np.arange(1676, 1737, 2.); f = np.array([y[m & (abs(z - c) < 2.6)].min() if (m & (abs(z - c) < 2.6)).any() else np.nan for c in zs]); ok = ~np.isnan(f); f = np.interp(zs, zs[ok], f[ok])
    dy = np.interp(z, NOSE_LINE[:, 0], NOSE_LINE[:, 1]) - np.interp(z, zs, f); y = y + dy * np.exp(-(ax / np.interp(z, [1684, 1700, 1722], [9., 8.5, 9.5])) ** 2) * smooth(1674, 1680, z) * smooth(1737, 1728, z) * smooth(-138, -150, y)
    q = np.exp(-((z - 1684) / 8) ** 2) * smooth(-142, -152, y) * smooth(7, 13, ax) * smooth(30, 21, ax); ax = ax + 2.3 * q
    y = y + smooth(-150, -160, y) * (.5 * np.exp(-((ax - 9.5) / 3.6) ** 2 - ((z - 1689) / 7) ** 2) + .8 * np.exp(-((ax - 11.5) / 2.8) ** 2 - ((z - 1681) / 5) ** 2)) + .8 * smooth(-166, -174, y) * smooth(3, 8, ax) * np.exp(-((z - 1682) / 8) ** 2); ax = ax - .5 * np.exp(-((ax - 9) / 4.5) ** 2 - ((z - 1705) / 14) ** 2) * smooth(-150, -158, y)      # tip and wings stand apart, a high ridge
    # chin: lower by a tenth of the distance between the eyes, broad and flat underneath
    z = z - 3.6 * smooth(1646, 1622, z) * smooth(1560, 1598, z); P = np.c_[s * ax, y, z]
    P = P + bumps(P, [((17, -150, 1610), (10, 22, 9), (1.6, -.8, -2.2)), ((33, -128, 1619), (12, 22, 11), (2.6, -.8, -1.2)), ((0, -164, 1622), (14, 10, 10), (0, 1.0, 0)),
        ((30, -152, 1722), (18, 14, 10), (0, 2.2, 0)), ((13, -154, 1722), (6, 9, 8), (0, 1.4, 0)),      # lids go back with the eyeballs
        ((36, -153, 1731.5), (15, 10, 4.5), (.2, -.6, -1.9)), ((30, -158, 1737), (22, 11, 7), (0, -.8, -1.6)),      # the fold hangs over the lid, the ridge of the brow above it
        ((47, -122, 1672), (12, 16, 11), (-.8, 1.6, 0)), ((52, -122, 1700), (12, 16, 8), (.8, -.8, 0))])      # hollow under the cheekbone
    return P
# third round, front view: face shorter below the eyes, jaw one soft arc, lower skull, slimmer nose
LIFT = [[1556, 1600, 1612, 1640, 1656, 1676, 1690, 1712], [0, 6.6, 7.2, 5.8, 5.0, 4.6, 3.0, 0]]
def UPZ(z): return z + np.interp(z, *LIFT)      # heights noted before this round -> where they are now (mm)
JC = 1665.; JAWR = [[0, 10, 24, 39, 55, 67, 85, 100], [51.0, 51.6, 53.6, 56.8, 59.8, 62.2, 63.6, 64.6]]      # the edge of chin and jaw seen from the front: angle from straight down, distance from the middle of the mouth
JAW0 = [[0, 10, 20, 30, 40, 50, 57, 63, 68, 74, 85, 100], [50.5, 51.5, 52.3, 52.3, 53., 55., 58., 60.3, 61., 61.4, 62.7, 64.5]]
def third(P):
    x, y, z = P.T.copy(); s = np.sign(x); ax = abs(x); w = smooth(-12, -58, y); z = z + (UPZ(z) - z) * w
    u = np.clip(z - 1778, 0, None); z = z - 18.5 * (u / 67) ** 1.55      # the crown sits lower
    y = np.where(y > 10, y - 5.5 * smooth(10, 58, y) * smooth(1690, 1730, z), y)
    e = np.sqrt((ax / 80) ** 2.6 + (abs(y + 40) / 118) ** 2 + (np.clip(z - 1762, 0, None) / 63.5) ** 2); k = 1 + (1 / np.maximum(e, 1) ** .9 - 1) * smooth(1764, 1784, z); ax = ax * k; y = -40 + (y + 40) * k; z = 1762 + (z - 1762) * k      # a round dome, no corners
    P = np.c_[s * ax, y, z]
    # the outline of chin and jaw
    q = np.hypot(ax, z - JC); th = np.degrees(np.arctan2(ax, JC - z)); k = np.interp(th, *JAWR) / np.interp(th, *JAW0); f = q / np.interp(th, *JAW0); m = smooth(.42, .92, f) * np.exp(-(np.maximum(f - 1.04, 0) / .30) ** 2) * smooth(-34, -62, y) * smooth(112, 86, th); k = 1 + (k - 1) * m; ax = ax * k; z = JC + (z - JC) * k; P = np.c_[s * ax, y, z]
    P = P + bumps(P, THIRD); x, y, z = P.T.copy(); ax = abs(x)
    # nose: wings and tip slimmer, softer from the ridge to the sides, the tip a little below the wings
    g = np.exp(-(np.maximum(abs(z - 1688) - 8, 0) / 6) ** 2) * smooth(-146, -153, y) * smooth(27, 19, ax); ax = ax * (1 - .105 * g); g = np.exp(-(np.maximum(abs(z - 1691) - 6, 0) / 6) ** 2) * smooth(-163, -171, y); ax = ax * (1 - .10 * g)
    g = np.exp(-(np.maximum(abs(z - 1709) - 9, 0) / 7) ** 2) * smooth(-147, -153, y) * smooth(1, 6, ax) * smooth(30, 18, ax); ax = ax * (1 - .17 * g); y = y + .8 * smooth(-164, -172, y) * np.exp(-((ax - 5) / 3) ** 2 - ((z - 1690) / 10) ** 2)      # the ridge falls off to the sides without an edge
    ax = np.where(ax > 48, 48 + (ax - 48) * (1 + .13 * np.exp(-((z - 1690) / 30) ** 2) * smooth(-40, -75, y)), ax)      # wide cheekbones
    return np.c_[s * ax, y, z]
THIRD = [((0, -178, 1684), (7, 12, 5), (0, .3, -1.9)), ((14, -160, 1682), (5, 9, 5), (0, .2, 1.1)), ((9, -178, 1690), (4, 7, 8), (-.4, 1.0, 0)), ((7.5, -172, 1702), (4, 7, 11), (0, .9, 0)), ((9.5, -174, 1681), (4.5, 7, 4.5), (-.5, .7, 1.2)), ((17, -158, 1684), (4, 7, 5), (-.6, .3, .5)),      # nose
 ((47, -120, 1676), (15, 20, 13), (.8, -1.9, 0)), ((52, -118, 1684), (12, 18, 9), (1.0, -3.2, 0)), ((40, -128, 1656), (15, 18, 12), (.4, -1.3, 0)), ((52, -105, 1650), (13, 22, 12), (.8, -.8, 0)), ((45, -130, 1669), (14, 16, 13), (1.0, -2.3, 0)), ((40, -138, 1651), (13, 14, 10), (.5, -1.3, 0)),      # the cheek runs down smoothly, no hollow, no plane
 ((22, -150, 1622), (12, 16, 9), (0, -.6, 0)), ((0, -160, 1617), (12, 12, 6), (0, -.6, 0)), ((27, -150, 1660), (8, 10, 6), (0, 0, .75)), ((0, -168, 1654), (17, 8, 3.6), (0, -1.3, -.5)), ((0, -168, 1663.5), (13, 8, 2.8), (0, -.7, .5)),      # corners of the mouth up a touch, fuller lips
 ((13, -158, 1735), (8, 12, 7), (0, .7, 1.7)), ((30, -156, 1737), (22, 12, 7), (0, .8, .5))]      # the inner brow eases: friendly at rest
# fourth round, laid over the daylight portraits with the pupils aligned: jaw tapers from a higher corner, slimmer nose with a round bridge, brow bone over deep-set eyes
FOURTH = [((30, -157, 1737), (25, 14, 7), (0, -.3, -2.3)), ((10, -163, 1735), (10, 12, 7), (0, -.3, -1.6)), ((5, -179, 1684), (4, 8, 5), (1.0, -.7, 0)), ((0, -172, 1679), (6, 14, 5), (0, 0, 1.7)), ((13, -163, 1737), (11, 10, 7), (0, -1.3, -.3)), ((32, -157, 1736), (17, 11, 6), (0, -1.9, -.9)), ((47, -143, 1733), (9, 12, 6), (.5, -1.2, -1.0)),      # brow bone
 ((13, -155, 1723), (6, 8, 8), (0, 1.3, 0)), ((31, -152, 1731), (15, 8, 3.4), (0, -.7, -.6)), ((31, -151, 1716.5), (15, 8, 3.8), (0, -.3, 1.2)),      # sunk inner corner, fuller fold over the lid
 ((0, -180, 1685), (15, 14, 8), (0, .3, 2.0)), ((0, -185, 1686), (6, 6, 6), (0, .9, .3)), ((12.5, -162, 1696.5), (4.5, 9, 3), (-.8, .9, 0)), ((14, -160, 1688), (4, 7, 4.5), (.7, -.5, .2)), ((9.8, -172, 1687), (2.2, 7, 5), (-.5, .9, 0)),      # tip a little higher, no ball, a soft crease over the wings
 ((0, -162, 1643), (17, 10, 4.5), (0, 1.9, 0)), ((0, -165, 1625), (12, 12, 8), (0, -1.5, 0)), ((22, -150, 1632), (8, 12, 10), (0, 1.3, 0)),      # hollow under the lip, pad of the chin
  ((51, -120, 1699), (11, 14, 7), (.6, -.9, .3))]      # flat under the cheekbone
def even_out(P, w, r, k=24):   # smooths a patch of skin: every point moves towards the middle of its neighbours
    m = np.nonzero(w > .01)[0]; n = np.nonzero(np.linalg.norm(P - P[m].mean(0), axis=1) < np.linalg.norm(P[m] - P[m].mean(0), axis=1).max() + 9)[0]; d, i = HR.cKDTree(P[n]).query(P[m], k=k); g = np.exp(-(d / r) ** 2); q = (P[n][i] * g[..., None]).sum(1) / g.sum(1)[:, None]; P = P.copy(); P[m, 1] += w[m] * (q - P[m])[:, 1]; return P
BRIDGE = [[0, 2.9, 4.7, 6.4, 8.1, 9.9, 11.9, 14], [0, .35, 1.5, 3.9, 7.4, 11.3, 15., 18.]]      # how the nose falls off to the sides (mm)
def fourth(P):
    x, y, z = P.T.copy(); s = np.sign(x); ax = abs(x); q = np.hypot(ax, z - JC); th = np.degrees(np.arctan2(ax, JC - z)); f = q / np.interp(th, *JAWR)
    k = 1 + (.050 * np.exp(-((th - 72) / 13) ** 2) * smooth(-34, -56, y) - .135 * np.exp(-((th - 43) / 14) ** 2)) * smooth(.45, .92, f) * np.exp(-(np.maximum(f - 1.04, 0) / .28) ** 2) * smooth(-128, -100, y) * smooth(-22, -52, y); ax = ax * k; z = JC + (z - JC) * k
    z = z - 3.5 * smooth(60, 64.5, ax) * smooth(-90, -78, y) * smooth(4, -12, y) * smooth(1655, 1668, z) * smooth(1768, 1748, z)      # ears a little lower
    g = np.exp(-(np.maximum(abs(z - 1688) - 7, 0) / 7) ** 2) * smooth(-145, -152, y) * smooth(26, 18, ax); ax = ax * (1 - .085 * g)
    P = np.c_[s * ax, y, z]; P = P + bumps(P, FOURTH); x, y, z = P.T.copy(); ax = abs(x)
    m = (ax < 1.2) & (y < -150); zs = np.arange(1680, 1736, 2.); f = np.array([y[m & (abs(z - c) < 3)].min() for c in zs]); g = np.interp(z, zs, np.convolve(np.pad(f, 1, mode="edge"), [.25, .5, .25], "valid")) + np.interp(ax, *BRIDGE); w = (.62 * smooth(1682, 1688, z) + .38 * smooth(1690, 1698, z)) * smooth(1732, 1722, z) * smooth(13.5, 9, ax) * smooth(-138, -146, y); y = y - np.maximum(y - g, 0) * w      # a bridge with a rounded front, not a blade
    P = np.c_[x, y, z]; return even_out(P, .85 * smooth(13, 8, abs(x)) * smooth(-150, -156, y) * smooth(1690, 1696, z) * smooth(1732, 1722, z), 3.6)
def meet(V):   # the lips lie on one another all along
    P = V * 1000; x, y, z = P.T; zl = CLOSED(x); g = z - zl; w = smooth(32, 28, abs(x)) * (y < -134) * np.exp(-(g / 2.4) ** 2); V = V.copy(); V[:, 2] -= np.sign(g) * np.minimum(abs(g), .85) * w / 1000; return V
EYE_BACK = .0040      # his eyes are deep-set
# expressions, from the base mesh's own muscle shapes: at rest relaxed closed lips with a hint of a smile; SMILE is what the full smile adds (a morph target, see build_couple.py)
REST = {"mouth-retraction": .10, "eye-left-opened-up": .24, "eye-right-opened-up": .24}
SMILE = {"mouth-upward-retraction": .46, "mouth-depression-retraction": .17, "mouth-corner-puller": .20, "mouth-retraction": .22, "mouth-elevation": .16, "eye-left-slit": .20, "eye-right-slit": .20}
def face_units(mix, shape):
    import gzip; D = np.zeros(shape); d = pathlib.Path(bpy.utils.user_resource("EXTENSIONS")) / "user_default/mpfb/data/targets/expression/units/caucasian"
    for k, w in mix.items():
        for l in gzip.open(d / f"{k}.target.gz", "rt"):
            q = l.split()
            if len(q) == 4 and q[0][0] != "#": D[int(q[0])] += np.array([float(q[1]), -float(q[3]), float(q[2])]) * .1 * GROW * w
    return D
GRIN = dict(corner=(29.2, 1665.2), upper=1664.9, lower=1654.2)      # what shows of the full smile (mm): corners, middle of the upper and of the lower lip
def mouth_gap(P, faces):   # upper and lower edge of the open mouth across, seen from the front
    from mathutils import Vector; from mathutils.bvhtree import BVHTree; b = BVHTree.FromPolygons(P.tolist(), faces); X = np.arange(0, 34, 1.); zs = np.arange(1645, 1677, .2); up, lo = [], []
    for x in X:
        y = np.array([(b.ray_cast(Vector((x + .01, -300, z)), Vector((0, 1, 0)))[0] or Vector((0, 0, 0))).y for z in zs]); g = np.nonzero((y > -160 + 17.5 * (x / 26) ** 2 + 3.) & (abs(zs - 1661) < 9))[0]
        if len(g) > 1: up.append(zs[g].max()); lo.append(zs[g].min())
        else: break
    n = len(up); c = float(up[-1] + lo[-1]) / 2; return X[:n], np.array(up), np.array(lo), n - .3, c
def smile_delta(V):   # metres, for the vertices of the base mesh as they stand; the cheeks rise with the corners of the mouth, the lower lids with the cheeks
    D = face_units(SMILE, V.shape) * 1000; P = V * 1000; D += bumps(P, [((41, -137, 1695), (18, 24, 13), (1.6, -5.4, 6.0)), ((33, -152, 1715), (18, 11, 5.5), (0, -1.6, 4.9)), ((48, -120, 1668), (15, 20, 15), (2.0, -3.0, 1.6)), ((49, -114, 1683), (14, 22, 12), (1.6, -5.0, 1.0)), ((0, -178, 1688), (18, 14, 9), (0, .2, .4)), ((17, -160, 1688), (7, 12, 8), (1.3, .3, 1.2)), ((40, -144, 1732), (18, 14, 7), (0, -.4, -1.5)), ((36, -142, 1693), (13, 16, 9), (.5, -2.4, .6))])
    # the opening is led onto the drawn shape: upper lip almost straight, corners wide, the lower lip a flat bow
    Q = P + D; X, up, lo, xc, zc = mouth_gap(Q, BODY["faces"]); x, y, z = Q.T; ax = abs(x); XC, ZC = GRIN["corner"]; k = np.clip(ax / xc, 0, 1); zu, zl = np.interp(ax, np.r_[X, xc], np.r_[up, zc]), np.interp(ax, np.r_[X, xc], np.r_[lo, zc]); ZU = GRIN["upper"] + (ZC - GRIN["upper"]) * k ** 2; ZL = GRIN["lower"] + (ZC - GRIN["lower"]) * k ** 2.9
    gap = np.maximum(zu - zl, .05); t = np.clip((z - zl) / gap, 0, 1); inner = ZL + t * (ZU - ZL); above, below = np.maximum(z - zu, 0), np.maximum(zl - z, 0)
    z2 = np.where(z > zu, z + (ZU - zu) * np.exp(-(above / 9) ** 2), np.where(z < zl, z + (ZL - zl) * np.exp(-(below / 11) ** 2), inner)); w = smooth(-112, -132, y) * smooth(50, 27, ax) * np.exp(-(np.maximum(abs(z - 1661) - 14, 0) / 8) ** 2)
    D[:, 2] += (z2 - z) * w; D[:, 0] += np.sign(x) * (XC - xc) * np.clip(ax / xc, 0, 1) * smooth(58, 30, ax) * w; D[:, 1] += 1.6 * np.exp(-((z - ZU) / 7) ** 2) * smooth(30, 16, ax) * w      # the upper lip draws tight over the teeth
    k = np.nonzero((P[:, 2] > 1590) & (P[:, 2] < 1716) & (P[:, 1] < -70) & (abs(P[:, 0]) < 75) & BODY["skin"])[0]; t = HR.cKDTree(P[k]); far = HR.cKDTree(P[BODY["lips"]]).query(P[k])[0]; w = .70 * smooth(3, 10, far) * smooth(1714, 1704, P[k, 2]); d, i = t.query(P[k], k=30); g = np.exp(-(d / 4.) ** 2); D[k] += w[:, None] * ((D[k][i] * g[..., None]).sum(1) / g.sum(1)[:, None] - D[k])      # skin glides: no sharp creases beside the mouth
    D = D + fold(P, FOLD, .9, 1.6, 5.2); return D / 1000
# lines a real smile draws, cut into the finished mesh (mm, front view of the smiling face): nose wing round the corner of the mouth, a second one further out, one under the eye
LINES = [([(16.2, 1691.5), (22, 1686.5), (30, 1681), (37, 1675), (40.8, 1667.5), (39.5, 1659.5), (35, 1650)], 2.6, 2.7, 2.4, 6.5, .10, .62),
 ([(47.5, 1684), (51, 1675), (51, 1664), (47, 1652), (40, 1643)], 1.6, 2.6, 1.0, 5., .30, .55), ([(15, 1713.5), (22, 1709.6), (31, 1708), (40, 1708.6), (48, 1711)], .75, 1.7, .5, -4.5, .25, .6)]      # points, depth, width, rise beside it and how far off, where along the line it is deepest
def smile_fine(Y, Q):   # Y, Q: finished vertices at rest and smiling (m); extra offset at a full smile
    P = Q * 1000; D = np.zeros_like(P); s = np.where(P[:, 0] < 0, -1., 1.); m = np.nonzero((P[:, 1] < -92) & (P[:, 2] > 1636) & (P[:, 2] < 1724) & (abs(P[:, 0]) < 64) & (abs(P[:, 0]) > 8))[0]; A = np.c_[abs(P[m, 0]), P[m, 1:]]
    t2 = HR.cKDTree(A[:, [0, 2]])
    for L, dep, wide, rise, off, a, b in LINES:
        from scipy.interpolate import CubicSpline
        L = np.array(L, float); u = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; C = CubicSpline(u / u[-1], L)(np.linspace(0, 1, 60)); C = np.c_[C[:, 0], [np.percentile(A[j, 1], 25) for j in t2.query(C, k=6)[1]], C[:, 1]]; C[:, 1] = np.convolve(np.pad(C[:, 1], 6, mode="edge"), np.ones(13) / 13, "valid")
        d, i = HR.cKDTree(C).query(A); T = np.gradient(C[:, [0, 2]], axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; e = A - C[i]; side = -T[i, 1] * e[:, 0] + T[i, 0] * e[:, 2]; side = np.sign(side) * d; t = i / 59.; en = smooth(-.02, a, t) * smooth(1.0, b, t) * ((i > 0) | (d < 3)) * ((i < 59) | (d < 3))
        D[m] += (en * (-dep * np.exp(-(d / wide) ** 2) + rise * np.exp(-((side - off) / (abs(off) * .8)) ** 2) - (.35 * dep * np.exp(-((side + 6) / 5) ** 2) if off > 6 else 0)))[:, None] * HR.unit(np.c_[.50 * s[m], -.80 * np.ones(len(m)), .22 * np.ones(len(m))])
    return D / 1000
# ---------------------------------------------------------------- closed eyes: the upper lid is drawn down over the eyeball as a smooth, full lid, sculpted, not turned
class Lids:
    """rows of the two lids of both eyes, read off the resting shape; close() gives the offsets for any state of the face"""
    def __init__(s, V, faces, eyeC, R):
        import heapq; s.R = R * 1000; s.eyes = {}; nb = {}
        for f in faces:
            for a, b in zip(f, list(f[1:]) + [f[0]]): nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
        nv = np.zeros_like(V)
        for f in faces:
            if abs(V[f[0], 0]) < .08 and abs(V[f[0], 2] - 1.72) < .06: nv[list(f)] += np.cross(V[f[2]] - V[f[0]], V[f[-1]] - V[f[1]])
        for k, sg in (("L", 1), ("R", -1)):
            c = np.array(eyeC[k]) * 1000; P = (V * 1000 - c) * [sg, 1, 1]; r = np.linalg.norm(P, axis=1); near = np.array(sorted(nb)); near = near[(r[near] < 48) & (P[near, 1] < 2)]; ok = set(near.tolist())
            def walk(seeds, block):
                d = {i: 0. for i in seeds}; h = [(0., i) for i in seeds]; heapq.heapify(h)
                while h:
                    q, i = heapq.heappop(h)
                    if q > d[i] or q > 26: continue
                    for j in nb[i]:
                        if j in ok and j not in block:
                            w = q + float(np.linalg.norm(P[i] - P[j]))
                            if w < d.get(j, 1e9): d[j] = w; heapq.heappush(h, (w, j))
                return d
            rim = [i for i in near if s.R + .35 < r[i] < s.R + 1.45 and abs(np.degrees(np.arctan2(P[i, 2], -P[i, 1]))) < 32 and -16 < P[i, 0] < 17.5]; x = P[rim, 0]; z = P[rim, 2]; mid = np.poly1d(np.polyfit(x, z, 3)); inner = {i for i in near if r[i] <= s.R + .35}
            inner |= {i for i in near if i not in set(rim) and r[i] < s.R + 7 and (nv[i] * (V[i] * 1000 - c)).sum() < 0}      # the lining of the socket faces the eyeball
            out = walk(rim, inner); ins = walk(rim, {i for i in out if i not in set(rim)}); up = [i for i in rim if P[i, 2] > mid(P[i, 0])]; lo = [i for i in rim if P[i, 2] <= mid(P[i, 0])]
            du, dl = walk(up, inner | set(lo)), walk(lo, inner | set(up)); s.eyes[k] = dict(c=c, sg=sg, up=up, lo=lo, U={i: d for i, d in du.items() if d <= dl.get(i, 1e9)}, L={i: d for i, d in dl.items() if d < du.get(i, 1e9)}, I={i: d for i, d in ins.items() if i in inner and d < 15}, mid=mid)
    def close(s, V, t=1., line=.12):
        D = np.zeros_like(V); R = s.R; SM = 12.5
        for e in s.eyes.values():
            P = (V * 1000 - e["c"]) * [e["sg"], 1, 1]; ph = np.degrees(np.arctan2(P[:, 2], -P[:, 1])); rho = np.hypot(P[:, 1], P[:, 2]); fit = lambda ids, a, n=4: np.poly1d(np.polyfit(P[ids, 0], a[ids], n)); fu, fl = fit(e["up"], ph), fit(e["lo"], ph); x0, x1 = P[e["up"], 0].min(), P[e["up"], 0].max(); shell = lambda x, d: np.sqrt(np.maximum((R + d) ** 2 - x ** 2, 60.)); Q = P.copy()
            env = lambda x: smooth(x0 - 2.5, x0 + 1.2, x) * smooth(x1 + 1.5, x1 - 2.5, x); cx = lambda x: np.clip(x, x0, x1); fc = lambda x: fl(cx(x)) + line * (fu(cx(x)) - fl(cx(x)))
            U = np.array(list(e["U"])); d = np.array([e["U"][i] for i in U]); b = U[(d > SM - 3) & (d < SM + 3)]; fb, rb = fit(b, ph, 3), fit(b, rho, 3); x = P[U, 0]; u = np.clip(d / SM, 0, 1); a0 = (1 - t) * fu(cx(x)) + t * (fc(x) - 1.2); a1 = fb(np.clip(x, P[b, 0].min(), P[b, 0].max())); r1 = rb(np.clip(x, P[b, 0].min(), P[b, 0].max()))
            a = a0 + (a1 - a0) * u; lid = shell(x, 1.75); k = u ** 2.6; rr = lid + (r1 - lid) * k; w = env(x) * smooth(1.0, .74, u) * smooth(0, .4, t); aa = np.radians(a)
            Q[U, 1] += w * (-rr * np.cos(aa) - P[U, 1]); Q[U, 2] += w * (rr * np.sin(aa) - P[U, 2])
            L = np.array(list(e["L"])); d = np.array([e["L"][i] for i in L]); x = P[L, 0]; a = np.radians(ph[L] + t * (fc(x) - fl(cx(x))) * np.exp(-(d / 5.) ** 2) * env(x)); rr = np.maximum(rho[L], shell(x, 1.1) * (d < 6)); Q[L, 1] += env(x) * (-rr * np.cos(a) - P[L, 1]); Q[L, 2] += env(x) * (rr * np.sin(a) - P[L, 2])
            I = np.array(list(e["I"])); d = np.array([e["I"][i] for i in I]); x = P[I, 0]; hi = P[I, 2] > e["mid"](x); a = np.radians(ph[I] + t * np.where(hi, fc(x) - fu(cx(x)), fc(x) - fl(cx(x))) * smooth(14, 3, d) * env(x)); rr = np.minimum(rho[I], shell(x, -.7)); w = env(x) * smooth(15, 11, d) * smooth(0, .3, t); Q[I, 1] += w * (-rr * np.cos(a) - P[I, 1]); Q[I, 2] += w * (rr * np.sin(a) - P[I, 2])
            D += (Q - P) * [e["sg"], 1, 1] / 1000
        return D
LIDS_ = {}
def LIDW(n):   # 1 on the skin of the upper lid that a blink brings out
    w = np.zeros(n)
    for e in LIDS_[0].eyes.values():
        for i, d in e['U'].items(): w[i] = float(smooth(13., 8., d))
    return w
def lid_shapes(V, faces, eyeC, R):   # offsets for the export: shut, what half-way needs on top (weight 4c(1-c)), what a smile needs on top (weight c * smile)
    L = LIDS_.setdefault(0, Lids(V, faces, eyeC, R)); g = smile_delta(V); a = L.close(V); return dict(smile=g, shut=a, shutmid=L.close(V, .5) - a * .5, shutsmile=L.close(V + g, line=.30) - a)
BODY = {}      # which vertices are skin and which are lips, set by the build
ARCH = lambda x: -154.6 + .0245 * np.asarray(x, float) ** 2      # front of the upper teeth (mm)
def teeth_build():   # his mouth: separate rounded teeth, gums, tongue, and a closed dark red hollow behind them. Vertices (m), faces, colours (linear)
    vs, fs, cs, k0 = [], [], [], 0; r = np.random.default_rng(4)
    def add(V, F, C):
        nonlocal k0
        vs.append(np.asarray(V, float)); fs.extend([[q + k0 for q in f] for f in F]); cs.append(np.asarray(C, float)); k0 += len(V)
    def grid(a, b, wrap=False): i = np.arange(a * b).reshape(a, b); return np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4).tolist()
    X = np.linspace(0, 40, 400); S = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(ARCH(X))))]; at = lambda s: np.interp(s, S, X)
    IV = np.array([.76, .715, .635]); up = [(8.6, 11.2, 0), (6.7, 10.0, .9), (7.4, 10.7, .2), (6.7, 9.3, 1.0), (6.4, 8.8, 1.3), (8.8, 8.2, 1.5)]; DROP = 3.6; lo = [(5.3, 7.6, 0), (5.8, 7.6, .1), (6.7, 8.2, -.2), (7.0, 7.4, .3), (7.0, 7.2, .5)]
    for rows, top in ((up, 1), (lo, 0)):
        for sg in (1, -1):
            s0 = .02
            for n_, (w, h, lift) in enumerate(rows):
                w_ = w * r.uniform(.97, 1.03); xm = float(at(s0 + w_ / 2)); s0 += w_ + .02; tx = np.array([1, .043 * xm]); tx = tx / np.hypot(*tx); out = np.array([tx[1], -tx[0]]); yaw = r.normal(0, .035); dep = r.normal(0, .16)
                a = np.linspace(-1, 1, 13); a = np.sign(a) * abs(a) ** .75; b = np.linspace(0, 1, 13) ** .85; u, v = np.meshgrid(a, b, indexing="ij")      # v: 0 at the biting edge, 1 at the gum
                nar = (.93 + .07 * smooth(1., .40, v)) * (1 - (.13 if n_ in (0, 1, 3, 4, 5) else .26) * smooth(.22, 0, v) ** 1.4); half = w_ / 2 * nar; edge = (.75 if n_ == 0 else 1.0 if n_ == 1 else 1.9 if n_ == 2 else 1.3) * abs(u) ** (2.6 if n_ != 2 else 1.4) + (.35 * (1 + u * sg) / 2 if n_ < 2 else 0)
                bul = (1.05 * (1 - abs(u) ** 3.0) - .55 * abs(u) ** 9) - 1.5 * smooth(.10, 0, v) ** 2 - .5 * smooth(.6, 1, v) + .10 * np.cos(u * 7.) * smooth(.75, .1, v) * (n_ < 3); z0 = 1650.6 + lift * .9 + .0050 * xm ** 2
                t_ = u * half; zz = z0 + edge * smooth(.5, 0, v) + v * h; zz = zz if top else (1652.6 - DROP - .1 * lift) - (zz - z0); ax = xm + t_ * tx[0] + bul * out[0]; ay = float(ARCH(xm)) + t_ * tx[1] + bul * out[1] + yaw * t_ + dep + (0 if top else 3.4 + .012 * xm ** 2); sd = .92 + .08 * r.random()
                k = sd * (.66 + .34 * smooth(1.0, .84, abs(u))) * (.62 + .38 * smooth(1.02, .72, v)) * np.interp(xm, [0, 10, 17, 23, 28], [1, .82, .36, .12, .03]) * (1 if top else .40); c = IV * (np.array([1, .99, .97]) if n_ != 2 else np.array([.97, .95, .90])) * k[..., None]; c = c * (1 - .10 * smooth(.16, 0, v))[..., None]
                F = grid(13, 13); F = F if (sg > 0) == bool(top) else [f[::-1] for f in F]; add(np.stack([sg * ax, ay, zz], -1).reshape(-1, 3), F, c.reshape(-1, 3))
        x = np.linspace(-33, 33, 133); v = np.linspace(0, 1, 7); U, W = np.meshgrid(x, v, indexing="ij"); wt = np.array([q[0] + .02 for q in rows]); ed = np.r_[0, np.cumsum(wt)]; s_ = np.interp(abs(U), X, S); j_ = np.clip(np.searchsorted(ed, s_, side="right") - 1, 0, len(rows) - 1); f_ = np.clip((s_ - ed[j_]) / wt[j_], 0, 1); hh = np.array([q[1] + .9 * q[2] for q in rows])[j_]; sc_ = 1.5 * (abs(2 * f_ - 1)) ** 2.2
        zb = (1650.6 + .0050 * U ** 2 + hh - .7 - sc_) if top else (1652.4 - DROP - hh + .9 + sc_); yy = ARCH(U) + (0 if top else 3.4 + .012 * U ** 2) + .15 - .9 * np.sin(np.pi * np.clip(W * 1.2, 0, 1)) + 1.2 * (1 - W) ** 6; zz = zb + (1 if top else -1) * W * 8.; k = np.interp(abs(U), [0, 14, 24, 33], [1, .8, .35, .12]) * (1 if top else .35) * (.75 + .25 * smooth(0, .3, W))
        F = grid(133, 7); add(np.stack([U, yy, zz], -1).reshape(-1, 3), F if not top else [f[::-1] for f in F], (np.array([.40, .135, .125]) * k[..., None]).reshape(-1, 3))
    # tongue and the hollow
    a, b = np.meshgrid(np.linspace(0, np.pi, 17), np.linspace(0, 2 * np.pi, 25), indexing="ij"); T_ = np.stack([19 * np.sin(a) * np.cos(b), -122 - 24 * np.cos(a), 1643.5 + 7 * np.sin(a) * np.sin(b)], -1); add(T_.reshape(-1, 3), grid(17, 25), np.tile([.190, .058, .052], (17 * 25, 1)))
    x = np.linspace(-1, 1, 41); q = np.linspace(0, np.pi, 25); U, Q = np.meshgrid(x, q, indexing="ij"); xx = 31.5 * U; e = np.sqrt(np.clip(1 - U ** 8, 0, 1)); yf = -155.0 + .0225 * xx ** 2; yy = yf + 1.5 + (-100 - yf) * np.sin(Q) * e ** .5 * (1 - .45 * abs(U) ** 2); zz = 1654.5 + 10.8 * np.cos(Q) * (.35 + .65 * e); d = smooth(0, 30, yy - yf)
    add(np.stack([xx, yy, zz], -1).reshape(-1, 3), grid(41, 25), (np.array([.150, .036, .031]) * (1 - .70 * d)[..., None]).reshape(-1, 3)); return (np.concatenate(vs) + [0, 0, 3.6]) / 1000, fs, np.concatenate(cs)
def teeth_material(): n = NT("rt_teeth"); return n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n("ShaderNodeVertexColor", layer_name="Col").outputs[0], "Roughness": .34, "Specular IOR Level": .15}))
CLOSED0 = lambda x: 1654.0 + .5 * smooth(8, 26, abs(x))      # the same before the third round
CLOSED = lambda x: 1659.05 + 1.15 * smooth(9, 27, abs(x))      # where the closed lips meet
LIPZ = CLOSED

# ---------------------------------------------------------------- painted head: a map unrolled around the skull, about a fifth of a millimetre a pixel, everything drawn from the shape
MW, MH, MZ0, MZ1 = 2560, 1440, 1.566, 1.854
def map_uv(P): return np.arctan2(P[..., 0], -(P[..., 1] - HC[1])) / (2 * np.pi) + .5, (P[..., 2] - MZ0) / (MZ1 - MZ0)
def map_points(ray, w=512, h=288):   # where the skin lies for every direction; ray(origin, direction) -> hit or None, coming from outside
    out = np.full((h, w, 3), np.nan)
    for j in range(h):
        z = MZ0 + (j + .5) / h * (MZ1 - MZ0)
        for i in range(w):
            a = ((i + .5) / w - .5) * 2 * np.pi; d = np.array([np.sin(a), -np.cos(a), 0.]); q = ray(np.array([0, HC[1], z]) + d * .3, -d); out[j, i] = q if q is not None else (np.sin(a) * .01, HC[1] - np.cos(a) * .01, z)
    return out
def big(a): # grow a coarse map to full size
    from scipy.ndimage import zoom
    k = (MH / a.shape[0], MW / a.shape[1]) + (1,) * (a.ndim - 2); return zoom(a, k, order=1, grid_mode=True, mode="nearest")
def cloud(seed, cell, shape=(MH, MW)):   # soft random field about 0..1
    from scipy.ndimage import zoom
    r = np.random.default_rng(seed); out = 0; 
    for o_ in (1, 2, 4): g = r.random((int(shape[0] / cell * o_) + 3, int(shape[1] / cell * o_) + 3)); out = out + zoom(g, cell / o_, order=1)[:shape[0], :shape[1]] / o_
    return ((out / 1.75 - .5) * 1.9 + .5).clip(0, 1)
def strokes(P, S, L, W, ink, ss=2):   # little hairs on the skin: start points, directions, lengths, widths (mm)
    im = Image.new("L", (MW * ss, MH * ss), 0); dr = ImageDraw.Draw(im); a = P / 1000; b = (P + S * L[:, None]) / 1000; m = (P + S * L[:, None] * .5) / 1000 + np.c_[0 * L, 0 * L, 0 * L]
    q = [np.stack(map_uv(k), -1) * [MW * ss, MH * ss] for k in (a, m, b)]; px = 1000 * (MZ1 - MZ0) / MH / ss
    for p0, p1, p2, w, v in zip(*q, W / px, ink):
        if abs(p0[0] - p2[0]) > 200: continue
        dr.line([tuple(p0), tuple(p1)], fill=int(v), width=max(1, int(round(w)))); dr.line([tuple(p1), tuple(p2)], fill=int(v * .85), width=max(1, int(round(w * .6))))
    return np.asarray(im.resize((MW, MH), Image.BOX), float) / 255
FEET = [[(50.5, -138, 1721.5), (57, -131, 1726.5), (62, -124, 1731)], [(51.5, -137, 1719), (59, -129, 1720.5), (66, -118, 1721.5)], [(51, -137, 1716.5), (58, -130, 1713), (64.5, -121, 1708)], [(48, -139, 1713.5), (54, -133, 1708), (60, -126, 1701)]]
def scatter(r, W_, P3, n):   # points spread evenly over the skin where the weight allows
    h, w = W_.shape; dz = np.gradient(P3, axis=0); dx = np.gradient(P3, axis=1); ar = np.minimum(np.linalg.norm(np.cross(dx, dz), axis=-1), 8.) * W_; k = r.choice(h * w, n, p=(ar / ar.sum()).ravel()); j, i = np.divmod(k, w); u, v = i + r.random(n), j + r.random(n)
    from scipy.ndimage import map_coordinates
    return np.stack([map_coordinates(P3[..., c], [v - .5, u - .5], order=1, mode="nearest") for c in range(3)], 1)
def lid_edges(S, c, R):
    """upper and lower lid margins of the left eye as smooth lines, read off the finished surface (metres)"""
    P = (S - c) * 1000; r = np.linalg.norm(P, axis=1); m = (r < R * 1000 + 2.6) & (P[:, 1] < -2); P = P[m]; out = []
    for up in (1, 0):
        q = P[(P[:, 2] > -.5) if up else (P[:, 2] < -.5)]; b = np.arange(-13, 14.1, 1.5); e = []
        for x0 in b:
            w = q[abs(q[:, 0] - x0) < 1.1]
            if len(w): e.append(w[w[:, 2].argmin() if up else w[:, 2].argmax()])
        e = np.array(e); x = np.linspace(e[:, 0].min(), e[:, 0].max(), 40); f = [np.poly1d(np.polyfit(e[:, 0], e[:, k], 4)) for k in (1, 2)]; out.append(np.c_[x, f[0](x), f[1](x)] / 1000 + c)
    return out
def facemap(P3, ez, lids, eye, R):
    """P3: coarse map of skin points (metres). Gives colour, cover and relief for the skin shader."""
    r = np.random.default_rng(21); P3 = P3 * 1000; e = ez * 1000; Pb = big(P3); X, Y, Z = Pb[..., 0], Pb[..., 1], Pb[..., 2]; A = np.zeros((MH, MW)); C = np.zeros((MH, MW, 3)); H = np.zeros((MH, MW)); ax = abs(X); c1, c2, c3 = cloud(1, 60), cloud(2, 22), cloud(3, 7)
    def over(k, col):
        nonlocal A, C
        k = np.clip(k, 0, 1); C = C * (1 - k)[..., None] + np.array(col) * k[..., None]; A = k + A * (1 - k)
    g = lambda c, s: sum(np.exp(-((X - c[0] * q) / s[0]) ** 2 - ((Y - c[1]) / s[1]) ** 2 - ((Z - c[2]) / s[2]) ** 2) for q in ((1, -1) if c[0] else (1,)))
    def line(L, w):   # distance to a mirrored line in space, evaluated coarsely and sharpened by the big map
        L = np.array(L, float); lo, hi = L.min(0) - 8, L.max(0) + 8; m = (ax > lo[0]) & (ax < hi[0]) & (Z > lo[2]) & (Z < hi[2]) & (Y < hi[1] + 12); d = np.full(X.shape, 99.); t = np.zeros(X.shape); q, k = polyd(np.c_[ax[m], Y[m], Z[m]], L); d[m] = q; t[m] = k; return np.exp(-(d / w) ** 2) * smooth(0, .2, t) * smooth(1, .65, t), d, t
    # colour of the face: ruddy nose, cheeks and chin, darker eye sockets and temples, browner forehead
    over(.12 * smooth(48, 66, ax) * smooth(e - 22, e + 4, Z) * smooth(e + 62, e + 30, Z) * (Y < -60), FAIR * .78)
    over((.42 * g((0, -180, 1686), (14, 22, 11)) + .22 * g((0, -168, 1706), (8, 14, 14)) + .36 * g((41, -138, 1692), (19, 26, 14)) + .18 * g((0, -162, 1622), (15, 14, 10)) + .14 * g((0, -160, e + 28), (22, 20, 10))) * (.45 + 1.0 * c2), FAIR * (1.05, .70, .72))
    over(.85 * g((9.4, -167, 1681.6), (3.4, 8, 1.8)), (.035, .012, .010)); over(.30 * g((16.5, -160, 1687), (2.2, 8, 7)), (.24, .11, .085))
    over(1.4 * (.50 * g((13, -150, e + 2), (8, 14, 11)) + .40 * g((30, -148, e + 8.5), (17, 12, 5)) + .34 * g((33, -148, e - 12), (15, 14, 6)) + .30 * g((17, -152, e - 11), (7, 12, 7))), (.255, .128, .108))
    over(.10 * smooth(.55, .85, c3), FAIR * (.98, .80, .78)); over(.10 * smooth(.5, .2, c3), FAIR * 1.1)
    n = 260; q = scatter(r, np.where(P3[..., 1] < -60, 1., .15), P3, n); fr = strokes(q, np.tile([[.1, 0, .1]], (n, 1)), r.uniform(.3, .9, n), r.uniform(.5, 1.0, n), r.uniform(90, 200, n)); over(fr * .22, (.22, .105, .070))
    for x, y, z, s in ((22.5, -152, 1681, 1.0), (45, -133, 1706, .55), (-52, -126, 1690, .6), (-34, -146, 1672, .6), (-20, -152, 1760, .75), (39, -140, 1768, .9), (57, -112, 1676, .8), (-60, -100, 1655, .9)): d = np.sqrt((X - x) ** 2 + (Z - z) ** 2) * np.where(Y < y + 25, 1, 9); over(.42 * smooth(s * 1.45, s * .5, d), (.15, .070, .050)); H += .10 * smooth(s * 1.5, 0, d)
    # lines: smile folds, crow's feet, forehead, between the brows
    f, d, t = line(FOLD, 1.5); over(f * .34, (.25, .118, .095)); H -= .85 * f; H += .45 * np.exp(-((d - 5) / 3.) ** 2) * (d < 12) * smooth(0, .2, t) * smooth(1, .7, t)
    for i, L in enumerate(FEET): f, _, _ = line(L, .62); over(f * .34, (.25, .12, .098)); H -= .5 * f
    f, _, _ = line([(14, -152, 1717), (20, -150, 1709.5), (28, -147, 1705.5), (37, -143, 1706)], 1.4); over(f * .18, (.26, .125, .10)); H -= .26 * f
    for z, k, w in ((e + 33, .7, .8), (e + 43, 1., .95), (e + 54, .8, .9)):
        zz = z + 1.8 * np.sin(X * .075 + z) + 1.2 * np.sin(X * .17 + 2 * z) - (X / 30) ** 2; f = np.exp(-((Z - zz) / w / 1.5) ** 2) * smooth(44, 26, ax) * (Y < -100) * (.35 + .65 * c1) * k; over(f * .15, (.27, .13, .105)); H -= .26 * f
    f, _, _ = line([(6.5, -160, e + 6), (7.5, -161, e + 13), (7, -163, e + 20)], .8); over(f * .16, (.26, .125, .10)); H -= .24 * f
    # lips: thin, muted, with fine creases and a closed line that lifts at the corners
    zl = LIPZ(X); up = 4.7 * (1 - (ax / 27) ** 2).clip(0) ** .8 - 1.0 * np.exp(-(X / 2.6) ** 2) + .7 * np.exp(-((ax - 5.5) / 3.5) ** 2); lo = 6.4 * (1 - (ax / 24.5) ** 2).clip(0) ** .75; fr = Y < -136; dl = Z - zl
    lip = np.where(dl > 0, smooth(up + .8, up - .9, dl) * (up > .4), smooth(lo + 1.2, lo - 1.3, -dl) * (lo > .4)) * fr; cr = .5 + .5 * np.sin(X * 4.2 + 2.2 * np.sin(X * 1.1) + 3 * c2); LP = lip
    # clean-shaven: nothing is painted where a beard would grow
    over(LP * .22, LIP); over(LP * smooth(.35, 1., cr) * .14, (.26, .100, .088)); H -= .07 * LP * cr; f = np.exp(-(dl / .6) ** 2) * smooth(31, 28, ax) * fr; over(f * .85, (.060, .018, .015)); over(.28 * np.exp(-((ax - 30) / 2.2) ** 2 - ((Z - LIPZ(30) - .1) / 1.8) ** 2) * fr, (.20, .085, .070)); over(.26 * g((0, -161, 1642.6), (12, 9, 2.6)), (.26, .13, .108))
    # brows: solid underneath, hairs drawn on top
    bf, bv, bu = brow_field(Pb.reshape(-1, 3) / 1000, ez); bf = bf.reshape(X.shape); bu = bu.reshape(X.shape); over(smooth(.10, .95, bf) * smooth(-.02, .26, bu) * (1 - .55 * smooth(.62, 1., bu)) * .60, (.024, .0155, .012)); n = 3200; q = scatter(r, brow_field(P3.reshape(-1, 3) / 1000, ez)[0].reshape(P3.shape[:2]) ** .8, P3, n); dv = unit(brow_dir(ez)(q / 1000, 0) + r.normal(0, .12, (n, 3))); br = strokes(q, dv, r.uniform(2.4, 4.6, n), r.uniform(.22, .34, n), r.uniform(140, 255, n)); over(br * .92, (.0075, .0052, .0042)); H += .10 * br
    # lid rims and lash line
    dq = np.sqrt((ax - eye[0] * 1000) ** 2 + (Y - eye[1] * 1000) ** 2 + (Z - eye[2] * 1000) ** 2) - R * 1000; over(.50 * smooth(2.2, 1.0, dq) * (Y < -125), (.27, .115, .095))
    m = (ax < 54) & (ax > 8) & (abs(Z - e) < 14) & (Y < -125)
    for q_, w_, k_ in zip(lids, (1.5, .7), (1., .6)): q_ = q_ * 1000; zz = np.interp(ax[m], q_[:, 0], q_[:, 2]); u_ = (ax[m] - q_[0, 0]) / (q_[-1, 0] - q_[0, 0]); f = np.zeros(X.shape); f[m] = np.exp(-((Z[m] - zz - (.5 if w_ > 1 else -.2)) / (w_ * (.6 + .5 * np.clip(u_, 0, 1)))) ** 2) * smooth(-.02, .12, u_) * smooth(1.04, .98, u_); over(f * k_ * .8, (.030, .017, .013))
    # roots along the hairline and down the sideburns: baby hairs first, denser and longer behind them
    n = 2600; q = scatter(r, burn(P3.reshape(-1, 3) / 1000).reshape(P3.shape[:2]) * (P3[..., 1] < -60), P3, n); rt = strokes(q, unit(np.c_[0 * q[:, 0], .22 + r.normal(0, .16, n), -1 + 0 * q[:, 0]]), r.uniform(2.5, 6.5, n), r.uniform(.16, .30, n), r.uniform(130, 250, n)); over(rt * .60, (.030, .019, .014))      # sideburns, hair by hair
    hd, az, el = hairline(Pb.reshape(-1, 3) / 1000); hd = hd.reshape(X.shape); hl, ha, _ = hairline(P3.reshape(-1, 3) / 1000); hl, ha = hl.reshape(P3.shape[:2]), ha.reshape(P3.shape[:2])
    for n, m_, s_, l_, w_, k_ in ((1500, .2, 1.8, (2.5, 6), (.10, .18), .40), (9000, 4.6, 3.0, (3, 8), (.14, .26), .70)):
        q = scatter(r, np.exp(-((hl - m_) / s_) ** 2) * (P3[..., 1] < -40), P3, n); w0 = unit(q / 1000 - np.array([.012, -.004, 1.83])); t_ = np.c_[.35 * np.tanh(q[:, 0] / 20), .3 + 0 * w0[:, 1], .8 + 0 * w0[:, 2]]; lw = smooth(e + 52, e + 28, q[:, 2])[:, None]; t_ = unit(t_ * (1 - lw) + np.array([0, .8, -.6]) * lw + r.normal(0, .32, (n, 3))); rt = strokes(q, t_, r.uniform(*l_, n), r.uniform(*w_, n), r.uniform(110, 240, n)); over(rt * k_, (.032, .020, .0145))
    return C / np.maximum(A, 1e-4)[..., None], A, H
