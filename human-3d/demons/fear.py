"""Fear: a pale, wide-eyed thing, far too many eyes, a frill that stands up like a startled lizard's.
HUMAN_CACHE=<folder with hbm/> python demons/fear.py [quick] [clay]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from veil_common import *
QUICK = 'quick' in sys.argv; TX = 512 if QUICK else 1024
SC = 1.42; Y0 = .296                                  # model units (a human head) to game metres, and the height that becomes the origin
NAMES = ['open', 'blink', 'snarl', 'hurt', 'soft']
m = base('GEO-head_animation_realistic', 1)
V = m.V; low = in_sets(m, [24]) | (in_sets(m, [7]) & (V[:, 1] < .2285) & (V[:, 2] > .02)) ; W = neighbours(m); lowf = low & ~in_sets(m, [33, 11])
hold = (V[:, 1] > .30) | (V[:, 2] < -.02); jaw = spread(W, lowf.astype(float), 34, None); jaw = np.where(V[:, 1] < .17, 1., jaw) * sm(-.03, .045, V[:, 2] + .3 * np.maximum(.2 - V[:, 1], 0))
upl = np.clip(gauss(V, [0, .2375, .148], [.030, .008, .02]) * 1.3, 0, 1) * ~lowf; lol = np.clip(gauss(V, [0, .2235, .145], [.030, .009, .02]) * 1.3, 0, 1) * lowf
Jaw = lambda P, a: turn(P, jaw, [0, .262, .035], [1, 0, 0], a) + (jaw * a)[:, None] * [0, -.004, -.002]

# ---- the long skull, starved cheeks, nose worn to a ridge
def shape(P):
    x, y, z = P.T.copy(); up = sm(.315, .46, y); y2 = y + up * .060 + .10 * np.maximum(y - .40, 0); k = 1 + .30 * sm(.31, .42, y) - .12 * sm(.27, .18, y); ear = sm(.066, .080, np.abs(x)) * sm(.24, .26, y) * sm(.33, .31, y); k = k * (1 - ear) + ear * .96; x2 = x * k; z2 = z - .012 * sm(.36, .50, y2) + (z - .02) * .10 * up; P = np.stack([x2, y2, z2], 1)
    P += ear[:, None] * np.c_[0 * x, .10 * (y - .27), -.012 + 0 * x]
    P += brush(P, [.052, .246, .095], [.016, .030, .035], [-.0135, 0, -.003]) + brush(P, [.066, .335, .085], [.012, .022, .03], [-.007, 0, 0]) + brush(P, [.060, .280, .098], [.018, .010, .03], [.005, 0, .005])
    P += brush(P, [0, .274, .162], [.012, .014, .02], [0, .002, -.011], 0) + brush(P, [.014, .270, .148], [.008, .009, .014], [-.0055, .002, -.004]) + brush(P, [0, .300, .150], [.008, .020, .02], [0, 0, -.003], 0)
    P += brush(P, [0, .195, .135], [.018, .014, .03], [0, -.003, .004], 0) + brush(P, [.028, .190, .115], [.02, .02, .03], [-.006, 0, 0]) + brush(P, [.020, .352, .135], [.014, .012, .03], [0, .009, .006]) + brush(P, [.056, .345, .11], [.014, .010, .03], [0, -.004, .002]); return P
B = shape(V); corner = lambda x, y, z=0: brush(V, [.027, .231, .131], [.012, .012, .015], [x, y, z])
B += corner(.0035, -.0085); R = Jaw(B, .20) + upl[:, None] * [0, .0030, -.001] + lol[:, None] * [0, -.0010, -.001]
D = {}
jawS = np.clip(spread(W, jaw, 40) * 1.12, 0, 1)           # wide open, the pull reaches far into the cheeks
def cup(P, w, a): u = np.minimum(np.abs(P[:, 0]) / .034, 1.25) ** 2; return (w * a * sm(.05, .11, P[:, 2]))[:, None] * np.stack([-P[:, 0] * .09, .0135 * u, -.004 * u], 1)       # the jaw is an arch, not a drawer
JawS = lambda P, a: turn(P, jawS, [0, .262, .035], [1, 0, 0], a) + (jawS * a)[:, None] * [0, -.004, -.002]
D['open'] = JawS(R, .36) + cup(R, jawS, 1.) + corner(-.0045, -.0015) + upl[:, None] * [0, .005, 0] - R
D['blink'] = R * 0
D['snarl'] = JawS(R, .28) + cup(R, jawS, .75) + corner(.005, -.0005) + upl[:, None] * [0, .0085, .002] + lol[:, None] * [0, -.0065, 0] + brush(V, [.020, .262, .140], [.012, .016, .02], [.003, .006, .003]) + brush(V, [.028, .335, .125], [.02, .014, .03], [-.004, -.007, .006]) - R
D['hurt'] = Jaw(R, .10) + corner(.004, -.006) + brush(V, [.018, .340, .13], [.014, .014, .03], [-.002, .009, .002]) + brush(V, [.05, .335, .11], [.016, .014, .03], [0, -.006, 0]) + upl[:, None] * [0, .002, 0] - R
D['soft'] = Jaw(R, -.186) + corner(.0030, .0150, -.002) + brush(V, [.020, .350, .135], [.017, .014, .03], [.001, -.0080, -.0045]) + brush(V, [.056, .345, .11], [.016, .012, .03], [0, .0030, 0]) + brush(V, [.045, .272, .122], [.020, .017, .03], [.0040, .0070, .0060]) + brush(V, [.05, .250, .105], [.018, .020, .03], [.0050, .002, .003]) - upl[:, None] * [0, .0012, 0] + lol[:, None] * [0, .0004, 0] - R
keep = ~np.isin(m.fs, [36, 5, 6]); rm = Mesh(R, m.F[keep]); dn, ds = subdiv(rm, 2, [R + D[k] for k in NAMES]); used = np.unique(dn.F); mp = np.zeros(len(dn.V), int); mp[used] = np.arange(len(used)); ds = {k: (ds[i] - dn.V)[used] for i, k in enumerate(NAMES)}; dn = Mesh(dn.V[used], mp[dn.F]); log('skin', len(dn.V))
msd = mesh_sdf(dn, 6)

# ---- eyes: centre, radius, facing. two that were always there and the ones fear grew
def frame3(f, roll=0): f = norm(np.asarray(f, float)); r = norm(np.cross([0, 1, 0], f)); u = np.cross(f, r); c, s = np.cos(roll), np.sin(roll); return np.stack([r * c + u * s, u * c - r * s, f], 1)
EY = [dict(c=np.array([s * .0365, .3110, .1070]), r=.0226, M=frame3([s * .20, .0, 1], -s * .20), up=.88, lo=.70, A=1.20, st=None) for s in (1, -1)]
CEN = np.array([0, .375, .018]); rr = np.random.RandomState(4)
for az, el, r in [(2, 3, .0165), (33, 9, .0112), (-31, 11, .0135), (8, 27, .0125), (34, 28, .0150), (-20, 27, .0120), (57, 24, .0140), (-53, 26, .0155), (-62, 2, .0085), (17, 41, .0150), (-11, 45, .0165), (-42, 45, .0145), (45, 50, .0125), (75, 22, .0110), (-80, 26, .0150), (-46, -37, .0088), (47, -44, .0070), (-3, 66, .0120)]:
    a, e = np.radians([az, el]); d = np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)]); t = np.linspace(.02, .25, 400); p = CEN + t[:, None] * d; s = msd(p); i = np.nonzero(s < 0)[0].max(); q = p[i]; h = 1e-3; g = norm(np.array([msd((q + h * np.eye(3)[j])[None])[0] - msd((q - h * np.eye(3)[j])[None])[0] for j in range(3)])); f = norm(g + np.array([0, -.08, .40])); EY.append(dict(c=q + g * r * .06, r=r, M=frame3(f, rr.uniform(-.4, .4)), up=rr.uniform(.66, .86), lo=rr.uniform(.52, .68), A=rr.uniform(1.0, 1.18), st=None))
# five of them have climbed up on stalks to see further
for tip, foot, r, f in [([.030, .572, .040], [.026, .470, .020], .0155, [.25, .05, 1]), ([-.050, .590, .018], [-.036, .465, .000], .0135, [-.7, .1, .8]), ([.082, .545, -.010], [.055, .450, -.010], .0125, [1, .05, .5]), ([-.094, .535, -.012], [-.062, .440, -.015], .0110, [-1, 0, .7]), ([-.008, .552, -.050], [-.004, .470, -.050], .0115, [.1, .25, 1])]:
    t = np.linspace(0, 1, 7)[:, None]; tip, foot = np.array(tip), np.array(foot); side = norm(np.cross(tip - foot, [0, 0, 1])); EY.append(dict(c=tip, r=r, M=frame3(f, rr.uniform(-.3, .3)), up=.80, lo=.66, A=1.12, st=foot + (tip - foot) * t + side * np.sin(t * 3.1 * 1.6) * .008 * (1 - t)))
NE = len(EY); log('eyes', NE, 'closest pair', min(np.linalg.norm(a['c'] - b['c']) / (a['r'] + b['r']) for i, a in enumerate(EY) for b in EY[:i]))
def margin(E): h = lambda a: np.sqrt(np.clip(1 - (a / E['A']) ** 2, 0, 1)); return lambda a: (E['up'] * h(a) + .02, -E['lo'] * h(a) - .02 * h(a) + .012)
def ang(E, P): q = (P - E['c']) @ E['M']; return q, np.linalg.norm(q, axis=1), np.arctan2(q[:, 0], q[:, 2]), np.arctan2(q[:, 1], np.hypot(q[:, 0], q[:, 2]))
# ---- hanging nerves under the skull
ST = []
for i, (x, z, L, r) in enumerate([(-.030, .030, .120, .0070), (-.012, .052, .070, .0055), (.010, .040, .165, .0085), (.030, .044, .085, .0062), (.041, .012, .115, .0070), (-.044, .000, .120, .0070), (.018, .004, .200, .0095), (-.014, .006, .180, .0088), (.002, -.030, .115, .0075), (-.030, -.034, .085, .0060), (.030, -.030, .095, .0060)]):
    t = np.linspace(0, 1, 9); w = rr.uniform(0, 6, 4); ST.append((np.stack([x * (1 - .35 * t) + .010 * np.sin(t * 6 + w[0]) * t, .195 - t * L - .012, z * (1 - .2 * t) + .010 * np.sin(t * 5 + w[1]) * t], 1), r * (1 - .72 * t) * (1 + .22 * np.sin(t * 16 + w[2]))))
def teeth():
    """little pegs that chatter: one row held by the skull, one by the jaw"""
    ms = []; w = []
    for lowr in (0, 1):
        n = 12
        for i in range(n):
            a = (i - (n - 1) / 2) * (.150 if lowr else .165) + .02 * np.sin(i * 5); L = (.0052 if lowr else .0060) * (1 + .22 * np.sin(i * 7.3 + lowr)); c = np.array([np.sin(a) * .0265, .2205 + .0006 * np.cos(i * 3) if lowr else .2370 + .0007 * np.sin(i * 2.2), .1085 + np.cos(a) * .0270 - .0030 * lowr]); e = eyeball(1., 7, 6, 0, .9); v = e.V[:, [0, 2, 1]] * [.0022 - .0003 * lowr, -1 if not lowr else 1, .0019]; v[:, 1] = np.sign(v[:, 1]) * np.abs(v[:, 1]) ** .8 * L; f = e.F[:, ::-1] if lowr else e.F; f = np.where(f[:, :1] == f[:, 1:2], f[:, [1, 2, 3, 3]], f)
            ry = rot([0, 1, 0], a + .1 * np.sin(i * 4)); m_ = Mesh(v @ ry.T + c, f, np.full((len(f), 4, 2), .5)); m_.V[:, [0, 2]] += 0; ms.append(m_); w += [lowr] * len(v)
    return join(ms), np.array(w, float)
def fear_sdf(P):
    d = msd(P); d = np.where(P[:, 1] < .150, np.maximum(d, .150 - P[:, 1]), d); n = smax(d, .172 - P[:, 1] - .10 * (P[:, 2] - .03), .03); d = n
    neck = sd_ell(P, [0, .205, .012], [.052, .045, .055]); d = smin(d, neck, .03)
    for p, r in ST:
        k = (P[:, 1] < .23) & (np.hypot(P[:, 0], P[:, 2]) < .12)
        if k.any(): d[k] = smin(d[k], sd_chain(P[k], p, r, .004), .016)
    for E in EY:
        q = P - E['c']
        if E['st'] is not None:
            a, b_ = E['st'].min(0) - .03, E['st'].max(0) + .03; k = ((P > a) & (P < b_)).all(1)
            if k.any(): d[k] = smin(d[k], sd_chain(P[k], E['st'], E['r'] * np.array([.95, .62, .50, .46, .46, .52, .62]) * (1 + .05 * np.sin(np.arange(7) * 2.)), .004), .020)
        near = (q * q).sum(1) < (E['r'] * 3) ** 2
        if not near.any(): continue
        q, l, az, el = ang(E, P[near]); r = E['r']; mu, ml = margin(E)(az); e = d[near]; fold = 1 + .035 * np.exp(-((el - mu - .20) / .13) ** 2) - .045 * np.exp(-((el - mu - .46) / .10) ** 2) + .03 * np.exp(-((ml - el - .16) / .12) ** 2) - .035 * np.exp(-((ml - el - .38) / .10) ** 2)
        e = smin(e, l - r * 1.19 * np.where(q[:, 2] > 0, fold, 1), r * .55); slot = np.where(q[:, 2] > -r * .2, np.maximum(np.maximum(el - mu, ml - el), np.maximum(np.abs(az) - E['A'], l / r - 2.6)) * r, r); e = smax(e, -np.maximum(slot, r * .5 - l), r * .10); d[near] = np.maximum(e, r * 1.025 - l)
    return d
fd = Field.kept(os.path.join(CACHE, 'veil_fear_%d.npz' % QUICK), 'reuse' in sys.argv, fear_sdf, [-.135, -.020, -.125], [.135, .630, .175], .0021 if QUICK else .0014, coarse=5 if QUICK else 6); hi = largest(fd.mesh()); hi.V = fd.snap(hi.V, 1)
gone = np.zeros(len(hi.V), bool)                       # nobody sees the back of an eye socket
for E in EY: q, l, az, el = ang(E, hi.V); gone |= (l < E['r'] * 1.05) & (q[:, 2] < E['r'] * .30)
fk = ~gone[hi.F].any(1); used = np.unique(hi.F[fk]); mp = np.zeros(len(hi.V), int); mp[used] = np.arange(len(used)); hi = Mesh(hi.V[used], mp[hi.F[fk]])
imp = np.full(len(hi.V), .30)
for i, E in enumerate(EY): q, l, az, el = ang(E, hi.V); mu, ml = margin(E)(az); rim = np.exp(-(np.minimum(np.abs(el - mu), np.abs(el - ml)) / .22) ** 2) * (q[:, 2] > 0) * (l < E['r'] * 1.35); imp = np.maximum(imp, (.94 if i < 2 else .88) * rim); imp = np.maximum(imp, .55 * (l < E['r'] * 1.4))
imp = np.maximum(imp, gauss(hi.V, [0, .222, .135], [.032, .025, .03]) * .85)
lo = decimate(hi, 17800, imp)
# islands: face, back of the skull, each lid's lining, mouth, front and back of every stalk and nerve
C_ = lo.V[lo.F[:, :3]]; cen = C_.mean(1); fn = norm(np.cross(C_[:, 1] - C_[:, 0], C_[:, 2] - C_[:, 0])); lab = np.where(cen[:, 2] > .012, 0, 1)
for i, (p, r) in enumerate(ST): d = np.linalg.norm(cen[:, None] - p[None], axis=2).min(1); k = (cen[:, 1] < .172) & (d < .022); lab[k] = 100 + i * 2 + (fn[k, 2] > 0)
low_ = cen[:, 1] < .172
if low_.any(): d = np.stack([sd_chain(cen[low_], p, r) for p, r in ST], 1); lab[low_] = 100 + d.argmin(1) * 2 + (fn[low_, 2] > 0)
mth = (sd_ell(cen, [0, .226, .098], [.036, .032, .036]) < 0) & (fn[:, 2] < .75) & (cen[:, 2] < .138); lab[mth] = 2
for i, E in enumerate(EY):
    q, l, az, el = ang(E, cen)
    if E['st'] is not None: k = (sd_chain(cen, E['st'], E['r'] * np.linspace(1., .6, 7)[::1] * 1.3) < .004) & (cen[:, 1] > E['st'][0][1] + .012); k |= l < E['r'] * 1.3; fr_ = ((cen - E['c']) @ E['M'])[:, 2] > -E['r'] * .1; lab[k] = 200 + i * 2 + fr_[k]; k = k & ~fr_ & (l < E['r'] * 1.27); lab[k] = 400 + i
    inn = (l < E['r'] * 1.12) & (((cen - E['c']) * fn).sum(1) < 0); lab[inn] = 300 + i
lo = unwrap_labels(lo, lab, weight=lambda l: 1.35 if l == 0 else .62 if l == 1 else .8 if l == 2 else .75 if l < 200 else 1.1 if l < 300 else .8); log('light', len(lo.F))

# ---- expressions carried from the anatomical head to the new skin
N = lo.normals(); tree = cKDTree(np.c_[dn.V, dn.normals() * .010]); di, ii = tree.query(np.c_[lo.V, N * .010], k=8); w = 1 / (di ** 2 + 1e-7); w /= w.sum(1, keepdims=True);
eid = -np.ones(len(lo.V)); eb = np.full(len(lo.V), 9.)
for i, E in enumerate(EY): l = np.linalg.norm(lo.V - E['c'], axis=1) / E['r']; k = (l < (1.62 if i < 2 else 2.05)) & (l < eb); eid[k] = i; eb[k] = l[k]
sw = np.zeros(len(lo.V))
for i, E in enumerate(EY):
    if E['st'] is not None: k = (sd_chain(lo.V, E['st'], E['r'] * np.linspace(1., .6, 7) * 1.3) < .004) | (np.linalg.norm(lo.V - E['c'], axis=1) < E['r'] * 1.45); a, z_ = E['st'][0], E['st'][-1]; ln = np.linalg.norm(z_ - a); sw[k] = np.clip(((lo.V[k] - a) @ (z_ - a)) / ln / (ln - E['r'] * 1.35), 0, 1); eid[k] = i
inner = np.zeros(len(lo.V), bool)
for i, E in enumerate(EY): q = lo.V - E['c']; inner |= (eid == i) & (np.linalg.norm(q, axis=1) < E['r'] * 1.12) & ((q * N).sum(1) < 0)
jawc = np.array([0, .262, .035])
def close(P, amount):
    """amount: function of the eye number -> (upper, lower)"""
    r = P.copy()
    for i, E in enumerate(EY):
        k = eid == i; u, l = amount(i); q = (lo.V[k] - E['c']) @ E['M']; e2 = lids(q, np.zeros(3), E['r'], margin(E), u, l, span=(.85, .7), reach=(1.12, 1.5))
        r[k] = P[k] + (e2 - q) @ E['M'].T
    return r
def skull(P): h = 1.2e-3; s_ = msd(P.copy()); g_ = np.stack([msd(P + h * np.eye(3)[j]) - msd(P - h * np.eye(3)[j]) for j in range(3)], 1); return s_, norm(g_)
FLAT, DEEP = .42, .22                                  # asleep, the ball is a low dome: this flat, its centre this far under the skin (in radii); play/demons/fear.js does the same
def dome(rho): return np.maximum(FLAT * np.sqrt(1 - np.minimum(rho, 1) ** 2) - DEEP, 0)
def asleep(P):
    """the extra eyes at rest: the socket lies flat in the skin and the shut eye is a low mound in it"""
    r = P.copy()
    for i, E in enumerate(EY[2:], 2):
        R_ = E['r']; M_ = E['M']; F0 = (E['c'] if E['st'] is None else E['st'][0]).copy()
        for _ in range(8): s_, g_ = skull(F0[None]); F0 = F0 - g_[0] * s_[0]
        g0 = g_[0]; x_ = M_[:, 0] * .35 + np.array([1., 0, 0]); x_ = norm(x_ - g0 * (x_ @ g0)); y_ = np.cross(g0, x_); E['F0'], E['g0'], E['x1'] = F0, g0, x_; k = eid == i
        if E['st'] is not None: near_ = (eid < 0) & (np.linalg.norm(lo.V - F0, axis=1) < R_ * 3.6); s2, g2 = skull(lo.V[near_]); r[near_] = P[near_] - g2 * np.maximum(s2, 0)[:, None]
        q = (lo.V[k] - E['c']) @ M_; l = np.linalg.norm(q, axis=1) / R_; q = lids(q, np.zeros(3), R_, margin(E), .46, .18, span=(.85, .7), reach=(1.12, 1.5)); ball = (l < 1.42) & (q[:, 2] > -.25 * R_) if E['st'] is not None else np.ones(len(q), bool); T = F0 + np.outer(q[:, 0], x_) + np.outer(q[:, 1], y_); rho = np.hypot(q[:, 0], q[:, 1]) / R_; h = dome(rho) * R_ + R_ * np.where(inner[k], -.06, .035 * sm(1.30, .95, rho))
        if E['st'] is not None:
            ax = norm(E['st'][-1] - E['st'][0]); d_ = lo.V[k] - E['st'][0]; d_ = d_ - np.outer(d_ @ ax, ax); sq = lerp(1., .45, sm(0, .25, sw[k]))[:, None]; T = np.where(ball[:, None], T, F0 + (np.outer(d_ @ x_, x_) + np.outer(d_ @ y_, y_)) * sq); h = np.where(ball, h, -.0009 - .012 * sm(.22, .5, sw[k]))
        s_, g_ = skull(T); T = T - g_ * (s_ - h)[:, None]; w = (sm(2.05, 1.30, l) if E['st'] is None else np.ones(len(l)))[:, None]; r[k] = P[k] + (T - lo.V[k]) * w
    return r
LID = dict(open=lambda i: (-.10, -.12), blink=lambda i: (.42, .35), snarl=lambda i: (.10, .34) if i < 2 else (-.05, .20), hurt=lambda i: (.36, .30) if i % 5 in (1, 2, 4) else (.10, .20), soft=lambda i: (.42, .46) if i < 2 else (0, 0))
shp = {}
for k in NAMES:
    d = (ds[k][ii] * w[..., None]).sum(1); a = dict(open=.36, blink=0, snarl=.28, hurt=.10, soft=-.186)[k]; below = (sm(.205, .165, lo.V[:, 1]) * sm(.125, .035, lo.V[:, 2]))[:, None]; d = d * (1 - below)
    if k == 'soft': d = d + below * [0, -.012, 0] - below * np.c_[lo.V[:, 0], 0 * lo.V[:, 0], lo.V[:, 2]] * .18
    if k in ('snarl', 'hurt'): d = d + below * np.c_[lo.V[:, 0], 0 * lo.V[:, 0], lo.V[:, 2] - .01] * (.55 if k == 'snarl' else -.2) * sm(.19, .05, lo.V[:, 1])[:, None]
    shp[k] = close(lo.V + d, LID[k])
    if k == 'soft': shp[k] = asleep(shp[k])
into = lambda P: (P - [0, Y0, .03]) * SC
tm, tw = teeth(); tj = lambda a: turn(tm.V, tw, jawc, [1, 0, 0], a) + (tw * a)[:, None] * [0, -.004, -.002]; tooth0 = tj(.20); toothS = {k: tj(.20 + dict(open=.36, blink=0, snarl=.28, hurt=.10, soft=-.186)[k]) + cup(tm.V, tw, dict(open=1., snarl=.75).get(k, 0)) - (tw * dict(open=.0045, snarl=.003).get(k, 0))[:, None] * [0, 1, .4] for k in NAMES}

# ================================================================ the frill: two fans of skin on bony rays, half folded, thrown open when it is frightened
AT = np.array([[.062, .462, -.030], [.080, .405, -.036], [.079, .345, -.038], [.064, .285, -.036], [.048, .228, -.024], [.030, .186, -.004]]); NR = 8; NS = (NR - 1) * 6 + 1; NTT = 9
def fan(back, size=1., droop=.0, sag=.016, ph=0.):
    s = np.linspace(0, 1, NS); k = s * (NR - 1); fr = np.abs(k - np.round(k)) * 2; near = np.round(k); A = np.stack([np.interp(s, np.linspace(0, 1, 6), AT[:, i]) for i in range(3)], 1); s0_, g0_ = skull(A); A = A - g0_ * (s0_ + .010)[:, None]; an = np.interp(s, [0, .5, 1], [1.02, .12, -.98]) + .05 * np.sin(near * 2.7); u = np.stack([np.cos(an), np.sin(an), 0 * an], 1); L = (.134 + .040 * np.sin(np.pi * s) + .014 * np.cos(near * 3.1)) * size; t = np.linspace(0, 1, NTT) ** .9; dirn = norm(u + np.array([0, 0, 1.]) * back); nn = norm(np.cross(dirn, [0, 1, 0]) + 1e-6)
    web = 1 - .30 * np.sin(np.pi / 2 * fr) ** 1.2; T = t[None, :, None]; P = A[:, None] + dirn[:, None] * (L * lerp(1, web, 1.))[:, None, None] * T * np.where(t > .5, 1, 1)[None, :, None]; fold = (sag * np.sin(np.pi / 2 * fr))[:, None] * np.sin(np.pi * .5 * t)[None]; P = P + np.array([0, 0, -1.])[None, None] * fold[..., None] + np.array([0, 0, 1.]) * (.030 * T ** 2) * (1 if back > -.5 else .5) + np.array([0, -1., 0]) * droop * T ** 2; P[..., 0] += .003 * np.sin(near * 5 + ph)[:, None] * t; return P.reshape(-1, 3)
q = np.arange(NS - 1)[:, None] * NTT + np.arange(NTT - 1)[None]; q = q.ravel(); ff = np.stack([q, q + NTT, q + NTT + 1, q + 1], 1); uvv = np.stack(np.meshgrid(np.linspace(0, 1, NS), np.linspace(0, 1, NTT), indexing='ij'), -1).reshape(-1, 2); FR = {'': fan(-.95, .92), 'open': fan(-.75, .95), 'blink': fan(-.95, .92), 'snarl': fan(.10, 1.16, 0, .010), 'hurt': fan(-1.5, .85, .02, .022), 'soft': fan(-3.2, .74, .045, .020)}
two = lambda P: np.concatenate([P, P * [-1, 1, 1]]); frill = Mesh(two(FR['']), np.concatenate([ff, ff[:, ::-1] + NS * NTT]), np.concatenate([uvv[ff], uvv[ff[:, ::-1]]])); fshape = {k: two(FR[k]) for k in NAMES}
if 'clay' in sys.argv:
    g = GLB(); c = Mesh(into(lo.V), lo.F, lo.uv); g.mesh('fear', c, g.mat('c', factor=[.62, .55, .5, 1], rough=.5), shapes={k: into(v) for k, v in shp.items()})
    g.mesh('teeth', Mesh(into(tooth0), tm.F, tm.uv), g.mat('t', factor=[.7, .6, .5, 1]), shapes={k: into(v) for k, v in toothS.items()}); g.mesh('frill', Mesh(into(frill.V), frill.F, frill.uv), g.mat('f', factor=[.6, .4, .35, 1], doubleSided=True), shapes={k: into(v) for k, v in fshape.items()})
    for i, E in enumerate(EY): e = eyeball(E['r'] * SC, 16, 10, .08, .5); e.V = e.V @ E['M'].T; g.mesh('eye%d' % i, e, g.mat('e', factor=[.05, .05, .05, 1], rough=.1), pos=into(E['c']))
    g.save(os.path.join(CACHE, 'w_demons/0/out/clay.glb')); sys.exit()

# ================================================================ skin
def paint():
    b = Bake(lo, TX, N=N); p = b.P; Ps = fd.snap(p, 3); far = np.linalg.norm(Ps - p, axis=1) > .004; Ps[far] = p[far]; nf = fd.grad(Ps); nf = np.where((nf * b.N).sum(1, keepdims=True) < .2, b.N, nf); ao = fd.ao(Ps, nf, (.003, .007, .015, .03, .05), 1.05)
    el_ = np.full(len(p), 9.); eu = np.full(len(p), 9.); ew = np.zeros(len(p))
    for i, E in enumerate(EY):
        k = ((p - E['c']) ** 2).sum(1) < (E['r'] * 3.2) ** 2; q_, l, az, el = ang(E, p[k]); mu, ml = margin(E)(az); l = l / E['r']; s_ = np.minimum(np.abs(el - mu), np.abs(ml - el)); s_ = np.where(q_[:, 2] > 0, s_, 2.); j = l < el_[k]; ix = np.nonzero(k)[0][j]; el_[ix] = l[j]; eu[ix] = s_[j]
    nerve = sm(.176, .150, p[:, 1]); tipn = sm(.15, .02, p[:, 1]); stalk = np.zeros(len(p))
    for E in EY:
        if E['st'] is not None: stalk = np.maximum(stalk, sm(.012, -.002, sd_chain(p, E['st'][1:], np.full(6, E['r'] * .5))))
    inmouth = sm(.005, -.003, sd_ell(p, [0, .222, .078], [.037, .040, .062])) * np.maximum(sm(.85, .55, nf[:, 2]), sm(.132, .120, p[:, 2])); inmouth = np.maximum(inmouth, sm(.004, -.002, sd_ell(p, [0, .221, .098], [.042, .044, .056])) * sm(.0, .25, (nf * norm(np.array([0, .222, .085]) - p)).sum(1)) * sm(.150, .143, p[:, 2])); lipz = np.clip(gauss(p, [0, .2375, .150], [.034, .0075, .022]) + gauss(p, [0, .206, .144], [.032, .0085, .022]), 0, 1) * (1 - inmouth); ear = sm(.080, .090, np.abs(p[:, 0])) * sm(.24, .26, p[:, 1]) * sm(.345, .33, p[:, 1])
    wp = p + np.stack([noise(p, 38., i) for i in (71, 72, 73)], 1) * .010
    v1 = np.abs(noise(wp, 24., 74)); v2 = np.abs(noise(wp, 52., 75)); vm = sm(.25, .43, p[:, 1]) * .9 + .35 + .5 * np.exp(-((el_ - 1.6) / .5) ** 2); V1 = (1 - sm(.0, .085, v1)) * sm(-.35, .25, noise(p, 13., 76)) * vm; V2 = (1 - sm(0, .11, v2)) * sm(-.2, .3, noise(p, 20., 77)) * vm; capil = (1 - sm(0, .10, np.abs(noise(wp, 130., 78)))) * np.exp(-((el_ - 1.15) / .28) ** 2)
    c = np.broadcast_to(np.array([.70, .615, .555]), (len(p), 3)) * (1 + .10 * fbm(p, 26., 4, 80))[:, None]; c = mixc(c, [.47, .50, .53], .55 * sm(-.1, .6, fbm(p, 11., 3, 81))); c = mixc(c, [.72, .50, .38], .35 * sm(.0, .7, fbm(p, 17., 3, 82)))
    c = mixc(c, [.24, .27, .38], np.clip(V1, 0, 1) * .62); c = mixc(c, [.40, .20, .27], np.clip(V2, 0, 1) * .42)
    c = mixc(c, [.44, .20, .19], np.clip(np.exp(-((el_ - 1.05) / .22) ** 2) * .55 + capil * .5, 0, 1)); c = mixc(c, [.36, .22, .27], np.exp(-((el_ - 1.62) / .20) ** 2) * .5); c = mixc(c, [.40, .10, .10], np.exp(-(eu / .075) ** 2) * (el_ < 1.4) * .70)
    c = mixc(c, [.60, .24, .20], np.clip(gauss(p, [0, .268, .158], [.016, .014, .016]) * .55 + ear * .6, 0, 1)); c = mixc(c, [.33, .125, .135], lipz * .85); c = mixc(c, [.20, .022, .024], inmouth); c = mixc(c, [.45, .14, .13], nerve * (.45 + .45 * tipn)); c = mixc(c, [.60, .34, .29], stalk * .45 * (1 - np.exp(-((el_ - 1.) / .5) ** 2)))
    c = mixc(c, c * [.50, .30, .28], np.clip((1 - ao) * 1.25, 0, 1) * .85); spots = sm(.30, .22, cells(p, .0115, 9)[0][:, 0] + .25 * noise(p, 200., 83)) * sm(.1, .5, noise(p, 16., 84)); c = mixc(c, [.42, .25, .17], spots * .45 * (1 - inmouth))
    def Hf(Q):
        e_ = np.full(len(Q), 9.)
        for E in EY: e_ = np.minimum(e_, np.linalg.norm(Q - E['c'], axis=1) / E['r'])
        wq = Q + np.stack([noise(Q, 38., i) for i in (71, 72, 73)], 1) * .010; ring = np.cos((e_ + .05 * noise(Q, 60., 85)) * 46) * np.exp(-((e_ - 1.52) / .26) ** 2) * (e_ > 1.2)
        fh = sm(.325, .345, Q[:, 1]) * sm(.47, .40, Q[:, 1]) * sm(1.35, 1.8, e_) * (Q[:, 2] > .02); fw = -(1 - np.abs(np.sin((Q[:, 1] + .006 * noise(Q, 24., 86) + .10 * Q[:, 0] ** 2 / .05) * 300))) ** 5 * fh
        cd = cells(Q, .0019, 12)[0]; pore = sm(.0, .35, cd[:, 1] - cd[:, 0]); lip_ = np.clip(gauss(Q, [0, .2375, .150], [.034, .0075, .022]) + gauss(Q, [0, .206, .144], [.032, .0085, .022]), 0, 1); ln = np.sin(np.arctan2(Q[:, 0], Q[:, 2] - .10) * 70 + 3 * noise(Q, 90., 87)); nv = sm(.176, .150, Q[:, 1])
        dc, di = cells(Q, .0092, 13); rd = .12 + .16 * np.modf(np.sin(di[:, 0] * 91.7) * 4375.5)[0] ** 2; dew = np.sqrt(np.clip(1 - (dc[:, 0] / rd) ** 2, 0, 1)) * (np.modf(np.abs(np.sin(di[:, 0] * 12.9) * 437.5))[0] < .42) * sm(.20, .24, Q[:, 1]) * (e_ > 1.45)
        return .00042 * ring * (1 - nv) + .0011 * fw + .00010 * pore + .00012 * fbm(Q, 330., 2, 88) + .00055 * noise(Q, 75., 89) + .0011 * (1 - sm(0, .10, np.abs(noise(wq, 24., 74)))) * sm(-.35, .25, noise(Q, 13., 76)) * sm(.25, .40, Q[:, 1]) + .00035 * lip_ * ln + .0010 * nv * noise(Q * [1, .16, 1], 260., 90) + dew * rd * .0092 * .42
    dc, di = cells(p, .0092, 13); rd = .12 + .16 * np.modf(np.sin(di[:, 0] * 91.7) * 4375.5)[0] ** 2; dew = (dc[:, 0] < rd) * (np.modf(np.abs(np.sin(di[:, 0] * 12.9) * 437.5))[0] < .42) * sm(.20, .24, p[:, 1]) * (el_ > 1.45)
    nh = b.bump(nf, Hf, Ps, .00035 if TX > 600 else .0007); tn = b.tangent(nh); wet = np.clip(np.exp(-((el_ - 1.0) / .18) ** 2) + inmouth + .6 * lipz + dew + .45 * nerve, 0, 1); rough = lerp(.46 + .10 * fbm(p, 60., 2, 91) + .06 * sm(.2, 0, V1), .13, wet)
    thin = np.clip(.15 + .35 * np.exp(-((el_ - 1.2) / .22) ** 2) + .8 * ear + .75 * nerve + .8 * stalk, 0, 1) * (1 - inmouth)
    return b.image(c), b.image(tn * .5 + .5), b.image(np.stack([.2 + .8 * ao, np.clip(rough, .06, 1), 0 * rough], 1)), b.image(thin)
COL, NRM, ORM, THIN = kept('fear_paint_%d' % QUICK, 'keep' in sys.argv, paint); log('skin painted')

# the frill's own sheet: s along the fan, t from root to rim
FS = 512; y_, x_ = np.mgrid[0:FS, 0:FS]; s_ = ((x_ + .5) / FS).ravel(); t_ = (1 - (y_ + .5) / FS).ravel(); k = s_ * (NR - 1); fr = np.abs(k - np.round(k)); Q = np.stack([s_ * .36, t_ * .16, 0 * s_], 1); ray = np.exp(-(fr / (.075 - .045 * t_)) ** 2)
qq = Q + np.stack([noise(Q, 40., 95), noise(Q, 40., 96), 0 * s_], 1) * .012; vv = (1 - sm(0, .10, np.abs(noise(qq * [1, .45, 1], 60., 97)))) * sm(.02, .2, fr); vv2 = (1 - sm(0, .12, np.abs(noise(qq, 130., 98)))) * .6; fc = np.broadcast_to(np.array([.52, .35, .34]), (FS * FS, 3)) * (1 + .15 * fbm(Q, 40., 3, 99))[:, None]; fc = mixc(fc, [.27, .06, .10], np.clip(vv * .75 + vv2 * .4, 0, 1)); fc = mixc(fc, [.70, .62, .54], ray * .85); fc = mixc(fc, [.11, .09, .17], sm(.55, 1., t_) * .85); fc = mixc(fc, [.66, .60, .52], sm(.35, .0, t_) * .7); bands = sm(.2, .6, noise(np.stack([s_ * 2, t_ * 9, 0 * s_], 1), 1., 100)); fc = mixc(fc, [.24, .17, .27], bands * .6 * (1 - ray))
hf = (ray * .0040 + vv * .0010 + vv2 * .0004 + .0010 * noise(Q * [3, .6, 1], 70., 101)).reshape(FS, FS); gy, gx = np.gradient(hf, .16 / FS, .36 / FS); fn_ = norm(np.stack([-gx, gy, np.ones_like(gx)], -1)); fc = fc * lerp(.42, 1., sm(.02, .16, t_))[:, None]; fth = (1 - .75 * ray) * sm(.05, .28, t_)

# ================================================================ out
g = GLB(); mt = g.mat('skin', g.tex(encode(COL, True, 78, alpha=THIN), 'skin'), g.tex(encode(NRM, q=60), 'skin_n'), g.tex(encode(ORM, q=76, size=512), 'skin_orm'))
ex = []; cover = np.zeros(len(lo.V)); v5 = lambda v, n=5: [round(float(x), n) for x in v]
for i, E in enumerate(EY):
    k = eid == i; l = np.linalg.norm(lo.V[k] - E['c'], axis=1) / E['r']; cover[k] = sm(2.0, 1.45, l) if i > 1 else sm(1.60, 1.25, l); e = dict(c=v5(into(E['c'])), r=round(E['r'] * SC, 5), x=v5(E['M'][:, 0], 4), f=v5(E['M'][:, 2], 4), lid=v5([E['up'], E['lo'], E['A']], 3), s=int(E['st'] is not None))
    if i > 1: e.update(c1=v5(into(E['F0'] - E['g0'] * E['r'] * DEEP)), x1=v5(E['x1'], 4), f1=v5(E['g0'], 4))
    ex.append(e)
code = np.round(np.stack([eid + 1, sw * 255, 0 * sw, cover * 255], 1)); T_ = g.mesh('fear', Mesh(into(lo.V), lo.F, lo.uv), mt, shapes={k: into(v) for k, v in shp.items()}, attrs=dict(_EYE=code), extra=dict(eyes=ex))
ec, ea = eye_texture(512, [.10, .17, .20], [.42, .52, .50], [.80, .77, .72], pupil=.34, veins=1.0, seed=5, limbal=.85); T_ += g.mesh('eye', eyeball(1., 20, 13, .09, .48), g.mat('eye', g.tex(encode(ec, True, 80, alpha=ea[..., None]), 'eye'), rough=.05)) * NE
T_ += g.mesh('teeth', Mesh(into(tooth0), tm.F, tm.uv), g.mat('teeth', factor=[.60, .50, .36, 1], rough=.25), shapes={k: into(v) for k, v in toothS.items()})
T_ += g.mesh('frill', Mesh(into(frill.V), frill.F, frill.uv), g.mat('frill', g.tex(encode(fc.reshape(FS, FS, 3), True, 80, alpha=fth.reshape(FS, FS, 1)), 'frill'), g.tex(encode(fn_ * .5 + .5, q=60), 'frill_n'), rough=.42, doubleSided=True), shapes={k: into(v) for k, v in fshape.items()})
g.save(os.path.join(OUT, 'fear.glb')); log('triangles', T_)
