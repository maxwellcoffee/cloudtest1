"""Jealousy: one body torn into two faces that cannot stop checking each other. +X is the one who seems to have it all, -X the one who counts."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import *
DRAFT = os.environ.get('DRAFT'); rng = np.random.default_rng(11)
YAW = 45; FR = [((.108, .028, -.005), rot(yaw=-YAW, pitch=-5, roll=-4)), ((-.110, .010, .0), rot(yaw=YAW, pitch=7, roll=6))]   # frames of the two faces
def _reach(P): return (1 - step(-.05, -.10, P[:, 1]) * step(.048, .076, np.abs(P[:, 0]))) * step(.215, .175, np.hypot(P[:, 1] + .012, P[:, 2] + .025)) * step(-.045, .0, P[:, 2] + .35 * (P[:, 1] + .05) * -1)
JW = [Jaw(-.012, -.025, lambda x: -.535 + 70 * x * x, .175, .043, turn=.34, p=.6, s_=.6, mask=_reach), Jaw(-.012, -.025, lambda x: -.555 - 45 * x * x, .215, .040, turn=.42, p=.55, s_=.65, mask=_reach)]
SK = [0, 1]          # 0 full and smooth, 1 gaunt
EY = [Eye(np.asarray(c) + R @ [sx * .037, .030, .062], .0245, yaw=sx * 17, pitch=2, roll=-sx * (13 if g == 0 else 5), up=.50 - .06 * g, low=-.36 - .05 * g, w=.74, skew=.12 * sx, lid=.0065, close=.3, frame=R) for g, (c, R) in enumerate(FR) for sx in (1, -1)]
REST = [1., .74]

def face(V, g):
    F = Frame(V, *FR[g]); J = JW[g]; e, t = F.ell, F.tube
    e((0, .065, -.06), (.078, .098, .105)); e((0, .06, .02), (.066, .075, .062), k=.05); e((0, -.03, .02), (.062, .09, .062), k=.05); e((0, -.09, .035), (.04, .05, .045), k=.04)
    t([(.070, -.03, -.03, .018), (.058, -.085, .005, .015), (.03, -.125, .045, .014), (0, -.138, .066, .016)], k=.03, sym=True)              # jaw line
    e((0, -.138, .072), (.018 - .002 * g, .016 + .005 * g, .017), k=.02)
    t([(.026, -.018, .076, .010), (.050, -.006, .062, .015 + .002 * g), (.070, .010, .032, .014), (.080, .03, -.005, .008)], k=.022, sym=True)   # cheekbone
    t([(.006, .050, .088, .008), (.026, .064, .087, .010), (.050, .074, .068, .010), (.070, .066, .036, .008)], k=.018, sym=True)       # brow
    t([(0, .075, .076, .010), (0, .045, .087, .0085), (0, .012, .104, .0085), (0, -.016, .117, .0095)], k=.018); e((0, -.022, .119), (.0085, .008, .010), k=.010)   # nose
    e((.0115, -.026, .106), (.0080, .0075, .012), k=.009, R=rot(yaw=16), sym=True); e((.0065, -.031, .114), (.0036, .0030, .009), k=.003, R=rot(yaw=14, pitch=-28), op='sub', sym=True)
    if g: e((.064, -.048, .050), (.016, .034, .020), k=.028, op='sub', sym=True); e((.047, .104, .058), (.02, .02, .022), k=.03, op='sub', sym=True); t([(.018, -.028, .098, .005), (.038, -.050, .078, .007), (.047, -.086, .052, .006)], k=.012, sym=True)
    else: e((.040, -.045, .062), (.024, .030, .022), k=.03, sym=True)
    e((0, -.047, .098), (.020, .017, .016), k=.02); e((.036, .032, .088), (.020, .013, .014), k=.018, op='sub', sym=True)
    for E in EY[2 * g:2 * g + 2]: E.carve(V, k=.010, kc=.0035)
    F.do(J.slot(.075), (0, -.08, .06), (.06, .075, .10), k=.006, op='sub'); e((0, -.082, .045), (.030, .030, .050), k=.008, op='sub')
    lips(F, J, r=.0072 - .0012 * g, k=.008, out=.0025 - .002 * g, up=.92, low=1.2, inset=1.0)
def body():
    V = Vol((-.285, -.36, -.25), (.285, .23, .18), .0030); V.ell((0, .015, -.112), (.110, .085, .050), k=.03)
    for g in (0, 1): face(V, g)
    V.ell((0, .06, .055), (.012, .20, .10), k=.03, op='sub')                     # the tear
    V.tube([(0, .0, -.110, .044), (0, -.075, -.092, .050), (.004, -.15, -.05, .043), (-.006, -.215, -.028, .029), (-.004, -.268, .004, .018), (.012, -.298, .040, .0105), (.026, -.288, .068, .006), (.024, -.266, .070, .0035)], k=.035, n=28)
    for g in (0, 1): s = 1 - 2 * g; V.tube([(s * .075, -.045, -.05, .030), (s * .05, -.11, -.045, .026), (s * .015, -.19, -.035, .018)], k=.03)
    sp = spline([(0, .088, -.118), (0, .040, -.166), (0, -.030, -.166), (0, -.100, -.146), (0, -.165, -.103), (-.004, -.225, -.060)], 11)
    for i, p in enumerate(sp): q = .017 * np.sin(np.pi * (i + 1.6) / 13.5); V.tube([(*p + [0, 0, .020],) + (q * 1.25,), (*(p + [0, -.006, -.4 * q]),) + (q * .75,), (*(p + [0, -.022, -1.9 * q]),) + (.0022,)], k=.012, n=8)   # plates down the back
    r = np.random.default_rng(4)
    for y0, y1, z, rad in ((.118, .105, -.012, .0040), (.085, .092, .004, .0030), (.060, .040, -.004, .0036), (-.028, -.040, .010, .0046), (-.055, -.045, .022, .0030), (-.075, -.088, .008, .0044), (-.105, -.10, .012, .0030)):
        V.tube([(-.062, y0, z - .012, rad * 2.6), (-.03, y0 - .004, z, rad * 1.1), (0, (y0 + y1) / 2 - .009, z + .004, rad * .62), (.03, y1 - .004, z, rad * 1.1), (.062, y1, z - .012, rad * 2.6)], k=.010, n=16)   # strands that would not let go
    return V

def fins():
    """Ruffs and crests: membranes on rays. Returns sheets as (grid, half thickness, ray ridge)."""
    out = []
    for g, (c, R) in enumerate(FR):
        s = 1 - 2 * g; F = Frame(None, c, R)
        for kind in ('ruff', 'crest'):
            nr = 10 if kind == 'ruff' else 9; nu, nv = nr * 6 + 1, 16; u = np.linspace(0, 1, nu); v = np.linspace(0, 1, nv); ph = u * nr; ridge = np.abs(np.cos(np.pi * ph)) ** 5; ray = np.round(ph); wob = np.random.default_rng(20 + g).uniform(.88, 1.10, nr + 1)[ray.astype(int)]
            if kind == 'ruff':
                root = spline([(.045, .135, -.055), (.066, .085, -.045), (.074, .03, -.035), (.070, -.03, -.03), (.055, -.085, -.015)], nu) * [s, 1, 1]; an = np.radians(lerp(84, -62, u)); od = np.array([.42 * s, 0, -.90]); D = np.sin(an)[:, None] * [0, 1, 0] + np.cos(an)[:, None] * od; L = (.085 + .115 * np.exp(-((u - .30) / .30) ** 2) + .018 * g * np.sin(u * 40)) * (.80 + .20 * ridge) * wob; bend = np.array([.030 * s, -.030, .0])
            else:
                root = spline([(0, .125, .035), (0, .155, .0), (0, .160, -.05), (0, .135, -.105), (0, .085, -.150)], nu); an = np.radians(lerp(96, 170, u)); D = np.sin(an)[:, None] * [0, 1, 0] + np.cos(an)[:, None] * [0, 0, 1.] + [.22 * s, 0, 0]; L = (.030 + .095 * np.exp(-((u - .42) / .30) ** 2)) * (.76 + .24 * ridge) * wob; bend = np.array([.034 * s, -.004, -.045])
            D /= np.linalg.norm(D, axis=1)[:, None]; w = v[None, :, None]; G = root[:, None] - D[:, None] * .012 + D[:, None] * (L[:, None, None] + .012) * w + bend * (w ** 2) * (L[:, None, None] / .16); G = G + np.array([.55 * s, 0, .2]) * (.010 * np.sin(ph * np.pi * 1.0 + 1)[:, None, None] * w * (kind == 'ruff') + .004 * (1 - ridge)[:, None, None] * np.sin(w * 3.14))
            th = (.0009 + .0026 * ridge[:, None] ** 1.5 * (1 - .75 * v[None]) + .003 * np.exp(-v[None] / .06)) * step(1.0, .90, v[None] * 1.0 - .0) ** .5 + .0004; out.append((F.out(G.reshape(-1, 3)).reshape(G.shape), th, np.tile(ridge[:, None], (1, nv)), np.tile(v, (nu, 1)), g))
    return out
FIN = fins()
FT = cKDTree(np.vstack([G.reshape(-1, 3) for G, *_ in FIN])); FROOT = np.vstack([np.repeat(G[:, :1], G.shape[1], 1).reshape(-1, 3) for G, *_ in FIN]); FV = np.concatenate([v.ravel() for *_, v, _ in FIN]); FR_ = np.concatenate([r.ravel() for _, _, r, _, _ in FIN]); FG = np.concatenate([np.full(v.size, g) for *_, v, g in FIN])

def teeth(V):
    ps = []
    for g in (0, 1):
        F = Frame(V, *FR[g]); J = JW[g]
        for sg in (1, -1):
            c = F.out((0, -.07, .07)); W = Vol(c - .075, c + .075, .0016); T = Frame(W, *FR[g]); n = 11 if g == 0 else 7; xs = (np.arange(n) - (n - 1) / 2) / ((n - 1) / 2) * J.xc * (.80 if g == 0 else .60); a = J.mid(xs) + sg * (J.half(xs) + .02); O = np.c_[xs, 0 * xs + J.y, 0 * xs + J.z]; D = np.c_[0 * xs, np.sin(a), np.cos(a)]; r = F.cast(O, D); r = np.where(np.isfinite(r), r, np.nanmin(r)); r = np.minimum(r - .0185, r[n // 2] - .0150 - 11 * xs ** 2) - (.005 if g == 0 else 0); a = J.mid(xs) + sg * (J.half(xs) + .07); D = np.c_[0 * xs, np.sin(a), np.cos(a)]
            for i, x in enumerate(xs):
                p = O[i] + D[i] * r[i]; l = (.0095 if g == 0 else .023 * rng.uniform(.75, 1.1)) * (1 - .3 * abs(x) / J.xc) * (1.5 if g == 0 and abs(i - (n - 1) / 2) == 2 and sg > 0 else 1); q = .0043 if g == 0 else .0036; d = np.array([x * (.0 if g == 0 else 1.5), -sg, .10]); d /= np.linalg.norm(d)
                T.tube([(*(p - d * .010), q), (*(p + d * l * .4), q * .95), (*(p + d * l * .8), q * .55), (*(p + d * l + [0, 0, .001]), q * .18)], k=.0015, n=7)
            if sg < 0: T.ell((0, -.098, .040), (.024, .008, .038), k=.004, R=rot(pitch=16))
            T.tube(np.c_[np.c_[O + D * (r - .001)[:, None] + [0, sg * .0085, 0]], 0 * xs + .0062], k=.004, n=22); ps.append(W.mesh(keep=60, smooth=1))
    return ps

DOT = []
for g, (c, R) in enumerate(FR):
    s = 1 - 2 * g
    for line, n in (([(.012, .088, .078), (.035, .098, .066), (.060, .094, .038), (.073, .074, .0)], 7), ([(.022, .012, .092), (.046, .004, .076), (.068, .018, .044), (.080, .04, .0)], 6), ([(.020, -.115, .066), (.042, -.095, .046), (.062, -.06, .018), (.072, -.02, -.01)], 6), ([(0, .098, .075), (0, .13, .04)], 3)):
        q = spline(line, n); [DOT.append((np.asarray(c) + R @ (p * [m, 1, 1]), .0034 * (1 - .06 * i), g)) for m in ((1, -1) if line[0][0] else (1,)) for i, p in enumerate(q)]
for i, t in enumerate(np.linspace(0, 1, 9)): DOT.append((spline([(0, -.08, -.0), (.0, -.15, .0), (-.002, -.21, .005), (0, -.262, .025), (.018, -.300, .052)], 9)[i], .0042 - .0025 * t, 0))
DT = cKDTree(np.array([d[0] for d in DOT])); DR = np.array([d[1] for d in DOT])

def paint_body(P, N):
    side = P[:, 0] > 0; L = np.where(side[:, None], (P - FR[0][0]) @ FR[0][1], (P - FR[1][0]) @ FR[1][1]); gaunt = step(.02, -.02, P[:, 0]); X = np.abs(L[:, 0]); d = 0 * X; ln = 0 * X
    lipm = 0 * X; ins = 0 * X
    for g in (0, 1): J = JW[g]; m = side if g == 0 else ~side; a, rho = J.ang(L[:, 1], L[:, 2]); q = np.abs(a - J.mid(L[:, 0])) - J.half(L[:, 0]); lm = bump(np.maximum(q, 0), .085) * step(1.22, .97, X / J.xc) * step(.02, .05, L[:, 2]); inn = step(.015, -.05, q) * step(1.1, .9, X / J.xc) * step(.140, .118, rho) * step(.0, .02, L[:, 2]); lipm = np.where(m, lm, lipm); ins = np.where(m, inn, ins)
    eye = np.min([np.linalg.norm(P - E.c, axis=1) / E.R for E in EY], 0); lid = step(1.55, 1.2, eye); fr = step(-.01, .055, L[:, 2] + .25 * np.minimum(L[:, 1] - .05, 0) * 0) * step(.14, .09, L[:, 1]); cal = np.clip(lipm + lid + ins, 0, 1); back = (1 - .82 * fr) * (1 - cal)
    f1, e1, i1 = worley(L, .0085, 5, .55, (1, .72, 1)); sc = np.clip(1 - f1 / .0062, 0, 1) ** .6; f2, e2, i2 = worley(L, .0042, 6, .7); d += back * (.0030 * sc - .0006) + .0004 * (1 - cal) * np.clip(1 - f2 / .003, 0, 1)
    d += .0009 * fbm(P, 45, 4, 2) * (1 - .7 * cal)
    lines = [([(.012, .058, .096), (.010, .080, .090), (.012, .098, .078)], .0018, .0030, 1.2), ([(.020, -.022, .105), (.032, -.045, .090), (.042, -.080, .065)], .0024, .0036, 1.), ([(.014, .015, .10), (.028, .004, .090), (.050, .010, .074)], .0016, .0022, 1.), ([(.0, .036, .10), (.010, .034, .096), (.018, .026, .09)], .0013, .0020, 1.4),
             ([(.0, .108, .078), (.030, .114, .062), (.056, .104, .036)], .0018, .0024, 1.), ([(.0, .122, .068), (.028, .127, .050), (.054, .118, .024)], .0018, .0020, 1.), ([(.050, -.03, .07), (.056, -.06, .05), (.050, -.09, .035)], .0022, .0030, 1.), ([(.012, -.112, .080), (.024, -.106, .072), (.034, -.095, .06)], .0016, .0020, 1.)]
    for pts, w, dep, _ in lines: s = stroke(L, pts, w, taper=.25, far=w * 5) * (.18 + .82 * gaunt); d -= dep * s; ln = np.maximum(ln, s)
    rid = np.sin(np.arctan2(L[:, 0], L[:, 1] + .068) * 60) * lipm * bump(L[:, 0], .04); d -= .0005 * rid * (.4 + .6 * gaunt)
    for E in EY: a = E.loc(P); el = np.arctan2(a[:, 1], a[:, 2]); u = E.U(np.clip(a[:, 0] / E.R, -1, 1)); m = lid * (np.linalg.norm(a, axis=1) < 1.6 * E.R) * (a[:, 2] > 0); d -= .0014 * m * bump(el - u - .30, .055) + .0009 * m * bump(el - E.L(np.clip(a[:, 0] / E.R, -1, 1)) + .30, .05)
    dd, di = DT.query(P); dr = DR[di]; dot = step(1.05, .75, dd / dr); d += .0013 * step(1.7, 1.1, dd / dr) - .0012 * dot
    core = bump(P[:, 0], .034) * step(-.15, -.09, P[:, 1]) * step(.05, .03, P[:, 2]) * step(-.105, -.075, P[:, 2]); d += .0016 * core * fbm(P, (30, 160, 30), 3, 50)
    h = np.clip(.5 + .5 * noise(L, 9, 3) + .3 * fbm(L, 26, 3, 4), 0, 1); deep, sea, pale = np.array([.004, .058, .062]), np.array([.010, .175, .130]), np.array([.13, .40, .28])
    c = lerp(deep, sea, (step(.1, .9, h) * (.45 + .55 * fr))[:, None]); c = lerp(c, pale, (np.clip(.62 * fr * step(-.05, .12, -L[:, 1] * .5 + .35 * L[:, 2] + .0) * (.7 + .5 * noise(L, 30, 8)), 0, .8) * (1 - .35 * gaunt))[:, None]); c = lerp(c, np.array([.16, .22, .05]), (.55 * gaunt * fr * step(-.1, .5, noise(L, 17, 9)))[:, None])
    band = step(.25, .6, np.sin(L[:, 2] * 95 + 6 * noise(L, 14, 12) + 8 * L[:, 1])) * (1 - fr); c = lerp(c, np.array([.004, .022, .030]), (.65 * band)[:, None]); c = c * (1 + .5 * back * (sc - .5))[:, None]
    vein = np.exp(-(fbm(L + .01 * np.c_[noise(L, 30, 60), noise(L, 30, 61), noise(L, 30, 62)], 15, 2, 13) / .018) ** 2) * fr * (1 - lipm); c = lerp(c, np.array([.012, .09, .11]), (.55 * vein)[:, None]); d += .0005 * vein
    c = lerp(c, np.array([.012, .055, .060]), (.75 * lid * step(1.5, 1.05, eye) + .0 * lid)[:, None]); lc = lerp(np.array([.10, .028, .055]), np.array([.045, .060, .030]), gaunt[:, None]); c = lerp(c, lc, (.85 * step(.25, .8, lipm))[:, None]); c = lerp(c, np.array([.09, .012, .022]), ins[:, None]); c = lerp(c, np.array([.10, .010, .030]) * (1 + .8 * fbm(P, (40, 200, 40), 3, 51))[:, None], (.92 * core)[:, None]); c = c * (1 - .5 * ln)[:, None]; c = lerp(c, np.array([.30, .60, .38]), dot[:, None])
    return dict(d=d, col=c, rough=np.clip(.36 + .16 * noise(P, 50, 70) + .12 * (1 - fr) - .12 * lipm - .1 * core + .2 * ln, .14, .8), glow=np.clip(dot + .03 * core, 0, 1))
def paint_fin(P, N):
    _, i = FT.query(P); v, r, g = FV[i], FR_[i], FG[i]; n = noise(P, 24, 5); c = lerp(np.array([.010, .085, .085]), np.array([.10, .42, .26]), step(.1, .95, v + .2 * n)[:, None]); c = lerp(c, np.array([.30, .40, .06]), (step(.72, 1, v + .12 * n) * np.where(g == 1, .8, .45))[:, None]); c = lerp(c, np.array([.010, .045, .055]), (.85 * step(.35, .9, r))[:, None])
    spot = worley(P, .017, 31, .8)[0]; sp = step(.0052, .0036, spot) * step(.8, .3, r) * step(.15, .3, v); c = lerp(c, np.array([.004, .030, .040]), (.8 * step(.0068, .0055, spot) * step(.8, .3, r) * step(.15, .3, v))[:, None]); vein = np.exp(-(fbm(P, 70, 2, 8) / .03) ** 2) * (1 - r)
    return dict(d=.0004 * vein + .0005 * fbm(P, 120, 2, 3), col=c * (1 - .3 * vein)[:, None], rough=.34 + .1 * n, glow=.85 * sp * step(.95, .6, v) + .10 * step(.6, 1, v), metal=(1 - .85 * step(.3, .9, r)) * step(.02, .2, v))
def paint_teeth(P, N):
    g = P[:, 0] < 0; L = np.where(g[:, None], (P - FR[1][0]) @ FR[1][1], (P - FR[0][0]) @ FR[0][1]); tong = (np.abs(L[:, 0]) < .027) & (L[:, 1] < -.082) & (L[:, 2] < .079); s = fbm(P, 90, 3, 2)
    gum = 0 * s
    for k in (0, 1): J = JW[k]; a, rho = J.ang(L[:, 1], L[:, 2]); gum = np.where(g == k, step(.135, .165, np.abs(a - J.mid(L[:, 0])) - J.half(L[:, 0])), gum)
    c = np.where(g[:, None], [.50, .48, .26], [.68, .68, .56]) * (1 + .3 * s)[:, None]; c = lerp(c, np.array([.10, .018, .035]), np.maximum(gum, tong)[:, None]); return dict(d=.0003 * s, col=c, rough=.22 + .1 * gum)

def focus(P):
    r = np.max([step(1.5, 1.2, np.linalg.norm(P - E.c, axis=1) / E.R) * (E.loc(P)[:, 2] > .2 * E.R) for E in EY], 0)
    for g in (0, 1): J = JW[g]; L = (P - FR[g][0]) @ FR[g][1]; a, rho = J.ang(L[:, 1], L[:, 2]); r = np.maximum(r, bump(np.abs(a - J.mid(L[:, 0])) - J.half(L[:, 0]) - .03, .09) * step(1.2, 1, np.abs(L[:, 0]) / J.xc) * (L[:, 2] > .03) * (rho < .17))
    return r
def local_pose(L, g, k, lid, brush, P):
    J = JW[g]; X = J.close(L, k); ref = J.close(L, REST[g]); es = EY[2 * g:2 * g + 2]; W = 0
    for E, a in zip(es, np.broadcast_to(lid, 2)): W = W + E.shut(P, a)
    guard = np.min([step(1.1, 1.5, np.linalg.norm(P - E.c, axis=1) / E.R) for E in es], 0)[:, None]; return X + W @ FR[g][1] + sum((push(ref, *b) for b in brush), 0 * X) * guard
def b_teeth(part, g): return (part == 2 + 2 * g) | (part == 3 + 2 * g)
def pose(P, part, k=(None, None), lid=(.08, .16), brush=((), ()), turn=((0, 0, 0), (0, 0, 0)), move=((0, 0, 0), (0, 0, 0)), flare=0., fold=0., tuck=0.):
    """part: 0 body, 1 fins, 2.. teeth (up, low) of each face."""
    Q = P.copy(); out = []; k = [REST[i] if k[i] is None else k[i] for i in (0, 1)]; k = np.asarray(k, float); _, fi = FT.query(P); w1 = step(.014, -.014, P[:, 0]); w1 = np.where(part == 1, FG[fi], np.where(part >= 4, 1, np.where(part >= 2, 0, w1))).astype(float)
    B = P.copy(); m = part == 1; rt, v = FROOT[fi[m]], FV[fi[m]][:, None]; r = P[m] - rt; B[m] = rt + r * (1 - fold * .42) + v * np.linalg.norm(r, axis=1)[:, None] * (flare * np.array([.0, .30, .42]) + fold * np.array([0, -.42, -.10])) + v * np.sign(rt[:, :1]) * [[1, 0, 0]] * np.linalg.norm(r, axis=1)[:, None] * (.18 * flare - .12 * fold)
    for g in (0, 1):
        c, R = np.asarray(FR[g][0]), FR[g][1]; L = (B - c) @ R; b = part == 0; L[b] = local_pose(L[b], g, k[g], lid[g], brush[g], P[b])
        t = part == 3 + 2 * g; L[t] = JW[g].rigid(L[t], JW[g].turn * .80 * k[g]); q = (part >= 2) & b_teeth(part, g); L[q] += np.array([0, 0, -.013]) * tuck; y, p, r = turn[g]; h = step(-.20, -.06, P[:, 1])[:, None]; pv = np.array([0, -.03, -.07]); H = (L - pv) @ rot(y, p, r).T + pv; out.append((lerp(L, H, h)) @ R.T + c + h * np.asarray(move[g]))
    return lerp(out[0], out[1], w1[:, None])
POSES = dict(base={}, open=dict(k=(.10, -.05)), blink=dict(lid=(1.03, 1.03)),
    snarl=dict(k=(.62, .38), lid=(.26, .22), flare=1., turn=((7, 4, 0), (-7, 5, 0)), brush=([((.024, .068, .088), .026, (-.003, -.011, .003)), ((.062, .078, .05), .028, (.002, .012, 0)), ((.030, -.056, .096), .020, (.003, .009, .001)), ((.012, -.016, .11), .018, (.001, .005, 0))], [((.024, .068, .088), .026, (-.004, -.014, .004)), ((.062, .078, .05), .028, (.002, .010, 0)), ((.030, -.056, .096), .022, (.004, .013, .002)), ((.012, -.016, .11), .020, (.002, .008, 0)), ((.045, -.005, .075), .026, (.002, .008, .003))])),
    hurt=dict(k=(.55, .45), lid=((.5, .35), (.5, .8)), fold=.55, turn=((-12, 9, -5), (13, 8, 7)), brush=([((.018, .068, .088), .024, (0, .014, 0)), ((.062, .074, .05), .028, (0, -.010, 0)), ((.042, -.070, .08), .020, (0, -.010, 0))],) * 2),
    soft=dict(k=(1., 1.), tuck=1., lid=(.50, .46), fold=.38, turn=((5, 7, 9), (-5, 2, -9)), move=((-.004, -.006, .004), (.006, .004, .002)), brush=([((.020, .068, .088), .026, (0, .007, -.002)), ((.062, .074, .05), .030, (0, -.004, -.002)), ((.043, -.056, .080), .018, (.002, .007, 0))], [((.022, .068, .088), .028, (0, .010, -.003)), ((.062, .074, .05), .030, (0, -.005, -.003)), ((.046, -.078, .078), .024, (.003, .019, .001)), ((.052, -.055, .055), .030, (.008, .002, .007)), ((.046, .0, .07), .026, (-.002, .003, .002))])))
IRIS = iris(256, (.90, .95, .06), (.10, .55, .10), (.004, .03, .02), (.016, .050, .046), (.05, .20, .12), pupil=.034, r=.150, slit=1.5, glow=.9, flat=True, seed=4)

if __name__ == '__main__':
    V = body(); T = teeth(V); f = [sheet(G, th) for G, th, *_ in FIN]; ps = [Part('body', *V.mesh(), paint_body, 13500, 1.0, K=34, soft=8, focus=focus), Part('fins', *join(*f), paint_fin, 5200, .6, K=8, soft=6)] + [Part(f't{i}', *t, paint_teeth, 620, .8, sub=1, K=30, soft=1) for i, t in enumerate(T)]; log('meshed', [len(p.V) for p in ps]); nm = [p.name for p in ps]
    if DRAFT: look('jealousy', ps, [(E, IRIS) for E in EY], lambda v, n: v if not os.environ.get('POSE') else pose(v, np.full(len(v), nm.index(n)), **POSES[os.environ['POSE']]), aim=(0, -.02, 0), glowcol=(.3, 1, .5))
    else: deliver('jealousy', ps, pose, POSES, EY, IRIS, eye_at=lambda i, p: pose(EY[i].c[None], np.array([2 + 2 * (i // 2)]), **{**p, 'tuck': 0})[0])
