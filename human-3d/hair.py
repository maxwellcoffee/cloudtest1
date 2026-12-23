"""Grows individual hair strands (as Curves) on the head in rest pose."""
from common import *
from scipy.spatial import cKDTree
rng = np.random.default_rng(7)

class Surf:
    def __init__(s, V, F, keep):
        """V verts, F triangles, keep: per-vertex density 0..1"""
        s.V, s.F = V, F
        a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = np.cross(b - a, c - a)
        s.area = np.linalg.norm(n, axis=1) / 2; vn = np.zeros_like(V)
        for k in range(3): np.add.at(vn, F[:, k], n)
        s.N = vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
        s.keep = keep; s.tree = cKDTree(V)
    def sample(s, count):
        w = s.area * s.keep[s.F].mean(1); f = s.F[rng.choice(len(s.F), count, p=w / w.sum())]
        r = rng.random((count, 2)); m = r.sum(1) > 1; r[m] = 1 - r[m]; B = np.c_[1 - r.sum(1), r][..., None]
        P = (s.V[f] * B).sum(1); N = (s.N[f] * B).sum(1); return P, unit(N)
    def push_out(s, P, minh):
        d, i = s.tree.query(P); h = ((P - s.V[i]) * s.N[i]).sum(-1)
        return P + s.N[i] * np.maximum(minh - h, 0)[..., None], s.N[i]

def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def grow(surf, P, N, direction, length, pts=8, lift=.5, stiff=.35, minh=.0006, frizz=.12, clump=0, clump_amt=.6, grav=0.):
    """March each strand from the root: starts along the normal, relaxes toward the combing direction."""
    n = len(P); out = np.empty((n, pts, 3)); out[:, 0] = P - N * .0008
    step = (length / (pts - 1))[:, None]; d = unit(N * lift + unit(direction(P, N)) * (1 - lift) + rng.normal(0, frizz, (n, 3)))
    wob = rng.normal(0, frizz, (n, 3)); x = P.copy()
    for k in range(1, pts):
        x = x + d * step; x, nn = surf.push_out(x, minh * min(k, 3) if np.isscalar(minh) else minh * min(k / 3, 1))
        out[:, k] = x; t = direction(x, nn); t = unit(t - nn * (t * nn).sum(1, keepdims=True) * .8)
        d = unit(d * (1 - stiff) + (t + wob) * stiff + np.array([0, 0, -grav]) + rng.normal(0, frizz * .25, (n, 3)))
    if clump:
        ci = rng.choice(n, clump, replace=False); _, j = cKDTree(P[ci]).query(P); lead = out[ci[j]]
        w = (np.linspace(0, 1, pts) ** 1.4)[None, :, None] * (clump_amt * rng.uniform(.4, 1, n))[:, None, None]
        off = out[:, :1] - lead[:, :1]
        out = out * (1 - w) + (lead + off * .25) * w
    return out

def curves(name, S, r0, r1, mat, bone=None, rig=None):
    n, p, _ = S.shape; cd = bpy.data.hair_curves.new(name); cd.add_curves([p] * n)
    cd.attributes["position"].data.foreach_set("vector", S.astype(np.float32).ravel())
    rr = np.broadcast_to(r0 + (r1 - r0) * np.linspace(0, 1, p) ** 1.6, (n, p)) * rng.uniform(.75, 1.2, (n, 1))
    a = cd.attributes.get("radius") or cd.attributes.new("radius", "FLOAT", "POINT")
    a.data.foreach_set("value", rr.astype(np.float32).ravel())
    cd.set_types(type="CATMULL_ROM") if hasattr(cd, "set_types") else None
    o = bpy.data.objects.new(name, cd); bpy.context.collection.objects.link(o); cd.materials.append(mat)
    if rig: attach(o, rig, bone)
    return o

def attach(o, rig, bone):
    """Parent to a bone without moving (rig must be in rest position)."""
    mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = "BONE"; o.parent_bone = bone
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone]
    from mathutils import Matrix
    o.matrix_parent_inverse = (rig.matrix_world @ pb.bone.matrix_local @ Matrix.Translation((0, pb.bone.length, 0))).inverted()
    o.matrix_basis = mw
