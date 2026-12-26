"""Not good enough: a small, broken and mended porcelain face under a tower of crowns it cannot hold up.
HUMAN_CACHE=<folder with hbm/> python demons/unworthy.py [quick]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from veil_common import *
QUICK = 'quick' in sys.argv; TX = 512 if QUICK else 1024
EC = np.array([.0441, .1731, .0912]); ER = .0368          # eye centre and radius in the doll head's own units
FL = np.array([-1, 1, 1])
m = base('GEO-head_stylized', 1)

# ================================================================ the face: one sculpt function, used on the light and the dense mesh alike
def sculpt(m, it):
    """rest pose and expressions of the whole, unbroken head"""
    V = m.V.copy(); W = neighbours(m); jaw0 = in_sets(m, [46, 48]) | (in_sets(m, [49, 6]) & (V[:, 1] < .06) & (V[:, 2] > .02)); up0 = in_sets(m, [44, 45, 47, 27, 28, 37]) & ~in_sets(m, [46, 48]); jaw = spread(W, jaw0.astype(float), it); jaw *= sm(.075, .045, np.abs(V[:, 0]) * .9 - (.09 - V[:, 1]) * .35)
    lipu = np.clip(gauss(V, [0, .098, .160], [.030, .010, .02]) * 1.3, 0, 1) * (~jaw0); lipl = np.clip(gauss(V, [0, .078, .158], [.028, .011, .02]) * 1.3, 0, 1) * jaw0; low = jaw0
    mL = lid_margin(V[in_sets(m, [28]) & (V[:, 0] > 0)], EC); mR = lambda a: mL(-a)
    def eyes(P, up, lo):
        r = P.copy(); L = V[:, 0] > 0; r[L] = lids(P[L], EC, ER, mL, up, lo); r[~L] = lids(P[~L], EC * FL, ER, mR, up, lo); return r
    def corner(P, d, out=0): return brush(V, [.030, .088, .147], [.013, .012, .016], [out, d, 0])
    # rest: refined, worried, a child's face trying to be good. finer nose and chin, brows drawn up and together
    B = V.copy()
    B += brush(V, [0, .125, .172], [.020, .016, .016], [0, .002, -.007], 0) + brush(V, [.018, .118, .160], [.010, .010, .012], [-.0045, .001, -.002])
    B += brush(V, [.066, .085, .090], [.03, .035, .05], [-.0085, 0, 0]) + brush(V, [0, .035, .135], [.022, .018, .03], [0, .001, .004], 0) + brush(V, [.030, .040, .12], [.02, .02, .03], [.001, 0, 0]) + brush(V, [.070, .128, .115], [.018, .016, .025], [.003, .001, .004])
    B += brush(V, [.022, .212, .142], [.016, .011, .03], [-.004, .0085, .0035]) + brush(V, [.066, .206, .118], [.02, .013, .03], [0, -.0065, -.001]) + brush(V, [.040, .204, .135], [.018, .009, .02], [0, 0, .003])
    B += brush(V, [0, .225, .142], [.007, .018, .02], [0, 0, -.0028], 0) + corner(V, -.0045, -.002) + lipu[:, None] * [0, .0012, .001] + lipl[:, None] * [0, -.0016, .0015]
    B += np.c_[-.17 * V[:, 0], 0 * V[:, :2]] * gauss(V, [0, .090, .155], [.040, .022, .03])[:, None]
    R = eyes(B, .10, -.10)
    J = lambda P, a, w=jaw: turn(P, w, [0, .118, .035], [1, 0, 0], a) + (w * a)[:, None] * [0, 0, -.004]
    S = {}
    o = J(R, .40); o += corner(V, -.004, -.0045) + lipu[:, None] * [0, .004, 0]; S['open'] = o
    S['blink'] = eyes(R, 1.12, .95)
    s = J(R, .20) + brush(V, [.020, .210, .142], [.018, .014, .03], [-.004, -.0185, .007]) + brush(V, [.068, .212, .118], [.022, .016, .03], [.002, .012, .001]) + brush(V, [.026, .128, .158], [.012, .014, .02], [.002, .006, .003]) + corner(V, -.009, .007) + lipu[:, None] * [0, .007, .002] + lipl[:, None] * [0, -.004, 0]; S['snarl'] = eyes(s, .16, .22)
    h = J(R, .15) + brush(V, [.022, .212, .142], [.018, .014, .03], [-.004, .011, .003]) + brush(V, [.066, .206, .118], [.02, .013, .03], [0, -.006, 0]) + corner(V, -.008, .003) + brush(V, [.05, .13, .14], [.02, .014, .03], [0, .005, .001]); S['hurt'] = eyes(h, .62, .5)
    f = R + brush(V, [.022, .212, .142], [.018, .014, .03], [.003, -.004, -.002]) + brush(V, [.066, .206, .118], [.02, .013, .03], [0, .006, .001]) + corner(V, .0105, .0065) + brush(V, [.056, .115, .13], [.018, .016, .025], [.001, .005, .005]) + lipl[:, None] * [0, .001, 0]; S['soft'] = eyes(f, .0, .22)
    return R, S
V1, S1 = sculpt(m, 26)
names = list(S1); log('sculpted')

# ================================================================ broken into shards along gently warped voronoi planes
def crackspace(P): return P + np.stack([noise(P, 26., 41), noise(P, 26., 42), noise(P, 26., 43)], 1) * .010 + np.stack([noise(P, 90., 44), noise(P, 90., 45), noise(P, 90., 46)], 1) * .0016
SEED = np.array([[-.066, .232], [-.018, .238], [.030, .246], [.062, .236], [.083, .222], [.058, .209], [.090, .186], [-.082, .182], [-.034, .176], [.014, .186], [.056, .170], [.083, .150], [.050, .128], [-.060, .128], [-.006, .132], [.018, .098], [-.026, .088], [.052, .090], [-.058, .066], [.028, .052], [-.012, .044]])
face = V1[(V1[:, 2] > .05) & (np.abs(V1[:, 0]) < .1)]; t2 = cKDTree(face[:, :2]); C = []
for x, y in SEED: j = t2.query_ball_point([x, y], .006) or [t2.query([x, y])[1]]; C.append(face[j][np.argmax(face[j][:, 2])])
C = crackspace(np.array(C)); NC = len(C)
LOST, PATCH = 5, 13          # the piece that will not stay in, and the piece borrowed from another vessel
def seam(P, k=3):
    """distance to the nearest crack, the two shards beside it"""
    Q = crackspace(P); d, i = cKDTree(C).query(Q, k=k); a = C[i[:, 0]]; best = np.full(len(P), 1.); who = np.zeros(len(P), int)
    for j in range(1, k): b = C[i[:, j]]; x = (((Q - b) ** 2).sum(1) - ((Q - a) ** 2).sum(1)) / (2 * np.linalg.norm(a - b, axis=1)); k_ = x < best; best = np.where(k_, x, best); who = np.where(k_, i[:, j], who)
    return best, i[:, 0], who
def outline(V):          # keeps the front of the head
    x, y, z = V.T; return np.minimum.reduce([z - (.040 + .10 * np.clip(y - .20, 0, 1) - .15 * np.clip(.06 - y, 0, 1)) , .262 - y + .10 * (z - .12), (y - .021) + .55 * (z - .10)])
bag = np.isin(m.fs, [47, 48, 49, 37]); fi, c = m.tris(); skin = ~np.isin(m.fs[fi[:, 0]], [49]); T = m.F[fi, c]; U = m.uv[fi, c]
cz = m.V[T].mean(1); inner = np.isin(m.fs[fi[:, 0]], [47, 48]); skin &= ~(inner & (cz[:, 2] < .135)); sock = np.isin(m.fs[fi[:, 0]], [37]); skin &= ~(sock & (cz[:, 2] < .085)); skin &= ~np.isin(m.fs[fi[:, 0]], [29, 359])
R0 = m.V                      # cracks are placed on the untouched head, so both sculpts agree
NN = {k: m.normals(v) for k, v in S1.items()}; N1 = m.normals(V1)
attrs = dict(R0=R0, V=V1, N=N1, Q=crackspace(R0), **{'S' + k: v for k, v in S1.items()}, **{'N' + k: v for k, v in NN.items()})
dense = dict(V=R0, T=T[skin], U=U[skin]); FULL = dict(attrs)
low = Mesh(R0, np.c_[T[skin], T[skin][:, 2]], np.concatenate([U[skin], U[skin][:, 2:]], 1)); used = np.unique(low.F); mp = np.zeros(len(R0), int); mp[used] = np.arange(len(used)); low = Mesh(R0[used], mp[low.F], low.uv)
imp = np.clip(gauss(low.V * [0, 1, 1] + np.abs(low.V) * [1, 0, 0], EC + [0, 0, .03], [.036, .026, .05]) + gauss(low.V, [0, .09, .15], [.04, .026, .03]) * .8 + gauss(low.V, [0, .125, .17], [.03, .02, .03]) * .5, 0, 1); low = decimate(low, 17000, .25 + .75 * imp); lt = low.F[:, :3]; lu = low.uv[:, :3]; vu = np.zeros((len(low.V), 2)); vu[lt.ravel()] = lu.reshape(-1, 2)
attrs = carry(dense, low.V, vu, attrs); attrs['R0'] = low.V; attrs['Q'] = crackspace(low.V); g = dict(T=lt, U=lu); g, attrs = clip(g, outline(attrs['R0']), attrs); log('light face', len(g['T']))
rnd = np.random.RandomState(5); parts = []; shards = []
S_ = 1.16; TH = .0052; CEN = np.array([0, .150, .055])
for i in range(NC):
    gi, ai = g, attrs; gi = dict(T=g['T'], U=g['U'])
    order = np.argsort(((C - C[i]) ** 2).sum(1))[1:]
    for j in order:
        f = (((ai['Q'] - C[j]) ** 2).sum(1) - ((ai['Q'] - C[i]) ** 2).sum(1)) / (2 * np.linalg.norm(C[j] - C[i])) - .00022
        if f.min() < 0:
            if f.max() < 0: gi = None; break
            gi, ai = clip(gi, f, ai)
    if gi is None: continue
    shards.append((i, gi, ai))
log('shards', len(shards), [len(s[1]['T']) for s in shards])

# uv: the face takes the top 90 % of the sheet, broken edges a strip below
def face_uv(u): return np.stack([.5 + (u[..., 0] - .5) * 1.63, 1 - (1 - u[..., 1]) * 1.63], -1)
VV = []; TT = []; UU = []; NNN = []; SS = {k: [] for k in names}; SN = {k: [] for k in names}; ID = []; off = 0; info = []
RIM0 = .105                    # rim strip height in uv
for i, gi, ai in shards:
    V = ai['V']; N = ai['N']; T = gi['T']; cen = V[np.unique(T)].mean(0); out = norm(cen - CEN); 
    if np.isnan(cen).any(): continue
    r = rnd.normal(size=3); lost = i == LOST
    def pose(P, Nn, amt, ang, k=out):
        a = rnd2.normal(size=3); R = rot(a, ang); return (P - cen0) @ R.T + cen0 + k * amt, Nn @ R.T
    # broken edge: a band of quads from the outer edge inwards
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); key = np.sort(E, 1); u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True); B = E[cnt[inv.ravel()] == 1]
    mid = ai['R0'][B].mean(1); isc = seam(mid)[0] < .0009; ol = outline(mid) < .0012; B = B[isc | ol]
    def build(P, Nn):
        """outer skin + rim, for one expression"""
        a = P[rv]; na = Nn[rv]; d = a - na * TH; e = norm(P[B[:, 1]] - P[B[:, 0]] + 1e-9); rn = np.cross(e, norm(Nn[B].mean(1))); r_ = np.zeros((len(rv), 3)); np.add.at(r_, bi[:, 0], rn); np.add.at(r_, bi[:, 1], rn); r_ = norm(r_)
        return np.concatenate([P, a, d]), np.concatenate([Nn, r_, r_])
    rv, bi = np.unique(B, return_inverse=True); bi = bi.reshape(-1, 2); nv = len(V); q = bi + nv; w = q + len(rv); RT = np.concatenate([np.stack([q[:, 0], w[:, 0], w[:, 1]], 1), np.stack([q[:, 0], w[:, 1], q[:, 1]], 1)])
    al = V[rv] @ np.array([.7, .6, .4]) * 2.2; al = (al - al.min()) + (i * .137) % .45; s0, s1 = al[bi[:, 0]], al[bi[:, 1]]; o_ = isc[isc | ol]; o_ = np.isin(np.arange(len(rv)), bi[o_])[bi].all(1); y0 = np.where(o_, .050, .098); y1 = np.where(o_, .006, .056)
    RU = np.concatenate([np.stack([np.stack([s0, y0], 1), np.stack([s0, y1], 1), np.stack([s1, y1], 1)], 1), np.stack([np.stack([s0, y0], 1), np.stack([s1, y1], 1), np.stack([s1, y0], 1)], 1)])
    P, Nn = build(V, N); ax = rnd.normal(size=3); misfit = 0. if i in (9, 14) else rnd.uniform(.2, 1.)
    def place(P, Nn, amt, ang, side=0.): R = rot(ax, ang); return (P - cen) @ R.T + cen + out * amt + side * np.array([np.sign(cen[0]) * .3, -1, .3]), Nn @ R.T
    temple = np.exp(-(np.linalg.norm(cen - np.array([.062, .205, .12])) / .05) ** 2)
    rest = (.0011 * misfit, .035 * misfit) if not lost else (.0145, .34)
    P0, N0 = place(P, Nn, *rest); VV.append(P0); NNN.append(N0); TT.append(np.concatenate([T, RT]) + off); UU.append(np.concatenate([face_uv(gi['U']), RU])); off += len(P); ID.append(np.full(len(P), i))
    edgey = np.clip(np.linalg.norm((cen - np.array([0, .15, .15])) * [1, .9, .4]) / .09, 0, 1.2)
    for k in names:
        P, Nn = build(ai['S' + k], ai['N' + k]); a = dict(open=rest, blink=rest, snarl=(rest[0] + .003 + .017 * edgey ** 2, rest[1] + .42 * edgey ** 2 * rnd.uniform(.5, 1)), hurt=(rest[0] + .006 + .012 * rnd.rand() + .022 * temple, rest[1] + rnd.uniform(.12, .38)), soft=(0., 0.))[k]; P, Nn = place(P, Nn, *a, side=(.004 * rnd.rand() if k == 'hurt' else 0)); SS[k].append(P); SN[k].append(Nn)
    info.append((i, cen.round(3).tolist(), len(T) + len(RT)))
V = np.concatenate(VV); T = np.concatenate(TT); U = np.concatenate(UU); Nv = np.concatenate(NNN); ID = np.concatenate(ID); mask = Mesh(V, np.c_[T, T[:, 2]], np.concatenate([U, U[:, 2:]], 1)); shp = {k: np.concatenate(SS[k]) for k in names}; nsh = {'': Nv, **{k: np.concatenate(SN[k]) for k in names}}
log('mask tris', len(T), 'verts', len(V))

# into game space: chin at -.29, the brow just under the crown
MO = np.array([0, .150, .055]); MY = np.array([0, -.140, .035]); MS = 1.16
into = lambda P: (P - MO) * MS + MY
mask.V = into(mask.V); shp = {k: into(v) for k, v in shp.items()}
GOLD = np.array([.82, .47, .13])

# ================================================================ paint for the face
whole = Mesh(R0, m.F, face_uv(m.uv)); sel = ~np.isin(m.fs, [29, 359, 49, 6]) | (np.isin(m.fs, [6]) & (R0[m.F].mean(1)[:, 1] > .015) & (R0[m.F].mean(1)[:, 2] > .03)); whole = Mesh(R0, m.F[sel], whole.uv[sel]); whole.V = into(V1); b = Bake(whole, TX, N=N1)
R = b.lerp(R0); P1 = b.lerp(V1); d, own, oth = seam(R); pair = np.minimum(own, oth) * 64 + np.maximum(own, oth); h01 = lambda i, s: np.modf(np.abs(np.sin(i * 12.9898 + s * 78.233) * 43758.5453))[0]
hollow = (h01(pair, 1) < .36) & (own != LOST) & (oth != LOST) | (own == LOST) | (oth == LOST)             # cracks nobody has filled yet
wob = noise(R, 120., 3) * .0005 + noise(R, 420., 4) * .00022; gw = .00125 + .0005 * noise(R, 45., 6) + .0007 * sm(.55, .8, noise(R, 70., 7) + .5)
gold = 1 - sm(gw - .00022, gw + .00022, d + wob); drip = 1 - sm(.0010, .0013, cells(R, .017, 3)[0][:, 0] * .017 + wob * .6); drip *= (d < .007) * (noise(R, 60., 8) > .05); gold = np.maximum(gold, drip * (~hollow))
chip = 1 - sm(.0006, .0022, d + noise(R, 260., 9) * .0012 + .0003)
cr, cid = edge(R + np.stack([noise(R, 150., 11), noise(R, 150., 12), noise(R, 150., 13)], 1) * .0012, .0085, 2); crz = (1 - sm(.0, .055, cr)) * sm(-.35, .35, noise(R, 22., 14))
crz2 = (1 - sm(.0, .06, edge(R, .0034, 4)[0])) * sm(.0, .5, noise(R, 30., 15) + .25 * gauss(R, [.06, .2, .12], [.05] * 3))
AX = np.abs(R[:, 0]); lipm = sm(.0016, -.0004, np.where(R[:, 1] > .0872, R[:, 1] - (.1070 - .0050 * np.exp(-(R[:, 0] / .0042) ** 2) - 9. * AX ** 2 * .9), (.0728 + 9.5 * AX ** 2) - R[:, 1])) * (AX < .031) * (R[:, 2] > .125)
brow = np.exp(-(((R[:, 1] - (.2165 - .10 * (AX - .045) - 5.5 * (AX - .040) ** 2)) / (.0030 * sm(.090, .035, AX) + .0008)) ** 2)) * sm(.013, .022, AX) * (1 - sm(.074, .086, AX)) * (.72 + .5 * noise(R * [30, 160, 1], 2., 16)); lash = 0
cheek = gauss(np.c_[AX, R[:, 1:]], [.061, .122, .125], [.021, .017, .05]); nose = gauss(R, [0, .117, .18], [.012, .010, .02])
occ = vertex_ao(into(V1), np.concatenate([m.F[sel][:, :3], m.F[sel][:, [0, 2, 3]]]), into(V1), N1, 24 if QUICK else 64, .12) if True else 0; ao = np.clip(b.lerp(occ) * 1.12, 0, 1); cav = 1 - ao
c = np.broadcast_to(np.array([.80, .755, .69]), (len(R), 3)) * (1 + .05 * fbm(R, 18., 3, 20))[:, None]
c = mixc(c, [.62, .30, .25], cheek * .62 * (.8 + .5 * noise(R, 60., 17))); c = mixc(c, [.66, .40, .34], nose * .35)
c = mixc(c, [.24, .028, .032], np.clip(lipm * (.80 + .5 * noise(R, 80., 18)), 0, 1)); c = mixc(c, [.13, .075, .05], np.clip(brow, 0, 1) * .85)
stain = np.clip(cav * 1.5 + .28 * sm(.1, .7, fbm(R, 14., 4, 21)) + .35 * sm(.10, .03, R[:, 1]) * sm(-.1, .5, fbm(R, 30., 3, 22)), 0, 1); c = mixc(c, c * [.60, .44, .30], stain * .75); c = mixc(c, [.20, .125, .075], np.clip(crz * .62 + crz2 * .32, 0, 1))
blue = own == PATCH; bp = R - np.array([.050, .128, .14]); fl = np.hypot(*(np.modf(bp[:, :2] / .0135 + 50.)[0] - .5).T); fa = np.arctan2(*(np.modf(bp[:, :2] / .0135 + 50.)[0] - .5).T); pet = sm(.05, -.02, fl - .27 - .13 * np.cos(fa * 5)) - sm(.13, .10, fl); lat = 1 - sm(.02, .05, np.abs(np.abs(np.modf((bp[:, 0] + bp[:, 1]) / .0135 + 50.)[0] - .5) - .5)) ; pc = mixc(np.broadcast_to(np.array([.62, .74, .72]), c.shape), [.035, .09, .30], np.clip(pet, 0, 1) * .9 + .55 * lat * (pet < .1)); c = np.where(blue[:, None], mixc(pc, pc * [.6, .5, .4], np.clip(stain * .5 + crz * .5, 0, 1)), c)
c = mixc(c, [.36, .27, .20], chip * hollow); c = mixc(c, [.028, .019, .013], (1 - sm(.0002, .0007, d + wob * .5)) * hollow); shade = 1 - sm(gw, gw + .0016, d + wob); c = mixc(c, c * .62, shade * (~hollow) * .7)
gm = gold * (~hollow); c = mixc(c, GOLD * (1 + .22 * noise(R, 300., 23))[:, None], gm); rough = lerp(.17 + .10 * np.clip(fbm(R, 40., 3, 24), 0, 1) + .35 * stain * .5 + .3 * chip * hollow, .27 + .12 * noise(R, 200., 25), gm); heal = np.where(hollow, 1 - sm(.0010, .0017, d + wob), 0)
def H(Q):
    d, a, o = seam(Q); p = np.minimum(a, o) * 64 + np.maximum(a, o); ho = (h01(p, 1) < .36) & (a != LOST) & (o != LOST) | (a == LOST) | (o == LOST); w = noise(Q, 120., 3) * .0005 + noise(Q, 420., 4) * .00022; g = .00125 + .0005 * noise(Q, 45., 6) + .0007 * sm(.55, .8, noise(Q, 70., 7) + .5); t = np.clip((d + w) / (g + .0003), 0, 1); return np.where(ho, -.0007 * (1 - sm(0, .0016, d + noise(Q, 260., 9) * .0012)), .00095 * np.sqrt(1 - t * t)) + .00006 * fbm(Q, 60., 2, 30) + .0003 * noise(Q, 24., 31)
e = float(np.median(b.px)) * .7 / MS; Nn = b.N; t = norm(np.cross(Nn, np.where(np.abs(Nn[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]))); bt = np.cross(Nn, t); Nn = norm(Nn - t * ((H(R + t * e) - H(R - t * e)) / (2 * e))[:, None] - bt * ((H(R + bt * e) - H(R - bt * e)) / (2 * e))[:, None]); tn = b.tangent(Nn)
COL, NRM, ORM, HEAL = b.image(c), b.image(tn * .5 + .5), b.image(np.stack([.35 + .65 * ao, np.clip(rough, .08, 1), gm], 1)), b.image(heal)
# the strip at the bottom: broken edges (clay with gold still clinging) and the gilded outer edge
y0 = int(TX * (1 - RIM0)); yy, xx = np.mgrid[y0:TX, 0:TX] / TX; Q = np.stack([xx * .33, (1 - yy) * .33, 0 * xx], -1).reshape(-1, 3); sh = yy.shape; v = 1 - yy; g_ = np.where(v > .053, sm(-.75, -.45, noise(Q, 60., 33).reshape(sh)), sm(-.1, .12, noise(Q, 55., 34).reshape(sh) + .55 * (np.abs(v - .028) / .02) ** 2 - .15)); COL[y0:] = mixc(np.broadcast_to(np.array([.50, .40, .31]), (*sh, 3)) * (1 + .3 * fbm(Q, 120., 3, 35)).reshape(*sh, 1), GOLD, g_); NRM[y0:] = [.5, .5, 1]; ORM[y0:] = np.stack([np.ones(sh), lerp(.85, .32, g_), g_], -1); HEAL[y0:, :, 0] = np.where(v > .053, 0, 1 - g_)
log('face painted')

# ================================================================ crown: an eighth of it as a distance field laid flat, bent into a ring and repeated
CR = .200; HX = np.pi * CR / 8
def ornament(d, ax, x, y, z):
    q = np.modf(ax / (2 * HX / 28))[0] - .5; bead = lambda cy, r: np.sqrt((q * 2 * HX / 28) ** 2 + (y - cy) ** 2 + (z - .0034) ** 2) - r; d = np.minimum(d, bead(.0118, .0021)); d = np.minimum(d, bead(.0478, .0021))
    # scrolls on the band
    for cx, cy, s, r0 in ((.0320, .0255, 1, .0095), (.0520, .0345, -1, .0075)):
        u, v = ax - cx, (y - cy) * s; r = np.hypot(u, v); a = np.arctan2(v, u); t = np.abs(np.modf((r / r0 * 1.6 - a / 6.2832) + 9.5)[0] - .5) * r0 / 1.6; d = smin(d, np.maximum(np.sqrt(t * t + (z - .0032) ** 2) - .0013 * sm(r0 * 1.1, r0 * .6, r) - .0002, r - r0 * 1.15), .0012)
    return d
def crown_sdf(P, fine=True):
    x, y, z = P.T; ax = np.abs(x); ex = HX - ax                                  # ex: distance to the seam between two eighths
    def box(cx, cy, cz, hx, hy, hz, r): q = np.stack([np.abs(ax - cx) - hx + r, np.abs(y - cy) - hy + r, np.abs(z - cz) - hz + r], 1); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    def ball(cx, cy, cz, r): return np.sqrt((ax - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) - r
    k = 2 * np.pi * 14 / (2 * HX)
    def rope(cy, cz, r): a = np.arctan2(y - cy, z - cz); return np.hypot(y - cy, z - cz) - r - .0011 * np.cos(k * x + 2 * a)
    d = box(0, .029, 0, 1, .029, .0028, .002)
    if not fine:
        tube = lambda cy, cz, r: np.hypot(y - cy, z - cz) - r
        d = smin(d, tube(.003, .0015, .0056), .002); d = smin(d, tube(.056, .0015, .0048), .002)
    else: d = smin(d, rope(.003, .0015, .0050), .0015); d = smin(d, rope(.056, .0015, .0042), .0015)
    if fine: d = ornament(d, ax, x, y, z)
    # the great stone in its setting, a smaller one at the seam
    el = np.sqrt((x / .0125) ** 2 + ((y - .029) / .0155) ** 2); d = smin(d, np.hypot((el - 1.08) * .0135, z - .0045) - .0022, .002); d = np.minimum(d, sd_ell(P, [0, .029, .003], [.0125, .0155, .0088]))
    es = np.sqrt((ex / .0062) ** 2 + ((y - .029) / .0062) ** 2); d = smin(d, np.hypot((es - 1.1) * .0062, z - .0042) - .0016, .0015); q2 = np.stack([ex, y, z], 1); d = np.minimum(d, sd_ell(q2, [0, .029, .003], [.006, .006, .0065]))
    # tall thorn with a ridge, and its leaves
    def blade(ax_, y0, y1, w, th, pw=1.): t = np.clip((y - y0) / (y1 - y0), 0, 1); ww = w * (1 - t) ** pw * (.55 + 1.6 * t * (1 - t) + .45 * (1 - t)) + .0006; e = np.abs(ax_) / ww; return np.maximum((np.abs(ax_) + np.abs(z) * ww / th - ww) * .72, np.maximum(y0 - y, y - y1 - .001))
    f = blade(x, .050, .172, .0135, .0070, .85)
    for cy, dx, r in ((.088, .0165, .0085), (.118, .0105, .0058)):                 # curling leaves
        u, v = ax - dx, y - cy; rr = np.hypot(u, v); a = np.arctan2(v, u); f = smin(f, np.hypot(np.maximum(np.abs(rr - r) - .0009 - .0012 * (np.cos(a + 2.2) + 1), 0), z) - .0026 + .0008 * np.cos(a), .003); f = np.minimum(f, ball(dx + r * .55, cy - r * .1, .0004, .0033 * r / .0085))
    f = smin(f, sd_chain(np.stack([ax, y, z], 1), [[.002, .060, 0], [.014, .072, 0], [.0245, .083, .0015]], [.0045, .0036, .0022]), .003)
    f = np.minimum(f, np.sqrt(x * x + (y - .105) ** 2 + (z - .0052) ** 2) - .0042); f = smin(f, ball(0, .1735, 0, .0042), .002)
    s_ = blade(ex, .050, .100, .0085, .0055, .9); s_ = smin(s_, np.sqrt(ex ** 2 + (y - .1035) ** 2 + z ** 2) - .0052, .0018); s_ = smin(s_, sd_chain(np.stack([ex, y, z], 1), [[.0, .062, 0], [.012, .068, 0], [.0185, .079, .001], [.0155, .087, .002]], [.0035, .003, .0022, .0026]), .003)
    return smin(d, smin(f, s_, .002), .003)
def bend(P, k=0):
    x, y, z = P.T; r = CR + z + .10 * np.maximum(y - .05, 0) + 1.6 * np.maximum(y - .06, 0) ** 2; a = x / CR + k * np.pi / 4; return np.stack([np.sin(a) * r, y - .029, np.cos(a) * r], 1)
lo_, hi_ = [-HX - .0010, -.006, -.012], [HX + .0010, .182, .016]
cf = Field(crown_sdf, lo_, hi_, .0009 if QUICK else .0006, coarse=4); cg = Field(lambda P: crown_sdf(P, False), lo_, hi_, .0010, coarse=4); ch = cg.mesh(); gz = cg.grad(ch.V); log('crown dense', len(ch.V))
imp = np.clip(.25 + .5 * sm(-.3, .5, gz[:, 2]) + .25 * sm(.055, .065, ch.V[:, 1]), 0, 1); ch.V = bend(ch.V); cs = decimate(ch, 930, imp); r_ = np.hypot(cs.V[:, 0], cs.V[:, 2]); y_ = cs.V[:, 1] + .029; flat = np.stack([CR * np.arctan2(cs.V[:, 0], cs.V[:, 2]), y_, r_ - CR - .10 * np.maximum(y_ - .05, 0) - 1.6 * np.maximum(y_ - .06, 0) ** 2], 1); low_n = cg.grad(flat); fc = flat[cs.F[:, :3]]; fnz = np.cross(fc[:, 1] - fc[:, 0], fc[:, 2] - fc[:, 0])[:, 2]
# the front fills the sheet's left two thirds, the back the rest; both are looked at straight on
LX, LY = hi_[0] - lo_[0], hi_[1] - lo_[1]; uv0 = np.stack([(flat[:, 0] - lo_[0]) / LX, (flat[:, 1] - lo_[1]) / LY], 1); uF = uv0 * [.655, .98] + [.005, .01]; uB = uv0 * [.325, .98] + [.670, .01]; isF = fnz >= 0; cs.uv = np.where(isF[:, None, None], uF[cs.F], uB[cs.F]); log('crown eighth', len(cs.F))
def frame(P, n): x, y, z = P.T; a = x / CR; s = .10 * (y > .05) + 3.2 * np.maximum(y - .06, 0); nz = n[:, 2]; ny = n[:, 1] - s * nz; return norm(np.stack([n[:, 0] * np.cos(a) + nz * np.sin(a), ny, nz * np.cos(a) - n[:, 0] * np.sin(a)], 1))
one = Mesh(bend(flat), cs.F, cs.uv); CT = TX; cb = Bake(one, CT, N=frame(flat, low_n), pad=8); pf = cb.lerp(flat); side = np.where(isF[cb.fi[cb.t][:, 0]], 1., -1.); fz = cb.lerp(low_n)[:, 2]
# every texel sees the fine surface along the sheet's own axis; the walls of the cut-outs look sideways instead
Pf = pf.copy(); Pf[:, 2] += side * .0035; steep = np.abs(fz) < .30
for _ in range(26): st = np.clip(cf.at(Pf), -.0012, .0012); Pf[:, 2] -= side * st * .8
miss = steep | (np.abs(Pf[:, 2] - pf[:, 2]) > .005); Pf[miss] = cf.snap(pf[miss], 5); nf = cf.grad(Pf); cao = cf.ao(Pf, nf, (.0015, .004, .009, .018), 1.2)
x, y, z = Pf.T; ex = HX - np.abs(x); el = np.sqrt((x / .0125) ** 2 + ((y - .029) / .0155) ** 2); es = np.sqrt((ex / .0062) ** 2 + ((y - .029) / .0062) ** 2); front = z > .0035; gem = np.maximum((1 - sm(.93, .97, el)) * front, (1 - sm(.9, .96, es)) * front * .999); small = (es < 1) & front; mid = np.sqrt(x * x + (y - .105) ** 2 + (z - .0052) ** 2) < .0046; gem = np.maximum(gem, mid * 1.)
def CHh(Q): return .00006 * noise(Q, 700., 51) + .00012 * noise(Q, 160., 52) + .00035 * noise(Q, 50., 53) - .00016 * (1 - sm(0, .10, np.abs(noise(Q * [1, .5, 1], 210., 54)))) * (noise(Q, 40., 55) > .12)
nh = np.where(gem[:, None] > .5, nf, cb.bump(nf, CHh, Pf, .0004)); tnc = cb.tangent(frame(Pf, nh))
tar = np.clip((1 - cao) * 2.3 + .75 * sm(0, .8, fbm(Pf, 45., 4, 56) + .15), 0, 1); wear = sm(.62, .95, cao) * sm(-.2, .5, noise(Pf, 120., 57)); cc = np.broadcast_to(GOLD * [.93, .90, .86], (len(Pf), 3)); cc = mixc(cc, [.17, .10, .045], tar * .88); cc = mixc(cc, [.10, .13, .085], tar * sm(.15, .6, noise(Pf, 60., 58)) * .5); cc = mixc(cc, [1., .74, .36], wear * .4)
gc = np.where(small[:, None], [.025, .10, .085], np.where(mid[:, None], [.62, .56, .50], [.11, .002, .007])) * (.75 + .5 * noise(Pf, 260., 59))[:, None]; cc = mixc(cc, gc, gem); crg = lerp(lerp(.30, .62, tar) + .06 * noise(Pf, 300., 60) - .06 * wear, .07, gem)
CC, CN, CO = cb.image(cc), cb.image(tnc * .5 + .5), cb.image(np.stack([.25 + .75 * cao, np.clip(crg, .05, 1), 1 - gem], 1)); CA = cb.image(np.clip(1 - gem, 0, 1) * .0 + gem)
ring = []; cN = []; r8 = np.random.RandomState(11)
def batter(P): return P + np.stack([noise(P, 7., 61), noise(P, 6., 62) * .7, noise(P, 7., 63)], 1) * .011
for k in range(8):
    f_ = flat.copy(); t = sm(.06, .17, f_[:, 1]); b_ = r8.uniform(-1, 1, 2) * [.35, .45]; b_ = b_ * (2.0 if k in (2, 5) else 1.); f_[:, 0] += t * b_[0] * (f_[:, 1] - .06) * .5; f_[:, 2] += t * b_[1] * (f_[:, 1] - .06) * .6; f_[:, 1] -= t * np.abs(b_).sum() * .012; ring.append(Mesh(batter(bend(f_, k)), cs.F, cs.uv)); R_ = rot([0, 1, 0], k * np.pi / 4); cN.append(frame(flat, low_n) @ R_.T)
crown = join(ring); crown.fix = np.concatenate(cN); log('crown', len(crown.F))

# ================================================================ the velvet that hangs from the crown and closes behind the face
nu_, nv_ = 56, 20; th = np.arange(nu_) / nu_ * 2 * np.pi; rows = []; rowS = []
SY = [.060, .054, .044, .028, .008, -.012, -.030, -.050, -.072, -.110]
prof = [(.105, .004, 0), (.100, .075, 0), (.080, .125, 0), (.045, .160, 0), (.004, .183, 0), (-.036, .190, 0), (-.052, .176, .15), (-.066, .150, .45), (-.085, .128, .8), (-.115, .118, 1), (-.155, .112, 1), (-.195, .102, 1), (-.232, .082, 1), (-.262, .054, 1), (-.282, .026, 1), (-.296, .013, 1), (-.306, .016, 1), (-.326, .021, 1), (-.350, .014, 1), (-.362, .001, 1)]
def hoodrow(j, y, r, fr):
    t = np.arctan2(np.sin(th), np.cos(th)); front = np.exp(-(t / .95) ** 4) * fr; pl = np.cos(th * 11 + 1.3 * np.sin(th * 3) + j * .10) + .45 * np.cos(th * 23 + j * .17 + 2 * np.sin(th * 2)); y0 = prof[j][0]; amp = np.interp(y0, [-.36, -.30, -.27, -.18, -.07, .0, .05, .11], [.18, .10, .20, .085, .05, .0, .045, .10]) * .8; rr = r * (1 + amp * pl + .05 * np.sin(th * 4 + 2) * fr); back = 1 + .10 * np.cos(th - np.pi) * fr
    x_ = np.sin(th) * rr * back; z_ = np.cos(th) * rr * back; z_ = np.where(front > 0, z_ * (1 - front) + front * np.minimum(z_, .030 * (y > -.27) + .004), z_); lean = sm(-.05, -.30, y); return np.stack([x_ + .010 * np.sin(y * 20) * lean, np.full(nu_, y) - .012 * (1 - np.cos(t)) * fr * .5, z_ - .035 * lean - .012 * fr], 1)
for j, (y, r, fr) in enumerate(prof): rows.append(hoodrow(j, y, r, fr)); rowS.append(hoodrow(j, SY[j] if j < len(SY) else y, [0.002, .045, .080, .104, .114, .118, .120, .122, .120, .117][j] if j < 10 else r, max(fr, [0, 0, 0, 0, 0, .1, .35, .6, .9, 1][j] if j < 10 else 0)))
hv = np.concatenate(rows); q = np.arange(nu_); hf = np.concatenate([np.stack([j * nu_ + q, (j + 1) * nu_ + q, (j + 1) * nu_ + (q + 1) % nu_, j * nu_ + (q + 1) % nu_], 1) for j in range(len(prof) - 1)]); hood = Mesh(hv, hf, np.zeros((len(hf), 4, 2)) + .5); # a dark lining 2-3 cm behind the porcelain, from cheek to cheek and under the chin, with a hollow where the mouth is; its lower half goes down with the jaw
bag = in_sets(m, [47, 48, 49, 6, 37, 29, 359]); LV = V1[~bag & (V1[:, 1] > .012)]; LC = np.array([0, .092, .030]); NA, NE_ = 15, 10; az = np.radians(np.linspace(-108, 108, NA)); el = np.radians(np.linspace(34, -88, NE_)); LE, LA = np.meshgrid(el, az, indexing='ij'); LD = np.stack([np.sin(LA) * np.cos(LE), np.sin(LE), np.cos(LA) * np.cos(LE)], -1).reshape(-1, 3)
lv = LV - LC; ll = np.linalg.norm(lv, axis=1); cs_ = LD @ (lv / ll[:, None]).T; w_ = np.exp((cs_ - 1) / .006); lr = (w_ * ll).sum(1) / w_.sum(1)
lr = lr - lerp(.021, .010, sm(.02, -.30, LD[:, 1])) - .024 * np.exp(-((LD - norm(np.array([0, -.02, 1.]))) ** 2).sum(1) / .10); lr = np.where(LD[:, 1] < -.86, np.minimum(lr, .070), lr); LP = LC + LD * lr[:, None]; LP[:NA] = LC + (LP[:NA] - LC) * [1, .92, .30]     # the first row folds back to the velvet
lw = sm(.100, .062, LP[:, 1]) * sm(-.02, .05, LP[:, 2]); LO = turn(LP, lw, [0, .118, .035], [1, 0, 0], .40) - lw[:, None] * [0, 0, .004]
i_ = (np.arange(NE_ - 1)[:, None] * NA + np.arange(NA - 1)[None]).ravel(); lf = np.stack([i_, i_ + NA, i_ + NA + 1, i_ + 1], 1); n0 = len(hv); hv = np.concatenate([hv, into(LP)]); hf = np.concatenate([hf, lf + n0]); softh = np.concatenate([np.concatenate(rowS), into(LP)]); openh = np.concatenate([np.concatenate(rows), into(LO)]); hood = Mesh(hv, hf, np.zeros((len(hf), 4, 2)) + .5)
hN = {k: hood.normals(v) for k, v in (('', hv), ('soft', softh), ('open', openh))}
log('hood', len(hf) * 2)

# ================================================================ out
g_ = GLB(); mt = g_.mat('porcelain', g_.tex(encode(COL, True, 84, alpha=HEAL), 'face'), g_.tex(encode(NRM, q=82), 'face_n'), g_.tex(encode(ORM, q=80, size=512), 'face_orm'), doubleSided=True)
total = g_.mesh('unworthy', mask, mt, shapes=shp, N=nsh); ec, ea = eye_texture(256, [.10, .045, .018], [.33, .17, .06], [.76, .72, .66], pupil=.42, veins=.10, seed=3); em = g_.mat('eye', g_.tex(encode(ec, True, 90, alpha=ea[..., None]), 'eye'), rough=.06); E_ = eyeball(ER * .985 * MS, 24, 14, .07, .62)
for s_, n_ in ((1, 'eye_L'), (-1, 'eye_R')): total += g_.mesh(n_, E_, em, pos=into(EC * [s_, 1, 1]))
cm = g_.mat('crown', g_.tex(encode(CC, True, 82, alpha=CA), 'crown'), g_.tex(encode(CN, q=80), 'crown_n'), g_.tex(encode(CO, q=78, size=512), 'crown_orm')); total += g_.mesh('crown', crown, cm, N=crown.fix); total += g_.mesh('hood', hood, g_.mat('velvet', factor=[.085, .010, .018, 1], rough=.95, doubleSided=True), shapes=dict(soft=softh, open=openh), N=hN)
g_.save(os.path.join(OUT, 'unworthy.glb')); log('triangles', total)
