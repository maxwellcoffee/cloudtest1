"""Shame: a flushed face that hides in a hood of its own skin and behind far too many hands.
HUMAN_CACHE=<folder with hbm/> python demons/shame.py [quick]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from veil_common import *
QUICK = 'quick' in sys.argv; TX = 512 if QUICK else 1024
SC = 1.52; ORG = np.array([0, .300, .030]); into = lambda P: (P - ORG) * SC; NAMES = ['open', 'blink', 'snarl', 'hurt', 'soft']
EC = np.array([.03588, .31003, .11546]); FL = np.array([-1, 1, 1]); EG = 1.24; ER = .01335 * EG

# ================================================================ the face
m = base('GEO-head_animation_realistic', 1); V = m.V; W = neighbours(m)
lowf = (in_sets(m, [24]) | (in_sets(m, [7]) & (V[:, 1] < .2285) & (V[:, 2] > .02))) & ~in_sets(m, [33, 11]); jaw = spread(W, lowf.astype(float), 34); jaw = np.where(V[:, 1] < .17, 1., jaw) * sm(-.03, .045, V[:, 2] + .3 * np.maximum(.2 - V[:, 1], 0))
upl = np.clip(gauss(V, [0, .2375, .148], [.030, .008, .02]) * 1.3, 0, 1) * ~lowf; lol = np.clip(gauss(V, [0, .2235, .145], [.030, .009, .02]) * 1.3, 0, 1) * lowf; Jaw = lambda P, a: turn(P, jaw, [0, .262, .035], [1, 0, 0], a) + (jaw * a)[:, None] * [0, -.004, -.002]
big = V.copy()
for s_ in (1, -1): c = EC * [s_, 1, 1]; big += (V - c) * (EG - 1) * np.exp(-(np.linalg.norm(V - c, axis=1) / .027) ** 4)[:, None]
def slit(P, c):
    """upper and lower edge of the lid opening, found as the empty band across the ball"""
    q = P - c; l = np.linalg.norm(q, axis=1); k = (l < ER * 1.22) & (q[:, 2] > 0); q = q[k]; az = np.arctan2(q[:, 0], q[:, 2]); el = np.arctan2(q[:, 1], np.hypot(q[:, 0], q[:, 2])); X = []; Uu = []; Ll = []
    for a in np.linspace(-1.0, 1.0, 21):
        j = np.abs(az - a) < .10; e = np.sort(np.r_[el[j], -1.2, 1.2]); g = np.diff(e) * ((e[1:] + e[:-1]) / 2 > -.6) * ((e[1:] + e[:-1]) / 2 < .6); i = np.argmax(g)
        if j.sum() > 3 and g[i] > .12: X.append(a); Uu.append(e[i + 1]); Ll.append(e[i])
    pu, pl = np.polyfit(X, Uu, 3), np.polyfit(X, Ll, 3); x0, x1 = X[0], X[-1]; log('lid opening', len(X), round(x0, 2), round(x1, 2), np.round(np.polyval(pu, 0), 2), np.round(np.polyval(pl, 0), 2)); return lambda a: (np.polyval(pu, np.clip(a, x0, x1)), np.minimum(np.polyval(pl, np.clip(a, x0, x1)), np.polyval(pu, np.clip(a, x0, x1)) - .02))
mL = slit(big[V[:, 0] > 0], EC); mR = slit(big[V[:, 0] < 0], EC * FL)
def eyes(P, up, lo, one=None):
    r = P.copy()
    for s_, k, f in ((1, V[:, 0] > 0, mL), (-1, V[:, 0] < 0, mR)): u, l = (one if one and s_ < 0 else (up, lo)); c = EC * [s_, 1, 1]; q = lids(big[k], c, ER, f, u, l, span=(.95, .75), reach=(1.25, 1.9)); r[k] = P[k] + q - big[k]
    return r
corner = lambda x, y, z=0: brush(V, [.027, .231, .131], [.012, .012, .015], [x, y, z]); inner = lambda y, x=-.002, z=.001: brush(V, [.016, .336, .135], [.012, .013, .03], [x, y, z]); outer = lambda y: brush(V, [.050, .334, .11], [.016, .012, .03], [0, y, 0])
B = big + brush(V, [.045, .268, .118], [.020, .018, .03], [.0035, -.002, .006]) + brush(V, [.045, .225, .10], [.018, .022, .03], [-.002, -.003, .001]) + brush(V, [.032, .292, .128], [.014, .006, .02], [0, -.0015, .0035]) + brush(V, [0, .276, .160], [.014, .012, .02], [0, -.001, .003], 0) + brush(V, [.036, .327, .125], [.018, .007, .02], [0, -.002, .003])
B += inner(.0078, -.0035, .003) + outer(-.0052) + corner(-.003, -.0058) + lol[:, None] * [0, .0022, .0018] + upl[:, None] * [0, -.0008, -.0012] + brush(V, [0, .200, .140], [.017, .011, .02], [0, .0035, .0040], 0) + brush(V, [.024, .247, .138], [.006, .014, .02], [0, 0, -.0022])
R = eyes(B, .50, .10); D = {}
D['open'] = eyes(Jaw(B, .32) + corner(-.004, -.010) + inner(.003) + lol[:, None] * [0, -.0015, 0], .62, .35)
D['blink'] = eyes(B, 1.06, 1.0)
D['snarl'] = eyes(Jaw(B, .20) + inner(-.0165, -.003, .007) + outer(.008) + corner(.0085, .002) + upl[:, None] * [0, .0080, .002] + lol[:, None] * [0, -.0070, .001] + brush(V, [.020, .260, .142], [.012, .014, .02], [.002, .006, .004]) + brush(V, [.045, .268, .118], [.02, .014, .03], [0, .006, .003]), -.10, .12)
D['hurt'] = eyes(Jaw(B, .11) + inner(.004) + corner(.006, -.006) + brush(V, [.045, .275, .118], [.02, .014, .03], [0, .006, .002]) + upl[:, None] * [0, .003, 0], .95, .85)
D['soft'] = eyes(B + inner(-.0045, .002, -.002) + outer(.0040) + corner(.0050, .0128, -.001) - lol[:, None] * [0, .0022, .0014] + upl[:, None] * [0, .0006, .001] - brush(V, [0, .200, .140], [.017, .011, .02], [0, .0030, .0035], 0) + brush(V, [.045, .262, .118], [.018, .014, .03], [.001, .005, .004]), .10, .16)
Nh = {k: m.normals(v) for k, v in {'': R, **D}.items()}
fi, c_ = m.tris(); T = m.F[fi, c_]; U = m.uv[fi, c_]; fs = m.fs[fi[:, 0]]; cen = V[T].mean(1); keep = (cen[:, 2] > -.035 - .25 * np.maximum(cen[:, 1] - .36, 0)) & (cen[:, 1] > .160) & (cen[:, 1] > .178 - .5 * (cen[:, 2] - .05)) & ~np.isin(fs, [35, 36]) & ~(np.isin(fs, [5, 6]) & (cen[:, 2] < .095)) & ~(np.isin(fs, [7]) & (cen[:, 2] < .045))
Tk, Uk = T[keep], U[keep]; dense = dict(V=V, T=Tk, U=Uk); at = dict(R0=V, V=R, N=Nh[''], **{'S' + k: D[k] for k in NAMES}, **{'N' + k: Nh[k] for k in NAMES}, bag=in_sets(m, [7]).astype(float)[:, None])
used = np.unique(Tk); mp = np.zeros(len(V), int); mp[used] = np.arange(len(used)); lowm = Mesh(V[used], np.c_[mp[Tk], mp[Tk[:, 2]]], np.concatenate([Uk, Uk[:, 2:]], 1)); A3 = lowm.V * [0, 1, 1] + np.abs(lowm.V) * [1, 0, 0]
imp = np.clip(.22 + gauss(A3, EC + [0, 0, .008], [.022, .013, .02]) * .8 + gauss(A3, [.008, .230, .142], [.026, .014, .02]) * .7 + gauss(A3, [0, .272, .15], [.02, .02, .03]) * .3 + .15 * (A3[:, 0] > .076), 0, 1); lowm = decimate(lowm, 21500, imp); vu = np.zeros((len(lowm.V), 2)); vu[lowm.F.ravel()] = lowm.uv.reshape(-1, 2); F_ = carry(dense, lowm.V, vu, at); log('face', len(lowm.F))

# ================================================================ the hood: its own skin, pulled up over the head and gathered behind
NPH, tt = 80, np.array([0, .05, .09, .12, .15, .19, .25, .32, .40, .48, .56, .63, .69, .74, .78, .82, .86, .90, .94, .975, 1.])
HT = [0, .05, .09, .12, .15, .20, .32, .45, .58, .68, .75, .80, .86, .91, .96, 1]; HK = [.84, .90, .955, 1.0, 1.05, 1.105, 1.18, 1.215, 1.17, 1.02, .72, .40, .45, .43, .27, .02]; HZ = [.020, .066, .088, .094, .091, .078, .046, .010, -.034, -.074, -.108, -.128, -.152, -.173, -.186, -.182]
FS_ = D['soft'][np.unique(m.F[~np.isin(m.fs, [5, 6, 7, 35, 36])])]; FA, FR = np.arctan2(FS_[:, 1] - .303, FS_[:, 0]), np.hypot(FS_[:, 0], FS_[:, 1] - .303)
def rimz(ph): si = np.sin(ph); return .046 - .026 * np.clip(si, 0, 1) ** 2 + .026 * np.clip(-si, 0, 1) ** 3
def _ext():
    a = np.linspace(-np.pi, np.pi, 181); r_ = []
    for x in a: k = (np.abs(np.arctan2(np.sin(FA - x), np.cos(FA - x))) < .07) & (np.abs(FS_[:, 2] - rimz(x)) < .010); r_.append(FR[k].max() if k.any() else np.nan)
    r_ = np.array(r_); ok = ~np.isnan(r_); r_ = np.interp(a, a[ok], r_[ok]); r_[0] = r_[-1] = (r_[0] + r_[-1]) / 2; return a, ndi.gaussian_filter1d(r_, 1.5, mode='wrap')
EXA, EXR = _ext()
def cowl(ph, t, st=''):
    kk, z = np.interp(t, HT, HK), np.interp(t, HT, HZ); far = sm(.56, .76, t)
    co, si = np.cos(ph), np.sin(ph); mid = np.exp(-((t - .46) / .24) ** 2); q = ph + .10 * np.sin(ph * 3 + t * 5) + 1.0 * sm(.60, 1, t) + .12 * np.sin(ph * 5 + 1.3)
    crease = lambda n, o: 1 - 2 * np.abs(np.sin(q * n / 2 + o)) ** .7
    f = .55 * crease(11, .3 + 1.2 * t) + (.38 * crease(19, 1.1 - 2.0 * t) + .25 * crease(31, 2. + 1.5 * t)) * (1 - .75 * far); amp = np.interp(t, [0, .10, .16, .3, .6, .74, .80, .87, 1], [.004, .020, .034, .046, .066, .13, .20, .15, .10]) * (.7 if st == 'soft' else 1.25 if st == 'snarl' else 1); k = kk * (1 + amp * f) + .012 * np.sin(t * 34 + 2 * np.sin(ph * 2) + ph) * mid
    rim = 1 - sm(.10, .60, t); up = np.clip(si, 0, 1)
    if st == 'snarl': k = k * (1 + .12 * rim); z = z - .018 * rim
    if st == 'hurt': k = k * (1 - .085 * rim); z = z + .010 * rim
    if st == 'open': k = k * (1 + .03 * rim)
    if st == 'soft': k = k * (1 + .05 * rim); z = z - .066 * rim * (.45 + .75 * up) - .020 * mid
    x = lerp(.092, .112, far) * k * co; y = lerp(.150, .122, far) * k * si; dn = np.clip(-si, 0, 1); y = y - .100 * dn ** 3 * mid - .012 * dn * rim; x = x * (1 - .28 * dn ** 2 * mid); y = y + .024 * np.exp(-((np.arctan2(co, si)) / .42) ** 2) * np.exp(-((t - .42) / .2) ** 2) * (0 if st == 'soft' else 1); y = y - .022 * sm(.55, 1, t) - .016 * sm(.80, 1, t); z = z - .020 * up * mid + .012 * dn * rim
    if st == 'soft':                                   # its edge comes to lie on the temples, under the jaw it becomes a fold of the neck
        e_ = np.interp(np.arctan2(si, co), EXA, EXR); lip = np.interp(t, [0, .05, .09, .12, .15, .19, .30], [-.010, -.0015, .0025, .0060, .0095, .0135, .021]) + .0015 * f * sm(.05, .15, t); r_ = e_ + lip * (1 + .8 * dn); z_ = rimz(ph) + np.interp(t, [0, .05, .09, .12, .15, .19, .30], [.004, .0025, .002, -.001, -.006, -.015, -.036]); w = 1 - sm(.16, .42, t); x = lerp(x, r_ * co, w); y = lerp(y, r_ * si, w); z = lerp(z, z_, w)
    P = np.stack([x, .303 + y, z], -1); return P + np.stack([noise(P, 17., 111), noise(P, 15., 112), noise(P, 17., 113)], -1) * (.0065 if st != 'soft' else .0065 * sm(.10, .35, t)[..., None])
def grid(nph, t, st=''):
    ph = np.linspace(-np.pi / 2, 1.5 * np.pi, nph + 1); PH, T_ = np.meshgrid(ph, t, indexing='ij'); return cowl(PH.ravel(), T_.ravel(), st)
_a = np.linspace(-np.pi, np.pi, 40, endpoint=False); _p = np.stack([cowl(_a, np.full(40, x)) for x in tt]); _w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_p, axis=0), axis=2).mean(1))]; VT = .65 * _w / _w[-1] + .35 * tt       # the sheet follows the length of the skin, so nothing is stretched at the back
def gridmesh(nph, t):
    n = len(t); q = (np.arange(nph)[:, None] * n + np.arange(n - 1)[None]).ravel(); F = np.stack([q, q + n, q + n + 1, q + 1], 1)[:, ::-1]; u, v = np.meshgrid(np.linspace(.004, .996, nph + 1), .004 + .205 * np.interp(t, tt, VT), indexing='ij'); return F, np.stack([u.ravel(), v.ravel()], 1)[F]
cF, cU = gridmesh(NPH, tt); hood = Mesh(grid(NPH, tt), cF, cU); tf = np.interp(np.linspace(0, 1, 121), np.linspace(0, 1, 21), tt); dF, dU = gridmesh(480, tf); hoodhi = Mesh(grid(480, tf), dF, dU); nout = hood.normals(); log('hood', len(cF) * 2, 'outward', np.mean((nout * (hood.V - [0, .3, -.03])).sum(1) > 0))
def seamless(N, n, nph): N = N.reshape(nph + 1, n, 3); a = norm(N[0] + N[-1]); N[0] = N[-1] = a; return N.reshape(-1, 3)
hN = {k: seamless(Mesh(grid(NPH, tt, k), cF).normals(), len(tt), NPH) for k in ['', *NAMES]}

# ================================================================ a hand on a long arm that bends round behind the head
ALEN, ELB, LV = .32, .115, 3
_s = np.linspace(0, ALEN * 1.08, 1600); _a = .18 * np.minimum(_s / ELB, 1) * sm(0, .04, _s) + 1.90 * sm(ELB - .023, ELB + .023, _s) + .40 * np.clip((_s - ELB) / (ALEN - ELB), 0, 2); _y = .005 + np.r_[0, np.cumsum(np.cos(_a[1:]) * np.diff(_s))]; _z = -np.r_[0, np.cumsum(np.sin(_a[1:]) * np.diff(_s))]
_u = np.cumsum(1 + 2.2 * np.exp(-((_s - ELB) / .034) ** 2)); _u = (_u - _u[0]) / np.interp(ALEN, _s, _u - _u[0])        # more loops where it bends
def arm_curve(u): s_ = np.interp(u, _u, _s); return np.interp(s_, _s, _y), np.interp(s_, _s, _z), np.interp(s_, _s, _a), s_
def hand(level, st=''):
    h = base('Hand  - Realistic', level); P = h.V.copy(); Wh = neighbours(h); al = {}; it = {0: 2, 1: 5, 2: 16, 3: 44}[level]
    F5 = dict(index=(19, 16, 3), middle=(18, 15, 4), ring=(17, 14, 5), little=(13, 12, 11), thumb=(23, 22, 21)); c0 = lambda ss: P[in_sets(h, ss)].mean(0)
    tips = np.stack([c0([k[2]]) for k in F5.values()]); nail = np.nonzero(in_sets(h, [10]) & ~in_sets(h, [3, 4, 5, 11, 21]))[0]; near = np.argmin(np.linalg.norm(P[nail][:, None] - tips[None], axis=2), 1)
    cfg = {'': dict(mcp=.10, pip=.30, dip=.22, sp=.05, th=(.10, .12, .12)), 'curl': dict(mcp=.42, pip=.98, dip=.72, sp=.14, th=(.25, .50, .60)), 'spread': dict(mcp=-.22, pip=.10, dip=.05, sp=.30, th=(-.35, .02, .0))}[st]; Q = P.copy()
    for i, (nm, (a, b_, c)) in enumerate(F5.items()):
        A, B_, C = c0([a]), c0([b_]), c0([c]); d = norm(C - A); la = (P - A) @ d; m0 = in_sets(h, [a, b_, c]); m0[nail[near == i]] = True; mem = spread(Wh, m0.astype(float), it // 2); s1 = (P[in_sets(h, [a]) & in_sets(h, [b_])].mean(0) - A) @ d; s2 = (P[in_sets(h, [b_]) & in_sets(h, [c])].mean(0) - A) @ d; s0 = ((P[in_sets(h, [a]) & in_sets(h, [24])].mean(0) - A) @ d)
        tip = la[in_sets(h, [c])].max(); e = 1.34 if nm != 'thumb' else 1.18; t = la - s0; ax = A + np.outer(la, d); rad = Q - ax; j1 = np.exp(-((la - s1) / .006) ** 2); j2 = np.exp(-((la - s2) / .005) ** 2); thin = 1 - mem * sm(0, .01, t) * (.20 - .17 * j1 - .13 * j2 + .10 * sm(s2, tip, la)); Q = ax + rad * thin[:, None]; Q += d * (np.maximum(t, 0) * (e - 1) * mem)[:, None]
        pv = lambda s_: A + d * (s0 + (s_ - s0) * e); lb = (Q - A) @ d; n_ = np.array([0, 0, -1.]) if nm != 'thumb' else norm(np.array([-.55, .15, -.8])); axs = norm(np.cross(d, n_)); an = (cfg['mcp'], cfg['pip'], cfg['dip']) if nm != 'thumb' else cfg['th']; k1 = 1 + .10 * np.sin(i * 2.1)
        for s_, g_ in ((s2, an[2]), (s1, an[1]), (s0, an[0])): zz = s0 + (s_ - s0) * e; Q = turn(Q, mem * sm(-.0065, .0065, lb - zz), pv(s_), axs, g_ * k1)
        if nm != 'thumb': Q = turn(Q, mem * sm(-.008, .008, lb - s0), pv(s0), [0, 0, 1], cfg['sp'] * dict(index=1.0, middle=.25, ring=-.45, little=-1.2)[nm])
        al[nm] = dict(A=A, d=d, s2=s2, tip=tip, mem=mem, la=la, sets=(a, b_, c))
    # forearm, a sharp elbow, an upper arm that goes back into the hood
    y = Q[:, 1]; arm = y > .005; u = np.clip((y - .005) / .073, 0, 1.05); x, cy, cz, an, s_ = Q[:, 0], *arm_curve(u); yk = np.arange(.005, .0721, .0134); hx, ox, hz, oz = np.stack([(lambda a: [(a[:, 0].max() - a[:, 0].min()) / 2, (a[:, 0].max() + a[:, 0].min()) / 2, (a[:, 2].max() - a[:, 2].min()) / 2, (a[:, 2].max() + a[:, 2].min()) / 2])(Q[np.abs(y - k_) < .003]) for k_ in yk], 1); I_ = lambda v: np.interp(y, yk, v)
    xn, zn = (x - I_(ox)) / I_(hx), (Q[:, 2] - I_(oz)) / I_(hz); prof = lambda *v: np.interp(s_, _s, ndi.gaussian_filter1d(np.interp(_s, [0, .009, .026, .048, .078, .100, ELB, .140, .185, .250, .320], v), 30, mode='nearest'))
    wx = prof(hx[0], hx[0], .0232, .0262, .0325, .0288, .0296, .0222, .0262, .0205, .0155); wz = prof(hz[0], hz[0], .0185, .0205, .0268, .0250, .0232, .0232, .0270, .0205, .0155); b0 = sm(.030, .004, s_); xo = ox[0] * b0 + .0030 * np.exp(-((s_ - .075) / .03) ** 2); zo = oz[0] * b0 + .0022 * np.exp(-((s_ - .080) / .03) ** 2) - .0030 * np.exp(-((s_ - .190) / .035) ** 2)
    eb_ = np.exp(-((s_ - ELB) / .0150) ** 2); z = zn * wz * (1 - .26 * eb_ * (zn < 0)) + zo + .0135 * np.exp(-((s_ - ELB - .002) / .0100) ** 2) * sm(.15, .95, zn) * np.exp(-(xn / .55) ** 2) - .0020 * np.exp(-(np.abs(xn) / .22) ** 2) * sm(.3, .8, zn) * np.exp(-((s_ - .060) / .028) ** 2); x_ = xn * wx + xo; Q2 = np.stack([x_, cy + z * np.sin(an), cz + z * np.cos(an)], 1); h.V = np.where(arm[:, None], Q2, Q); h.base = P; h.al = al; return h
hd = hand(LV); hd.F_all = hd.F; capf = hd.base[hd.F].mean(1)[:, 1] > .0765; hd.F, hd.uv, hd.fs = hd.F[~capf], hd.uv[~capf], hd.fs[~capf]
hS = {k: hand(LV, k).V for k in ('curl', 'spread')}; log('hand', len(hd.F) * 2, hd.V.min(0), hd.V.max(0))
if 'clay' in sys.argv:
    g = GLB(); fm = Mesh(into(F_['V']), lowm.F, lowm.uv); mt = g.mat('c', factor=[.62, .5, .45, 1], rough=.5); g.mesh('face', fm, mt, shapes={k: into(F_['S' + k]) for k in NAMES}, N={'': norm(F_['N']), **{k: norm(F_['N' + k]) for k in NAMES}})
    g.mesh('hood', Mesh(into(hood.V), hood.F, hood.uv), g.mat('h', factor=[.4, .25, .25, 1], rough=.6, doubleSided=True), shapes={k: into(grid(NPH, tt, k)) for k in NAMES}, N=hN); E_ = eyeball(ER * SC * .985, 20, 12, .07, .5)
    for s_ in (1, -1): g.mesh('eye%d' % s_, E_, g.mat('e', factor=[.05, .04, .03, 1], rough=.1), pos=into(EC * [s_, 1, 1]))
    x_ = .75
    for k, v in (('', hd.V), *hS.items()): g.mesh('hand' + k, Mesh(v * SC, hd.F, hd.uv), mt, pos=[x_, .05, 0]); x_ += .30
    g.save(os.path.join(CACHE, 'w_demons/0/out/clay.glb')); sys.exit()

# ================================================================ paint: face and hood share a sheet
BASE, RAW = np.array([.50, .275, .205]), np.array([.47, .062, .052])
def paint_face():
    sel = ~np.isin(m.fs, [35, 36]); whole = Mesh(into(R), m.F[sel], m.uv[sel]); b = Bake(whole, TX, N=Nh['']); p = b.lerp(V); pb = b.lerp(big); bagt = b.lerp(in_sets(m, [7]).astype(float)); X = np.abs(p[:, 0]); q = np.c_[X, p[:, 1:]]
    ao = np.clip(b.lerp(vertex_ao(into(R), np.concatenate([m.F[sel][:, :3], m.F[sel][:, [0, 2, 3]]]), into(R), Nh[''], 24 if QUICK else 64, .10)) * 1.1, 0, 1)
    gap = np.full(len(p), 9.); near = np.full(len(p), 9.)
    for s_, f in ((1, mL), (-1, mR)): qq = pb - EC * [s_, 1, 1]; l = np.linalg.norm(qq, axis=1) / ER; az = np.arctan2(qq[:, 0], qq[:, 2]); el = np.arctan2(qq[:, 1], np.hypot(qq[:, 0], qq[:, 2])); mu, ml = f(az); k = (l < 1.7) & (qq[:, 2] > 0) & (np.abs(az) < 1.25); gap[k] = np.where(el[k] > (mu + ml)[k] / 2, (el - mu)[k], -(ml - el)[k] - .001 * 0 - 10 * 0); near[k] = l[k]
    upg = np.where(near < 2, gap, 9.); lid = np.exp(-((np.linalg.norm(q - EC - [0, .002, .010], axis=1) - .008) / .012) ** 2)
    blot = fbm(p, 34., 4, 120); ck = np.clip(gauss(q, [.045, .263, .120], [.026, .024, .05]) * 1.25 + gauss(q, [0, .271, .160], [.016, .013, .02]) * .9 + sm(.072, .082, X) * sm(.33, .30, p[:, 1]) + gauss(q, [0, .198, .14], [.02, .012, .04]) * .6 + gauss(q, [.022, .372, .12], [.03, .02, .06]) * .5 + lid * .55, 0, 1.3); flush = np.clip(sm(.05, 1.0, ck + blot * .45) + .18 * sm(.2, .7, blot), 0, 1)
    c = np.broadcast_to(BASE, (len(p), 3)) * (1 + .09 * fbm(p, 60., 4, 121))[:, None]; c = mixc(c, [.46, .27, .22], .4 * sm(0, .6, fbm(p, 15., 3, 122))); c = mixc(c, RAW, flush * .80); c = mixc(c, [.29, .115, .14], np.clip(gauss(q, EC + [0, -.018, .012], [.020, .007, .02]) * .65 + gauss(q, EC + [-.018, .010, .004], [.009, .012, .02]) * .45, 0, 1))
    lips = np.clip((gauss(p, [0, .2345, .150], [.027, .0052, .02]) + gauss(p, [0, .2245, .148], [.024, .0068, .02])) * 1.35 - .25, 0, 1) * (bagt < .5); c = mixc(c, [.36, .085, .080], lips * .8); chew = lips * sm(.1, .5, noise(p, 240., 123)); c = mixc(c, [.60, .16, .13], chew * .6)
    rimr = np.exp(-(np.abs(upg) / .10) ** 2) * (near < 1.35); c = mixc(c, [.42, .075, .070], rimr * .7); lash = np.exp(-((upg - .05) / .045) ** 2) * (upg > 0) * (near < 1.4) * (.45 + .8 * np.clip(noise(p * [1, .12, 1], 900., 124), 0, 1)); c = mixc(c, [.05, .025, .02], np.clip(lash, 0, 1) * .8)
    bx = X; by = np.interp(bx, [.008, .018, .032, .046, .058], [.3345, .3395, .3430, .3405, .3330]); bw = np.interp(bx, [.006, .014, .035, .058], [.0030, .0052, .0044, .0012]); hair = np.clip(1 - np.abs(noise(np.stack([bx * 1.0 - (p[:, 1] - by) * .9, (p[:, 1] - by) * .25, 0 * bx], 1), 620., 125)) * 3.2, 0, 1); brow = np.exp(-((p[:, 1] - by) / bw) ** 2) * sm(.004, .012, bx) * sm(.062, .050, bx) * (.42 + .58 * hair); c = mixc(c, [.075, .036, .025], brow * .85)
    frk = sm(.30, .20, cells(p, .0070, 126)[0][:, 0] + .3 * noise(p, 300., 127)) * sm(-.1, .4, noise(p, 30., 128)); c = mixc(c, [.34, .13, .08], frk * .40); cap = (1 - sm(0, .12, np.abs(noise(p + .004 * np.stack([noise(p, 80., 1), noise(p, 80., 2), noise(p, 80., 3)], 1), 190., 129)))) * flush; c = mixc(c, [.50, .04, .05], cap * .35)
    nost = gauss(q, [.0085, .2615, .1475], [.0042, .0030, .006]); c = mixc(c, [.06, .015, .012], np.clip(nost * 1.2, 0, 1)); c = mixc(c, c * [.50, .26, .26], np.clip((1 - ao) * 1.35, 0, 1) * .9); bagd = sm(.4, .9, bagt); c = mixc(c, np.array([.085, .010, .012]) * (.4 + .6 * sm(.09, .14, p[:, 2]))[:, None], bagd); sock = b.lerp(in_sets(m, [5, 6]).astype(float)) > .6; c = np.where(sock[:, None], np.array([.22, .04, .04]), c)
    def tear(P): return np.exp(-(((np.abs(P[:, 0]) - .036 - .0035 * np.sin(P[:, 1] * 120.) - .10 * np.maximum(.262 - P[:, 1], 0)) / (.0019 + .0009 * np.sin(P[:, 1] * 420))) ** 2)) * sm(.196, .206, P[:, 1]) * sm(.2985, .294, P[:, 1]) * (P[:, 2] > .07)
    def Hf(P):
        Xq = np.c_[np.abs(P[:, 0]), P[:, 1:]]; cd = cells(P, .00135, 130)[0]; pr = np.minimum((cd[:, 1] - cd[:, 0]) * 2.2, 1) * .000075 - .00016 * sm(.24, .10, cells(P, .0034, 131)[0][:, 0]) * np.clip(gauss(Xq, [.02, .27, .14], [.035, .04, .06]) * 1.5, 0, 1)
        fh = sm(.345, .356, P[:, 1]) * sm(.415, .385, P[:, 1]) * sm(.060, .030, Xq[:, 0]); arch = P[:, 1] + .22 * np.exp(-(Xq[:, 0] / .022) ** 2) * -.028 + .0016 * noise(P, 45., 132); fw = -(1 - np.abs(np.sin(arch * 330))) ** 4 * fh * .00085
        cr = -np.exp(-((Xq[:, 0] - .0075 - .1 * (P[:, 1] - .335)) / .0012) ** 2) * sm(.322, .332, P[:, 1]) * sm(.356, .345, P[:, 1]) * .0008; e_ = np.linalg.norm(Xq - EC, axis=1) / ER; bags = np.cos(e_ * 26 + noise(P, 70., 133)) * np.exp(-((e_ - 1.75) / .28) ** 2) * (P[:, 1] < EC[1]) * .00035; crow = np.cos(np.arctan2(P[:, 1] - .308, Xq[:, 0] - .040) * 16 + noise(P, 60., 134)) * gauss(Xq, [.064, .309, .09], [.010, .016, .03]) * .0004
        ch = noise(P, 210., 135) * gauss(Xq, [0, .200, .14], [.020, .012, .03]) * .0009; lp = np.clip((gauss(P, [0, .2345, .150], [.027, .0052, .02]) + gauss(P, [0, .2245, .148], [.024, .0068, .02])) * 1.35 - .25, 0, 1); ll = np.sin(P[:, 0] * 2100 + 3 * noise(P, 120., 136)) * lp * .00020
        return pr + fw + cr + bags + crow + ch + ll + .00030 * noise(P, 95., 137) + tear(P) * .0007
    nh = b.bump(b.N, Hf, p, float(np.median(b.px)) * .8 / SC); tn = b.tangent(nh); wetf = np.clip(tear(p) * .95 + rimr * .9 + lips * .45 + bagd + .35 * gauss(q, [0, .272, .16], [.012, .012, .02]), 0, 1); rough = lerp(.50 + .08 * fbm(p, 80., 2, 138) - .08 * flush, .14, wetf)
    hb = Bake(hoodhi, TX); hp = hb.P; lowN = Mesh(hood.V, cF).normals(); t_ = np.interp((1 - hb.uv[:, 1] - .004) / .205, VT, tt); lb = Bake(Mesh(hood.V, cF, cU), TX, N=seamless(lowN.copy(), len(tt), NPH)); hh = Mesh(hoodhi.V, dF).normals(); hh = seamless(hh, len(tf), 480); hn = norm(hb.lerp(hh)); hao = np.clip(hb.lerp(vertex_ao(np.concatenate([hoodhi.V[::1]]), np.concatenate([dF[:, :3], dF[:, [0, 2, 3]]]), hoodhi.V, hh, 10 if QUICK else 20, .05)), 0, 1)
    hc = np.broadcast_to(np.array([.34, .150, .135]), (len(hp), 3)) * (1 + .16 * fbm(hp, 30., 4, 140))[:, None]; hc = mixc(hc, [.135, .058, .078], sm(.25, .85, t_) * .75 + .2 * sm(0, .6, fbm(hp, 14., 3, 141))); hc = mixc(hc, [.52, .20, .165], np.exp(-((t_ - .13) / .07) ** 2) * (.75 + .4 * noise(hp, 40., 142))); hv = (1 - sm(0, .09, np.abs(noise(hp + .008 * np.stack([noise(hp, 40., 4), noise(hp, 40., 5), noise(hp, 40., 6)], 1), 34., 143)))) * sm(-.3, .3, noise(hp, 16., 144)); hc = mixc(hc, [.15, .06, .12], np.clip(hv, 0, 1) * .55); hc = mixc(hc, [.10, .028, .030], sm(.045, .0, t_) * .85); hc = mixc(hc, hc * [.34, .24, .28], np.clip((1 - hao) * 2.2, 0, 1) * .85)
    def Hh(P): cd = cells(P * [1, .8, 1], .0034, 145)[0]; w = P + .010 * np.stack([noise(P, 30., 7), noise(P, 30., 8), noise(P, 30., 9)], 1); return .00018 * np.minimum((cd[:, 1] - cd[:, 0]) * 2, 1) + .0011 * ridge(w * [1, .45, 1], 60., 3, 146) + .0011 * np.clip(1 - np.abs(noise(P + .008 * np.stack([noise(P, 40., 4), noise(P, 40., 5), noise(P, 40., 6)], 1), 34., 143)) * 9, 0, 1) * sm(-.3, .3, noise(P, 16., 144))
    hnn = hb.bump(hn, Hh, hp, float(np.median(hb.px)) * .9); full = np.zeros((TX, TX, 3), 'f'); full[hb.k] = hnn; got = np.zeros((TX, TX), bool); got[hb.k] = True; di, ii = ndi.distance_transform_edt(~got, return_indices=True); full = full[ii[0], ii[1]]; htn = lb.tangent(norm(full[lb.k]))
    cut = int(TX * (1 - .2165)); mixh = lambda A, B_: np.concatenate([A[:cut], B_[cut:]]); COL = mixh(b.image(c), hb.image(hc)); NRM = mixh(b.image(tn * .5 + .5), lb.image(htn * .5 + .5)); ORM = mixh(b.image(np.stack([(.25 + .75 * ao) * (1 - .92 * bagd), np.clip(lerp(rough, .62, bagd), .06, 1), 0 * rough], 1)), hb.image(np.stack([.15 + .85 * hao, .52 + .1 * noise(hp, 90., 147) - .12 * np.clip(hv, 0, 1), 0 * t_], 1))); FLU = mixh(b.image(np.clip(flush + .5 * rimr, 0, 1)), hb.image(.55 * np.exp(-((t_ - .13) / .10) ** 2)))
    return COL, NRM, ORM, FLU
COL, NRM, ORM, FLU = kept('shame_face_%d' % QUICK, 'keep' in sys.argv, paint_face); log('face painted')

# ================================================================ hands: light mesh, fine normals
hv_ = {k: hand(LV, k).V for k in ('', 'curl', 'spread')}; T1 = np.concatenate([hd.F[:, :3], hd.F[:, [0, 2, 3]]]); U1 = np.concatenate([hd.uv[:, :3], hd.uv[:, [0, 2, 3]]]); u_ = np.unique(hd.F); mp = np.zeros(len(hd.V), int); mp[u_] = np.arange(len(u_)); lh = Mesh(hd.V[u_], mp[hd.F], hd.uv); by_ = hd.base[u_][:, 1]; tipimp = sm(.02, -.10, by_); sb_ = arm_curve(np.clip((by_ - .005) / .073, 0, 1.05))[3]; elb_ = np.exp(-((sb_ - ELB) / .034) ** 2) * (by_ > .005); lh = decimate(lh, 3300, np.clip(.18 + .45 * tipimp + .62 * elb_ + .12 * (by_ > 0), 0, 1)); vu = np.zeros((len(lh.V), 2)); vu[lh.F.ravel()] = lh.uv.reshape(-1, 2)
hNn = {k: Mesh(v, hd.F).normals() for k, v in hv_.items()}; La = carry(dict(V=hd.V, T=T1, U=U1), lh.V, vu, dict(**{'V' + k: v for k, v in hv_.items()}, **{'N' + k: v for k, v in hNn.items()}), 1.); lh.V = La['V']; log('light hand', len(lh.F))
def paint_hand():
    h2 = hand(LV); k_ = h2.base[h2.F].mean(1)[:, 1] <= .0765; hs2 = Mesh(h2.V, h2.F[k_], h2.uv[k_]); hb2 = Bake(hs2, TX); lb2 = Bake(lh, TX, N=norm(La['N'])); P0 = hb2.lerp(h2.base); P1 = hb2.P; hn2 = hb2.N; hA = np.clip(hb2.lerp(vertex_ao(hd.V, T1, h2.V, h2.normals(), 16 if QUICK else 32, .06)), 0, 1)
    kn = np.zeros(len(P0)); nail = np.zeros(len(P0)); cut_ = np.zeros(len(P0)); crea = np.zeros(len(P0)); tipm = np.zeros(len(P0)); dors = sm(-.2, .5, hn2[:, 2])
    def fingers(P, dors_):
        kn = nail = groove = crea = tipm = 0
        for i, (nm, f) in enumerate(h2.al.items()):
            d = f['d']; al_ = (P - f['A']) @ d; r_ = P - f['A'] - np.outer(al_, d); nz = np.array([0, 0, 1.]) if nm != 'thumb' else norm(np.array([.55, -.1, .8])); nz = norm(nz - d * (nz @ d)); u = r_ @ np.cross(d, nz); v = r_ @ nz; w = np.exp(-(np.linalg.norm(r_, axis=1) / .012) ** 4) * (al_ > -.012 - .02 * (nm == 'thumb')) * (al_ < f['tip'] + .003); hw = .0052 if nm != 'little' else .0042; hw = .0064 if nm == 'thumb' else hw
            c0 = f['tip'] - .0050; e_ = np.sqrt((np.abs(u) / hw) ** 2 + (np.abs(al_ - c0) / .0068) ** 2); top = sm(.0005, .0022, v) * w; nail = nail + sm(1.02, .93, e_) * top; groove = groove + np.exp(-((e_ - 1.04) / .07) ** 2) * top * (al_ < c0 + .003)
            js = [f['la'][f['mem'] > .5].min() * 0 + x for x in (0.,)]; pip = (f['s2'] - .023 if nm != 'thumb' else f['s2'] - .026); 
            for s_, a_ in ((f['s2'], .7), (pip, 1.), (-.018, 1.1)): kn = kn + np.exp(-((al_ - s_) / .0062) ** 2) * w * sm(-.002, .004, v) * a_; crea = crea + np.exp(-((al_ - s_) / .0050) ** 2) * np.cos((al_ - s_) * 2600 + 2.0 * np.cos(u * 500)) * w
            tipm = tipm + sm(f['s2'] + .004, f['tip'], al_) * w
        return kn, nail, groove, crea, tipm
    kn, nail, groove, crea, tipm = fingers(P0, dors); nail = np.clip(nail, 0, 1); arm_ = sm(.0, .06, P0[:, 1]); hA = lerp(hA, .85, sm(0, .02, P0[:, 1]) * .8); palm = sm(.1, -.5, hn2[:, 2]) * (1 - arm_)
    hcol = np.broadcast_to(BASE * [.97, .93, .93], (len(P0), 3)) * (1 + .12 * fbm(P0, 60., 4, 150))[:, None]; hf_ = np.clip(kn * .85 + tipm * .85 + palm * .45 + .5 * sm(.1, .7, fbm(P0, 40., 3, 151)), 0, 1); hcol = mixc(hcol, RAW * [.95, 1.2, 1.2], hf_ * .66); wv = P0 + .006 * np.stack([noise(P0, 60., 11), noise(P0, 60., 12), 0 * P0[:, 0]], 1); vn = (1 - sm(0, .13, np.abs(noise(wv * [1, .35, .6], 75., 152)))) * sm(-.3, .2, noise(P0, 25., 153)) * dors * sm(-.10, -.07, P0[:, 1]); hcol = mixc(hcol, [.27, .16, .24], np.clip(vn, 0, 1) * .50); ua_ = np.clip((P0[:, 1] - .005) / .073, 0, 1.05); sa_ = arm_curve(ua_)[3] * (P0[:, 1] > .005); hcol = mixc(hcol, [.36, .15, .13], sm(.02, .10, sa_) * .55); hcol = mixc(hcol, RAW * [1., 1.3, 1.3], np.exp(-((sa_ - ELB) / .016) ** 2) * sm(0, .02, P1[:, 2] - np.interp(sa_, _s, _z)) * .28); hcol = mixc(hcol, [.15, .062, .078], sm(.15, .29, sa_) * .92); hcol = mixc(hcol, [.62, .36, .31], nail * .85); hcol = mixc(hcol, [.20, .06, .05], np.clip(groove, 0, 1) * .6); hcol = mixc(hcol, hcol * [.45, .26, .27], np.clip((1 - hA) * 1.4, 0, 1) * .8)
    def Hd(P): k0, n0, g0, c1, _ = fingers(P, 1); cd = cells(P, .0014, 154)[0]; w = P + .006 * np.stack([noise(P, 60., 11), noise(P, 60., 12), 0 * P[:, 0]], 1); return .00007 * np.minimum((cd[:, 1] - cd[:, 0]) * 2, 1) * (1 - np.clip(n0, 0, 1)) + .00011 * np.clip(c1, -1, 1) - .00065 * np.clip(g0, 0, 1) + .00035 * np.clip(n0, 0, 1) + .0006 * np.clip(1 - np.abs(noise(w * [1, .35, .6], 75., 152)) * 7, 0, 1) * sm(-.3, .2, noise(P, 25., 153)) * sm(-.10, -.07, P[:, 1]) + .0006 * ridge(P * [1, .10, 1], 110., 2, 155) * sm(-.10, -.04, P[:, 1]) * sm(.022, .004, P[:, 1]) + .00022 * np.cos((arm_curve(np.clip((P[:, 1] - .005) / .073, 0, 1.05))[3] - ELB) * 1500 + 2 * noise(P, 90., 158)) * np.exp(-((arm_curve(np.clip((P[:, 1] - .005) / .073, 0, 1.05))[3] - ELB) / .013) ** 2) * (P[:, 1] > .005) + .00025 * noise(P, 130., 156)
    e = .00035; tt1 = norm(np.cross(hn2, [0, 1, 0.003])); bt1 = np.cross(hn2, tt1); g1 = (Hd(P0 + tt1 * e) - Hd(P0 - tt1 * e)) / (2 * e); stretch = 1 / (1 + 1.6 * arm_); g2 = (Hd(P0 + bt1 * e) - Hd(P0 - bt1 * e)) / (2 * e) * stretch; hfn = norm(hn2 - tt1 * g1[:, None] - bt1 * g2[:, None]); full = hb2.image(hfn); ltn = lb2.tangent(norm(full[lb2.k])); hr = lerp(.48 + .07 * noise(P0, 200., 157) - .1 * tipm, .22, nail)
    return hb2.image(hcol), lb2.image(ltn * .5 + .5), hb2.image(np.stack([.3 + .7 * hA, np.clip(hr, .1, 1), 0 * hr], 1)), hb2.image(hf_)
HC, HN, HO, HF = kept('shame_hand_%d' % QUICK, 'keep' in sys.argv, paint_hand); log('hands painted')

# ================================================================ teeth, eyes, out
def teeth():
    ms = []; w = []
    for lowr in (0, 1):
        n = 10
        for i in range(n):
            u = i - (n - 1) / 2; wd = [.0043, .0036, .0039, .0038, .0040][int(abs(u))] * (.80 if lowr else 1.); a = np.sign(u) * [.085, .255, .42, .59, .76][int(abs(u))] * (.80 if lowr else 1.) ; e = eyeball(1., 8, 6, 0, .9); v = e.V[:, [0, 2, 1]] * [1, -1 if not lowr else 1, 1]; v = np.sign(v) * np.abs(v) ** [.62, .72, .9]; L = .0058 if not lowr else .0050; v = v * [wd, L * (1.06 if abs(u) < 1 else .92 if abs(u) < 2 else 1.04 if abs(u) < 3 else .9), .0024]; f = e.F[:, ::-1] if lowr else e.F; f = np.where(f[:, :1] == f[:, 1:2], f[:, [1, 2, 3, 3]], f); c_ = np.array([np.sin(a) * .0250, .2215 if lowr else .2375, .1110 + np.cos(a) * .0245 - .0025 * lowr]); ms.append(Mesh(v @ rot([0, 1, 0], a * .9).T + c_, f, np.full((len(f), 4, 2), .5))); w += [lowr] * len(v)
    return join(ms), np.array(w, float)
tm, tw = teeth(); tj = lambda a: turn(tm.V, tw, [0, .262, .035], [1, 0, 0], a) + (tw * a)[:, None] * [0, -.004, -.002]
g = GLB(); mt = g.mat('skin', g.tex(encode(COL, True, 84, alpha=FLU), 'skin'), g.tex(encode(NRM, q=78), 'skin_n'), g.tex(encode(ORM, q=76, size=512), 'skin_orm'), doubleSided=True)
hood.V = hood.V; shapes_h = {k: grid(NPH, tt, k) for k in NAMES}; H_ = Mesh(np.concatenate([into(F_['V']), into(hood.V)]), np.concatenate([lowm.F, cF + len(lowm.V)]), np.concatenate([lowm.uv, cU]))
tot = g.mesh('shame', H_, mt, shapes={k: np.concatenate([into(F_['S' + k]), into(shapes_h[k])]) for k in NAMES}, N={'': np.concatenate([norm(F_['N']), hN['']]), **{k: np.concatenate([norm(F_['N' + k]), hN[k]]) for k in NAMES}})
tot += g.mesh('teeth', Mesh(into(tm.V), tm.F, tm.uv), g.mat('teeth', factor=[.62, .54, .42, 1], rough=.22), shapes={k: into(tj(dict(open=.32, blink=0, snarl=.20, hurt=.11, soft=0)[k])) for k in NAMES})
ec, ea = eye_texture(256, [.075, .035, .014], [.30, .15, .05], [.74, .66, .61], pupil=.36, veins=.9, seed=8); em = g.mat('eye', g.tex(encode(ec, True, 90, alpha=ea[..., None]), 'eye'), rough=.05); E_ = eyeball(ER * SC * .985, 24, 14, .075, .52)
for s_, n_ in ((1, 'eye_L'), (-1, 'eye_R')): tot += g.mesh(n_, E_, em, pos=into(EC * [s_, 1, 1]))
cv = arm_curve(np.array([.93])); rootl = np.array([0, cv[0][0], cv[1][0]]) * SC; log('root', rootl)
tot += 8 * g.mesh('hand', Mesh(lh.V * SC, lh.F, lh.uv), g.mat('hand', g.tex(encode(HC, True, 82, alpha=HF), 'hand'), g.tex(encode(HN, q=76, size=768 if not QUICK else None), 'hand_n'), g.tex(encode(HO, q=72, size=512), 'hand_orm')), shapes={k: La['V' + k] * SC for k in ('curl', 'spread')}, N={'': norm(La['N']), 'curl': norm(La['Ncurl']), 'spread': norm(La['Nspread'])}, extra=dict(root=rootl.round(4).tolist()))
g.save(os.path.join(OUT, 'shame.glb')); log('triangles drawn', tot)
