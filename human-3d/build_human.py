"""Builds the traveller: anatomy, face, eyes, hair, clothes, rig, pose, sand and light -> human.blend"""
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *
import addon_utils
os.environ.setdefault("BLENDER_USER_RESOURCES", str(CACHE / "bu"))
bpy.ops.extensions.repo_refresh_all(); addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService as H
from bl_ext.user_default.mpfb.services.targetservice import TargetService as T
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw
import materials as M, hair as HR
rng = np.random.default_rng(3)
OUT = pathlib.Path(os.environ.get("HUMAN_OUT", CACHE / "human.blend"))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
scene = bpy.context.scene; upd = lambda: bpy.context.view_layer.update()

# ---------------------------------------------------------------- anatomy
macro = T.get_default_macro_info_dict()
macro.update(gender=1., age=.62, muscle=.62, weight=.47, height=.56, proportions=.62, race=dict(asian=.08, caucasian=.80, african=.12))
body = H.create_human(macro_detail_dict=macro)
FACE = {"chin-bones-incr": .35, "chin-prominent-incr": .25, "chin-width-incr": .2, "chin-cleft-incr": .2, "chin-jaw-drop-decr": .2,
        "nose-hump-incr": .35, "nose-scale-horiz-incr": .1, "nose-point-down": .2, "nose-width2-decr": .15, "nose-nostrils-width-incr": .15,
        "mouth-laugh-lines-in": .55, "mouth-angles-down": .12, "mouth-upperlip-volume-decr": .3, "mouth-scale-horiz-incr": .15, "mouth-lowerlip-volume-decr": .1,
        "forehead-temple-decr": .25, "forehead-trans-backward": .15, "eyebrows-trans-forward": .45, "eyebrows-trans-down": .35, "eyebrows-angle-down": .1,
        "head-rectangular": .25, "head-fat-decr": .35, "head-age-incr": .25,
        "measure-neck-circ-incr": .25, "asym-nose-1-l": .45, "asym-mouth-1-r": .35, "asym-brown-1-l": .45, "asym-jaw-1-r": .35,
        "asym-eye-1-l": .3, "asym-ear-1-r": .5, "asym-cheek-1-l": .4}
for s in "lr":
    FACE.update({f"{s}-cheek-bones-incr": .45, f"{s}-cheek-volume-decr": .45, f"{s}-cheek-inner-decr": .25, f"{s}-eye-eyefold-down": .45,
                 f"{s}-eye-bag-incr": .35, f"{s}-eye-height2-decr": .40, f"{s}-eye-scale-decr": .30, f"{s}-eye-corner2-down": .15,
                 f"{s}-ear-scale-decr": .15, f"{s}-ear-wing-decr": .3})
for k, w in FACE.items():
    p = T.target_full_path(k)
    if p: T.load_target(body, p, weight=w)
    else: print("missing target", k)
rig = H.add_builtin_rig(body, "default"); rig.name = "Traveller.rig"; body.name = "Traveller"
A = {}
for key, p, t in [("suit", "clothes/male_casualsuit05/male_casualsuit05", "Clothes"), ("shoes", "clothes/shoes01/shoes01", "Clothes"),
                  ("eyes", "eyes/high-poly/high-poly", "Eyes"), ("brow", "eyebrows/eyebrow001/eyebrow001", "Eyebrows"),
                  ("lash", "eyelashes/eyelashes01/eyelashes01", "Eyelashes"),
                  ("teeth", "teeth/teeth_base/teeth_base", "Teeth"), ("tongue", "tongue/tongue01/tongue01", "Tongue")]:
    A[key] = H.add_mhclo_asset(str(MH / (p + ".mhclo")), body, asset_type=t, subdiv_levels=0); A[key].name = "Traveller." + key
upd(); rig.data.pose_position = "REST"; upd()
T.bake_targets(body)
me = body.data; V = coords(me); nV = len(V)
def group(name):
    gi = body.vertex_groups[name].index; w = np.zeros(nV)
    for v in me.vertices:
        for g in v.groups:
            if g.group == gi: w[v.index] = g.weight
    return w
def wcoords(o): return np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices])

# ---------------------------------------------------------------- landmarks and paint masks
E_ = wcoords(A["eyes"]); eyeC = {}
for s, sg in (("L", 1), ("R", -1)):
    q = E_[E_[:, 0] * sg > 0]; lo, hi = q.min(0), q.max(0); R = (hi[0] - lo[0]) / 2
    eyeC[s] = np.array([(lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2]); eyeC[s][1] = lo[1] + R + .0010
lips = group("lips"); lipP = V[lips > .5]; mouthC = lipP.mean(0); ears = group("ears"); scalp = group("scalp"); bodyg = group("body") > .5
hz = lambda x: V[bodyg][:, x]
head = bodyg & (V[:, 2] > mouthC[2] - .12)
ez = (eyeC["L"][2] + eyeC["R"][2]) / 2
front = V[head & (abs(V[:, 0]) < .012) & (V[:, 2] < ez) & (V[:, 2] > mouthC[2])]; noseT = front[front[:, 1].argmin()]
print("landmarks eye", eyeC["L"], "R", R, "mouth", mouthC, "nose", noseT, "top", V[bodyg][:, 2].max())
g3 = lambda c, r: np.exp(-(((V - c) / r) ** 2).sum(1))
red = .9 * g3(noseT, .018) + ears * .7
und = np.zeros(nV); oily = .8 * g3(noseT, .022) + .7 * g3(noseT * [0, 1, 0] + [0, .012, ez + .055], [.04, .05, .03])
for s, sg in (("L", 1), ("R", -1)):
    red += .75 * g3(np.array([sg * .048, noseT[1] + .035, noseT[2] + .008]), [.022, .03, .018])
    und += g3(eyeC[s] + [0, -R, -.017], [.017, .02, .007]); oily += .5 * g3(eyeC[s] + [sg * .012, -R + .006, -.028], [.015, .02, .012])
fore = smooth(ez + .024, ez + .038, V[:, 2]) * smooth(ez + .080, ez + .062, V[:, 2]) * smooth(.052, .034, abs(V[:, 0])) * (V[:, 1] < noseT[1] + .075)
crow = np.zeros(nV)
for s, sg in (("L", 1), ("R", -1)): crow += g3(eyeC[s] + [sg * .026, -.002, .000], [.012, .03, .014])
# beard: below a line from sideburn to mouth corner, plus moustache; fades out down the neck
ear_y = V[ears > .5][:, 1].min(); y, z, ax = V[:, 1], V[:, 2], abs(V[:, 0])
t = np.clip((ear_y - y) / (ear_y - mouthC[1]), 0, 1)
line = (ez - .008) * (1 - t) + (mouthC[2] + .010) * t - .020 * np.sin(np.pi * t)
beard = smooth(line + .006, line - .009, z) * smooth(ear_y + .010, ear_y - .004, y)
must = smooth(noseT[2] - .012, noseT[2] - .017, z) * smooth(.036, .028, ax) * (z > mouthC[2] - .002) * (y < mouthC[1] + .03)
beard = np.maximum(beard, must * 1.0) ** .8 * smooth(mouthC[2] - .098, mouthC[2] - .058, z + .30 * (y - mouthC[1] - .02).clip(0) * -1) * head
soul = (ax > .006) * (ax < .021) * (z < lipP[:, 2].min()) * (z > lipP[:, 2].min() - .010) * (y < mouthC[1] + .02)
beard = beard * (1 - .75 * soul) * (1 - smooth(0, .25, lips))
for k, v in dict(redness=red.clip(0, 1), undereye=und.clip(0, 1), oily=oily.clip(0, 1), liptint=lips, forehead=fore, crow=crow.clip(0, 1), stubble=beard).items(): set_attr(me, k, v)
set_attr(me, "rest_co", V, "FLOAT_VECTOR")
for k in ("suit", "shoes"): set_attr(A[k].data, "rest_co", wcoords(A[k]), "FLOAT_VECTOR")

# ---------------------------------------------------------------- dense rest-pose head for growing hair on
sub = body.modifiers.new("grow", "SUBSURF"); sub.levels = 2; upd()
ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh(); em.calc_loop_triangles()
DV = np.array([(body.matrix_world @ v.co)[:] for v in em.vertices]); DF = np.array([t.vertices[:] for t in em.loop_triangles])
dattr = lambda k: np.array([d.value for d in em.attributes[k].data]); dbeard, dlips = dattr("stubble"), dattr("liptint")
gi = body.vertex_groups["scalp"].index
dscalp = np.array([next((g.weight for g in v.groups if g.group == gi), 0) for v in em.vertices]); ev.to_mesh_clear(); body.modifiers.remove(sub)
keep = DV[:, 2] > mouthC[2] - .13; remap = -np.ones(len(DV), int); remap[keep] = np.arange(keep.sum())
DF = remap[DF[keep[DF].all(1)]]; DV, dbeard, dscalp, dlips = DV[keep], dbeard[keep], dscalp[keep], dlips[keep]
# eyeballs and the inner mouth are not in the way of roots, but drop helper leftovers far from skin
top = DV[:, 2].max(); headC = np.array([0, (DV[dscalp > .5][:, 1].min() + DV[dscalp > .5][:, 1].max()) / 2, ez + .02])

m_hair, m_beard, m_brow, m_lash = M.hair("Hair", .90, .28, .07), M.hair("Beard", .85, .38, .13), M.hair("Brow", .86, .3, .03), M.hair("Lash", .95, .2)
# --- scalp: short sides, longer textured top swept back and to one side
hx, hy, hzv = DV[:, 0], DV[:, 1], DV[:, 2]
fy = DV[:, 1].min() + .012   # forehead plane
hairline = ez + .072 - .016 * smooth(.02, .055, abs(hx)) + .010 * np.exp(-((abs(hx) - .047) / .011) ** 2)
backlow = ez - .055
dens = np.where(hy < ear_y - .010, smooth(hairline - .003, hairline + .012, hzv),
                np.where(hy < ear_y + .030, smooth(ez - .004, ez + .010, hzv), smooth(backlow - .02, backlow + .012, hzv)))
blend = smooth(ear_y - .035, ear_y - .005, hy); side = smooth(.052, .060, abs(hx))
burn = smooth(ez - .022, ez - .010, hzv) * smooth(ear_y - .021, ear_y - .013, hy) * (hy < ear_y + .012) * (abs(hx) > .05)
temple = smooth(ear_y - .034, ear_y - .022, hy) * smooth(ez + .018, ez + .034, hzv) * side
dens = np.clip(np.maximum(np.maximum(dens, burn), temple), 0, 1) * (dbeard * (hzv < ez - .02) < .5)
ear_v = np.zeros(len(DV)); et = cKDTree_ears = HR.cKDTree(V[ears > .5]); dens *= et.query(DV)[0] > .0035
S1 = HR.Surf(DV, DF, dens); P, N = S1.sample(52000)
topness = smooth(ez + .035, ez + .095, P[:, 2])
crown = np.array([-.008, headC[1] + .045, top])
def comb(p, n):
    up = smooth(ez + .03, ez + .085, p[:, 2])[:, None]
    top_d = np.array([.42, .85, .10]) + 6 * np.c_[np.sin(p[:, 1] * 95 + p[:, 0] * 40), np.sin(p[:, 0] * 120), np.zeros(len(p))] * .035
    side_d = np.c_[np.zeros(len(p)), np.full(len(p), .55), np.full(len(p), -.9)]
    return top_d * up + side_d * (1 - up)
L = (.0085 + (.064 - .0085) * topness ** 1.3 * (1 - .35 * smooth(headC[1], headC[1] + .08, P[:, 1]))) * rng.uniform(.70, 1.08, len(P))
hs = HR.grow(S1, P, N, comb, L, pts=11, lift=.50 + .02 * topness[:, None], stiff=.34, minh=.0010 + .0115 * topness * (.25 + .75 * rng.random(len(P))), frizz=.13, clump=1500, clump_amt=.78, grav=.03)
HR.curves("Traveller.hair", hs, 4.2e-5, 1.2e-5, m_hair, "head", rig)
# --- beard
S2 = HR.Surf(DV, DF, np.clip(dbeard, 0, 1) ** 1.3 * (dlips < .1)); P, N = S2.sample(21000)
def bdir(p, n):
    s = np.sign(p[:, 0]) * smooth(0, .01, abs(p[:, 0])); m = smooth(mouthC[2] - .004, mouthC[2] + .004, p[:, 2])
    return np.c_[s * (.25 + .7 * m), np.full(len(p), -.12), np.full(len(p), -1.)]
chin = np.exp(-((P - [0, mouthC[1], mouthC[2] - .035]) ** 2 / np.array([.028, .035, .028]) ** 2).sum(1))
L = (.0042 + .0062 * chin) * rng.uniform(.5, 1.25, len(P))
bs = HR.grow(S2, P, N, bdir, L, pts=6, lift=.45, stiff=.35, minh=.0004, frizz=.22, clump=3500, clump_amt=.35)
HR.curves("Traveller.beard", bs, 4.6e-5, 1.6e-5, m_beard, "head", rig)
# --- vellus: the near-invisible peach fuzz that catches rim light
face = (hy < ear_y + .01) * (1 - np.clip(dens, 0, 1)) * (dlips < .05) * (hzv > mouthC[2] - .09)
for s in "LR": face *= np.linalg.norm(DV - eyeC[s], axis=1) > R + .004
S3 = HR.Surf(DV, DF, face.astype(float)); P, N = S3.sample(15000)
fz = HR.grow(S3, P, N, lambda p, n: np.c_[np.sign(p[:, 0]) * .5, np.full(len(p), .3), np.full(len(p), -.8)], rng.uniform(.001, .0026, len(P)), pts=4, lift=.5, frizz=.2, minh=.0002)
HR.curves("Traveller.vellus", fz, 1.0e-5, 4e-6, M.hair("Vellus", .22, .3), "head", rig)
# --- eyebrows: use the fitted brow card's alpha as a density map, project to skin
bo = A["brow"]; bv = wcoords(bo); bme = bo.data; bme.calc_loop_triangles(); uvl = bme.uv_layers.active.data
al = np.asarray(Image.open(next((MH / "eyebrows/eyebrow001").glob("*.png"))).convert("RGBA"))[..., 3] / 255.
tri = np.array([t.vertices[:] for t in bme.loop_triangles]); tuv = np.array([[uvl[l].uv[:] for l in t.loops] for t in bme.loop_triangles])
ar = np.linalg.norm(np.cross(bv[tri[:, 1]] - bv[tri[:, 0]], bv[tri[:, 2]] - bv[tri[:, 0]]), axis=1); f = rng.choice(len(tri), 60000, p=ar / ar.sum())
r = rng.random((60000, 2)); mm = r.sum(1) > 1; r[mm] = 1 - r[mm]; B = np.c_[1 - r.sum(1), r][..., None]
P = (bv[tri[f]] * B).sum(1); uv = (tuv[f] * B).sum(1); a = al[((1 - uv[:, 1]) % 1 * (al.shape[0] - 1)).astype(int), (uv[:, 0] % 1 * (al.shape[1] - 1)).astype(int)]
P = P[(rng.random(60000) < a ** 1.2) & (abs(P[:, 0]) < np.quantile(abs(P[:, 0]), .86))][:1500]; print("brow hairs", len(P))
SF = HR.Surf(DV, DF, np.ones(len(DV))); d, i = SF.tree.query(P); P = P - SF.N[i] * ((P - DV[i]) * SF.N[i]).sum(1, keepdims=True); N = SF.N[i]
ib, ob = abs(P[:, 0]).min(), abs(P[:, 0]).max(); zc = np.poly1d(np.polyfit(abs(P[:, 0]), P[:, 2], 3))
def brdir(p, n):
    u = np.clip((abs(p[:, 0]) - ib) / (ob - ib), 0, 1); s = np.sign(p[:, 0]); above = np.clip((p[:, 2] - zc(abs(p[:, 0]))) / .004, -1, 1)
    return np.c_[s * (.35 + 1.0 * u ** .5), np.zeros(len(p)), 1.1 * (1 - u) ** 1.5 - .45 * u - .45 * above]
HR.curves("Traveller.brows", HR.grow(SF, P, N, brdir, rng.uniform(.0055, .0100, len(P)) * (1 - .45 * np.clip((abs(P[:, 0]) - ib) / (ob - ib), 0, 1) ** 2), pts=6, lift=.16, stiff=.4, minh=.0005, frizz=.19),
          4.2e-5, 1.0e-5, m_brow, "head", rig)
# --- eyelashes from the base mesh's lash helper strips
for s, sg in (("L", 1), ("R", -1)):
    strips = sorted((V[group(f"helper-{s.lower()}-eyelashes-{i}") > .5] for i in (1, 2)), key=lambda q: q[:, 2].mean())
    print("lash strips z", [q[:, 2].mean().round(4) for q in strips])
    for up, q in enumerate(strips):
        dist = np.linalg.norm(q - eyeC[s], axis=1); o_ = np.argsort(q[:, 0]); med = np.median(dist)
        root, tip = q[dist < med], q[dist >= med]; fit = lambda Q, k: np.poly1d(np.polyfit(Q[:, 0], Q[:, k], 4))
        ry, rz, ty, tz = fit(root, 1), fit(root, 2), fit(tip, 1), fit(tip, 2); x0, x1 = root[:, 0].min(), root[:, 0].max()
        n = 210 if up else 110; u = (np.arange(n) + rng.uniform(-.4, .4, n) + .5) / n; x = x0 + (x1 - x0) * (.05 + .92 * u)
        out = u if sg > 0 else 1 - u
        r0 = np.c_[x, ry(x), rz(x)] + np.c_[np.zeros(n), rng.normal(0, .00025, n), rng.normal(0, .0002, n)]
        fwd = unit_ = HR.unit(np.c_[(x - eyeC[s][0]) * 1.1 + sg * .004, np.full(n, -.0135), np.full(n, .0015 if up else -.0060)] + rng.normal(0, .0016, (n, 3)))
        ln = (.0078 if up else .0042) * rng.uniform(.6, 1.1, n) * (.65 + .45 * np.sin(np.pi * np.clip(.15 + .75 * out, 0, 1)))
        tt = np.linspace(0, 1, 7); curl = np.array([0, 0, 1.0 if up else -.35])
        ls = r0[:, None] + fwd[:, None] * (ln[:, None] * tt)[..., None] + curl * (ln[:, None] * (.55 * tt ** 2))[..., None] - (np.array([0, 0, .28 if up else 0]) * (ln[:, None] * tt * (1 - tt))[..., None])
        HR.curves(f"Traveller.lash.{'up' if up else 'low'}.{s}", ls, 6.5e-5, 1.2e-5, m_lash, f"orbicularis0{3 if up else 4}.{s}", rig)
        if not up:   # wet tear meniscus along the lower lid
            xs = np.linspace(x0 + .001, x1 - .001, 40); c = np.c_[xs, ry(xs), rz(xs)]; dirc = HR.unit(c - eyeC[s]); c = eyeC[s] + dirc * (R + .0003) + [0, 0, .0002]
            cu = bpy.data.curves.new("tear", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .00042; sp = cu.splines.new("POLY"); sp.points.add(39)
            for k in range(40): sp.points[k].co = (*c[k], 1); sp.points[k].radius = math.sin(math.pi * k / 39) ** .5
            to = bpy.data.objects.new(f"Traveller.tear.{s}", cu); bpy.context.collection.objects.link(to); cu.materials.append(M.tear()); HR.attach(to, rig, f"orbicularis04.{s}")

# ---------------------------------------------------------------- eyes: sclera/cornea shell over a separate concave iris
m_out, m_iris = M.eye_outer(), M.iris()
nt, na = 90, 96; th = np.r_[np.linspace(0, 40, 56), np.linspace(42, 120, nt - 56)]; ph = np.linspace(0, 2 * np.pi, na, endpoint=False); LB = M.LIMBUS
def ring_mesh(name, rad, dep, uvv, mat):
    vs, uv, fs = [], [], []
    for i in range(len(rad)):
        for j in range(na): vs.append((rad[i] * math.cos(ph[j]), dep[i], rad[i] * math.sin(ph[j]))); uv.append((j / na, uvv[i]))
    for i in range(len(rad) - 1):
        for j in range(na): k = (j + 1) % na; fs.append((i * na + j, (i + 1) * na + j, (i + 1) * na + k, i * na + k))
    o = mesh_obj(name, vs, fs); l = o.data.uv_layers.new(name="UVMap")
    for p in o.data.polygons:
        w = [o.data.loops[q].vertex_index for q in p.loop_indices]; us = [uv[a][0] for a in w]
        for q, a, u in zip(p.loop_indices, w, us): l.data[q].uv = (u + 1 if max(us) - u > .5 else u, uv[a][1])
    o.data.materials.append(mat); return o
eyes = {}
for s in "LR":
    a = np.radians(th); rr = R - .0004 + .0011 * np.clip(1 - (th / (LB * 1.05)) ** 2, 0, 1) ** 1.3 - .0002 * np.exp(-((th - LB) / 3) ** 2)
    o = ring_mesh(f"Traveller.eye.{s}", rr * np.sin(a) + 1e-7, -rr * np.cos(a), th / 120, m_out); set_attr(o.data, "theta", np.repeat(th, na))
    v = np.linspace(.02, 1, 40); ri = (R - .0004) * math.sin(math.radians(LB + .8)); dl = -(R - .0004) * math.cos(math.radians(LB + .8))
    ir = ring_mesh(f"Traveller.iris.{s}", v * ri, dl + .0009 * (1 - v ** 2) * 0 + .0007 * (1 - v) - .0002, v, m_iris)
    for q in (o, ir): q.location = eyeC[s]; upd(); HR.attach(q, rig, f"eye.{s}")
    eyes[s] = o
for k in ("eyes", "brow", "lash"): bpy.data.objects.remove(A.pop(k))

# ---------------------------------------------------------------- clothes: repaint the shirt island, give the shell real thickness
suit = A["suit"]; D = MH / "clothes/male_casualsuit05"; im = Image.open(D / "male_casualsuit05_diffuse.png").convert("RGB"); W, Hh = im.size; px = np.asarray(im).astype(float) / 255
sm = suit.data; uvl = sm.uv_layers.active.data; par = list(range(len(sm.vertices)))
def find(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for p in sm.polygons:
    for a in p.vertices[1:]: par[find(a)] = find(p.vertices[0])
comps = {}
for p in sm.polygons: comps.setdefault(find(p.vertices[0]), []).append(p)
masks = {k: Image.new("L", (W, Hh), 0) for k in ("shirt", "jean", "jacket")}; kind = {}
for r_, ps in comps.items():
    pts = [[(uvl[l].uv[0] * W, (1 - uvl[l].uv[1]) * Hh) for l in p.loop_indices] for p in ps]
    cc = np.array([px[int(np.clip(np.mean([q[1] for q in t]), 0, Hh - 1)), int(np.clip(np.mean([q[0] for q in t]), 0, W - 1))] for t in pts])
    c = cc.mean(0); k = "jean" if c[2] > c[0] * 1.35 else "shirt" if (c[0] > c[1] * 1.25 or c.mean() < .12) else "jacket"
    zz = np.mean([sm.vertices[v].co.z for p in ps for v in p.vertices]); print("cloth part", k, len(ps), c.round(2), round(zz, 2))
    d = ImageDraw.Draw(masks[k])
    for t in pts: d.polygon(t, fill=255, outline=255, width=3)
    for p in ps: kind[p.index] = k
g = px.mean(2, keepdims=True); new = px.copy(); mk = {k: np.asarray(v)[..., None] / 255. for k, v in masks.items()}
new = new * (1 - mk["shirt"]) + np.array([.60, .52, .42]) * (.93 + .10 * rng.random((Hh, W, 1))) * mk["shirt"]
new = new * (1 - mk["jean"]) + (px * .50 + g * .5 * np.array([.92, .92, 1.0])) * mk["jean"]
tb = bpy.data.images.new("suit_repaint", W, Hh); buf = np.ones((Hh, W, 4), np.float32); buf[..., :3] = new[::-1]; tb.pixels.foreach_set(buf.ravel()); tb.pack()
nrm, ao = D / "male_casualsuit05_normal.png", D / "male_casualsuit05_ao.png"
sm.materials.clear()
for m in (M.cloth("Jacket canvas", tb, nrm, ao, (1.55, 1.30, .92), 2300., .55, nstr=2.0), M.cloth("Denim", tb, nrm, ao, (.62, .64, .70), 1500., .75, nstr=1.9, twill=True),
          M.cloth("Linen shirt", tb, None, ao, (.95, .95, .95), 1500., .2)): sm.materials.append(m)
sm.polygons.foreach_set("material_index", [dict(jacket=0, jean=1, shirt=2)[kind[p.index]] for p in sm.polygons])
A["shoes"].data.materials.clear(); A["shoes"].data.materials.append(M.leather("Boot leather", MH / "clothes/shoes01/shoes01_diffuse.png"))
for k, d in (("teeth", "teeth/teeth_base"), ("tongue", "tongue/tongue01")):
    t = next((MH / d).glob("*.png"), None) or next((MH / "teeth").rglob("*.png"), None)
    if t: A[k].data.materials.clear(); A[k].data.materials.append(M.mouth(k, t))
def solid(o, th):
    m = o.modifiers.new("thickness", "SOLIDIFY"); m.thickness = th; m.offset = 1
solid(suit, .0022); solid(A["shoes"], .0015)
for o, lv in ((body, 3), (suit, 2), (A["shoes"], 2), (A["teeth"], 1)):
    m = o.modifiers.new("subdiv", "SUBSURF"); m.levels = 1; m.render_levels = lv
me.materials.clear(); me.materials.append(M.skin(MH / "skins/textures/middleage_lightskinned_male_diffuse.png", eyeC)); me.polygons.foreach_set("material_index", [0] * len(me.polygons))
for o in (body, *A.values()): o.data.shade_smooth()

# ---------------------------------------------------------------- pose: relaxed contrapposto
rig.data.pose_position = "POSE"; upd()
def rot(bone, axis, deg):
    """rotate about a world axis through the bone's head"""
    pb = rig.pose.bones[bone]; h_ = pb.head.copy()
    pb.matrix = Matrix.Translation(h_) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h_) @ pb.matrix; upd()
def aim(bone, d):
    pb = rig.pose.bones[bone]; h_ = pb.head.copy(); q = (pb.tail - h_).rotation_difference(Vector(d)).to_matrix().to_4x4()
    pb.matrix = Matrix.Translation(h_) @ q @ Matrix.Translation(-h_) @ pb.matrix; upd()
def curl(bone, deg):
    """flex a finger joint toward the palm"""
    B = rig.pose.bones; pb = B[bone]; s = bone[-1]; along = (pb.tail - pb.head).normalized()
    palm = along.cross(B[f"finger5-1.{s}"].head - B[f"finger2-1.{s}"].head) * (-1 if s == "L" else 1); rot(bone, along.cross(palm).normalized(), deg)
def pose():
    for s, sg in (("L", 1), ("R", -1)):
        rot(f"clavicle.{s}", "Y", sg * 4); rot(f"shoulder01.{s}", "Y", sg * 9); rot(f"upperarm01.{s}", "Y", sg * (24 if sg > 0 else 26))
        rot(f"upperarm01.{s}", "X", 6 if sg > 0 else 2); 
        d = (sg * .05, -.20 if sg > 0 else -.30, -1); aim(f"lowerarm01.{s}", d); aim(f"lowerarm02.{s}", d); rot(f"lowerarm02.{s}", "Z", -sg * 18)
        mid = rig.pose.bones; hd = mid[f"finger3-1.{s}"].head - mid[f"wrist.{s}"].head; want = Vector((sg * .02, -.16, -1))   # whole hand hangs down
        q = hd.rotation_difference(want); rot(f"wrist.{s}", q.axis, math.degrees(q.angle))
        curl(f"finger1-1.{s}", 0); rot(f"finger1-1.{s}", "X", 22); rot(f"finger1-2.{s}", "X", 6)
        for f, base in zip("2345", (4, 9, 13, 16)):
            for j, k in zip("123", (1, 1.25, .8)): curl(f"finger{f}-{j}.{s}", base * k)
    rot("root", "Z", 0)
    rot("upperleg01.L", "Y", 4.5); rot("upperleg01.R", "Y", -5.5); rot("foot.L", "Y", -4); rot("foot.R", "Y", 5); rot("upperleg01.L", "X", -7); rot("lowerleg01.L", "X", 9); rot("foot.L", "X", -2)
    rot("spine03", "Y", 1.5); rot("spine01", "Y", -2); rot("neck02", "Z", 5); rot("head", "Z", 7); rot("head", "Y", -2.0); rot("head", "X", 2)
    for s in "LR": rot(f"eye.{s}", "Z", -4)
pose()

# ---------------------------------------------------------------- scarf: a real cloth simulation dropped onto the posed shoulders
dense = [m for o in (body, suit) for m in o.modifiers if m.type in ("SUBSURF", "SOLIDIFY")]
for m in dense: m.show_viewport = False
upd(); dg = bpy.context.evaluated_depsgraph_get(); parts = []
for o in (body, suit):
    m_ = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); import bmesh; bm = bmesh.new(); bm.from_mesh(m_)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 1.28 or abs(v.co.x) > .27 or v.co.z > ez], context="VERTS"); bm.to_mesh(m_); bm.free(); print("collider", len(m_.vertices)); c = bpy.data.objects.new("col", m_); scene.collection.objects.link(c)
    c.modifiers.new("c", "COLLISION"); c.collision.thickness_outer = .004; c.collision.cloth_friction = 12; parts.append(c)
nc, nh = 200, 44; a = np.linspace(0, 2 * np.pi, nc, endpoint=False); h_ = np.linspace(0, 1, nh); HH, AA = np.meshgrid(h_, a, indexing="ij")
rr = 1 + .10 * np.sin(AA * 9 + HH * 3) * (.4 + HH) + .05 * np.sin(AA * 17 + 2 - HH * 5) + .04 * np.sin(HH * 22 + AA * 2)
ccx, ccy = 0.0, noseT[1] + .095; zt = mouthC[2] + .045
sx = (.150 + .055 * HH) * rr * np.cos(AA) + ccx; sy = (.165 + .050 * HH) * rr * np.sin(AA) + ccy; sz = zt - .24 * HH + .028 * np.sin(AA + .6) + .012 * np.sin(AA * 4)
k_ = np.arange(nc * nh).reshape(nh, nc); k2 = np.roll(k_, -1, 1); fs = np.stack([k_[:-1], k2[:-1], k2[1:], k_[1:]], -1).reshape(-1, 4)
sc_ = mesh_obj("Traveller.scarf", np.c_[sx.ravel(), sy.ravel(), sz.ravel()], fs.tolist()); l = sc_.data.uv_layers.new(name="UVMap")
for f_, p in enumerate(sc_.data.polygons):
    i_, j_ = divmod(f_, nc)
    for q, (di, dj) in zip(p.loop_indices, ((0, 0), (0, 1), (1, 1), (1, 0))): l.data[q].uv = ((j_ + dj) / nc * 1.3, (i_ + di) / nh * .30)
cm = sc_.modifiers.new("cloth", "CLOTH"); st = cm.settings; st.quality = 6; st.mass = .18; st.tension_stiffness = st.compression_stiffness = 14; st.shear_stiffness = 4; st.bending_stiffness = .06
st.air_damping = 2.5; st.shrink_min = .22; cs = cm.collision_settings; cs.collision_quality = 2; cs.distance_min = .003; cs.use_self_collision = True; cs.self_friction = 8; cs.self_distance_min = .003
cm.point_cache.frame_start, cm.point_cache.frame_end = 1, 70
import time; t0 = time.time(); cache = CACHE / "scarf.npy"      # delete this file to re-run the simulation
if cache.exists(): sc_.modifiers.clear(); sm_ = sc_.data; sm_.vertices.foreach_set("co", np.load(cache).ravel())
else:
    for f_ in range(1, 61): scene.frame_set(f_); print("sim", f_, round(time.time() - t0, 1), flush=True)
    sm_ = bpy.data.meshes.new_from_object(sc_.evaluated_get(bpy.context.evaluated_depsgraph_get())); sc_.modifiers.clear(); sc_.data = sm_; np.save(cache, coords(sm_))
for c in parts: bpy.data.objects.remove(c)
for m in dense: m.show_viewport = True
scene.frame_set(1); q = coords(sm_); print("scarf z", q[:, 2].min(), q[:, 2].max()); sm_.materials.append(M.scarf()); sm_.shade_smooth(); solid(sc_, .0011)
m = sc_.modifiers.new("relax", "SMOOTH"); m.factor = .5; m.iterations = 3; m = sc_.modifiers.new("subdiv", "SUBSURF"); m.levels = 0; m.render_levels = 2
mw = sc_.matrix_world.copy(); sc_.parent = rig; sc_.parent_type = "BONE"; sc_.parent_bone = "spine01"; upd(); sc_.matrix_world = mw

# ---------------------------------------------------------------- set: wind-rippled sand, footprints, evening sun
upd(); low = min((A["shoes"].matrix_world @ Vector(c)).z for c in A["shoes"].bound_box)
ev = A["shoes"].evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh(); sv = np.array([(A["shoes"].matrix_world @ v.co)[:] for v in em.vertices]); ev.to_mesh_clear()
def height(x, y):
    w = x * .35 + y + .10 * np.sin(x * 2.1 + y * .6) + .05 * np.sin(x * 5.3 + 1.3); ph_ = (w / .105) % 1
    rip = np.where(ph_ < .68, smooth(0, .68, ph_), 1 - smooth(.68, 1, ph_)); amp = .010 * (.65 + .35 * np.sin(x * .9 + 2) * np.sin(y * .7))
    dune = .16 * np.sin(x * .33 + .8) * np.sin(y * .24 + .2) + .9 * smooth(7, 26, np.hypot(x, y)) * (1 + np.sin(x * .12 + 1) * np.cos(y * .10))*.55
    return rip * amp + dune * smooth(1.2, 5, np.hypot(x, y))
def print_(x, y, cx, cy, ang, h, deep=.024):
    c, s = math.cos(ang), math.sin(ang); u = ((x - cx) * c + (y - cy) * s) / .055; v = (-(x - cx) * s + (y - cy) * c) / .155; r2 = np.sqrt(u ** 2 * (1 + .25 * np.clip(v, -1.5, 1.5)) + v ** 2)
    return h - deep * smooth(1.05, .75, r2) + .009 * np.exp(-((r2 - 1.22) / .16) ** 2)
def grid(half, n, inner=0):
    g_ = np.linspace(-1, 1, n); g_ = np.sign(g_) * abs(g_) ** 2.6 * half; X, Y = np.meshgrid(g_, g_); return X, Y
X, Y = grid(90, 1100); Z = height(X, Y); foot = {}
for s, sg in (("L", 1), ("R", -1)):
    q = sv[(sv[:, 0] * sg > 0) & (sv[:, 2] < sv[:, 2].min() + .05)]; c = (q.min(0) + q.max(0)) / 2; foot[s] = c; Z = print_(X, Y, c[0], c[1] + .0, 0.12 * sg, Z, .016)
for k in range(1, 26):   # the trail he walked in on
    sg = 1 if k % 2 else -1; yy = .05 + k * .62; Z = print_(X, Y, sg * .115 + .10 * math.sin(yy * .3), yy, .1 * sg, Z)
n = X.shape[0]; idx = np.arange(n * n).reshape(n, n); fs = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
gz = sv[:, 2].min(); print("sole z", gz)
sand = mesh_obj("Sand", np.c_[X.ravel(), Y.ravel(), Z.ravel()], fs.tolist()); sand.location.z = gz + .010; sand.data.materials.append(M.sand())
wd = bpy.data.worlds.new("Golden hour"); scene.world = wd
try: wd.use_nodes = True
except Exception: pass
t = wd.node_tree; t.nodes.clear(); N_ = t.nodes.new; Lk = t.links.new
SUN_AZ = float(os.environ.get("SUN_AZ", 205)); tc, mp, en, bg, ou, cl, tint = [N_(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexEnvironment", "ShaderNodeBackground", "ShaderNodeOutputWorld", "ShaderNodeMix", "ShaderNodeMix")]
en.image = bpy.data.images.load(str(CACHE / "dl/sky.hdr")); mp.name = "sky_rotation"
cl.data_type = tint.data_type = "RGBA"; cl.blend_type = "DARKEN"; cl.inputs[0].default_value = 1; cl.inputs[7].default_value = (9, 8, 7, 1)   # sun disc removed: a Sun lamp replaces it
tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1; tint.inputs[7].default_value = (1.18, .98, .80, 1)
Lk(tc.outputs["Generated"], mp.inputs[0]); Lk(mp.outputs[0], en.inputs[0]); Lk(en.outputs[0], cl.inputs[6]); Lk(cl.outputs[2], tint.inputs[6]); Lk(tint.outputs[2], bg.inputs[0]); Lk(bg.outputs[0], ou.inputs[0])
bg.inputs[1].default_value = 1.5
sl = bpy.data.lights.new("Sun", "SUN"); sl.energy = 4.2; sl.angle = math.radians(1.2); sl.color = (1, .62, .33); so = bpy.data.objects.new("Sun", sl); scene.collection.objects.link(so)
fl = bpy.data.lights.new("Bounce", "AREA"); fl.shape = "DISK"; fl.size = 1.6; fl.energy = 20; fl.color = (1, .86, .72); fo = bpy.data.objects.new("Bounce", fl); scene.collection.objects.link(fo)
fo.location = (1.1, -2.2, 1.9); fo.rotation_euler = (Vector((0, -.1, 1.6)) - fo.location).to_track_quat("-Z", "Y").to_euler()

# ---------------------------------------------------------------- render settings
scene.render.engine = "CYCLES"; cy = scene.cycles; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
cy.sample_clamp_indirect = 6; cy.max_bounces = 10; cy.transparent_max_bounces = 16; cy.caustics_refractive = cy.caustics_reflective = False
scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.resolution_x, scene.render.resolution_y, scene.render.fps = 2560, 1440, 60
for s in "LR": scene["eye" + s] = [float(x) for x in eyeC[s]]
scene["eye"] = [float(x) for x in (eyeC["L"] + eyeC["R"]) / 2]
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True); print("saved", OUT)
