"""Abandonment: a child's paper lantern head left out in the weather, torn open at the back, with one small light still looking for someone.
Run: HUMAN_CACHE=... python abandon.py  ->  play/demons/abandon.glb"""
from stillness_common import *
DRAFT = "DRAFT" in os.environ; LEVEL = 3 if DRAFT else 4

# ---------------------------------------------------------------- the child
MIX = head((["asian-female-baby"], .35), (["caucasian-female-baby"], .3), (["asian-female-child", "universal-female-child-averagemuscle-averageweight"], .35))
mac = {"eyes/*-eye-scale-incr": 1.0, "eyes/*-eye-height2-incr": .9, "eyes/*-eye-height1-incr": .7, "eyes/*-eye-height3-incr": .7, "mouth/mouth-scale-horiz-decr": .35, "mouth/mouth-cupidsbow-incr": .5, "chin/chin-width-decr": .2}
X = {"base": {"eyebrows-*-inner-up": .75, "mouth-depression": .25, "eye-*-opened-up": .35},
     "open": {"mouth-open": .8}, "blink": {"eye-*-closure": 1.9, "eye-*-opened-up": -.35},
     "snarl": {"mouth-open": 1., "mouth-depression-retraction": .8, "eyebrows-*-inner-up": -.75, "eyebrows-*-down": 1.1, "nose-*-elevation": .3, "eye-*-opened-up": .9, "mouth-upward-retraction": .35},
     "hurt": {"eye-left-closure": 1.8, "eye-right-closure": .8, "mouth-part-later": .7, "eyebrows-left-down": .9, "mouth-open": .25, "mouth-retraction": .6},
     "soft": {"mouth-corner-puller": .85, "mouth-depression": -.25, "eyebrows-*-inner-up": -.2, "eye-*-slit": .5, "eye-*-opened-up": -.3, "eyebrows-*-up": .35}}
B = MIX + blend(mac) + blend(X["base"]); raw = {"base": B, **{k: B + blend(v) for k, v in X.items() if k != "base"}}
_q = B[np.unique(BF[FACE])]; H = np.ptp(_q[:, 1]); S = .53 / H; O = np.array([0, (_q[:, 1].max() + _q[:, 1].min()) / 2, (_q[:, 2].max() + _q[:, 2].min()) / 2 - .02 * H]); log('head', H, O); raw = {k: (v - O) * S for k, v in raw.items()}
def big(p):                                                      # a child's features, a little larger than life
    c = np.array([0, -.075]); r = np.linalg.norm((p[:, :2] - c) * (.85, 1), axis=1); w = smooth(.21, .05, r) * smooth(-.02, .1, p[:, 2]); q = p.copy(); q[:, :2] = c + (p[:, :2] - c) * (1 + .34 * w)[:, None]; q[:, 1] += .012 * w; return q
raw = {k: big(v) for k, v in raw.items()}; face = Cage.of(FACE, raw); FR = {k: v.copy() for k, v in face.K.items()}; raw_face = FR['base']; P = face.K["base"]; Lr = diffuse(face.F, P, 80)
C0 = np.array([0, .004, -.005]); AX, AY, AZ = .286, .268, .282
def lantern(d):                                                  # squashed paper sphere, flattened at the poles
    e = np.abs(d) / np.array([AX, AY, AZ]); return 1 / ((e ** 2.35).sum(1) ** (1 / 2.35))
d = unit(Lr - C0); rad = np.linalg.norm(P - C0, axis=1)[:, None]; L, L1 = (C0 + d * diffuse(face.F, rad, n) for n in (700, 60)); R = C0 + d * lantern(d)[:, None]; front = smooth(.35, .8, d[:, 2]) * smooth(-.95, -.3, d[:, 1])
form = mix(R, L, .25 * front[:, None]); near = (smooth(.12, .72, d[:, 2]) * smooth(-.93, -.7, d[:, 1]))[:, None]
ear = P[np.unique(face.F[np.linalg.norm(P[face.F][:, 0] - P[face.F][:, 1], axis=1) < .0045])]; ear = ear[(np.abs(ear[:, 0]) > .17) & (ear[:, 2] < .1)]; ec = np.abs(ear).mean(0) * (1, np.sign(ear[:, 1].mean()), np.sign(ear[:, 2].mean())); log("ear", ec)
ew = smooth(.105, .06, np.linalg.norm(np.abs(P * (1, 0, 0)) + P * (0, 1, 1) - ec, axis=1))[:, None]
for k in face.K: face.K[k] = form + (P - L) * 1.08 * near + (P - L1) * ew * (1 - near) + (face.K[k] - P) * 1.08 * smooth(-.1, .3, d[:, 2])[:, None]
INNER = [Cage.of(f, raw) for f in (EYEL, EYER, MOUTH)]
# the scream pulls the whole lower lantern down, the blow caves in one temple
D = face.K; jaw = smooth(-.03, -.2, D["base"][:, 1]) * smooth(-.05, .12, D["base"][:, 2]); D["snarl"] = D["snarl"] + jaw[:, None] * np.array([0, -.045, .012]); D["snarl"][:, [0, 2]] *= (1 + .07 * smooth(.2, -.3, D["base"][:, 2]))[:, None]
q = np.linalg.norm(D["base"] - np.array([.2, .13, .16]), axis=1); D["hurt"] = D["hurt"] - d * (.055 * smooth(.17, .02, q) * (1 + .5 * fbm(P, 30, 2)))[:, None]; D["hurt"][:, 1] -= .012 * smooth(.1, -.2, P[:, 1])
if __name__ == "__main__" and "CLAY" in os.environ:
    import sys; sys.path.insert(0, os.environ["CLAY"]); from look import look, sheet
    I = []
    for k in D: s = Sculpt(Cage(face.F, face.UV, {"base": D[k]}), 2); I += [look(s.P, s.T, yaw=y, c=np.zeros(3), scale=1.2) for y in ((0, 55, 90) if k == "base" else (0, 40))]
    sheet(I, 7, os.environ["CLAY"] + "/clay.png"); raise SystemExit

# ---------------------------------------------------------------- lantern hardware: cap, wire, bamboo hoops, bottom ring, hair bow
b = face.K["base"]; HD = unit(np.array([-.55, .50, -.67])); HOLES = [(HD, 41), (unit(np.array([-.86, .50, -.02])), 24), (unit(np.array([.84, -.30, -.45])), 15), (unit(np.array([.30, .86, -.42])), 13)]
def tear(p):                                                     # <0 where the paper is gone
    q = unit(p - C0); n = .42 * fbm(p, 17, 4, .55, 0, 4) + .16 * fbm(p, 70, 2, .5, 1, 9); f = np.full(len(p), 9.)
    for h, a in HOLES: g = np.degrees(np.arccos(np.clip(q @ h, -1, 1))); f = np.minimum(f, (g - a) / 22)
    return f + n
UVF, ok = discuv(face.F, b, C0, pole=(.35, -.30, .90), box=(.004, .004, .876, .876)); face = Cage(face.F[ok], UVF[ok], face.K)
for c, bx_ in zip(INNER, ((.0, .0, .11, .11), (.77, .0, .88, .11), (.0, .77, .11, .88))):
    q = c.K["base"]; f = np.unique(face.F); dm = np.linalg.norm(raw_face[:, None] - q[None][:, ::1], axis=2) if 0 else None; k_ = np.array([np.linalg.norm(raw_face - v, axis=1).argmin() for v in q]); near_ = np.unique(k_[np.linalg.norm(raw_face[k_] - q, axis=1) < 1e-5]); log("rim", len(near_)); c.K = {k: carry(v, FR[k][near_], face.K[k][near_]) for k, v in c.K.items()}; u = c.UV.reshape(-1, 2); c.UV = fit((c.UV - u.min(0)) / (u.max(0) - u.min(0)), (bx_[0] + .003, bx_[1] + .003, bx_[2] - .003, bx_[3] - .003))
INNER[2] = lipbag(face, INNER[2], (.003, .773, .107, .877))
parts = [face, *INNER]; w = np.linspace(0, 2 * np.pi, 25)[:-1]
prof = np.array([(.040, .262), (.040, .292), (.050, .300), (.070, .299), (.090, .296), (.099, .288), (.098, .276), (.088, .266)]); parts.append(strip(np.stack([np.stack([r * np.cos(w), 0 * w + y, r * np.sin(w) - .005], 1) for r, y in prof]), (.885, .0, .995, .34), True, True))
t = np.linspace(0, np.pi, 17); arch = np.stack([.086 * np.cos(t), .290 + .098 * np.sin(t) ** .8, 0 * t - .005], 1); t2 = np.linspace(-1.2, 4.4, 14); hook = np.stack([.004 + .017 * np.cos(t2), .404 + .017 * np.sin(t2), 0 * t2 - .005], 1)
parts += [strip(tube(arch, .0042, 6, (0, 0, 1)), (.885, .35, .895, .85), True), strip(tube(hook, .0036, 6, (0, 0, 1)), (.90, .35, .91, .6), True)]
e = face.F[:, [0, 1, 2, 3]]; ed = np.stack([face.F, np.roll(face.F, -1, 1)], 2).reshape(-1, 2); ek = np.sort(ed, 1); u, c = np.unique(ek, axis=0, return_counts=True); rim = np.unique(u[c == 1]); r = b[rim]; r = r[(r[:, 1] < -.12) & (np.linalg.norm(r, axis=1) > .1)]; r = r[(r[:, 1] < np.percentile(r[:, 1], 98))]
rc = r.mean(0); an = np.arctan2(r[:, 2] - rc[2], r[:, 0] - rc[0]); o = np.argsort(an); th = np.linspace(-np.pi, np.pi, 29)[:-1]; per = lambda x: np.interp(th, np.r_[an[o] - 2 * np.pi, an[o], an[o] + 2 * np.pi], np.r_[x[o], x[o], x[o]]); hr = per(np.hypot(r[:, 2] - rc[2], r[:, 0] - rc[0])); hy = per(r[:, 1])
for _ in range(6): hr = (hr + np.roll(hr, 1) + np.roll(hr, -1)) / 3; hy = (hy + np.roll(hy, 1) + np.roll(hy, -1)) / 3
log("bottom ring", rc.round(3), hr.min().round(3), hr.max().round(3), hy.min().round(3), hy.max().round(3)); loop = np.stack([.185 * np.cos(th), 0 * th - .216 + .004 * np.cos(2 * th), -.035 + .165 * np.sin(th)], 1); loop = np.concatenate([loop, loop[:2]]); parts.append(strip(tube(loop, .0095, 7), (.915, .35, .94, .875), True))
hoops = []; R0 = np.random.default_rng(11)
for i, y in enumerate(np.linspace(-.185, .215, 10)):
    span = np.radians(104 - 14 * (y < -.1)); a0, a1 = -span, span
    if i in (3, 5, 8): a0 = np.radians([-20, -52, 5][(3, 5, 8).index(i)])                                           # snapped
    a = np.linspace(a0, a1, int(6 + 22 * (a1 - a0) / 4)); k = np.maximum(1 - np.abs(y / AY) ** 2.35, .02) ** (1 / 2.35); q = np.stack([np.sin(a), 0 * a, -np.cos(a)], 1); rr = k / ((np.abs(q[:, 0]) / AX) ** 2.35 + (np.abs(q[:, 2]) / AZ) ** 2.35) ** (1 / 2.35); pth = C0 + np.array([0, y, 0]) + q * (rr - .0135)[:, None]
    if a0 > -span: f = np.clip(1 - np.arange(len(a)) / 6, 0, 1) ** 2; pth += q * (.05 * f)[:, None] + np.array([0, .03 * (1 if i != 3 else -1), 0]) * f[:, None]
    hoops.append(len(parts)); parts.append(strip(tube(pth, .0036, 5), (.945, .35, .955, .875), True))
for a in (-38, -8, 24): a = np.radians(a); y = np.linspace(-.235, .262, 16); k = np.maximum(1 - np.abs(y / AY) ** 2.35, .02) ** (1 / 2.35); q = np.array([np.sin(a), 0, -np.cos(a)]); hoops.append(len(parts)); parts.append(strip(tube(C0 + np.stack([0 * y, y, 0 * y], 1) + q * (k * .270 - .004)[:, None], .003, 5, (1, 0, 0)), (.945, .35, .955, .875), True))
# bow
BO = np.array([.150, .238, .120]); bn = unit(np.array([.50, .62, .60])); bx = unit(np.cross((0, 1, 0), bn)); bx = unit(bx + .25 * np.cross(bn, bx)); by = np.cross(bn, bx)
for sgn, box in ((1, (.005, .885, .43, .995)), (-1, (.44, .885, .865, .995))):
    s_ = np.linspace(0, 1, 17); ang = s_ * 2 * np.pi; X_ = []
    for v in np.linspace(-1, 1, 5): L_ = .105 * (1 - .10 * sgn) * np.sin(ang / 2) ** .8; H_ = .040 * np.sin(ang) * (1 + .3 * sgn * v); wd = (.011 + .034 * np.sin(ang / 2) ** .7) * v; X_.append(BO + bx * (sgn * L_)[:, None] + bn * (H_ + .012 - .010 * np.abs(v) * np.sin(ang / 2) + .012 * np.sin(ang / 2))[:, None] + by * (wd - .030 * (L_ / .1) ** 2 + .006 * np.sin(ang * 3 + v) * np.sin(ang / 2))[:, None])
    parts.append(strip(np.array(X_), box))
kn = np.linspace(0, 2 * np.pi, 11)[:-1]; parts.append(strip(np.stack([BO + bn * .013 + by * y_ + bx * (r_ * .017 * np.cos(kn))[:, None] + bn * (r_ * .015 * np.sin(kn))[:, None] for y_, r_ in ((-.021, .7), (-.014, 1.05), (0, .92), (.014, 1.05), (.021, .7))]), (.885, .885, .995, .995), True, True))
BOW = (len(parts) - 3, len(parts) - 2, len(parts) - 1); cage = Cage.join(parts); hi = Sculpt(cage, LEVEL); part = hi.w["part"]; paper = part == 0; soot = np.isin(part, (1, 2, 3)); bow = np.isin(part, BOW); wood = ~paper & ~bow & ~soot

# ---------------------------------------------------------------- paper
p0 = hi.P.copy(); q0 = unit(p0 - C0); eyes = np.minimum(np.linalg.norm((np.abs(p0 * (1, 0, 0)) + p0 * (0, 1, 1) - (.083, -.005, .24)) * (1, 1.5, .8), axis=1), 1); facew = smooth(.15, .7, q0[:, 2]) * smooth(-.93, -.7, q0[:, 1]); T_ = tear(p0)
hy = (p0[:, 1] - C0[1] + .185) / (.40 / 9); rib = np.cos(np.pi * hy) ** 2; amp = 1 - .86 * smooth(.35, .85, q0[:, 2]) * smooth(.75, .3, q0[:, 1])
cr1, cr2, cid = worley(p0 + .01 * fbm(p0, 14, 2)[:, None], 26, 3); st1, st2, sid = worley(p0 * (1, 1.8, 1) + .006 * fbm(p0, 25, 2)[:, None], 17, 8)
h = amp * (.0042 * rib ** 6 - .0062 * (1 - rib)) * (1 + .3 * fbm(p0, 9, 2)); h += .0016 * (.4 + .6 * amp) * (np.clip((cr2 - cr1) * 3, 0, 1) - .5); h += .0009 * (sid - .5) * smooth(0, .05, st2 - st1); h += .0020 * amp * fbm(p0, 22, 3)
flake = fbm(p0, 26, 5, .62, 0, 21) + .9 * facew - .33 - .5 * smooth(.35, .75, q0[:, 1]) ; paint = smooth(0, .05, flake) * facew ** .3; h += .0009 * paint
curl = np.exp(-(T_ / .13) ** 2) * (T_ > -.2); h += curl * np.maximum(.016 * fbm(p0, 13, 2, .5, 0, 31) + .006, 0)
hi.push(np.where(paper, h, 0)); hi.push(np.where(paper, .00055 * fbm(p0, 150, 3, .6) + .0004 * fbm(p0 * (1, 1, 1), 60, 2, .5, 1), 0))
grain = np.where(wood, .0005 * fbm(p0 * (6, 160, 6), 3, 3), 0) + np.where(bow, .0011 * fbm(p0 @ np.stack([bx * 14, by * 70, bn * 30], 1), 1.6, 3), 0); hi.push(grain)
cav = hi.cavity(6); ao = hi.ao(12 if DRAFT else 40, .16)

keepf = np.ones(len(cage.F), bool); m = np.full(len(cage.F), -9.); np.maximum.at(m, hi.src, T_[hi.F].max(1)); keepf[cage.fpart == 0] = m[cage.fpart == 0] > -.24
edge = np.where(cage.fpart == 0, .0215, 9.); edge[(cage.fpart == 0) & (m > 0)] = .0135; edge[np.isin(cage.fpart, BOW)] = .0155; T, U = hi.low(edge, only=keepf); hidden = np.isin(cage.fpart, hoops[1:])
bk = Bake(hi, T, U, 512 if DRAFT else 1024, 2, ~hidden[hi.src])
s = bk.sample; P_ = s(p0); Qd = unit(P_ - C0); pa, bw, wd = (s(x)[:, 0] for x in (paper.astype(float), bow.astype(float), wood.astype(float))); tr = tear(P_); cv = s(cav)[:, 0]; pt = s(paint)[:, 0]; fw = s(facew)[:, 0]
n1, n2, n3 = fbm(P_, 7, 4, .55, 0, 41), fbm(P_, 90, 3, .6, 0, 42), fbm(P_, 24, 4, .6, 0, 43); x, y, z = P_.T
col = mix(hexc("b99a68"), hexc("d8bf8f"), smooth(-.5, .5, n1)[:, None]) * (1 + .10 * (s(sid) - .5)) * (1 + .10 * n2[:, None]); col = mix(col, hexc("e4d8c2") * (1 + .05 * n2[:, None]), (.88 * pt)[:, None])
tide = np.exp(-((n3 + .7 * n1 - .18) / .035) ** 2); col *= (1 - .22 * tide * (1 - .5 * pt))[:, None]; col = mix(col, col * hexc("a5713c") * 1.25, (.45 * smooth(.15, .5, n3 + .7 * n1))[:, None]); fox = worley(P_, 60, 5)[0]; col = mix(col, hexc("7d4a22"), (.55 * smooth(.2, .1, fox) * smooth(-.1, .5, n1))[:, None])
cheek = np.exp(-((np.abs(x) - .118) ** 2 + (y + .088) ** 2) / .034 ** 2) * smooth(.05, .15, z); col = mix(col, hexc("b8402f"), (.72 * cheek * (.55 + .45 * pt) * smooth(-.7, .1, n3 + .3 * n2))[:, None])
ex, ey = np.abs(x) - .123, y - .002; er = np.sqrt((ex / .062) ** 2 + (ey / .044) ** 2) + .10 * n3
ink = smooth(1.45, .95, er) * .85 * (z > .1); run = np.zeros(len(x))
for cx_, wd_, ln, sd in ((-.020, .0075, .085, 1), (.012, .0055, .135, 2), (.034, .004, .06, 3), (-.004, .003, .11, 4)): wob = .006 * fbm(np.stack([x * 0 + sd * 3.3, y, x * 0 + (x > 0)], 1), 16, 3); run = np.maximum(run, np.exp(-((ex - cx_ - wob) / wd_) ** 2) * smooth(-ln * (1 + .25 * (x > 0)), -ln * .3, ey) * (ey < 0))
ink = np.maximum(ink, .8 * run * (z > .1)) * (.6 + .4 * smooth(-.4, .2, n2 + n3)); lash = np.exp(-(((ey - .062 - .5 * ex * (ex < 0) + 6 * ex ** 2) / .0045) ** 2)) * smooth(.062, .045, np.abs(ex)) * (z > .1); ink = np.maximum(ink, .75 * lash * smooth(-.35, .1, n3 + n2 * .5))
col = mix(col, hexc("241613"), ink[:, None])
lip = smooth(1.25, .8, np.sqrt((x / .054) ** 2 + ((y + .187 + .25 * np.abs(x) ** 1.5) / .021) ** 2)) * (z > .1); col = mix(col, hexc("8e2f27"), (.8 * lip * smooth(-.5, 0, n3 + .4 * n2))[:, None])
col *= np.clip(1 + cv * 260, .55, 1.28)[:, None]; burn = np.clip(1 - tr / .11, 0, 1) ** 1.5; col = mix(col, hexc("3a2010"), (.8 * burn * smooth(-.3, -.02, tr))[:, None])
col *= mix(np.array([.80, .74, .66]), np.array([.60, .52, .42]), smooth(-.45, .5, n1 + .5 * n3)[:, None])
wcol = mix(hexc("4a2c19"), hexc("8a5a33"), smooth(-.5, .5, fbm(P_ * (5, 90, 5), 4, 4))[:, None]) * (1 + .25 * n2[:, None]) * np.clip(1 + cv * 300, .6, 1.3)[:, None]; bam = np.isin(np.round(s(part)[:, 0]), hoops); wcol = np.where(bam[:, None], mix(hexc("a8824c"), hexc("6b4524"), smooth(0, .6, fbm(P_, 30, 3))[:, None]), wcol)
wire = np.isin(np.round(s(part)[:, 0]), (5, 6)); wcol = np.where(wire[:, None], mix(hexc("3c3029"), hexc("7a4a2c"), smooth(-.1, .3, n2)[:, None]), wcol)
bcol = mix(hexc("74150f"), hexc("a02c20"), smooth(-.6, .6, n1 + .4 * n2)[:, None]) * np.clip(1 + cv * 160, .5, 1.35)[:, None]
col = np.where(pa[:, None] > .5, col, np.where(bw[:, None] > .5, bcol, wcol)); col = np.where(s(soot.astype(float)) > .5, hexc('1b100b') * (1 + .3 * n2[:, None]), col); aot = s(ao)[:, 0]; aot = np.where(s(soot.astype(float))[:, 0] > .5, .08, aot); col *= (.62 + .38 * aot)[:, None]; bk.ao = aot
rough = np.where(pa > .5, .86 - .22 * pt * (1 - ink) + .06 * n2 - .2 * ink, np.where(bw > .5, .46 + .1 * n2, .62 + .15 * n2)); blue = np.where(pa > .5, .5 + 2.2 * tr, 1); blue = np.where(pa > .5, np.minimum(blue, .70), np.where(s(soot.astype(float))[:, 0] > .5, .925, 1)); rough = np.where(s(soot.astype(float))[:, 0] > .5, 1, rough)
finish(hi, bk, "abandon", col, rough, blue, q=(84, 86, 78))
