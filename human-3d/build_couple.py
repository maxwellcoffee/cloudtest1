"""Builds the two playable walkers as light, fully skinned glTF: WHO=him|her -> play/{him,her}.glb
What is only hers stands in her.py and skin_her.py, what is only his in him.py and skin_him.py. How to run it: README.md, "Rebuild the characters"."""
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *
import addon_utils, bmesh, time, pickle
os.environ.setdefault("BLENDER_USER_RESOURCES", str(CACHE / "bu"))
bpy.ops.extensions.repo_refresh_all(); addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService as H
from bl_ext.user_default.mpfb.services.targetservice import TargetService as T
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
import materials as M, hair as HR, feet as FT
WHO = os.environ.get("WHO", "her"); HER = WHO == "her"; FAST = "FAST" in os.environ; REUSE = "REUSE" in os.environ; T0 = time.time(); rng = np.random.default_rng(5)
if HER: import her as HL, skin_her as SH
else: import him as ME_, skin_him as SH_
TMP = pathlib.Path(os.environ.get("BAKE_DIR", CACHE / f"bake_{WHO}")); TMP.mkdir(exist_ok=True); log = lambda *a: print("##", round(time.time() - T0), *a, flush=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; upd = lambda: bpy.context.view_layer.update()

# ---------------------------------------------------------------- anatomy
mac = T.get_default_macro_info_dict()
if HER: mac.update(**HL.MACRO)
else: mac.update(ME_.MACRO)
body = H.create_human(macro_detail_dict=mac)
if HER: F = dict(HL.TARGETS)
else: F = ME_.targets()
for k, w in F.items():
    p = T.target_full_path(k)
    if p: T.load_target(body, p, weight=w)
    else: print("## missing target", k)
rig = H.add_builtin_rig(body, "default"); rig.name = "rig"; body.name = "skin"; A = {}
C = "clothes/"; want = [("eyes", "eyes/high-poly/high-poly", "Eyes"), ("brow", "eyebrows/eyebrow001/eyebrow001" if not HER else "eyebrows/eyebrow006/eyebrow006", "Eyebrows"), ("teeth", "teeth/teeth_base/teeth_base", "Teeth"), ("shoes", C + "shoes01/shoes01", "Clothes")]
want += [("top", C + "female_elegantsuit01/female_elegantsuit01", "Clothes"), ("legs", C + "female_casualsuit01/female_casualsuit01", "Clothes")] if HER else [("top", C + "male_casualsuit02/male_casualsuit02", "Clothes")]
for key, p, t in want: A[key] = H.add_mhclo_asset(str(MH / (p + ".mhclo")), body, asset_type=t, subdiv_levels=0); A[key].name = key
upd(); rig.data.pose_position = "REST"; upd(); T.bake_targets(body)
if HER:
    me = body.data; V = coords(me).copy(); nV = len(V)
else:
    me = body.data; V = coords(me); nV = len(V)
    V = ME_.sculpt(V, np.array([any(g.group == body.vertex_groups['body'].index for g in v.groups) for v in me.vertices])); V = ME_.resculpt(V.astype(float), V[:, 2] > 1.60).astype(np.float32); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.update(); upd()
def group(name, o=body):
    gi = o.vertex_groups[name].index; w = np.zeros(len(o.data.vertices))
    for v in o.data.vertices:
        for g in v.groups:
            if g.group == gi: w[v.index] = g.weight
    return w
if HER:
    V = HL.sculpt(V.astype(float), group).astype(np.float32); me.vertices.foreach_set("co", V.ravel()); me.update(); upd()
    HL.lids(body, V.astype(float), group, np.array(rig.data.bones['orbicularis03.L'].head_local)); set_attr(me, "lipside", HL.lipside(V.astype(float)))
B0 = {b.name: np.array(b.head_local) for b in rig.data.bones}; Bt = {b.name: np.array(b.tail_local) for b in rig.data.bones}
wco = lambda o: np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices])

# ---------------------------------------------------------------- landmarks and paint masks
E_ = wco(A["eyes"]); eyeC = {}
if HER:
    for s, sg in (("L", 1), ("R", -1)):
        q = E_[E_[:, 0] * sg > 0]; lo, hi = q.min(0), q.max(0); R = (hi[0] - lo[0]) / 2; eyeC[s] = np.array([(lo[0] + hi[0]) / 2, lo[1] + R + .0010, (lo[2] + hi[2]) / 2])
else:
    for s, sg in (("L", 1), ("R", -1)):
        q = E_[E_[:, 0] * sg > 0]; lo, hi = q.min(0), q.max(0); R = (hi[0] - lo[0]) / 2; eyeC[s] = np.array([(lo[0] + hi[0]) / 2, lo[1] + R + .0010 + ME_.EYE_BACK, (lo[2] + hi[2]) / 2])
    bg_ = group("body") > .5; V[:] = ME_.rims(V.astype(float), [p.vertices[:] for p in me.polygons if bg_[list(p.vertices)].all()], eyeC, R); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.update()
lips = group("lips"); lipP = V[lips > .5]; mouthC = lipP.mean(0); ears = group("ears"); bodyg = group("body") > .5; head = bodyg & (V[:, 2] > mouthC[2] - .12); ez = eyeC["L"][2]
fr = V[head & (abs(V[:, 0]) < .012) & (V[:, 2] < ez) & (V[:, 2] > mouthC[2])]; noseT = fr[fr[:, 1].argmin()]; topz = V[bodyg][:, 2].max(); log("height", V[bodyg][:, 2].max() - V[bodyg][:, 2].min(), "eye", ez)
g3 = lambda c, r: np.exp(-(((V - c) / r) ** 2).sum(1)); red = .6 * g3(noseT, .018) + ears * .5; und = np.zeros(nV); oily = .6 * g3(noseT, .022)
for s, sg in (("L", 1), ("R", -1)): red += .6 * g3(np.array([sg * .045, noseT[1] + .035, noseT[2] + .008]), [.022, .03, .018]); und += (.4 if HER else .9) * g3(eyeC[s] + [0, -R, -.017], [.017, .02, .007])
fore = smooth(ez + .030, ez + .044, V[:, 2]) * smooth(ez + .080, ez + .062, V[:, 2]) * smooth(.05, .034, abs(V[:, 0])) * (V[:, 1] < noseT[1] + .075) * (0 if HER else .5)
ear_y = V[ears > .5][:, 1].min(); y, z, ax = V[:, 1], V[:, 2], abs(V[:, 0]); t = np.clip((ear_y - y) / (ear_y - mouthC[1]), 0, 1); line = (ez - .012) * (1 - t) + (mouthC[2] + .006) * t - .022 * np.sin(np.pi * t)
beard = smooth(line + .006, line - .009, z) * smooth(ear_y + .010, ear_y - .004, y); beard = np.maximum(beard, smooth(noseT[2] - .010, noseT[2] - .015, z) * smooth(.036, .028, ax) * (z > mouthC[2] - .002) * (y < mouthC[1] + .03))
if HER:
    beard = beard * smooth(mouthC[2] - .098, mouthC[2] - .060, z) * head * (1 - smooth(0, .25, lips)) * 0
else:
    t2 = smooth(line + .012, line - .024, z) * smooth(ear_y + .012, ear_y - .010, y); beard = np.maximum(t2 * .85, beard * smooth(.050, .034, ax) * (z > mouthC[2] - .06))
    beard = beard * smooth(mouthC[2] - .098, mouthC[2] - .060, z) * head * (1 - smooth(0, .25, lips)) * 0      # nobody here has a beard
    PT = ME_.paint(V, ez, noseT, mouthC, lips, ears, R, eyeC)
for k, v in dict(redness=red.clip(0, 1), undereye=und.clip(0, 1), oily=oily.clip(0, 1), liptint=lips, forehead=fore, crow=0 * z, stubble=beard).items(): set_attr(me, k, v)
set_attr(me, "rest_co", V, "FLOAT_VECTOR")
if HER: MK = HL.Marks(V.astype(float), eyeC, R, V[ears > .5].astype(float))

# ---------------------------------------------------------------- head surface for growing hair on
sub = body.modifiers.new("grow", "SUBSURF"); sub.levels = 2; upd(); ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh(); em.calc_loop_triangles()
DV = coords(em).copy(); DF = np.array([t.vertices[:] for t in em.loop_triangles]); dat = lambda k: np.array([d.value for d in em.attributes[k].data]); dbeard, dlips = dat("stubble"), dat("liptint"); ev.to_mesh_clear(); body.modifiers.remove(sub)
keep = DV[:, 2] > mouthC[2] - .13; rm = -np.ones(len(DV), int); rm[keep] = np.arange(keep.sum()); DF = rm[DF[keep[DF].all(1)]]; DV, dbeard, dlips = DV[keep], dbeard[keep], dlips[keep]
hx, hy, hz = DV.T; headC = np.array([0, (hy.min() + hy[hz > ez].max()) / 2, ez + .02]); STR = []      # (points, width, colour, variation, guide-info)
def onskin(o_, n, p):   # follicles sampled from the fitted brow card
    bv = wco(o_); bme = o_.data; bme.calc_loop_triangles(); uvl = bme.uv_layers.active.data; al = np.asarray(Image.open(next((MH / p).glob("*.png"))).convert("RGBA"))[..., 3] / 255.
    tri = np.array([t.vertices[:] for t in bme.loop_triangles]); tuv = np.array([[uvl[l].uv[:] for l in t.loops] for t in bme.loop_triangles]); ar = np.linalg.norm(np.cross(bv[tri[:, 1]] - bv[tri[:, 0]], bv[tri[:, 2]] - bv[tri[:, 0]]), axis=1)
    f = rng.choice(len(tri), 60000, p=ar / ar.sum()); r = rng.random((60000, 2)); m = r.sum(1) > 1; r[m] = 1 - r[m]; b = np.c_[1 - r.sum(1), r][..., None]; P = (bv[tri[f]] * b).sum(1); u = (tuv[f] * b).sum(1)
    a = al[((1 - u[:, 1]) % 1 * (al.shape[0] - 1)).astype(int), (u[:, 0] % 1 * (al.shape[1] - 1)).astype(int)]; P = P[rng.random(60000) < a ** 1.2][:n]; d, i = SF.tree.query(P); return P - SF.N[i] * ((P - DV[i]) * SF.N[i]).sum(1, keepdims=True), SF.N[i]
if not HER: LID = ME_.lid_edges(DV.astype(float), eyeC["L"], R)
SF = HR.Surf(DV, DF, np.ones(len(DV)))
if HER:
    STR += [("brows", HL.brows(SF, DV, MK, rng), .00011, (.016, .0095, .0070), .25, None), *HL.lashes(MK, rng)]
else:
    for s, sg in (("L", 1), ("R", -1)):
        strips = sorted((V[group(f"helper-{s.lower()}-eyelashes-{i}") > .5] for i in (1, 2)), key=lambda q: q[:, 2].mean())
        for up, q in enumerate(strips):
            d = np.linalg.norm(q - eyeC[s], axis=1); root = q[d < np.median(d)]; ft = lambda k: np.poly1d(np.polyfit(root[:, 0], root[:, k], 4)); ry, rz = ft(1), ft(2); x0, x1 = root[:, 0].min(), root[:, 0].max(); n = 110 if up else 26
            x = np.linspace(x0, x1, n + 2)[1:-1]; r0 = np.c_[x, ry(x), rz(x)]; fw = HR.unit(np.c_[(x - eyeC[s][0]) * 1.1 + sg * .004, np.full(n, -.0135), np.full(n, .0015 if up else -.006)] + rng.normal(0, .0016, (n, 3))); ln = (.0046 if up else .0018) * rng.uniform(.6, 1.1, n); tt = np.linspace(0, 1, 4)
            # short fine lashes that start on the lid edge itself; the dark line between them is painted
            q_ = LID[1 - up] * [sg, 1, 1]; n = 130 if up else 26; k_ = np.linspace(3.2, 35.6, n) + rng.normal(0, .07, n); r0 = np.stack([np.interp(k_, np.arange(40), q_[:, j]) for j in range(3)], 1) + [0, -.0004, .0002 if up else -.0010]; r0 = eyeC[s] + HR.unit(r0 - eyeC[s]) * (R + (.0019 if up else .0012)); fw = HR.unit(np.c_[(r0[:, 0] - eyeC[s][0]) * 28 + rng.normal(0, .06, n), np.full(n, -.9), np.full(n, -.42 if up else -.75) + rng.normal(0, .05, n)]); ln = (.0048 if up else .0016) * rng.uniform(.62, 1.05, n) * (.35 + .65 * np.sin(np.pi * np.clip((k_ - 2) / 37, 0, 1)) ** .6); tt = np.linspace(0, 1, 4); wd_ = np.full(n, .00018 if up else .00008)
            if up: n2 = 150; k2 = np.linspace(4., 36.0, n2) + rng.normal(0, .08, n2); u2 = (abs(np.interp(k2, np.arange(40), q_[:, 0])) - abs(eyeC[s][0]) + .0140) / .0280; th = smooth(.02, .42, u2) * (1 - .55 * smooth(.88, 1.04, u2)); r2 = np.stack([np.interp(k2, np.arange(40), q_[:, j]) for j in range(3)], 1) + np.c_[0 * k2, 0 * k2, .00010 + .00050 * th]; r2 = eyeC[s] + HR.unit(r2 - eyeC[s]) * (R + .0021); f2 = HR.unit(np.c_[sg * (.10 + .55 * (u2 - .4)) + rng.normal(0, .10, n2), np.full(n2, -.42), np.full(n2, -.80)]); r0 = np.r_[r0, r2]; fw = np.r_[fw, f2]; ln = np.r_[ln, (.00030 + .00105 * th) * rng.uniform(.75, 1.25, n2)]; wd_ = np.r_[wd_, .00006 + .00028 * th]; n = n + n2
            STR.append((f"lash.{up}.{s}", r0[:, None] + fw[:, None] * (ln[:, None] * tt)[..., None] + np.array([0, 0, .38 if up else -.2]) * (ln[:, None] * tt ** 2)[..., None], wd_, (.0115, .0075, .0058), .1, f"orbicularis0{3 if up else 4}.{s}"))
earT = HR.cKDTree(V[ears > .5]); notear = earT.query(DV)[0] > .0035

# ---------------------------------------------------------------- clothes: fitted garments recut into the outfits
def freeze(o, lv=0):
    arm = [m for m in o.modifiers if m.type == "ARMATURE"]
    for m in arm: m.show_viewport = False
    for m in [m for m in o.modifiers if m.type != "ARMATURE"]: o.modifiers.remove(m)
    if lv: m = o.modifiers.new("s", "SUBSURF"); m.levels = lv
    upd(); dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    for m in [m for m in o.modifiers if m.type != "ARMATURE"]: o.modifiers.remove(m)
    o.data = m2
    for m in arm: m.show_viewport = True
    if not arm: m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig
    upd()
def islands(m):
    par = list(range(len(m.vertices)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for e in m.edges: a, b = map(find, e.vertices); par[a] = b
    return np.array([find(i) for i in range(len(par))])
def drop(o, mask):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(mask)[0]], context="VERTS"); bm.to_mesh(o.data); bm.free()
def cut(o, axis_pt, axis_n, sel=None):   # planar cut, removes the side the normal points to
    bm = bmesh.new(); bm.from_mesh(o.data); vs = [v for v in bm.verts if sel is None or sel(v.co)]; ss = set(vs); geo = vs + [e for e in bm.edges if e.verts[0] in ss and e.verts[1] in ss] + [f for f in bm.faces if all(v in ss for v in f.verts)]
    bmesh.ops.bisect_plane(bm, geom=geo, plane_co=axis_pt, plane_no=axis_n, clear_outer=True); bm.to_mesh(o.data); bm.free()
def nrm(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("normal", a); return a.reshape(-1, 3)
def setco(o, c): o.data.vertices.foreach_set("co", np.asarray(c, np.float32).ravel()); o.data.update()
def blur(o, val, it=8):
    e = np.array([q.vertices[:] for q in o.data.edges]); n = len(val); dg = np.bincount(e.ravel(), minlength=n)[:, None].clip(1)
    for _ in range(it): a = np.zeros_like(val); np.add.at(a, e[:, 0], val[e[:, 1]]); np.add.at(a, e[:, 1], val[e[:, 0]]); val = .5 * val + .5 * a / dg
    return val
def armw(o, it=4):   # how much of each vertex belongs to an arm, from its skin weights
    nm = {g.index: g.name.startswith(('upperarm', 'lowerarm', 'wrist', 'finger')) for g in o.vertex_groups}; return blur(o, np.array([[sum(g.weight for g in v.groups if nm.get(g.group))] for v in o.data.vertices]), it)[:, 0]
def armt(c):  # 0 shoulder, 1 elbow, 2 wrist; and distance from the arm axis
    out = np.full(len(c), -1.); rad = np.zeros(len(c)); per = np.zeros((len(c), 3))
    for s, sg in (("L", 1), ("R", -1)):
        a, b, d = B0[f"upperarm01.{s}"], B0[f"lowerarm01.{s}"], B0[f"wrist.{s}"]; m = c[:, 0] * sg > 0
        for p, q, o_ in ((a, b, 0), (b, d, 1)):
            u = q - p; L = (u @ u) ** .5; k = (c - p) @ u / L ** 2; w = m & ((k >= 0) if o_ else (k > -.6) & (k < 1)); pr = c - p - k[:, None] * u; w &= (abs(c[:, 0]) > abs(a[0]) - .06) & (np.linalg.norm(pr, axis=1) < .125); out[w] = o_ + k[w]; rad[w] = np.linalg.norm(pr[w], axis=1); per[w] = pr[w]
    return out, rad, per
freeze(A["top"], 1); top = A["top"]; hipz, knee, ank = B0["upperleg01.L"][2], B0["lowerleg01.L"][2], B0["foot.L"][2]; waist = B0["spine04"][2]
if HER: freeze(A["legs"], 1); legs = A["legs"]; i = islands(legs.data); c = coords(legs.data); drop(legs, np.isin(i, [k for k in np.unique(i) if c[i == k][:, 2].mean() > waist - .02]))
else: legs = top.copy(); legs.data = top.data.copy(); legs.name = "legs"; sc.collection.objects.link(legs); i = islands(legs.data); c = coords(legs.data); drop(legs, np.isin(i, [k for k in np.unique(i) if c[i == k][:, 2].mean() > waist - .02]))
i = islands(top.data); c = coords(top.data); 
for k in np.unique(i): log("top island", (i == k).sum(), c[i == k][:, 2].min().round(2), c[i == k][:, 2].max().round(2))
drop(top, np.isin(i, [k for k in np.unique(i) if c[i == k][:, 2].mean() < waist + .06]))
crop = knee - (.13 if HER else .10); cut(legs, (0, 0, crop), (0, 0, -1)); c = coords(top.data); log("legs", len(legs.data.vertices), "top z", c[:, 2].min(), c[:, 2].max())
if HER:   # three-quarter sleeves
    for s, sg in (("L", 1), ("R", -1)): p, q = B0[f"lowerarm01.{s}"], B0[f"wrist.{s}"]; cut(top, tuple(p + (q - p) * .55), tuple(HR.unit(q - p)), lambda co, sg=sg: co.x * sg > abs(p[0]) - .02)
# hem: extend the top down over the hips
at0 = armt(coords(top.data))[0]; bz = np.sort(coords(top.data)[(at0 < .5) & (abs(coords(top.data)[:, 0]) < .2)][:, 2])[60]; cut(top, (0, 0, max(bz + .035, waist - .03)), (0, 0, -1), lambda co: armt(np.array([co[:]]))[0][0] < .8)
bm = bmesh.new(); bm.from_mesh(top.data); bm.verts.ensure_lookup_table(); z0 = min(v.co.z for v in bm.verts if abs(v.co.x) < .12); ed = [e for e in bm.edges if e.is_boundary and max(v.co.z for v in e.verts) < z0 + .012 and max(abs(v.co.x) for v in e.verts) < .24]
zend = hipz - (.20 if HER else .11); K = 14; nold = len(bm.verts); cen = np.mean([v.co[:] for e in ed for v in e.verts], 0); log("hem edges", len(ed), z0, zend)
for k in range(K):
    r = bmesh.ops.extrude_edge_only(bm, edges=ed); ed = [g for g in r["geom"] if isinstance(g, bmesh.types.BMEdge)]
    for v in {v for e in ed for v in e.verts}: v.co.z = z0 + (zend - z0) * (k + 1) / K
bm.to_mesh(top.data); bm.free()
lc = coords(legs.data); lt = HR.cKDTree(lc); lw = [{legs.vertex_groups[g.group].name: g.weight for g in v.groups} for v in legs.data.vertices]
c = coords(top.data); skirt = c[:, 2] < z0 - 1e-4; skirt &= armt(c)[0] < .75
ang = np.arctan2(c[:, 0], -(c[:, 1] - cen[1])); hipr = np.zeros(len(c))   # wrap the skirt over the trousers below it
la = np.arctan2(lc[:, 0], -(lc[:, 1] - cen[1])); lr = np.hypot(lc[:, 0], lc[:, 1] - cen[1])
for i in np.nonzero(skirt)[0]:
    m = (abs((la - ang[i] + np.pi) % (2 * np.pi) - np.pi) < .2) & (lc[:, 2] > c[i, 2] - .02); hipr[i] = max(np.hypot(c[i, 0], c[i, 1] - cen[1]), lr[m].max() + .014 if m.any() else 0)
c[skirt, 0] = np.sin(ang[skirt]) * hipr[skirt]; c[skirt, 1] = cen[1] - np.cos(ang[skirt]) * hipr[skirt]; setco(top, c)
c2 = blur(top, c.copy(), 6); c2[:, 2] = c[:, 2]; c[skirt] = c2[skirt]; setco(top, c)
f = smooth(z0, zend, c[:, 2]); near = lt.query(c)[1]
if HER:
    for i in np.nonzero(skirt)[0]:   # weights ease from the waist to the thigh beneath, averaged across the front so it doesn't split
        break
        w = {top.vertex_groups[g.group].name: g.weight * (1 - f[i]) for g in top.data.vertices[i].groups}
        for k, v in lw[near[i]].items(): w[k] = w.get(k, 0) + v * f[i] * .72
        w["root"] = w.get("root", 0) + .28 * f[i]
        for g in list(top.data.vertices[i].groups): top.vertex_groups[g.group].remove([int(i)])
        for k, v in w.items():
            if v > .01: (top.vertex_groups.get(k) or top.vertex_groups.new(name=k)).add([int(i)], v, "REPLACE")
    HL.skirt_weights(top, legs, c, np.nonzero(skirt)[0], lc, lt, lw, z0, hipz)      # the skirt moves with the thighs beneath it
else:
    for i in np.nonzero(skirt)[0]:   # weights ease from the waist to the thigh beneath, averaged across the front so it doesn't split
        w = {top.vertex_groups[g.group].name: g.weight * (1 - f[i]) for g in top.data.vertices[i].groups}
        for k, v in lw[near[i]].items(): w[k] = w.get(k, 0) + v * f[i] * .62
        for a_ in ('upperleg01', 'upperleg02'): t_ = w.get(a_ + '.L', 0) + w.get(a_ + '.R', 0); r_ = float(smooth(-.11, .11, c[i, 0])); w[a_ + '.L'], w[a_ + '.R'] = t_ * r_, t_ * (1 - r_)
        w["root"] = w.get("root", 0) + .38 * f[i]
        for g in list(top.data.vertices[i].groups): top.vertex_groups[g.group].remove([int(i)])
        for k, v in w.items():
            if v > .01: (top.vertex_groups.get(k) or top.vertex_groups.new(name=k)).add([int(i)], v, "REPLACE")
    # even the weights out over the skirt, or the hem steps wherever the nearest trouser vertex changes
    W_ = np.zeros((len(c), len(top.vertex_groups))); gn = [g.name for g in top.vertex_groups]
    for v in top.data.vertices:
        for g in v.groups: W_[v.index, g.group] = g.weight
    W_ /= W_.sum(1, keepdims=True).clip(1e-6); W0 = W_.copy(); W_ = blur(top, W_, 30); W_ = W0 + (W_ - W0) * smooth(0, .12, f)[:, None]
    # the exporter keeps four bones a vertex: gather the skirt onto root, lowest spine and the two thighs so nothing is cut off
    col = {k: gn.index(k) for k in ("root", "spine05", "upperleg01.L", "upperleg01.R")}; G_ = np.zeros_like(W_)
    for j, k in enumerate(gn): G_[:, col.get(k) if k in col else col["upperleg01" + k[-2:]] if k.startswith("upperleg") else col["spine05"]] += W_[:, j]
    q_ = smooth(0, .25, f)[:, None]; W_ = W_ * (1 - q_) + G_ * q_; log("skirt influences", (W_[skirt] > .004).sum(1).max(), np.sort(W_[skirt & (f > .25)], 1)[:, :-4].sum(1).max().round(4))
    for i in np.nonzero(skirt)[0]:
        for g in list(top.data.vertices[int(i)].groups): top.vertex_groups[g.group].remove([int(i)])
        for k in np.nonzero(W_[i] > .004)[0]: top.vertex_groups[gn[k]].add([int(i)], float(W_[i, k]), "REPLACE")
# ease and folds
at, ar_, per = armt(c); aw = armw(top); at = np.where(aw > .3, np.where(at < -.7, 1., at), -1.); n = blur(top, nrm(top).copy(), 6); n /= np.linalg.norm(n, axis=1, keepdims=True).clip(1e-6); arm = smooth(.25, .85, aw); tor = 1 - arm; upz = smooth(waist + .05, B0["clavicle.L"][2] - .02, c[:, 2])
if HER:
    ease = tor * (.012 + ((-.004)) * smooth(waist + .22, waist, c[:, 2]) * 1) * (1 - .75 * upz); ease += arm * ((.0045 + .0315 * smooth(.55, 1.5, at)))
    fl = smooth(z0 + .04, zend, c[:, 2]) * (c[:, 2] < z0 + .04) * tor; foldy = fl * (.007 * np.sin(ang * 9 + 1.5 * np.sin(ang * 2)) + .003 * np.sin(ang * 19 + 1) + .011)
    ph = np.arctan2(per[:, 2], per[:, 1]); foldy += arm * (((.0034 * np.sin(ph * 4 + at * 3.2 + .8 * np.sin(at * 4)) + .0016 * np.sin(ph * 9 - at * 5)) * smooth(.15, 1.1, at) + .0022 * np.sin(at * 9 + 2.6 * np.sin(ph + .6)) * np.exp(-((at - .95) / .38) ** 2)))
else:
    ease = tor * (.018 + .012 * smooth(waist + .22, waist, c[:, 2]) * 1) * (1 - .75 * upz); ease += arm * ((.007 + .010 * smooth(.3, 1.1, at) - .008 * smooth(1.6, 1.95, at)))
    fl = smooth(z0 + .04, zend, c[:, 2]) * (c[:, 2] < z0 + .04) * tor; foldy = fl * (.009 * np.sin(ang * 9 + 1.5 * np.sin(ang * 2)) + .003 * np.sin(ang * 19 + 1) + .012)
    ph = np.arctan2(per[:, 2], per[:, 1]); foldy += arm * (.0045 * np.sin(at * 26 + 2.2 * np.sin(ph) + c[:, 0] * 9) + .003 * np.sin(at * 51 + 3 * np.sin(ph + 1))) * smooth(.1, .5, at)
foldy += tor * (1 - fl) * .0035 * np.sin(c[:, 0] * 60 + c[:, 2] * 34 + 3 * np.sin(c[:, 2] * 15)) * smooth(B0["clavicle.L"][2], waist, c[:, 2])
if HER:
    ZS = waist + .070; foldy = foldy * (1 - .75 * tor * np.exp(-((c[:, 2] - ZS) / .030) ** 2)) - tor * .013 * np.exp(-((c[:, 2] - ZS) / .030) ** 2)      # drawn in by the sash
    c = HL.fit_robe(c, tor, V[bodyg], lc, ZS, zend, float(cen[1])); foldy = foldy + tor * smooth(ZS - .02, ZS - .06, c[:, 2]) * -.008; ease = ease * (1 - tor * smooth(ZS + .06, ZS, c[:, 2]))
    c += n * (ease + foldy)[:, None]
    c -= per * (.075 * arm * smooth(-.45, .0, at) * smooth(1.25, .75, at))[:, None]
    setco(top, c)
else:
    q_ = lambda a, b, f, p: np.sin(c @ np.array([a, b, f]) + p); amp = .0022 * smooth(.15, .5, at) + .0040 * np.exp(-((at - 1.02) / .22) ** 2) + .0045 * smooth(1.55, 1.9, at); fa = np.sin(at * 30 + 1.6 * np.sin(ph * 2 + at * 5) + 1.2 * q_(31, 22, 9, 1)) * (.65 + .35 * np.sin(ph + at * 6)) + .5 * np.sin(ph * 3 + at * 11)
    zb_ = waist + ME_.ZB; pleat = smooth(zb_ - .035, zb_ - .16, c[:, 2]) * (.0050 * np.sin(ang * 13 + 1.2 * np.sin(ang * 3 + 1) + c[:, 2] * 6) + .0022 * np.sin(ang * 29 + 2 * np.sin(ang * 5))) + smooth(zb_ + .03, zb_ + .10, c[:, 2]) * smooth(B0["clavicle.L"][2] + .02, B0["clavicle.L"][2] - .06, c[:, 2]) * (.0022 * np.sin(c[:, 0] * 95 + 2 * np.sin(c[:, 2] * 16)) + .0016 * q_(40, 11, 48, 2))
    c = ME_.slim(c + n * ease[:, None], V, [p.vertices[:] for p in me.polygons if bodyg[list(p.vertices)].all()], B0, waist, aw, at, lambda v_, i_: blur(top, v_, i_)); full = arm * .002 * smooth(.35, .75, at) * smooth(1.98, 1.6, at)
    c += n * (full + arm * amp * .55 * fa + tor * pleat + tor * .010 * smooth(zb_ - .03, zend, c[:, 2]))[:, None]; c = c + (blur(top, c.copy(), 3) - c) * (arm * .8)[:, None]; c = ME_.straight(c, cen, waist, 1 - arm); c = ME_.caps(c, *armt(c), B0, lambda v_, i_: blur(top, v_, i_)); setco(top, c); ME_.finer(top, armt, B0); ZN = ME_.split_neck(top, B0["clavicle.L"][2], cen[1]); ME_.level_hem(top, cen, zend)
c = lc.copy(); n = blur(legs, nrm(legs).copy(), 6); n /= np.linalg.norm(n, axis=1, keepdims=True).clip(1e-6); d = smooth(hipz - .02, crop, c[:, 2]); s_ = np.sign(c[:, 0]); la = np.arctan2(c[:, 0] - s_ * abs(B0["lowerleg01.L"][0]), -(c[:, 1] - B0["lowerleg01.L"][1]))
inner = 1 - .65 * smooth(.055, .02, abs(c[:, 0])) * (c[:, 2] < hipz); wide = (.006 + d ** .8 * (.030 if HER else .022)) * inner
c += n * (wide + d * inner * (.007 * np.sin(la * 7 + 2 * np.sin(c[:, 2] * 9)) + .004 * np.sin(la * 13 + c[:, 2] * 30)) + (1 - d) * .002 * np.sin(c[:, 0] * 70 + c[:, 2] * 50))[:, None]
for sg in (1, -1): m = (c[:, 0] * sg < .004) & (s_ == sg) & (c[:, 2] < hipz - .05); c[m, 0] = sg * .004
if not HER: c = ME_.straight(c, cen, waist, 1., True)
setco(legs, c)
if HER:
    CAMI = HL.robe_front(top, body, rig, ZS, float(cen[1]), lambda n, v, f: mesh_obj(n, v, f)); c = coords(legs.data); s_ = np.sign(c[:, 0]); k = 1 - .20 * smooth(zend - .045, zend + .015, c[:, 2]); ax_ = np.c_[s_ * .098, np.full(len(c), B0['lowerleg01.L'][1] + .012)]; c[:, :2] = ax_ + (c[:, :2] - ax_) * k[:, None]; setco(legs, c); drop(legs, c[:, 2] > zend + .036)
    def attrs(o, kind):   # pattern coordinates for the painted cloth
        c = coords(o.data); set_attr(o.data, "rest_co", c, "FLOAT_VECTOR"); bm = bmesh.new(); bm.from_mesh(o.data); eb = np.array([v.is_boundary for v in bm.verts], float); bm.free(); set_attr(o.data, "edge", blur(o, eb[:, None], 1)[:, 0] * 1.6)
        at, _, per = armt(c); at = np.where(armw(o, 2) > .4, np.where(at < -.7, 1., at), -1.) if kind in ('tunic', 'robe') else at; u, v = c[:, 0].copy(), c[:, 2].copy()
        if kind == "tunic": a_ = (at > -.05) & (at < .9); u[a_] = per[a_, 1]; v[a_] = at[a_] * .28; set_attr(o.data, "sleeve", smooth(.0, .06, at)); set_attr(o.data, "armt", at)
        set_attr(o.data, "pu", u); set_attr(o.data, "pv", v)
else:
    ME_.even_weights(legs, smooth(crop + .16, crop + .07, c[:, 2]), lambda v_, i_: blur(legs, v_, i_))
    def attrs(o, kind):   # pattern coordinates for the painted cloth
        c = coords(o.data); set_attr(o.data, "rest_co", c, "FLOAT_VECTOR"); bm = bmesh.new(); bm.from_mesh(o.data); eb = np.array([v.is_boundary for v in bm.verts], float); bm.free(); set_attr(o.data, "edge", blur(o, eb[:, None], 1)[:, 0] * 1.6)
        at, _, per = armt(c); at = np.where(armw(o, 2) > .4, np.where(at < -.7, 1., at), -1.) if kind in ('tunic', 'robe') else at; u, v = c[:, 0].copy(), c[:, 2].copy()
        if kind == "tunic": a_ = (at > -.05) & (at < .9); u[a_] = per[a_, 1]; v[a_] = at[a_] * .28; set_attr(o.data, "sleeve", smooth(.0, .06, at)); set_attr(o.data, "armt", at)
        set_attr(o.data, "pu", u); set_attr(o.data, "pv", v)
        if kind == 'tunic': ME_.tunic_attrs(o, B0, waist, cen, armw)
attrs(top, "tunic" if not HER else "robe"); attrs(legs, "legs"); shoes = A["shoes"]; freeze(shoes, 1)
i = islands(shoes.data); c = coords(shoes.data); sock = np.isin(i, [k for k in np.unique(i) if c[i == k][:, 2].max() > ank + .055]); log("sock verts", sock.sum(), "of", len(c), [(int((i == k).sum()), round(float(c[i == k][:, 2].max()), 3)) for k in np.unique(i)][:12])
if HER and sock.sum() < len(c) * .8: drop(shoes, sock)
elif HER: drop(shoes, c[:, 2] > ank + .012)
else: SOCK_TOP = float(c[sock][:, 2].max()); drop(shoes, sock)
def leg_(sg, z):      # the middle of the leg at a height
    k = bodyg & (V[:, 0] * sg > 0) & (V[:, 2] < knee) & (abs(V[:, 0]) < .34) & (abs(V[:, 1] - B0['foot.L'][1]) < .075); r_ = V[k]; q = []
    for z_ in np.linspace(ank + .012, knee - .05, 14): s_ = r_[abs(r_[:, 2] - z_) < .022]; q.append([z_, *((s_[:, :2].min(0) + s_[:, :2].max(0)) / 2)]) if len(s_) > 5 else None
    q = np.array(q); return np.array([np.interp(z, q[:, 0], q[:, 1]), np.interp(z, q[:, 0], q[:, 2])])
c, H_, A_, X_ = FT.sole(coords(shoes.data), np.ones(len(shoes.data.vertices), bool)); setco(shoes, c)
if HER: c, *RIM = FT.collar(c, [list(p.vertices) for p in shoes.data.polygons], leg_); setco(shoes, c)
else: SOCK = FT.socks(V.astype(float), [p.vertices[:] for p in me.polygons if bodyg[list(p.vertices)].all()], leg_, ank - .022, SOCK_TOP)
for k_, v_ in (('soleh', H_), ('along', A_), ('across', X_)): set_attr(shoes.data, k_, v_)
if HER: c = coords(shoes.data); dz_ = c[:, 2].min() - .0005; c[:, 2] -= dz_; RIM[0][:, 2] -= dz_; setco(shoes, c); log("shoe rim", [round(float(c[(abs(c[:, 0]) > .1) & (abs(c[:, 1] - y_) < .012)][:, 2].max()), 3) for y_ in (-.16, -.12, -.08, -.04, 0, .03)])
attrs(shoes, "shoes"); log("garments cut")

# ---------------------------------------------------------------- sash and small things
if HER: notear_v = HR.cKDTree(V[ears > .5]).query(V)[0] > .012; EX = []; bvt = lambda o: BVHTree.FromPolygons([tuple(q) for q in coords(o.data)], [p.vertices[:] for p in o.data.polygons])
else: EX = []; bvt = lambda o: BVHTree.FromPolygons([tuple(q) for q in coords(o.data)], [p.vertices[:] for p in o.data.polygons])
def tube(path, r, k=8, closed=False, squash=1.):
    p = np.asarray(path, float); n = len(p); t = np.gradient(p, axis=0) if not closed else np.roll(p, -1, 0) - np.roll(p, 1, 0); t = HR.unit(t); up = np.array([0, -1., 0]) if abs(t[:, 1]).mean() < .7 else np.array([0, 0, 1.]); a = HR.unit(np.cross(t, up)); b = np.cross(a, t); w = np.linspace(0, 2 * np.pi, k, endpoint=False)
    r = np.broadcast_to(r, (n,)); vs = p[:, None] + r[:, None, None] * (a[:, None] * np.cos(w)[None, :, None] * squash + b[:, None] * np.sin(w)[None, :, None]); i = np.arange(n * k).reshape(n, k); j = np.roll(i, -1, 1); i2, j2 = np.roll(i, -1, 0), np.roll(j, -1, 0); m = n if closed else n - 1
    return vs.reshape(-1, 3), np.stack([i[:m], j[:m], j2[:m], i2[:m]], -1).reshape(-1, 4).tolist()
def join(parts):
    vs, fs, k = [], [], 0
    for v, f in parts: vs.append(v); fs += [[q + k for q in g] for g in f]; k += len(v)
    return np.concatenate(vs), fs
if HER:
    def rt(name, col=None, nr=None, rough=.8, vcol=False, base=(1, 1, 1), alpha=1.):
        n = NT("rt_" + name); d = {"Roughness": rough}; d["Base Color"] = n.img(col) if col else n("ShaderNodeVertexColor", layer_name="Col").outputs[0] if vcol else base
        if nr: d["Normal"] = n("ShaderNodeNormalMap", {"Color": n.img(nr, False)}).outputs[0]
        if alpha < 1: d["Alpha"] = alpha; n.mat.surface_render_method = "BLENDED"
        return n.out(n("ShaderNodeBsdfPrincipled", d))
else:
    def rt(name, col=None, nr=None, rough=.8, vcol=False, base=(1, 1, 1), alpha=1., spec=.5):
        n = NT("rt_" + name); d = {"Roughness": rough, "Specular IOR Level": spec}; d["Base Color"] = n.img(col) if col else n("ShaderNodeVertexColor", layer_name="Col").outputs[0] if vcol else base
        if nr: d["Normal"] = n("ShaderNodeNormalMap", {"Color": n.img(nr, False)}).outputs[0]
        if alpha < 1: d["Alpha"] = alpha; n.mat.surface_render_method = "BLENDED"
        return n.out(n("ShaderNodeBsdfPrincipled", d))
def like(o, src, pts, k=4):   # the shares of the bones of the nearest points of src
    q = coords(src.data); ok = np.nonzero(np.array([len(v.groups) > 0 for v in src.data.vertices]))[0]; d, i = HR.cKDTree(q[ok]).query(pts, k=k); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); names = {g.index: g.name for g in src.vertex_groups if g.name in rig.data.bones}; W = {}
    for a in range(len(pts)):
        for b, x in zip(ok[i[a]], w[a]):
            for g in src.data.vertices[int(b)].groups:
                if g.group in names and g.weight * x > .004: W.setdefault(names[g.group], {}); W[names[g.group]][a] = W[names[g.group]].get(a, 0) + g.weight * x
    for g_, l in W.items():
        vg = o.vertex_groups.new(name=g_)
        for a, x in l.items(): vg.add([a], float(x), "REPLACE")
def rigid(name, parts, mat, bone, weights=None):
    v, f = join(parts); o = mesh_obj(name, v, f); o.data.materials.append(mat); o.parent = rig; m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig
    if weights is None: o.vertex_groups.new(name=bone).add(list(range(len(v))), 1, "REPLACE")
    else: weights(o)
    EX.append(o); return o
def knit(name, v, f, c, src, rough): o = rigid(name, [(v, f)], rt(name, vcol=True, rough=rough), "", lambda o: like(o, src, v)); o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT").data.foreach_set("color", np.c_[c, np.ones(len(c))].clip(0, 1).astype(np.float32).ravel()); return o
if HER: knit("trim_rim", *RIM[:3], shoes, .7)
else: SOCKS = knit("trim_sock", *SOCK[:3], body, .95)
if HER:
    sash, kn = HL.sash(bvt(top), ZS, float(cen[1]), tube); so = rigid("sash", sash, rt("sash", base=(.475, .280, .262), rough=.95), "spine04", lambda o: HL.copy_weights(o, top, blur, 5)); sc["sash"] = [float(q) for q in kn]
    sc["lid"] = [.74, .10]; sc["eyeEnv"] = .30; sc["blackhair"] = 1; sc["lips"] = [float(q) for q in (MK.p["mouth"][0], MK.p["stom"][2], MK.p["mouth"][2], MK.p["mouth"][1], MK.p["uptop"][2], MK.p["lowbot"][2])]      # how far her lids turn in a blink, and how much sky her eyes mirror (read by character.js)

# ---------------------------------------------------------------- hair
if HER:
    # small gold hoops
    hp = []
    for sg in (1, -1): tt = np.linspace(0, 2 * np.pi, 28, endpoint=False); cH = MK.lobe * [sg, 1, 1] + [sg * -.0005, .0005, -.0052]; hp.append(tube(np.c_[cH[0] + sg * .0022 * np.sin(tt), cH[1] + .0068 * np.cos(tt), cH[2] + .0072 * np.sin(tt)], .00065, 6, True))
    rigid("hoops", hp, rt("hoop", base=(.80, .50, .18), rough=.25), "head")
    # a pearl ring and a plain one, a fine bracelet and a hair-thin necklace, each moving with the skin it lies on
    gold = rt("gold", base=(.83, .56, .24), rough=.24); next(q for q in gold.node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Metallic"].default_value = .75; Vd = V.astype(float); skinw = lambda o: HL.copy_weights(o, body); fl = lambda n_: group(n_) + 0.
    def rings():
        global pr, dr
        Vd = coords(body.data).astype(float); pr, dr = HL.ring_path(Vd, fl("finger4-1.L"), B0["finger4-1.L"], Bt["finger4-1.L"], .62, .00062, gap=.0001, tree=bvt(body)); bk = HR.unit(np.cross(B0["finger4-1.L"] - B0["wrist.L"], B0["finger5-1.L"] - B0["finger2-1.L"])); k_ = (dr @ (bk * np.sign(bk @ [.5, 0, 1.]))).argmax()      # the back of the hand
        rl, _ = HL.ring_path(Vd, fl("finger4-1.R"), B0["finger4-1.R"], Bt["finger4-1.R"], .62, .0006, gap=.0001, tree=bvt(body)); bw, _ = HL.ring_path(Vd, np.maximum(fl("lowerarm02.R"), fl("wrist.R")), B0["lowerarm02.R"], Bt["lowerarm02.R"], .93, .0006, 56, .0016, .006)
        rigid("jewels", [tube(pr, .00062, 6, True), tube(rl, .0006, 6, True), tube(bw, .0006, 6, True), tube(ch, .00042, 4, True)], gold, None, skinw)
        rigid("pearl", [HL.ball(pr[k_] + dr[k_] * .0016, .0022)], rt("pearl", base=(.80, .74, .66), rough=.16), None, skinw)
    ch = HL.necklace(Vd[bodyg], nrm(body)[bodyg].astype(float), MK, mouthC, ZS)
    # long, black, parted just off centre: textured cards with one thin braid on each side, see her.py
    tc, tn = HL.ROBE; tc = tc + tn * (.0065 + .0085 * smooth(-.25, -.6, tn[:, 1]) * smooth(.135, .10, abs(tc[:, 0])) * smooth(ZS + .02, ZS + .05, tc[:, 2]))[:, None]; m = tc[:, 2] > waist - .05; GR, BR = HL.style(DV, DF, tc[m], tn[m], MK, headC, notear, rng)
else:
    # neck piping and silver buttons
    def copyw(o):
        t = HR.cKDTree(coords(top.data)); near_ = t.query(coords(o.data))[1]
        for i, k in enumerate(near_):
            for g in top.data.vertices[k].groups: nm = top.vertex_groups[g.group].name; (o.vertex_groups.get(nm) or o.vertex_groups.new(name=nm)).add([i], g.weight, "REPLACE")
    nl_ = ME_.neck_loop(top, B0["clavicle.L"][2], V, [p.vertices[:] for p in me.polygons if bodyg[list(p.vertices)].all()]); rigid("piping", [tube(nl_, .0021, 6, True)], rt("trim", base=(.33, .205, .125), rough=.85), "spine01", copyw)
    tb = bvt(top); bt = []
    for z_ in (ZN - .004, ZN - .052, ZN - .100, waist + ME_.ZB + .012): h_ = tb.ray_cast(Vector((.0, -.6, z_)), Vector((0, 1, 0)))[0]; bt.append(ME_.ball([.0, h_.y - .0035, z_], [.0048, .0046, .0048], 12))
    rigid("buttons", bt, rt("silver", base=(.78, .76, .72), rough=.28), "spine01", copyw); nt_ = bpy.data.materials["rt_silver"].node_tree; next(q for q in nt_.nodes if q.type == "BSDF_PRINCIPLED").inputs["Metallic"].default_value = 1.
    # full, dark brown, swept back to the nape, see him.py
    for o in ME_.grow_hair(DV, DF, earT, ez, TMP): EX.append(o); o.parent = rig; m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig; ME_.hang(o, ez)
log("hair grown")
hm, lm = rt("hair", rough=.6, vcol=True), rt("longhair", rough=.45, vcol=True); chains = None
if HER:
    def ribbon(name, p, width, col, var, info):
        m, k = p.shape[:2]; t = HR.unit(np.gradient(p, axis=1)); outw = HR.unit(p - headC); long_ = info == "CHAINS"
        sd = HR.unit(np.cross(t, outw + rng.normal(0, .22 if long_ else .5, (m, 1, 3)))); pr = np.linspace(1, .25, k) if not long_ else np.minimum(1, np.linspace(.45, 2.4, k)) * np.minimum(1, np.linspace(5, .25, k)); w = (width * pr * .5)[None, :, None] * (rng.uniform(.5, 1.3, (m, 1, 1)) if long_ else 1)
        vs = np.stack([p - sd * w, p + sd * w], 2).reshape(-1, 3); i = np.arange(m * k * 2).reshape(m, k, 2); fs = np.stack([i[:, :-1, 0], i[:, :-1, 1], i[:, 1:, 1], i[:, 1:, 0]], -1).reshape(-1, 4); o = mesh_obj(name, vs, fs.tolist()); nn = np.cross(sd, t); nn *= np.sign((nn * outw).sum(-1, keepdims=True)); N_ = HR.unit(outw * .75 + .45 * nn)
        o.data.normals_split_custom_set_from_vertices(np.repeat(N_, 2, 1).reshape(-1, 3).tolist()); g = np.exp(rng.normal(0, var, (m, 1, 1))) * np.linspace(.6, 1.15, k)[None, :, None] * np.array(col)
        if name == "hair": g = np.where(rng.random((m, 1, 1)) < .05, g * 0 + np.array([.16, .14, .12]), g)
        ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[np.repeat(g, 2, 1).reshape(-1, 3), np.ones(m * k * 2)].astype(np.float32).ravel()); o.data.materials.append(lm if long_ else hm); o.parent = rig; md = o.modifiers.new("Armature", "ARMATURE"); md.object = rig; EX.append(o)
        if not long_: o.vertex_groups.new(name=info or "head").add(list(range(len(vs))), 1, "REPLACE"); return
    def write(o, W):
        for g_, l in W.items():
            vg = o.vertex_groups.get(g_) or o.vertex_groups.new(name=g_)
            for v_, x in l: vg.add(v_, x, "REPLACE")
    def chains_for(o, p, i, more=()):
        # chains of bones carry the loose length: weights run along the strand and blend between neighbours
        m, k = p.shape[:2]; NC, NB, SG = 13, 6, .072; zb = ez - .035; below = p[..., 2] < zb; i0 = np.where(below.any(1), below.argmax(1), k - 1); seg = np.linalg.norm(np.diff(p, axis=1), axis=2); arc = np.c_[np.zeros(m), np.cumsum(seg, 1)]; u = arc - arc[np.arange(m), i0][:, None]
        q0 = p[np.arange(m), np.minimum(i0 + (int(9 * k / 33) if HER else 9), k - 1)]; a = np.arctan2(q0[:, 0], q0[:, 1] - headC[1]); lim = np.quantile(abs(a[below.any(1)]), .97); ok = below.sum(1) > 8; ca_ = np.quantile(a[ok], np.linspace(.02, .98, NC)); ca_ += np.arange(NC) * 1e-6; nodes = np.zeros((NC, NB + 1, 3)); jq = np.interp(a, ca_, np.arange(NC))
        if HER:      # what lies on the chest and what lies on the back hang on chains of their own: a mean of both would run through the shoulder
            ft = p[:, int(.8 * k), 1] < headC[1] + .012; FR = 3; cl = np.where(ft, np.where(a < 0, 0, 2), 1); rg_ = ((0, FR), (FR, NC - FR), (NC - FR, NC)); print('## hair on the chest right, back, chest left', np.bincount(cl[ok], minlength=3))
            for c_, (x0, x1) in enumerate(rg_): s_ = cl == c_; ca_[x0:x1] = np.quantile(a[s_ & ok & (u[:, -1] > 4.2 * SG)], np.linspace(.06, .94, x1 - x0)) + np.arange(x1 - x0) * 1e-6; jq[s_] = np.interp(a[s_], ca_[x0:x1], np.arange(x0, x1))
        for j in range(NC):
            w = np.exp(-((jq - j) / .6) ** 2) * ok * ((u[:, -1] > 4.2 * SG) if HER else 1) * (cl == [0, 1, 2][(j >= 3) + (j >= NC - 3)] if HER else 1); w = w / w.max() if HER else w
            for b in range(NB + 1): ps = np.array([p[s, min(np.searchsorted(u[s], b * SG), k - 1)] for s in np.nonzero(w > .2)[0]]); ww = w[w > .2]; nodes[j, b] = (ps * ww[:, None]).sum(0) / ww.sum()
        for x in bpy.context.selected_objects: x.select_set(False)
        rig.select_set(True); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT"); eb = rig.data.edit_bones
        for j in range(NC):
            par = eb["head"]
            for b in range(NB):
                e = eb.new(f"hair{j}_{b}"); e.head, e.tail = nodes[j, b], nodes[j, b + 1]
                if (e.tail - e.head).length < .02: e.tail = e.head + Vector((0, 0, -.05))
                e.parent = par; par = e
        bpy.ops.object.mode_set(mode="OBJECT"); W = {}
        for n_, (p, i) in enumerate(((p, i), *more)): hang(W, p, i, zb, SG, NC, NB, ca_, HER and n_ > 0, jq if HER and n_ == 0 else None)      # a braid hangs on one chain, the outermost, as a whole
        write(o, W)
    def hang(W, p, i, zb, SG, NC, NB, ca_, whole=False, own=None):   # the shares of the chains for strands p with vertices i[s][q]
        m, k = p.shape[:2]; below = p[..., 2] < zb; i0 = np.where(below.any(1), below.argmax(1), k - 1); arc = np.c_[np.zeros(m), np.cumsum(np.linalg.norm(np.diff(p, axis=1), axis=2), 1)]; u = arc - arc[np.arange(m), i0][:, None]; q0 = p[np.arange(m), np.minimum(i0 + int(9 * k / 24), k - 1)]; a = np.arctan2(q0[:, 0], q0[:, 1] - headC[1]); jf = np.interp(a, ca_, np.arange(NC)); jf = np.where(jf < NC / 2, 0., NC - 1.) if whole else jf if own is None else own; j0 = np.floor(jf).astype(int).clip(0, NC - 2); fj = jf - j0
        for s in range(m):
            for q in range(k):
                v_ = [int(x) for x in i[s][q]]; uu = u[s, q] / SG
                if uu <= -.4: W.setdefault("head", []).append((v_, 1.)); continue
                hw = 1 - smooth(-.4, .4, uu); bf = np.clip(uu - .5, 0, NB - 1); b0 = int(bf); fb = bf - b0
                if hw > .02: W.setdefault("head", []).append((v_, float(hw)))
                for dj, wj in ((0, 1 - fj[s]), (1, fj[s])):
                    for db, wb in ((0, 1 - fb), (1, fb)):
                        x = (1 - hw) * wj * wb
                        if x > .03 and b0 + db < NB: W.setdefault(f"hair{j0[s] + dj}_{b0 + db}", []).append((v_, float(x)))
else:
    def ribbon(name, p, width, col, var, info):
        m, k = p.shape[:2]; t = HR.unit(np.gradient(p, axis=1)); outw = HR.unit(p - headC); long_ = info == "CHAINS"
        if long_: outw = HR.unit(np.where(p[..., 2:] < ez - .05, HR.unit((p - headC) * [1, 1, 0]), outw))
        sd = HR.unit(np.cross(t, outw + rng.normal(0, .22 if long_ else .5, (m, 1, 3)))); pr = np.linspace(1, .25, k) if not long_ else np.minimum(1, np.linspace(.45, 2.4, k)) * np.minimum(1, np.linspace(5, .25, k)); w = (np.broadcast_to(width, m)[:, None] * pr * .5)[..., None] * (rng.uniform(.5, 1.3, (m, 1, 1)) if long_ else 1)
        vs = np.stack([p - sd * w, p + sd * w], 2).reshape(-1, 3); i = np.arange(m * k * 2).reshape(m, k, 2); fs = np.stack([i[:, :-1, 0], i[:, :-1, 1], i[:, 1:, 1], i[:, 1:, 0]], -1).reshape(-1, 4); o = mesh_obj(name, vs, fs.tolist()); nn = np.cross(sd, t); nn *= np.sign((nn * outw).sum(-1, keepdims=True)); N_ = HR.unit(outw * .75 + .45 * nn)
        o.data.normals_split_custom_set_from_vertices(np.repeat(N_, 2, 1).reshape(-1, 3).tolist()); g = np.exp(rng.normal(0, var, (m, 1, 1))) * np.linspace(.6, 1.15, k)[None, :, None] * np.array(col)
        if name == "hair": g = np.where(rng.random((m, 1, 1)) < .05, g * 0 + np.array([.16, .14, .12]), g)
        ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[np.repeat(g, 2, 1).reshape(-1, 3), np.ones(m * k * 2)].astype(np.float32).ravel()); o.data.materials.append(lm if long_ else hm); o.parent = rig; md = o.modifiers.new("Armature", "ARMATURE"); md.object = rig; EX.append(o)
        if not long_: o.vertex_groups.new(name=info or "head").add(list(range(len(vs))), 1, "REPLACE"); return
        # chains of bones carry the loose length: weights run along the strand and blend between neighbours
        NC, NB, SG = 13, 6, .072; zb = ez - .035; below = p[..., 2] < zb; i0 = np.where(below.any(1), below.argmax(1), k - 1); seg = np.linalg.norm(np.diff(p, axis=1), axis=2); arc = np.c_[np.zeros(m), np.cumsum(seg, 1)]; u = arc - arc[np.arange(m), i0][:, None]
        q0 = p[np.arange(m), np.minimum(i0 + 3, k - 1)]; a = np.arctan2(q0[:, 0], q0[:, 1] - headC[1]); lim = np.quantile(abs(a[below.any(1)]), .97); ca_ = np.linspace(-lim, lim, NC); nodes = np.zeros((NC, NB + 1, 3)); ok = below.sum(1) > 8
        for j in range(NC):
            w = np.exp(-((a - ca_[j]) / (lim / NC * 1.1)) ** 2) * ok
            for b in range(NB + 1): ps = np.array([p[s, min(np.searchsorted(u[s], b * SG), k - 1)] for s in np.nonzero(w > .2)[0]]); ww = w[w > .2]; nodes[j, b] = (ps * ww[:, None]).sum(0) / ww.sum()
        for x in bpy.context.selected_objects: x.select_set(False)
        rig.select_set(True); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT"); eb = rig.data.edit_bones
        for j in range(NC):
            par = eb["head"]
            for b in range(NB):
                e = eb.new(f"hair{j}_{b}"); e.head, e.tail = nodes[j, b], nodes[j, b + 1]
                if (e.tail - e.head).length < .02: e.tail = e.head + Vector((0, 0, -.05))
                e.parent = par; par = e
        bpy.ops.object.mode_set(mode="OBJECT"); jf = np.interp(a, ca_, np.arange(NC)); j0 = np.floor(jf).astype(int).clip(0, NC - 2); fj = jf - j0; W = {}
        for s in range(m):
            for q in range(k):
                v_ = [int(i[s, q, 0]), int(i[s, q, 1])]; uu = u[s, q] / SG
                if uu <= -.4: W.setdefault("head", []).append((v_, 1.)); continue
                hw = 1 - smooth(-.4, .4, uu); bf = np.clip(uu - .5, 0, NB - 1); b0 = int(bf); fb = bf - b0
                if hw > .02: W.setdefault("head", []).append((v_, float(hw)))
                for dj, wj in ((0, 1 - fj[s]), (1, fj[s])):
                    for db, wb in ((0, 1 - fb), (1, fb)):
                        x = (1 - hw) * wj * wb
                        if x > .03 and b0 + db < NB: W.setdefault(f"hair{j0[s] + dj}_{b0 + db}", []).append((v_, float(x)))
        for g_, l in W.items():
            vg = o.vertex_groups.new(name=g_)
            for v_, x in l: vg.add(v_, x, "REPLACE")
for st in STR: ribbon(*st)
if HER:
    [HL.lash_weights(o, body, V.astype(float)) for o in EX if o.name.startswith('lash')]
    HL.strand_atlas(TMP / "strands.png"); hv, hf, huv, hn, hb, info = HL.cards(GR, headC, ez, rng); pl = []
    for b_ in BR.values():   # the thin braids are solid, in the same mesh and material
        v_, f_, u_, c_, n_, s_ = b_.mesh(); pl.append((b_, len(hv), s_)); hf = np.r_[hf, f_ + len(hv)]; hv, huv, hn, hb = np.r_[hv, v_], np.r_[huv, u_], np.r_[hn, n_], np.r_[hb, c_]
    o = mesh_obj("long", hv, hf.tolist(), huv); o.data.normals_split_custom_set_from_vertices(hn.tolist())
    ca = o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[np.repeat(hb[:, None].clip(0, 1), 3, 1), np.ones(len(hb))].astype(np.float32).ravel())
    q = bpy.data.materials.get("rt_longhair")
    if q: q.name = "spare_long"      # the name belongs to the material below
    n = NT("rt_longhair"); im = n.img(TMP / "strands.png"); al = n.math("GREATER_THAN", im.outputs["Alpha"], .4); o.data.materials.append(n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n.mix(1.0, im, n("ShaderNodeVertexColor", layer_name="Col").outputs[0], "MULTIPLY"), "Alpha": al, "Roughness": .95})))
    o.parent = rig; md = o.modifiers.new("Armature", "ARMATURE"); md.object = rig; EX.append(o); log("cards", len(hf))
    for name, S, i_ in info:
        if name in ("roots", "edge", "baby", "into", "bangs", "fringe", "lock", "tress"): (o.vertex_groups.get("head") or o.vertex_groups.new(name="head")).add(i_.ravel().tolist(), 1, "REPLACE")
    lg = [(S, i_) for name, S, i_ in info if name == "long"]; bw = []
    for b_, v0, s_ in pl: j_ = abs(s_[:, None] - (b_.a - 0.)[None]).argmin(1); bw.append((b_.S[None], [[(v0 + np.nonzero(j_ == q)[0]).tolist() for q in range(len(b_.a))]]))
    chains_for(o, *lg[0], bw); CH = (rig.data.bones, lg[0])
    for name, S, i_ in info:
        if name == "loose": HL.follow(o, S, i_, *lg[0])
        if name == "wisp": b_, v0, s_ = min(pl, key=lambda q: abs(q[0].S[:, None] - S[:, 0].mean(0)).sum(-1).min()); HL.follow(o, S, i_, b_.at(s_)[None], np.stack([v0 + np.arange(len(s_))] * 2, 1)[None])
log("ribbons")

# ---------------------------------------------------------------- body: drop helpers and everything the clothes cover
if HER: bvs = [bvt(o) for o in (top, legs, shoes, CAMI)]; Nb = nrm(body); hid = np.zeros(nV, bool)
else: bvs = [bvt(o) for o in (top, legs, shoes, SOCKS)]; Nb = nrm(body); hid = np.zeros(nV, bool)
for i in np.nonzero(bodyg & (V[:, 2] < mouthC[2] - .09))[0]:
    p, n = Vector(V[i]), Vector(Nb[i]); hid[i] = any(b.ray_cast(p - n * .012, n, .14)[0] is not None for b in bvs)
if not HER: hid |= bodyg & (V[:, 2] > crop + .06) & (V[:, 2] < waist + .02) & (abs(V[:, 0]) < .30) & (armt(V)[0] < -.5)      # under shorts and shirt
e = np.array([q.vertices[:] for q in me.edges]); vis = ~hid
for _ in range(2): v2 = vis.copy(); np.logical_or.at(v2, e[:, 0], vis[e[:, 1]]); np.logical_or.at(v2, e[:, 1], vis[e[:, 0]]); vis = v2
if HER: vis &= ~((V[:, 2] < ZS - .02) & (V[:, 2] > crop + .10) & (abs(V[:, 0]) < .26)); vis &= ~HL.in_shoe(V, coords(shoes.data)); EX.append(CAMI); CAMI.data.materials.clear(); CAMI.data.materials.append(rt('cami', base=(.64, .60, .53), rough=.9))
else: ME_.BODY.update(faces=[p.vertices[:] for p in me.polygons if bodyg[list(p.vertices)].all()], skin=bodyg & (lips < .5), lips=bodyg & (lips > .5)); SHAPES = ME_.lid_shapes(V.astype(float), ME_.BODY["faces"], eyeC, R); LIDW = ME_.LIDW(nV); set_attr(me, "lidskin", LIDW); [set_attr(me, k, v, "FLOAT_VECTOR") for k, v in SHAPES.items()]
drop(body, ~(bodyg & vis))
if HER:
    SH.layout(body, HL, B0, Bt, mouthC, noseT, MK, log)      # hands get their own texture, see skin_her.py
else:
    fine_ = {}
    for k in SHAPES:
        b2 = body.copy(); b2.data = body.data.copy(); sc.collection.objects.link(b2); d_ = np.empty(len(b2.data.vertices) * 3, np.float32); b2.data.attributes[k].data.foreach_get("vector", d_); setco(b2, coords(b2.data) + d_.reshape(-1, 3)); freeze(b2, 1); fine_[k] = coords(b2.data).copy(); bpy.data.objects.remove(b2)
    b2 = body.copy(); b2.data = body.data.copy(); sc.collection.objects.link(b2); freeze(b2, 1); fine_["smile"] = fine_["smile"] + ME_.smile_fine(coords(b2.data).astype(float), fine_["smile"].astype(float)); bpy.data.objects.remove(b2)
freeze(body, 1); freeze(A["teeth"], 0)
if HER:
    c = coords(A["teeth"].data); c[:, 1] += .0055; c[:, 0] *= .86; A["teeth"].data.vertices.foreach_set("co", c.astype(np.float32).ravel()); q = islands(A["teeth"].data); hi = np.array([(q == k).sum() < 200 and c[q == k][:, 2].mean() > MK.p["stom"][2] + .008 for k in range(len(q))]); drop(A["teeth"], hi); tv, tf, tcol = HL.upper_teeth(MK); rigid("bite", [(tv, tf)], rt("bite", vcol=True, rough=.16), "head"); ca = EX[-1].data.color_attributes.new("Col", "BYTE_COLOR", "POINT"); ca.data.foreach_set("color", np.c_[tcol, np.ones(len(tcol))].astype(np.float32).ravel())
else:
    # his own teeth instead of the fitted ones
    bpy.data.objects.remove(A["teeth"]); tv_, tf_, tc_ = ME_.teeth_build(); o = A["teeth"] = mesh_obj("teeth", tv_, tf_); o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[tc_, np.ones(len(tc_))].astype(np.float32).ravel()); o.data.shade_smooth(); o.parent = rig; m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig; o.vertex_groups.new(name="head").add(list(range(len(tv_))), 1, "REPLACE")
    [set_attr(body.data, k, v - coords(body.data), "FLOAT_VECTOR") for k, v in fine_.items()]      # smile and closed eyes, carried along until the export
    c = coords(body.data).astype(float); ar = np.zeros(len(c)); [np.add.at(ar, list(p.vertices), p.area * 1e6 / len(p.vertices)) for p in body.data.polygons]; e_ = ME_.F5.rest9(c * 1000, fine_['smile'].astype(float) * 1000) / 1000; set_attr(body.data, 'smile', fine_['smile'] - c - e_, 'FLOAT_VECTOR'); setco(body, c + e_ + ME_.F5.nose9(c * 1000, nrm(body).astype(float), ar) / 1000)      # the nose, rounded on the finished mesh; the resting face a little on the way to his smile, which itself stays as it was
log("body verts", len(body.data.vertices))
if HER:
    rings()
else:
    c = coords(body.data).astype(float); lv = np.array([d.value for d in body.data.attributes["liptint"].data]); ME_.NOSE.update(tree=BVHTree.FromPolygons((c * 1000).tolist(), [p.vertices[:] for p in body.data.polygons]), N=nrm(body)); PT = ME_.paint(c, ez, noseT, mouthC, lv, (earT.query(c)[0] < .004) * 1., R, eyeC); PT["hairshade"] = ME_.scalp_masks(c, earT)[1]; set_attr(body.data, 'rest_co', c, 'FLOAT_VECTOR')
    for k, v in PT.items(): set_attr(body.data, k, np.clip(v, 0, 1))
    o = ME_.cap_mesh(body); EX.append(o); o.parent = rig; m = o.modifiers.new('Armature', 'ARMATURE'); m.object = rig; o.vertex_groups.new(name='head').add(list(range(len(o.data.vertices))), 1, 'REPLACE')
    n_ = len(c); drop(body, (ME_.hairline(c)[0] > np.where(abs(ME_.hairline(c)[1]) < 66, 28, 16)) & (earT.query(c)[0] > .012)); log('scalp under the cap removed', n_, len(body.data.vertices)); uv0 = ME_.repack_uv(body, ez, B0["wrist.L"]); hand_, HD_ = SH_.prepare(body, uv0, B0, Bt, group("ears")) if "STAGE" not in os.environ else (None, None)
if HER: c = coords(body.data); set_attr(body.data, "camisole", smooth(.004, -.004, c[:, 2] - (B0["clavicle.L"][2] - .085)) * (abs(c[:, 0]) < .16) * (c[:, 2] > waist))

# ---------------------------------------------------------------- materials, baked to textures
def weave(n, co, uv_scale=1500., s=.5): u = n("ShaderNodeSeparateXYZ", {0: co}).outputs; k = 2 * math.pi * uv_scale; return n.math("ADD", n.math("SINE", n.math("MULTIPLY", n.math("ADD", u[0], u[1]), k)), n.math("SINE", n.math("MULTIPLY", u[2], k)))
if HER:
    def fabric(kind):
        n = NT("src_" + kind); co = n.attr("rest_co", "Vector"); big = n.noise(co, 7, 6, .6); slub = n.math("ADD", n.noise(n.scale(co, (30, 30, 500)), 1, 3), n.noise(n.scale(co, (450, 450, 25)), 1, 3)); ed = n.ramp(n.attr("edge"), .30, .55)
        fold = n.noise(n.scale(co, (26, 26, 7)), 1, 4, .55); s = n("ShaderNodeSeparateXYZ", {0: co}).outputs
        if kind == "robe" or kind == "wide":
            c = n.mix(n.ramp(big, .3, .7), (.47, .285, .265), (.60, .395, .365)); c = n.mix(n.ramp(slub, .8, 1.25, 0, .35), c, (.68, .49, .455)); bump = n.bump(slub, .0006, .6, n.bump(fold, .016, .55)); seam = ed
            if kind == "robe":   # crossing front edge and collar band
                d = n.math("SUBTRACT", s[0], n.math("ADD", -.052, n.math("MULTIPLY", n.math("SUBTRACT", s[2], ZS - .02), .30))); fr = n.math("MULTIPLY", n.math("LESS_THAN", s[1], float(cen[1])), n.math("MULTIPLY", n.math("GREATER_THAN", s[2], waist - .30), n.math("LESS_THAN", s[2], ZS - .01))); ln = n.math("ADD", n.ramp(n.math("ABSOLUTE", d), .004, .0012), n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", d, .042)), .0025, .0008), .5)); seam = n.math("MAXIMUM", seam, n.math("MULTIPLY", ln, fr))
            c = n.mix(n.math("MULTIPLY", seam, .55), c, (.33, .20, .19)); bump = n.bump(n.math("MULTIPLY", seam, -1.), .003, .6, bump); r = .95
        elif kind == "tunic":
            c = n.mix(n.ramp(big, .3, .7), (.255, .007, .012), (.36, .013, .018)); c = n.mix(n.ramp(slub, .8, 1.25, 0, .22), c, (.44, .035, .035)); sl = n.attr("sleeve"); pu, pv, a_ = n.attr("pu"), n.attr("pv"), n.attr("armt")
            zb = waist + .115; torso = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", s[2], zb)), .0465, .0445), n.math("LESS_THAN", a_, .05)); slv = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", a_, .24)), .150, .143), n.math("GREATER_THAN", a_, .05)); bd = n.math("MAXIMUM", torso, slv)
            cell = lambda v, o_=0.: n.math("SUBTRACT", n.math("FRACT", n.math("ADD", n.math("DIVIDE", v, .030), o_)), .5); row = n.math("MULTIPLY", n.math("FLOOR", n.math("DIVIDE", pv, .030)), .5); X_, Z_ = n.math("ABSOLUTE", cell(pu, row)), n.math("ABSOLUTE", cell(pv))
            lt_ = lambda v, h: n.math("LESS_THAN", v, h); cross = n.math("MAXIMUM", n.math("MULTIPLY", lt_(X_, .085), lt_(Z_, .34)), n.math("MULTIPLY", lt_(Z_, .085), lt_(X_, .34))); knit = n.math("SINE", n.math("MULTIPLY", n.math("ADD", pu, n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", pv, 700.))), .002)), 1300.))
            zig = lt_(n.math("ABSOLUTE", n.math("SUBTRACT", n.math("ADD", X_, Z_), .42)), .075); b_ = n.mix(n.ramp(knit, -1, 1), (.36, .235, .125), (.52, .36, .21)); b_ = n.mix(zig, b_, (.80, .74, .64)); b_ = n.mix(cross, b_, (.50, .022, .17)); c = n.mix(bd, c, b_)
            em_ = n.math("MAXIMUM", n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", n.math("ABSOLUTE", n.math("SUBTRACT", s[2], zb)), .049)), .0045, .0030), n.math("LESS_THAN", a_, .05)), n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", n.math("ABSOLUTE", n.math("SUBTRACT", a_, .24)), .158)), .014, .010), n.math("GREATER_THAN", a_, .05))); c = n.mix(em_, c, (.045, .028, .020))
            pl = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", n.math("ABSOLUTE", s[0]), .007)), .0028, .0016), n.math("MULTIPLY", n.math("LESS_THAN", s[1], float(cen[1])), n.math("GREATER_THAN", s[2], waist + .05))); slit = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", s[0]), .0022, .0010), n.math("MULTIPLY", n.math("LESS_THAN", s[1], float(cen[1])), n.math("GREATER_THAN", s[2], waist + .05)))
            pip = n.math("MAXIMUM", pl, ed); c = n.mix(pip, c, (.27, .165, .10)); c = n.mix(slit, c, (.09, .01, .012)); bump = n.bump(n.math("MULTIPLY", n.math("ADD", knit, 1.), bd), .0012, .6, n.bump(slub, .0005, .5, n.bump(fold, .017, .6))); bump = n.bump(pip, .0018, .7, bump); r = .92
        elif kind == "crop":   # green slubby denim, dark frayed hem
            tw = n.math("SINE", n.math("MULTIPLY", n.math("ADD", n.math("ADD", s[0], s[1]), s[2]), 3400.)); c = n.mix(n.ramp(big, .3, .72), (.105, .135, .060), (.215, .255, .125)); c = n.mix(n.ramp(tw, -1, 1, 0, .35), c, (.30, .34, .19)); c = n.mix(n.ramp(n.math("SUBTRACT", s[2], crop), .016, .008), c, (.022, .035, .075))
            sm_ = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", s[1], float(B0["lowerleg01.L"][1]))), .0035, .0015), n.math("GREATER_THAN", n.math("ABSOLUTE", s[0]), .10)); c = n.mix(n.math("MULTIPLY", sm_, .7), c, (.05, .065, .03)); bump = n.bump(tw, .0004, .5, n.bump(fold, .020, .6)); r = .93
        elif kind == "shoes":
            lth, sl_, line_ = ((.42, .27, .155), (.52, .35, .215)), (.250, .160, .098), (.135, .082, .050); h_, al, ac = n.attr("soleh"), n.attr("along"), n.attr("across"); g = n.noise(co, 60, 5); fine_ = n.noise(co, 900, 3); M_ = n.math; abs_ = lambda q: M_("ABSOLUTE", q); X2 = M_("MULTIPLY", M_("MULTIPLY", ac, ac), 34.); near_ = lambda q, w: n.ramp(abs_(q), w, w * .35)
            c = n.mix(n.ramp(g, .3, .7), *lth); d = M_("MULTIPLY", n.ramp(h_, .070, 0), n.ramp(n.noise(co, 40, 6, .7), .35, .7, .1, 1)); c = n.mix(M_("MULTIPLY", d, .28), c, (.50, .34, .20)); up_ = n.ramp(h_, .0135, .0165)
            welt = M_("MULTIPLY", near_(M_("SUBTRACT", h_, .0135), .0016), 1.); seam = M_("MULTIPLY", near_(M_("SUBTRACT", M_("ADD", al, X2), .845), .0065), up_); st_ = M_("MULTIPLY", M_("MULTIPLY", near_(M_("SUBTRACT", M_("ADD", al, X2), .822), .0045), up_), n.ramp(M_("SINE", M_("MULTIPLY", ac, 1900.)), -.2, .4))      # the toe cap: a seam and its stitches
            wob = M_("MULTIPLY", M_("SUBTRACT", n.noise(co, 45, 3), .5), .030); cr1 = near_(M_("ADD", M_("SUBTRACT", M_("SUBTRACT", al, M_("MULTIPLY", X2, .45)), .735), wob), .0085); cr2 = M_("MULTIPLY", near_(M_("ADD", M_("SUBTRACT", M_("SUBTRACT", al, M_("MULTIPLY", X2, .30)), .700), wob), .0065), .6); crease = M_("MULTIPLY", M_("MULTIPLY", M_("ADD", cr1, cr2), n.ramp(h_, .020, .034)), n.ramp(n.noise(co, 30, 2), .30, .55, .45, 1))      # where the toes bend
            c = n.mix(M_("MULTIPLY", crease, .42), c, line_); c = n.mix(M_("MULTIPLY", seam, .75), c, line_); c = n.mix(M_("MULTIPLY", st_, .55), c, (.62, .50, .36)); c = n.mix(n.ramp(h_, .0150, .0130), c, sl_); c = n.mix(M_("MULTIPLY", welt, .85), c, line_)
            bump = n.bump(fine_, .0003, .35); bump = n.bump(M_("MULTIPLY", M_("ADD", crease, M_("ADD", seam, welt)), -1.), .0016, .8, bump); bump = n.bump(st_, .0005, .7, bump); r = .7
        if kind != "shoes": d = n.math("MULTIPLY", n.ramp(s[2], .60, .25, 0, .6), n.ramp(n.noise(co, 14, 6, .7), .4, .75)); c = n.mix(n.math("MULTIPLY", d, .4), c, (.55, .40, .27))
        return n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": r, "Normal": bump}))
else:
    def fabric(kind):
        n = NT("src_" + kind); co = n.attr("rest_co", "Vector"); big = n.noise(co, 7, 6, .6); slub = n.math("ADD", n.noise(n.scale(co, (30, 30, 500)), 1, 3), n.noise(n.scale(co, (450, 450, 25)), 1, 3)); ed = n.ramp(n.attr("edge"), .30, .55)
        fold = n.noise(n.scale(co, (26, 26, 7)), 1, 4, .55); s = n("ShaderNodeSeparateXYZ", {0: co}).outputs
        if kind == "robe" or kind == "wide":
            c = n.mix(n.ramp(big, .3, .7), (.47, .285, .265), (.60, .395, .365)); c = n.mix(n.ramp(slub, .8, 1.25, 0, .35), c, (.68, .49, .455)); bump = n.bump(slub, .0006, .6, n.bump(fold, .016, .55)); seam = ed
            if kind == "robe":   # crossing front edge and collar band
                d = n.math("SUBTRACT", s[0], n.math("ADD", -.045, n.math("MULTIPLY", n.math("SUBTRACT", s[2], waist), .32))); fr = n.math("MULTIPLY", n.math("LESS_THAN", s[1], float(cen[1])), n.math("GREATER_THAN", s[2], waist - .30)); ln = n.math("ADD", n.ramp(n.math("ABSOLUTE", d), .004, .0012), n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", d, .042)), .0025, .0008), .5)); seam = n.math("MAXIMUM", seam, n.math("MULTIPLY", ln, fr))
            c = n.mix(n.math("MULTIPLY", seam, .55), c, (.33, .20, .19)); bump = n.bump(n.math("MULTIPLY", seam, -1.), .003, .6, bump); r = .95
        elif kind == "tunic": c, bump, r = ME_.tunic(n, co, big, slub, ed, fold, waist, cen, ZN)
        elif kind == "crop":   # green slubby denim, dark frayed hem
            tw = n.math("SUBTRACT", n.math("MULTIPLY", slub, 2.), 2.); c = n.mix(n.ramp(big, .3, .72), (.105, .135, .060), (.215, .255, .125)); c = n.mix(n.ramp(tw, -1, 1, 0, .35), c, (.30, .34, .19)); c = n.mix(n.ramp(n.math("SUBTRACT", s[2], crop), .016, .008), c, (.022, .035, .075))
            sm_ = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", s[1], float(B0["lowerleg01.L"][1]))), .0035, .0015), n.math("GREATER_THAN", n.math("ABSOLUTE", s[0]), .10)); c = n.mix(n.math("MULTIPLY", sm_, .7), c, (.05, .065, .03)); bump = n.bump(tw, .0004, .5, n.bump(fold, .020, .6)); r = .93
        elif kind == "shoes":
            lth, sl_, line_ = ((.060, .036, .024), (.12, .075, .050)), (.036, .028, .024), (.018, .012, .009); h_, al, ac = n.attr("soleh"), n.attr("along"), n.attr("across"); g = n.noise(co, 60, 5); fine_ = n.noise(co, 900, 3); M_ = n.math; abs_ = lambda q: M_("ABSOLUTE", q); X2 = M_("MULTIPLY", M_("MULTIPLY", ac, ac), 34.); near_ = lambda q, w: n.ramp(abs_(q), w, w * .35)
            c = n.mix(n.ramp(g, .3, .7), *lth); d = M_("MULTIPLY", n.ramp(h_, .070, 0), n.ramp(n.noise(co, 40, 6, .7), .35, .7, .1, 1)); c = n.mix(M_("MULTIPLY", d, .28), c, (.50, .34, .20)); up_ = n.ramp(h_, .0135, .0165)
            welt = M_("MULTIPLY", near_(M_("SUBTRACT", h_, .0135), .0016), 1.); seam = M_("MULTIPLY", near_(M_("SUBTRACT", M_("ADD", al, X2), .845), .0065), up_); st_ = M_("MULTIPLY", M_("MULTIPLY", near_(M_("SUBTRACT", M_("ADD", al, X2), .822), .0045), up_), n.ramp(M_("SINE", M_("MULTIPLY", ac, 1900.)), -.2, .4))      # the toe cap: a seam and its stitches
            wob = M_("MULTIPLY", M_("SUBTRACT", n.noise(co, 45, 3), .5), .030); cr1 = near_(M_("ADD", M_("SUBTRACT", M_("SUBTRACT", al, M_("MULTIPLY", X2, .45)), .735), wob), .0085); cr2 = M_("MULTIPLY", near_(M_("ADD", M_("SUBTRACT", M_("SUBTRACT", al, M_("MULTIPLY", X2, .30)), .700), wob), .0065), .6); crease = M_("MULTIPLY", M_("MULTIPLY", M_("ADD", cr1, cr2), n.ramp(h_, .020, .034)), n.ramp(n.noise(co, 30, 2), .30, .55, .45, 1))      # where the toes bend
            c = n.mix(M_("MULTIPLY", crease, .42), c, line_); c = n.mix(M_("MULTIPLY", seam, .75), c, line_); c = n.mix(M_("MULTIPLY", st_, .55), c, (.62, .50, .36)); c = n.mix(n.ramp(h_, .0150, .0130), c, sl_); c = n.mix(M_("MULTIPLY", welt, .85), c, line_)
            bump = n.bump(fine_, .0003, .35); bump = n.bump(M_("MULTIPLY", M_("ADD", crease, M_("ADD", seam, welt)), -1.), .0016, .8, bump); bump = n.bump(st_, .0005, .7, bump); r = .7
        if kind != "shoes": d = n.math("MULTIPLY", n.ramp(s[2], .60, .25, 0, .6), n.ramp(n.noise(co, 14, 6, .7), .4, .75)); c = n.mix(n.math("MULTIPLY", d, .4), c, (.55, .40, .27))
        return n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": r, "Normal": bump}))
SK = MH / "skins/textures"; tx = SK / ("young_lightskinned_female_diffuse.png" if HER else "young_lightskinned_male_diffuse.png")
for cnd in (["middleage_asian_female", "young_asian_female"] if HER else ["middleage_caucasian_male", "middleage_lightskinned_male", "young_caucasian_male"]):
    h = sorted(SK.glob(f"{cnd}*diffuse*.png")) + sorted((MH / "skins" / cnd).glob("*diffuse*.png"))
    if h: tx = h[0]; break
if HER:
    log("skin texture", tx.name); smat = M.skin(tx, eyeC, *(.92, (1., .82, .65), (.36, .085, .070), .50, .30))
    # her skin is painted per texel (her.py) from a baked position map
    n = NT("src_pos"); smat = n.out(n("ShaderNodeEmission", {0: n.attr("rest_co", "Vector")})); set_attr(body.data, "rest_co", coords(body.data), "FLOAT_VECTOR")
    if 0:
        nt = smat.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); src = b.inputs["Base Color"].links[0].from_socket; a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "camisole"; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(a.outputs["Fac"], mx.inputs[0]); nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (.72, .66, .56, 1); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
else:
    log("skin texture", tx.name); bh_ = BVHTree.FromPolygons([tuple(q) for q in DV.tolist()], DF.tolist())
    PM = ME_.map_points(lambda o_, d_: (lambda h: None if h[0] is None else h[0][:])(bh_.ray_cast(Vector(o_.tolist()), Vector(d_.tolist()), .295))); FM = SH_.facemap(PM, ez, LID, eyeC["L"], R); log("face painted")
    # his brows, hair by hair
    v_, f_, c_, n_ = SH_.brow_hairs(PM, ez); o = mesh_obj("browhair", v_, f_); o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT").data.foreach_set("color", np.c_[c_, np.ones(len(c_))].astype(np.float32).ravel()); o.data.normals_split_custom_set_from_vertices(n_.tolist()); o.data.materials.append(bpy.data.materials["rt_hair"]); o.parent = rig; m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig; EX.append(o)
    near_ = HR.cKDTree(coords(body.data)).query(v_.reshape(-1, 8, 3)[:, 0])[1]      # each hair moves with the skin under its root
    for i, k in enumerate(near_):
        for g_ in body.data.vertices[k].groups:
            nm = body.vertex_groups[g_.group].name
            if nm in rig.data.bones and g_.weight > .01: (o.vertex_groups.get(nm) or o.vertex_groups.new(name=nm)).add(list(range(i * 8, i * 8 + 8)), g_.weight, "REPLACE")
    log("brow hairs", len(near_), sorted(g_.name for g_ in o.vertex_groups))
    if "STAGE" in os.environ: import pickle; pickle.dump(dict(ez=ez, FM=[x.astype(np.float32) for x in FM], PM=PM, B0=B0, Bt=Bt, LID=LID, eyeC=eyeC, R=R, noseT=noseT, mouthC=mouthC, uv0=uv0, waist=waist), open(TMP / "stage.pkl", "wb")); bpy.ops.wm.save_as_mainfile(filepath=str(TMP / "stage.blend"), compress=True); log("stage"); sys.exit()
    smat = ME_.skin(tx, ez, uv0, FM)
def only(o):
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
cl = join_top = top
only(top); legs.select_set(True); top.data.materials.clear(); legs.data.materials.clear(); top.data.materials.append(fabric("robe" if HER else "tunic")); legs.data.materials.append(fabric("wide" if HER else "crop"))
for o in (top, legs): o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons)); o.data.shade_smooth(); [o.data.uv_layers.remove(l) for l in list(o.data.uv_layers)]
for o in (legs, ): o.data.attributes.new("sleeve", "FLOAT", "POINT") if not o.data.attributes.get("sleeve") else 0
bpy.ops.object.join(); top.name = "suit"; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.25, island_margin=.004); bpy.ops.object.mode_set(mode="OBJECT"); log("suit", len(top.data.vertices), "uv done")
body.data.materials.clear(); body.data.materials.append(smat); shoes.data.materials.clear(); shoes.data.materials.append(fabric("shoes"))
for o in (body, shoes): o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons)); o.data.shade_smooth()
if HER: sc.render.engine = "CYCLES"; cy = sc.cycles; cy.use_denoising = False; cy.use_adaptive_sampling = False; sc.render.bake.margin = 10; cy.device = "CPU"
else: sc.render.engine = "CYCLES"; sc.render.threads_mode = "FIXED"; sc.render.threads = 2; cy = sc.cycles; cy.use_denoising = False; cy.use_adaptive_sampling = False; sc.render.bake.margin = 10; cy.device = "CPU"
for q in list(sc.objects): q.hide_render = q not in (body, top, shoes)
if HER:
    def bake(o, name, kind, res, spp):
        im = bpy.data.images.new(f"{name}_{kind}", res, res, alpha=False, float_buffer=kind == "pos"); im.colorspace_settings.name = "sRGB" if kind == "col" else "Non-Color"; undo = []
        for m in o.data.materials:
            t = m.node_tree; n = t.nodes.new("ShaderNodeTexImage"); n.image = im; t.nodes.active = n; out = next(q for q in t.nodes if q.type == "OUTPUT_MATERIAL"); old = out.inputs[0].links[0].from_socket; em = None
            if kind == "col": b = next(q for q in t.nodes if q.type == "BSDF_PRINCIPLED"); em = t.nodes.new("ShaderNodeEmission"); t.links.new(b.inputs["Base Color"].links[0].from_socket, em.inputs[0]); t.links.new(em.outputs[0], out.inputs[0])
            undo.append((t, n, em, old, out))
        only(o); cy.samples = spp; bpy.ops.object.bake(type=dict(col="EMIT", pos="EMIT", nrm="NORMAL", ao="AO")[kind])
        for t, n, em, old, out in undo:
            t.links.new(old, out.inputs[0]); t.nodes.remove(n)
            if em: t.nodes.remove(em)
        a = np.empty(res * res * 4, np.float32); im.pixels.foreach_get(a); log("baked", name, kind); return a.reshape(res, res, 4)[..., :3]
    for o, name, res in ((body, "skin", 2048), (top, "suit", 2048), (shoes, "shoes", 1024)):
        if FAST: res //= 2
        if REUSE and name != "skin" and (TMP / f"{name}_nrm.jpg").exists(): continue
        if os.environ.get("REUSE") == "all" and (TMP / f"{name}_nrm.jpg").exists(): continue
        if HER and name == "skin": SH.bake(body, (top, ), TMP); pickle.dump(dict(B0=B0, Bt=Bt, MK={k: v for k, v in MK.__dict__.items() if k != "part"}, clav=float(B0["clavicle.L"][2]), waist=float(waist), part=(lambda y: (y, np.array([float(MK.part(q)) for q in y])))(np.arange(-.25, .15, .0005))), open(TMP / "skin_marks.pkl", "wb")); log("skin arrays"); continue
        c, nn, ao = bake(o, name, "col", res, 2 if FAST else 4), bake(o, name, "nrm", res, 1 if FAST else 3), (np.ones((res // 2, res // 2, 3)) if 'NOAO' in os.environ else bake(o, name, "ao", res // 2, 8 if FAST else 20))
        c = c * np.clip(ao.repeat(2, 0).repeat(2, 1), .72 if HER and name == "suit" else .15, 1) ** (.35 if name == "skin" else .7)
        for k, v in (("col", c), ("nrm", nn)): Image.fromarray((v[::-1].clip(0, 1) * 255).round().astype(np.uint8)).save(TMP / f"{name}_{k}.jpg", quality=87)
    for o, name, r in ((body, "skin", .5), (top, "suit", .92), (shoes, "shoes", .6))[HER:]: o.data.materials.clear(); o.data.materials.append(rt(name, TMP / f"{name}_col.jpg", TMP / f"{name}_nrm.jpg", r)); o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
    body.data.materials.clear(); SH.materials(body, TMP); SH.assign(body)
    t = Image.open(next(MH.glob("teeth/teeth_base/*.png"), None) or next((MH / "teeth").rglob("*.png"))).convert("RGB").resize((512, 512)); t = Image.merge("RGB", [b_.point(lambda q, k=k: int(q * k)) for b_, k in zip(t.split(), (.26, .070, .060))]); t.save(TMP / "teeth.jpg"); te = A["teeth"]; te.data.materials.clear(); te.data.materials.append(rt("teeth", TMP / "teeth.jpg", None, .3))
else:
    def bake(o, name, kind, res, spp):
        im = bpy.data.images.new(f"{name}_{kind}", res, res, alpha=False); im.colorspace_settings.name = "sRGB" if kind == "col" else "Non-Color"; undo = []
        for m in o.data.materials:
            t = m.node_tree; n = t.nodes.new("ShaderNodeTexImage"); n.image = im; t.nodes.active = n; out = next(q for q in t.nodes if q.type == "OUTPUT_MATERIAL"); old = out.inputs[0].links[0].from_socket; em = None
            if kind == "col": b = next(q for q in t.nodes if q.type == "BSDF_PRINCIPLED"); em = t.nodes.new("ShaderNodeEmission"); t.links.new(b.inputs["Base Color"].links[0].from_socket, em.inputs[0]); t.links.new(em.outputs[0], out.inputs[0])
            undo.append((t, n, em, old, out))
        only(o); cy.samples = spp; bpy.ops.object.bake(type=dict(col="EMIT", nrm="NORMAL", ao="AO")[kind])
        for t, n, em, old, out in undo:
            t.links.new(old, out.inputs[0]); t.nodes.remove(n)
            if em: t.nodes.remove(em)
        a = np.empty(res * res * 4, np.float32); im.pixels.foreach_get(a); log("baked", name, kind); return a.reshape(res, res, 4)[..., :3]
    for o, name, res in ((body, "skin", 2048), (top, "suit", 2048), (shoes, "shoes", 1024)):
        if FAST: res //= 2
        if name not in os.environ.get('BAKE', 'skin,suit,shoes'): continue
        if name == "skin" and not HER: SH_.maps(body, hand_, HD_, uv0, ez, FM, TMP, [(coords(top.data), [p.vertices[:] for p in top.data.polygons])], res); continue      # photographic skin, see skin_him.py
        c, nn, ao = bake(o, name, "col", res, 2 if FAST else 4), bake(o, name, "nrm", res, 1 if FAST else 3), (np.ones((res // 2, res // 2, 3), np.float32) if FAST and not HER else bake(o, name, "ao", res // 2, 8 if FAST else 20))
        ndi = __import__("scipy.ndimage").ndimage; ok_ = c.max(-1) > .003; ao = np.repeat(ndi.median_filter(ao[..., 0], 11)[..., None], 3, 2) if name == "suit" else ao
        c = c * np.clip(ao.repeat(2, 0).repeat(2, 1), .15, 1) ** (.35 if name == "skin" else .7)
        j_ = ndi.distance_transform_edt(~ndi.binary_erosion(ok_, iterations=3), return_distances=False, return_indices=True); c, nn = c[j_[0], j_[1]], nn[j_[0], j_[1]]      # colours run on past the edge of every piece, so no black shows at a seam
        for k, v in (("col", c), ("nrm", nn)): Image.fromarray((v[::-1].clip(0, 1) * 255).round().astype(np.uint8)).save(TMP / f"{name}_{k}.jpg", quality=87)
    for o, name, r in ((body, "skin", .5),) * HER + ((top, "suit", .92), (shoes, "shoes", .6)): o.data.materials.clear(); o.data.materials.append(rt(name, TMP / f"{name}_col.jpg", TMP / f"{name}_nrm.jpg", r, spec=dict(skin=.26, suit=.16).get(name, .4))); o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
    SH_.material(body, hand_, rt, TMP); body.data.uv_layers.remove(body.data.uv_layers[uv0])
    te = A["teeth"]; te.data.materials.clear()
    te.data.materials.append(ME_.teeth_material())

# ---------------------------------------------------------------- eyes
W, Hh = 1024, 512; u, v = np.meshgrid(np.linspace(0, 1, W, False), np.linspace(0, 1, Hh)); th = v * 120
def nz(n, seed, sm):
    r = np.random.default_rng(seed); s = np.zeros_like(u)
    for k in range(n // 3, n): s += r.normal() * np.sin(2 * np.pi * k * u + r.uniform(0, 6.3) + 2.5 * v * r.normal() * sm)
    return s / s.std()
if HER:
    r = np.clip(np.sin(np.radians(th)) / np.sin(np.radians(24.9)), 0, 1.2); r[th > 60] = 1.2; f1, f2 = nz(90, 1, 4), nz(22, 2, 3); mix = lambda a, b, t: a * (1 - t[..., None]) + np.array(b) * t[..., None]
    cA, cB, cC = ((.0120, .0069, .0050), (.0290, .0160, .0102), (.0360, .0200, .0126))
    c = mix(np.ones((Hh, W, 3)) * cA, cB, smooth(-1.2, 1.4, f1)); c = mix(c, cC, smooth(.70, .45, r) * smooth(-1.5, 1, f2) * .6); c = mix(c, (.0075, .0050, .0045), smooth(.78, .98, r) * .92); c = mix(c, (.001,) * 3, smooth(.41, .37, r)); sw = mix(np.ones((Hh, W, 3)) * [.560, .510, .465], (.50, .29, .24), smooth(30, 70, th)); sw = sw * (1 - .42 * smooth(.02, .30, np.sin(np.radians(th)) * np.sin(2 * np.pi * u)))[..., None]
    t_ = smooth(*(21.0, 23.8), th)[..., None]; c = c * (1 - t_) + sw * t_; Image.fromarray((np.clip(c[::-1], 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(TMP / "eye.jpg", quality=92); em = rt("eye", TMP / "eye.jpg", None, .12)
    na = 48; thv = np.r_[np.linspace(0, 40, 26), np.linspace(44, 120, 14)]; a = np.radians(thv); rr = R - .0004 + .0011 * np.clip(1 - (thv / 23.2) ** 2, 0, 1) ** 1.3; ph = np.linspace(0, 2 * np.pi, na + 1)
else:
    r = np.clip(np.sin(np.radians(th)) / np.sin(np.radians(22.8)), 0, 1.2); r[th > 60] = 1.2; f1, f2 = nz(90, 1, 4), nz(22, 2, 3); mix = lambda a, b, t: a * (1 - t[..., None]) + np.array(b) * t[..., None]
    cA, cB, cC = ((.036, .045, .050), (.098, .118, .127), (.112, .108, .090))
    c = mix(np.ones((Hh, W, 3)) * cA, cB, smooth(-1.2, 1.4, f1)); c = mix(c, cC, smooth(.70, .45, r) * smooth(-1.5, 1, f2) * .6); c = mix(c, (.016, .021, .028), smooth(.66, 1.0, r) * (.80 + .15 * np.clip(f2, -1, 1))); pu = .31; c = mix(c, (.001,) * 3, smooth(pu + .02, pu - .02, r)); sw = mix(np.ones((Hh, W, 3)) * [.410, .400, .402], (.40, .200, .165), smooth(33, 70, th))
    t_ = smooth(18.6, 24.4, th)[..., None]; c = c * (1 - t_) + sw * t_
    # shade under the upper lid, and a small window-light on the cornea so the eyes always look awake
    ex_, ey_ = np.sin(np.radians(th)) * np.cos(2 * np.pi * u), np.sin(np.radians(th)) * np.sin(2 * np.pi * u); c = c * (1 - .55 * smooth(.02, .27, ey_ + .16 * ex_ ** 2))[..., None] * (1 - .55 * smooth(.34, .74, abs(ex_)))[..., None]; hl = smooth(1.15, .75, np.hypot((ex_ + .085) / .040, (ey_ - .035) / .050)) * (th < 40); c = mix(c, (.80, .84, .88), hl * .85); hl = smooth(1.2, .6, np.hypot((ex_ - .13) / .05, (ey_ + .15) / .035)) * (th < 40); c = mix(c, (.30, .36, .40), hl * .35)
    Image.fromarray((np.clip(c[::-1], 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(TMP / "eye.jpg", quality=92); em = rt("eye", TMP / "eye.jpg", None, .12)
    na = 36; thv = np.r_[np.linspace(0, 40, 26), np.linspace(44, 120, 14)]; a = np.radians(thv); rr = R - .0004 + .0011 * np.clip(1 - (thv / 23.1) ** 2, 0, 1) ** 1.3; ph = np.linspace(0, 2 * np.pi, na + 1)
for s in "LR":
    fold = None
    if HER: gx, gz = np.meshgrid(np.linspace(-.0100, -.0144, 9), np.linspace(-.0052, .0044, 11), indexing="ij"); dep = np.interp(gx, [-.0144, -.0128, -.0114, -.0100], [.0126, .0116, .0105, float(np.sqrt(R ** 2 - .0100 ** 2)) - .0008]) - .0020 * ((gz + .0015) / .0048) ** 2; fold = np.stack([gx * (1 if s == "L" else -1), -dep, gz], -1).reshape(-1, 3) + eyeC[s]; fi = np.arange(99).reshape(9, 11)
    vs = np.stack([np.outer(rr * np.sin(a) + 1e-7, np.cos(ph)), np.outer(-rr * np.cos(a), np.ones(na + 1)), np.outer(rr * np.sin(a) + 1e-7, np.sin(ph))], -1).reshape(-1, 3) + eyeC[s]; i = np.arange(len(thv) * (na + 1)).reshape(len(thv), na + 1)
    fs = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); uv = np.stack(np.broadcast_arrays((ph / (2 * np.pi))[None], (thv / 120)[:, None]), -1).reshape(-1, 2); nb = len(vs)
    if fold is not None: q_ = np.stack([fi[:-1, :-1], fi[1:, :-1], fi[1:, 1:], fi[:-1, 1:]], -1).reshape(-1, 4) + nb; fs = np.r_[fs, q_ if s == "R" else q_[:, ::-1]]; vs = np.r_[vs, fold]; uv = np.r_[uv, np.tile([.75, 62 / 120], (99, 1))]
    o = mesh_obj("eye." + s, vs, fs.tolist(), uv); o.data.materials.append(em); o.parent = rig; m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig; o.vertex_groups.new(name="eye." + s).add(list(range(nb)), 1, "REPLACE"); [o.vertex_groups.new(name="head").add(list(range(nb, len(vs))), 1, "REPLACE") for _ in range(len(vs) > nb)]; EX.append(o)
for k in ("eyes", "brow"): bpy.data.objects.remove(A.pop(k))

# ---------------------------------------------------------------- relaxed stance, then export
rig.data.pose_position = "POSE"; upd()
if not HER:
    # the upper lids turn about a point further back, so the game's blink closes them all the way
    only(rig); bpy.ops.object.mode_set(mode="EDIT")
    for s in "LR": rig.data.edit_bones[f"orbicularis03.{s}"].head.y += .0105
    bpy.ops.object.mode_set(mode="OBJECT")
def rot(bone, axis, deg): pb = rig.pose.bones[bone]; h_ = pb.head.copy(); pb.matrix = Matrix.Translation(h_) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h_) @ pb.matrix; upd()
def aim(bone, d): pb = rig.pose.bones[bone]; h_ = pb.head.copy(); q = (pb.tail - h_).rotation_difference(Vector(d)).to_matrix().to_4x4(); pb.matrix = Matrix.Translation(h_) @ q @ Matrix.Translation(-h_) @ pb.matrix; upd()
def curl(bone, deg): B = rig.pose.bones; pb = B[bone]; s = bone[-1]; al = (pb.tail - pb.head).normalized(); palm = al.cross(B[f"finger5-1.{s}"].head - B[f"finger2-1.{s}"].head) * (-1 if s == "L" else 1); rot(bone, al.cross(palm).normalized(), deg)
if HER:
    for s, sg in (("L", 1), ("R", -1)):
        rot(f"clavicle.{s}", "Y", sg * 3); rot(f"shoulder01.{s}", "Y", sg * 8); d0 = rig.pose.bones[f"lowerarm01.{s}"].head - rig.pose.bones[f"upperarm01.{s}"].head; want_ = Vector((sg * .250, .02, -1)); q = d0.rotation_difference(want_); rot(f"upperarm01.{s}", q.axis, math.degrees(q.angle))
        d = (sg * .115, -.24, -1); aim(f"lowerarm01.{s}", d); aim(f"lowerarm02.{s}", d); rot(f"lowerarm02.{s}", "Z", -sg * 18); B = rig.pose.bones; hd = B[f"finger3-1.{s}"].head - B[f"wrist.{s}"].head; q = hd.rotation_difference(Vector((sg * .02, -.16, -1))); rot(f"wrist.{s}", q.axis, math.degrees(q.angle));
        B = rig.pose.bones; at_ = lambda n_: np.array(B[f"{n_}.{s}"].head[:]); hd = HR.unit(at_("finger3-1") - at_("wrist")); sd_ = at_("finger2-1") - at_("finger5-1"); sd_ = HR.unit(sd_ - hd * (sd_ @ hd)); pm = np.cross(hd, sd_) * (1 if s == "L" else -1); pm = pm * np.sign(pm @ np.array([-sg, 0, 0]) + 1e-9)      # along the hand, toward the thumb, out of the palm
        vec = lambda n_: HR.unit(np.array((B[f"{n_}.{s}"].tail - B[f"{n_}.{s}"].head)[:]))
        for f_, k in (("2", 1.), ("4", 1.), ("5", 1.)): d2 = vec(f"finger{f_}-1"); q = d2 - sd_ * (d2 @ sd_) * k + sd_ * {"2": -.05, "4": .03, "5": .08}[f_]; aim(f"finger{f_}-1.{s}", tuple(HR.unit(q)))
        for n_, (a_, b_, c_) in (("finger1-1", (.80, .50, .42)), ("finger1-2", (.95, .12, .26)), ("finger1-3", (.97, -.02, .22))): aim(f"{n_}.{s}", tuple(hd * a_ + sd_ * b_ + pm * c_))
        for f_, base in zip("2345", (1, 2, 3, 5)):
            for j, k in zip("123", (1, 1.25, .8)): curl(f"finger{f_}-{j}.{s}", base * k)
    # two smiles as shapes of their own, see HL.smile and HL.smile_closed; Walker.beam() goes from one to the other
    q = np.empty(len(body.data.vertices) * 3, np.float32); body.data.attributes["rest_co"].data.foreach_get("vector", q); sd_ = np.array([d.value for d in body.data.attributes["lipside"].data]); q = q.reshape(-1, 3).astype(float); body.shape_key_add(name="Basis")
    for k_, fn_ in (("smile", HL.smile), ("smileclosed", HL.smile_closed)): d_ = fn_(q, sd_, MK); d_[np.linalg.norm(d_, axis=1) < 2e-5] = 0; ky = body.shape_key_add(name=k_); ky.value = 0; ky.data.foreach_set("co", (coords(body.data) + d_).astype(np.float32).ravel()); log(k_, "moves", (np.linalg.norm(d_, axis=1) > 0).sum(), "points")
else:
    for s, sg in (("L", 1), ("R", -1)):
        rot(f"clavicle.{s}", "Y", sg * 0); rot(f"shoulder01.{s}", "Y", sg * 4); d0 = rig.pose.bones[f"lowerarm01.{s}"].head - rig.pose.bones[f"upperarm01.{s}"].head; want_ = Vector((sg * .235, .02, -1)); q = d0.rotation_difference(want_); rot(f"upperarm01.{s}", q.axis, math.degrees(q.angle))
        d = (sg * .13, -.24, -1); aim(f"lowerarm01.{s}", d); aim(f"lowerarm02.{s}", d); rot(f"lowerarm02.{s}", "Z", -sg * 18); B = rig.pose.bones; hd = B[f"finger3-1.{s}"].head - B[f"wrist.{s}"].head; q = hd.rotation_difference(Vector((sg * .06, -.16, -1))); rot(f"wrist.{s}", q.axis, math.degrees(q.angle)); rot(f"finger1-1.{s}", "X", 22); rot(f"finger1-2.{s}", "X", 6)
        # fingers rest together instead of spread
        for f_, k in zip('245', (.5, .55, .75)): B = rig.pose.bones; v_ = lambda b_: (B[b_].tail - B[b_].head).normalized(); a_ = v_(f'finger{f_}-1.{s}'); q = a_.rotation_difference(a_.lerp(v_(f'finger3-1.{s}'), k)); rot(f'finger{f_}-1.{s}', q.axis, math.degrees(q.angle))
        for f_, base in zip("2345", (3, 6, 8, 10)):
            for j, k in zip("123", (1, 1.25, .8)): curl(f"finger{f_}-{j}.{s}", base * k)
keepers = {rig, body, top, shoes, te, *EX}
for o in list(sc.objects):
    if o not in keepers: bpy.data.objects.remove(o)
for o in keepers: o.hide_render = False
if HER:
    only(rig); dst = HERE / f"play/{WHO}.glb"; bpy.ops.export_scene.gltf(filepath=str(dst), export_format="GLB", export_animations=False, export_skins=True, export_rest_position_armature=False, export_image_format="AUTO", export_vertex_color="MATERIAL", export_yup=True, export_def_bones=False, export_morph=HER, export_morph_normal=HER, export_try_sparse_sk=True, export_try_omit_sparse_sk=False, export_extras=True, export_all_influences=False)
    bpy.ops.wm.save_as_mainfile(filepath=str((TMP if "BAKE_DIR" in os.environ else CACHE) / f"{WHO}.blend"), compress=True); log("exported", dst.stat().st_size / 1e6, "MB")
    log("packed", *HL.pack(dst, HER)); (TMP / "raw.glb").write_bytes(dst.read_bytes()); None if 'NOPAINT' in os.environ else SH.paint(TMP, res=1024 if FAST else 2048); log("finished", SH.finish(TMP / "raw.glb", dst, TMP), "MB")
else:
    c = coords(body.data).copy(); body.shape_key_add(name="Basis"); D_ = {}
    for k in SHAPES:      # Walker.smile and the blink in character.js drive them
        d_ = np.empty(len(c) * 3, np.float32); body.data.attributes[k].data.foreach_get("vector", d_); d_[abs(d_) < 2e-5] = 0; D_[k] = d_.reshape(-1, 3); body.shape_key_add(name=k).data.foreach_set("co", c.ravel() + d_); body.data.shape_keys.key_blocks[k].value = 0
    # lashes and brow hairs go along with the lids and the skin under them
    for o in EX:
        if not (o.name.startswith("lash") or o.name.startswith("browhair")): continue
        q = coords(o.data).copy(); up_ = c[:, 2] > ez - .002 if "lash.1" in o.name or "brow" in o.name else c[:, 2] < ez + .002; up_ &= ("lash" not in o.name) | (np.minimum(*(np.linalg.norm(c - eyeC[s_], axis=1) for s_ in "LR")) > R + .0010); k_ = np.nonzero(up_ & (c[:, 1] < -.10) & (abs(c[:, 2] - ez) < .04))[0]; root = q.reshape(-1, 8, 3)[:, :2].mean(1).repeat(8, 0); dn_, near_ = HR.cKDTree(c[k_]).query(root, k=8); near_ = k_[near_]; wn_ = np.exp(-(dn_ / .0022) ** 2) + 1e-9; wn_ = (wn_ / wn_.sum(1, keepdims=True))[..., None]; o.shape_key_add(name="Basis"); E = eyeC["L" if o.name.split(".")[2:3] == ["L"] else "R"]
        def at_(d, sh=0):      # where hairs end up when the skin moves by d: they turn with the lid
            m = root + (d[near_] * wn_).sum(1); off = q - root
            if "lash" not in o.name: return m + off
            if "lash.0" in o.name and sh: return m + off * (1 - .95 * sh) - HR.unit(m - E) * .0014 * sh      # the lower ones vanish between the lids
            if sh:      # closed: they start in the seam, point down and forward, a little outwards, and fade towards the nose
                h_ = m.reshape(-1, 8, 3)[:, 0]; o_ = off.reshape(-1, 4, 2, 3); mid_ = o_.mean(2); L_ = np.linalg.norm(mid_[:, 3] - mid_[:, 0], axis=1); sg_ = np.sign(E[0]); xx_ = (h_[:, 0] - E[0]) * sg_ * 1000; u_ = (xx_ + 14) / 28; tt_ = np.array([0, .33, .67, 1.])[None, :, None]; line_ = L_ < .0015; calm_ = np.stack([np.poly1d(np.polyfit(xx_[~line_], h_[~line_, j], 4))(xx_) for j in (1, 2)], 1); h2 = np.c_[h_[:, 0], calm_ + [-.0002, -.0007]]
                j_ = np.arange(len(u_)); grp = np.sin(u_ * 23 + 1.3 * np.sin(u_ * 11)); dr_ = HR.unit(np.c_[sg_ * (.10 + .85 * (u_ - .32) + .20 * grp + .07 * np.sin(j_ * 1.7)), np.full(len(u_), -.55), np.full(len(u_), -.80)]); len_ = np.where(line_, .9, (1.42 + .16 * np.sin(j_ * 2.4)) * (1 - .30 * np.clip(np.sin(u_ * 23 + 1.9), 0, 1))) * np.interp(u_, [0, .10, .35, 1.1], [.05, .30, 1, 1])
                G_ = (L_ * len_)[:, None, None] * (dr_[:, None] * tt_ + np.array([0, -.10, .10]) * tt_ ** 2); down_ = (h2[:, None, None] + G_[:, :, None] + (o_ - mid_[:, :, None]) * np.where(line_, .45, .75)[:, None, None, None]).reshape(-1, 3) + HR.unit(m - E) * .0004
            an = lambda p: np.arctan2(p[:, 2] - E[2], -(p[:, 1] - E[1])); t_ = (an(m) - an(root)) * 1.3; co_, si_ = np.cos(t_), np.sin(t_); open_ = m + np.c_[off[:, 0], off[:, 1] * co_ + off[:, 2] * si_, off[:, 2] * co_ - off[:, 1] * si_] + HR.unit(m - E) * (.0009 * np.minimum(1, abs(t_) / .12))[:, None]      # and a little out, so none sinks into the closed lid
            return open_ if not sh else open_ + (down_ - open_) * (1. if sh == 1 else .80)
        full_ = {"smile": at_(D_["smile"]), "shut": at_(D_["shut"], 1)}; full_["shutmid"] = q + at_(D_["shutmid"] + .5 * D_["shut"], .5) - q - .5 * (full_["shut"] - q); full_["shutsmile"] = q + at_(D_["smile"] + D_["shut"] + D_["shutsmile"], 1) - full_["smile"] - full_["shut"] + q
        for k, v in full_.items(): o.shape_key_add(name=k).data.foreach_set("co", v.astype(np.float32).ravel()); o.data.shape_keys.key_blocks[k].value = 0
    bpy.context.scene["lid"] = [.37, .085]; bpy.context.scene["eyeEnv"] = .45; bpy.context.scene["hem"] = .20; bpy.context.scene["squint"] = .30      # how much sky his eyes mirror (read by character.js)
    only(rig); dst = HERE / f"play/{WHO}.glb"; bpy.ops.export_scene.gltf(filepath=str(dst), export_format="GLB", export_animations=False, export_skins=True, export_rest_position_armature=False, export_image_format="AUTO", export_vertex_color="MATERIAL", export_yup=True, export_def_bones=False, export_morph=not HER, export_morph_tangent=False, export_extras=True, export_all_influences=False); HER or SH_.finish(dst, dst, TMP)
    bpy.ops.wm.save_as_mainfile(filepath=str((TMP if 'BAKE_DIR' in os.environ else CACHE) / f"{WHO}.blend"), compress=True); log("exported", dst.stat().st_size / 1e6, "MB")
