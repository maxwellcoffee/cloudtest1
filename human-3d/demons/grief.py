"""Grief: a mourner's head carved in stone, worn away by its own tears; a stone veil that has run and dripped, moss where the water stays.
Run: HUMAN_CACHE=... python grief.py  ->  play/demons/grief.glb"""
from stillness_common import *
from scipy.spatial import cKDTree
DRAFT = "DRAFT" in os.environ; LEVEL = 3 if DRAFT else 4

# ---------------------------------------------------------------- the face
MIX = head((["caucasian-female-old"], .30), (["asian-female-old"], .25), (["asian-female-young"], .20), (["caucasian-male-old"], .25))
mac = {"head/head-scale-vert-incr": .7, "head/head-oval": .5, "cheek/*-cheek-bones-incr": .8, "cheek/*-cheek-inner-decr": .5, "cheek/*-cheek-trans-down": .4, "nose/nose-scale-vert-incr": .5, "nose/nose-width2-decr": .4, "nose/nose-flaring-decr": .2, "mouth/mouth-upperlip-volume-incr": .25, "mouth/mouth-lowerlip-volume-incr": .3, "chin/chin-height-incr": .4, "eyes/*-eye-scale-incr": .6, "eyes/*-eye-bag-incr": .5, "mouth/mouth-laugh-lines-in": .3}
X = {"base": {"eyebrows-*-inner-up": 1.15, "mouth-depression": .75, "eye-*-closure": .55, "nose-*-elevation": .1},
     "open": {"mouth-open": .95, "mouth-depression": -.2}, "blink": {"eye-*-closure": .60},
     "snarl": {"mouth-open": 1.45, "mouth-retraction": -.35, "mouth-depression": .1, "eyebrows-*-inner-up": .5, "eyebrows-*-down": .35, "eye-*-closure": -.75, "nose-*-elevation": .25, "nose-*-dilatation": .8, "neck-platysma": .5},
     "hurt": {"eye-*-closure": .55, "mouth-part-later": .6, "mouth-retraction": .7, "mouth-upward-retraction": .4, "eyebrows-*-down": 1.0, "nose-compression": .8},
     "soft": {"mouth-depression": -.95, "mouth-corner-puller": .95, "eyebrows-*-inner-up": -1.0, "eye-*-closure": -.33, "eye-*-slit": .25, "eyebrows-*-up": .30}}
B = MIX + blend(mac) + blend(X["base"]); raw = {"base": B, **{k: B + blend(v) for k, v in X.items() if k != "base"}}
_q = B[np.unique(BF[FACE])]; H = np.ptp(_q[:, 1]); S = .50 / H; O = np.array([0, (_q[:, 1].max() + _q[:, 1].min()) / 2 - .10 * H, _q[:, 2].mean() + .05 * H]); raw = {k: (v - O) * S for k, v in raw.items()}
def sag(p, k):                                                   # long face, everything pulled down by water; the wail pulls further
    q = p.copy(); f = smooth(-.05, .10, p[:, 2]); q[:, 1] = np.where(p[:, 1] < .04, .04 + (p[:, 1] - .04) * (1.10 + (.24 if k == "snarl" else .09 if k == "open" else 0) * f), p[:, 1]); q[:, 0] *= 1 - .05 * smooth(0, -.2, p[:, 1]) - (.06 if k == "snarl" else 0) * smooth(-.02, -.15, p[:, 1]); return q
raw = {k: sag(v, k) for k, v in raw.items()}
def big(p):
    c = np.array([0, .0]); r = np.linalg.norm((p[:, :2] - c) * (1, .8), axis=1); w = smooth(.26, .05, r) * smooth(-.10, .02, p[:, 2]); q = p.copy(); q[:, :2] = c + (p[:, :2] - c) * (1 + .30 * w)[:, None]; q[:, 2] += .20 * w * (p[:, 2] - .03); return q
raw = {k: big(v) for k, v in raw.items()}; b = raw["base"]
_f = np.unique(BF[FACE]); _l = np.intersect1d(_f, np.unique(BF[MOUTH])); v = raw["soft"]; _q = b[_l]; _t = _q[np.argsort(_q[:, 0])]                 # healed: the lips rest together, corner to corner
_md = np.interp(_q[:, 0], [_q[:, 0].min(), 0, _q[:, 0].max()], [_t[0, 1], np.median(_q[np.abs(_q[:, 0]) < .012, 1]), _t[-1, 1]]); _lo, _hi = _l[_q[:, 1] < _md], _l[_q[:, 1] >= _md]; _u = v[_hi][np.argsort(v[_hi][:, 0])]
_g = np.maximum(np.interp(v[_lo][:, 0], _u[:, 0], _u[:, 1]) - v[_lo][:, 1], 0); _D = np.linalg.norm(b[:, None] - b[_lo][None], axis=2); _n = _D.argmin(1); log("soft lip gap mm", (_g * 1000).round(1).max())
_s = smooth(.034, 0, _D.min(1)) * (~np.isin(np.arange(len(b)), _hi)) * smooth(.002, -.002, b[:, 1] - b[_lo][_n, 1] - .004); raw["soft"] = v + np.stack([0 * _s, (1.25 * _g[_n] + .0012) * _s, 0 * _s], 1)
fc = b[BF[FACE]].mean(1); face = Cage.of(FACE[fc[:, 2] > -.105 + .05 * smooth(.2, .3, fc[:, 1])], raw); mouth = Cage.of(MOUTH, raw); balls = [Cage.of(part(f"helper-{s_}-eye"), raw) for s_ in "lr"]
C0 = np.array([0, .03, -.10]); UVF, ok = discuv(face.F, face.K["base"], C0, pole=(0, -.05, 1), rounds=60); _u = UVF[ok].reshape(-1, 2); face = Cage(face.F[ok], fit((UVF[ok] - _u.min(0)) / (_u.max(0) - _u.min(0)).max(), (.004, .004, .66, .66)), face.K)
for c in balls:
    for k in c.K: m_ = c.K[k].mean(0); c.K[k] = m_ + (c.K[k] - m_) * .93 + np.array([0, 0, -.007])
    v = c.K['snarl']; m_ = v.mean(0); c.K['snarl'] = m_ + (v - m_) * 1.04 + np.array([0, 0, -.012])
for c, bx in zip([mouth, *balls], ((.68, .01, .84, .17), (.68, .19, .76, .27), (.78, .19, .86, .27))): u = c.UV.reshape(-1, 2); c.UV = fit((c.UV - u.min(0)) / (u.max(0) - u.min(0)), bx)

# ---------------------------------------------------------------- the veil: rows run front to back, columns from one hem over the crown to the other
NR, NA, ND, NI = 30, 15, 9, 3; R0 = np.random.default_rng(8); rows = []; tips = []
zs = np.concatenate([[.045, .085, .099], np.linspace(.096, .0, 8), -.02 - .322 * np.sin(np.linspace(0, 1, NR - 8) * np.pi / 2)])
spike = np.zeros(NR + 3); centre = np.arange(NR + 3).astype(float); at = [2, 7, 12, 16, 21, 25, 30]; ln = [.20, .05, .13, .07, .17, .06, .10]; near_ = np.array([np.argmin(np.abs(np.array(at) - i)) for i in range(NR + 3)])
def section(i, side_shift=0):
    z = zs[i]; inner = max(0, 2 - i); r = np.sqrt(max(1 - ((z + .02) / .322) ** 2, .00002)) if z < -.02 else 1 - 1.6 * (z + .02) ** 2 * 6; ax, h = (.196 - .010 * np.cos(i * 1.3)) * r, (.232 + .024 * smooth(.08, -.10, z)) * r; ax -= .025 * inner; h -= .022 * inner; pts = []; t = max(i, 6) / (NR + 2)
    ph = t * 25 + .6; a = np.linspace(np.pi, 0, NA); fo = (.5 * np.sin(ph - .9 + 1.5 * np.cos(a)) + .5 * np.sin(ph * 1.9 + 2.1 * np.cos(a) + 1.1)) * .020 * smooth(.25, 1, np.abs(np.cos(a))) * min(1, r * 1.4); arc = np.stack([(ax + fo) * np.cos(a), .085 + h * np.sin(a) ** .92 + .026 * r * np.exp(-((a - np.pi / 2) / .30) ** 2), 0 * a + z + .010 * np.sin(a) * (z > .05)], 1)
    def drop(sg):
        j = near_[i]; hem = -.198 - .012 * np.sin(t * 9 + sg) - .46 * ln[(j + (sg > 0) * 3) % 7] * np.exp(-((i - at[j]) / 1.25) ** 2); zc = zs[at[j]]; o = []
        for s_ in np.linspace(0, 1, ND + 1)[1:]:
            f = np.sin(ph + sg * .9 + .5 * s_) * .5 + .5 * np.sin(ph * 1.9 + sg * 2 + 1.1); e = s_ ** 3; x = ax * (1 - .10 * s_ + .10 * s_ ** 2) + (.020 * f + .026 * f * smooth(0, .7, s_)) * min(1, r * 1.6); o.append((sg * x, .085 + (hem - .085) * s_ ** (.92), z + (zc - z) * .72 * e + .012 * np.sin(ph * 1.3 + 2) * s_))
        for k_ in range(NI): q = o[ND - 1 - k_]; u_ = (k_ + 1) / NI; o.append((q[0] - sg * (.014 + .006 * u_) * min(1, r * 1.5), q[1] + .012 * (k_ == 0), q[2]))
        return o
    l, r_ = drop(-1), drop(1); return np.array(l[::-1] + arc.tolist() + r_)
V = np.stack([section(i) for i in range(NR + 3)]); veil = strip(V, (.003, .548, .997, .997)); NC = V.shape[1]
mouth = lipbag(face, mouth, (.683, .013, .837, .167), ((1, 0), (.84, .010), (.60, .028), (.36, .042), (.16, .048), (.0005, .050)))
cage = Cage.join([face, mouth, *balls, veil]); SC = .94; SH = np.array([0, -.040, .045])
for k in cage.K: cage.K[k] = (cage.K[k] + SH) * SC
hi = Sculpt(cage, LEVEL); part = hi.w["part"]; isface, isveil, ball = part == 0, part == 4, (part == 2) | (part == 3)

# ---------------------------------------------------------------- cutting and weathering
EY = np.abs(hi.P[ball]).mean(0) * (1, 1, 1); EY[2] = hi.P[ball][:, 2].mean(); log("eye", EY.round(3)); LIPY = hi.P[hi.w['part'] == 1][:, 1].max()
p0 = hi.P.copy(); X_, Y_, Z_ = p0.T; stone = (part != 1)
def chip(p, n, d, rough, seed):                                  # break off everything beyond a plane, leaving a rough face
    n = unit(np.array(n, float)); e = p @ n - d; j = rough * fbm(p, 16, 5, .55, 1, seed); m = e > j; return np.where(m[:, None], p - n * (e - j)[:, None], p), smooth(0, .006, e - j)
def rill(x, y):                                                  # tear channels: distance across the nearest one, and how far down it is
    ax = np.abs(x); sg = x > 0; best = np.full(len(x), 9.); 
    for x0, x1, y1, s_ in PATHS: t = np.clip((EY[1] - .012 - y) / (EY[1] - y1), 0, 1.3); c = x0 + (x1 - x0) * t ** 1.2 + .0045 * np.sin(y * 62 + s_ * 2 + sg * 1.5) * smooth(0, .3, t); d = np.where(y < EY[1] - .008, np.abs(ax - c) / (.6 + .5 * t), 9); best = np.minimum(best, d)
    return best
PATHS = [(EY[0] - .008, EY[0] + .015, -.30, 0), (EY[0] + .020, EY[0] + .042, -.30, 1)]          # both run clear of the mouth corners
ch = np.zeros(len(p0)); q = p0.copy()
for n, d, r_, s_, on in (((.62, .74, .25), .236, .045, 3, isveil), ((-.9, .25, .45), .205, .02, 5, isveil), ((.2, -.35, .9), .177, .010, 7, isface), ((-.35, .9, .55), .300, .022, 6, isveil)):
    a, m = chip(q, n, d, r_, s_); q = np.where(on[:, None], a, q); ch = np.maximum(ch, m * on)
hi.P = q; hi.N = normals(q, hi.T)
front = smooth(.0, .5, hi.N0[:, 2]) * isface; dr = rill(X_, Y_); groove = np.exp(-(dr / .0062) ** 2) * front * smooth(LIPY - .20, LIPY - .10, Y_) * smooth(.005, .016, cKDTree(hi.P[hi.w['part'] == 1]).query(hi.P)[0])          # and never cut into the lips
sock = np.exp(-(((np.abs(X_) - EY[0]) / .036) ** 2 + ((Y_ - EY[1] - .010) / .024) ** 2)) * isface * smooth(.0, .4, hi.N0[:, 2]); lid = np.exp(-(((np.abs(X_) - EY[0]) / .030) ** 2 + ((Y_ - EY[1]) / .011) ** 2)) * isface
FILL = {}
hollow = np.exp(-(((np.abs(X_) - .088) / .022) ** 2 + ((Y_ + .055) / .045) ** 2)) * isface * smooth(.0, .4, hi.N0[:, 2]); brow = np.exp(-(((np.abs(X_) - EY[0] + .006) / .034) ** 2 + ((Y_ - EY[1] - .040 + .35 * (np.abs(X_) - EY[0])) / .011) ** 2)) * isface
FILL['soft'] = hi.N0 * (.0072 * groove)[:, None]          # healed, the channels fill in
hi.push(-.015 * hollow + .007 * brow - .019 * sock * (1 - lid) - .0075 * groove)
warp = p0 + .012 * np.stack([fbm(p0, 13, 3, .5, 0, s_) for s_ in (51, 52, 53)], 1); flute = fbm(warp * (1, .16, 1), 62, 4, .55, 1, 60); strata = fbm(warp * (.25, 1, .25), 34, 4, .55, 0, 61); lump = fbm(warp, 11, 4, .5, 0, 62)
ex = np.where(isface, .34 + .5 * smooth(.02, .16, Y_ - EY[1]) + .3 * (1 - smooth(.05, .5, hi.N0[:, 2])), 1.) * stone * (1 - .8 * np.minimum(1, sock * 1.5)) * (1 - .7 * ball) * (1 - .6 * isveil * smooth(.05, .085, Z_)); down = smooth(.12, -.25, Y_)
hi.push(ex * (.0060 * (flute - .1) * (.35 + .65 * down) * (1 - ch) + .0040 * strata * (1 - .5 * down) + .0050 * lump))
f1, f2, fid = worley(warp, 30, 71); pits = smooth(.30, .12, f1) * smooth(-.1, .4, fbm(p0, 9, 3, .5, 0, 72)); hi.push(-ex * .0050 * pits - .0024 * stone * (1 - lid) * smooth(.24, .10, worley(p0, 95, 73)[0]) * smooth(-.2, .3, fbm(p0, 20, 2, .5, 0, 74)))
cx = .030 + .030 * fbm(np.stack([0 * X_, Y_, 0 * X_], 1), 14, 4, .6, 0, 81) + .16 * np.maximum(Y_ - EY[1], 0); crack = np.exp(-(np.abs(X_ - cx) / .0022) ** 1.3) * smooth(EY[1] + .015, EY[1] + .04, Y_) * (hi.N0[:, 2] > -.1)
g1, g2, gid = worley(warp, 8.5, 83); web = np.exp(-((g2 - g1) / .022)) * smooth(-.05, .25, fbm(p0, 6, 2, .5, 0, 84)) * np.where(isface, .5, 1) * (1 - groove) * (1 - sock); hi.push(-(.0085 * crack + .0040 * web) * stone + .0045 * (gid - .5) * smooth(0, .12, g2 - g1) * ex * smooth(0, .3, fbm(p0, 6, 2, .5, 0, 84)))
hi.push(stone * (.0011 * fbm(p0, 105, 4, .62, 0, 90) * np.where(ball | (lid > .4), .3, 1)))
cav = hi.cavity(8); up = hi.N[:, 1]; ao = hi.ao(12 if DRAFT else 40, .16)
wet = np.clip(np.exp(-(dr / .013) ** 2) * front * 1.1 + .5 * sock * (Y_ < EY[1]) + .75 * isveil * smooth(-.12, -.3, Y_), 0, 1)
mn = fbm(warp, 17, 5, .6, 0, 95); moss = smooth(.02, .30, mn + .50 * smooth(.1, .8, up) - 90 * np.minimum(cav, 0).clip(-.004) + .30 * (1 - ao) - .30 - .75 * isface * smooth(.55, .1, np.abs(X_) * 6) + .25 * isveil * smooth(.05, -.2, Y_)) * stone * (1 - ball) * (1 - .8 * ch) * (1 - .9 * np.minimum(1, 2 * lid + groove)) * (1 - isface * smooth(EY[1] + .05, EY[1] + .01, Y_) * smooth(.125, .110, np.abs(X_)))
hi.push(moss * (.0050 + .0042 * fbm(p0, 130, 3, .7, 2, 96) + .003 * fbm(p0, 45, 2, .5, 2, 97))); cav2 = hi.cavity(5)
if "CLAY" in os.environ:
    import sys; sys.path.insert(0, os.environ["CLAY"]); from look import look, sheet
    c3 = mix(np.ones((len(p0), 3)) * .62, hexc("56703a"), moss[:, None]); c3 = np.where((part == 1)[:, None], .1, c3) * (1 - .5 * wet[:, None]);c3=np.repeat(c3,1,0); I = [look(hi.P, hi.T, yaw=y, c=np.array([0, 0, 0]), scale=1.45, N=640, col=c3) for y in (0, -45, 90, 180)]; sheet(I, 4, os.environ["CLAY"] + "/clay.png"); log(hi.P.min(0), hi.P.max(0)); raise SystemExit

# ---------------------------------------------------------------- bake
edge = np.where(cage.fpart == 0, .0150, np.where(cage.fpart == 4, .024, np.where(cage.fpart == 1, 9., .010))); T, U = hi.low(edge); bk = Bake(hi, T, U, 512 if DRAFT else 1024, 2); s = bk.sample
P_ = s(p0); wp = s(warp); x, y, z = P_.T; f = lambda v: s(v)[:, 0]; cv, c2, mo, we, ao_, pr, fl, st, lu, ck, cr, gi, chp = map(f, (cav, cav2, moss, wet, ao, part.astype(float), flute, strata, lump, web, crack, gid, ch))
n1, n2, n3 = fbm(P_, 6, 4, .55, 0, 141), fbm(P_, 120, 3, .65, 0, 142), fbm(wp, 26, 4, .6, 0, 143)
col = mix(hexc("50575b"), hexc("868d8e"), smooth(-.55, .55, n1 + .8 * st)[:, None]); col = mix(col, hexc("6f6253"), (.42 * smooth(.0, .5, n3 + .4 * st))[:, None]); col = mix(col, hexc("a3a6a2"), (.6 * chp)[:, None]); col *= (1 + .10 * n2 + .09 * (gi - .5))[:, None]
col *= np.clip(1 + cv * 105, .42, 1.32)[:, None] * np.clip(1 + c2 * 170, .7, 1.25)[:, None]
streak = smooth(.0, .5, fbm(wp * (1, .10, 1), 48, 3, .6, 0, 150) + .25 * smooth(.1, -.2, y)); col *= (1 - .42 * streak)[:, None]                                   # black rain streaks
l1, l2, lid_ = worley(P_ + .004 * fbm(P_, 60, 2)[:, None], 34, 160); on = (lid_ > .68) & (mo < .4) & (we < .4) & ((pr > 3.5) | (y > EY[1] + .10) | (np.abs(x) > .11)); r_ = .14 + .20 * ((lid_ * 97) % 1); ring = smooth(r_, r_ - .10, l1 + .30 * np.abs(n3) + .10 * n2) * on; tone = np.where(((lid_ * 53) % 1 < .45)[:, None], hexc("97713a"), hexc("a5ab95")); col = mix(col, tone * (.75 + .4 * smooth(0, r_, l1)[:, None] + .2 * n2[:, None]), (.7 * ring)[:, None])
col = mix(col, mix(hexc("26361a"), hexc("6e8a34"), smooth(-.4, .55, n2 + .8 * n3 + 60 * c2)[:, None]) * np.clip(1 + c2 * 160, .5, 1.5)[:, None], (np.clip(mo * 1.15, 0, 1))[:, None]); col = mix(col, hexc("3f4a30") * (1 + .3 * n2[:, None]), (.45 * smooth(.1, .5, n3) * we * (1 - mo))[:, None])
col *= (1 - .50 * we * (1 - .6 * mo))[:, None]; col *= (1 - .75 * np.clip(cr + .55 * ck, 0, 1) * (1 - mo))[:, None]
inside = np.round(pr) == 1; col = np.where(inside[:, None], hexc("070504"), col); ballm = (np.round(pr) == 2) | (np.round(pr) == 3); col = np.where(ballm[:, None], hexc("8d897f") * (1 + .1 * n2[:, None]), col); bk.ao = np.where(inside, .1, ao_); col *= (.50 + .50 * bk.ao)[:, None]
bc_ = np.stack([np.sign(x) * EY[0], 0 * y + EY[1], z], 1) - P_; Rb = np.ptp(p0[ball][:, 1]) / 2; er = np.hypot(bc_[:, 0], bc_[:, 1] - .001) / Rb; look_ = ballm & (z > EY[2]); cut_ = np.exp(-((er - .52) / .05) ** 2) + smooth(.24, .19, er)
col = np.where(look_[:, None], hexc("a39e92") * (1 + .08 * n2[:, None]) * (1 - .82 * np.clip(cut_, 0, 1)[:, None]) * (1 - .30 * smooth(.54, .48, er)[:, None]), col); col = np.where((np.round(pr) == 0)[:, None], col * 1.42 + .012, col)      # carved iris; the face is a paler stone than its veil
rough = np.clip(.86 - .05 * n2 - .62 * we * (1 - mo) + .1 * mo, .12, 1); rough = np.where(ballm, .16, rough)

# water: ribbons laid in the channels, following every shape key; flowers' places; drip tips
def lift(k):
    if k == "base": return hi.P
    Nk = normals(hi.K[k], hi.T); D = hi.P - hi.K["base"]; a = (D * hi.N0).sum(1); return hi.K[k] + a[:, None] * Nk + (D - a[:, None] * hi.N0) + FILL.get(k, 0)
KP = {k: lift(k) for k in hi.K}; KN = {k: normals(v, hi.T) for k, v in KP.items()}
def onto(xy, N=1600, L=.26):                                      # which triangle of the face lies under a front-view point
    t = hi.T[isface[hi.T[:, 0]] & (hi.N[hi.T].mean(1)[:, 2] > .05)]; t = t[np.argsort(hi.P[t][:, :, 2].mean(1))].astype(np.int32); uv = f32((hi.P[:, :2] / (2 * L) + .5) * N); idx = np.full(N * N, -1, np.int32); bc = np.zeros((N * N, 2), np.float32); from_ = np.ascontiguousarray(t)
    import stillness_common as sc; sc._C.raster(fp(f32(uv)), ip(from_), len(from_), N, ip(idx), fp(bc)); p = np.clip(((xy / (2 * L) + .5) * N).astype(int), 0, N - 1); q = p[:, 1] * N + p[:, 0]; b_ = bc[q]; return idx[q] >= 0, t[idx[q]], np.stack([1 - b_.sum(1), b_[:, 0], b_[:, 1]], 1)
VW, FW, UW = {k: [] for k in KP}, [], []; o = 0; jaw = []
for sg in (-1, 1):
    for j, (x0, x1, y1, s_) in enumerate(PATHS):
        ys = np.linspace(EY[1] - .014, -.325 + .03 * j, 44); A = []; t = np.clip((EY[1] - .012 - ys) / (EY[1] - y1), 0, 1.3); c = x0 + (x1 - x0) * t ** 1.2 + .0045 * np.sin(ys * 62 + s_ * 2 + (sg > 0) * 1.5) * smooth(0, .3, t); w_ = (.0036 + .0036 * smooth(0, .25, t)) * (1.15 - .3 * j)
        P5 = np.stack([np.stack([sg * c + w_ * q, ys], 1) for q in np.linspace(-1, 1, 5)], 1); ok, tr_, bw_ = onto(P5.reshape(-1, 2)); ok = ok.reshape(44, 5); last = 0
        while last < 43 and ok[last + 1].all() and KN["base"][tr_.reshape(44, 5, 3)[last + 1, 2, 0], 2] > .12: last += 1
        jaw.append((round(float(sg * c[last]), 4), round(float(ys[last]), 4)))
        q = np.einsum("ij,ijk->ik", bw_, KP["base"][tr_]).reshape(44, 5, 3)[: last + 1]; ref = np.stack([sg * c, ys], 1)[: last + 1]; zz = np.array([np.median(q[max(0, i - 3): i + 4, 2, 2]) for i in range(last + 1)]); good = (np.abs(q[..., 2] - zz[:, None]).max(1) < .017); good[0] = good[:6].any() and good[0]
        for kk in KP: e_ = np.einsum("ij,ijk->ik", bw_, KP[kk][tr_]).reshape(44, 5, 3)[: last + 1]; good &= np.linalg.norm(e_[:, 4] - e_[:, 0], axis=1) < .030
        gi_ = np.where(good)[0]; log("water strip", sg, j, "rows", last + 1, "repaired", int((~good).sum()))
        for k in KP:
            p = np.einsum("ij,ijk->ik", bw_, KP[k][tr_]).reshape(44, 5, 3); nn = unit(np.einsum("ij,ijk->ik", bw_, KN[k][tr_])).reshape(44, 5, 3); nn = unit(nn[:, 2:3] * np.ones((1, 5, 1)))
            for a_ in (p, nn): a_[: last + 1] = np.stack([np.interp(np.arange(last + 1), gi_, a_[gi_, i, j_]) for i in range(5) for j_ in range(3)], 1).reshape(-1, 5, 3)
            m_ = p.mean(1); 
            for _ in range(2): m_[1:-1] = (m_[:-2] + 2 * m_[1:-1] + m_[2:]) / 4
            p = m_[:, None] + (p - p.mean(1, keepdims=True)) * (1, 1, .6); p = p + nn * (np.array([.0002, .0024, .0034, .0024, .0002])[None, :, None])
            r = p[last].copy()
            for i in range(last + 1, 44): u_ = (i - last) / (44 - last); p[i] = r.mean(0) + (r - r.mean(0)) * (1 - u_) ** .6 * .9 + np.array([.0015 * np.sin(i * .7), ys[i] - ys[last], -.004 * u_]); p[i][:, 2] += np.array([0, .7, 1, .7, 0]) * .0035 * (1 - u_)
            VW[k].append(p.reshape(-1, 3))
        i, q = np.meshgrid(np.arange(43), np.arange(4), indexing="ij"); a_ = (o + i * 5 + q).ravel(); FW.append(np.stack([a_, a_ + 5, a_ + 1, a_ + 1, a_ + 5, a_ + 6], 1).reshape(-1, 3)); UW.append(np.stack([np.tile(np.linspace(0, 1, 5), 44), np.repeat(np.linspace(0, 1, 44), 5)], 1)); o += 220
FW = np.concatenate(FW); UW = np.concatenate(UW); VW = {k: np.concatenate(v) for k, v in VW.items()}; NW = {k: normals(v, FW) for k, v in VW.items()}
if NW["base"][:, 2].mean() < 0: FW = FW[:, ::-1]; NW = {k: -v for k, v in NW.items()}
_, vi = np.unique(bk.vid, return_index=True); fn = np.cross(bk.pos[bk.T[:, 1]] - bk.pos[bk.T[:, 0]], bk.pos[bk.T[:, 2]] - bk.pos[bk.T[:, 0]]); fn = unit(fn); flat = np.full(bk.weld.max() + 1, 1.); np.minimum.at(flat, bk.weld[bk.T].ravel(), np.einsum('ijk,ik->ij', bk.nrm[bk.T], fn).ravel())
_e = np.sort(np.stack([bk.weld[bk.T], np.roll(bk.weld[bk.T], -1, 1)], 2).reshape(-1, 2), 1); _u, _c = np.unique(_e, axis=0, return_counts=True); flat[np.unique(_u[_c == 1])] = 0; lown = np.zeros_like(hi.N); lown[bk.vid] = bk.nrm; seat = np.zeros(len(hi.P), bool); seat[bk.vid] = (flat[bk.weld] > .80) & ((bk.nrm * hi.N[bk.vid]).sum(1) > .77)          # flowers sit on vertices of the light mesh, on flat places only
cand = np.where(seat & ((moss > .6) & (hi.N[:, 1] > -.1) & (hi.N[:, 2] > -.3) & isveil & (Y_ > -.22) | (moss > .75) & isface & (hi.N[:, 2] > 0) & (Y_ > EY[1] + .06)))[0]; pick = []
for i in np.random.default_rng(4).permutation(cand):
    if all(np.linalg.norm(hi.P[i] - hi.P[j]) > .026 for j in pick): pick.append(i)
    if len(pick) == 64: break
flowers = [round(float(v), 4) for i in pick for v in (*hi.P[i], *lown[i])]; low = np.where(isveil & (hi.P[:, 1] < -.225))[0]; tips = []
for i in low[np.argsort(hi.P[low, 1])]:
    if all(np.linalg.norm((hi.P[i] - hi.P[j]) * (1, .2, 1)) > .045 for j in tips): tips.append(i)
    if len(tips) == 9: break
tips = [round(float(v), 4) for i in tips for v in hi.P[i]]; log("flowers", len(pick), "tips", len(tips) // 3, "jaw", jaw)
def aux(g):
    m = g.mat(name="water", pbrMetallicRoughness=dict(roughnessFactor=.05, metallicFactor=0)); g.mesh("water", VW["base"], NW["base"], FW, UW, {k: (VW[k] - VW["base"], NW[k] - NW["base"]) for k in ("open", "blink", "snarl", "hurt", "soft")}, m); g.no[0]["extras"] = dict(flowers=flowers, tips=tips, jaw=[v for j_ in jaw for v in j_], eye=[round(float(v), 4) for v in EY])
finish(hi, bk, "grief", col, rough, mo, q=(84, 86, 78), aux=aux, fill=FILL)
