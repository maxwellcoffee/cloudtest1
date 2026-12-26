"""Everything that is only hers: face proportions, sculpted offsets, painted skin, brows, lashes, and long black hair on textured cards.
All of it is modelled and painted from numbers; the even skin under her features comes from skin_her.py (CC0 MakeHuman skins, shifted to her tone)."""
from common import *
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.interpolate import PchipInterpolator
import hair as HR

MACRO = dict(gender=0., age=.55, muscle=.46, weight=.42, height=.62, proportions=.70, race=dict(asian=1., caucasian=0., african=0.))
# proportions fitted to landmarks (eyes, nose, mouth, outline) chosen by hand; WARP adds what the morph targets cannot reach: places on the face (mm) and how far they move (1/100 mm)
_LR = {"cheek-bones-incr": .20, "cheek-trans-down": .06, "cheek-volume-decr": .11, "ear-trans-backward": .07, "ear-trans-down": .30, "eye-corner1-down": .21, "eye-corner2-down": .04, "eye-epicanthus-in": .21, "eye-height2-incr": .06, "eye-height3-incr": .03, "eye-push1-out": .39, "eye-push2-out": .29, "eye-scale-incr": .50}
TARGETS = {"chin-bones-incr": .08, "chin-jaw-drop-incr": .06, "chin-prognathism-decr": .19, "chin-prominent-incr": .17, "chin-triangle": .28, "chin-width-incr": .10, "forehead-temple-decr": .19, "head-age-decr": .09, "head-fat-incr": .05, "head-invertedtriangular": .14, "head-oval": .04, "head-rectangular": .17, "head-round": .15, "head-scale-depth-incr": .16, "head-scale-horiz-incr": .38, "head-scale-vert-incr": .30, "head-square": .05, "head-triangular": .22, "mouth-angles-up": .50, "mouth-lowerlip-height-decr": .25, "mouth-lowerlip-volume-decr": .26, "mouth-scale-depth-incr": .13, "mouth-scale-horiz-decr": .13, "mouth-scale-vert-incr": .05, "mouth-trans-down": .15, "mouth-trans-forward": .30, "mouth-upperlip-height-decr": .15, "mouth-upperlip-middle-down": .07, "mouth-upperlip-volume-decr": .02, "nose-base-up": .23, "nose-curve-convex": .03, "nose-nostrils-angle-up": .16, "nose-nostrils-width-incr": .15, "nose-point-up": .05, "nose-scale-depth-incr": .12, "nose-scale-vert-decr": .41, "nose-trans-up": .23, "nose-volume-decr": .03, "nose-width1-decr": .07, "nose-width2-decr": .05, "nose-width3-incr": .10, "neck-scale-horiz-decr": .22, "neck-scale-depth-decr": .12, "l-hand-fingers-diameter-decr": .30, "r-hand-fingers-diameter-decr": .30}
WARP = np.array([(17, -144, 1506, 30, 160, -190), (43, -45, 1420, -44, -4, 204), (74, -48, 1578, -45, 8, 12), (37, -134, 1589, -7, 24, -1), (0, -122, 1428, 0, -2, 23), (70, -101, 1534, -36, 9, -24), (50, -97, 1457, -82, 94, 73), (75, -40, 1518, 328, -2, -30), (19, -109, 1546, -42, 46, -62), (67, -97, 1584, -157, 32, -1), (56, -54, 1468, 65, 13, -20), (0, -146, 1465, 0, 66, -51), (0, -144, 1568, 0, -45, -10), (54, -123, 1498, -42, 2, 9), (16, -80, 1423, -43, -23, 216), (68, -86, 1494, -19, 47, 34), (51, -129, 1552, 85, -37, 4), (77, -64, 1546, 7, 5, -4), (31, -129, 1468, -38, 35, -25), (0, -143, 1535, 0, -110, -47), (30, -71, 1455, 11, 2, 0), (0, -118, 1512, 0, 18, 22), (30, -116, 1439, -28, -40, -108), (40, -135, 1523, -30, 18, -117), (40, -93, 1485, -12, 26, 3), (71, -54, 1493, -47, 64, 69), (26, -141, 1558, -31, 40, 68), (0, -90, 1440, 0, -9, -6)], float)
for _k, _v in _LR.items(): TARGETS["l-" + _k] = TARGETS["r-" + _k] = _v

# vertices of the base mesh used as landmarks (her left; the right side is the mirror image)
ID = dict(mouth=7162, uptop=455, lowbot=496, stom=474, nose=294, subn=343, ala=7099, inner=7796, outer=7782, uplid=6785, lowlid=7761, nosh=7155)
NOSTRIL = [7155, 7146, 7152, 7153, 7158, 7110, 7126, 7142, 7145, 7147, 7154, 7156, 7090, 7106, 7109, 7111, 7125, 7141, 7143, 7148, 7157, 7083, 7089, 7091, 7105, 7107, 7112, 7124, 7144, 7149, 7151, 7082, 7086, 7092, 7108, 7113, 7115, 7150, 7087, 7093, 7096, 7114, 7094]      # inside her left nostril
LIP = [[509, 7257, 7256, 7255, 7254, 11963, 7253, 7246, 7247, 7248, 10402, 7249, 7250, 10373, 7252, 7251, 7258, 7259, 7260, 513],      # rings of the lips on her left, each from the middle of the upper lip round the corner to the middle of the lower one: two outside the line where they meet, that line, two inside
       [468, 7224, 7221, 7218, 7213, 11955, 7209, 7177, 7176, 7190, 10401, 7188, 7189, 10374, 7203, 7198, 7231, 7237, 7243, 494],
       [474, 7229, 7228, 7227, 7226, 11964, 7225, 7179, 7178, 7193, 10400, 7191, 7192, 10375, 7204, 7197, 7230, 7236, 7242, 493],
       [520, 7267, 7268, 7261, 7262, 11962, 7263, 7181, 7180, 7196, 10399, 7194, 7195, 10376, 7205, 7206, 7266, 7265, 7264, 523],
       [537, 7282, 7283, 7276, 7277, 11961, 7278, 7270, 7269, 7273, 10398, 7271, 7272, 10377, 7274, 7275, 7281, 7280, 7279, 540]]
RING = [6784, 6785, 6790, 6793, 6796, 6799, 6802, 6805, 6808, 6811, 6814, 6817, 6820, 6825, 6828, 6831, 6834, 6837, 6838, 6841, 6844, 6847, 6850, 6853, 6856, 6886]       # front edge of the lid margin
g3 = lambda P, c, r: np.exp(-(((P - c) / r) ** 2).sum(-1))

def mirror(V0): return cKDTree(V0).query(V0 * [-1, 1, 1])[1]

def warp(V):
    """the free-form part of her proportions: smooth, mirrored bumps of 17 mm"""
    o = np.zeros_like(V); near = V[:, 2] > 1.36
    for q in WARP: c, d = q[:3] / 1e3, q[3:] / 1e5; a, b = g3(V[near], c, .017), g3(V[near], c * [-1, 1, 1], .017); o[near] += np.c_[(a - b) * d[0], (a + b) * d[1], (a + b) * d[2]]
    V = V + o; ez, mz = (V[ID["uplid"], 2] + V[ID["lowlid"], 2]) / 2, V[ID["stom"], 2]; hd = smooth(1.44, 1.45, V[:, 2])
    V[:, 0] *= 1 - .020 * hd * np.exp(-((V[:, 2] - mz + .004) / .020) ** 2) * smooth(.030, .045, abs(V[:, 0])); V[:, 2] += .0095 * smooth(ez + .015, ez + .100, V[:, 2])      # a little slimmer beside the mouth, and a taller crown
    return V

def features(V, W):
    """what decides whether it is her: a nose whose wings hang as low as its tip, with open nostrils seen from the front; lips that meet, a thinner upper one, corners tucked in and up a little"""
    p = {k: V[v].copy() for k, v in ID.items()}; no, al, sb, st, mc = p["nose"], p["ala"], p["subn"], p["stom"], p["mouth"]; x, y, z = V.T; ax = abs(x); sg = np.sign(x); front = (y < al[1] + .020) & (z > 1.40); lips = W("lips") > .3; d = np.zeros_like(V); G = lambda c, r: np.where(front, np.exp(-((ax - c[0]) / r[0]) ** 2 - ((y - c[1]) / r[1]) ** 2 - ((z - c[2]) / r[2]) ** 2), 0)
    w = smooth(no[2] + .014, no[2] - .003, z) * smooth(sb[2] - .0115, sb[2] - .0010, z) * smooth(al[0] + .010, al[0] + .001, ax) * smooth(al[1] + .019, al[1] + .006, y) * front; d[:, 2] -= w * np.clip(.0002 + .13 * (y - no[1] - .0010), 0, .0027)      # the underside is turned up at the tip
    k = G([.0128, no[1] + .0078, no[2] + .0030], [.0036, .0055, .0050]); d[:, 0] -= sg * .0010 * k; d[:, 1] += .0008 * k                       # a soft dent between the round tip and the wing
    k = G([.0172, no[1] + .0138, no[2] - .0085], [.0050, .0060, .0050]); d[:, 0] += sg * .0006 * k; d[:, 1] -= .0006 * k; d[:, 1] += .0010 * G([0, no[1], no[2] - .003], [.0065, .0060, .0040])
    nh = p["nosh"]; d[:, 2] += .0012 * np.exp(-(np.linalg.norm(np.c_[ax, y, z] - nh, axis=1) / .0034) ** 4); d[:, 2] -= .0016 * G([nh[0], nh[1] - .0060, nh[2] + .0005], [.0062, .0036, .0050]); d[:, 2] += .0007 * G([nh[0], nh[1] + .0050, nh[2] - .0010], [.0052, .0032, .0040])      # flat nostrils: the rim in front comes down over them
    # mouth
    hw = mc[0]; u = np.clip(ax / hw, 0, 1.4); inx = smooth(1.12, .80, u); d[:, 2] -= .0005 * inx * np.exp(-((z - p["uptop"][2] - .0002) / .0048) ** 2) * front * (y < st[1] + .012)
    lz = st[2] + (mc[2] - st[2]) * u ** 1.6; k = smooth(p["lowbot"][2] - .0075, p["lowbot"][2] + .001, z) * smooth(lz + .0022, lz - .0014, z) * front * smooth(1.05, .35, u) * (y < st[1] + .016); d[:, 1] -= .0028 * k; d[:, 2] += .0006 * k * smooth(p["lowbot"][2], st[2] - .002, z)
    c = G([mc[0] + .0008, mc[1], mc[2]], [.0062, .0140, .0065]); d[:, 2] += .0012 * c; d[:, 1] += .0014 * c * smooth(.0065, .0020, abs(z - mc[2] - .0002))
    V = V + d; L = np.array(LIP); q = V[L[2]]; cx = q[:, 0].max(); f = np.r_[q[:, 0], -q[:, 0]] / cx; wz = np.where(abs(f) > .85, .6, 1.); fz, fy = (np.poly1d(np.polyfit(f, np.r_[q[:, a], q[:, a]], 4, w=wz)) for a in (2, 1))
    for k, (hold, gap, deep) in enumerate(((.40, .0030, -.0022), (.85, .0013, -.0009), (1, -.0004, .0003), (1, -.0005, .0018), (1, -.0004, .0034))):      # closed: both lips run into one line
        for ids, sgn in ((L[k, :12], 1), (L[k, 12:], -1)): f = np.clip(V[ids, 0] / cx, 0, 1.04); e = smooth(1.02, .70, f); t = np.c_[V[ids, 0], fy(f) + deep * (e if k < 2 else 1), fz(f) + sgn * gap * e]; V[ids] += (t - V[ids]) * (hold if k > 1 else hold * (.35 + .65 * smooth(1.05, .75, f)))[..., None] if k < 2 else t - V[ids]
    return V

SLIM = [0, .050, .075, .055, .020, -.008, -.002, .008, .008, 0]      # how much narrower than the base head, from under the chin up to the cheekbones
def slim(V):
    """an oval that tapers from the cheekbones to a small round chin, a slightly smaller mouth, upper lids that touch the iris"""
    p = {k: V[v].copy() for k, v in ID.items()}; ez = (p["uplid"][2] + p["lowlid"][2]) / 2; x, y, z = V.T; ax = abs(x); st, mc = p["stom"], p["mouth"]; V = V.copy()
    k = np.interp(z, ez + np.array([-.150, -.118, -.100, -.085, -.070, -.050, -.035, -.018, .000, .02]), SLIM) * smooth(.006, .040, ax) * smooth(-.015, -.045, y)
    m = np.exp(-((z - st[2]) / .0150) ** 4) * smooth(.044, .026, ax) * (y < mc[1] + .022); V[:, 0] *= (1 - k) * (1 - .085 * m)
    dz = V[:, 2] - st[2]; V[:, 2] -= .03 * dz * np.exp(-(dz / .0165) ** 4) * smooth(.040, .024, ax) * (y < mc[1] + .012)      # calmer, slimmer lips
    c = (p["inner"] + p["outer"]) / 2; u = (ax - c[0]) / (p["outer"][0] - p["inner"][0]) * 2; e = np.exp(-((z - p["uplid"][2]) / .0030) ** 2) * smooth(1.05, .45, abs(u)) * (np.linalg.norm(np.c_[ax, y, z] - c, axis=1) < .024); V[:, 2] -= .0009 * e
    return V

EYEC = np.array([.03164, -.12006, 1.54605])      # centre of her left eyeball
def eyes_open(V):
    """almond eyes: the opening narrower at the outer end, the upper lid higher over the iris, the lower one curved; every point keeps its distance from the eyeball"""
    V = V.copy(); m = mirror(V); rg = V[RING]; a, b = V[ID["inner"], 0] - .0020, rg[:, 0].max(); ez = EYEC[2]
    u0 = np.clip((rg[:, 0] - rg[:, 0].min()) / np.ptp(rg[:, 0]), 0, 1); chord = np.interp(rg[:, 0], [rg[:, 0].min(), b], [rg[rg[:, 0].argmin(), 2], rg[rg[:, 0].argmax(), 2]]); up = rg[:, 2] > chord + .0002
    x1 = rg[:, 0].min() + .0004 + np.ptp(rg[:, 0]) * EYE_W * u0; c0, c1 = ez - .0035, ez + .0008      # heights of the inner and the outer corner
    q = np.sin(np.pi * np.clip(u0, 0, 1) ** .94) ** .74; ql = np.sin(np.pi * np.clip(u0, 0, 1) ** 1.12) ** .85; base = c0 + (c1 - c0) * u0; hi, lo = ez + .0063, ez - .0075; mid = (c0 + c1) / 2
    z1 = np.where(up, base + (hi - mid) * q, base + (lo - mid) * ql); t = np.c_[x1, rg[:, 1], z1]; k = np.linalg.norm(rg - EYEC, axis=1); w = t - EYEC; w[:, 1] = -np.sqrt(np.maximum(k ** 2 - w[:, 0] ** 2 - w[:, 2] ** 2, 1e-8)); d = EYEC + w - rg
    near = np.nonzero((np.linalg.norm(V * [1, 1, 1] - rg.mean(0), axis=1) < .034) & (V[:, 1] < EYEC[1] + .004))[0]; dd, ii = cKDTree(rg).query(V[near], k=6); wt = 1 / (dd + .0006) ** 2; wt /= wt.sum(1, keepdims=True); f = smooth(.0165, .0030, dd[:, 0]); V[near] += (d[ii] * wt[..., None]).sum(1) * f[:, None]
    V[RING] = EYEC + w; V[m[near]] = V[near] * [-1, 1, 1]; V[m[RING]] = V[RING] * [-1, 1, 1]; return V
EYE_W = .875
def refine(V):
    """the last pass: eyes, round wings with a crease, a rounder tip, fuller lips on a calmer line, cheeks carried low"""
    V = eyes_open(V); p = {k: V[v].copy() for k, v in ID.items()}; no, al, sb, st, mc, ut, lb = (p[k] for k in ("nose", "ala", "subn", "stom", "mouth", "uptop", "lowbot")); x, y, z = V.T; ax, sg = abs(x), np.sign(x); front = (y < -.095) & (z > 1.42); G = lambda c, r: np.where(front, np.exp(-((ax - c[0]) / r[0]) ** 2 - ((y - c[1]) / r[1]) ** 2 - ((z - c[2]) / r[2]) ** 2), 0); d = np.zeros_like(V); ez = EYEC[2]
    # nose: wider at the wings, each wing a round lobe with a crease around it; a rounder tip
    w = smooth(no[2] + .012, no[2] - .001, z) * smooth(sb[2] - .008, sb[2] - .001, z) * smooth(.034, .021, ax) * (y < al[1] + .013) * front; d[:, 2] -= .0011 * w; d[:, 0] -= sg * .0006 * w * smooth(.004, .015, ax)
    c = np.array([al[0] - .0030, al[1] - .0020, al[2] + .0024]); q = np.c_[ax, y, z] - c; l = np.sqrt((q[:, 0] / 1.0) ** 2 + (q[:, 1] / 1.0) ** 2 + (q[:, 2] / 1.0) ** 2); out = HR.unit(np.c_[q[:, 0] + .003, q[:, 1] * .6, q[:, 2] * .5]); lat = smooth(c[0] - .006, c[0] - .001, ax) * front
    lobe = np.exp(-(l / .0062) ** 4) * lat; cre = np.exp(-((l - .0098) / .0022) ** 2) * lat * smooth(-.004, .002, q[:, 1] + .5 * q[:, 2]); d += np.c_[sg * out[:, 0], out[:, 1:]] * (.0006 * lobe)[:, None]; d += np.c_[-sg * .75, np.full(len(V), .55), 0 * x] * (.0012 * cre)[:, None]
    k = G([0, no[1], no[2] - .001], [.0085, .009, .0080]); k2 = G([0, no[1] + .004, no[2] - .004], [.0072, .013, .0080]); d[:, 0] += x * .10 * k; d[:, 2] -= .0006 * k + .0022 * k2; d[:, 1] += .0008 * k
    # mouth
    lipz = np.exp(-((z - st[2]) / .0165) ** 4) * smooth(.036, .020, ax) * (y < mc[1] + .012) * front; hw = mc[0]; u = np.clip(ax / hw, 0, 1.3); sag = mc[2] - st[2]
    d[:, 0] += .055 * x * lipz; d[:, 2] += lipz * (-.0019 + .60 * sag * (1 - np.clip(u, 0, 1) ** 1.6) + .0006 * smooth(.5, 1., u))
    line = st[2] + sag * np.clip(u, 0, 1) ** 1.6; e = z - line; inx = smooth(1.05, .55, u) * lipz; d[:, 2] += inx * np.where(e > 0, .03 * e, .02 * np.maximum(e, -.0125)); d[:, 1] += .0016 * lipz
    pk = np.exp(-((z - ut[2]) / .0030) ** 2) * (y < st[1] + .012) * front; d[:, 2] += pk * (.0009 * np.exp(-((ax - .0068) / .0036) ** 2) - .0004 * np.exp(-(ax / .0030) ** 2)); d[:, 1] -= .0006 * pk * np.exp(-((ax - .0060) / .0060) ** 2)
    d[:, 1] -= .0017 * G([0, lb[1] + .004, lb[2] - .0065], [.018, .02, .0060])      # a softer step above the chin
    ph = smooth(ut[2] - .001, ut[2] + .003, z) * smooth(sb[2] + .001, sb[2] - .003, z) * front * (y < sb[1] + .012); d[:, 1] += ph * (.0019 * np.exp(-(ax / .0026) ** 2) - .0010 * np.exp(-((ax - .0056) / .0024) ** 2))
    # cheeks: a small apple in front, soft fullness beside the mouth, a faint fold between them, a shallow hollow under the eye
    n = HR.unit(np.c_[sg * .55, np.full(len(V), -.83), 0 * x]); s_ = .0016 * G([.041, no[1] + .030, no[2] + .003], [.016, .03, .014]) + .0016 * G([.043, mc[1] + .018, mc[2] - .002], [.014, .03, .018]) - .0007 * G([.034, no[1] + .028, ez - .021], [.013, .03, .0045])
    t = np.clip((al[2] - z) / (al[2] - mc[2]), 0, 1.15); fx = al[0] + .0062 + (mc[0] + .0062 - al[0] - .0062) * t ** .8; s_ -= .0009 * np.exp(-((ax - fx) / .0030) ** 2) * smooth(al[2] + .006, al[2] - .004, z) * smooth(mc[2] - .006, mc[2] + .006, z) * front; d += n * s_[:, None]
    V = V + d; L = np.array(LIP); q = V[L[2]]; cx = q[:, 0].max(); f = np.r_[q[:, 0], -q[:, 0]] / cx; wz = np.where(abs(f) > .85, .6, 1.); fz, fy = (np.poly1d(np.polyfit(f, np.r_[q[:, a], q[:, a]], 4, w=wz)) for a in (2, 1))
    for k, gap, deep in ((2, -.0004, .0003), (3, -.0007, .0018), (4, -.0007, .0034)):      # both lips still run into one line
        for ids, sgn in ((L[k, :12], 1), (L[k, 12:], -1)): f = np.clip(V[ids, 0] / cx, 0, 1.04); V[ids] = np.c_[V[ids, 0], fy(f) + deep, fz(f) + sgn * gap * smooth(1.10, .80, f)]
    return V

def calm(V):
    """at rest a small mouth with thinner lips and an upper lip that does not jut out; upper lids with one low crease, over which the skin hangs a little"""
    p = {k: V[v].copy() for k, v in ID.items()}; st, mc, ut, lb, sb = (p[k] for k in ("stom", "mouth", "uptop", "lowbot", "subn")); V = V.copy(); x, y, z = V.T; ax = abs(x); u = np.clip(ax / mc[0], 0, 1.3); near = smooth(mc[1] + .034, mc[1] + .018, y); e = z - st[2] - (mc[2] - st[2]) * np.clip(u, 0, 1) ** 1.6; H, h = ut[2] - st[2], st[2] - lb[2]; k = smooth(1.45, .95, ax / mc[0]) * near; d = np.zeros_like(V)
    d[:, 2] = k * np.where(e > 0, -.13 * np.minimum(e, H) * smooth(sb[2] - .001, ut[2], z), 0.10 * np.minimum(-e, h) * smooth(lb[2] - .015, lb[2] - .001, z)); d[:, 1] = .0016 * k * np.exp(-((e - .0050) / .0058) ** 2) * smooth(1.05, .30, u) - (e > H * .8) * near * smooth(sb[2] + .001, sb[2] - .003, z) * smooth(H * .8, H * 1.2, e) * (.0006 * np.exp(-(ax / .0024) ** 2) - .0004 * np.exp(-((ax - .0050) / .0024) ** 2))
    d[:, 2] += .0012 * np.exp(-((ax - mc[0]) / .0080) ** 2 - ((z - mc[2]) / .0085) ** 2) * near      # the hint of a smile at the corners
    d[:, 0] = -.108 * x * np.exp(-((z - st[2]) / .0185) ** 4) * smooth(.050, .022, ax) * near; V += d
    rg = V[RING]; a, b = rg[rg[:, 0].argmin()], rg[rg[:, 0].argmax()]; up = rg[rg[:, 2] >= a[2] + (rg[:, 0] - a[0]) / (b[0] - a[0]) * (b[2] - a[2]) - 1e-6]; up = up[np.argsort(up[:, 0])]
    for sg in (1, -1):
        q = V * [sg, 1, 1]; i = np.nonzero((np.linalg.norm(q - EYEC, axis=1) < .034) & (np.linalg.norm(q - EYEC, axis=1) > .0172) & (q[:, 1] < EYEC[1] - .008))[0]; zl = np.interp(q[i, 0], up[:, 0], up[:, 2]); dl = np.linalg.norm(q[i][:, None] - up[None], axis=2).min(1); w = (q[i, 2] > zl + .0002) * smooth(a[0] - .001, a[0] + .006, q[i, 0]) * smooth(b[0] + .004, b[0] - .003, q[i, 0]); t = np.array([0, .0012, .0018, .0032, .0045, .0056, .0067, .0082, .012]); V[i, 2] += w * np.interp(dl, t, np.array([0, 0, -.3, -.6, -.6, -.35, -.1, 0, 0]) / 1e3); V[i, 1] += w * np.interp(dl, t, np.array([0, 0, .40, .60, -.35, -.70, -.60, -.35, 0]) / 1e3)
    return V

def oval(V):
    """only the outline: cheeks and jaw corners a little closer together under a soft high cheekbone, the front of the cheek slightly fuller, a shorter chin. Eyes, nose and mouth stay"""
    p = {k: V[v].copy() for k, v in ID.items()}; ez = EYEC[2]; lb = p["lowbot"]; V = V.copy(); x, y, z = V.T; ax, sg = abs(x), np.sign(x); hd = z > 1.36
    k = np.interp(z - ez, [-.112, -.100, -.088, -.076, -.062, -.046, -.030, -.014, .004, .020], [0, .012, .027, .043, .058, .064, .054, .034, .012, 0]) * smooth(.024, .062, ax) * smooth(-.020, -.052, y) * hd
    k = k + np.interp(z - ez, [-.126, -.110, -.097, -.084, -.070, -.054, -.038, -.022], [0, .050, .074, .070, .056, .034, .012, 0]) * smooth(.012, .046, ax) * smooth(-.020, -.056, y) * hd
    d = np.zeros_like(V); d[:, 0] = -x * k; n = HR.unit(np.c_[sg * .60, np.full(len(V), -.80), 0 * x]); G = lambda c, r: np.where(hd, np.exp(-((ax - c[0]) / r[0]) ** 2 - ((y - c[1]) / r[1]) ** 2 - ((z - c[2]) / r[2]) ** 2), 0)
    d += n * (.0021 * G([.056, -.108, ez - .0235], [.014, .030, .0105]) + .0015 * G([.040, -.126, ez - .036], [.014, .03, .013]) - .0011 * G([.056, -.104, ez - .056], [.013, .030, .013]))[:, None]
    near = smooth(-.076, -.068, y) * smooth(-.020, -.030, y) * smooth(ez - .078, ez - .064, z) * smooth(ez + .022, ez + .010, z); d[:, 0] -= sg * np.maximum(ax - .0775, 0) * .42 * near      # ears that lie closer to the head
    ch = 1.4315; up = .0014 * smooth(lb[2] - .003, ch + .006, z) * smooth(ch - .055, ch - .006, z) * smooth(-.058, -.108, y); d[:, 2] += up * hd; return V + d

def sculpt(V, W):
    """Small offsets on the base mesh after the targets. V in metres, W(name) -> vertex group weights."""
    V = V.copy(); mir = mirror(V); V = warp(V); lips = W("lips") > .3; bodyg = W("body") > .5
    st, mc = V[ID["stom"]], V[ID["mouth"]]; hw = mc[0]
    # lips softly closed: the inner edges meet along the lip line
    line = lambda x: st[2] + (mc[2] - st[2]) * np.clip(abs(x) / hw, 0, 1) ** 1.6
    near = lips & (abs(V[:, 0]) < hw * 1.02); up = near & (V[:, 2] >= line(V[:, 0]) - .0006); lo = near & ~up
    f = lambda d, r: np.exp(-(d / r) ** 2); fade = np.clip(1 - (abs(V[:, 0]) / hw) ** 8, 0, 1)
    k = f(V[lo, 2] - line(V[lo, 0]), .0045) * fade[lo]; V[lo, 2] += .0032 * k; V[lo, 1] += .0011 * k; V[up, 2] -= (.0004 * f(V[up, 2] - line(V[up, 0]), .0035) * fade[up])
    # soft cheek pad beside a shallow fold that runs from the wing of the nose to the corner of the mouth
    al = V[ID["ala"]]; n = np.zeros(len(V)); ax = abs(V[:, 0]); t = np.clip((al[2] - V[:, 2]) / (al[2] - mc[2]), 0, 1.15); fx = al[0] + .0045 + (mc[0] + .0050 - al[0] - .0045) * t ** .8
    on = bodyg & (V[:, 1] < al[1] + .035) & (V[:, 2] < al[2] + .012) & (V[:, 2] > mc[2] - .010); n[on] = (.0004 * np.exp(-((ax - fx - .0085) / .0065) ** 2) - .0002 * np.exp(-((ax - fx) / .0032) ** 2))[on] * smooth(al[2] + .012, al[2] - .002, V[on, 2]) * smooth(mc[2] - .010, mc[2] + .001, V[on, 2])
    V[:, 2] += .0003 * bodyg * np.exp(-((ax - hw) / .008) ** 2 - ((V[:, 2] - mc[2]) / .008) ** 2 - ((V[:, 1] - mc[1]) / .014) ** 2)      # the faintest lift at the corners of the mouth
    V += HR.unit(np.c_[np.sign(V[:, 0]) * .55, np.full(len(V), -.83), 0 * n]) * n[:, None]; V = oval(calm(refine(slim(features(V, W)))))
    return (V + V[mir] * [-1, 1, 1]) / 2

class Marks:
    """Landmarks and curves measured on the finished base mesh; everything painted is placed from these."""
    def __init__(s, V, eyeC, R, ear):
        m = mirror(V); s.V, s.eyeC, s.R = V, eyeC, R; s.p = {k: V[v].copy() for k, v in ID.items()}; s.ez = eyeC["L"][2]; s.ring = {}
        for side, ids in (("L", RING), ("R", [m[i] for i in RING])):
            q = V[ids]; a = np.arctan2(q[:, 2] - q[:, 2].mean(), q[:, 0] - q[:, 0].mean()); s.ring[side] = q[np.argsort(a)]
        s.seam = V[sorted(LIP[2], key=lambda v: V[v, 0])].copy(); s.nostril = np.r_[NOSTRIL, m[NOSTRIL]]; s.earF = ear[abs(ear[:, 0]) < np.quantile(abs(ear[:, 0]), .5)][:, 1].min(); s.ear = ear; s.earY = ear[:, 1].min(); s.lobe = ear[ear[:, 0] > 0][ear[ear[:, 0] > 0][:, 2].argmin()]
        s.part = lambda y: .0135 - .0060 * smooth(s.p["nose"][1] + .045, s.p["nose"][1] + .14, y) + .0012 * np.sin(y * 140) + .0006 * np.sin(y * 390 + 1)     # parted more than a centimetre to her left; never ruler-straight
    def hairline(s, P):
        """signed distance-like value, positive inside the hair"""
        x, y, z = abs(P[..., 0]), P[..., 1], P[..., 2]; ez = s.ez
        u = P[..., 0]; top = z - (ez + .0790 - .0485 * np.clip(abs(u - .012 * smooth(.030, .0, x)) / .066, 0, 1.15) ** 1.35 - .0007 * np.sin(u * 190 + 1) - .0005 * np.sin(u * 430) - .0004 * np.sin(u * 910 + 2))
        yl = s.earY - .013 - .010 * smooth(ez + .045, ez + .015, z) + .016 * smooth(ez - .002, ez - .030, z)
        side = np.minimum(y - yl, z - (ez - .036 - .030 * smooth(s.earY + .025, s.earY + .05, y))); side = np.where((x > .045) | (y > s.earY + .02), side, -1); q = np.clip(1 - abs(top - side) / .042, 0, 1); return np.maximum(top, side) + .0105 * q * q * smooth(.030, .050, x)          # rounded over the temples

# ---------------------------------------------------------------- painted skin
class Noise3:
    def __init__(s, seed): s.g = np.random.default_rng(seed).random((64, 64, 64)).astype(np.float32)
    def __call__(s, P, f):
        q = P * f; i = np.floor(q).astype(int); t = (q - i).astype(np.float32); t = t * t * (3 - 2 * t); o = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1): o = o + s.g[(i[:, 0] + a) & 63, (i[:, 1] + b) & 63, (i[:, 2] + c) & 63] * (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
        return o
def fbm(n, P, f, o=4): return sum(n(P + 7.3 * k, f * 2 ** k) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))

def seg_dist(P, Q):
    """distance from points to the closed polyline Q and height above it (z of point minus z of nearest point)"""
    best = np.full(len(P), 9.); dz = np.zeros(len(P))
    for a, b in zip(Q, np.roll(Q, -1, 0)):
        d = b - a; t = np.clip(((P - a) @ d) / (d @ d + 1e-12), 0, 1)[:, None]; r = P - a - d * t; l = np.linalg.norm(r, axis=1); m = l < best; best[m] = l[m]; dz[m] = r[m, 2]
    return best, dz

def lipcurves(M):
    st, mc, ut, lb = M.p["stom"], M.p["mouth"], M.p["uptop"], M.p["lowbot"]; hw = mc[0] + .0012; t = np.array([0, .10, .22, .32, .5, .75, .92, 1.])
    H, h = (ut[2] - st[2]) * .97, (st[2] - lb[2]) * .93; cz = mc[2] - st[2]
    up = np.interp; Zu = np.array([.90, .96, 1.09, 1.10, .93, .52, .16, 0]) * H + cz * t ** 1.6; Zl = -np.array([.885, .885, .88, .86, .75, .45, .16, 0]) * h + cz * t ** 1.6; Zm = cz * t ** 1.6 - .0004 * np.sin(np.pi * np.clip(t * 3, 0, 1))
    return hw, lambda x: st[2] + up(abs(x) / hw, t, Zu), lambda x: st[2] + up(abs(x) / hw, t, Zl), lambda x: st[2] + up(abs(x) / hw, t, Zm)

def paint_skin(pos, M, dens, base=None):
    """pos: (H, W, 3) rest position per texel -> linear colour and a height map in metres. With base (a colour per texel, see skin_her.py) only her features are laid over it."""
    Hh, W = pos.shape[:2]; val = abs(pos).sum(-1) > 1e-5; P = pos[val].astype(float); n1, n2, n3 = Noise3(1), Noise3(2), Noise3(3); x, y, z = P.T; ax = abs(x); p, ez = M.p, M.ez; no = p["nose"]
    front = (y < no[1] + .085) & (z > p["lowbot"][2] - .06); face = np.where(front, 1., 0.); rgb = lambda *c: np.array(c); C = np.tile(rgb(.395, .178, .088), (len(P), 1)); h = np.zeros(len(P)); tint = rgb(1., 1., 1.) if base is None else (np.median(base, 0) / rgb(.395, .178, .088)) ** .8; plain = base is None
    def lay(w, c): nonlocal C; w = np.clip(w, 0, 1)[:, None]; C = C * (1 - w) + np.asarray(c) * tint * w
    big, mid, fine = fbm(n1, P, 38), fbm(n2, P, 160), fbm(n3, P, 700, 2)
    lay(.30 * smooth(.42, .66, big), (.435, .205, .100)); lay(.22 * smooth(.45, .68, fbm(n2, P + 3, 70)), (.340, .135, .065))
    # warmth: cheeks, nose, ears, chin, knuckles
    for sg in (1, -1):
        lay(.50 * g3(P, [sg * .040, no[1] + .030, no[2] + .008], [.022, .03, .017]) * (.55 + .9 * mid), (.415, .098, .060)); lay(.14 * g3(P, [sg * .050, no[1] + .040, ez - .020], [.018, .03, .010]), (.445, .168, .092))
    lay(.36 * g3(P, no, [.014, .018, .011]) * (.6 + .8 * mid), (.410, .105, .062)); lay(.30 * smooth(.066, .078, ax) * (z > ez - .06) * (z < ez + .03), (.43, .150, .084)); lay(.12 * g3(P, p["lowbot"] + [0, 0, -.022], [.014, .02, .010]), (.41, .155, .088))
    lay(.12 * smooth(ez + .022, ez + .045, z) * front, (.450, .215, .105))                                        # forehead a little more golden
    if not plain: C = base.copy()
    # light freckles over the cheekbones and nose
    q = np.random.default_rng(11); fk = np.zeros(len(P)); idx = np.nonzero(front)[0]
    for k in range(620):
        s_ = q.choice([-1, 1]); c0 = np.array([s_ * abs(q.normal(.036, .013)), 0, ez - .017 + q.normal(0, .0075)]) if k < 460 else np.array([q.normal(0, .009), 0, no[2] + abs(q.normal(.006, .009))]) if k < 560 else np.array([q.normal(0, .035), 0, ez + q.normal(-.02, .03)]); r = .00025 + .00042 * q.random() ** 2.0; e_ = q.uniform(.6, 1.5); th_ = q.uniform(0, 3.14); dx_, dz_ = x[idx] - c0[0], z[idx] - c0[2]; near_ = np.nonzero((abs(dx_) < .004) & (abs(dz_) < .004))[0]; a_, b_ = dx_[near_] * np.cos(th_) + dz_[near_] * np.sin(th_), dz_[near_] * np.cos(th_) - dx_[near_] * np.sin(th_); d = (a_ ** 2 * e_ + b_ ** 2 / e_) * (.75 + .7 * mid[idx][near_]); m = d < (3 * r) ** 2
        i_ = idx[near_][m]; fk[i_] = np.maximum(fk[i_], q.uniform(.25, 1) * np.exp(-(d[m] / r ** 2) ** 1.3))
    if plain: lay(.74 * fk, rgb(.215, .098, .050) / tint ** .6)
    # eyes: soft socket tone, crease, lash line, inner corner
    for s, sg in (("L", 1), ("R", -1)):
        m = np.nonzero(np.linalg.norm(P - M.eyeC[s], axis=1) < .036)[0]; q_ = P[m]; d, dz = seg_dist(q_, M.ring[s]); up = q_[:, 2] > M.ring[s][:, 2].mean(); ic = p["inner"] * [sg, 1, 1]; oc = p["outer"] * [sg, 1, 1]; u = np.clip((abs(q_[:, 0]) - ic[0] * sg) / (abs(oc[0]) - abs(ic[0])), -.4, 1.4); w = np.zeros(len(P)); mid_ = np.clip(1.25 * np.sin(np.pi * np.clip(u * .86 + .10, 0, 1)), 0, 1)
        def put(v, c): w[:] = 0; w[m] = v; lay(w, c)
        put(.30 * np.exp(-(d / .0085) ** 2), (.300, .118, .066)); put(.34 * np.exp(-((d - .0075) / .0050) ** 2) * ~up * plain * smooth(1.3, .4, u), (.265, .100, .066)); put(.10 * np.exp(-((d - .013) / .003) ** 2) * ~up * plain, (.47, .205, .12))
        cr = .0013 + .0019 * smooth(-.05, .75, u); mid_ = smooth(-.08, .40, u) * smooth(1.34, 1.02, u); put(.26 * smooth(cr + .0004, cr - .0004, d) * up * mid_, (.300, .128, .082)); crease = np.exp(-((d - cr) / .00036) ** 2) * up * mid_ * (.62 + .38 * smooth(.10, .5, u)); put(.90 * crease, (.082, .034, .027)); put(.30 * np.exp(-((d - cr - .0002) / .0013) ** 2) * up * mid_, (.24, .100, .066)); h[m] -= .00095 * crease; h[m] += .00016 * np.exp(-((d - cr - .0012) / .0008) ** 2) * up * mid_
        put(.97 * np.exp(-(np.maximum(d - .0011 - .0007 * smooth(.25, .85, u), 0) / .00065) ** 2) * up * smooth(-.02, .20, u) * smooth(1.07, .97, u), (.012, .008, .0075)); wing = np.exp(-((q_[:, 2] - oc[2] - .35 * (abs(q_[:, 0]) - abs(oc[0])) - .0002) / np.interp(abs(q_[:, 0]) - abs(oc[0]), [-.004, 0, .0034], [.0006, .0008, .0003])) ** 2) * smooth(-.004, -.001, abs(q_[:, 0]) - abs(oc[0])) * smooth(.0036, .0012, abs(q_[:, 0]) - abs(oc[0])); put(.85 * wing, (.030, .016, .013)); oc_ = smooth(1.0, .84, u); put(.34 * np.exp(-(d / .0016) ** 2) * ~up * oc_, (.24, .095, .062)); put(.66 * np.exp(-((d - .0011) / .0006) ** 2) * ~up * smooth(.05, .65, u) * oc_, (.075, .034, .028)); put(.80 * np.exp(-(d / .0007) ** 2) * ~up * smooth(1.06, .90, u), (.300, .118, .088)); put(.75 * smooth(.88, .99, u) * np.exp(-(d / .0011) ** 2) * ~up, (.36, .150, .100)); put(.35 * g3(q_, ic + [0, 0, -.0002], .0012), (.40, .165, .125))
    # brows: a soft dark layer under the drawn hairs, so that from across a room a line stays and not a dot
    b = brow_field(P, M); lay(.62 * b * smooth(-.12, .46, (ax - brow_curve(M)[0]) / (brow_curve(M)[1] - brow_curve(M)[0])), (.030, .024, .0225)); lay(brow_paint(P, M), (.0115, .0100, .0098))
    # nostrils and the crease behind each wing
    al, sb = p["ala"], p["subn"]; nn_ = np.nonzero(front & (abs(z - sb[2] - .004) < .016) & (ax < .022))[0]; inn = M.nostril; oth = np.setdiff1d(np.nonzero(np.linalg.norm(M.V * [1, 1, 1] - [0, no[1] + .010, sb[2] + .006], axis=1) < .04)[0], inn); w = np.zeros(len(P)); all_ = np.r_[inn, oth]; dd, ii = cKDTree(M.V[all_]).query(P[nn_], k=10); wt = 1 / (dd + .0004) ** 2.2; w[nn_] = smooth(.58, 1.02, ((ii < len(inn)) * wt).sum(1) / wt.sum(1)); ins = w
    for sg in (1, -1):
        nh = p["nosh"] * [sg, 1, 1]; lay(.55 * g3(P, nh + [0, 0, -.0030], [.0062, .0060, .0030]), (.200, .068, .040)); lay(.50 * g3(P, [sg * (al[0] + .0008), al[1] + .0050, al[2] + .0010], [.0020, .0036, .0060]), (.205, .072, .040))
    lay(.30 * g3(P, sb + [0, 0, -.0045], [.0026, .006, .0060]), (.27, .100, .058))
    lay(.94 * np.clip(1.1 * ins, 0, 1), (.105, .034, .024))
    # lips
    full, tint = tint, tint ** .45
    hw, zu, zl, zm = lipcurves(M); on = front & (y < p["mouth"][1] + .012); e = lambda d, s: smooth(-s, s, d); lp = np.where(on, np.minimum(e(zu(x) - z + .0002, .00125), e(z - zl(x) - .0002, .0019)) * e(hw - ax, .0022), 0); up = z > zm(x)
    lay(lp * (.94 + .06 * mid), np.where(up[:, None], rgb(.225, .010, .013), rgb(.232, .011, .014))); lay(.16 * lp * ~up * g3(np.c_[x, 0 * x, z], np.array([0, 0, (zl(np.zeros(1))[0] + zm(np.zeros(1))[0]) / 2 + .0004]), [.0125, 1, .0030]), (.27, .018, .021)); lay(.30 * lp * smooth(.65, 1., ax / hw), (.24, .036, .034));  near_ = np.nonzero(on & (ax < hw + .004) & (abs(z - zm(x)) < .008))[0]; ds = np.full(len(P), 9.); a_ = P[near_] * [1, 1, 1]; a_[:, 0] = abs(a_[:, 0]); ds[near_] = seg_dist(a_, np.r_[M.seam, M.seam[-2:0:-1]])[0]; deep = np.where(on & (ax < hw), smooth(.0008, .0022, y - np.interp(ax, M.seam[:, 0], M.seam[:, 1])) * smooth(.0024, .0012, abs(z - np.interp(ax, M.seam[:, 0], M.seam[:, 2]))), 0); lay(.80 * deep, (.085, .016, .014)); lay(.80 * np.exp(-(ds / .00062) ** 2), (.095, .018, .016)); lay(.38 * lp * np.exp(-(ds / .0016) ** 2), (.170, .026, .025))
    cu = np.clip((ax - hw + .0030) / .0085, 0, 1); lay(.66 * on * (ax > hw - .003) * (ax < hw + .0055) * np.exp(-((z - p["mouth"][2] - .0011 * cu) / (.00095 - .0004 * cu)) ** 2) * (1 - cu ** 2), (.120, .040, .030)); [lay(.30 * on * g3(P, p["mouth"] * [q_, 1, 1] + [q_ * .0015, 0, 0], .0042), (.200, .075, .048)) for q_ in (1, -1)]
    h += lp * .00003 * n3(P * [1, .30, .30], 1100); rim = np.where(on, np.exp(-((z - zu(x) - .0008) / .0010) ** 2) * e(hw - ax, .002), 0); h += .00010 * rim; lay(.10 * rim, (.50, .27, .16))
    # the fold beside the mouth, faint
    tint = full; t_ = np.clip((al[2] - z) / (al[2] - p["mouth"][2]), 0, 1.15); fx = al[0] + .0045 + (p["mouth"][0] + .0050 - al[0] - .0045) * t_ ** .8; fo = np.where(front, np.exp(-((ax - fx) / np.where(ax > fx, .0030, .0016)) ** 2), 0) * smooth(al[2] + .004, al[2] - .004, z) * smooth(p["mouth"][2] - .004, p["mouth"][2] + .008, z); h -= .00028 * fo; lay(.17 * fo, (.255, .098, .058))
    # skin relief
    pore = smooth(.60, .85, n1(P + 1, 1250)); h += plain * (1 - lp) * (.00005 * fine - .00005 * pore * (.4 + .9 * g3(P, no + [0, .012, .010], [.036, .04, .026])) + .00004 * mid); lay(.10 * plain * (1 - lp) * pore * face, (.28, .105, .055)); h += plain * (1 - face) * .00005 * mid
    h += .00020 * fo; C = (C - (.11 * fo)[:, None] * np.array([.255, .098, .058])) / (1 - .11 * fo)[:, None]      # the fold beside the mouth is only just there
    # scalp: rooted black with a fine line where the hair divides
    hl = M.hairline(P); sg_ = np.where(x > M.part(y), 1., -1.); a_ = np.radians(38); strk = np.c_[(ax * np.cos(a_) - z * np.sin(a_)) * 220, (ax * np.sin(a_) + z * np.cos(a_)) * 3000, sg_ * 9 + y * 60]; sc = dens(P) * smooth(.0065, .0130, cKDTree(M.ear).query(P)[0]) * smooth(-.0088, .0046, hl - .0010 + .0040 * np.exp(-((x - M.part(y)) / .0065) ** 2) + .0014 * (n2(P, 300) - .5) + .0016 * (n2(strk, 1) - .5)) ** 1.5; pl = np.exp(-((x - M.part(y)) / .00050) ** 2) * smooth(no[1] + .098, no[1] + .060, y) * (z > ez + .055) * smooth(.30, .62, n2(P, 260))
    sc = sc * (1 - (1 - smooth(.0005, .0075, hl)) * smooth(ez + .062, ez + .046, z) * smooth(M.earY - .004, M.earY - .014, y)); sc = sc * (1 - smooth(ez + .012, ez - .002, z) * smooth(M.earY + .036, M.earY + .026, y)); bare = 1 - smooth(ez + .040, ez + .022, z) * smooth(M.earY + .006, M.earY - .004, y); sc = sc * bare * (1 - .15 * np.exp(-((x - M.part(y)) / .0016) ** 2) * smooth(no[1] + .072, no[1] + .040, y) * (.6 + .4 * mid)); lay(.985 * sc, (.0085, .0075, .0070)); lay(.22 * sc * pl, (.050, .026, .017)); lay(.94 * smooth(.003, .014, hl) * bare, (.014, .010, .009)); lay(.95 * np.exp(-((x - M.part(y)) / .0085) ** 4) * smooth(-.0004, .0022, hl) * (z > ez + .055), (.0085, .0075, .0070))      # no skin shows where the parting begins
    sb = smooth(ez - .040, ez - .010, z) * smooth(ez + .030, ez + .010, z) * smooth(M.earY - .017, M.earY - .006, y) * smooth(M.earY + .006, M.earY + .001, y) * (.45 + .9 * n2(P * [1, 1, .22], 1500)); lay(.76 * np.clip(sb, 0, 1), (.030, .019, .014))      # short soft hair in front of the ear, fading downward; under the hair the scalp is as dark as the hair
    # hands, feet: nails and knuckles keep it simple: slightly rosier ends
    out, H_ = np.zeros((Hh, W, 3)), np.zeros((Hh, W)); out[val] = C; H_[val] = h
    ro = .56 + .03 * mid; ro = ro + (.60 - ro) * np.clip(g3(P, [.045, no[1] + .035, ez - .025], [.022, .04, .020]) + g3(P, [-.045, no[1] + .035, ez - .025], [.022, .04, .020]), 0, 1); oil = np.clip(g3(P, no + [0, .010, .008], [.013, .03, .024]) + .8 * g3(P, [0, no[1] + .03, ez + .042], [.034, .05, .018]) + .5 * g3(P, p["lowbot"] + [0, 0, -.018], [.014, .03, .010]), 0, 1); ro = ro - .060 * oil; ro = np.where(lp > .3, .60, ro); ro = ro + (.95 - ro) * np.clip(1.5 * sc, 0, 1) + .05 * (pore - .3) * (1 - lp); Q_ = np.full((Hh, W), .56); Q_[val] = ro
    return out, H_, val, Q_

def height_to_normal(H, pos, val, k=1.):
    dx = lambda a: (np.roll(a, -1, 1) - np.roll(a, 1, 1)) / 2; dy = lambda a: (np.roll(a, -1, 0) - np.roll(a, 1, 0)) / 2
    lu, lv = np.linalg.norm(dx(pos), axis=-1), np.linalg.norm(dy(pos), axis=-1); ok = val & (lu < .004) & (lv < .004) & (lu > 1e-6) & (lv > 1e-6)
    for a, s in ((1, 1), (1, -1), (0, 1), (0, -1)): ok &= np.roll(val, s, a)
    n = np.zeros((*H.shape, 3)); n[..., 2] = 1; n[ok, 0] = -(dx(H)[ok] / lu[ok]).clip(-1.2, 1.2) * k; n[ok, 1] = -(dy(H)[ok] / lv[ok]).clip(-1.2, 1.2) * k; return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5

# ---------------------------------------------------------------- brows and lashes
def brow_curve(M):
    x0, x1 = M.p["inner"][0] - .0030, M.p["outer"][0] + .0070; lid = M.p["uplid"][2]; k = np.array([-.10, 0, .12, .33, .50, .66, .84, 1.0, 1.1])
    H_ = PchipInterpolator(k, np.array([16, 23, 32, 38, 36, 30, 21, 13, 8]) / 1e4); Z_ = PchipInterpolator(k, np.array([157, 158, 161, 170, 179, 184, 181, 169, 160]) / 1e4)      # half the width and the middle line: widest at a third, a gentle arch at two thirds, a faint tail
    return x0, x1, lambda u: lid + Z_(np.clip(u, -.1, 1.1)), lambda u: H_(np.clip(u, -.1, 1.1))
def brow_field(P, M):
    x0, x1, zc, half = brow_curve(M); u = (abs(P[:, 0]) - x0) / (x1 - x0); d = abs(P[:, 2] - zc(u)); hf = half(u).clip(1e-5); return np.where((u > -.10) & (u < 1.08) & (P[:, 1] < M.p["nose"][1] + .066), np.exp(-(d / hf / np.where(P[:, 2] < zc(u), 1.12, .98)) ** 1.9) * smooth(1.08, .80, u) * smooth(-.10, .16, u), 0)
def brow_comb(u, t):
    """which way a hair grows at the share u of the brow, t: -1 lower edge, 1 upper edge -> (outward, up)"""
    a = np.radians(np.interp(u, [-.1, 0, .12, .30, .60, 1], [70, 62, 48, 28, 6, -20]) - 16 * t * smooth(.05, .35, u)); return np.cos(a), np.sin(a)
def brow_hairs(M, sg, n, seed):
    """roots and shares for single hairs: dense at the inner third, thin toward both ends"""
    r = np.random.default_rng(seed); x0, x1, zc, half = brow_curve(M); u = r.uniform(-.08 if n > 200 else .10, 1.02, 6 * n); u = u[r.random(6 * n) < np.interp(u, [-.05, .06, .20, .40, .65, .88, 1.02], [.10, .34, .78, 1., .84, .60, .20])][:n]; t = np.clip(r.normal(0, .52, len(u)), -1.05, 1.0); return r, u, t, x0 + u * (x1 - x0) + r.normal(0, .0007, len(u)) * smooth(.25, .0, u), zc(u) + t * half(u) - .0008 * smooth(.3, .0, u)
def brow_paint(P, M):
    """drawn hairs a fifth of a millimetre wide on almost bare skin: how much of the skin each texel hides"""
    out = np.zeros(len(P))
    for sg in (1, -1):
        i = np.nonzero((P[:, 0] * sg > .008) & (P[:, 0] * sg < .058) & (abs(P[:, 2] - M.p["uplid"][2] - .017) < .012) & (P[:, 1] < M.p["nose"][1] + .066))[0]; q = np.c_[P[i, 0] * sg, P[i, 2]]; tr = cKDTree(q); r, u, t, x, z = brow_hairs(M, sg, 780, 50 + sg); a_ = r.normal(0, .30, len(u)); c, s = brow_comb(u, t); c, s = c * np.cos(a_) - s * np.sin(a_), s * np.cos(a_) + c * np.sin(a_); keep = np.ones(len(i))
        for j in range(len(u)):
            L = r.uniform(.0026, .0076) * (1 - .30 * smooth(.6, 1, u[j])); w = r.uniform(.00010, .00017); bend = r.normal(-.10, .10) * L; m = np.array(tr.query_ball_point([x[j] + c[j] * L / 2, z[j] + s[j] * L / 2], L * .62), int)
            if not len(m): continue
            e = q[m] - [x[j], z[j]]; a = (e @ [c[j], s[j]]) / L; b = e @ [-s[j], c[j]] - bend * a * a; al = np.exp(-(b / (w * (1 - .55 * np.clip(a, 0, 1)))) ** 2) * smooth(-.04, .06, a) * smooth(1.02, .55, a) * r.uniform(.18, .56) * (.16 + .84 * smooth(-.06, .36, u[j])); keep[m] *= 1 - al
        out[i] = np.maximum(out[i], 1 - keep)
    return out
def brows(SF, DV, M, rng, n=190):
    x0, x1, zc, half = brow_curve(M); fr = np.nonzero(DV[:, 1] < M.p["nose"][1] + .075)[0]; tr = cKDTree(DV[fr][:, [0, 2]]); P, U, T_ = [], [], []
    for sg in (1, -1): r, u, t, x, z = brow_hairs(M, sg, n // 2, 80 + sg); d, i = tr.query(np.c_[sg * x, z], k=3); w = 1 / (d + 1e-5); P.append(np.c_[sg * x, (DV[fr][i][..., 1] * w).sum(1) / w.sum(1), z]); U.append(u); T_.append(t)
    P, u, t = np.concatenate(P), np.concatenate(U), np.concatenate(T_); n = len(P); N = SF.N[SF.tree.query(P)[1]]; wild = rng.normal(0, .36, n)
    def comb(p, n_): v = (abs(p[:, 0]) - x0) / (x1 - x0); c, s = brow_comb(v, ((p[:, 2] - zc(v)) / half(v)).clip(-1, 1)); return np.c_[np.sign(p[:, 0]) * c, 0 * v, s + wild]
    return HR.grow(SF, P, N, comb, rng.uniform(.0026, .0068, n) * (1 - .30 * smooth(.6, 1, u)), pts=5, lift=.10, stiff=.40, minh=.00030, frizz=.05)
def lashes(M, rng):
    out = []
    for s, sg in (("L", 1), ("R", -1)):
        q = M.ring[s]; c = M.eyeC[s]; zc = q[:, 2].mean()
        for up in (1,):       # the lower lashes are only painted
            e = q[(q[:, 2] > zc) if up else (q[:, 2] <= zc)]; e = e[np.argsort(e[:, 0])]; fy, fz = (np.poly1d(np.polyfit(e[:, 0], e[:, k], 4)) for k in (1, 2)); n = 120 if up else 46; g_ = np.random.default_rng(up + (sg > 0)); q_ = g_.random(n) ** .80; x = np.where(sg > 0, e[0, 0] + .0044 + q_ * (e[-1, 0] - e[0, 0] - .0042), e[-1, 0] - .0044 - q_ * (e[-1, 0] - e[0, 0] - .0042)); ct = np.sort(g_.uniform(x.min(), x.max(), 19)); near_ = ct[abs(x[:, None] - ct).argmin(1)]; x = np.sort(x + (near_ - x) * .45); near_ = ct[abs(x[:, None] - ct).argmin(1)]; a = (x - c[0]) / .015
            r = np.c_[x, fy(x) - .0002, fz(x) - .00012]; fw = HR.unit(np.c_[a * .75 + sg * .28, np.full(n, -1.), np.full(n, -.34 if up else -.50)] + rng.normal(0, .13, (n, 3))); fw[:, 0] += (near_ - x) / .0035; L = .0050 * rng.uniform(.40, 1.10, n) * (.70 + .36 * np.clip(a * sg + .15, -1, 1)) * (.55 + .45 * smooth(-.75, -.10, a * sg)); t = np.linspace(0, 1, 4)      # they stand in small tufts, longer toward the outer corner
            out.append((f"lash.{up}.{s}", r[:, None] + fw[:, None] * (L[:, None] * t)[..., None] + np.array([0, 0, .10 if up else -.1]) * (L[:, None] * t ** 2.2)[..., None], .00016 if up else .00013, (.003, .0026, .0026), .05, f"orbicularis0{3 if up else 4}.{s}"))
    return out

# ---------------------------------------------------------------- hair cards
COLS = 10; BRAID = 8; ONE = 9
def strand_atlas(path, S=1024):
    """Columns of drawn strands. 0-1 dense, 2-3 medium, 4-5 locks that run to a point, 6-7 a few hairs, 8 closed (for the braids), 9 one single hair. Colour is a near-black streak map, alpha the coverage."""
    r = np.random.default_rng(3); cw = S // 8; A = np.zeros((S, cw * COLS), np.float32); G = np.zeros((S, cw * COLS), np.float32); y = np.arange(S); v = y / S
    for c in range(BRAID):
        n = [150, 140, 112, 100, 92, 74, 17, 8][c]; pinch_ = [.12, .16, .14, .20, .38, .55, .40, .4][c]; amp = [4, 5, 7, 8, 5, 5, 6, 7][c]; ends = [.16, .26, .56, .66, .62, .66, .5, .4][c]
        for k in range(n):
            st_ = r.beta(1, 1.7) * [0, 0, 0, .02, .02, .04, .10, .10][c]; q = r.uniform(.05, .95) if c < 2 else np.clip(r.normal(.5, .24), .06, .94) if c < 6 else np.clip(r.normal(.5, .2), .06, .94); x0 = q * cw; edge = abs(q - .5) * 2; tip = .5 + r.normal(0, .05); x = cw * tip + (x0 - cw * tip) * (1 - pinch_ * smooth(.30 if c in (4, 5) else .45, 1., v) ** 1.2) + amp * np.sin(v * r.uniform(2, 6) + r.uniform(0, 6.3)) * v + r.normal(0, .5)
            end = 1 - ends * (r.beta(1., 1.9) * .75 + .25 * edge); w = (r.uniform(.8, 1.7) if c < 6 else r.uniform(1.5, 2.6)) * (1 - smooth(end - .28, end, v) * .72); br = r.uniform(.45, 1.35); on = smooth(end, end - .05, v) * smooth(st_ - .005, st_ + [0, .02, .03, .04, .05, .06, .06, .06][c], v)      # they start as softly as they end
            for d in range(-2, 3):
                xi = np.floor(x).astype(int) + d; cov = np.clip(w / 2 + .5 - abs(xi + .5 - x), 0, 1) * on; ok = (xi >= 1) & (xi < cw - 1) & (cov > 0); yi, xj = y[ok], xi[ok] + c * cw; cv = cov[ok]; G[yi, xj] = G[yi, xj] * (1 - cv) + br * cv; A[yi, xj] = np.maximum(A[yi, xj], cv)
    for k in range(230): x0 = r.uniform(0, cw); x = (x0 + r.uniform(.5, 3) * np.sin(v * r.uniform(3, 9) + r.uniform(0, 6.3))) % cw; xi = np.floor(x).astype(int); br = r.uniform(.35, 1.45); [G.__setitem__((y, (xi + d) % cw + cw * BRAID), br * (1 - .25 * abs(d))) for d in (-1, 0, 1)]
    b_ = np.s_[:, cw * BRAID:cw * ONE]; q = G[b_]; q[q == 0] = .5; G[b_] = .86 * q * (.35 + .65 * smooth(0, .45, np.arange(cw) / cw)); A[b_] = 1          # darker toward its left edge: the underside of a plait
    x = np.arange(cw) + .5; w = 5.2 * smooth(0, .10, v) * (1 - .86 * smooth(.35, 1, v)); A[:, cw * ONE:] = np.clip(w[:, None] / 2 + .5 - abs(x[None] - cw / 2 - 3 * np.sin(v * 5)[:, None]), 0, 1) * (v < .985)[:, None]; G[:, cw * ONE:] = .8
    far = gaussian_filter(np.where(A > .05, G, 0), 2.5) / gaussian_filter((A > .05).astype(np.float32), 2.5).clip(1e-3); G = np.where(A > .3, G, far.clip(.4, 1.2)); col = np.clip(G[..., None] * np.array([.0070, .0067, .0065]), 0, 1); s = np.where(col <= .0031308, col * 12.92, 1.055 * col ** (1 / 2.4) - .055)
    Image.fromarray(np.dstack([s * 255, A * 255]).round().astype(np.uint8), "RGBA").save(path); return path

def resample(S, k):
    """even arc-length spacing"""
    n, m, _ = S.shape; seg = np.linalg.norm(np.diff(S, axis=1), axis=2).clip(1e-9); a = np.c_[np.zeros(n), np.cumsum(seg, 1)]; x = np.linspace(0, 1, k)[None] * a[:, -1:]; i = (x[..., None] >= a[:, None, 1:-1]).sum(-1); r = np.arange(n)[:, None]; f = ((x - a[r, i]) / seg[r, i])[..., None].clip(0, 1); return S[r, i] * (1 - f) + S[r, i + 1] * f

def along(S, u):
    """points at the shares u of each strand's length"""
    a = np.c_[np.zeros(len(S)), np.cumsum(np.linalg.norm(np.diff(S, axis=1), axis=2), 1)]; return np.stack([PchipInterpolator(a_ + np.arange(len(a_)) * 1e-9, q)(u * a_[-1]) for q, a_ in zip(S, a)])

def spacing(k):
    """where the points of a long strand lie: half of them on the first third, over the head"""
    a = int(k * .56); return np.r_[np.linspace(0, 1, a) ** 1.12 * .31, np.linspace(.31, 1, k - a + 1)[1:]]

def relax(S, it=1):
    for _ in range(it): S[:, 1:-1] = (S[:, :-2] + 2 * S[:, 1:-1] + S[:, 2:]) / 4
    return S

class Dome:
    """The head as a smooth radius for every direction from its centre, so hair can be laid at an exact height without bumps, steps or valleys."""
    def __init__(s, V, c, ears):
        s.c = c; pick = np.random.default_rng(1).permutation(len(V))[:9000]; V, ears = V[pick], ears[pick]; d = V - c; r = np.linalg.norm(d, axis=1); u = d / r[:, None]; k = (V[:, 2] > c[2] - .10); s.fields = []
        for m, wide in ((k & ~ears, 0), (k, 1)):
            t = cKDTree(u[m]); rr = r[m]
            if wide: rr = np.r_[rr, 0][t.query(u[m], k=40, distance_upper_bound=.06)[1]].max(1)
            g = HR.unit(np.random.default_rng(0).normal(size=(4000, 3))); g = g[g[:, 2] > -.75]; j = t.query_ball_point(g, .11); dd, jj = t.query(g, k=6)
            v = np.array([np.average(rr[i], weights=np.exp(-(np.linalg.norm(u[m][i] - q, axis=1) / .045) ** 2) + 1e-9) if len(i) > 5 else rr[jn].mean() for q, i, jn in zip(g, j, jj)]); s.fields.append((cKDTree(g), v))
    def r(s, P, ears=False):
        d = P - s.c; u = HR.unit(d); t, v = s.fields[int(ears)]; q, i = t.query(u, k=8); w = np.exp(-(q / .035) ** 2) + 1e-9; return (v[i] * w).sum(-1) / w.sum(-1)
    def lay(s, S, h, w=1., ears=False):
        """moves points to height h above the head (w: how strongly)"""
        q = S.reshape(-1, 3); u = HR.unit(q - s.c); goal = s.c + u * (s.r(q, ears) + np.broadcast_to(h, S.shape[:-1]).ravel())[:, None]; w = np.broadcast_to(w, S.shape[:-1]).ravel()[:, None]; return (q + (goal - q) * w).reshape(S.shape)
    def at(s, az, z, h=0., ears=False):
        """point in direction az (0 = front, + = her left) at world height z"""
        az, z = np.broadcast_arrays(np.asarray(az, float), np.asarray(z, float)); r = np.full(az.shape, .09)
        for _ in range(12): sl = ((z - s.c[2]) / r).clip(-.97, .97); cl = np.sqrt(1 - sl ** 2); P = s.c + np.stack([np.sin(az) * cl, -np.cos(az) * cl, sl], -1) * r[..., None]; r = .5 * r + .5 * (s.r(P.reshape(-1, 3), ears).reshape(az.shape) + h)
        return P

PTS = 37      # points along a long strand
def style(DV, DF, tc, tn, M, headC, notear, rng, k=1.):
    """Long loose hair from a soft centre parting: it falls past the temples and over the ears, the front half over the shoulders to the chest, the rest down the back.
    Returns groups of (name, points, width, atlas columns, brightness) and the two thin braids."""
    ez = M.ez; no = M.p["nose"]; mz = M.p["stom"][2]; hx, hy, hz = DV.T; hd = M.hairline(DV); base = HR.Surf(DV, DF, np.ones(len(DV))); S0 = HR.Surf(DV, DF, np.where((hy < headC[1] + .010) & (hz > ez - .012), smooth(.002, .016, hd), smooth(-.001, .009, hd)) * notear); both = HR.Surf(DV, DF, np.ones(len(DV))); both.V, both.N = np.r_[DV, tc], np.r_[base.N, tn]; both.tree = cKDTree(both.V); out = []; cx, cy, cz = headC
    dome = Dome(DV, headC, ~notear.astype(bool)); top_ = np.nonzero(hz > ez + .05)[0]; ttr = cKDTree(DV[top_][:, :2]); shz = tc[(abs(tc[:, 0]) > .06) & (abs(tc[:, 0]) < .11)][:, 2].max(); y_ = np.linspace(no[1], no[1] + .10, 400); T = np.linspace(0, 1, 16)
    def ontop(x, y): d, i = ttr.query(np.c_[x, y], k=3); w = 1 / (d + 1e-5); return np.c_[x, y, (DV[top_][i][..., 2] * w).sum(1) / w.sum(1)]
    hl0 = y_[np.nonzero(M.hairline(ontop(M.part(y_), y_)) > 0)[0][0]]; pe = hl0 + .092          # front hairline at the parting, and where the parting has closed again at the crown
    fine = cKDTree(HR.unit(DV - headC)); fr_ = np.linalg.norm(DV - headC, axis=1)
    def clear(S, h):     # never under the real scalp, whose shape is a little sharper than the dome
        d = S - headC; l = np.linalg.norm(d, axis=-1); u = d / l[..., None]; q, i = fine.query(u.reshape(-1, 3), k=12); w = np.exp(-(q / (.55 * q[:, -1:] + 1e-6)) ** 2); g = ((fr_[i] * w).sum(1) / w.sum(1)).reshape(l.shape) + .0003; return headC + u * np.where(S[..., 2] > ez + .015, np.maximum(l, g + h), l)[..., None]
    def low(S, more=.0003):
        """over the crown no strand stands higher above the scalp than its neighbours do on the whole: the outline stays closed and round"""
        d = S - headC; l = np.linalg.norm(d, axis=-1); u = d / l[..., None]; q, i = fine.query(u.reshape(-1, 3), k=6); w = 1 / (q + 2e-3) ** 2; h = l - ((fr_[i] * w).sum(1) / w.sum(1)).reshape(l.shape)
        a = S[..., 2] > ez + .020; tr = cKDTree(u[a]); lim = np.full(l.shape, 9.); lim[a] = np.quantile(h[a][tr.query(u[a], k=260)[1]], .40, axis=1) + more; x = np.maximum(h - lim, 0) * smooth(ez + .025, ez + .050, S[..., 2]); x = np.minimum(x, gaussian_filter(np.maximum(x, np.r_['1', x[:, 1:], x[:, -1:]]), (0, .8), mode='nearest')); return S - u * x[..., None]
    def even(S, h):
        """like clear, but the whole strand is lifted in one soft curve instead of point by point"""
        d = S - headC; l = np.linalg.norm(d, axis=-1); up = np.linalg.norm(clear(S, h) - headC, axis=-1) - l; g = up.copy()
        for q in range(1, 4): g[:, q:] = np.maximum(g[:, q:], up[:, :-q]); g[:, :-q] = np.maximum(g[:, :-q], up[:, q:])
        g = gaussian_filter(g, (0, 1.8), mode='nearest'); g[:, 0] = up[:, 0]; w = smooth(ez + .015, ez + .030, S[..., 2]); return headC + d * (1 + (up * (1 - w) + np.maximum(g, up * .6) * w) / l)[..., None]
    unit = HR.unit; arc = lambda S: np.c_[np.zeros(len(S)), np.cumsum(np.linalg.norm(np.diff(S, axis=1), axis=2), 1)]
    def crown(P):      # hair that lifts at the crown and lies in broad uneven locks, not a cap
        a = np.arctan2(P[..., 0], -(P[..., 1] - cy)); up_ = smooth(ez + .045, ez + .092, P[..., 2]); off = np.maximum(smooth(-.012, .030, abs(P[..., 0] - M.part(P[..., 1]))), smooth(pe - .050, pe, P[..., 1]))
        return up_ * off * (.0010 * smooth(cy - .100, cy + .040, P[..., 1]) + .0007 * np.sin(a * 4.3 + 1.1) + .0003 * np.sin(a * 9.7 + 2.))
    def volume(P): d = abs(P[..., 0] - M.part(P[..., 1])); op = 1 - smooth(pe - .030, pe + .010, P[..., 1]); return (.0108 + .0056 * np.maximum(smooth(-.050, .036, d), 1 - op) * smooth(ez - .085, ez + .010, P[..., 2])) * (1 - .28 * smooth(cy + .010, cy - .080, P[..., 1]) * smooth(.004, .02, d)) + .0008 * smooth(cy - .01, cy + .06, P[..., 1]) + .0060 * np.exp(-((abs(P[..., 0]) - .056) / .028) ** 2) * smooth(ez + .000, ez + .060, P[..., 2]) * smooth(cy + .075, cy + .020, P[..., 1]) + crown(P)      # rounder over the temples: hair stands off the head there
    def fall(P, sd, lay, az, L, front, spread, h1=.0125, zE=None, pts=26, over=None):
        """one combed path per root: sideways off the parting and round the head to direction az (0 = front, pi = back) at the height of the mouth, then straight down, over the shoulder or down the back"""
        n = len(P); zE = np.full(n, mz + .004) if zE is None else zE; t = T[None, :, None]; a = unit(P - headC); E = dome.at(sd * az, zE, .004, True); g = unit(E - headC); el = np.arcsin(a[:, 2].clip(-1, 1)); near = smooth(.050, .012, abs(P[:, 0] - M.part(P[:, 1]))) * smooth(ez + .045, ez + .062, P[:, 2]); ec = np.maximum(.60, .72 * el + .10); m = unit(a + g); c = np.c_[np.sin(az * .93) * np.cos(ec) * sd, -np.cos(az * .93) * np.cos(ec), np.sin(ec)]; c = unit(c * near[:, None] + m * (1 - near)[:, None])
        S = headC + unit(a[:, None] * (1 - t) ** 2 + c[:, None] * 2 * t * (1 - t) + g[:, None] * t ** 2) * .1; S = dome.lay(S, 0., 1., True); S[:, 0] = P; S = resample(relax(S, 3), 16); r = arc(S); S = dome.lay(S, volume(S) * (.20 + .80 * lay[:, None] * (1 - .66 * smooth(ez + .025, ez + .065, S[..., 2]))) * smooth(-.006, .013, r), smooth(0, .006, r), True); S = even(S, .0014 + .0045 * lay[:, None] * smooth(0, .015, r))
        x = S[:, -1].copy(); d = unit(S[:, -1] - S[:, -3]); q = [x]; st = (L / 25)[:, None]; tx = np.where(front, .064 + .064 * spread, .112 * spread + .002); mh = np.where(front, .0035, .0050) + h1 * lay; s = sd; ty = cy - .068 + .084 * ((az - np.radians(97)) / .66).clip(0, 1.1)      # in front the locks lie side by side from the cheek to the back of the shoulder
        for j in range(25):
            ax = x[:, 0] * s; low = smooth(shz + .045, shz - .010, x[:, 2]); f = np.c_[s * np.clip((tx - ax) * 13, -.55, .55) * low, np.where(front, np.clip((ty - x[:, 1]) * 14, -.80, .40) * smooth(mz + .020, shz + .020, x[:, 2]) - .85 * smooth(shz + .040, shz + .004, x[:, 2]) * smooth(cy - .082, cy - .030, x[:, 1]), 1.7 * smooth(shz + .060, shz, x[:, 2]) * smooth(cy + .075, cy + .030, x[:, 1])), np.full(n, -1.)]
            d = unit(d * .5 + unit(f) * .5); x, nn = both.push_out(x + d * st, mh); d = unit(d - nn * np.minimum((d * nn).sum(1), 0)[:, None] * .9); q.append(x)
        H = np.stack(q[1:], 1); S = np.concatenate([S, H], 1); i0 = 15
        rho = np.linalg.norm(S[..., :2] - [cx, cy], axis=2); g = rho.copy()
        for j in range(8, S.shape[1]): g[:, j] = np.maximum(rho[:, j], g[:, j - 1] - .13 * np.maximum(S[:, j - 1, 2] - S[:, j, 2], 0)) if j < 40 else rho[:, j]
        for j in range(15, 6, -1): g[:, j] = np.maximum(g[:, j], g[:, j + 1] - .22 * np.maximum(S[:, j, 2] - S[:, j + 1, 2], 0) - .002)
        g = np.maximum(rho, gaussian_filter(g, (0, 1.6), mode='nearest')); mix_ = smooth(ez + .062, ez + .040, S[..., 2]); S[..., :2] = [cx, cy] + (S[..., :2] - [cx, cy]) * (1 + (g / rho - 1) * mix_)[..., None]
        ax = abs(S[..., 0]); S[..., 0] = np.sign(S[..., 0]) * (ax - .60 * np.maximum(ax - .087, 0) * smooth(ez - .125, ez - .060, S[..., 2]))      # it presses the ears a little flatter
        inn = .0770 + .010 * spread[:, None] - .0100 * smooth(ez - .045, ez - .085, S[..., 2]) - .0100 * smooth(mz - .010, shz - .050, S[..., 2]); cl = smooth(ez + .030, ez - .004, S[..., 2]) * (S[..., 1] < cy) * smooth(shz - .060, shz - .010, S[..., 2]); ax = S[..., 0] * s[:, None]; S[..., 0] = np.where((ax < inn * cl) & (cl > .01), inn * cl, ax) * s[:, None]       # the face and the throat stay clear
        S = behind(S); S = widen(S, spread, s)
        for _ in range(4): S[:, i0 - 5:] = np.concatenate([S[:, i0 - 5:i0 - 4], (S[:, i0 - 5:-2] + 2 * S[:, i0 - 4:-1] + S[:, i0 - 3:]) / 4, S[:, -1:]], 1)
        for _ in range(7): S[:, 2:14] = (S[:, 1:13] + 2 * S[:, 2:14] + S[:, 3:15]) / 4
        return along(S, spacing(pts))      # closer together over the crown, so its outline is round
    ch_ = (tn[:, 1] < -.15) & (tc[:, 1] < cy + .03); ctr = cKDTree(tc[ch_][:, [0, 2]])
    def chest(x, z): d, i = ctr.query(np.c_[x, z], k=6); w = np.exp(-(d / .012) ** 2) + 1e-6; return np.where(z < tc[ch_][:, 2].max() + .004, (tc[ch_][i][..., 1] * w).sum(1) / w.sum(1), 9.)      # how far forward the robe is there
    def veil(P, sd, lay, u, zt, pts=PTS):
        """the loose hair in front of the shoulder: from the parting over the side of the head, down close behind the ear, then forward past the neck and over the collarbone to the chest. The cheek, the sideburn and the front half of the ear stay free. u: 0 innermost, 1 outermost"""
        m = len(P); out_ = np.empty((m, pts, 3)); j_ = rng.normal(0, 1, (m, 3))
        for q in range(m):
            a = np.radians(99 + 22 * u[q] + 1.2 * j_[q, 0]); zz = ez + np.array([.098, .088, .074, .058, .040, .022]); k = np.array([.52, .64, .76, .87, .95, 1.]); k = k[zz < P[q, 2] - .010]; zz = zz[-len(k):]; N_ = dome.at(sd[q] * a * k, zz, .008 + .006 * lay[q], True)
            z_ = np.array([-.004, -.022, -.040, -.058, -.078, -.105, -.140, -.175, -.215, -.260, -.310, -.360, -.420]); x_ = np.interp(z_, [-.36, -.26, -.16, -.105, -.075, -.055, -.035, -.015, 0], np.array([.0470, .0560, .0640, .0680, .0725, .0785, .0860, .0885, .0860])) + u[q] * np.interp(z_, [-.36, -.16, -.105, -.075, -.03, 0], [.078, .056, .044, .036, .018, .011]) + (.0014 + .0030 * smooth(-.02, -.12, z_)) * j_[q, 1] + .0040 * np.sin(z_ * (17 + 6 * j_[q, 0]) + 3 * j_[q, 2]) * smooth(-.05, -.12, z_) + .004 * lay[q]
            y_ = M.earY + (.0115 if sd[q] > 0 else .0078) + .0065 * smooth(-.026, -.046, z_) + .034 * max(u[q], 0) ** .8 - (.030 + .024 * max(u[q], 0) ** .8) * (smooth(-.030, -.150, z_) if sd[q] > 0 else smooth(-.022, -.125, z_)) + .0030 * j_[q, 2] * smooth(.004, -.05, z_); y_ = np.minimum(y_, chest(sd[q] * x_, ez + z_) - .004 - .009 * lay[q]); y_ = np.minimum(y_, gaussian_filter1d(y_, 1.)); W = np.c_[sd[q] * x_, y_, ez + z_]; W = both.push_out(W, np.where(z_ < -.09, .006 + .011 * lay[q], .0052 + .002 * lay[q]))[0]; W = W[np.r_[True, np.diff(W[:, 2]) < 0]]
            C = np.r_[P[q][None], N_, W]; b_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; f = PchipInterpolator(b_, C)(np.linspace(0, b_[-1], 260)); f = np.r_[f[:1], gaussian_filter(f, (15, 0), mode='nearest')[1:]]; e = np.nonzero(f[:, 2] < zt[q])[0]; f = f[:e[0] if len(e) else 260]
            a_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(f, axis=0), axis=1))]; g_ = spacing(pts) * a_[-1]; out_[q] = np.stack([np.interp(g_, a_, f[:, c]) for c in range(3)], 1)
        return clear(out_, .0014 + .0045 * lay[:, None] * smooth(0, .015, arc(out_)))
    eb = np.array([M.earY + .024, M.ear[:, 2].min(), M.ear[:, 2].max()])      # the back edge of the ear, its lobe and its top
    print('## ear mm from the eye', ((eb[1:] - ez) * 1e3).round(1), 'shoulder', round((shz - ez) * 1e3, 1), 'hairline', round((np.interp(hl0, y_, ontop(M.part(y_), y_)[:, 2]) - ez) * 1e3, 1))
    def behind(S):
        """the hair at the temple passes over the top of the ear and comes down behind it"""
        z, ax = S[..., 2], abs(S[..., 0]); lim = M.earY + np.where(S[..., 0] > 0, .0115, .0080) + .0065 * smooth(eb[2] - .026, eb[2] - .046, z); w = smooth(eb[2] + .013, eb[2] - .006, z) * smooth(eb[1] - .034, eb[1] - .010, z); gap = np.maximum(lim - S[..., 1], 0) * (ax > .035); S = S.copy(); S[..., 1] += gap * w; S[..., 0] -= np.sign(S[..., 0]) * np.minimum(gap * w * .10, .004); return S
    def widen(S, spread, s):
        """loose, not pressed to the head: fuller from the ear down to the shoulder"""
        z = S[..., 2]; w = smooth(ez + .030, ez - .025, z) * smooth(shz - .10, shz + .015, z) * smooth(cy - .02, cy + .02, S[..., 1]); S = S.copy(); S[..., 0] += s[:, None] * (.0045 + .0125 * spread[:, None]) * w; S[..., 1] += .006 * w * (1 - spread[:, None]); return S
    def azim(P, jit): a = np.arctan2(abs(P[:, 0]), -(P[:, 1] - cy - .012)) / np.pi; return np.radians(118 + 62 * a ** 1.15) + abs(jit)
    def beside(az, fr): return np.where(fr, np.radians(97) + 1.25 * (az - np.radians(118)), az)      # the front half comes down beside the cheek, over the back of the ear
    def roots(m, y0, y1, sp): y = rng.uniform(y0, y1, m); sd = rng.choice([-1., 1.], m); over = smooth(pe - .015, pe + .02, y) * .012 * rng.random(m); return ontop(M.part(y) + sd * (abs(rng.normal(0, sp, m)) - .0007 - over), y), sd
    # ---- the long hair
    n = int(960 * k); P, _ = S0.sample(n); sd = np.where(P[:, 0] > M.part(P[:, 1]), 1., -1.); Q, s2 = roots(int(500 * k), hl0 + .0015, pe + .030, .0032); P, sd = np.r_[P, Q], np.r_[sd, s2]; n = len(P); lay = rng.random(n); lay = np.where((np.arange(n) < int(960 * k)) & (P[:, 2] > ez - .010), lay * .30, lay); az = azim(P, rng.normal(0, .06, n)); front = az < np.radians(np.where(sd > 0, 123, 142)) + rng.normal(0, .12, n); sp = rng.random(n) ** .85
    # from the nape a shorter layer covers the side of the neck, where front and back part
    nape = (P[:, 2] < ez + .012) & (rng.random(n) < .55); az = np.where(nape, np.radians(rng.uniform(118, 156, n)), az); front &= ~nape; sp = np.where(nape, .30 + .34 * rng.random(n), sp); lay = np.where(nape, lay * .5, lay)
    over = ((az > np.radians(128)) & front).astype(float); mid_ = 1 - (sp * (~front)) ** 2; L = np.where(over > 0, rng.uniform(.40, .46, n), np.where(front, rng.uniform(.37, .43, n), rng.uniform(.41, .46, n) * (.86 + .14 * mid_))); L = np.where(nape, rng.uniform(.28, .38, n), L); S = fall(P, sd, lay, beside(az, front), L, front, sp, over=over, pts=PTS)
    ok = ~((front | nape) & (abs(S[..., 0]).max(1) > .119)); print('## strands off the shoulder, left out', (~ok).sum()); P, sd, lay, az, L, front, sp, nape, over, S = (q_[ok] for q_ in (P, sd, lay, az, L, front, sp, nape, over, S)); n = len(S)
    m = int(250 * k); y = rng.uniform(hl0 + .018, pe + .004, m); s2 = np.where(np.arange(m) % 5 < 2, 1., -1.); Q = ontop(M.part(y) + s2 * (.0006 + abs(rng.normal(0, .003, m))), y); l2 = rng.random(m); u2 = (np.arange(m) // 5 + rng.random(m)) / (m / 5); u2 = np.clip(u2, 0, 1) ** .92; u2 = np.where(rng.random(m) < .05, -.22 * rng.random(m), u2); V_ = veil(Q, s2, l2, u2, ez - np.where(s2 > 0, rng.uniform(.27, .41, m), rng.uniform(.33, .45, m)))      # the curtain beside the face
    P, sd, lay, az, L, front, sp, nape, over, S = (np.concatenate(q_) for q_ in ((P, Q), (sd, s2), (lay, l2), (az, np.full(m, 1.5)), (L, np.full(m, .4)), (front, np.ones(m, bool)), (sp, u2), (nape, np.zeros(m, bool)), (over, np.zeros(m)), (S, V_))); cur = np.r_[np.zeros(n, bool), np.ones(m, bool)]; n = len(S)
    cut = lambda S, f: np.stack([resample(np.stack([np.interp(np.linspace(0, f_, q_.shape[0]), np.linspace(0, 1, q_.shape[0]), q_[:, c]) for c in range(3)], 1)[None], q_.shape[0])[0] for q_, f_ in zip(S, f)])      # locks of different lengths
    # neighbouring strands gather into locks toward the ends and end unevenly, in soft loose waves
    t = np.linspace(0, 1, S.shape[1])[None]; nc = int(210 * k); lead = rng.choice(np.nonzero(~nape)[0], nc, replace=False); key = np.c_[S[:, round(19 * PTS / 33)], S[:, round(27 * PTS / 33)] * 1.2, front * 1. + cur * 1.]; j = np.where(nape, np.arange(n), lead[cKDTree(key[lead]).query(key)[1]]); S = cut(S, 1 - .40 * (.06 + rng.beta(1.0, 1.3, n)[j] * .52 + .50 * rng.random(n) ** 1.4) * np.where(front, .85, .85)); am = (rng.uniform(.15, .75, n)[j] * rng.uniform(.6, 1., n))[:, None] * smooth(.52, 1., t) ** 1.2 * (j != np.arange(n))[:, None]; off = S - S[j]; S = S - np.where(np.linalg.norm(off, axis=2, keepdims=True) < .05, off, 0) * am[..., None] * .8
    ph = rng.uniform(0, 6.3, n)[j][:, None] + rng.normal(0, .25, (n, 1)); ln_ = arc(S); fq = 2 * np.pi / rng.uniform(.105, .150, n)[j][:, None]; wv = rng.uniform(.5, 1.3, n)[j][:, None]; ph = ph + rng.normal(0, .55, (n, 1)); w_ = smooth(.12, .30, ln_); bx = wv * w_ * np.sin(ln_ * fq + ph); S[..., 0] += .0062 * bx; S[..., 1] += .0040 * wv * w_ * np.sin(ln_ * fq * .9 + ph * 1.7) - .0022 * w_
    bk = np.nonzero(~front & ~nape)[0]; xb = S[bk, -1, 0]; ct = np.quantile(xb, (np.arange(22) + .5 + rng.uniform(-.42, .42, 22)) / 22); w_ = abs(xb[:, None] - ct); jb = w_.argmin(1); dn = np.clip(w_.min(1) / .010, 0, 1); lb = (rng.uniform(-.13, .05, 22) - .07 * abs(np.linspace(-1, 1, 22)) ** 2)[jb]; S[bk] = cut(S[bk], np.clip(.985 + lb - .05 * dn ** .8 - .30 * rng.random(len(bk)) ** 1.5, .5, 1.03)); gx = smooth(.84, 1., t)[0][None] ** 1.3 * (.05 + .40 * rng.random(len(bk)))[:, None]; S[bk, :, 0] += (np.array([np.interp(xb.clip(ct[0], ct[-1]), ct, ct)]).T * 0 + (ct[jb] - xb)[:, None]) * gx      # the hem at the back runs out in thin uneven points
    col = np.where(lay < .62, rng.integers(0, 2, n), np.where(lay < .92, rng.integers(2, 4, n), rng.integers(4, 6, n))); S = low(S); q_ = gaussian_filter(S, (0, 3.2, 0), mode='nearest'); w_ = (smooth(ez + .020, ez + .050, S[..., 2]) * smooth(.0, .010, arc(S)))[..., None]; S = S + (q_ - S) * w_
    # the edge toward the neck: a strip that lies there alone would show its drawn hairs as a row of parallel lines. The outermost ones become thin closed wisps, each a little further out or in
    g_ = np.random.default_rng(77); slim = np.ones(n); zn = smooth(ez - .09, ez - .13, S[..., 2]) * smooth(ez - .40, ez - .30, S[..., 2])
    for sg_ in (1, -1):
        i_ = np.nonzero(front & (sd == sg_) & (zn.sum(1) > 0))[0]; xi = (abs(S[i_, :, 0]) * zn[i_]).sum(1) / zn[i_].sum(1); o_ = np.argsort(xi); print('## inner edge', sg_, (xi[o_[[0, 3, 8, 15, 25, 40, 60]]] * 1e3).round(1))
        i_ = i_[o_]; xi = xi[o_]; e_ = xi[24]; dx = np.clip(e_ - xi, 0, None) * g_.uniform(.45, 1., len(xi)); m_ = np.arange(len(xi)) < 30; slim[i_[m_]] = g_.uniform(.14, .50, m_.sum()); col[i_[m_]] = g_.integers(0, 2, m_.sum())
        S[i_, :, 0] += sg_ * dx[:, None] * smooth(ez - .02, ez - .10, S[i_, :, 2])
    nk = (smooth(ez - .300, ez - .260, S[..., 2]) * smooth(ez - .030, ez - .070, S[..., 2]) * front[:, None])[..., None]; S = S + (gaussian_filter(S, (0, 3.4, 0), mode='nearest') - S) * nk      # round bends past neck and collarbone, no corners
    # both sides equally full: the layer beside the neck and the outermost hair of each side also lie on the other one, so that no light comes through between front and back
    ox = (abs(S[..., 0]) * zn).sum(1) / np.maximum(zn.sum(1), 1e-6) * front * (zn.sum(1) > 0); i_ = np.concatenate([np.nonzero(nape)[0]] + [np.nonzero((sd == sg_) & front)[0][np.argsort(-ox[(sd == sg_) & front])[4:16]] for sg_ in (1,)]); g_ = np.random.default_rng(78); print('## laid on the other side too', len(i_), 'nape', nape.sum())
    S = np.r_[S, S[i_] * [-1, 1, 1] + (np.c_[0 * i_, g_.normal(0, .0025, len(i_)), 0 * i_])[:, None] * smooth(0, .3, t)[..., None]]; sd = np.r_[sd, -sd[i_]]; lay, col, slim, cur, front, nape = (np.r_[q_, q_[i_]] for q_ in (lay, col, slim, cur, front, nape))
    ok = ~(~front & ~nape & (lay < .45) & (np.arange(len(S)) < n) & (g_.random(len(S)) < .55)) & ~(cur & (lay < .3) & (g_.random(len(S)) < .4)); print('## hidden ones left out', (~ok).sum()); S, sd, lay, col, slim, cur, front, nape = (q_[ok] for q_ in (S, sd, lay, col, slim, cur, front, nape)); n = len(S)
    q_ = gaussian_filter(S, (0, 2.0, 0), mode="nearest"); S = S + (q_ - S) * (smooth(ez + .02, ez - .02, S[..., 2]) * smooth(0, .05, arc(S)[:, -1:] - arc(S)))[..., None]
    # between the back and the chest: strands that come down behind the ear and end on the shoulder, so that the neck does not show through
    g_ = np.random.default_rng(91); add = []
    for sg_ in (1, -1):
        hz_ = shz + .030; at_ = np.stack([[np.interp(-hz_, -q_[8:, 2], q_[8:, c]) for c in range(3)] for q_ in S]); s_ = (sd == sg_) & (S[:, -1, 2] < shz - .02); ib = np.nonzero(s_ & ~front & ~nape)[0]; ic = np.nonzero(s_ & front)[0]; ib = ib[np.argsort(at_[ib, 1])[:14]]; ic = ic[np.argsort(-at_[ic, 1])[:14]]; print('## shoulder gap', sg_, (at_[ib, :2].mean(0) * 1e3).round(), (at_[ic, :2].mean(0) * 1e3).round())
        for q in range(26):
            w = [.12, .30, .46, .62, .80, .95][q % 6] + g_.normal(0, .035); A_, B_ = S[g_.choice(ib)], S[g_.choice(ic)]; zz = np.linspace(0, 1, 90); A_ = along(A_[None], zz)[0]; B_ = along(B_[None], zz)[0]; C = A_ * (1 - w) + B_ * w; C[:, 0] += sg_ * .010 * np.sin(np.pi * np.clip(w, 0, 1)) * smooth(ez - .06, shz, C[:, 2]); e = np.nonzero(C[:, 2] < shz - g_.uniform(-.004, .050))[0]; C = C[:e[0] if len(e) else 90]; C = both.push_out(C, .0050 + .006 * g_.random() * np.ones(len(C)))[0]; C = gaussian_filter(C, (2.5, 0), mode='nearest'); add.append(resample(C[None], S.shape[1])[0])
    m = len(add); S = np.r_[S, np.array(add)]; sd = np.r_[sd, np.repeat([1., -1.], m // 2)]; lay = np.r_[lay, g_.uniform(.35, .9, m)]; col = np.r_[col, g_.integers(0, 4, m)]; slim = np.r_[slim, g_.uniform(.55, .95, m)]; cur = np.r_[cur, np.zeros(m, bool)]; front = np.r_[front, np.zeros(m, bool)]; nape = np.r_[nape, np.ones(m, bool)]; n = len(S)
    # no two locks run quite alike: slight bends, and a few strands that cross their neighbours
    e_ = np.cross(HR.unit((S - headC) * [1, 1, 0]), [0., 0., 1.]); l_ = arc(S); w_ = smooth(shz + .060, shz - .060, S[..., 2]); d_ = g_.normal(0, .0020, n)[:, None] * np.sin(l_ * g_.uniform(16, 34, n)[:, None] + g_.uniform(0, 6.3, n)[:, None]) * w_ + np.where(g_.random(n) < .15, g_.normal(0, .0150, n), g_.normal(0, .0016, n))[:, None] * smooth(shz + .02, shz - .20, S[..., 2]); S = S + e_ * d_[..., None]
    fc_ = S[:, 0, 1] < hl0 + .012; col = np.where(fc_, g_.integers(4, 7, n), col); slim = slim * np.where(fc_, .50, 1)      # right behind the hairline nothing broad begins
    d_ = S - headC; l_ = np.linalg.norm(d_, axis=-1); q_ = clear(S, .0); up_ = np.linalg.norm(q_ - headC, axis=-1) - l_; on_ = (S[..., 2] > ez + .035); print('## under the scalp: share of points', round(float((up_[on_] > .0004).mean()), 3), 'deepest mm', round(float(up_.max() * 1e3), 1)); S = even(S, (.0008 + .0022 * lay)[:, None] * smooth(0, .012, arc(S))); S = S + (gaussian_filter(S, (0, 1.5, 0), mode='nearest') - S) * (smooth(ez + .075, ez + .045, S[..., 2]) * smooth(ez - .050, ez - .010, S[..., 2]) * smooth(.01, .03, arc(S)))[..., None]      # every strand lies on the scalp, none under it: bare patches showed at the crown
    out.append(("long", S, .0165 * rng.uniform(.8, 1.2, n) * np.where(cur, .78, 1) * slim, col, .78 + .24 * lay)); LEAN["long"] = cur * rng.uniform(.5, 1., n)
    # ---- short dense roots along both sides of the parting: they hide the scalp
    P, sd = roots(int(700 * k), hl0 + .0120, cy + .048, .0021); m2 = int(240 * k); P2, sd2 = roots(m2, hl0 + .0015, hl0 + .0150, .0019); P, sd = np.r_[P2, P], np.r_[sd2, sd]; m = len(P); lay = rng.random(m); S = fall(P, sd, .10 + .5 * lay, azim(P, rng.normal(0, .05, m)), np.full(m, .02), np.ones(m, bool), sp[:m], pts=24)[:, :10]; out.append(("roots", S, .0078 * rng.uniform(.6, 1.3, m) * np.where(np.arange(m) < m2, .36, 1.), np.where(np.arange(m) < m2, rng.integers(4, 7, m), rng.integers(1, 5, m)), np.random.default_rng(5).uniform(.62, 1.02, m)))
    # ---- the front edge: fine hair that starts a little unevenly along the hairline and joins the rest, then baby hairs
    ed = HR.Surf(DV, DF, (smooth(-.0050, .0030, hd) * smooth(.0140, .0050, hd) * smooth(.004, .015, abs(DV[:, 0] - M.part(DV[:, 1]))) * (hy < cy + .010) * smooth(ez + .048, ez + .060, hz)).astype(float) * notear); m = int(150 * k); P, _ = ed.sample(m); sd = np.where(P[:, 0] > M.part(P[:, 1]), 1., -1.); lay = .05 + .22 * rng.random(m); S = resample(fall(P, sd, lay, azim(P, rng.normal(.02, .05, m)), np.full(m, .02), np.ones(m, bool), rng.random(m)), 24)[:, :17]; out.append(("edge", resample(S, 11), .0070 * rng.uniform(.5, 1.2, m), rng.integers(5, 8, m), .62 + .3 * lay))
    g_ = np.random.default_rng(64); px_ = abs(DV[:, 0] - M.part(DV[:, 1])); bb = HR.Surf(DV, DF, (smooth(-.0068, .0002, hd) * smooth(.0062, .0010, hd) * (hy < cy - .012) * smooth(ez + .036, ez + .050, hz) * (1 + 2.2 * np.exp(-(px_ / .016) ** 2))).astype(float)); m = 260; P, N = bb.sample(m); s = np.where(P[:, 0] > M.part(P[:, 1]), 1., -1.); up = smooth(ez + .020, ez + .058, P[:, 2]); dn = np.arange(m) % 3 < 1; s = s * np.where((abs(P[:, 0] - M.part(P[:, 1])) < .010) & (g_.random(m) < .45), -1, 1); wild = g_.normal(0, .15, (m, 3))
    f = lambda p, nn: np.where(dn[:, None], np.c_[s * (.66 + .14 * up), .22 * np.ones(m), -.62 * up - .85 * (1 - up)], np.c_[s * .80, .62 * np.ones(m), .30 * up - .25 * (1 - up)]) + wild; S = HR.grow(base, P, N, f, np.where(dn, g_.uniform(.0035, .0115, m), g_.uniform(.006, .015, m)), pts=6, lift=.05, stiff=.16, minh=.0004, frizz=.03); out.append(("baby", relax(S, 2), .0040 * g_.uniform(.6, 1.3, m), np.full(m, ONE), np.full(m, .85)))      # short uneven hairs all along the hairline: some lie back under the long ones, some fall onto the skin
    # ---- the bangs: full, short side-swept layers. From the parting they rise a little, sweep outward and end in one choppy line: at the front level with the outer corner of the eye, from there
    # back and down over the temple until they cover the top of the ear. Four layers of dense cards lie over each other, so no skin shows above the last centimetre
    KZ = np.array([.100, .092, .084, .076, .068, .058, .046, .032, .016, -.002, -.026])      # heights above the eyes, and for them the way round the head (degrees from the front) of the innermost and the outermost hair
    WIDE, STEEP = (np.array([[0., 4.5, 9.5, 14.2, 18, 22, 26.4, 30.5, 33.5, 36, 38], [28, 36, 44, 52, 59, 67, 75, 83, 90, 96, 101]]), np.array([[3., 8.5, 13.6, 18, 21.8, 25.8, 30, 33.5, 36, 37.5, 39], [28, 36, 44, 52, 59, 67, 75, 83, 90, 96, 101]]))
    def bang(o, sd, back, hang, zb, up, pts=16, low=0.):
        """o: 0 the innermost, 1 the outermost over the ear; hang: degrees further in or out; zb: where it ends; up: how far it stands above the hair beneath"""
        m = len(o); y = hl0 + .0010 + back; P = ontop(M.part(y) + sd * .0006, y); out_ = np.empty((m, pts, 3)); zz = ez + KZ
        for q in range(m):
            A_ = WIDE if sd[q] < 0 else STEEP; A = np.radians(A_[0] + (A_[1] - A_[0]) * o[q] + hang[q]); use = zz < P[q, 2] - .008; N_ = dome.at(sd[q] * np.maximum(A[use], .02), zz[use], 0., True); C = np.r_[P[q][None], N_]; b_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
            fz = np.stack([PchipInterpolator(b_, C[:, c])(np.linspace(0, b_[-1], 160)) for c in range(3)], 1); fz = np.r_[fz[:1], gaussian_filter(fz, (7, 0), mode="nearest")[1:]]; e = np.nonzero(fz[:, 2] < zb[q])[0]; fz = fz[:max(e[0] if len(e) else 160, 14)]; out_[q] = resample(fz[None], pts)[0]
        r = arc(out_); side_ = smooth(.62, 1.05, np.arctan2(abs(out_[..., 0]), -(out_[..., 1] - cy))); body_ = (volume(out_) * (.86 + .24 * side_) - .0024 * side_) * (1 - .55 * smooth(.012, .046, back)[:, None] * smooth(.080, .030, r)) * (1 - .50 * smooth(.52, 1.0, o))[:, None] + .0012 + up[:, None]; tipz = smooth(.028, 0, out_[..., 2] - zb[:, None]); h = body_ * (1 - tipz * (.50 - .22 * side_)) * (1 - np.broadcast_to(low, m)[:, None] * .75)
        S = dome.lay(out_, h * smooth(-.006, .016, r), smooth(0, .006, r), True); S = clear(S, .0010 + .5 * h * smooth(0, .012, r)); return np.concatenate([S[:, :1], relax(S, 2)[:, 1:]], 1)
    # the edge falls from the outer corner of the eye over the temple to the top of the ear, a little lower with every step. In front lies one lock that ends at the eye corner; behind it follow a few clumps,
    # each with its own width, length and lean, that taper over the last centimetre and run out into single hairs. The two sides are cut differently
    WAY = np.array([-.02, .05, .13, .24, .38, .52, .66, .80, .92, 1.02, 1.1])
    EDGE = {1.: np.array([-.0040, -.0046, -.0062, -.0098, -.0150, -.0196, -.0230, -.0250, -.0262, -.0270, -.0275]), -1.: np.array([.0040, .0022, -.0010, -.0084, -.0160, -.0206, -.0238, -.0256, -.0266, -.0273, -.0278])}
    for sg in (1., -1.):
        g_ = np.random.default_rng(int(500 + 7 * sg)); edge_ = lambda o: np.interp(o, WAY, EDGE[sg]); rt_ = lambda o, q: np.clip(.0005 + .050 * np.clip(o, 0, 1) ** .8 * (.55 + .45 * g_.random(q)) + .006 * g_.random(q), 0, .056)
        cb = [.012]      # the middle of every lock; its tip ends clearly higher or lower than its neighbour's
        while cb[-1] < 1.04: cb.append(cb[-1] + g_.choice([.030, .045, .062, .085, .115], p=[.2, .2, .25, .2, .15]) * g_.uniform(.9, 1.1))
        cb = np.array(cb); nl = len(cb); dz = np.zeros(nl); dz[0] = -.001
        for q in range(1, nl): dz[q] = g_.choice([-.0035, .0005, .005, .009, .014, .018]) + g_.uniform(-.0015, .0015); dz[q] += .006 * (abs(dz[q] - dz[q - 1]) < .0045) * (1 if dz[q] < .008 else -1)
        dz = np.where(cb < .05, np.minimum(dz, .001), dz)
        # the closed hair over the temple stops far above the tips and thins out row by row
        for lift, wd, cols, m, up_ in ((.0385, .0120, (0, 2), 46, .0004), (.0310, .0090, (1, 3), 44, .0010), (.0225, .0050, (2, 5), 40, .0016)):
            m = int(m * k); o = (np.arange(m) + g_.random(m)) / m * 1.09; S = bang(o, np.full(m, sg), rt_(o, m), g_.normal(0, .9, m), ez + edge_(o) + lift + .010 * smooth(.25, .0, o) * 0 + g_.normal(0, .0042, m), up_ + .0010 * g_.random(m)); out.append(("fringe", S, wd * g_.uniform(.7, 1.2, m) * np.where(o < .10, .5, 1), np.where(o < .10, g_.integers(4, 7, m), g_.integers(*cols, m)), np.clip(.72 * g_.uniform(.80, 1.12, m), 0, 1)))
        for i_ in range(nl):
            big_ = g_.choice([.45, .7, 1., 1.45]); cnt = (3, 10, 17); m = sum(cnt); kind = np.repeat([0, 1, 2], cnt); u0_ = np.r_[np.linspace(-1, 1, cnt[0]), g_.uniform(-1.25, 1.25, cnt[1] + cnt[2])]; u0_[0] = 0; o = np.clip(cb[i_] + .034 * big_ * u0_, 0, 1.08); tip = ez + edge_(cb[i_]) + dz[i_]
            zb = tip + np.where(kind == 0, .0060 * g_.random(m), np.where(kind == 1, g_.uniform(-.0045, .0200, m), g_.uniform(-.0085, .0120, m))); zb[0] = tip - .0010; S = bang(o, np.full(m, sg), rt_(o, m), g_.normal(0, .8, m) + g_.normal(0, 2.6), zb, g_.uniform(.0008, .0032) + .0009 * kind * g_.random(m), pts=16)
            u_ = np.linspace(0, 1, 16)[None]; L0_ = S[0]; o_ = np.argsort(L0_[:, 2]); lx, ly = (np.interp(S[..., 2], L0_[o_, 2], L0_[o_, q]) for q in (0, 1)); cv = smooth(.30, 1., u_) * np.where(kind == 2, g_.uniform(-.1, .7, m), g_.uniform(.10, .70, m))[:, None]; S[..., 0] += (lx - S[..., 0]) * cv; S[..., 1] += (ly - S[..., 1]) * cv      # the hairs of a lock run together toward its tip
            r_ = HR.unit((S - headC) * [1, 1, 0]); tg = np.stack([-r_[..., 1], r_[..., 0], 0 * r_[..., 0]], -1); am = g_.normal(0, .0088) + .0030 * np.sign(g_.normal()); s_am = g_.normal(0, .0034); sw = am * smooth(.40, 1.05, u_) ** 1.7 + s_am * np.sin(np.pi * 2 * np.clip((u_ - .35) / .65, 0, 1)); sw = sw + np.where(kind == 2, g_.normal(0, .0046, m), g_.normal(0, .0012, m))[:, None] * smooth(.50, 1., u_) ** 1.5
            S = S + tg * sw[..., None] + r_ * (g_.uniform(.0, .0045) * smooth(.55, 1., u_) ** 1.5 * np.where(kind == 2, 1.5, 1.)[:, None])[..., None]; S = relax(clear(S, .0022), 2); tone_ = np.clip(.78 * g_.uniform(.84, 1.16), 0, 1)
            wd = np.where(kind == 0, g_.uniform(.0036, .0056, m) * big_, g_.uniform(.0014, .0046, m)); col_ = np.where((kind == 0) & (cb[i_] > .05), g_.integers(2, 5, m), g_.integers(4, 8, m))
            for q in (kind < 2, kind == 2): out.append(("tress" if q[0] else "bangs", S[q], wd[q] if q[0] else .0036 * g_.uniform(.6, 1.3, q.sum()), col_[q] if q[0] else np.full(q.sum(), ONE), np.full(q.sum(), tone_)))
        # single hairs that belong to no lock
        m = 34; o = g_.uniform(0, 1.06, m) ** 1.15; S = bang(o, np.full(m, sg), rt_(o, m), g_.normal(0, 2.6, m), ez + edge_(o) + g_.uniform(-.0080, .0140, m) * np.where(o < .75, 1, .5), .0030 * np.ones(m)); u_ = np.linspace(0, 1, S.shape[1])[None]; S[..., 1] += g_.normal(0, .0042, m)[:, None] * smooth(.50, 1, u_) ** 1.4; S[..., 0] += g_.normal(0, .0022, m)[:, None] * smooth(.60, 1, u_) ** 1.4; S = relax(clear(S, .0022), 2); out.append(("bangs", S, .0034 * g_.uniform(.6, 1.25, m), np.full(m, ONE), np.full(m, .8)))
        # one or two curved wisps in front of the ear, and a few hairs with them
        g_ = np.random.default_rng(710 + int(sg)); m = 9; j_ = np.r_[0, 0, 0, 1, 1, 1, g_.integers(0, 2, 3)]; az_ = np.array([[80, 76, 69, 63.5, 62, 66, 73], [84, 82, 77.5, 73, 71, 72, 76]])[j_] + g_.normal(0, .9, (m, 1)) + (0 if sg < 0 else 2.5); zq = ez + np.array([[.030, .014, -.004, -.022, -.040, -.057, -.070], [.024, .008, -.008, -.022, -.035, -.045, -.053]])[j_] + g_.normal(0, .0016, (m, 1)); W = np.stack([dome.at(sg * np.radians(az_[:, q]), zq[:, q], .0030 + .0012 * q / 6, False) for q in range(7)], 1); W = along(W, np.linspace(0, 1, 60)); W = gaussian_filter(W, (0, 4, 0), mode='nearest'); lg_ = g_.uniform(.72, 1., m); W = np.stack([resample(w_[None, :max(12, int(60 * q))], 18)[0] for w_, q in zip(W, lg_)]); W = W + g_.normal(0, .0016, (m, 1, 3)) * np.linspace(0, 1, 18)[None, :, None]; W = both.push_out(W.reshape(-1, 3), np.full(m * 18, .0016))[0].reshape(W.shape); W = relax(W, 3)
        thin_ = np.arange(m) >= 6; out.append(("bangs", W[~thin_], .0046 * g_.uniform(.7, 1.2, 6), g_.integers(6, 8, 6), np.full(6, .8))); out.append(("bangs", W[thin_], .0036 * np.ones(3), np.full(3, ONE), np.full(3, .8)))
        # thin strands that have slipped inward from the bangs and lie over the temple and the end of the brow: they break the clean arch round the forehead
        g_ = np.random.default_rng(920 + int(sg)); m = 11 if sg < 0 else 6; o = np.zeros(m); hang = -np.abs(g_.normal(0, 2.6, m)) - .3; z_ = ez + g_.uniform(.010, .046, m) - .004 * (sg < 0); S = bang(o, np.full(m, sg), g_.uniform(.001, .016, m), hang, z_, .0006 * g_.random(m), low=.55, pts=16); u_ = np.linspace(0, 1, 16)[None]; S[..., 0] += sg * (g_.normal(0, .0028, m)[:, None] * np.sin(np.pi * u_ ** 1.3) + g_.normal(0, .0030, m)[:, None] * smooth(.5, 1, u_)); S = relax(clear(S, .0016), 3); out.append(("bangs", S, .0060 * g_.uniform(.6, 1.2, m), g_.integers(6, 8, m), np.full(m, .8)))
        # single fine hairs over the outer forehead, down to the brow, on both sides
        m = 26; g_ = np.random.default_rng(1210 + int(sg)); S = bang(np.zeros(m), np.full(m, sg), g_.uniform(.0005, .020, m), -g_.uniform(.2, 7.5, m) * g_.uniform(.4, 1, m), ez + g_.uniform(.006, .052, m), .0005 * g_.random(m), low=.60, pts=14); u_ = np.linspace(0, 1, 14)[None]; S[..., 0] += sg * (g_.normal(0, .0052, m)[:, None] * np.sin(np.pi * u_ ** 1.3) + g_.normal(-.0010, .0050, m)[:, None] * smooth(.4, 1, u_)); S = relax(clear(S, .0014), 3); out.append(("bangs", S, .0058 * g_.uniform(.65, 1.15, m), np.full(m, ONE), np.full(m, .8)))
        # on the open forehead two or three hairs at random, no more
        g_ = np.random.default_rng(300 + int(sg))
        for a_, back, z_, lean_, bow in (((-4.6, .0030, .0330, .12, .0052),) if sg > 0 else ((-3.0, .0090, .0215, .46, -.0040), (-10.5, .0015, .0520, .30, .0034))):
            S = bang(np.zeros(1), np.full(1, sg), np.array([back]), np.array([a_]), np.array([ez + z_]), np.zeros(1), low=.80, pts=16); u_ = np.linspace(0, 1, 16)[None]; S = S + (S[:, :1] - S) * (smooth(0, 1.1, u_) * lean_)[..., None] * [1, 1, 0]; S[..., 0] += sg * bow * np.sin(np.pi * u_ ** 1.2); S = relax(clear(S, .0016), 6); out.append(("bangs", S, .0036 * np.ones(1), np.full(1, ONE), np.full(1, .8)))
        # between the scalp and the lifted hair: two dark layers, so that nothing shines through from the side
        for lo_, m in ((.80, 26), (.50, 24)): o = .05 + (np.arange(m) + rng.random(m)) / m * .72; S = bang(o, np.full(m, sg), .0005 + .018 * rng.random(m), rng.normal(1.5, .8, m), ez + np.interp(o, [0, .2, .72], [.082, .066, .046]) + .010 * rng.random(m), .0008 + 0. * o, pts=11, low=lo_); out.append(("fringe", S, .0135 * rng.uniform(.8, 1.15, m), rng.integers(0, 2, m), np.full(m, .5)))
    m = int(40 * k); sd = np.where(np.arange(m) < m * .5, -1., 1.); o_ = rng.uniform(0, .20, m); out.append(("bangs", bang(o_, sd, .024 * rng.random(m), rng.uniform(2.5, 6, m), ez + rng.uniform(.030, .062, m), .0010 * rng.random(m)), .0060 * rng.uniform(.6, 1.2, m), rng.integers(3, 6, m), rng.uniform(.66, .86, m)))      # closes the roots beside the parting
    for sg in (1., -1.):
        g_ = np.random.default_rng(int(830 + sg)); m = 26; S = bang(np.zeros(m), np.full(m, sg), g_.uniform(-.0035, .0060, m), g_.uniform(-3.6, 1.5, m), ez + g_.uniform(.046, .070, m), .0004 * g_.random(m), low=.85, pts=12); w_ = np.linspace(0, 1, S.shape[1])[None]; S[..., 2] += g_.normal(0, .0050, m)[:, None] * w_ ** 1.6 + .0010 * np.sin(w_ * g_.uniform(4, 9, m)[:, None] + g_.uniform(0, 6, m)[:, None]) * w_; S = relax(clear(S, .0010), 2); out.append(("bangs", S, .0030 * g_.uniform(.6, 1.2, m), np.full(m, ONE), np.full(m, .8)))
    for sg in (1., -1.):      # seen from across a room single hairs are too fine: thin tufts that run along the hairline soften its edge there
        g_ = np.random.default_rng(int(880 + sg)); m = 30; S = bang(np.zeros(m), np.full(m, sg), g_.uniform(-.0012, .0065, m), g_.uniform(-2.2, 2.6, m), ez + g_.uniform(.030, .066, m), .0002 + .0005 * g_.random(m), low=.88, pts=11); w_ = np.linspace(0, 1, S.shape[1])[None]; S[..., 2] += g_.normal(-.0010, .0036, m)[:, None] * w_ ** 1.6; S = relax(clear(S, .0010), 2); out.append(("bangs", S, .0052 * g_.uniform(.6, 1.2, m), g_.integers(6, 8, m), np.full(m, .8)))
    m = 34; g_ = np.random.default_rng(17); y = hl0 - .0022 + .0105 * g_.random(m); s2 = np.where(np.arange(m) % 2, 1., -1.); P = ontop(M.part(y) + s2 * .0030 * g_.random(m), y); N = base.N[base.tree.query(P)[1]]; wild = g_.normal(0, .12, (m, 3)); S = HR.grow(base, P, N, lambda p, nn: np.c_[s2 * np.where(np.arange(m) % 3 == 0, -1, 1), .25 * np.ones(m), -.35 * np.ones(m)] + wild, g_.uniform(.005, .013, m), pts=7, lift=.05, stiff=.15, minh=.0005, frizz=0.); out.append(("baby", relax(S), .0056 * g_.uniform(.7, 1.2, m), np.full(m, ONE), np.full(m, .8)))      # short hairs that close the point where the parting begins
    m = int(26 * k); P = np.c_[np.where(np.arange(m) % 2, .0735, -.0735), M.earY + rng.uniform(-.0150, -.0030, m), ez + rng.uniform(-.014, .006, m)]; P = DV[cKDTree(DV).query(P)[1]]; N = base.N[base.tree.query(P)[1]]; wild = rng.normal(0, .10, (m, 3)); S = HR.grow(base, P, N, lambda p, nn: np.c_[0 * p[:, 0], np.full(m, .22), np.full(m, -1.)] + wild, rng.uniform(.010, .026, m), pts=7, lift=.05, stiff=.35, minh=.0006, frizz=.03); out.append(("baby", relax(S), .0034 * rng.uniform(.7, 1.2, m), np.full(m, ONE), np.full(m, .85)))      # soft short hair in front of the ear
    # ---- flyaways: a few dozen single hairs that stand off the outline
    L0 = out[0][1]; lay_ = out[0][4]; cu_ = np.nonzero(cur & (lay_ > .80))[0]; q = np.r_[rng.choice(np.nonzero(~cur & (lay_ > .80))[0], int(56 * k)), rng.choice(cu_, int(52 * k))]; m = len(q); S = L0[q].copy(); u_ = np.linspace(0, 1, S.shape[1]); o_ = HR.unit((S - headC) * [1, 1, .35]); a0 = rng.uniform(.10, .55, m)[:, None]; am = np.where(rng.random(m) < .3, rng.uniform(.006, .016, m), rng.uniform(.002, .007, m))[:, None] * smooth(0, 1, (u_[None] - a0) / rng.uniform(.30, .60, m)[:, None]) ** 1.4 * smooth(ez + .100, ez + .060, S[..., 2]); sd_ = np.sin(u_[None] * rng.uniform(3, 7, m)[:, None] + rng.uniform(0, 6, m)[:, None])[..., None] * am[..., None] * .5; S = S + o_ * am[..., None] + np.cross(HR.unit(np.gradient(S, axis=1)), o_) * sd_; out.append(("loose", S, .0028 * rng.uniform(.6, 1.2, m), np.full(m, ONE), np.full(m, .95)))
    q = np.r_[rng.choice(np.nonzero(lay_ > .35)[0], int(96 * k))]; m = len(q); a0 = np.where(np.arange(m) % 5 < 3, rng.uniform(.01, .20, m), rng.uniform(.20, .60, m)); a1 = a0 + rng.uniform(.08, .20, m); S = np.stack([along(L0[i_][None], np.linspace(x0, x1, 28))[0] for i_, x0, x1 in zip(q, a0, a1)]); S = gaussian_filter(S, (0, 2.5, 0), mode='nearest'); t_ = np.linspace(0, 1, 28)[None]; o_ = HR.unit((S - headC) * np.where(S[..., 2:] > ez, 1, [1, 1, .1])); am = (rng.uniform(.004, .024, m) * np.where(S[:, 0, 2] > ez + .02, .8, .7))[:, None] * t_ ** rng.uniform(1.1, 2.2, m)[:, None]; sw = np.cross(HR.unit(np.gradient(S, axis=1)), o_) * (rng.normal(0, .010, m)[:, None] * t_ ** 1.5)[..., None]; S = S + o_ * am[..., None] + sw; fr_ok = ~((S[..., 1] < cy - .02) & (S[..., 2] < ez + .055) & (abs(S[..., 0]) < .078)).any(1); S = S[fr_ok]; m = len(S); out.append(("loose", S, .0056 * rng.uniform(.6, 1.2, m), np.full(m, ONE), np.full(m, .95)))
    g_ = np.random.default_rng(123); q = g_.choice(np.nonzero(lay_ > .30)[0], 90); m = len(q); x0 = np.where(np.arange(m) % 3 < 2, g_.uniform(.02, .22, m), g_.uniform(.22, .55, m)); S = np.stack([along(L0[i_][None], np.linspace(a_, a_ + d_, 28))[0] for i_, a_, d_ in zip(q, x0, g_.uniform(.07, .19, m))]); S = gaussian_filter(S, (0, 2.5, 0), mode='nearest'); t_ = np.linspace(0, 1, 28)[None]; o_ = HR.unit((S[:, :1] - headC) * [1, 1, .8]); top_hi = g_.uniform(.007, .026, m)[:, None]; cu_ = g_.uniform(.55, 1.5, m)[:, None]
    S = S + o_ * (top_hi * np.sin(np.pi * np.clip(t_ * cu_, 0, 1) * .62) ** 1.25)[..., None] + np.cross(HR.unit(np.gradient(S, axis=1)), o_) * (g_.normal(0, .012, m)[:, None] * t_ ** 1.6)[..., None]; ok = ~((S[..., 1] < cy - .015) & (S[..., 2] < ez + .085) & (abs(S[..., 0]) < .080)).any(1) & (abs(S[:, -1, 0]) > .034); S = relax(S[ok], 5); m = len(S); out.append(("loose", S, .0072 * g_.uniform(.7, 1.15, m), np.full(m, ONE), np.full(m, .95))); print('## flyaways', m)
    # a soft halo: short fine hairs that rise a few millimetres from the outline of the head
    q = g_.choice(np.nonzero(lay_ > .30)[0], 170); m = len(q); x0 = g_.uniform(.03, .33, m); S = np.stack([along(L0[i_][None], np.linspace(a_, a_ + d_, 14))[0] for i_, a_, d_ in zip(q, x0, g_.uniform(.05, .12, m))]); t_ = np.linspace(0, 1, 14)[None]; o_ = HR.unit((S - headC) * [1, 1, .8]); S = S + o_ * (g_.uniform(.0025, .0090, m)[:, None] * np.sin(np.pi * .75 * t_) ** 1.1)[..., None] + np.cross(HR.unit(np.gradient(S, axis=1)), o_) * (g_.normal(0, .005, m)[:, None] * t_ ** 1.5)[..., None]; ok = ~((S[..., 1] < cy - .010) & (S[..., 2] < ez + .080)).any(1); S = S[ok]; out.append(("loose", S, .0050 * g_.uniform(.7, 1.2, len(S)), np.full(len(S), ONE), np.full(len(S), .95)))
    # ---- a few fine strands around the face
    m = int(8 * k); sd = np.repeat([1., -1.], m); y = hl0 + .001 + .020 * rng.random(2 * m) ** 1.5; P = ontop(M.part(y) + sd * (.001 + .010 * rng.random(2 * m)), y); az = np.radians(rng.uniform(112, 126, 2 * m)); S = fall(P, sd, .25 + .5 * rng.random(2 * m), az, rng.uniform(.02, .16, 2 * m), np.ones(2 * m, bool), rng.random(2 * m)); out.append(("loose", S, .0040 * rng.uniform(.6, 1.4, 2 * m), rng.integers(5, 8, 2 * m), np.full(2 * m, .95)))
    # ---- one thin braid on each side, taken from a small section at the temple; it lies on the loose hair in front of the shoulder
    braids = {}; near_ = [resample(S_, 60) for S_ in (out[0][1],)]
    for sg in (1., -1.):
        yr = hl0 + .040; r0 = ontop(np.r_[M.part(yr) + sg * .0010], np.r_[yr])[0]; one = np.ones(1); C = veil(r0[None], sg * one, .60 * one, .32 * one, (ez - .352) * one, pts=60)[0]; b = braids[sg] = Plait(sg, C, both, ez + .014, headC, rng, np.concatenate([S_.reshape(-1, 3) for S_ in near_]))
        m = int(46 * k); yq = yr + rng.uniform(-.016, .016, m); P = ontop(M.part(yq) + sg * .0010, yq); o = P - r0; T2 = np.linspace(0, 1, 14); lead = resample(np.r_[C[:b.i0], b.at(np.linspace(0, .022, 5))][None], 14); S = lead + o[:, None] * (1 - smooth(0, .92, T2))[None, :, None] + rng.normal(0, .0016, (m, 1, 3)) * (T2 * (1 - T2) * 4)[None, :, None]; r = arc(S); h = volume(S) * (.26 + .28 * rng.random((m, 1))) * smooth(-.002, .024, r); S = S + (dome.lay(S, h, 1., True) - S) * (1 - smooth(.45, .80, T2))[None, :, None]; S = S + b.n[4] * (.0020 * smooth(.6, .95, T2) * rng.random((m, 1)))[..., None]; out.append(("into", S, .0070 * rng.uniform(.7, 1.2, m), rng.integers(1, 5, m), .75 + .25 * rng.random(m)))
        m = 9; g_ = np.random.default_rng(60 + int(sg)); T3 = 22; s_ = np.linspace(-.075, .046, T3)[None] + g_.uniform(-.012, .010, m)[:, None] * np.linspace(0, 1, T3)[None]; cl = np.r_[C[:b.i0], b.at(np.linspace(0, .10, 40))]; ca = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))]; ca = ca - ca[b.i0]; S = np.stack([np.interp(s_, ca, cl[:, q]) for q in range(3)], -1); fr_b = np.stack([b.frame(np.maximum(q, .002)) for q in s_], 1); si = np.linspace(-1, 1, m) * .0062 + g_.normal(0, .0009, m); t3 = np.linspace(0, 1, T3)[None]
        S = S + fr_b[1] * (si[:, None] * (1 - .35 * t3))[..., None] + fr_b[2] * ((.0042 - .30 * abs(si)[:, None]) * smooth(0, .45, t3) + .0028 * smooth(.3, .9, t3) - .0010 * smooth(.85, 1, t3))[..., None]; S = clear(relax(S, 4), .004); out.append(("lock", S, .0068 * g_.uniform(.8, 1.2, m), g_.choice([2, 3, 3, 4], m), .72 + .2 * g_.random(m)))
        out += b.wisps(rng, k)
    for i_, g_ in enumerate(out):      # single hairs bend, they do not break: the few with a corner are left out
        if g_[0] == "long": d_ = HR.unit(np.diff(g_[1], axis=1)); ok = np.where(g_[1][:, 1:-1, 2] < ez - .10, (d_[:, 1:] * d_[:, :-1]).sum(2), 1).min(1) > .78; out[i_] = (g_[0], *(q_[ok] for q_ in g_[1:])); LEAN["long"] = LEAN["long"][ok]; print('## long hairs kept', ok.sum(), 'of', len(ok))
        if g_[0] != "loose": continue
        d_ = HR.unit(np.diff(g_[1], axis=1)); ok = ((d_[:, 1:] * d_[:, :-1]).sum(2).min(1) > .82) & ~((g_[1][..., 2] > ez + .060) & (np.linalg.norm(g_[1] - headC, axis=2) - dome.r(g_[1].reshape(-1, 3), True).reshape(g_[1].shape[:2]) > .021)).any(1) & ~((g_[1][:, 1:, 2] > ez + .070) & (d_[..., 2] > .30)).any(1) | (np.asarray(g_[3]) != ONE); out[i_] = (g_[0], g_[1][ok], *(np.broadcast_to(q_, len(ok))[ok] for q_ in g_[2:])); print('## single hairs kept', ok.sum(), 'of', len(ok))
    # nothing cuts through an ear: what crosses it is lifted over its rim in one soft curve
    et = cKDTree(np.c_[abs(M.ear[:, 0]) * 0, M.ear[:, 1:]]); er = np.array([abs(M.ear[i_, 0]).max() for i_ in et.query_ball_point(np.c_[0 * M.ear[:, 0], M.ear[:, 1:]], .0065)])
    for i_, g_ in enumerate(out):
        if g_[0] == "baby": continue
        S = g_[1]; ax = abs(S[..., 0]); near = (ax > .050) & (S[..., 1] > M.earY - .012) & (S[..., 1] < M.earY + .060) & (S[..., 2] > eb[1] - .012) & (S[..., 2] < eb[2] + .016)
        if not near.any(): continue
        dd, ii = et.query(np.c_[0 * ax[near], S[near][:, 1:]]); need = np.zeros(ax.shape); need[near] = np.maximum(er[ii] + .0030 - ax[near], 0) * smooth(.0140, .0050, dd) * (ax[near] > er[ii] - .030)
        need = np.maximum(need, gaussian_filter(np.maximum(need, np.maximum(np.c_[need[:, 1:], need[:, -1:]], np.c_[need[:, :1], need[:, :-1]])), (0, 1.0), mode="nearest")); S = S.copy(); S[..., 0] += np.sign(S[..., 0]) * need; out[i_] = (g_[0], S, *g_[2:])
    return out, braids

class Plait:
    """A three-strand braid about as wide as a finger, woven round a given line. Distances s in metres from where the weave starts."""
    def __init__(b, sg, C, both, z0, headC, rng, hair, w0=.0132, w1=.0100):
        b.sg = sg; b.i0 = int(np.nonzero(C[:, 2] < z0)[0][0]); S = resample(C[None, b.i0:], 90)[0]; S = gaussian_filter(S, (2.5, 0), mode="nearest"); a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]; b.a, b.S = a, S; b.L = a[-1] - .034
        n = both.N[both.tree.query(S, k=12)[1]].mean(1); f_ = smooth(z0 - .030, z0 - .085, S[:, 2])[:, None]; n = HR.unit(n * .6 + HR.unit((S - headC) * [1, 1, 0]) * .4); n = HR.unit(n * (1 - f_) + HR.unit(n * [.35, .6, .5] + [sg * .05, -.75, .05]) * f_); q_ = smooth(z0 + .030, z0 - .030, S[:, 2])[:, None]; n = HR.unit(n * (1 - q_) + HR.unit(np.array([sg * .55, -.85, .05])) * q_); b.n = HR.unit(gaussian_filter(n, (7, 0), mode="nearest")); b.w0, b.w1 = w0, w1; near = cKDTree(hair).query_ball_point(S, .030)
        up = np.zeros(len(S))
        for q, j in enumerate(near):       # how far the loose hair stands out here
            d = hair[j] - S[q]; h = d @ b.n[q]; e = np.linalg.norm(d - h[:, None] * b.n[q], axis=1) < .012; up[q] = np.quantile(h[e], .96) if e.sum() > 6 else 0
        up = np.minimum(up, .019 - .006 * smooth(.20, .32, a)); up = gaussian_filter(np.maximum(gaussian_filter(np.maximum(up, 0), 5), up), 8) + .0072 - .0030 * smooth(.14, .26, a); b.S = S = S + b.n * (up * smooth(-.004, .030, a))[:, None]; b.a = a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]; b.L = a[-1] - .034; b.r = np.random.default_rng(41 + int(sg)); s = np.linspace(-.02, a[-1], 1200); b.sp = s; b.ph = np.cumsum(2 * np.pi / (1.55 * b.w(s))) * (s[1] - s[0]) + (0 if sg > 0 else 1.1); b.no = b.r.normal(0, 1, (6, 60))
    def w(b, s): return np.interp(s, [-.006, .012, .045, b.L - .055, b.L], [b.w0 * .22, b.w0 * .55, b.w0, b.w1, .0056]) * (1 - .30 * smooth(b.L - .008, b.L, s))
    def at(b, s): return np.stack([np.interp(s, b.a, b.S[:, c]) for c in range(3)], -1)
    def frame(b, s): t = HR.unit(b.at(s + .004) - b.at(s - .004)); n = np.stack([np.interp(s, b.a, b.n[:, c]) for c in range(3)], -1); n = HR.unit(n - t * (n * t).sum(-1, keepdims=True)); return t, np.cross(t, n), n
    def core(b, i, s):
        """centre of strand i, its half widths, and its own frame"""
        wob = lambda q, s: np.interp(s, np.linspace(0, b.a[-1], 60), b.no[q])[..., None]
        def c(s): w = b.w(s)[..., None]; f = np.interp(s, b.sp, b.ph)[..., None] + i * 2 * np.pi / 3; t, l, n = b.frame(s); return b.at(s) + l * np.sin(f) * w * .235 * (1 + .06 * wob(i, s)) - n * np.sin(2 * f) * w * .128, w, n
        P, w, n = c(s); T = HR.unit(c(s + .0007)[0] - c(s - .0007)[0]); n = HR.unit(n - T * (n * T).sum(-1, keepdims=True)); fat = 1 + .08 * wob(3 + i, s); return P, (w * .272 * fat)[..., 0], (w * .195 * fat)[..., 0], np.cross(T, n), n
    def mesh(b, step=.0026, side=7):
        """the three strands and a small dark band as tubes: verts, faces, uv, brightness, normals, distance along the braid"""
        vs, fs, us, cs, ns, ss, off = [], [], [], [], [], [], 0; a = np.linspace(0, 2 * np.pi, side + 1); ca, sa = np.cos(a), np.sin(a); s = np.arange(-.006, b.L + .003, step); O = [b.core(i, s) for i in range(3)]; tri = lambda q: 1 - abs(q % 2 - 1)
        def tube(P, r1, r2, l, n, s, u, v, shade):
            nonlocal off; m = len(P); X = P[:, None] + l[:, None] * (ca[None] * r1[:, None])[..., None] + n[:, None] * (sa[None] * r2[:, None])[..., None]; N = HR.unit(l[:, None] * (ca[None] * r2[:, None])[..., None] + n[:, None] * (sa[None] * r1[:, None])[..., None]); i = off + np.arange(m * (side + 1)).reshape(m, -1); turn = (np.cross(X[1:, :-1] - X[:-1, :-1], X[:-1, 1:] - X[:-1, :-1]) * N[:-1, :-1]).sum() > 0; q_ = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); print('## braid faces turned', turn); fs.append(q_[:, ::-1] if turn else q_); vs.append(X.reshape(-1, 3)); ns.append(N.reshape(-1, 3)); us.append(np.stack([np.broadcast_to(u, X.shape[:2]), np.broadcast_to(v[:, None], X.shape[:2])], -1).reshape(-1, 2)); cs.append(shade(X).ravel()); ss.append(np.repeat(s, side + 1)); off += X.shape[0] * X.shape[1]
        u = (BRAID + .04 + .92 * tri(a / np.pi + .5)) / COLS
        for i, (P, r1, r2, l, n) in enumerate(O):
            e = smooth(-.007, .004, s) * (.35 + .65 * smooth(b.L + .003, b.L - .002, s))
            def shade(X): q = np.minimum.reduce([np.sqrt((((X - o[0][:, None]) * o[3][:, None]).sum(-1) / o[1][:, None]) ** 2 + (((X - o[0][:, None]) * o[4][:, None]).sum(-1) / o[2][:, None]) ** 2) for j, o in enumerate(O) if j != i]); nn = b.frame(s)[2]; d = ((X - b.at(s)[:, None]) * nn[:, None]).sum(-1) / (b.w(s)[:, None] * .31); return .02 + .98 * smooth(1.0, 1.75, q) ** 1.9 * smooth(-1.3, .4, d)
            tube(P, r1 * e, r2 * e, l, n, s, u, tri(s / .16 + i * .37), shade)
        c = np.linspace(b.L - .0022, b.L + .0022, 5); t, l, n = b.frame(c); R = b.w(np.full(5, b.L - .006)) * .27 * np.array([.8, 1.06, 1.1, 1.06, .8]); tube(b.at(c), R, R * .85, l, n, c, np.full(side + 1, (BRAID + .02) / COLS), np.linspace(.3, .33, 5), lambda X: np.full(X.shape[:2], .25)); return tuple(np.concatenate(q) for q in (vs, fs, us, cs, ns, ss))
    def wisps(b, rng, k):
        """a few hairs that have worked loose, and the small loose ends below the band"""
        n = int(46 * k); s0 = rng.uniform(.0, b.L - .02, n); L = rng.uniform(.014, .034, n); t = np.linspace(0, 1, 7)[None]; s = s0[:, None] + t * L[:, None]; f = b.frame(s); a = rng.uniform(-.2, 3.3, n)[:, None, None]; o = f[1] * np.cos(a) + f[2] * np.sin(a); w = b.w(s)[..., None]; P = b.at(s) + (f[1] * np.cos(a) * .50 + f[2] * np.sin(a) * .34) * w + o * (smooth(.2, 1, t) ** 1.5 * rng.uniform(.001, .006, (n, 1)))[..., None]; out = [("wisp", relax(P), .0030 * rng.uniform(.6, 1.3, n), rng.integers(6, 8, n), np.full(n, .95))]
        n = int(26 * k); L = rng.uniform(.014, .030, n); x = np.linspace(0, 1, 8)[None]; s = b.L + x * L[:, None]; f = b.frame(np.minimum(s, b.a[-1] - .004)); a = rng.uniform(0, 6.3, n)[:, None, None]; rr = ((.0011 + .0012 * np.sin(np.pi * np.minimum(x * .9, 1))) * (1 - .45 * x))[..., None] * rng.uniform(.6, 1.3, (n, 1, 1)); out.append(("wisp", b.at(s) + (f[1] * np.cos(a) + f[2] * np.sin(a) * .7) * rr, .0040 * rng.uniform(.7, 1.3, n), rng.integers(4, 7, n), np.full(n, .85))); return out

LEAN = {}      # how far the cards of a group turn from the head toward the viewer in front, per strand
def cards(groups, headC, ez, rng):
    """One mesh from all groups. Returns verts, faces, uv, normals, vertex colours, and (points, index) per group for skinning."""
    vs, fs, uvs, nn_, cs, info, off = [], [], [], [], [], [], 0
    for name, S, width, col, br in groups:
        m, k = S.shape[:2]; t = HR.unit(np.gradient(S, axis=1)); o = HR.unit(np.where(S[..., 2:] < ez - .05, (S - headC) * [1, 1, 0], S - headC)); tilt = rng.normal(0, .07, (m, 1, 3)); le = LEAN.get(name, np.zeros(m))[:, None] * smooth(ez + .045, ez - .005, S[..., 2]); o = HR.unit(o * (1 - le[..., None]) + np.stack([.45 * np.sign(S[..., 0]), -np.ones((m, k)), 0 * S[..., 0]], -1) * le[..., None]); sd = HR.unit(np.cross(t, o + tilt)); tt = np.linspace(0, 1, k); pr = np.minimum(1, (.10 + 3.5 * tt) * (1 - .92 * smooth(.45, 1, tt) * (name == "roots")) if name in ("roots", "edge") else (.04 + 4. * tt) if name == "bangs" else (.10 + 3.2 * tt) if name in ("fringe", "lock", "tress") else (.05 + 5. * tt) if name == 'long' else (.22 + 5. * tt)) * (1 - {"long": .42, "bangs": .90, "over": .70, "fringe": .30, "lock": .12, "tress": .88}.get(name, 0) * smooth(.84 if name == "long" else .42 if name == 'tress' else .66, 1, tt)); pr = np.where((col == ONE)[:, None], np.maximum(pr, .92), pr) if name in ('bangs', 'loose') else pr; w = (width[:, None] * pr * .5)[..., None]
        v = np.stack([S - sd * w, S + sd * w], 2).reshape(-1, 3); i = off + np.arange(m * k * 2).reshape(m, k, 2); f = np.stack([i[:, :-1, 0], i[:, :-1, 1], i[:, 1:, 1], i[:, 1:, 0]], -1).reshape(-1, 4)
        fl = rng.random(m) < .5; u0 = (col + .02) / COLS; u1 = (col + .98) / COLS; ua, ub = np.where(fl, u1, u0), np.where(fl, u0, u1); vv = np.broadcast_to(1 - np.interp(np.linspace(0, 1, k), [0, .84, 1], [.004, .47, .996]), (m, k)) if name == 'long' else np.broadcast_to(1 - np.linspace(.004, .996, k), (m, k)) if name not in ('roots', 'baby', 'lock', 'fringe', 'tress') else rng.uniform(.80, .995, (m, 1)) - np.linspace(0, .4, k)[None] if name == 'roots' else np.broadcast_to(1 - np.interp(np.linspace(0, 1, k), [0, 1 - 2.4 / k, 1], [.004, .56, .996]), (m, k)) if name in ('lock', 'fringe', 'tress') else np.where((col == ONE)[:, None], np.linspace(.985, .02, k)[None], np.linspace(.55, .02, k)[None]) * rng.uniform(.8, 1., (m, 1)); uv = np.stack([np.stack([np.broadcast_to(ua[:, None], (m, k)), vv], -1), np.stack([np.broadcast_to(ub[:, None], (m, k)), vv], -1)], 2).reshape(-1, 2)
        c = np.cross(sd, t); c *= np.sign((c * o).sum(-1, keepdims=True)); n0 = HR.unit(o * .7 + c * .5); n = np.stack([HR.unit(n0 - sd * .35), HR.unit(n0 + sd * .35)], 2).reshape(-1, 3); b = np.repeat((br[:, None] * np.exp(rng.normal(0, .06, (m, 1))) * np.linspace(.85, 1.05, k)[None])[..., None], 2, 2).reshape(-1)
        vs.append(v); fs.append(f); uvs.append(uv); nn_.append(n); cs.append(b); info.append((name, S, i)); off += len(v)
    return np.concatenate(vs), np.concatenate(fs), np.concatenate(uvs), np.concatenate(nn_), np.concatenate(cs), info

def follow(o, S, idx, SL, il):
    """loose hairs take the weights of the nearest long card so they move with it"""
    tr = cKDTree(SL.reshape(-1, 3)); m, k = S.shape[:2]; j = tr.query(S.reshape(-1, 3))[1]; src = il.reshape(-1, 2)[j, 0]; me = o.data
    for (a, b), q in zip(idx.reshape(-1, 2), src):
        for g in [(g.group, g.weight) for g in me.vertices[int(q)].groups]: o.vertex_groups[g[0]].add([int(a), int(b)], g[1], "REPLACE")

# ---------------------------------------------------------------- lids, clothes
def lids(o, V, W, piv, ang=(.74, .10)):
    """gives each point of the lid margins exactly the share of the turn that takes it to the line where the closed lids meet"""
    rg = V[RING]; bod = W("body") > .5; a, b = rg[rg[:, 0].argmin()], rg[rg[:, 0].argmax()]; up = rg[:, 2] >= a[2] + (rg[:, 0] - a[0]) / (b[0] - a[0]) * (b[2] - a[2]); xs = np.linspace(a[0], b[0], 80); hi = []
    for m in (up, ~up): q = np.unique(np.r_[rg[m], [a, b]], axis=0); q = q[np.argsort(q[:, 0])]; hi.append(np.interp(xs, q[:, 0], q[:, 2]))
    gap = np.maximum(hi[0] - hi[1], 0); t_ = np.linspace(0, 1, 80); w_ = np.r_[30, np.ones(78), 30]; lo_ = hi[1] + np.minimum(.14 * gap, .0008); meet = np.polyval(np.polyfit(t_, lo_, 3, w=w_), t_); meet += 4 * t_ * (1 - t_) * max(0, float((hi[1] - meet)[8:-8].max())); turn = lambda n, th: (n[:, 1] - piv[1]) * math.sin(th) + (n[:, 2] - piv[2]) * (math.cos(th) - 1)
    for s, sg in (("L", 1), ("R", -1)):
        q = V * [sg, 1, 1]; near = np.nonzero(bod & (np.linalg.norm(q - rg.mean(0), axis=1) < .030) & (q[:, 1] < piv[1] - .004))[0]; d, i = cKDTree(rg).query(q[near]); n, isup = rg[i], up[i]; go = np.interp(n[:, 0], xs, meet) - n[:, 2]
        need = np.clip(np.where(isup, (go - .00025) / turn(n, ang[0]), go / turn(n, -ang[1])), 0, 1); k = smooth(.0115, .0028, d)
        for v, a_, u, n_ in zip(near, k, isup, need):
            if a_ < .02: continue
            gs = {o.vertex_groups[g.group].name: g.weight for g in o.data.vertices[int(v)].groups}; gs = {n: w for n, w in gs.items() if n in BONES(o)}; g = f"orbicularis0{3 if u else 4}.{s}"; new = {n: w * (1 - a_) for n, w in gs.items()}; new[g] = new.get(g, 0) + a_ * n_; new["head"] = new.get("head", 0) + a_ * (1 - n_)
            for n, w in new.items(): (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([int(v)], float(w), "REPLACE")
    print("## lids: gap mm", round(1000 * float(gap.max()), 2), "largest share", round(float(need.max()), 2))
def lipside(V):
    """+1 on the upper lip, -1 on the lower one, also inside the mouth, where position alone does not tell"""
    st, mc = V[ID["stom"]], V[ID["mouth"]]; e = V[:, 2] - st[2] - (mc[2] - st[2]) * np.clip(abs(V[:, 0]) / mc[0], 0, 1) ** 1.6; q = np.clip(e / .0010, -1, 1); m = mirror(V)
    for r in LIP:
        for ids, v in ((r[:10], 1), (r[13:], -1)): q[ids] = v; q[m[ids]] = v
        q[r[10:13]] = 0; q[m[r[10:13]]] = 0
    return q
def smile_base(P, side, M):
    """the broad stretch the small closed smile is taken from: corners out and up, cheeks raised, a soft fold from the nose to the mouth"""
    p = M.p; mc, st, al, ut, lb, sb = (p[k] for k in ("mouth", "stom", "ala", "uptop", "lowbot", "subn")); x, y, z = P.T; ax, sg = abs(x), np.sign(x); hw = mc[0]; u = ax / hw; uc = np.clip(u, 0, 1); far = np.maximum(ax - hw, 0); rise = (mc[2] - st[2]) * uc ** 1.6; e = z - st[2] - rise; H, h = ut[2] - st[2], st[2] - lb[2]; on = smooth(mc[1] + .060, mc[1] + .030, y) * (z > st[2] - .060) * (z < M.ez - .004); U = np.zeros_like(P); G = lambda c, r: np.exp(-((ax - c[0]) / r[0]) ** 2 - ((y - c[1]) / r[1]) ** 2 - ((z - c[2]) / r[2]) ** 2)
    dx = .0120 * np.where(u < 1, uc ** 1.1, np.exp(-(far / .021) ** 2)) * np.exp(-(np.maximum(abs(e) - .006, 0) / .015) ** 2); U[:, 0] = sg * dx; U[:, 1] = .0026 * (1 - uc ** 2) * np.exp(-(e / .012) ** 2) + .70 * dx * smooth(.1, 1., u); out = np.exp(-(far / .015) ** 2)
    uo = np.clip(uc / .93, 0, 1); zu = .0071 - .0029 * uo ** 2.0 - rise; zl = -.0043 + .0085 * uo ** 1.8 - rise; t = np.clip(e / H, 0, 1); a = (zu - .0026 * t * (1 - .5 * uc ** 2)) * smooth(sb[2] - st[2] + .001 + .010 * uc, H, e) * out; t = np.clip(-e / h, 0, 1); b = (zl + .0030 * t) * smooth(-h - .020, -h, e) * out; U[:, 2] = np.where(side > 0, side, 0) * a + np.where(side < 0, -side, 0) * b + (1 - abs(side)) * .5 * (a + b)
    dp = y - st[1]; xs = np.clip((ax + dx) / (hw + .0105), 0, 1); cap = st[2] - .0057 + .0085 * np.clip(xs / .93, 0, 1) ** 1.8 - .25 * np.maximum(dp - .0035, 0); q = (side < 0) * smooth(.0030, .0045, dp) * (dp < .030) * smooth(.96, .80, xs); U[:, 2] -= q * np.maximum(z + U[:, 2] - cap, 0)   # the inside of the lower lip stays below its edge, in front of the teeth
    k = G([.041, al[1] + .020, al[2] + .001], [.017, .03, .016]); U += np.c_[sg * .0020 * k, -.0070 * k, .0104 * k]; k = G([.060, al[1] + .045, al[2] - .010], [.018, .035, .022]); U += np.c_[sg * .0028 * k, -.0012 * k, .0030 * k]; k = G([.031, M.eyeC["L"][1] - .014, M.ez - .0145], [.014, .02, .0056]); U += np.c_[0 * k, -.0026 * k, .0050 * k]; k = G([.032, M.eyeC['L'][1] - .012, M.ez - .0068], [.013, .02, .0036]); U += np.c_[0 * k, -.0004 * k, .0018 * k]; U[:, 0] += sg * .0010 * G(al, [.007, .012, .008])
    jaw = smooth(lb[2] - .001, lb[2] - .016, z) * smooth(lb[2] - .070, lb[2] - .036, z) * smooth(-.062, -.112, y); U[:, 2] -= .0042 * jaw; k = G([.052, mc[1] + .035, mc[2] - .006], [.017, .035, .017]); U += np.c_[sg * .0026 * k, -.0012 * k, 0 * k]
    q0, q1 = np.array([al[0] + .0035, al[2] + .004]), np.array([hw + .0070, mc[2] + .0010]); d = q1 - q0; L = np.linalg.norm(d); d = d / L; v = np.c_[ax, z] - q0; s_ = v @ d / L; n = v @ np.array([-d[1], d[0]]) * np.sign(-d[1]); w = smooth(-.10, .22, s_) * smooth(1.12, .80, s_) * (y < al[1] + .035); f = w * (-.0013 * np.exp(-(n / .0034) ** 2) + .0014 * np.exp(-((n - .0066) / .0048) ** 2)); U += np.c_[sg * .55, np.full(len(P), -.83), 0 * x] * f[:, None]; return U * on[:, None]

def smile_closed(P, side, M):
    """the small smile: cheeks and lids as in a wide one, both lips on one line whose ends rise"""
    D = smile_base(P, side, M); mc, st = M.p["mouth"], M.p["stom"]; ax = abs(P[:, 0]); u = np.minimum(1, ax / mc[0]); e = abs(P[:, 2] - st[2] - (mc[2] - st[2]) * u ** 1.6); w = np.exp(-(np.maximum(ax - mc[0], 0) / .015) ** 2) * (1 - smooth(.005, .019, e)) * smooth(mc[1] + .055, mc[1] + .030, P[:, 1]); w = w * (abs(D).sum(1) > 0)
    return np.c_[D[:, 0] * .72, D[:, 1] * .72, w * (.0056 * u * u + .0003) + (1 - w) * D[:, 2] * .8]
# the open smile in millimetres from the seam of the lips (middle, quarter, half, three quarters, corner of the mouth): a nearly straight inner edge above, a deep bow below, both lips running out thin into soft level corners
SMILE = dict(half=.0326, corner=.0094, t=np.array([0, .25, .5, .75, .93, 1.]), up=np.array([4.1, 4.1, 3.2, 1.6, .5, 0]) / 1e3, inup=np.array([-2.5, -2.35, -1.75, -.85, -.2, 0]) / 1e3, inlow=np.array([-11.7, -11.0, -8.6, -4.8, -1.4, 0]) / 1e3, low=np.array([-17.6, -16.8, -13.3, -7.6, -2.5, 0]) / 1e3)
def smile(P, side, M):
    """where every point of the face goes in a warm open smile: both edges of both lips are led onto the lines of SMILE, the cheeks round up and forward, the lower lids rise, a soft fold runs from the nose past the mouth"""
    p = M.p; mc, st, al, sb = (p[k] for k in ("mouth", "stom", "ala", "subn")); x, y, z = P.T; ax, sg = abs(x), np.sign(x); hw, Zu, Zl, Zm = lipcurves(M); u = ax / hw; uc = np.clip(u, 0, 1); far = np.maximum(ax - hw, 0); U = np.zeros_like(P); G = lambda c, r: np.exp(-((ax - c[0]) / r[0]) ** 2 - ((y - c[1]) / r[1]) ** 2 - ((z - c[2]) / r[2]) ** 2)
    on = smooth(mc[1] + .060, mc[1] + .030, y) * (z > st[2] - .060) * (z < M.ez - .004); xe = np.minimum(ax, hw); zu, zl, zm = Zu(xe), Zl(xe), Zm(xe); e = z - zm; c = lambda k: PchipInterpolator(SMILE["t"], SMILE[k])(uc) + st[2] + SMILE["corner"]
    dx = (SMILE["half"] - hw) * np.where(u < 1, uc ** 1.08, np.exp(-(far / .019) ** 2)) * np.exp(-(np.maximum(abs(e) - .007, 0) / .016) ** 2); U[:, 0] = sg * dx; U[:, 1] = .0024 * (1 - uc ** 2) * np.exp(-(e / .012) ** 2) + .62 * dx * smooth(.1, 1., u); out = np.exp(-(far / .013) ** 2)
    hu = np.maximum(zu - zm, .0012); hl = np.maximum(zm - zl, .0012); t = np.clip(e / hu, 0, 1); a = (c("inup") - zm) * (1 - t) + (c("up") - zu) * t; a = a * smooth(np.maximum(sb[2] - st[2] + .001, zu - st[2] + .007), zu - st[2], z - st[2]) * out
    t = np.clip(-e / hl, 0, 1); b = (c("inlow") - zm) * (1 - t) + (c("low") - zl) * t; b = b * smooth(zl - .024, zl, z) * out; U[:, 2] = np.where(side > 0, side, 0) * a + np.where(side < 0, -side, 0) * b + (1 - abs(side)) * .5 * (a + b)
    dp = y - st[1]; q = (side < 0) * smooth(.0030, .0045, dp) * (dp < .030) * smooth(.99, .85, uc); U[:, 2] -= q * np.maximum(z + U[:, 2] - (c("inlow") - .0012 - .25 * np.maximum(dp - .0035, 0)), 0)   # the inside of the lower lip stays below its edge, in front of the teeth
    k = G([.040, al[1] + .018, al[2] - .001], [.017, .03, .015]); U += np.c_[sg * .0030 * k, -.0062 * k, .0092 * k]; k = G([.036, M.eyeC["L"][1] - .012, M.ez - .0215], [.018, .02, .0070]); U += np.c_[0 * k, -.0030 * k, .0010 * k]; k = G([.056, al[1] + .042, al[2] - .010], [.018, .035, .022]); U += np.c_[sg * .0022 * k, -.0010 * k, .0026 * k]; k = G([.031, M.eyeC["L"][1] - .014, M.ez - .0145], [.014, .02, .0056]); U += np.c_[0 * k, -.0024 * k, .0036 * k]; k = G([.032, M.eyeC["L"][1] - .012, M.ez - .0068], [.013, .02, .0036]); U += np.c_[0 * k, -.0004 * k, .0010 * k]; k = G([.031, M.eyeC["L"][1] - .014, M.ez - .0105], [.0105, .02, .0026]); U += np.c_[0 * k, -.0013 * k, .0006 * k]; U[:, 0] += sg * .0011 * G(al, [.007, .012, .008])
    jaw = smooth(-.0100, -.0240, z - st[2]) * smooth(-.082, -.046, z - st[2]) * smooth(-.062, -.112, y); U[:, 2] -= .0030 * jaw
    q0, q1 = np.array([al[0] + .0040, al[2] + .001]), np.array([SMILE["half"] + .0030, st[2] + .0040]); d = q1 - q0; L = np.linalg.norm(d); d = d / L; v = np.c_[ax, z] - q0; s_ = v @ d / L; n = v @ np.array([-d[1], d[0]]) * np.sign(-d[1]) + .0022 * np.sin(np.pi * np.clip(s_, 0, 1)); w = smooth(-.12, .25, s_) * smooth(1.25, .70, s_) * (y < al[1] + .035); f = w * (-.0012 * np.exp(-(n / .0042) ** 2) + .0008 * np.exp(-((n - .0090) / .0070) ** 2)); U += np.c_[sg * .55, np.full(len(P), -.83), 0 * x] * f[:, None]; return U * on[:, None]

def upper_teeth(M, seed=6):
    """ten upper teeth on an arch that follows the lip, from second premolar to second premolar, each with its own width, length and tone: verts, faces, colours"""
    st = M.p["stom"]; W_ = np.array([8.7, 6.9, 7.3, 6.4, 6.0]) / 1e3; Lg = np.array([10.6, 9.3, 9.8, 8.0, 6.6]) / 1e3; tip = np.array([-1.0, -.10, .25, 1.75, 3.1]) / 1e3; r = np.random.default_rng(seed); X = np.linspace(0, .034, 400); Y = 19. * X ** 2; S = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]; vs, fs, cs, off = [], [], [], 0; na, nv = 26, 13; an = np.linspace(0, 2 * np.pi, na, endpoint=False)
    for sg in (1, -1):
        s0 = .00005
        for i in range(5):
            w = W_[i] * r.uniform(.90, 1.07); m = s0 + w / 2; s0 += w + .00001; x, y = np.interp(m, S, X), np.interp(m, S, Y); t = np.array([1, 38. * x]); t /= np.linalg.norm(t); n = np.array([t[1], -t[0]]); v = np.linspace(0, 1, nv) ** .85; roll = r.normal(0, .018); twist = r.normal(0, .040); L = Lg[i] * r.uniform(.98, 1.03); zt = tip[i] + r.normal(0, .00040) + .00022 * (i == 0) * sg
            half = 1.002 * w / 2 * (.96 + .04 * smooth(0, .35, v)) * (1 - .02 * smooth(.88, 1, v) ** 1.5 - (.26 if i == 2 else .22 if i > 2 else .21 if i == 1 else .13) * smooth(.80, 1, v) ** 1.8); thick = np.interp(v, [0, .5, .9, 1], [.0062, .0052, .0028, .0016]) * (1.15 if i > 2 else 1); bulge = .0007 * np.sin(np.pi * np.clip(v * .85 + .12, 0, 1)); lean = -.0009 * (1 - v)
            ca, sa = np.cos(an), np.sin(an); px = np.sign(ca) * abs(ca) ** .66; py = np.sign(sa) * abs(sa) ** .90; a = half[:, None] * px[None]; b = thick[:, None] * .5 * (py[None] - 1) + bulge[:, None] * (py > 0) * (1 - px ** 2)[None] + lean[:, None]; a, b = a * math.cos(twist) - b * math.sin(twist), a * math.sin(twist) + b * math.cos(twist); z = zt + L * (1 - v)[:, None] + roll * a + .0017 * smooth(.76, 1, v)[:, None] * abs(px)[None] ** 3.0 * [.8, .95, 1.15, .9, .8][i] * np.where(px * sg > 0, 1.12, .8)[None] - .00035 * (1 - (a / half[:, None].max()) ** 2) * smooth(.8, 1, v)[:, None] * (i < 2)
            Q = np.stack([sg * (x + t[0] * a + n[0] * b), st[1] + .0074 + y + t[1] * a + n[1] * b, st[2] + z * np.ones_like(a)], -1); k = off + np.arange(na * nv).reshape(nv, na); j = np.roll(k, -1, 1); f = np.stack([k[:-1], k[1:], j[1:], j[:-1]], -1).reshape(-1, 4); kc = off + na * nv + np.arange(na); cap = [[int(q) for q in kc]]; f = f if sg < 0 else f[:, ::-1]; cap = cap if sg < 0 else [cap[0][::-1]]
            tone = np.array([.930, .775, .585]) * (np.array([1, .95, .88, .87, .86])[i] * r.uniform(.95, 1.03)) * np.array([1, [1, .99, .955, .98, .98][i], [1, .97, .88, .94, .94][i]]) * np.array([1, r.uniform(.985, 1.01), r.uniform(.95, 1.02)]); c = tone * (1 - .28 * smooth(.45, 0, v)[:, None] * [.6, 1, 1.35]) * (1 - .10 * smooth(.85, 1, v)[:, None] * [1.3, 1., .7]); c = np.where((v < .10)[:, None], [.17, .062, .055], c); c = c * np.array([[1, 1, 1], [.90, .885, .865], [.64, .605, .555], [.30, .255, .21], [.11, .084, .064]][i]); c = c * (1 - .55 * smooth(.0050, .0085, z)[:, :1] * [.75, 1., 1.05]); c = np.repeat(c[:, None], na, 1) * (1 - .54 * (smooth(.80, 1, abs(px)) ** 1.5)[None, :, None] * [.62, 1, 1.18]) * np.where(py < -.1, .62, 1)[None, :, None]
            vs += [Q.reshape(-1, 3), Q[-1] + [0, .0004, .0009]]; fs += f.tolist() + cap; cs += [c.reshape(-1, 3), np.tile(c[-1].mean(0) * [.62, .50, .42], (na, 1))]; off += na * nv + na
    return np.concatenate(vs), fs, np.concatenate(cs)
_B = {}
def BONES(o):
    if o.name not in _B: _B[o.name] = {b.name for b in o.parent.data.bones}
    return _B[o.name]

def lash_weights(o, body, V):
    """each lash takes the weights of the lid margin it grows from, so nothing floats in a blink"""
    c = coords(o.data).reshape(-1, 4, 2, 3); sg = np.sign(c[..., 0].mean()); P = c[:, 0].mean(1) * [sg, 1, 1]; rg = V[RING]; ids = np.array(RING); m = mirror(V); ids = ids if sg > 0 else m[ids]; d, i = cKDTree(rg).query(P, k=2); w = 1 / (d + 1e-5); w /= w.sum(1, keepdims=True); [o.vertex_groups.remove(g) for g in list(o.vertex_groups)]
    for k in range(len(P)):
        acc = {}
        for a, j in zip(w[k], i[k]):
            for g in body.data.vertices[int(ids[j])].groups:
                n = body.vertex_groups[g.group].name
                if n in BONES(body): acc[n] = acc.get(n, 0) + a * g.weight
        for n, a in acc.items(): (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add(list(range(k * 8, k * 8 + 8)), float(a), "REPLACE")

def copy_weights(o, src, blur=None, it=0, only=None):
    """nearest vertex weights from another garment, eased a little"""
    names = [g.name for g in src.vertex_groups]; W = np.zeros((len(src.data.vertices), len(names)))
    for v in src.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    d, i = cKDTree(coords(src.data)).query(coords(o.data), k=6); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); Q = (W[i] * w[..., None]).sum(1)
    if it: Q = blur(o, Q, it)
    for j in np.nonzero(Q.max(0) > .01)[0]:
        if only and names[j] not in only: continue
        g = o.vertex_groups.new(name=names[j])
        for v in np.nonzero(Q[:, j] > .01)[0]: g.add([int(v)], float(Q[v, j]), "REPLACE")

def skirt_weights(top, legs, c, sk, lc, lt, lw, z0, hipz):
    """from just under the sash the skirt belongs to the thigh beneath it; the two sides share the middle"""
    f = smooth(z0 + .012, hipz - .005, c[:, 2]); P = {sg: np.c_[sg * np.maximum(abs(c[sk, 0]), .065), c[sk, 1:]] for sg in (1, -1)}; J = {sg: lt.query(P[sg], k=4)[1] for sg in P}; share = smooth(-.040, .040, c[sk, 0])
    for n, i in enumerate(sk):
        w = {top.vertex_groups[g.group].name: g.weight * (1 - f[i]) for g in top.data.vertices[i].groups}
        for sg, h in ((1, share[n]), (-1, 1 - share[n])):
            for j in J[sg][n]:
                for k, v in lw[j].items(): w[k] = w.get(k, 0) + v * f[i] * h / 4
        for g in [g.group for g in top.data.vertices[i].groups]: top.vertex_groups[g].remove([int(i)])
        for k, v in w.items():
            if v > .008: (top.vertex_groups.get(k) or top.vertex_groups.new(name=k)).add([int(i)], v, "REPLACE")

def fit_robe(c, tor, V, lc, zs, zend, cy):
    """below the ribs the robe keeps a small even distance from the body (and, at the hem, from the trousers)"""
    na, nz = 72, 60; Z = np.linspace(zend - .01, zs + .10, nz); H = np.full((nz, na), np.nan)
    for q, zmax in ((V, 9.), (lc, zend + .05)):
        q = q[(q[:, 2] > Z[0] - .02) & (q[:, 2] < min(Z[-1] + .02, zmax)) & (abs(q[:, 0]) < .23)]; a = np.arctan2(q[:, 0], -(q[:, 1] - cy)); r = np.hypot(q[:, 0], q[:, 1] - cy)
        for i, z in enumerate(Z):
            for j in range(na):
                t = -np.pi + (j + .5) * 2 * np.pi / na; m = (abs((a - t + np.pi) % (2 * np.pi) - np.pi) < .13) & (abs(q[:, 2] - z) < .014)
                if m.any(): H[i, j] = np.nanmax([H[i, j], r[m].max()])
    ai = np.arange(na)
    for i in range(nz):
        ok = ~np.isnan(H[i])
        if ok.sum() > 6: H[i] = np.interp(ai, np.r_[ai[ok] - na, ai[ok], ai[ok] + na], np.tile(H[i][ok], 3))
        else: H[i] = H[i - 1]
    from scipy.ndimage import maximum_filter1d
    th_ = -np.pi + (ai + .5) * 2 * np.pi / na; bk = smooth(1.2, 1.9, abs(th_)); Hm = maximum_filter1d(H, 13, axis=1, mode="wrap"); i0 = int(np.searchsorted(Z, zs - .03))
    for i in range(min(i0, nz - 2), -1, -1): Hm[i] = np.maximum(Hm[i], Hm[i + 1])      # behind it hangs straight down from the widest place
    H = H + (Hm - H) * bk * smooth(zs - .01, zs - .09, Z)[:, None]; H = gaussian_filter(H, (3., 1.8), mode=("nearest", "wrap")); a = np.arctan2(c[:, 0], -(c[:, 1] - cy)); r = np.hypot(c[:, 0], c[:, 1] - cy)
    from scipy.ndimage import map_coordinates
    b = map_coordinates(H, [np.clip((c[:, 2] - Z[0]) / (Z[1] - Z[0]), 0, nz - 1), (a + np.pi) / (2 * np.pi) * na - .5], order=1, mode="grid-wrap"); w = tor * smooth(zs + .075, zs + .02, c[:, 2]); lim = b + np.interp(c[:, 2], [zend, zend + .10, zs], [.022, .022, .010]); g = r.clip(1e-4); k = 1 + (lim / g - 1) * w; q = c.copy(); q[:, 0] *= k; q[:, 1] = cy + (c[:, 1] - cy) * k; return q

def robe_front(top, body, rig, zs, yc, mk):
    """closes the front, opens a deep V over a white top, and lays a folded band along its edge that crosses over at the sash"""
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new(); bm.from_mesh(top.data); zv = zs + .062; ed = [v for v in bm.verts if v.is_boundary and v.co.y < yc - .03 and v.co.z < zv + .10]; lo = min(v.co.z for v in ed); ed = [v for v in ed if abs(v.co.x) < .07 and (v.co.z > lo + .004 or any(e.other_vert(v).co.z > lo + .008 and e.is_boundary for e in v.link_edges))]; mid = np.median([v.co.x for v in ed])
    L = sorted([v for v in ed if v.co.x > mid], key=lambda v: v.co.z); Rr = [v for v in ed if v.co.x <= mid]; zz = np.array([v.co.z for v in L]); LL = np.array([v.co[:] for v in L])
    for v in Rr:
        k = [np.interp(v.co.z, zz, LL[:, a]) for a in (0, 1)]; m = [(k[0] + v.co.x) / 2, min(k[1], v.co.y)]; v.co.x, v.co.y = m
    for v in L:
        rz = np.array([[q.co.z, q.co.x, q.co.y] for q in Rr]); j = abs(rz[:, 0] - v.co.z).argmin(); v.co.x, v.co.y = rz[j, 1], rz[j, 2]
    bmesh.ops.remove_doubles(bm, verts=L + Rr, dist=.0045); bm.verts.ensure_lookup_table(); print('## front closed, open edges left', sum(e.is_boundary and max(abs(v.co.x) for v in e.verts) < .07 and max(v.co.z for v in e.verts) < zv and min(v.co.z for v in e.verts) > lo + .004 and e.verts[0].co.y < yc - .03 for e in bm.edges)); tree = BVHTree.FromBMesh(bm)
    q = np.array([v.co[:] for v in bm.verts]); bm.normal_update(); global ROBE; ROBE = (q, np.array([v.normal[:] for v in bm.verts]))
    zt = 1.372; xl = lambda z: .064 * np.clip((z - zv) / (zt - zv), 0, 1.2) ** .82
    def front(x, z): h = tree.ray_cast(Vector((x, yc - .5, z)), Vector((0, 1, 0)))[0]; return h if h is not None and h.y < yc else tree.find_nearest(Vector((x, yc - .08, z)))[0]
    parts = []; EDGE = []
    for sg, lift in ((1, .0045), (-1, .0010)):          # her left side lies on top
        zz = np.linspace(zt, zv, 16); P = [front(sg * xl(z), z)[:] for z in zz]
        if sg > 0: zz = np.linspace(zv, zs - .004, 7)[1:]; P += [front(-.062 * (zv - z) / (zv - zs), z)[:] for z in zz]
        else: P += [front(.012 * k, zv - .012 * k)[:] for k in (1, 2)]
        P = np.array(P); sh = [tree.find_nearest(Vector((sg * x, y, z)))[0][:] for x, y, z in ((-.016, .0500, 1.402), (0, .0505, 1.402), (.028, .047, 1.406), (.052, .036, 1.412), (.070, .014, 1.414), (.078, -.012, 1.408), (.074, -.036, 1.394))]; P = np.r_[np.array(sh), P]
        S = resample(P[None], 46)[0]; S = np.stack([gaussian_filter(S[:, a], 1.4, mode="nearest") for a in range(3)], 1); N = np.array([tree.find_nearest(Vector(q))[1][:] for q in S]); N = HR.unit(np.stack([gaussian_filter(N[:, a], 2.) for a in range(3)], 1)); cenb = np.array([0, yc, 0]); N *= np.sign(((S - cenb) * [1, 1, 0] * N).sum(1) + N[:, 2] * .05 + 1e-9)[:, None]; tg = HR.unit(np.gradient(S, axis=0)); sd = np.cross(tg, N); sd *= np.sign((sd * np.array([sg, 0, 0])).sum(1).mean()); rows = []
        EDGE.append((S, sd, N)); g_ = 0
        for w, h in ((.010, -.032), (.004, -.007), (-.0015, -.001), (-.001, .0030), (.004, .0050), (.013, .0052), (.022, .0050), (.030, .0046), (.0335, .0030), (.0345, -.0010)):
            q = S + sd * w; q = np.array([tree.find_nearest(Vector(a))[0][:] for a in q]) if w > .003 and h > -.005 else q; rows.append(q + N * (h + lift + .0006 * np.sin(np.arange(46) * .9 + w * 200))[:, None])
        v = np.concatenate(rows); i = np.arange(10 * 46).reshape(10, 46); parts.append((v, np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)))
    es, ed_, en = (np.concatenate([e[a] for e in EDGE]) for a in range(3)); et = cKDTree(es)
    def stands(c): c = np.array(c); d_, i_ = et.query(c); return c[2] > 1.355 and d_ < .095 and (c - es[i_]) @ ed_[i_] < .005
    kill = [f for f in bm.faces if stands(f.calc_center_median()) or (c := f.calc_center_median()).y < yc - .02 and c.z > zv - .004 and abs(c.x) < xl(c.z) + .010]; bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.verts.ensure_lookup_table(); loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context="VERTS"); bm.to_mesh(top.data); bm.free()
    v = np.concatenate([p[0] for p in parts]); f = np.concatenate([parts[0][1], parts[1][1] + len(parts[0][0])]); band = mk("band", v, f.tolist()); copy_weights(band, top, only=BONES(body)); band.parent = top.parent
    # white top under the robe: from the bust line down, a little away from the skin
    B = BVHTree.FromPolygons([tuple(q) for q in coords(body.data)], [p.vertices[:] for p in body.data.polygons]); xs, zc = np.linspace(-.100, .100, 33), 1.252; zs_ = np.linspace(zv - .055, zc, 30); G = np.zeros((30, 33, 3))
    for r_, z in enumerate(zs_):
        for c_, x in enumerate(xs):
            h = B.ray_cast(Vector((x, yc - .5, z)), Vector((0, 1, 0)))[0]; G[r_, c_] = x, (h.y if h is not None and h.y < yc else yc - .06), z
    y = G[..., 1].copy()
    for _ in range(40): y = np.minimum(gaussian_filter(y, (.8, 1.2), mode="nearest"), G[..., 1])       # the cloth spans the hollows
    y = gaussian_filter(y, 1.) - .0055 - .0007 * np.sin(G[..., 0] * 170 + 2.5 * np.sin(G[..., 2] * 70)); zz = G[..., 2] + .010 * (G[..., 0] / .05).clip(-1.3, 1.3) ** 2 * smooth(zc - .05, zc, G[..., 2])
    for r_ in range(30):
        for c_ in range(33):
            h = tree.ray_cast(Vector((xs[c_], yc - .5, zz[r_, c_])), Vector((0, 1, 0)))[0]; out = smooth(-.004, .012, abs(xs[c_]) - xl(zz[r_, c_]))
            if h is not None: y[r_, c_] = max(y[r_, c_], h.y - .001 + .010 * out)
    G[..., 1], G[..., 2] = y, zz; hem = G[-1] + [0, .007, -.0015]; G = np.r_[G, hem[None]]; i = np.arange(31 * 33).reshape(31, 33); cam = mk("cami", G.reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4).tolist()); copy_weights(cam, body, only=BONES(body)); cam.parent = top.parent; md = cam.modifiers.new("Armature", "ARMATURE"); md.object = rig
    [x.select_set(False) for x in bpy.context.selected_objects]; band.select_set(True); top.select_set(True); bpy.context.view_layer.objects.active = top; bpy.ops.object.join(); top.data.shade_smooth(); return cam

def sash(tb, zs, yc, tube):
    """a flat creased linen band, a small knot and two flat loops; the hanging ends are cloth in the game"""
    from mathutils import Vector
    n = 96; an = np.linspace(0, 2 * np.pi, n, endpoint=False); rows = np.linspace(-1, 1, 11); vs = []; R0 = []
    for dz in (-.018, 0, .018):
        r = []
        for a in an: d = Vector((math.sin(a), -math.cos(a), 0)); h = tb.ray_cast(Vector((0, yc, zs + dz)) + d * .45, -d); r.append(.45 - h[3] if h[0] else .13)
        r = np.array(r); r = np.minimum(r, gaussian_filter(np.minimum(r, np.median(r) * 1.3), 6, mode='wrap') + .006); R0.append(gaussian_filter(r, 1.5, mode="wrap"))
    R0 = np.array(R0); lim = R0.max(0)
    for q in rows:
        r = np.array([np.interp(q * .018, (-.018, 0, .018), R0[:, i]) for i in range(n)]); r = np.maximum(r, lim - .004); cr = .0006 * np.sin(q * 8 + 1.3 * np.sin(an * 3)) + .0005 * np.sin(q * 15 + an * 5); r = r + (.0062 + cr) * (1 - abs(q) ** 6) ** .5; vs.append(np.c_[np.sin(an) * r, yc - np.cos(an) * r, zs + q * .0200 + .0014 * np.sin(an * 2 + .5)])
    i = np.arange(n * 11).reshape(11, n); j = np.roll(i, -1, 1); band = (np.concatenate(vs), np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4).tolist())
    ak = .20; k = int(round(ak / (2 * np.pi) * n)); kn = np.array([math.sin(an[k]) * lim[k], yc - math.cos(an[k]) * lim[k] - .0055, zs]); tt = np.linspace(0, 2 * np.pi, 30, endpoint=False); parts = [band]
    kt = np.linspace(-1, 1, 9); parts.append(tube(np.c_[kn[0] + .003 * kt, kn[1] - .0035 * (1 - kt ** 2) ** .5, kn[2] + .0215 * kt], .0040 * (1.15 - .25 * abs(kt)), 10, False, 2.6))
    for sg, ln, dr in ((1, .070, .046), (-1, .060, .056)):
        a = tt / 2; out = np.sin(a); parts.append(tube(np.c_[kn[0] + sg * (.004 + ln * out ** 1.15), kn[1] - .0015 - .0050 * np.sin(tt) - .004 * out, kn[2] - dr * out ** 1.6 + .0170 * np.sin(tt) * out ** .5], .00100, 8, True, 11.0))
    return parts, kn

def ring_path(V, w, a, b, t, r, n=36, gap=.0002, wide=.0035, tree=None):
    """a circle of points that sits on the skin around a finger or a wrist: a -> b is the bone, t the place along it, r the radius of the wire, w which vertices belong to the limb"""
    a, b = np.asarray(a, float), np.asarray(b, float); ax = HR.unit(b - a); c = a + (b - a) * t; q = V[w > .3]; h = (q - c) @ ax; q = q[abs(h) < wide * 3]; h = h[abs(h) < wide * 3]; e1 = HR.unit(np.cross(ax, [0, 1., .2])); e2 = np.cross(ax, e1); p = np.c_[(q - c) @ e1, (q - c) @ e2]; k = np.linalg.norm(p, axis=1) < .05; p, h = p[k], h[k]; m = (p.max(0) + p.min(0)) / 2
    d = p - m; ang = np.arctan2(d[:, 1], d[:, 0]); rad = np.linalg.norm(d, axis=1); th = np.linspace(0, 2 * np.pi, n, endpoint=False); K = np.exp(-(np.angle(np.exp(1j * (th[:, None] - ang[None]))) / .30) ** 2 - (h[None] / wide) ** 2) + 1e-12; R_ = (K * rad).sum(1) / K.sum(1) + r + gap; o = c + e1 * m[0] + e2 * m[1]; dr = np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2
    if tree is not None:      # the true distance to the skin all around, so that it sits on the finger
        hit = np.array([(lambda q: q[3] if q[0] is not None and q[3] < .016 else np.nan)(tree.ray_cast(tuple(o), tuple(v))) for v in dr]); ok = ~np.isnan(hit); print('## ring', ok.sum(), 'of', n, 'mm', (1000 * np.nanmin(hit)).round(2), (1000 * np.nanmax(hit)).round(2), 'was', (1000 * R_.mean()).round(2)); hit = np.interp(np.arange(n), np.nonzero(ok)[0], hit[ok], period=n); R_ = gaussian_filter(hit, 1.6, mode='wrap') + r * .55
    return o + dr * R_[:, None], dr

def necklace(V, N, M, mouth, zs, n=120):
    """hair-thin chain: high at the nape, resting on the collar bones in front"""
    k = (V[:, 2] < mouth[2] - .035) & (abs(V[:, 0]) < .13) & (V[:, 2] > zs - .16); T_ = cKDTree(V[k]); Vk, Nk = V[k], N[k]; th = np.linspace(0, 2 * np.pi, n, endpoint=False); f = (1 - np.cos(th)) / 2; c = V[(abs(V[:, 2] - (mouth[2] - .085)) < .008) & (abs(V[:, 0]) < .07)]; m = (c.max(0) + c.min(0)) / 2; back, front = mouth[2] - .098, mouth[2] - .172      # f: 0 behind, 1 in front
    P = np.c_[m[0] + .075 * np.sin(th), m[1] + .075 * np.cos(th), back + (front - back) * f ** 1.6]
    for _ in range(60):
        d, i = T_.query(P, k=6); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); q = (Vk[i] * w[..., None]).sum(1); u = HR.unit((Nk[i] * w[..., None]).sum(1)); P = P - u * (((P - q) * u).sum(1) - .0007)[:, None]; P = .5 * P + .25 * (np.roll(P, 1, 0) + np.roll(P, -1, 0)); P[:, 2] = back + (front - back) * f ** 1.6
    d, i = T_.query(P, k=6); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); q = (Vk[i] * w[..., None]).sum(1); u = HR.unit((Nk[i] * w[..., None]).sum(1)); return P - u * (((P - q) * u).sum(1) - .0007)[:, None]

def ball(c, r, n=14):
    """a small pearl"""
    a, b = np.linspace(0, np.pi, n // 2 + 1), np.linspace(0, 2 * np.pi, n, endpoint=False); v = np.stack([np.outer(np.sin(a), np.cos(b)), np.outer(np.sin(a), np.sin(b)), np.outer(np.cos(a), np.ones(n))], -1).reshape(-1, 3) * r + c; i = np.arange(len(v)).reshape(len(a), n); j = np.roll(i, -1, 1); return v, np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4).tolist()

def in_shoe(V, S):
    """feet inside the shoes are never seen: keep only what rises out of the opening"""
    out = np.zeros(len(V), bool)
    for sg in (1, -1):
        s = S[S[:, 0] * sg > 0]; q = np.nonzero((V[:, 0] * sg > 0) & (V[:, 2] < .16) & (abs(V[:, 0]) < .30))[0]; cx = np.median(s[:, 0]); rim = np.array([s[(abs(s[:, 1] - V[i, 1]) < .012)][:, 2].max() if (abs(s[:, 1] - V[i, 1]) < .012).any() else 0 for i in q]); out[q] = V[q, 2] < np.maximum(rim * .80 - .016, .045)
    return out

def uv_islands(me, uv, li):
    """island number per loop: loops joined through faces and through shared vertices with the same uv"""
    key = {}; par = list(range(len(li)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for l in range(len(li)):
        k = (int(li[l]), round(uv[l, 0], 5), round(uv[l, 1], 5)); par[find(l)] = find(key.setdefault(k, l))
    for p in me.polygons:
        a = find(p.loop_start)
        for l in range(p.loop_start + 1, p.loop_start + p.loop_total): par[find(l)] = a
    return np.array([find(i) for i in range(len(li))])
def warp_face(q):
    """the scalp and the back of the head, hidden by hair, take less room than the face"""
    u = np.interp(q[:, 0], [.60, .785, 1.02], [.785 - .185 * .28, .785, 1.02]); v = np.interp(q[:, 1], [.10, .345, .685, .90], [.345 - .245 * .32, .345, .685, .685 + .215 * .32]); return np.c_[u, v]

def pack(path, small=False):
    """stores skin weights, vertex colours and texture coordinates as normalised integers (plain glTF 2.0) to make the file smaller"""
    import json, struct, re
    b = pathlib.Path(path).read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; T = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16); D = {5121: np.uint8, 5123: np.uint16, 5126: np.float32}; new = {}
    def get(i): a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; assert "byteStride" not in v; return np.frombuffer(B, D[a["componentType"]], a["count"] * T[a["type"]], v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], -1)
    for m in j["meshes"]:
        for p in m["primitives"]:
            for k, i in p["attributes"].items():
                a = j["accessors"][i]
                if i in new or a["componentType"] == 5121: continue
                if k == "WEIGHTS_0":
                    w = get(i).astype(float); w = w / w.sum(1, keepdims=True).clip(1e-9); q = np.floor(w * 255); rest = (255 - q.sum(1)).astype(int); o = np.argsort(-(w * 255 - q), 1)
                    for c in range(4): q[np.arange(len(q)), o[:, c]] += rest > c
                    new[i] = (q.astype(np.uint8), 5121, "VEC4")
                elif small and k == "NORMAL" and not re.match("base|eye|hoops|jewels|pearl", m["name"]):
                    c = get(i).astype(float); new[i] = (np.c_[(c * 127).round().clip(-127, 127), 0 * c[:, 0]].astype(np.int8), 5120, "VEC3"); [j.__setitem__(e_, sorted(set(j.get(e_, [])) | {"KHR_mesh_quantization"})) for e_ in ("extensionsUsed", "extensionsRequired")]
                elif k == "COLOR_0" and m["name"] == "long":
                    c = get(i).astype(float) / (65535. if a["componentType"] == 5123 else 1.); new[i] = ((np.c_[c[:, :3], np.ones(len(c))].clip(0, 1) * 255).round().astype(np.uint8), 5121, "VEC4")
                elif k == "COLOR_0":
                    c = get(i).astype(float) / (65535. if a["componentType"] == 5123 else 1.); new[i] = ((np.c_[c[:, :3], np.ones(len(c))].clip(0, 1) * 65535).round().astype(np.uint16), 5123, "VEC4")
                elif k == "TEXCOORD_0" and a["componentType"] == 5126:
                    c = get(i)
                    if c.min() >= 0 and c.max() <= 1: new[i] = ((c.astype(float) * 65535).round().astype(np.uint16), 5123, "VEC2")
    own = {a["bufferView"]: i for i, a in enumerate(j["accessors"]) if "bufferView" in a}; out = bytearray()
    for vi, v in enumerate(j["bufferViews"]):
        i = own.get(vi); d = B[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]
        if i in new: q, ct, ty = new[i]; d = q.tobytes(); a = j["accessors"][i]; a.update(componentType=ct, type=ty, normalized=True); a.pop("min", None); a.pop("max", None); ct == 5120 and v.update(byteStride=4)
        out += b"\0" * (-len(out) % 4); v["byteOffset"] = len(out); v["byteLength"] = len(d); out += d
    out += b"\0" * (-len(out) % 4); j["buffers"][0]["byteLength"] = len(out); J = json.dumps(j, separators=(",", ":")).encode(); J += b" " * (-len(J) % 4)
    pathlib.Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(J) + len(out)) + struct.pack("<II", len(J), 0x4E4F534A) + J + struct.pack("<II", len(out), 0x004E4942) + bytes(out)); return len(b) / 1e6, pathlib.Path(path).stat().st_size / 1e6
