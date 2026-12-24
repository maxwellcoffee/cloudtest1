"""Builds the two playable walkers as light, fully skinned glTF: WHO=him|her -> play/{him,her}.glb
Original characters: built from morph targets, fitted clothes that are then recut, and grown hair. No photographs are used as textures."""
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *
import addon_utils, bmesh, time
os.environ.setdefault("BLENDER_USER_RESOURCES", str(CACHE / "bu"))
bpy.ops.extensions.repo_refresh_all(); addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService as H
from bl_ext.user_default.mpfb.services.targetservice import TargetService as T
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
import materials as M, hair as HR
WHO = os.environ.get("WHO", "her"); HER = WHO == "her"; FAST = "FAST" in os.environ; T0 = time.time(); rng = np.random.default_rng(5)
TMP = CACHE / f"bake_{WHO}"; TMP.mkdir(exist_ok=True); log = lambda *a: print("##", round(time.time() - T0), *a, flush=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; upd = lambda: bpy.context.view_layer.update()

# ---------------------------------------------------------------- anatomy
mac = T.get_default_macro_info_dict()
if HER: mac.update(gender=0., age=.58, muscle=.48, weight=.47, height=.62, proportions=.70, race=dict(asian=1., caucasian=0., african=0.))
else: mac.update(gender=1., age=.60, muscle=.55, weight=.46, height=.58, proportions=.68, race=dict(asian=0., caucasian=1., african=0.))
body = H.create_human(macro_detail_dict=mac)
F = ({"head-oval": .35, "chin-width-decr": .12, "mouth-scale-horiz-incr": .1, "mouth-lowerlip-volume-incr": .05, "nose-scale-horiz-decr": .08, "forehead-scale-vert-incr": .1, "head-age-incr": .06} if HER else
     {"head-oval": .30, "head-scale-vert-incr": .15, "forehead-scale-vert-incr": .35, "forehead-trans-backward": .15, "nose-scale-vert-incr": .2, "nose-hump-incr": .12, "nose-width2-decr": .2, "nose-point-width-decr": .1, "chin-width-incr": .15,
      "chin-prominent-incr": .15, "mouth-upperlip-volume-decr": .45, "mouth-lowerlip-volume-decr": .2, "mouth-scale-horiz-incr": .2, "mouth-angles-up": .25, "mouth-laugh-lines-in": .4, "eyebrows-trans-down": .25, "eyebrows-trans-forward": .25, "head-age-incr": .1})
for s in "lr": F.update({f"{s}-cheek-bones-incr": .3, f"{s}-cheek-volume-decr": .05} if HER else {f"{s}-cheek-bones-incr": .2, f"{s}-cheek-volume-decr": .25, f"{s}-eye-height2-decr": .15, f"{s}-eye-eyefold-down": .2, f"{s}-ear-wing-incr": .15})
for k, w in F.items():
    p = T.target_full_path(k)
    if p: T.load_target(body, p, weight=w)
    else: print("## missing target", k)
rig = H.add_builtin_rig(body, "default"); rig.name = "rig"; body.name = "skin"; A = {}
C = "clothes/"; want = [("eyes", "eyes/high-poly/high-poly", "Eyes"), ("brow", "eyebrows/eyebrow001/eyebrow001" if not HER else "eyebrows/eyebrow006/eyebrow006", "Eyebrows"), ("teeth", "teeth/teeth_base/teeth_base", "Teeth"), ("shoes", C + "shoes01/shoes01", "Clothes")]
want += [("top", C + "female_elegantsuit01/female_elegantsuit01", "Clothes"), ("legs", C + "female_casualsuit01/female_casualsuit01", "Clothes")] if HER else [("top", C + "male_casualsuit02/male_casualsuit02", "Clothes")]
for key, p, t in want: A[key] = H.add_mhclo_asset(str(MH / (p + ".mhclo")), body, asset_type=t, subdiv_levels=0); A[key].name = key
upd(); rig.data.pose_position = "REST"; upd(); T.bake_targets(body)
me = body.data; V = coords(me); nV = len(V)
def group(name, o=body):
    gi = o.vertex_groups[name].index; w = np.zeros(len(o.data.vertices))
    for v in o.data.vertices:
        for g in v.groups:
            if g.group == gi: w[v.index] = g.weight
    return w
B0 = {b.name: np.array(b.head_local) for b in rig.data.bones}; Bt = {b.name: np.array(b.tail_local) for b in rig.data.bones}
wco = lambda o: np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices])

# ---------------------------------------------------------------- landmarks and paint masks
E_ = wco(A["eyes"]); eyeC = {}
for s, sg in (("L", 1), ("R", -1)):
    q = E_[E_[:, 0] * sg > 0]; lo, hi = q.min(0), q.max(0); R = (hi[0] - lo[0]) / 2; eyeC[s] = np.array([(lo[0] + hi[0]) / 2, lo[1] + R + .0010, (lo[2] + hi[2]) / 2])
lips = group("lips"); lipP = V[lips > .5]; mouthC = lipP.mean(0); ears = group("ears"); bodyg = group("body") > .5; head = bodyg & (V[:, 2] > mouthC[2] - .12); ez = eyeC["L"][2]
fr = V[head & (abs(V[:, 0]) < .012) & (V[:, 2] < ez) & (V[:, 2] > mouthC[2])]; noseT = fr[fr[:, 1].argmin()]; topz = V[bodyg][:, 2].max(); log("height", V[bodyg][:, 2].max() - V[bodyg][:, 2].min(), "eye", ez)
g3 = lambda c, r: np.exp(-(((V - c) / r) ** 2).sum(1)); red = .6 * g3(noseT, .018) + ears * .5; und = np.zeros(nV); oily = .6 * g3(noseT, .022)
for s, sg in (("L", 1), ("R", -1)): red += .6 * g3(np.array([sg * .045, noseT[1] + .035, noseT[2] + .008]), [.022, .03, .018]); und += (.4 if HER else .9) * g3(eyeC[s] + [0, -R, -.017], [.017, .02, .007])
fore = smooth(ez + .030, ez + .044, V[:, 2]) * smooth(ez + .080, ez + .062, V[:, 2]) * smooth(.05, .034, abs(V[:, 0])) * (V[:, 1] < noseT[1] + .075) * (0 if HER else .5)
ear_y = V[ears > .5][:, 1].min(); y, z, ax = V[:, 1], V[:, 2], abs(V[:, 0]); t = np.clip((ear_y - y) / (ear_y - mouthC[1]), 0, 1); line = (ez - .012) * (1 - t) + (mouthC[2] + .006) * t - .022 * np.sin(np.pi * t)
beard = smooth(line + .006, line - .009, z) * smooth(ear_y + .010, ear_y - .004, y); beard = np.maximum(beard, smooth(noseT[2] - .010, noseT[2] - .015, z) * smooth(.036, .028, ax) * (z > mouthC[2] - .002) * (y < mouthC[1] + .03))
beard = beard * smooth(mouthC[2] - .098, mouthC[2] - .060, z) * head * (1 - smooth(0, .25, lips)) * (0 if HER else 1)
for k, v in dict(redness=red.clip(0, 1), undereye=und.clip(0, 1), oily=oily.clip(0, 1), liptint=lips, forehead=fore, crow=0 * z, stubble=beard).items(): set_attr(me, k, v)
set_attr(me, "rest_co", V, "FLOAT_VECTOR")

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
SF = HR.Surf(DV, DF, np.ones(len(DV))); P, N = onskin(A["brow"], 1100 if HER else 1500, "eyebrows/eyebrow006" if HER else "eyebrows/eyebrow001"); ib, ob = abs(P[:, 0]).min(), abs(P[:, 0]).max()
def brd(p, n): u = np.clip((abs(p[:, 0]) - ib) / (ob - ib), 0, 1); return np.c_[np.sign(p[:, 0]) * (.35 + u ** .5), 0 * u, 1.1 * (1 - u) ** 1.5 - .45 * u]
STR.append(("brows", HR.grow(SF, P, N, brd, rng.uniform(.005, .009, len(P)), pts=4, lift=.16, stiff=.4, minh=.0005, frizz=.15), .00026, (.012, .009, .008) if HER else (.045, .028, .018), .25, None))
for s, sg in (("L", 1), ("R", -1)):
    strips = sorted((V[group(f"helper-{s.lower()}-eyelashes-{i}") > .5] for i in (1, 2)), key=lambda q: q[:, 2].mean())
    for up, q in enumerate(strips):
        d = np.linalg.norm(q - eyeC[s], axis=1); root = q[d < np.median(d)]; ft = lambda k: np.poly1d(np.polyfit(root[:, 0], root[:, k], 4)); ry, rz = ft(1), ft(2); x0, x1 = root[:, 0].min(), root[:, 0].max(); n = 170 if up else 80
        x = np.linspace(x0, x1, n + 2)[1:-1]; r0 = np.c_[x, ry(x), rz(x)]; fw = HR.unit(np.c_[(x - eyeC[s][0]) * 1.1 + sg * .004, np.full(n, -.0135), np.full(n, .0015 if up else -.006)] + rng.normal(0, .0016, (n, 3))); ln = (.0075 if up else .004) * rng.uniform(.6, 1.1, n); tt = np.linspace(0, 1, 4)
        STR.append((f"lash.{up}.{s}", r0[:, None] + fw[:, None] * (ln[:, None] * tt)[..., None] + np.array([0, 0, .55 if up else -.2]) * (ln[:, None] * tt ** 2)[..., None], .00020, (.008, .006, .005), .1, f"orbicularis0{3 if up else 4}.{s}"))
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
for i in np.nonzero(skirt)[0]:   # weights ease from the waist to the thigh beneath, averaged across the front so it doesn't split
    w = {top.vertex_groups[g.group].name: g.weight * (1 - f[i]) for g in top.data.vertices[i].groups}
    for k, v in lw[near[i]].items(): w[k] = w.get(k, 0) + v * f[i] * .72
    w["root"] = w.get("root", 0) + .28 * f[i]
    for g in list(top.data.vertices[i].groups): top.vertex_groups[g.group].remove([int(i)])
    for k, v in w.items():
        if v > .01: (top.vertex_groups.get(k) or top.vertex_groups.new(name=k)).add([int(i)], v, "REPLACE")
# ease and folds
at, ar_, per = armt(c); aw = armw(top); at = np.where(aw > .3, np.where(at < -.7, 1., at), -1.); n = blur(top, nrm(top).copy(), 6); n /= np.linalg.norm(n, axis=1, keepdims=True).clip(1e-6); arm = smooth(.25, .85, aw); tor = 1 - arm; upz = smooth(waist + .05, B0["clavicle.L"][2] - .02, c[:, 2])
ease = tor * ((.012 if HER else .018) + (.012 if not HER else -.004) * smooth(waist + .22, waist, c[:, 2]) * 1) * (1 - .75 * upz); ease += arm * ((.010 + .026 * smooth(.6, 1.5, at)) if HER else (.007 + .010 * smooth(.3, 1.1, at) - .008 * smooth(1.6, 1.95, at)))
fl = smooth(z0 + .04, zend, c[:, 2]) * (c[:, 2] < z0 + .04) * tor; foldy = fl * ((.007 if HER else .009) * np.sin(ang * 9 + 1.5 * np.sin(ang * 2)) + .003 * np.sin(ang * 19 + 1) + (.016 if HER else .012))
ph = np.arctan2(per[:, 2], per[:, 1]); foldy += arm * (.0045 * np.sin(at * 26 + 2.2 * np.sin(ph) + c[:, 0] * 9) + .003 * np.sin(at * 51 + 3 * np.sin(ph + 1))) * smooth(.1, .5, at)
foldy += tor * (1 - fl) * .0035 * np.sin(c[:, 0] * 60 + c[:, 2] * 34 + 3 * np.sin(c[:, 2] * 15)) * smooth(B0["clavicle.L"][2], waist, c[:, 2])
if HER: foldy -= tor * .014 * np.exp(-((c[:, 2] - waist - .015) / .022) ** 2)      # drawn in by the sash
c += n * (ease + foldy)[:, None]; setco(top, c)
c = lc.copy(); n = blur(legs, nrm(legs).copy(), 6); n /= np.linalg.norm(n, axis=1, keepdims=True).clip(1e-6); d = smooth(hipz - .02, crop, c[:, 2]); s_ = np.sign(c[:, 0]); la = np.arctan2(c[:, 0] - s_ * abs(B0["lowerleg01.L"][0]), -(c[:, 1] - B0["lowerleg01.L"][1]))
inner = 1 - .65 * smooth(.055, .02, abs(c[:, 0])) * (c[:, 2] < hipz); wide = (.006 + d ** .8 * (.030 if HER else .022)) * inner
c += n * (wide + d * inner * (.007 * np.sin(la * 7 + 2 * np.sin(c[:, 2] * 9)) + .004 * np.sin(la * 13 + c[:, 2] * 30)) + (1 - d) * .002 * np.sin(c[:, 0] * 70 + c[:, 2] * 50))[:, None]
for sg in (1, -1): m = (c[:, 0] * sg < .004) & (s_ == sg) & (c[:, 2] < hipz - .05); c[m, 0] = sg * .004
setco(legs, c)
def attrs(o, kind):   # pattern coordinates for the painted cloth
    c = coords(o.data); set_attr(o.data, "rest_co", c, "FLOAT_VECTOR"); bm = bmesh.new(); bm.from_mesh(o.data); eb = np.array([v.is_boundary for v in bm.verts], float); bm.free(); set_attr(o.data, "edge", blur(o, eb[:, None], 1)[:, 0] * 1.6)
    at, _, per = armt(c); at = np.where(armw(o, 2) > .4, np.where(at < -.7, 1., at), -1.) if kind in ('tunic', 'robe') else at; u, v = c[:, 0].copy(), c[:, 2].copy()
    if kind == "tunic": a_ = (at > -.05) & (at < .9); u[a_] = per[a_, 1]; v[a_] = at[a_] * .28; set_attr(o.data, "sleeve", smooth(.0, .06, at)); set_attr(o.data, "armt", at)
    set_attr(o.data, "pu", u); set_attr(o.data, "pv", v)
attrs(top, "tunic" if not HER else "robe"); attrs(legs, "legs"); shoes = A["shoes"]; freeze(shoes, 1)
i = islands(shoes.data); c = coords(shoes.data); sock = np.isin(i, [k for k in np.unique(i) if c[i == k][:, 2].max() > ank + .055]); log("sock verts", sock.sum(), "of", len(c), [(int((i == k).sum()), round(float(c[i == k][:, 2].max()), 3)) for k in np.unique(i)][:12])
if HER and sock.sum() < len(c) * .8: drop(shoes, sock)
elif HER: drop(shoes, c[:, 2] > ank + .012)
attrs(shoes, "shoes"); set_attr(shoes.data, "sock", np.zeros(len(shoes.data.vertices)) if HER else smooth(ank + .030, ank + .036, coords(shoes.data)[:, 2])); log("garments cut")

# ---------------------------------------------------------------- sash, glasses, pendant
EX = []; bvt = lambda o: BVHTree.FromPolygons([tuple(q) for q in coords(o.data)], [p.vertices[:] for p in o.data.polygons])
def tube(path, r, k=8, closed=False, squash=1.):
    p = np.asarray(path, float); n = len(p); t = np.gradient(p, axis=0) if not closed else np.roll(p, -1, 0) - np.roll(p, 1, 0); t = HR.unit(t); up = np.array([0, -1., 0]) if abs(t[:, 1]).mean() < .7 else np.array([0, 0, 1.]); a = HR.unit(np.cross(t, up)); b = np.cross(a, t); w = np.linspace(0, 2 * np.pi, k, endpoint=False)
    r = np.broadcast_to(r, (n,)); vs = p[:, None] + r[:, None, None] * (a[:, None] * np.cos(w)[None, :, None] * squash + b[:, None] * np.sin(w)[None, :, None]); i = np.arange(n * k).reshape(n, k); j = np.roll(i, -1, 1); i2, j2 = np.roll(i, -1, 0), np.roll(j, -1, 0); m = n if closed else n - 1
    return vs.reshape(-1, 3), np.stack([i[:m], j[:m], j2[:m], i2[:m]], -1).reshape(-1, 4).tolist()
def join(parts):
    vs, fs, k = [], [], 0
    for v, f in parts: vs.append(v); fs += [[q + k for q in g] for g in f]; k += len(v)
    return np.concatenate(vs), fs
def rt(name, col=None, nr=None, rough=.8, vcol=False, base=(1, 1, 1), alpha=1.):
    n = NT("rt_" + name); d = {"Roughness": rough}; d["Base Color"] = n.img(col) if col else n("ShaderNodeVertexColor", layer_name="Col").outputs[0] if vcol else base
    if nr: d["Normal"] = n("ShaderNodeNormalMap", {"Color": n.img(nr, False)}).outputs[0]
    if alpha < 1: d["Alpha"] = alpha; n.mat.surface_render_method = "BLENDED"
    return n.out(n("ShaderNodeBsdfPrincipled", d))
def rigid(name, parts, mat, bone, weights=None):
    v, f = join(parts); o = mesh_obj(name, v, f); o.data.materials.append(mat); o.parent = rig; m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig
    if weights is None: o.vertex_groups.new(name=bone).add(list(range(len(v))), 1, "REPLACE")
    else: weights(o)
    EX.append(o); return o
if HER:
    tb = bvt(top); zs = waist + .015; angs = np.linspace(0, 2 * np.pi, 96, endpoint=False); cy_ = cen[1]; rad = []
    for a in angs:
        d = Vector((math.sin(a), -math.cos(a), 0)); hits = [tb.ray_cast(Vector((0, cy_, zs + dz)) + d * .45, -d) for dz in (-.02, 0, .02)]; rad.append(max([.45 - h[3] for h in hits if h[0]] or [.13]))
    rad = np.array(rad); rad = np.minimum(rad, np.median(rad) * 1.5); rad = (np.roll(rad, 1) + rad * 2 + np.roll(rad, -1)) / 4 + .004; rows = np.linspace(-1, 1, 9); vs = []
    for r_ in rows: vs.append(np.c_[np.sin(angs) * (rad + .004 + .007 * (1 - r_ ** 2) ** .5 + .002 * np.sin(r_ * 9 + angs * 3)), cy_ - np.cos(angs) * (rad + .004 + .007 * (1 - r_ ** 2) ** .5 + .002 * np.sin(r_ * 9 + angs * 3)), zs + r_ * .021 + .004 * np.sin(angs * 2)])
    i = np.arange(96 * 9).reshape(9, 96); j = np.roll(i, -1, 1); band = (np.concatenate(vs), np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4).tolist())
    kn = np.array([.035, cy_ - rad[4] - .010, zs]); tt = np.linspace(0, 2 * np.pi, 28, endpoint=False); knot = tube(np.c_[kn[0] + .011 * np.sin(tt), kn[1] + 0 * tt, kn[2] + .017 * np.cos(tt)], .011, 8, True)
    loops = [tube(np.c_[kn[0] + sg * (.004 + .050 * np.sin(tt / 2) ** 1.0 * (1 + .25 * np.cos(tt))), kn[1] - .004 - .010 * np.sin(tt), kn[2] - .012 * np.sin(tt / 2) - .032 * np.sin(tt / 2) ** 2 + .018 * np.sin(tt)], .0045, 6, True, 2.2) for sg in (1, -1)]
    rigid("sash", [band, knot, *loops], rt("sash", base=(.46, .265, .250), rough=.95), "spine04"); sc["sash"] = [float(q) for q in kn]
fy = min(eyeC["L"][1], eyeC["R"][1]) - R - .013; ex = eyeC["L"][0]; tt = np.linspace(0, 2 * np.pi, 48, endpoint=False); fr, le = [], []
for sg in (1, -1):
    cx = sg * (ex + .0015); curve = lambda px: fy + .10 * (abs(px) ** 2) * 6
    if HER: px, pz = .0215 * np.cos(tt), .0215 * np.sin(tt) - .002
    else: ct, st_ = np.cos(tt), np.sin(tt); sq = (abs(ct) ** 3.4 + abs(st_) ** 3.4) ** (-1 / 3.4); px, pz = .0265 * ct * sq * (1 + .07 * st_), .0205 * st_ * sq + .0025 * ct * sg * (st_ > 0) - .001
    P = np.c_[cx + px, curve(cx + px), ez + pz]; fr.append(tube(P, .0019 if HER else .0027, 8, True)); le.append((np.r_[P, [[cx, curve(cx) - .0012, ez - .001]]], [[k, (k + 1) % 48, 48] for k in range(48)]))
    ox = abs(P[:, 0]).max(); earp = V[(ears > .5) & (V[:, 0] * sg > 0)]; et = earp[earp[:, 2].argmax()]; eo = abs(earp[:, 0]).min(); hz_ = ez + (.004 if HER else .010); a_ = np.array([sg * ox, curve(ox), hz_])
    w = V[head & (abs(V[:, 2] - ez) < .02) & (V[:, 0] * sg > 0) & (V[:, 1] < et[1])][:, 0]; mx = max(abs(w).max() + .003, ox + .001); fr.append(tube([a_, a_ + [sg * .002, .006, 0], [sg * mx, a_[1] + .035, hz_], [sg * mx, et[1] - .004, hz_ + .001], [sg * (mx - .002), et[1] + .020, hz_ - .012]], .0017 if HER else .0023, 6))
u = np.linspace(-1, 1, 9); hw = ex + .0015 - (.0205 if HER else .0255); fr.append(tube(np.c_[u * hw, np.full(9, fy - .001), ez + (.004 if HER else .006) + .003 * (1 - u ** 2)], .0019 if HER else .0028, 8))
rigid("frames", fr, rt("frame", base=(.50, .19, .035) if HER else (.58, .165, .018), rough=.25), "head"); rigid("lenses", le, rt("lens", base=(.035, .03, .025) if HER else (.75, .34, .03), rough=.08, alpha=.90 if HER else .42), "head")

# ---------------------------------------------------------------- hair
if HER:   # long, dark, parted just off centre, falling over the shoulders and down the back
    tc = coords(top.data); tn = nrm(top); m = tc[:, 2] > waist; GV = np.r_[DV, tc[m]]; GN = np.r_[HR.Surf(DV, DF, hx * 0 + 1).N, tn[m]]
    part = .010; hl = ez + .062 - .012 * smooth(.02, .055, abs(hx)); dens = np.where(hy < ear_y - .008, smooth(hl - .002, hl + .008, hz), smooth(ez - .045, ez - .030, hz)) * notear
    S1 = HR.Surf(DV, DF, dens); P, N = S1.sample(3500 if FAST else 5200); S1.V, S1.N, S1.tree = GV, GN, HR.cKDTree(GV); side = np.where(P[:, 0] > part, 1., -1.); front = smooth(headC[1] + .005, headC[1] - .06, P[:, 1]) * (rng.random(len(P)) < .75); lay = rng.random(len(P)); fringe = smooth(ear_y - .045, ear_y - .065, P[:, 1]) * (rng.random(len(P)) < .22)
    def comb(p, n):
        a = np.arctan2(p[:, 0], p[:, 1] - headC[1]); topn = smooth(ez + .02, ez + .085, p[:, 2]); fall = smooth(ez - .02, ez - .12, p[:, 2]); ax_ = abs(p[:, 0]); d = np.c_[side * (.95 * topn + .18 * (p[:, 1] < headC[1])), .30 * topn + .25 * (1 - fall) * (1 - front), -.35 - 1.1 * (1 - topn)]
        d[:, 0] -= np.sign(p[:, 0]) * fall * (smooth(.080, .125, ax_) * 1.1 + .10 * (1 - front) * (ax_ > .02)); d[:, 1] -= fall * front * .55 * (p[:, 1] > noseT[1] + .055); fc = (p[:, 1] < ear_y - .02) & (p[:, 2] < ez + .06); d[:, 0] += side * fc * .9 * smooth(.075, .055, abs(p[:, 0])); return d
    L = np.where(fringe > .5, rng.uniform(.13, .19, len(P)), rng.uniform(.50, .64, len(P)) * (1 - .10 * front)); S_ = HR.grow(S1, P, N, comb, L, pts=26, lift=.10, stiff=.42, minh=.003 + .017 * lay, frizz=.035, clump=420, clump_amt=.55, grav=.10)
    for k_ in range(2):   # keep the face and throat clear
        clr = (.064 + .012 * lay)[:, None] * smooth(ez + .045, ez - .01, S_[..., 2]) * (S_[..., 1] < headC[1] + .005); clr *= 1 - .35 * smooth(mouthC[2] - .12, mouthC[2] - .25, S_[..., 2]); S_[..., 0] = np.where(abs(S_[..., 0]) < clr, side[:, None] * clr, S_[..., 0]); S_[:, 1:-1] = (S_[:, :-2] + 2 * S_[:, 1:-1] + S_[:, 2:]) / 4
    wav = .006 * np.sin(np.linspace(0, 1, 26)[None] * 17 + rng.uniform(0, 6.3, (len(P), 1)) * .5) * np.linspace(0, 1, 26)[None] ** 1.5; S_[..., 0] += wav; S_ = S_[:, np.r_[0:6, 7:25:2, 25]]; STR.append(("long", S_, .0036, (.0085, .0068, .0065), .28, "CHAINS"))
else:   # short brown curls, thin and high at the front
    hl = ez + .083 + .018 * np.exp(-((abs(hx) - .042) / .015) ** 2) - .012 * smooth(.052, .066, abs(hx)); dens = np.where(hy < ear_y - .010, smooth(hl - .004, hl + .024, hz), np.where(hy < ear_y + .030, smooth(ez + .002, ez + .012, hz), smooth(ez - .075, ez - .045, hz)))
    dens = np.maximum(dens, smooth(ez - .020, ez - .008, hz) * smooth(ear_y - .020, ear_y - .012, hy) * (hy < ear_y + .012) * (abs(hx) > .05)) * notear; dens *= 1 - .45 * smooth(topz - .035, topz - .012, hz) * smooth(headC[1] + .04, headC[1] - .04, hy)
    S1 = HR.Surf(DV, DF, dens); P, N = S1.sample(8000 if FAST else 10000); tn_ = smooth(ez + .02, ez + .085, P[:, 2])
    def comb(p, n): q = p * 150; return np.c_[np.sin(q[:, 1] + 2 * np.sin(q[:, 2] * .6)) * .9 + .15, .55 * np.ones(len(p)) + .5 * np.sin(q[:, 0] * 1.1 + q[:, 2]), -.75 * (1 - smooth(ez + .03, ez + .085, p[:, 2])) + .75 * np.sin(q[:, 1] * 1.3 + q[:, 0])]
    L = (.013 + .024 * tn_) * rng.uniform(.6, 1.15, len(P)); STR.append(("hair", HR.grow(S1, P, N, comb, L, pts=8, lift=.52, stiff=.50, minh=.001 + .012 * tn_ * rng.random(len(P)), frizz=.14, clump=1100, clump_amt=.72, grav=.02),   .00110, (.105, .060, .034), .40, None))
    S2 = HR.Surf(DV, DF, dbeard.clip(0, 1) * (dlips < .1)); P, N = S2.sample(1500 if FAST else 6000); STR.append(("beard", HR.grow(S2, P, N, lambda p, n: np.tile([0, -.1, -1.], (len(p), 1)), rng.uniform(.0012, .0028, len(P)), pts=3, lift=.5, minh=.0003, frizz=.2), .00030, (.060, .036, .024), .4, None))
log("hair grown")
hm, lm = rt("hair", rough=.6, vcol=True), rt("longhair", rough=.45, vcol=True); chains = None
def ribbon(name, p, width, col, var, info):
    m, k = p.shape[:2]; t = HR.unit(np.gradient(p, axis=1)); outw = HR.unit(p - headC); long_ = info == "CHAINS"
    if long_: outw = HR.unit(np.where(p[..., 2:] < ez - .05, HR.unit((p - headC) * [1, 1, 0]), outw))
    sd = HR.unit(np.cross(t, outw + rng.normal(0, .22 if long_ else .5, (m, 1, 3)))); pr = np.linspace(1, .25, k) if not long_ else np.minimum(1, np.linspace(.45, 2.4, k)) * np.minimum(1, np.linspace(5, .25, k)); w = (width * pr * .5)[None, :, None] * (rng.uniform(.5, 1.3, (m, 1, 1)) if long_ else 1)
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
log("ribbons")

# ---------------------------------------------------------------- body: drop helpers and everything the clothes cover
bvs = [bvt(o) for o in (top, legs, shoes)]; Nb = nrm(body); hid = np.zeros(nV, bool)
for i in np.nonzero(bodyg & (V[:, 2] < mouthC[2] - .09))[0]:
    p, n = Vector(V[i]), Vector(Nb[i]); hid[i] = any(b.ray_cast(p - n * .012, n, .14)[0] is not None for b in bvs)
e = np.array([q.vertices[:] for q in me.edges]); vis = ~hid
for _ in range(2): v2 = vis.copy(); np.logical_or.at(v2, e[:, 0], vis[e[:, 1]]); np.logical_or.at(v2, e[:, 1], vis[e[:, 0]]); vis = v2
drop(body, ~(bodyg & vis)); freeze(body, 1); freeze(A["teeth"], 0); log("body verts", len(body.data.vertices))
if HER: c = coords(body.data); set_attr(body.data, "camisole", smooth(.004, -.004, c[:, 2] - (B0["clavicle.L"][2] - .085)) * (abs(c[:, 0]) < .16) * (c[:, 2] > waist))

# ---------------------------------------------------------------- materials, baked to textures
def weave(n, co, uv_scale=1500., s=.5): u = n("ShaderNodeSeparateXYZ", {0: co}).outputs; k = 2 * math.pi * uv_scale; return n.math("ADD", n.math("SINE", n.math("MULTIPLY", n.math("ADD", u[0], u[1]), k)), n.math("SINE", n.math("MULTIPLY", u[2], k)))
def fabric(kind):
    n = NT("src_" + kind); co = n.attr("rest_co", "Vector"); big = n.noise(co, 7, 6, .6); slub = n.math("ADD", n.noise(n.scale(co, (30, 30, 500)), 1, 3), n.noise(n.scale(co, (450, 450, 25)), 1, 3)); ed = n.ramp(n.attr("edge"), .30, .55)
    fold = n.noise(n.scale(co, (26, 26, 7)), 1, 4, .55); s = n("ShaderNodeSeparateXYZ", {0: co}).outputs
    if kind == "robe" or kind == "wide":
        c = n.mix(n.ramp(big, .3, .7), (.47, .285, .265), (.60, .395, .365)); c = n.mix(n.ramp(slub, .8, 1.25, 0, .35), c, (.68, .49, .455)); bump = n.bump(slub, .0006, .6, n.bump(fold, .016, .55)); seam = ed
        if kind == "robe":   # crossing front edge and collar band
            d = n.math("SUBTRACT", s[0], n.math("ADD", -.045, n.math("MULTIPLY", n.math("SUBTRACT", s[2], waist), .32))); fr = n.math("MULTIPLY", n.math("LESS_THAN", s[1], float(cen[1])), n.math("GREATER_THAN", s[2], waist - .30)); ln = n.math("ADD", n.ramp(n.math("ABSOLUTE", d), .004, .0012), n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", d, .042)), .0025, .0008), .5)); seam = n.math("MAXIMUM", seam, n.math("MULTIPLY", ln, fr))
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
        g = n.noise(co, 60, 5); lth = n.mix(n.ramp(g, .3, .7), (.42, .27, .155), (.52, .35, .215)) if HER else n.mix(n.ramp(g, .3, .7), (.060, .036, .024), (.12, .075, .050)); sole = n.ramp(s[2], .017, .014); c = n.mix(sole, lth, (.075, .045, .028) if HER else (.03, .025, .022)); c = n.mix(n.attr("sock"), c, (.03, .03, .032)); d = n.math("MULTIPLY", n.ramp(s[2], .10, 0), n.ramp(n.noise(co, 40, 6, .7), .35, .7, .1, 1)); c = n.mix(n.math("MULTIPLY", d, .5), c, (.50, .34, .20))
        cr = n("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 420}, feature="DISTANCE_TO_EDGE").outputs[0]; bump = n.bump(cr, .0004, .5); r = .6
    if kind != "shoes": d = n.math("MULTIPLY", n.ramp(s[2], .60, .25, 0, .6), n.ramp(n.noise(co, 14, 6, .7), .4, .75)); c = n.mix(n.math("MULTIPLY", d, .4), c, (.55, .40, .27))
    return n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": r, "Normal": bump}))
SK = MH / "skins/textures"; tx = SK / ("young_lightskinned_female_diffuse.png" if HER else "young_lightskinned_male_diffuse.png")
for cnd in (["middleage_asian_female", "young_asian_female"] if HER else ["middleage_caucasian_male", "middleage_lightskinned_male", "young_caucasian_male"]):
    h = sorted(SK.glob(f"{cnd}*diffuse*.png")) + sorted((MH / "skins" / cnd).glob("*diffuse*.png"))
    if h: tx = h[0]; break
log("skin texture", tx.name); smat = M.skin(tx, eyeC, *((.92, (1., .82, .65), (.36, .085, .070), .50, .30) if HER else (.98, (1., .93, .87), (.42, .19, .15), .35, .12)))
if HER:
    nt = smat.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); src = b.inputs["Base Color"].links[0].from_socket; a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "camisole"; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(a.outputs["Fac"], mx.inputs[0]); nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (.72, .66, .56, 1); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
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
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.use_denoising = False; cy.use_adaptive_sampling = False; sc.render.bake.margin = 10; cy.device = "CPU"
for q in list(sc.objects): q.hide_render = q not in (body, top, shoes)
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
    c, nn, ao = bake(o, name, "col", res, 2 if FAST else 4), bake(o, name, "nrm", res, 1 if FAST else 3), bake(o, name, "ao", res // 2, 8 if FAST else 20)
    c = c * np.clip(ao.repeat(2, 0).repeat(2, 1), .15, 1) ** (.35 if name == "skin" else .7)
    for k, v in (("col", c), ("nrm", nn)): Image.fromarray((v[::-1].clip(0, 1) * 255).round().astype(np.uint8)).save(TMP / f"{name}_{k}.jpg", quality=87)
for o, name, r in ((body, "skin", .5), (top, "suit", .92), (shoes, "shoes", .6)): o.data.materials.clear(); o.data.materials.append(rt(name, TMP / f"{name}_col.jpg", TMP / f"{name}_nrm.jpg", r)); o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
t = Image.open(next(MH.glob("teeth/teeth_base/*.png"), None) or next((MH / "teeth").rglob("*.png"))).convert("RGB").resize((512, 512)); t.save(TMP / "teeth.jpg"); te = A["teeth"]; te.data.materials.clear(); te.data.materials.append(rt("teeth", TMP / "teeth.jpg", None, .3))

# ---------------------------------------------------------------- eyes
W, Hh = 1024, 512; u, v = np.meshgrid(np.linspace(0, 1, W, False), np.linspace(0, 1, Hh)); th = v * 120
def nz(n, seed, sm):
    r = np.random.default_rng(seed); s = np.zeros_like(u)
    for k in range(n // 3, n): s += r.normal() * np.sin(2 * np.pi * k * u + r.uniform(0, 6.3) + 2.5 * v * r.normal() * sm)
    return s / s.std()
r = np.clip(np.sin(np.radians(th)) / np.sin(np.radians(22.8)), 0, 1.2); r[th > 60] = 1.2; f1, f2 = nz(90, 1, 4), nz(22, 2, 3); mix = lambda a, b, t: a * (1 - t[..., None]) + np.array(b) * t[..., None]
cA, cB, cC = ((.020, .009, .005), (.060, .026, .012), (.075, .030, .012)) if HER else ((.075, .115, .150), (.24, .32, .37), (.20, .20, .17))
c = mix(np.ones((Hh, W, 3)) * cA, cB, smooth(-1.2, 1.4, f1)); c = mix(c, cC, smooth(.70, .45, r) * smooth(-1.5, 1, f2) * .6); c = mix(c, (.012, .014, .018), smooth(.80, .99, r)); c = mix(c, (.001,) * 3, smooth(.43, .39, r)); sw = mix(np.ones((Hh, W, 3)) * [.56, .50, .45], (.44, .25, .20), smooth(30, 70, th))
t_ = smooth(20.2, 23.2, th)[..., None]; c = c * (1 - t_) + sw * t_; Image.fromarray((np.clip(c[::-1], 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(TMP / "eye.jpg", quality=92); em = rt("eye", TMP / "eye.jpg", None, .12)
na = 48; thv = np.r_[np.linspace(0, 40, 26), np.linspace(44, 120, 14)]; a = np.radians(thv); rr = R - .0004 + .0011 * np.clip(1 - (thv / 23.1) ** 2, 0, 1) ** 1.3; ph = np.linspace(0, 2 * np.pi, na + 1)
for s in "LR":
    vs = np.stack([np.outer(rr * np.sin(a) + 1e-7, np.cos(ph)), np.outer(-rr * np.cos(a), np.ones(na + 1)), np.outer(rr * np.sin(a) + 1e-7, np.sin(ph))], -1).reshape(-1, 3) + eyeC[s]; i = np.arange(len(thv) * (na + 1)).reshape(len(thv), na + 1)
    fs = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); uv = np.stack(np.broadcast_arrays((ph / (2 * np.pi))[None], (thv / 120)[:, None]), -1).reshape(-1, 2); o = mesh_obj("eye." + s, vs, fs.tolist(), uv); o.data.materials.append(em); o.parent = rig; m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig; o.vertex_groups.new(name="eye." + s).add(list(range(len(vs))), 1, "REPLACE"); EX.append(o)
for k in ("eyes", "brow"): bpy.data.objects.remove(A.pop(k))

# ---------------------------------------------------------------- relaxed stance, then export
rig.data.pose_position = "POSE"; upd()
def rot(bone, axis, deg): pb = rig.pose.bones[bone]; h_ = pb.head.copy(); pb.matrix = Matrix.Translation(h_) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h_) @ pb.matrix; upd()
def aim(bone, d): pb = rig.pose.bones[bone]; h_ = pb.head.copy(); q = (pb.tail - h_).rotation_difference(Vector(d)).to_matrix().to_4x4(); pb.matrix = Matrix.Translation(h_) @ q @ Matrix.Translation(-h_) @ pb.matrix; upd()
def curl(bone, deg): B = rig.pose.bones; pb = B[bone]; s = bone[-1]; al = (pb.tail - pb.head).normalized(); palm = al.cross(B[f"finger5-1.{s}"].head - B[f"finger2-1.{s}"].head) * (-1 if s == "L" else 1); rot(bone, al.cross(palm).normalized(), deg)
for s, sg in (("L", 1), ("R", -1)):
    rot(f"clavicle.{s}", "Y", sg * 3); rot(f"shoulder01.{s}", "Y", sg * 8); d0 = rig.pose.bones[f"lowerarm01.{s}"].head - rig.pose.bones[f"upperarm01.{s}"].head; want_ = Vector((sg * (.20 if HER else .23), .02, -1)); q = d0.rotation_difference(want_); rot(f"upperarm01.{s}", q.axis, math.degrees(q.angle))
    d = (sg * .07, -.24, -1); aim(f"lowerarm01.{s}", d); aim(f"lowerarm02.{s}", d); rot(f"lowerarm02.{s}", "Z", -sg * 18); B = rig.pose.bones; hd = B[f"finger3-1.{s}"].head - B[f"wrist.{s}"].head; q = hd.rotation_difference(Vector((sg * .02, -.16, -1))); rot(f"wrist.{s}", q.axis, math.degrees(q.angle)); rot(f"finger1-1.{s}", "X", 22); rot(f"finger1-2.{s}", "X", 6)
    for f_, base in zip("2345", (4, 9, 13, 16)):
        for j, k in zip("123", (1, 1.25, .8)): curl(f"finger{f_}-{j}.{s}", base * k)
keepers = {rig, body, top, shoes, te, *EX}
for o in list(sc.objects):
    if o not in keepers: bpy.data.objects.remove(o)
for o in keepers: o.hide_render = False
only(rig); dst = HERE / f"play/{WHO}.glb"; bpy.ops.export_scene.gltf(filepath=str(dst), export_format="GLB", export_animations=False, export_skins=True, export_rest_position_armature=False, export_image_format="AUTO", export_vertex_color="MATERIAL", export_yup=True, export_def_bones=False, export_morph=False, export_extras=True, export_all_influences=False)
bpy.ops.wm.save_as_mainfile(filepath=str(CACHE / f"{WHO}.blend"), compress=True); log("exported", dst.stat().st_size / 1e6, "MB")
