"""Rage: a skull of cooled lava. Basalt columns for hackles, molten seams, a heavy underbite with two tusks."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import *
DRAFT = os.environ.get('DRAFT'); rng = np.random.default_rng(5)
J = Jaw(-.025, -.03, lambda x: -.30 - 12 * x * x, .25, .104, turn=.47, p=.55, s_=.75)
EY = [Eye((sx * .069, .04, .128), .034, yaw=sx * 16, pitch=4, roll=-sx * 16, up=.46, low=-.46, w=.76, lid=.0105, close=.35) for sx in (1, -1)]
REST = .8   # how far the jaw is shut at rest

def skull():
    V = Vol((-.29, -.34, -.27), (.29, .3, .3), .0036); e = V.ell; t = V.tube
    e((0, .07, -.045), (.158, .135, .165)); e((0, -.02, .0), (.15, .13, .14), k=.05); e((0, .055, .075), (.125, .065, .085), k=.04)
    e((0, -.05, .1), (.082, .07, .09), k=.05)                                   # muzzle
    e((0, -.135, .05), (.125, .075, .125), k=.04, op='add'); e((0, -.185, .135), (.066, .043, .052), k=.05)   # jaw, chin
    e((.045, -.192, .15), (.026, .024, .024), k=.03, sym=True)
    e((.125, -.085, .0), (.05, .095, .075), k=.04, R=rot(roll=-14), sym=True)      # masseter
    t([(.05, -.012, .15, .02), (.098, -.004, .125, .03), (.142, .012, .06, .028), (.16, .03, -.01, .016)], k=.03, sym=True)   # cheekbone
    t([(.0, .058, .172, .02), (.035, .072, .182, .03), (.085, .094, .155, .032), (.132, .1, .095, .026), (.155, .08, .03, .016)], k=.025, sym=True)   # brow shelf
    t([(.02, .098, .165, .012), (.034, .15, .125, .022), (.052, .18, .06, .022)], k=.035, sym=True)
    t([(0, .06, .165, .024), (0, .02, .19, .023), (0, -.006, .207, .022)], k=.025); e((0, -.014, .208), (.02, .018, .02), k=.02)   # nose
    e((.040, -.020, .196), (.026, .024, .028), k=.014, R=rot(yaw=20, roll=20), sym=True)
    e((.029, -.024, .226), (.0155, .0115, .030), k=.007, R=rot(yaw=22, pitch=8, roll=28), op='sub', sym=True)
    t([(.046, -.012, .183, .010), (.074, -.04, .168, .015), (.1, -.085, .135, .015), (.108, -.13, .1, .010)], k=.022, sym=True)  # fold from nose to jaw
    e((.069, .036, .178), (.04, .024, .026), k=.03, op='sub', sym=True)
    for E in EY: E.carve(V, k=.014); E.rim(V, .0056, k=.004)
    V.do(J.slot(.10), (0, -.13, .1), (.135, .17, .22), k=.012, op='sub'); e((0, -.115, .06), (.078, .072, .095), k=.015, op='sub')
    lips(V, J, r=.0135, k=.014, out=.003, low=1.15)
    for x, y, z, r, l in [(.05, -.2, .02, .03, .09), (-.06, -.2, -.03, .034, .11), (.0, -.19, -.07, .04, .13), (.1, -.13, -.07, .03, .10), (-.11, -.12, -.06, .028, .08), (.03, -.2, .08, .02, .05), (-.02, -.2, .06, .024, .075), (.05, -.16, -.11, .03, .09), (-.05, -.15, -.13, .03, .08)]:
        t([(x, y + .03, z, r * 1.3), (x * 1.02, y - l * .4, z - .004, r * .62), (x * .98, y - l, z - .012, r * .12)], k=.02, n=8)          # torn-out roots
    return V

def columns():
    """Basalt columns growing out of the skull, taller toward the middle and back."""
    out = []; ga = np.pi * (3 - 5 ** .5)
    for i in range(400):
        y = 1 - 2 * (i + .5) / 400; r = np.sqrt(1 - y * y); a = i * ga; d = np.array([np.cos(a) * r, y, np.sin(a) * r])
        if d[1] < .12 or d[2] > .50 - .22 * d[1] + .25 * max(d[1] - .8, 0): continue
        if d[1] < .35 and d[2] > -.1: continue
        p = np.array([0, .065, -.045]) + d * [.155, .135, .16]; crest = np.exp(-(d[0] / .42) ** 2); L = (.022 + .10 * crest * step(.5, -.3, d[2]) + .125 * np.exp(-((abs(d[0]) - .74) / .19) ** 2 - ((d[2] - .05) / .4) ** 2) * step(.1, .5, d[1])) * rng.uniform(.65, 1.25); dr = d * [1.25, .75, .8] + [0, .35, -.36]; dr /= np.linalg.norm(dr)
        out.append((p - dr * .03, dr, L + .03, rng.uniform(.0145, .0215), rng.uniform(0, 60), rng.normal(0, .35, 2)))
    return out
COL = columns(); CP, CD, CL, CR = (np.array([c[k] for c in COL]) for k in range(4)); CT = cKDTree(np.vstack([CP + CD * (CL * f)[:, None] for f in np.linspace(0, 1, 24)]))
def crown():
    V = Vol((-.42, -.02, -.4), (.42, .42, .2), .0036)
    for p, d, L, r, tw, cut in COL:
        z = d; x = np.cross((0, 1, .1), z); x /= np.linalg.norm(x); y = np.cross(z, x); R = np.c_[x, y, z]; a = np.radians(tw)
        def f(q, L=L, r=r, a=a, cut=cut):
            g = np.maximum(np.maximum(np.abs(q[0] * np.cos(a) + q[1] * np.sin(a)), np.abs(q[0] * np.cos(a + 1.047) + q[1] * np.sin(a + 1.047))), np.abs(q[0] * np.cos(a + 2.094) + q[1] * np.sin(a + 2.094)))
            return np.maximum(np.maximum(g - r * (1 - .28 * np.clip(q[2] / L, 0, 1)), (q[2] - L + cut[0] * q[0] + cut[1] * q[1]) * .9), -q[2]) + .0
        V.local(f, p + d * L / 2, L / 2 + r * 1.5, R, k=.0015) if False else V.do(lambda P, f=f, p=p, R=R: f([sum(F4(R[i, j]) * (P[i] - F4(p[i])) for i in range(3)) for j in range(3)]), p + d * L / 2, np.abs(d) * L / 2 + r * 1.6, k=.002)
    return V

def crown_low():
    V, F = [], []
    for p, d, L, r, tw, cut in COL:
        x = np.cross((0, 1, .1), d); x /= np.linalg.norm(x); R = np.c_[x, np.cross(d, x), d]; o = sum(map(len, V)); a = np.radians(tw) + np.pi / 6 + np.arange(6) * np.pi / 3; h = np.c_[np.cos(a), np.sin(a)] / .866; top = L - 0; ring = []
        for u in (.12, .55, 1.): q = h * r * (1 - .28 * u) * 1.01; z = np.full(6, u * L) if u < 1 else top - q @ cut; ring.append(np.c_[q, z] @ R.T + p)
        V.append(np.vstack(ring + [((0, 0, L) @ R.T + p)[None]]))
        for k in (0, 1):
            for i in range(6): j = (i + 1) % 6; A, B, C, D = o + k * 6 + i, o + k * 6 + j, o + k * 6 + 6 + i, o + k * 6 + 6 + j; F += [[A, B, C], [B, D, C]]
        F += [[o + 12 + i, o + 12 + (i + 1) % 6, o + 18] for i in range(6)]
    return np.vstack(V), np.array(F)
def rock(P, N, crack, seed=0, cell=.034):
    W = P + .010 * np.c_[noise(P, 28, 1), noise(P, 28, 2), noise(P, 28, 3)]; _, e1, i1 = worley(W, cell, 3 + seed); _, e2, _ = worley(P + .003 * np.c_[noise(P, 90, 4), noise(P, 90, 5), noise(P, 90, 6)], cell * .36, 9 + seed); return e1, e2, i1
def paint_skull(P, N):
    X = np.abs(P[:, 0]); e1, e2, i1 = rock(P, N, 1); a, rho = J.ang(P[:, 1], P[:, 2]); mouth = step(.03, -.06, np.abs(a - J.mid(X)) - J.half(X)) * step(1.12, .95, X / J.xc); inside = mouth * step(-.004, -.02, N[:, 2] * 0 + (rho - .185 + 3 * X * X))
    eye = np.min([np.linalg.norm(P - E.c, axis=1) / E.R for E in EY], 0); lid = step(1.75, 1.25, eye); calm = step(1.8, 2.35, eye); lipz = bump(np.abs(a - J.mid(X)) - J.half(X) - .03, .11) * step(1.25, .9, X / J.xc) * (P[:, 2] > .02); soft = np.clip(lid + lipz + inside, 0, 1); keep = 1 - .8 * soft
    face = step(.02, .11, P[:, 2]) * step(.15, .1, X) * step(.17, .12, P[:, 1])
    hot = .12 + 1.0 * noise(P, 11, 30) + .5 * step(.02, .2, P[:, 1]) + .35 * step(-.16, -.26, P[:, 1]) + .5 * bump(eye - 1.7, .7) + .35 * bump(np.abs(a - J.mid(X)) - J.half(X) - .25, .25) * (P[:, 2] > 0); hot = np.clip(hot, 0, 1.2); wide = .0016 + .0026 * hot
    plate = (cellrand(i1) - .5) * .0075 * step(0, .008, e1) * keep * (1 - .55 * face); crack1 = np.exp(-(e1 / wide) ** 2) * keep; crack2 = np.exp(-(e2 / .0011) ** 2) * (1 - soft * .5)
    d = plate - .0085 * crack1 * (1 - .35 * face) - .0013 * crack2 + .0022 * fbm(P, 60, 4, 7) + .0045 * fbm(P, 17, 3, 8) * keep
    pits = worley(P, .009, 21)[0]; pit = step(.0028, .0012, pits) * step(.0, .25, noise(P, 24, 22)); d -= .0018 * pit * (1 - soft)
    # anger lines
    ln = 0
    for pts, w, dep in [([(.010, .115, .19), (.012, .085, .2), (.016, .06, .2), (.026, .045, .18)], .0045, .009), ([(.03, .125, .18), (.036, .1, .2), (.05, .085, .2)], .004, .005), ([(.0, .038, .2), (.02, .036, .195), (.036, .026, .17)], .0032, .0055), ([(.0, .023, .21), (.02, .02, .2), (.04, .01, .18)], .003, .005), ([(0, .009, .22), (.018, .006, .21), (.036, -.004, .195)], .0026, .004),
                        ([(.052, -.03, .19), (.075, -.055, .17), (.094, -.095, .14), (.1, -.14, .1)], .005, .009), ([(.07, -.002, .165), (.098, -.02, .145), (.125, -.055, .09)], .004, .006), ([(.03, .008, .16), (.055, -.004, .165), (.085, .0, .145)], .0032, .004), ([(.0, .15, .165), (.04, .165, .135), (.09, .15, .1)], .005, .006)]:
        s = stroke(P, pts, w, taper=.2); d -= dep * s; ln = np.maximum(ln, s)
    sm = np.maximum(stroke(P, [(.106, .036, .145), (.122, .024, .125), (.138, .020, .10), (.150, .030, .065)], .0021, taper=.3), stroke(P, [(.044, -.006, .175), (.066, -.010, .165), (.090, -.004, .150), (.110, .010, .130)], .0017, taper=.35)); d -= .0045 * sm   # the same two seams beside each eye
    glow = calm * np.exp(-(e1 / (wide * .5)) ** 2) * keep * step(.25, .85, hot) + .75 * inside * step(.05, .19, .21 - rho) + .4 * crack2 * step(.9, 1.2, hot) * keep * calm + .85 * sm
    nos = step(.0155, .009, np.linalg.norm(np.c_[X - .026, P[:, 1] + .024, .5 * (P[:, 2] - .198)], axis=1)); deep = nos * step(.216, .200, P[:, 2]); glow = np.clip(glow * (1 - nos) + deep * .55, 0, 1)
    hue = cellrand(i1, 5)[:, None]; base = lerp(np.array([.022, .021, .023]), np.array([.060, .036, .029]), hue * .8 + .2 * step(-.3, .4, noise(P, 40, 40))[:, None]); base = lerp(base, np.array([.125, .088, .074]), (.5 * step(.2, .7, fbm(P, 90, 3, 41) + .8 * plate / .0075 * .5 + .2))[:, None])
    skin = np.array([.12, .04, .028]) * (1 + .5 * fbm(P, 50, 3, 42))[:, None]; base = lerp(base, skin, (.75 * np.clip(lid + lipz, 0, 1))[:, None]); base = base * (1 - .6 * np.clip(crack2 * .6 + ln * .7 + pit * .7, 0, 1))[:, None]; base = lerp(base, np.array([.30, .035, .01]), np.clip(np.exp(-(e1 / .0036) ** 2) * step(.2, .8, hot) * keep * .6 + .7 * inside, 0, 1)[:, None])
    base = lerp(base, np.array([.012, .006, .005]), (nos * (1 - .6 * deep))[:, None])
    return dict(d=d, col=base, rough=np.clip(.72 - .25 * soft + .1 * noise(P, 60, 43) - .2 * plate / .0075 * 0, .3, 1), glow=glow)
def paint_crown(P, N):
    i = CT.query(P)[1] % len(CP); q = P - CP[i]; t = (q * CD[i]).sum(1); dist = np.linalg.norm(q - t[:, None] * CD[i], axis=1); u = t / CL[i]; r = cellrand(i, 3)
    rings = np.exp(-((t / .017 + r * 9 + .15 * noise(P, 60, 2)) % 1 - .5) ** 2 / .006); d = .0016 * fbm(P, 80, 4, 3) - .0012 * rings + .002 * noise(P, 30, 4); cap = step(.5, .85, (N * CD[i]).sum(1))
    root = step(.062, .04, t + .012 * noise(P, 30, 6)); seam = root * step(.68, .92, dist / CR[i]); base = lerp(np.array([.018, .018, .021]), np.array([.060, .053, .053]), (r * .5 + .5 * step(.6, 1, u))[:, None]) * (1 + .5 * fbm(P, 70, 3, 8))[:, None]; base = lerp(base, np.array([.14, .09, .07]), (.6 * cap)[:, None]); base = lerp(base, np.array([.3, .04, .01]), (.8 * seam)[:, None])
    return dict(d=d, col=base * (1 - .4 * rings)[:, None], rough=.62 + .2 * r - .12 * cap, glow=seam * (.25 + .75 * step(-.1, .75, fbm(P, 55, 3, 9, ridged=True))) * step(-.4, .3, noise(P, 14, 9)))

def teeth(V):
    """Upper teeth stay, lower teeth and tusks ride the jaw. Set in the open pose."""
    U = Vol((-.15, -.2, .0), (.15, .03, .27), .0024); L = Vol((-.19, -.27, -.02), (.19, .12, .3), .0026)
    for sg, W, n in ((1, U, 8), (-1, L, 8)):
        xs = (np.arange(n) - (n - 1) / 2) / ((n - 1) / 2) * .088
        for i, x in enumerate(xs):
            if sg < 0 and abs(abs(x) - .063) < .012: continue
            a = J.mid(x) + sg * (J.half(x) + .05); O = np.array([x, J.y, J.z]); t = V.cast(O, [0, np.sin(a), np.cos(a)])[0]; t = (t if np.isfinite(t) else .16) - .026; g = O + np.array([0, np.sin(a), np.cos(a)]) * t; big = 1.35 if (sg > 0 and abs(abs(x) - .063) < .012) else rng.uniform(.8, 1.05); l = .042 * big * (1 - .35 * abs(x) / .09); r = .0125 * big * rng.uniform(.88, 1.05); dn = np.array([x * .15, -sg, .12]); dn /= np.linalg.norm(dn)
            W.tube([(*(g - dn * (.006 if sg > 0 else .018)), r * .9), (*(g + dn * l * .35), r), (*(g + dn * l * .75), r * .6), (*(g + dn * l + [0, 0, .004]), r * .16)], k=.003, n=9)
    for sx in (1, -1):
        s = 1 if sx > 0 else .88; c = np.array([(.066, -.150, .115), (.074, -.112, .172), (.094, -.062, .205), (.112, -.008, .205), (.118, .045 * s, .182)]) * [sx, 1, 1]; c = J.rigid(c, -J.turn); L.tube(np.c_[c, np.array([.02, .0215, .0175, .0115, .0022])], k=.004, n=22)
    L.ell((0, -.165, .055), (.05, .018, .085), k=.01, R=rot(pitch=14)); L.do(lambda p: capsule(p, (0, -.143, .05), (0, -.17, .13), .004, .003), (0, -.155, .09), (.03, .03, .06), op='sub', k=.008)
    return U, L
def paint_teeth(P, N):
    tong = (np.abs(P[:, 0]) < .056) * step(.142, .134, P[:, 2]) * step(-.125, -.135, P[:, 1]) ; tus = step(.18, .2, P[:, 2]) * (np.abs(P[:, 0]) > .06); s = fbm(P, (60, 260, 60), 3, 3); tip = step(-.02, .06, P[:, 1]) * tus
    c = lerp(np.array([.42, .30, .17]), np.array([.62, .52, .36]), step(-.4, .4, s)[:, None]); c = lerp(c, np.array([.10, .055, .035]), (.75 * step(.1, .6, fbm(P, 34, 4, 5) + .1))[:, None]); c = lerp(c, np.array([.16, .025, .012]), tong[:, None]); return dict(d=.0007 * s - .0012 * step(.35, .5, fbm(P, 40, 3, 5)), col=c, rough=.38 + .2 * tong, glow=.45 * tong * step(.0, .5, fbm(P, 40, 3, 9, ridged=True)))

def focus(P):
    X = P[:, 0]; a, _ = J.ang(P[:, 1], P[:, 2]); e = np.max([step(1.55, 1.2, np.linalg.norm(P - E.c, axis=1) / E.R) * (E.loc(P)[:, 2] > .2 * E.R) for E in EY], 0); return np.maximum(e, bump(np.abs(a - J.mid(X)) - J.half(X) - .03, .08) * step(1.15, .95, np.abs(X) / J.xc) * (P[:, 2] > .05))
def crown_move(P, stretch, lean):
    """Hackles: stretch along each column, lean the tips."""
    i = CT.query(P)[1] % len(CP); t = np.maximum(((P - CP[i]) * CD[i]).sum(1), 0); out = P - [0, .065, -.045]; out[:, 1] *= .4; out /= np.linalg.norm(out, axis=1)[:, None]
    return P + CD[i] * (np.maximum(t - .03, 0) * stretch)[:, None] + (t * lean)[:, None] * out + np.c_[0 * t, -.35 * abs(min(stretch, 0)) * t, 0 * t]
def pose(P, part, k=REST, lid=.10, squeeze=0, brush=(), stretch=0, lean=0, side=0, tusk=1., tuck=0, refk=None, smile=0.):
    """part: 0 skull, 1 crown, 2 upper teeth, 3 jaw teeth."""
    Q = P.copy(); a = part == 0; b = part == 3; c = part == 1; S = P[a]; X = J.close(S, k); w = step(-.02, -.12, X[:, 1])[:, None]
    for i, E in enumerate(EY): X += E.shut(S, np.add(lid, squeeze if i else 0))
    guard = np.min([step(1.12, 1.5, np.linalg.norm(S - E.c, axis=1) / E.R) for E in EY], 0)[:, None]; ref = J.close(S, REST if refk is None else refk); Q[a] = X + sum((push(ref, *x) for x in brush), 0 * X) * guard + w * [side, 0, 0]
    if smile: x = np.abs(S[:, 0]); line = lerp(-.036, -.088, step(0, .100, x)); Q[a] += np.c_[0 * x, smile * lerp(-.027, .034, step(.0, .092, x)) * step(.175, .105, x) * bump(ref[:, 1] - line, .044) * step(.03, .08, ref[:, 2]), 0 * x]   # bends the whole mouth line
    T = P[b]; ax = np.abs(T[:, 0]); far = (ax > .052) | (ax > .045) & (T[:, 1] < -.18) & (T[:, 2] < .14)
    if tusk < 1: root = np.array([.07, -.17, .125]); m = far & (np.linalg.norm(np.c_[np.abs(T[:, 0]) - .07, T[:, 1] + .13, T[:, 2] - .15], axis=1) > .0); g = np.sign(T[m][:, :1]) * [[1, 0, 0]] * root + root * [0, 1, 1]; d = np.linalg.norm(T[m] - g, axis=1)[:, None] + 1e-9; T[m] = g + (T[m] - g) * tusk * (1 - np.exp(-d / tusk)) / d
    Q[b] = J.rigid(T, J.turn * k) + [side, 0, 0]; m = part == 2; Q[m] = np.c_[P[m][:, 0], np.minimum(P[m][:, 1], -.032), P[m][:, 2]] + np.array([0, -.004, -.030]) * tuck; Q[b] += np.where(far[:, None], 0, [0, -.010, -.030]) * tuck; Q[c] = crown_move(P[c], stretch, lean); return Q
POSES = dict(base={}, open=dict(k=-.06),
    blink=dict(lid=(1.17, 1.22)),
    snarl=dict(k=.52, lid=.30, stretch=.22, lean=.28, brush=[((.045, .082, .185), .045, (-.008, -.020, .010)), ((.13, .1, .09), .05, (.006, .020, .0)), ((.055, -.055, .175), (.045, .03, .05), (.004, .019, .006)), ((0, -.015, .21), .045, (0, .013, .004)), ((.095, .0, .13), .04, (.004, .014, .006)), ((.09, -.11, .13), .035, (.012, -.008, 0))]),
    hurt=dict(k=.34, lid=.45, squeeze=.6, stretch=-.18, lean=-.10, side=.016, brush=[((.035, .085, .185), .045, (.004, .024, .0)), ((.125, .1, .1), .05, (0, -.018, .0)), ((.09, -.08, .14), .04, (.008, -.014, 0))]),
    soft=dict(k=1.05, refk=1., lid=(.38, .65), smile=1., stretch=-.45, lean=-.10, tusk=.105, tuck=1., brush=[((.026, .085, .185), .044, (.003, .040, -.012)), ((.085, .095, .150), .040, (0, .004, -.014)), ((.13, .09, .09), .050, (.002, -.020, -.010)), ((.092, -.006, .140), .036, (.004, .014, .012)), ((0, .12, .15), .06, (0, .004, -.012))]))

IRIS = iris(256, (1, .42, .03), (.80, .09, .004), (.03, .004, .002), (.24, .050, .018), (.40, .02, .006), pupil=.026, r=.112, slit=1.2, glow=.9)

if __name__ == '__main__':
    V = skull(); U, L = teeth(V); C = crown(); ps = [Part('skull', *V.mesh(), paint_skull, 20000, 1.0, K=30, soft=14, focus=focus, dense=4.4), Part('crown', *C.mesh(keep=300), paint_crown, 4400, .62, crown_low(), sub=1, charts=np.concatenate([np.tile([0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1], 2).tolist() + [2] * 6 + np.array(3 * i) for i in range(len(COL))])), Part('up', *U.mesh(keep=60), paint_teeth, 900, .8, sub=1), Part('jaw', *L.mesh(keep=60), paint_teeth, 1700, .9, sub=1)]; log('meshed', [len(p.V) for p in ps])
    if DRAFT: nm = [p.name for p in ps]; look('rage', ps, [(E, IRIS) for E in EY], lambda v, n: v if not os.environ.get('POSE') else pose(v, np.full(len(v), nm.index(n)), **POSES[os.environ['POSE']]), aim=(0, .02, 0))
    else: deliver('rage', ps, pose, POSES, EY, IRIS, ao_min=.28, q=(70, 64, 76))
