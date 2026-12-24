"""Numbness: a face going under ice. The features are almost gone; frost has grown over everything but a clear patch where something still looks out.
The `soft` key is the thaw: the real face comes back up. Run: HUMAN_CACHE=... python numb.py  ->  play/demons/numb.glb"""
from stillness_common import *
DRAFT = "DRAFT" in os.environ; LEVEL = 3 if DRAFT else 4

MIX = head((["asian-female-young"], .35), (["caucasian-female-young"], .30), (["caucasian-male-young"], .20), (["african-female-young"], .15))
mac = {"head/head-oval": .6, "eyes/*-eye-scale-incr": .7, "eyes/*-eye-height2-incr": .4, "mouth/mouth-upperlip-volume-incr": .3, "mouth/mouth-lowerlip-volume-incr": .3, "chin/chin-width-decr": .3, "cheek/*-cheek-bones-incr": .3}
SHUT = 1.55; base_ = {"eye-*-closure": SHUT, "mouth-elevation": .0}
X = {"base": {}, "open": {"mouth-open": 1.05}, "blink": {}, "snarl": {"mouth-open": 1.35, "mouth-retraction": .8, "mouth-upward-retraction": .5, "eyebrows-*-down": 1.6, "nose-*-elevation": .4, "nose-compression": .6},
     "hurt": {"mouth-open": .45, "mouth-part-later": .9, "eyebrows-*-inner-up": 1.3, "mouth-retraction": .5}, "soft": {"mouth-corner-puller": .85, "eyebrows-*-inner-up": .35, "eyebrows-*-up": .3, "eye-*-closure": .30 - SHUT, "eye-*-slit": .35}}
B = MIX + blend(mac) + blend(base_); raw = {k: B + blend(v) for k, v in X.items()}; EYECLOSE = blend({"eye-*-closure": SHUT - .30})
_q = B[np.unique(BF[FACE])]; H = np.ptp(_q[:, 1]); S = .56 / H; O = np.array([0, (_q[:, 1].max() + _q[:, 1].min()) / 2 - .02 * H, _q[:, 2].mean() + .02 * H]); raw = {k: (v - O) * S for k, v in raw.items()}; EYECLOSE *= S
def big(p):
    c = np.array([0, -.03]); r = np.linalg.norm((p[:, :2] - c) * (1, .8), axis=1); w = smooth(.24, .05, r) * smooth(-.08, .04, p[:, 2]); q = p.copy(); q[:, :2] = c + (p[:, :2] - c) * (1 + .22 * w)[:, None]; q[:, 1] += .010 * w; return q
rawb = {k: big(v) for k, v in raw.items()}; bl = big(raw["soft"] + EYECLOSE) - rawb["soft"]; face = Cage.of(FACE, rawb); F, P = face.F, face.K["base"]; ids = np.unique(BF[FACE]); C0 = np.array([0, .0, -.02])
d = unit(diffuse(F, P, 70) - C0); rad = np.linalg.norm(P - C0, axis=1)[:, None]; L = C0 + d * diffuse(F, rad, 500)
def egg(d):
    y = d[:, 1]; a = np.stack([.188 * (1 + .10 * y), np.where(y > 0, .300, .272) * np.ones(len(d)), np.where(d[:, 2] > 0, .176, .205) * (1 + .04 * y)], 1); return 1 / ((np.abs(d / a) ** 2.08).sum(1) ** (1 / 2.08))
near = (smooth(.05, .62, d[:, 2]) * smooth(-.95, -.72, d[:, 1]))[:, None]; form = C0 + d * egg(d)[:, None]; feat = (P - L) * near
lids = np.abs(EYECLOSE[ids]).max(1) > 1e-4; calm = diffuse(F, feat, 26)                            # what is left of the face after the frost has worn it down
gone = calm * .42 + feat * .05; K = {"base": form + gone}; K["base"] = K["base"] + bl[ids] * .55 * near
mv = lambda k: (face.K[k] - P) * smooth(-.1, .3, d[:, 2])[:, None]
K["open"] = K["base"] + mv("open") * .95; K["snarl"] = form + feat * .78 + calm * .25 + mv("snarl") * 1.05 + np.array([0, -.020, .0]) * smooth(-.02, -.16, P[:, 1])[:, None] * near; wide = smooth(-.1, .3, d[:, 2])[:, None]; K["blink"] = K["base"] + bl[ids] * .74 * wide     # `blink` closes the thawed (`soft`) eyes; frozen lids are shut already
q = np.linalg.norm(K["base"] - np.array([-.13, .11, .13]), axis=1); K["hurt"] = form + calm * .55 + feat * .30 + bl[ids] * .55 * near + mv("hurt") - d * (.036 * smooth(.14, .02, q) * (1 + .6 * fbm(P, 38, 2, .5, 1)))[:, None]; K["soft"] = form * .4 + L * .6 * np.array([1, 1, 1]) * near + form * .6 * (1 - near) + feat * 1.04 + mv("soft")
BROW = lambda ax: .070 + .014 * (1 - ((ax - .112) / .055) ** 2) - .10 * np.maximum(ax - .13, 0); _x, _y = np.abs(K["soft"][:, 0]), K["soft"][:, 1]
K["soft"] += d * (.0075 * np.exp(-((_y - BROW(_x)) / .011) ** 2) * smooth(.030, .060, _x) * smooth(.185, .140, _x) * smooth(.1, .4, d[:, 2]))[:, None]      # soft brows
mr = np.unique(BF[MOUTH]); lip = np.array([i for i, g_ in enumerate(ids) if g_ in set(mr)]); lb = P[lip]; mid_ = np.array([np.interp(x_, [lb[:, 0].min(), 0, lb[:, 0].max()], [lb[lb[:, 0].argmin(), 1], (lb[np.abs(lb[:, 0]) < .01, 1].min() + lb[np.abs(lb[:, 0]) < .01, 1].max()) / 2, lb[lb[:, 0].argmax(), 1]]) for x_ in lb[:, 0]]); lo_ = lip[lb[:, 1] < mid_]; hi_ = lip[lb[:, 1] >= mid_]
for k, a_ in (("open", .5), ("base", 1.12), ("blink", 1.12), ("soft", 1.6)):       # lips meet
    v = K[k] if k != "open" else K["base"]; up_ = v[hi_][np.argsort(v[hi_][:, 0])]; g_ = np.interp(v[lo_][:, 0], up_[:, 0], up_[:, 1]) - v[lo_][:, 1]; D_ = np.linalg.norm(P[:, None] - P[lo_][None], axis=2); n_ = D_.argmin(1); K[k] = K[k].copy(); K[k][:, 1] += a_ * np.maximum(g_, 0)[n_] * smooth(.032, 0, D_.min(1)) * (~np.isin(np.arange(len(P)), hi_)) * smooth(.002, -.002, P[:, 1] - P[lo_][n_, 1] - .004)
rim0 = face.K; face = Cage(F, face.UV, K)
def inner(f, box, sc=1.):
    c = Cage.of(f, rawb); o = c.K["base"]; near_ = np.unique(np.array([np.linalg.norm(P - v, axis=1).argmin() for v in o])); hit = near_[np.array([np.linalg.norm(o - P[i], axis=1).min() < 1e-6 for i in near_])]; use = hit if len(hit) > 8 else near_[np.argsort(np.array([np.linalg.norm(o - P[i], axis=1).min() for i in near_]))[:24]]
    c.rim = use; c.K = {k: carry(v, rim0[k if k != "blink" else "base"][use], K[k if k != "blink" else "base"][use], 4 if len(hit) > 8 else 1) for k, v in {**c.K, "blink": c.K["base"]}.items()}; u = c.UV.reshape(-1, 2); c.UV = fit((c.UV - u.min(0)) / (u.max(0) - u.min(0)), box); return c
mouth = lipbag(face, Cage.of(MOUTH, rawb), (.843, .013, .982, .157), ((1, 0), (.92, .010), (.86, .032), (.66, .060), (.25, .068), (.0005, .070)), P); balls = [inner(part(f"helper-{s_}-eye"), b_) for s_, b_ in (("l", (.84, .18, .91, .25)), ("r", (.915, .18, .985, .25)))]
LIPS = mouth.rim; log('lip', len(LIPS), K['base'][LIPS].min(0).round(3), K['base'][LIPS].max(0).round(3))
for c in balls:
    for k in c.K: m_ = c.K[k].mean(0); c.K[k] = m_ + (c.K[k] - m_) * (.90 if k == "soft" else .55) + np.array([0, 0, -.001 if k == "soft" else -.032 if k == "hurt" else -.02])
    m_ = c.K["base"].mean(0); c.K["blink"] = c.K["base"] + (c.K["soft"] - c.K["soft"].mean(0)) * -.10 + np.array([0, 0, -.006])          # the eyeball gives way while a lid passes over it
UVF, ok = discuv(F, K["soft"], C0, pole=(0, -.05, 1), rounds=60, box=(.004, .004, .815, .815)); face = Cage(F[ok], UVF[ok], K)
if "CLAY" in os.environ:
    import sys; sys.path.insert(0, os.environ["CLAY"]); from look import look, sheet
    I = []; cg = Cage.join([face, mouth, *balls])
    for k in K: s = Sculpt(Cage(cg.F, cg.UV, {"base": cg.K[k]}), 2); col = np.where((s.F.max() >= 0) & np.isin(np.arange(len(s.P)), np.unique(s.F[np.isin(s.src, np.where(cg.fpart == 1)[0])]))[:, None], .15, .8) * np.ones((1, 3)); I += [look(s.P, s.T, yaw=y, c=np.zeros(3), scale=1.4, col=col) for y in ((0, 45, 90) if k == "base" else (0, 40))]
    sheet(I, 7, os.environ["CLAY"] + "/clay.png"); raise SystemExit

# ---------------------------------------------------------------- closing the shell, growing ice on it
b = K["base"]; ang = np.linspace(0, 2 * np.pi, 21)[:-1]; back = -unit(np.array([0, -.05, 1.])); e1 = np.array([1., 0, 0]); e2 = np.cross(back, e1); rows = []
for a in np.radians([2, 14, 27, 40]): dd = unit(np.cos(a) * back + np.sin(a) * (np.cos(ang)[:, None] * e1 + np.sin(ang)[:, None] * e2)); rows.append(C0 + dd * egg(dd)[:, None] * (.985 if a < .6 else .96))
bcap = strip(np.array(rows), (.84, .27, .985, .40), True); ed = np.sort(np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2), 1); u, c = np.unique(ed, axis=0, return_counts=True); rim = np.setdiff1d(u[c == 1], LIPS); r = b[rim]; r = r[(r[:, 2] < .10) & (r[:, 1] < -.02) & (np.abs(r[:, 1]) > .09) | (r[:, 2] < .05)]
rc = r.mean(0); an = np.arctan2(r[:, 2] - rc[2], r[:, 0] - rc[0]); o = np.argsort(an); th = np.linspace(-np.pi, np.pi, 21)[:-1]; per = lambda x: np.interp(th, np.r_[an[o] - 2 * np.pi, an[o], an[o] + 2 * np.pi], np.r_[x[o], x[o], x[o]]); L0 = np.stack([per(r[:, i]) for i in range(3)], 1); log("neck", len(r), r.min(0).round(3), r.max(0).round(3))
low_ = rc + np.array([0, -.035, .01]); ncap = strip(np.stack([L0 * 1.01 - rc * .01, mix(L0, low_, .35), mix(L0, low_, .7) + (0, -.012, 0), mix(L0, low_, .97) + (0, -.016, 0)]), (.84, .42, .985, .55), True)
for c in (bcap, ncap):
    v = c.K["base"]; g = np.cross(v[c.F[:, 2]] - v[c.F[:, 0]], v[c.F[:, 3]] - v[c.F[:, 1]])
    if (g * (v[c.F].mean(1) - C0)).sum() < 0: c.F = c.F[:, ::-1]; c.UV = c.UV[:, ::-1]
cage = Cage.join([face, mouth, *balls, bcap, ncap]); hi = Sculpt(cage, LEVEL); part = hi.w["part"]; ballh = (part == 2) | (part == 3); inh = part == 1; ice = ~ballh & ~inh; skin = part == 0
p0 = hi.P.copy(); X_, Y_, Z_ = p0.T; q0 = unit(p0 - C0); N0 = hi.N.copy(); EY = np.abs(p0[ballh]).mean(0); EY[2] = p0[ballh][:, 2].mean(); log("eye", EY.round(3)); wp = p0 + .02 * np.stack([fbm(p0, 9, 3, .5, 0, s_) for s_ in (1, 2, 3)], 1)
wind_ = unit(np.array([-.50, .42, -.80]))
# frost: thick on the crown, the back and the windward side; a clear patch is left where the eyes and the mouth are
win = np.sqrt((X_ / .150) ** 2 + ((Y_ + .030) / np.where(Y_ > -.03, .185, .200)) ** 2); win = np.where(Z_ > -.02, win, 9)
fj = fbm(p0 + .03 * np.stack([fbm(p0, 26, 4, .6, 0, s_) for s_ in (13, 14, 15)], 1), 24, 5, .66, 1, 16)
frost = smooth(.84, 1.16, win + .38 * (fj - .25) + .10 * fbm(p0, 9, 2, .5, 0, 11)) * ice; frost = np.maximum(frost, .30 * smooth(.25, .8, fj) * ice)      # feathers creeping in, a thin film everywhere
lee = smooth(-.55, .6, q0 @ unit(np.array([-.45, .62, -.55]))); crust = lee * smooth(1.05, 2.0, win) * ice
g1, g2, gid = worley(wp * (1, .8, 1), 9.0, 21); g3 = np.exp(-(g2 - g1) / .012); crk = g3 * smooth(-.25, .1, fbm(p0, 5, 2, .5, 0, 22)); v1, v2, _ = worley(wp + .003 * fbm(p0, 50, 2)[:, None], 24, 23); fine = np.exp(-(v2 - v1) / .02) * smooth(.0, .35, fbm(p0, 7, 2, .5, 0, 24))
fern = fbm(p0 + .035 * np.stack([fbm(p0, 22, 4, .6, 0, s_) for s_ in (31, 32, 33)], 1), 38, 5, .68, 1, 34); bub, _, bid = worley(p0, 75, 41); bubble = smooth(.30, .18, bub) * (bid > .72)
hi.push(ice * (.0035 * fbm(p0, 7, 3) * (1 - .5 * skin * smooth(.05, .5, q0[:, 2])) + crust * (.006 + .013 * fbm(p0 @ np.stack([wind_ * .28, e1, np.cross(wind_, e1)], 1), 17, 4, .5, 1, 51)) - .0042 * crk - .0013 * fine))
hi.push(ice * (frost * (.0011 + .0016 * fern + .0010 * fbm(p0, 150, 3, .7, 2, 61)) + crust * .0014 * fbm(p0, 60, 4, .65, 1, 62) - .0009 * bubble * (1 - frost))); cav = hi.cavity(6); ao = hi.ao(12 if DRAFT else 36, .14)

edge = np.where(cage.fpart == 0, .0150, np.where(cage.fpart >= 4, .03, 9.)); T, U = hi.low(edge); bk = Bake(hi, T, U, 512 if DRAFT else 1024, 2); s = bk.sample; f = lambda v: s(v)[:, 0]; P_ = s(p0); x, y, z = P_.T
fr, cr_, ck, fi_, fe, cv, bb, ao_, pr, nr = map(f, (frost, crust, crk, fine, fern, cav, bubble, ao, part.astype(float), near[:0].sum() * 0 + part * 0)); pr = np.round(pr); n1, n2 = fbm(P_, 8, 4, .55, 0, 71), fbm(P_, 140, 3, .65, 0, 72); ball_ = (pr == 2) | (pr == 3); in_ = pr == 1
deep = mix(hexc("173447"), hexc("35657e"), smooth(-.5, .5, n1)[:, None]); rime = mix(hexc("a9c0cf"), hexc("eaf3f8"), smooth(-.5, .8, fe + .5 * n2 + 1.0 * cr_ - .3)[:, None]); vein = np.clip(1.0 * ck + .55 * fi_ + .6 * bb, 0, 1)
col = mix(deep, rime, (np.clip(fr * (.45 + .55 * smooth(-.6, .5, fe + .4 * n2)) + .35 * cr_, 0, 1))[:, None]); col = mix(col, hexc("c3dbe6"), (.62 * vein * (1 - .5 * fr))[:, None]); col *= np.clip(1 + cv * 150, .6, 1.25)[:, None]
# eyes of the thawed face
bx_, by_ = np.abs(x) - EY[0], y - EY[1]; Rb = np.ptp(p0[ballh][:, 1]) / 2; er = np.hypot(bx_, by_) / Rb; front = z > EY[2]; an_ = np.arctan2(by_, bx_ * np.sign(x)); fib = fbm(np.stack([np.cos(an_) * 5, np.sin(an_) * 5, er * 1.2], 1), 1.6, 3)
iris = mix(hexc("6b4526"), hexc("b98a50"), np.clip(.5 + .9 * fib + .5 * (.45 - er), 0, 1)[:, None]) * smooth(.56, .46, er)[:, None]; iris = np.where((er < .22)[:, None], .012, iris); eyec = mix(iris, hexc("dfe3e2"), smooth(.50, .56, er)[:, None]); eyec = np.where(front[:, None], eyec, hexc("c9cdcc"))
col = np.where(ball_[:, None], eyec, np.where(in_[:, None], hexc("0f2430") * (1 + .5 * smooth(-.2, .4, n2)[:, None]), col)); bk.ao = np.where(in_, .12, np.where(ball_, .9, ao_)); col *= np.where(ball_, 1, .72 + .28 * bk.ao)[:, None]
rough = np.clip(np.where(ball_, .06, np.where(in_, .85, .07 + .55 * fr + .12 * n2 * fr + .25 * vein * (1 - fr))), .04, 1); blue = np.where(ball_ | in_, 0, fr)

# crystals: hexagonal needles blown back off the head, icicles under the jaw
R0 = np.random.default_rng(12); wind = unit(np.array([-.50, .42, -.80])); C_ = []
def crystal(root, ax, ln, rd, sides=6, tip=.34, flat=1.): C_.append((root, unit(ax), ln, rd, sides, tip, flat))
fibd = lambda n: [np.array([np.cos(i * 2.39996) * np.sqrt(1 - q * q), q, np.sin(i * 2.39996) * np.sqrt(1 - q * q)]) for i in range(n) for q in [1 - 2 * (i + .5) / n]]
for i, dd in enumerate(fibd(210)):
    w_ = dd @ wind; 
    if w_ < -.10 or (dd[2] > .34) or dd[1] < -.80: continue
    root = C0 + dd * egg(dd[None])[0] * .97; big_ = R0.random() ** 1.6; ln = (.035 + .20 * smooth(-.1, .9, w_) * (.25 + .75 * big_)) * (1.35 if i % 9 == 0 else 1); ax = unit(dd * (.75 - .35 * w_) + wind * (.55 + .5 * w_) + R0.normal(0, .16, 3)); rd = .006 + .040 * ln + .012 * big_; crystal(root, ax, ln, rd * .8, 6, .25 + .25 * R0.random(), .75)
    for j in range(2 if ln > .1 else 1): crystal(root + R0.normal(0, .012, 3), unit(ax + R0.normal(0, .33, 3)), ln * R0.uniform(.3, .6), rd * .5, 6, .4)
for t in np.r_[np.linspace(-2.6, -.95, 13), np.linspace(.95, 2.6, 13)]: a = t + R0.normal(0, .05); dd = unit(np.array([np.sin(a) * .62, -.80 - .1 * np.cos(a), np.cos(a) * .52])); root = C0 + dd * egg(dd[None])[0] * .97; crystal(root, np.array([-.05, -1, -.10]) + R0.normal(0, .05, 3), R0.uniform(.035, .12) * (1.5 if R0.random() > .75 else 1), R0.uniform(.004, .0085), 5, .9)
NT = len(C_); lp = K["base"][LIPS]; _up = hi_[np.abs(P[hi_][:, 0]) < .035]; LIPD = [round(float(v), 4) for k in ('snarl', 'hurt', 'open') for v in (K[k][_up] - K['base'][_up]).mean(0)[1:]]; log('upper lip dy dz', LIPD); lw = np.abs(lp[:, 0]).max()                    # ice teeth, hidden behind the lips until the jaw drops
for x_ in np.linspace(-.80, .80, 11): i = np.argmin(np.abs(lp[:, 0] - x_ * lw) - lp[:, 1]); crystal(np.array([x_ * lw, lp[i, 1] + .010, lp[i, 2] - .008]), np.array([-.10 * x_, -1, -.12]) + R0.normal(0, .05, 3), R0.uniform(.024, .046), R0.uniform(.0035, .0055), 5, .9)
VP, VN, VU, VR, VKk, VT = [], [], [], [], [], []; o = 0
for ci, (root, ax, ln, rd, n, tip, flat) in enumerate(C_):
    a = unit(np.cross(ax, (0, 1, .1))); c = np.cross(ax, a); a0 = R0.uniform(0, 6.28); w = a0 + np.arange(n + 1) / n * 2 * np.pi; rr = rd * (1 + .28 * np.sin(np.arange(n + 1) % n * 2.3 + ci)); ring = np.cos(w)[:, None] * a * flat + np.sin(w)[:, None] * c; e = ax * ln; t1 = 1 - tip; off = a * rd * .5 * R0.uniform(-1, 1) if n == 6 else 0; vt = R0.random()
    for k in range(n):
        A = [root + ring[k] * rr[k] * .85, root + ring[k + 1] * rr[k + 1] * .85, root + e * t1 + ring[k + 1] * rr[k + 1] * (.9 if n == 6 else .95), root + e * t1 + ring[k] * rr[k] * (.9 if n == 6 else .95), root + e + off]; nn = unit(np.cross(A[1] - A[0], A[3] - A[0])); nt = unit(np.cross(A[2] - A[3], A[4] - A[3]))
        if nn @ ring[k] < 0: nn, nt = -nn, -nt; fl_ = True
        else: fl_ = False
        u0, u1 = (vt + k / n) % 1 * .8, 0; u1 = u0 + .16; ys = (0, 0, t1, t1); VP += A[:4] + [A[3], A[2], A[4]]; VN += [nn] * 4 + [nt] * 3; VU += [(u0, 0), (u1, 0), (u1, t1), (u0, t1), (u0, t1), (u1, t1), ((u0 + u1) / 2, 1)]; VR += [root] * 7; VKk += [1. if ci >= NT else (ci * .618) % 1 * .95] * 7; tq = [(0, 1, 2), (0, 2, 3), (4, 5, 6)]; VT += [[o + i for i in (t_[::-1] if fl_ else t_)] for t_ in tq]; o += 7
VP, VN, VU, VR, VKk, VT = map(np.array, (VP, VN, VU, VR, VKk, VT)); VU = np.array([.006, .832]) + VU * np.array([.985, .16]); log("crystals", len(C_), "tris", len(VT))
def paint(C, N, M):                                              # the crystals' own strip of the atlas: rime at the root, clear at the tip
    n = len(C); y0 = int(.825 * n); yy, xx = np.mgrid[y0:n, 0:n] / n; v = np.clip((yy - .832) / .16, 0, 1); p = np.stack([xx.ravel() * 6, yy.ravel() * 3, 0 * xx.ravel()], 1); a = fbm(p * (1, .35, 1), 14, 4, .6, 0, 81).reshape(v.shape); bb_ = fbm(p, 60, 3, .6, 0, 82).reshape(v.shape); w = fbm(p * (1, .3, 1), 5, 3, .5, 1, 83).reshape(v.shape)
    r = np.clip(1.15 - 1.7 * v + .5 * a + .25 * bb_, 0, 1); C[y0:] = mix(mix(hexc("3a6f8c"), hexc("8dbdd2"), np.clip(.45 + .5 * w, 0, 1)[..., None]), hexc("e3eef4"), r[..., None]); N[y0:] = (.5, .5, 1); g = np.gradient(a + .3 * bb_); N[y0:, :, 0] -= g[1] * 1.1; N[y0:, :, 1] += g[0] * 1.1; M[y0:, :, 0] = .45 + .55 * np.clip(v * 3, 0, 1); M[y0:, :, 1] = np.clip(.10 + .6 * r, .05, 1); M[y0:, :, 2] = r
def aux(g): g.mesh("shards", VP, VN, VT, VU, None, 0, {"_ROOT": (VR, "s16"), "_K": (VKk, "u8n")}); g.no[0]["extras"] = dict(eye=[round(float(v), 4) for v in EY], lip=LIPD)
finish(hi, bk, "numb", col, rough, blue, q=(84, 88, 80), aux=aux, paint=paint)
