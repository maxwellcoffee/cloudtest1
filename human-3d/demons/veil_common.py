"""Shared tools for the shame, fear and unworthy demon heads.
Sculpting is done on numpy arrays: signed distance fields blended together and meshed with surface nets,
or warps of a CC0 anatomical base mesh. Textures are baked by evaluating 3D functions at every texel.
Everything is in glTF space: Y up, the face looks along +Z, metres."""
import bpy, bmesh, numpy as np, json, struct, io, os, glob, time
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
from mathutils.bvhtree import BVHTree
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'play', 'demons')
CACHE = os.environ.get('HUMAN_CACHE', os.path.join(HERE, '..', 'cache'))   # holds hbm/<bundle>/human_base_meshes_bundle.blend (CC0)
T0 = time.time()
def log(*a): print('%6.1fs' % (time.time() - T0), *a, flush=True)

# ---------------------------------------------------------------- maths
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def gauss(P, c, r): return np.exp(-(((P - np.asarray(c)) / np.asarray(r)) ** 2).sum(-1))
def rot(axis, a):
    x, y, z = norm(np.asarray(axis, float)); c, s = np.cos(a), np.sin(a); C = 1 - c
    return np.array([[c+x*x*C, x*y*C-z*s, x*z*C+y*s], [y*x*C+z*s, c+y*y*C, y*z*C-x*s], [z*x*C-y*s, z*y*C+x*s, c+z*z*C]])
def turn(P, w, piv, axis, a):
    """rotate points about an axis by a*w, w per point"""
    k = norm(np.asarray(axis, float)); q = P - np.asarray(piv); t = (np.asarray(w) * a)[..., None]; c, s = np.cos(t), np.sin(t)
    return np.asarray(piv) + q * c + np.cross(k, q) * s + k * (q @ k)[..., None] * (1 - c)
def rgb(h): h = h.lstrip('#'); c = np.array([int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]); return c ** 2.2
def mixc(a, b, t): return a + (np.asarray(b) - a) * np.asarray(t)[..., None]

def kept(name, reuse, f):
    """f() -> tuple of arrays, remembered between runs so that shapes can be tried without painting again"""
    p = os.path.join(CACHE, 'veil_%s.npz' % name)
    if reuse and os.path.exists(p): d = np.load(p); return tuple(d['a%d' % i] for i in range(len(d.files)))
    r = tuple(np.asarray(x, 'f') for x in f()); np.savez(p, **{'a%d' % i: x for i, x in enumerate(r)}); return r

# ---------------------------------------------------------------- noise
_r = np.random.RandomState(7); _perm = _r.permutation(4096); _g = norm(_r.normal(size=(4096, 3))).astype('f')
def noise(P, f=1., seed=0):
    P = np.asarray(P, 'f') * np.float32(f) + np.float32(seed * 17.31 + 100); I = np.floor(P).astype('i4'); F = P - I; U = F * F * F * (F * (F * 6 - 15) + 10); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _perm[(_perm[(_perm[(I[..., 0] + dx) & 4095] + I[..., 1] + dy) & 4095] + I[..., 2] + dz) & 4095]; g = _g[h]
                d = g[..., 0] * (F[..., 0] - dx) + g[..., 1] * (F[..., 1] - dy) + g[..., 2] * (F[..., 2] - dz)
                r = r + d * (U[..., 0] if dx else 1 - U[..., 0]) * (U[..., 1] if dy else 1 - U[..., 1]) * (U[..., 2] if dz else 1 - U[..., 2])
    return r * 1.6
def fbm(P, f, o=4, seed=0, g=.5): return sum(noise(P, f * 2 ** i, seed + i) * g ** i for i in range(o))
def ridge(P, f, o=4, seed=0, g=.5): return sum((1 - np.abs(noise(P, f * 2 ** i, seed + i)) * 2) * g ** i for i in range(o)) / sum(g ** i for i in range(o))
def cells(P, size, seed=0, jit=.9, k=2):
    """worley distances (sorted) and id of the nearest cell, on a jittered lattice"""
    P = np.asarray(P); lo = P.min(0) - 2 * size; n = np.ceil((P.max(0) + 2 * size - lo) / size).astype(int); r = np.random.RandomState(seed)
    G = np.stack(np.meshgrid(*[np.arange(i) for i in n], indexing='ij'), -1).reshape(-1, 3); C = lo + (G + .5 + (r.rand(len(G), 3) - .5) * jit) * size
    d, i = cKDTree(C).query(P, k=k, workers=2); return d / size, i
def edge(P, size, seed=0, jit=.9):
    d, i = cells(P, size, seed, jit); return d[:, 1] - d[:, 0], i[:, 0]

# ---------------------------------------------------------------- meshes
class Mesh:
    """V (n,3), F (m,4) quads (triangle: last index repeated), uv per corner (m,4,2)"""
    def __init__(s, V, F, uv=None): s.V = np.asarray(V, float); s.F = np.asarray(F, int); s.uv = None if uv is None else np.asarray(uv, float); s.attr = {}
    def tris(s):
        F = s.F; q = F[:, 2] != F[:, 3]; idx = np.concatenate([np.stack([np.arange(len(F))] * 3, 1), np.arange(len(F))[q][:, None].repeat(3, 1)]); c = np.concatenate([np.tile([0, 1, 2], (len(F), 1)), np.tile([0, 2, 3], (q.sum(), 1))])
        return idx, c   # face index, corner index
    def tri(s): i, c = s.tris(); return s.F[i, c]
    def normals(s, V=None):
        V = s.V if V is None else V; T = s.tri(); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; n = np.cross(b - a, c - a); N = np.zeros_like(V); [np.add.at(N, T[:, i], n) for i in range(3)]; return norm(N)
    def bl(s, name='m', V=None):
        me = bpy.data.meshes.new(name); V = s.V if V is None else V; q = s.F[:, 2] != s.F[:, 3]; n = np.where(q, 4, 3); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f').ravel())
        L = s.F[np.arange(4) < n[:, None]]; me.loops.add(len(L)); me.loops.foreach_set('vertex_index', L.astype('i')); me.polygons.add(len(n)); me.polygons.foreach_set('loop_start', (np.cumsum(n) - n).astype('i')); me.polygons.foreach_set('loop_total', n.astype('i'))
        if s.uv is not None: u = me.uv_layers.new(name='UVMap'); u.uv.foreach_set('vector', s.uv[np.arange(4) < n[:, None]].astype('f').ravel())
        me.update(calc_edges=True); return me
def from_bl(me):
    V = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', V); L = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', L); n = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('loop_total', n); st = np.empty(len(n), 'i'); me.polygons.foreach_get('loop_start', st)
    uv = None
    if len(me.uv_layers): u = np.empty(len(L) * 2, 'f'); me.uv_layers.active.uv.foreach_get('vector', u); uv = u.reshape(-1, 2)
    F = []; U = []
    k = n <= 4; c = st[k][:, None] + np.minimum(np.arange(4), n[k][:, None] - 1); F.append(L[c]); U.append(uv[c]) if uv is not None else 0
    for s0, m in zip(st[~k], n[~k]):
        for i in range(1, m - 1): c = np.array([[s0, s0 + i, s0 + i + 1, s0 + i + 1]]); F.append(L[c]); U.append(uv[c]) if uv is not None else 0
    m = Mesh(V.reshape(-1, 3), np.concatenate(F), np.concatenate(U) if uv is not None else None); fs = me.attributes.get('.sculpt_face_set')
    if fs: g = np.zeros(len(n), 'i'); fs.data.foreach_get('value', g); m.fs = np.concatenate([g[k], np.repeat(g[~k], n[~k] - 2)])
    return m
def modify(m, *mods, shapes=(), name='m'):
    """apply modifiers [(type, {props})]; shapes (vertex arrays) go through the same linear modifiers"""
    r = []
    for V in (None, *shapes):
        o = bpy.data.objects.new(name, m.bl(name, V)); bpy.context.scene.collection.objects.link(o)
        for t, p in mods:
            d = o.modifiers.new(t, t)
            for k, v in p.items(): setattr(d, k, v)
        bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); r.append(from_bl(me)); bpy.data.objects.remove(o)
    return r[0] if not shapes else (r[0], [x.V for x in r[1:]])
def subdiv(m, lv, shapes=()): return modify(m, ('SUBSURF', dict(levels=lv, render_levels=lv)), shapes=shapes)
def carry(dense, V, uv, attrs, kuv=.4):
    """attributes of points V lying on a dense triangle mesh (dict V, T, U, vuv), found by position and uv so that touching skins do not mix"""
    T = dense['T']; a, b, c = (dense['V'][T[:, i]] for i in range(3)); cen = np.c_[(a + b + c) / 3, dense['U'].mean(1) * kuv]; i = cKDTree(cen).query(np.c_[V, uv * kuv], k=8)[1]; A, B, C = a[i], b[i], c[i]; p = V[:, None]; v0, v1, v2 = B - A, C - A, p - A; d = lambda x, y: (x * y).sum(-1); d00, d01, d11, d20, d21 = d(v0, v0), d(v0, v1), d(v1, v1), d(v2, v0), d(v2, v1); den = d00 * d11 - d01 * d01 + 1e-20; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; bc = np.clip(np.stack([1 - v - w, v, w], -1), 0, 1); bc /= bc.sum(-1, keepdims=True); q = (np.stack([A, B, C], 2) * bc[..., None]).sum(2); j = np.argmin(np.linalg.norm(q - p, axis=-1), 1); r = np.arange(len(V)); t = T[i[r, j]]; bc = bc[r, j]; return {k: (x[t] * bc[:, :, None]).sum(1) for k, x in attrs.items()}
def clip(m, f, attrs):
    """cut a triangle mesh where the per-vertex field f is negative; attrs {name: (n,k)} are interpolated. m.tag marks cut edges by vertex"""
    T = m['T']; s = f[T] >= 0; c = s.sum(1); keep = T[c == 3]; uvk = m['U'][c == 3]; A = {k: [v] for k, v in attrs.items()}; n = len(f); new = {}; add = []; nt = [keep]; nu = [uvk]; ta = []; tu = []
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in new: new[k] = n + len(add); a, b = k; add.append((a, b, f[a] / (f[a] - f[b])))
        return new[k], f[i] / (f[i] - f[j])
    for q in np.nonzero((c == 1) | (c == 2))[0]:
        t = T[q]; u = m['U'][q]; r = int(np.argmax(s[q])) if c[q] == 1 else int(np.argmin(s[q])); i, j, k = t[r], t[(r + 1) % 3], t[(r + 2) % 3]; ui, uj, uk = u[r], u[(r + 1) % 3], u[(r + 2) % 3]; p, a = cut(i, j); o, b = cut(i, k); up = ui + (uj - ui) * a; uo = ui + (uk - ui) * b
        if c[q] == 1: ta.append((i, p, o)); tu.append((ui, up, uo))
        else: ta += [(p, j, k), (p, k, o)]; tu += [(up, uj, uk), (up, uk, uo)]
    if ta: nt.append(np.array(ta)); nu.append(np.array(tu))
    if add:
        a = np.array([x[0] for x in add]); b = np.array([x[1] for x in add]); w = np.array([x[2] for x in add])
        for k, v in attrs.items(): A[k].append(v[a] + (v[b] - v[a]) * w.reshape(-1, *[1] * (v.ndim - 1)))
    T = np.concatenate(nt); U = np.concatenate(nu); A = {k: np.concatenate(v) for k, v in A.items()}; used = np.unique(T); mp = np.zeros(len(next(iter(A.values()))), int); mp[used] = np.arange(len(used)); return dict(T=mp[T], U=U), {k: v[used] for k, v in A.items()}
def join(ms):
    o = 0; V = []; F = []; U = []
    for m in ms: V.append(m.V); F.append(m.F + o); U.append(m.uv if m.uv is not None else np.zeros((len(m.F), 4, 2))); o += len(m.V)
    return Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(U))
def unwrap(m, margin=.004, angle=66., weight=0.):
    me = m.bl('u'); o = bpy.data.objects.new('u', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=np.radians(angle), island_margin=margin, area_weight=weight, correct_aspect=False, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT'); r = from_bl(me); bpy.data.objects.remove(o); return r
def unwrap_labels(m, lab, margin=.003, method='ANGLE_BASED', weight=None):
    """one island per connected patch of equal face labels, scaled to its true size times weight(label)"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    v = m.V[m.F]; a3 = (np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1) + np.linalg.norm(np.cross(v[:, 2] - v[:, 0], v[:, 3] - v[:, 0]), axis=1)) / 2; lab = lab.copy()
    a = np.sort(np.stack([m.F, np.roll(m.F, -1, 1)], -1), -1).reshape(-1, 2); fid = np.repeat(np.arange(len(m.F)), 4); ok = a[:, 0] != a[:, 1]; a, fid = a[ok], fid[ok]; o = np.lexsort((a[:, 1], a[:, 0])); a, fid = a[o], fid[o]; same = (a[1:] == a[:-1]).all(1); pr = np.stack([fid[1:][same], fid[:-1][same]], 1)
    for _ in range(6):                                  # crumbs of a patch join whatever surrounds them
        g = lab[pr[:, 0]] == lab[pr[:, 1]]; n, isl = connected_components(coo_matrix((np.ones(g.sum()), pr[g].T), (len(m.F),) * 2), directed=False); A = np.bincount(isl, a3, n); small = A[isl] < a3.sum() * 8e-5; e = np.concatenate([pr[~g], pr[~g][:, ::-1]]); e = e[small[e[:, 0]] & (~small[e[:, 1]] | (A[isl[e[:, 1]]] > A[isl[e[:, 0]]]))]
        if not len(e): break
        e = e[np.argsort(A[isl[e[:, 1]]])]; to = dict(zip(isl[e[:, 0]], lab[e[:, 1]])); lab = np.array([to.get(i, l) for i, l in zip(isl, lab)])
    me = m.bl('u'); a = np.sort(np.stack([m.F, np.roll(m.F, -1, 1)], -1), -1).reshape(-1, 2); fl = np.repeat(lab, 4); fid = np.repeat(np.arange(len(m.F)), 4); ok = a[:, 0] != a[:, 1]; a, fl, fid = a[ok], fl[ok], fid[ok]; o = np.lexsort((a[:, 1], a[:, 0])); a, fl, fid = a[o], fl[o], fid[o]; same = (a[1:] == a[:-1]).all(1); eq = fl[1:] == fl[:-1]; seam = {tuple(x) for x in a[1:][same & ~eq]}; g = same & eq
    n, isl = connected_components(coo_matrix((np.ones(g.sum()), (fid[1:][g], fid[:-1][g])), (len(m.F),) * 2), directed=False)
    ev = np.empty(len(me.edges) * 2, 'i'); me.edges.foreach_get('vertices', ev); ev = np.sort(ev.reshape(-1, 2), 1); me.uv_layers.new(name='UVMap') if not len(me.uv_layers) else 0; me.edges.foreach_set('use_seam', np.array([tuple(e) in seam for e in ev])); o = bpy.data.objects.new('u', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    def ops(*f): bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); [x() for x in f]; bpy.ops.object.mode_set(mode='OBJECT')
    ops(lambda: bpy.ops.uv.unwrap(method=method, margin=margin)); r = from_bl(me); U = r.uv.copy(); q = r.F[:, 2] != r.F[:, 3]; v = r.V[r.F]; cr = lambda A, B: np.linalg.norm(np.cross(A, B), axis=-1) / 2; z = lambda x: np.concatenate([x, 0 * x[..., :1]], -1)
    a3 = cr(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]) + cr(v[:, 2] - v[:, 0], v[:, 3] - v[:, 0]); u3 = z(U); a2 = cr(u3[:, 1] - u3[:, 0], u3[:, 2] - u3[:, 0]) + cr(u3[:, 2] - u3[:, 0], u3[:, 3] - u3[:, 0]); A3 = np.bincount(isl, a3, n)[isl]; A2 = np.bincount(isl, a2, n)[isl]; junk = ((a2 > .02 * A2) & (a2 / np.maximum(A2, 1e-14) > 25 * a3 / A3)) | (a2 < 1e-13); a2 = np.where(junk, 0, a2); mid_ = np.stack([np.bincount(isl, np.where(junk, 0, U[..., i].mean(1)), n) for i in (0, 1)], 1) / np.maximum(np.bincount(isl, ~junk, n), 1)[:, None]; U[junk] = mid_[isl[junk]][:, None] + np.array([[0, 0], [1, 0], [0, 1], [0, 1]]) * 1e-5; A3 = np.bincount(isl, a3, n); A2 = np.bincount(isl, a2, n); cen = np.stack([np.bincount(isl, U[..., i].mean(1), n) for i in (0, 1)], 1) / np.bincount(isl, minlength=n)[:, None]
    wt = np.ones(n) if weight is None else np.array([weight(l) for l in np.bincount(isl, lab, n) / np.bincount(isl, minlength=n)]); k = np.sqrt(A3 / np.maximum(A2, 1e-14)) * wt; bad = (A2 < 1e-12)[isl]; U[bad] = U[bad] * 0 + np.array([[0, 0], [1, 0], [0, 1], [0, 1]]) * 1.; k[A2 < 1e-12] = np.sqrt(A3[A2 < 1e-12] + 1e-9); cen[A2 < 1e-12] = .3; k = np.minimum(k, 1e3 * np.sqrt(A3.sum())); U = (U - cen[isl][:, None]) * k[isl][:, None, None]; lim = (2.2 * np.sqrt(A3) * wt)[isl][:, None, None] + 1e-6; U = np.clip(U, -lim, lim); U = U / np.sqrt((A3 * wt ** 2).sum()) + .5
    cn = np.where(r.F[:, 2] != r.F[:, 3], 4, 3); me.uv_layers.active.uv.foreach_set('vector', U[np.arange(4) < cn[:, None]].astype('f').ravel()); me.update()
    ops(lambda: bpy.ops.uv.pack_islands(margin=margin, rotate=True, scale=True)); r = from_bl(me); bpy.data.objects.remove(o); log('islands', n); return r
def base(name, level):
    """a mesh of the CC0 Human Base Meshes bundle, (V, faces, uv, face sets), kept in a small cache"""
    p = os.path.join(CACHE, 'veil_%s_%d.npz' % (name.replace(' ', '_'), level))
    if not os.path.exists(p):
        f = glob.glob(os.path.join(CACHE, 'hbm', '*', '*.blend'))[0]
        with bpy.data.libraries.load(f) as (a, b): b.objects = [name]
        o = b.objects[0]; bpy.context.scene.collection.objects.link(o)
        for d in o.modifiers:
            if d.type == 'MULTIRES': d.levels = min(level, d.total_levels); level -= d.levels
        if level > 0: d = o.modifiers.new('s', 'SUBSURF'); d.levels = level
        bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); m = from_bl(me); bpy.data.objects.remove(o)
        m.V = np.stack([m.V[:, 0], m.V[:, 2], -m.V[:, 1]], 1); np.savez(p, V=m.V, F=m.F, uv=m.uv, fs=getattr(m, 'fs', np.zeros(len(m.F), 'i')))
    d = np.load(p); m = Mesh(d['V'], d['F'], d['uv']); m.fs = d['fs']; return m

def neighbours(m):
    from scipy.sparse import coo_matrix
    e = np.concatenate([m.F[:, [i, (i + 1) % 4]] for i in range(4)]); e = np.unique(np.sort(e[e[:, 0] != e[:, 1]], 1), axis=0); n = len(m.V); W = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); return W.multiply(1 / np.asarray(W.sum(1))).tocsr()
def spread(W, v, it, hold=None):
    """diffuse a value over the surface, so it does not leak across a gap such as the mouth"""
    v0 = v
    for _ in range(it): v = .5 * v + .5 * (W @ v); v = v if hold is None else np.where(hold if v.ndim == 1 else hold[:, None], v0, v)
    return v
def in_sets(m, sets): r = np.zeros(len(m.V), bool); r[np.unique(m.F[np.isin(m.fs, sets)])] = True; return r
def brush(P, c, r, d, both=True):
    """a soft push of the points around c by d, mirrored"""
    c = np.array(c, float); d = np.array(d, float); f = np.array([-1, 1, 1]); o = gauss(P, c, r)[:, None] * d; return o + gauss(P, c * f, r)[:, None] * d * f if both else o
def lids(P, c, r, margin, up, lo, span=(.75, .55), reach=(1.15, 1.5)):
    """turn the lids about the eye. margin(az) gives (upper, lower) elevation of the opening; up and lo are how far each closes, 1 meets the shut line"""
    q = P - c; d = np.linalg.norm(q, axis=1); az = np.arctan2(q[:, 0], q[:, 2]); el = np.arctan2(q[:, 1], np.hypot(q[:, 0], q[:, 2])); mu, ml = margin(az); shut = ml + .28 * (mu - ml); near = (1 - sm(r * reach[0], r * reach[1], d)) * (1 - sm(1.0, 1.35, np.abs(az))) * (q[:, 2] > -r * .3); wu = (1 - sm(0, span[0], el - mu)) * near; wl = (1 - sm(0, span[1], ml - el)) * near; mid = (mu + ml) / 2; a = np.where(el > mid, wu * up * (shut - mu), wl * lo * (shut - ml))
    ax = np.stack([np.cos(az), 0 * az, -np.sin(az)], 1); t = -a[:, None]; k = ax; return c + q * np.cos(t) + np.cross(k, q) * np.sin(t) + k * (q * k).sum(1, keepdims=True) * (1 - np.cos(t))
def lid_margin(P, c, deg=4):
    q = P - c; az = np.arctan2(q[:, 0], q[:, 2]); el = np.arctan2(q[:, 1], np.hypot(q[:, 0], q[:, 2])); a0, a1 = az.min(), az.max(); b = np.linspace(a0, a1, 25); x = []; u = []; l = []
    for i in range(24):
        k = (az >= b[i]) & (az <= b[i + 1])
        if k.sum() > 1: x.append((b[i] + b[i + 1]) / 2); u.append(el[k].max()); l.append(el[k].min())
    pu, pl = np.polyfit(x, u, deg), np.polyfit(x, l, deg); return lambda a: (np.polyval(pu, np.clip(a, a0, a1)), np.minimum(np.polyval(pl, np.clip(a, a0, a1)), np.polyval(pu, np.clip(a, a0, a1)) - .02))

# ---------------------------------------------------------------- distance fields
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def sd_ell(P, c, r, R=None):
    q = P - np.asarray(c); q = q if R is None else q @ R; r = np.asarray(r); k = np.linalg.norm(q / r, axis=-1); return k * (k - 1) / np.maximum(np.linalg.norm(q / r ** 2, axis=-1), 1e-9)
def sd_chain(P, pts, rad, k=0.):
    """tapered tube through points"""
    r = None; pts = np.asarray(pts, float)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(P - a - t[..., None] * ab, axis=-1) - lerp(rad[i], rad[i + 1], t); r = d if r is None else (smin(r, d, k) if k else np.minimum(r, d))
    return r
def mesh_sdf(m, k=6, r=None):
    """smooth signed distance to a dense mesh (moving least squares of its points and normals)"""
    N = m.normals(); C = m.V[m.F].mean(1); CN = norm(N[m.F].mean(1)); Q = np.concatenate([m.V, C]); QN = np.concatenate([N, CN]); T = cKDTree(Q); e = r or 1.5 * np.median(T.query(Q[::50], k=2)[0][:, 1])
    def f(P):
        d, i = T.query(P, k=k, workers=3); w = np.exp(-(d * d - d[:, :1] ** 2) / (e * e)); w /= w.sum(1, keepdims=True); s = (w * ((P[:, None] - Q[i]) * QN[i]).sum(-1)).sum(1); far = d[:, 0] > 4 * e; s[far] = np.sign(s[far]) * d[far, 0]; return s
    return f
class Field:
    """dense samples of f; f is only called near the surface"""
    def __init__(s, f, lo, hi, h, coarse=4, pad=1.0):
        s.lo = np.asarray(lo, float); s.h = h; H = h * coarse; n = np.ceil((np.asarray(hi) - s.lo) / H).astype(int) + 1; ax = [s.lo[i] + np.arange(n[i]) * H for i in range(3)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); D = f(G.reshape(-1, 3)).reshape(n)
        N = (n - 1) * coarse + 1; I = [np.arange(N[i]) / coarse for i in range(3)]; g = np.meshgrid(*I, indexing='ij'); up = ndi.map_coordinates(D.astype('f'), g, order=1, output='f'); near = np.abs(up) < H * (1.0 + pad); P = np.stack([s.lo[i] + g[i][near] * H for i in range(3)], -1); del g
        v = np.empty(len(P), 'f')
        for a in range(0, len(P), 1500000): v[a:a + 1500000] = f(P[a:a + 1500000])
        up[near] = v; s.D = up; log('field', up.shape, 'evaluated', near.sum())
        s.G = None
    @staticmethod
    def kept(path, reuse, f, lo, hi, h, coarse=4):
        if reuse and os.path.exists(path): d = np.load(path); r = Field.__new__(Field); r.lo = d['lo']; r.h = float(d['h']); r.D = d['D']; r.G = None; return r
        r = Field(f, lo, hi, h, coarse); np.savez(path, lo=r.lo, h=h, D=r.D) if reuse else 0; return r
    def at(s, P, A=None): return ndi.map_coordinates(s.D if A is None else A, ((P - s.lo) / s.h).T, order=1, mode='nearest')
    def grad(s, P):
        if s.G is None: s.S = ndi.gaussian_filter(s.D, .7); s.G = np.gradient(s.S)
        return norm(np.stack([s.at(P, g) for g in s.G], -1))
    def snap(s, P, it=4):
        for _ in range(it): P = P - s.grad(P) * np.clip(s.at(P), -s.h * 2, s.h * 2)[:, None] * .9
        return P
    def ao(s, P, N, dist=(.004, .01, .022, .045, .08), k=1.0):
        o = 0; w = 1.; W = 0
        for d in dist: o = o + w * np.clip((d - s.at(P + N * d)) / d, 0, 1); W += w; w *= .85
        return np.clip(1 - k * o / W, 0, 1)
    def mesh(s):
        """surface nets"""
        D = s.D; neg = D < 0; n = np.array(D.shape); A = (0, 1); c = [neg[i:n[0]-1+i, j:n[1]-1+j, k:n[2]-1+k] for i in A for j in A for k in A]; cnt = sum(x.astype('i1') for x in c); act = (cnt > 0) & (cnt < 8); ijk = np.argwhere(act); idx = -np.ones(act.shape, 'i4'); idx[act] = np.arange(len(ijk)); S = np.zeros((len(ijk), 3)); W = np.zeros(len(ijk))
        for ax in range(3):
            o = [a for a in range(3) if a != ax]
            for u in A:
                for v in A:
                    p = ijk.copy(); p[:, o[0]] += u; p[:, o[1]] += v; q = p.copy(); q[:, ax] += 1; a, b = D[tuple(p.T)], D[tuple(q.T)]; x = (a < 0) != (b < 0); t = a[x] / (a[x] - b[x]); r = p[x].astype(float); r[:, ax] += t; S[x] += r; W[x] += 1
        V = s.lo + S / W[:, None] * s.h; F = []
        for ax in range(3):
            o = [(ax + 1) % 3, (ax + 2) % 3]; sl = [slice(None)] * 3; sl[ax] = slice(0, -1); a = neg[tuple(sl)]; sl[ax] = slice(1, None); b = neg[tuple(sl)]; e = np.argwhere(a != b); e = e[(e[:, o[0]] > 0) & (e[:, o[1]] > 0) & (e[:, o[0]] < n[o[0]] - 1) & (e[:, o[1]] < n[o[1]] - 1)]; ins = a[tuple(e.T)]
            def at(du, dv): p = e.copy(); p[:, o[0]] -= du; p[:, o[1]] -= dv; return idx[tuple(p.T)]
            q = np.stack([at(1, 1), at(0, 1), at(0, 0), at(1, 0)], 1); q[~ins] = q[~ins][:, ::-1]; F.append(q)
        return Mesh(V, np.concatenate(F))
def largest(m, also=None):
    """the biggest connected part, and any other whose centre passes `also`"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e = np.concatenate([m.F[:, [0, 1]], m.F[:, [1, 2]], m.F[:, [2, 3]]]); n, l = connected_components(coo_matrix((np.ones(len(e)), e.T), (len(m.V),) * 2)); b = np.argmax(np.bincount(l)); k = l == b; cs = np.stack([np.bincount(l, m.V[:, i]) for i in range(3)], 1) / np.bincount(l)[:, None]; k = k | (also(cs)[l] if also else False); mp = np.cumsum(k) - 1; log('parts', n, 'kept', k.sum(), 'of', len(k)); return Mesh(m.V[k], mp[m.F[k[m.F[:, 0]]]])
def decimate(m, tris, weight=None):
    """collapse to a triangle count; weight 0..1 per vertex keeps detail where it is high"""
    me = m.bl('d'); o = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = tris / (len(m.F) * 2)
    if weight is not None:
        g = o.vertex_groups.new(name='w'); q = np.round(np.clip(1 - weight, .05, 1) * 20).astype(int)
        for i in range(21): j = np.nonzero(q == i)[0].tolist(); g.add(j, i / 20, 'REPLACE') if j else 0
        d.vertex_group = 'w'; d.vertex_group_factor = 1.
    bpy.context.view_layer.update(); r = from_bl(bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))); bpy.data.objects.remove(o); return r
def vertex_ao(V, T, P, N, rays=48, dist=.3, eps=.0015, seed=1):
    b = BVHTree.FromPolygons(V.tolist(), T.tolist()); r = np.random.RandomState(seed); u = r.rand(rays, 2); z = np.sqrt(1 - u[:, 0]); a = u[:, 1] * 6.2832; s = np.sqrt(u[:, 0]); L = np.stack([s * np.cos(a), s * np.sin(a), z], 1); o = np.empty(len(P))
    t = norm(np.cross(N, np.where(np.abs(N[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]))); bt = np.cross(N, t)
    for i in range(len(P)):
        d = L[:, :1] * t[i] + L[:, 1:2] * bt[i] + L[:, 2:] * N[i]; p = (P[i] + N[i] * eps).tolist(); h = 0
        for q in d.tolist():
            x = b.ray_cast(p, q, dist)[3]
            if x is not None: h += 1 - x / dist
        o[i] = 1 - h / rays
    return o

# ---------------------------------------------------------------- baking: rasterise the uv layout, then colour every texel with 3D functions
class Bake:
    """covered texels with interpolated attributes and the tangent frame three.js derives from uv gradients"""
    def __init__(s, m, size, N=None, pad=12):
        s.size = size; s.pad = pad; fi, c = m.tris(); T = m.F[fi, c]; U = m.uv[fi, c].copy(); U[..., 1] = 1 - U[..., 1]; X = U * size - .5; tid = -np.ones((size, size), 'i4'); bc = np.zeros((size, size, 3), 'f')
        a, b, d = X[:, 0], X[:, 1], X[:, 2]; den = (b[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (d[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]); lo = np.clip(np.floor(X.min(1)).astype(int), 0, size - 1); hi = np.clip(np.ceil(X.max(1)).astype(int), 0, size - 1)
        for i in np.nonzero(np.abs(den) > 1e-9)[0]:
            x0, y0 = lo[i]; x1, y1 = hi[i]; x = np.arange(x0, x1 + 1)[None]; y = np.arange(y0, y1 + 1)[:, None]; w1 = ((x - a[i, 0]) * (d[i, 1] - a[i, 1]) - (d[i, 0] - a[i, 0]) * (y - a[i, 1])) / den[i]; w2 = ((b[i, 0] - a[i, 0]) * (y - a[i, 1]) - (x - a[i, 0]) * (b[i, 1] - a[i, 1])) / den[i]; w0 = 1 - w1 - w2; k = (w0 > -1e-4) & (w1 > -1e-4) & (w2 > -1e-4)
            if k.any(): tid[y0:y1+1, x0:x1+1][k] = i; bc[y0:y1+1, x0:x1+1][k] = np.stack([w0, w1, w2], -1)[k]
        s.k = tid >= 0; s.t = tid[s.k]; s.b = bc[s.k]; s.T = T; s.fi = fi; N = m.normals() if N is None else N; s.P = s.lerp(m.V); s.N = norm(s.lerp(N)); s.m = m
        P = m.V[T]; e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; u1, u2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; det = u1[:, 0] * u2[:, 1] - u1[:, 1] * u2[:, 0]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]; s.dt = ((e1 * u2[:, 1:] - e2 * u1[:, 1:]) / det)[s.t]; s.db = ((e2 * u1[:, :1] - e1 * u2[:, :1]) / det)[s.t]; s.uv = np.stack(np.nonzero(s.k)[::-1], -1) / size
        n = s.N; q1 = s.dt - n * (n * s.dt).sum(-1, keepdims=True); q2 = s.db - n * (n * s.db).sum(-1, keepdims=True); cr = (np.cross(q1, q2) * n).sum(-1, keepdims=True); sg = np.sign(cr); T1 = np.cross(q2, n) * sg; B1 = np.cross(n, q1) * sg; l = np.maximum(np.linalg.norm(T1, axis=-1), np.linalg.norm(B1, axis=-1))[:, None] + 1e-12; s.TT = T1 / l; s.BB = B1 / l
        s.px = np.sqrt(np.abs((np.cross(s.dt, s.db) * n).sum(-1))) / size; log('bake', size, 'covered %.0f%%' % (100 * s.k.mean()), 'texel mm %.2f' % (np.median(s.px) * 1000))
    def lerp(s, A): A = np.asarray(A); B = A[s.T[s.t]]; return (B * (s.b if B.ndim == 2 else s.b[..., None])).sum(1)
    def image(s, v, dilate=True):
        v = np.asarray(v); v = v[:, None] if v.ndim == 1 else v; I = np.zeros((s.size, s.size, v.shape[1]), 'f'); I[s.k] = v
        if dilate:
            d, i = ndi.distance_transform_edt(~s.k, return_indices=True); I = I[i[0], i[1]]
        return I
    def tangent(s, n):
        """world normal -> tangent space"""
        a = s.TT; b = s.BB; c = s.N; M = np.stack([a, b, c], -1); M = M + np.eye(3) * 1e-7; x = np.linalg.solve(M, n[..., None])[..., 0]; x[:, 1] *= -1; x[:, 2] = np.maximum(x[:, 2], .05); return norm(x)
    def bump(s, n, h, P=None, e=None):
        """perturb world normals n by the height function h(P) in metres"""
        P = s.P if P is None else P; e = e or float(np.median(s.px)) * .8; t = norm(np.cross(n, np.where(np.abs(n[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]))); b = np.cross(n, t); a = (h(P + t * e) - h(P - t * e)) / (2 * e); c = (h(P + b * e) - h(P - b * e)) / (2 * e); return norm(n - t * a[:, None] - b * c[:, None])
def to_srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
def encode(I, srgb=False, q=86, size=None, alpha=None):
    I = np.clip(to_srgb(I) if srgb else I, 0, 1); A = (I * 255 + .5).astype('u1'); A = A if A.shape[2] == 3 else A.repeat(3, 2); im = Image.fromarray(A)
    if alpha is not None: im.putalpha(Image.fromarray((np.clip(alpha[..., 0], 0, 1) * 255 + .5).astype('u1')))
    if size and size != im.width: im = im.resize((size, size), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=6, exact=True, alpha_quality=70); return b.getvalue()

# ---------------------------------------------------------------- glb, quantised by hand (KHR_mesh_quantization + webp), read by a plain GLTFLoader
class GLB:
    def __init__(s): s.bin = bytearray(); s.j = dict(asset=dict(version='2.0', generator='veil_common.py'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], accessors=[], bufferViews=[], buffers=[], extensionsUsed=['KHR_mesh_quantization', 'EXT_texture_webp'], extensionsRequired=['KHR_mesh_quantization', 'EXT_texture_webp'])
    def view(s, b, stride=None, target=None):
        while len(s.bin) % 4: s.bin += b'\0'
        v = dict(buffer=0, byteOffset=len(s.bin), byteLength=len(b)); v.update(dict(byteStride=stride) if stride else {}); v.update(dict(target=target) if target else {}); s.bin += b; s.j['bufferViews'].append(v); return len(s.j['bufferViews']) - 1
    def acc(s, A, ct, ty, nz=False, stride=None, target=34962, mm=False):
        n, c = A.shape; w = A.dtype.itemsize * c; pad = -w % 4 if target == 34962 else 0
        if pad: A = np.concatenate([A, np.zeros((n, pad // A.dtype.itemsize), A.dtype)], 1)
        a = dict(bufferView=s.view(A.tobytes(), w + pad if target == 34962 else None, target), componentType=ct, count=n, type=ty); a.update(dict(normalized=True) if nz else {}); a.update(dict(min=A[:, :c].min(0).tolist(), max=A[:, :c].max(0).tolist()) if mm else {}); s.j['accessors'].append(a); return len(s.j['accessors']) - 1
    def tex(s, b, name): s.j['images'].append(dict(bufferView=s.view(b), mimeType='image/webp', name=name)); s.j['textures'].append(dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=len(s.j['images']) - 1)))); return len(s.j['textures']) - 1
    def mat(s, name, col=None, nrm=None, orm=None, **k):
        p = dict(metallicFactor=k.pop('metal', 1. if orm is not None else 0.), roughnessFactor=k.pop('rough', 1.)); p.update(dict(baseColorTexture=dict(index=col)) if col is not None else {}); p.update(dict(metallicRoughnessTexture=dict(index=orm)) if orm is not None else {}); p.update(dict(baseColorFactor=k.pop('factor')) if 'factor' in k else {}); m = dict(name=name, pbrMetallicRoughness=p, **k); m.update(dict(normalTexture=dict(index=nrm)) if nrm is not None else {}); m.update(dict(occlusionTexture=dict(index=orm)) if orm is not None else {}); s.j['materials'].append(m); return len(s.j['materials']) - 1
    def mesh(s, name, m, mat, shapes=None, attrs=None, pos=(0, 0, 0), normals=None, N=None, extra=None):
        """shapes {name: V}; vertices are split where the uv is"""
        fi, c = m.tris(); T = m.F[fi, c]; U = m.uv[fi, c]; key = np.concatenate([T.reshape(-1, 1), np.round(U.reshape(-1, 2) * 16384).astype(int)], 1); u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); vi = T.reshape(-1)[first]; uv = U.reshape(-1, 2)[first].copy(); uv[:, 1] = 1 - uv[:, 1]; uv = np.clip(uv, 0, 1); V = m.V; SN = N if isinstance(N, dict) else {}; N0 = SN.get('', None) if SN else N; N0 = m.normals() if N0 is None else N0; shapes = shapes or {}
        # vertex order that follows the triangles, for the gpu cache
        o = np.unique(inv, return_index=True)[1]; o = np.argsort(o); r = np.empty_like(o); r[o] = np.arange(len(o)); inv = r[inv]; vi = vi[o]; uv = uv[o]
        S = max([np.abs(V).max()] + [np.abs(W - V).max() for W in shapes.values()]) * 1.0001; q16 = lambda A: np.round(np.clip(A, -1, 1) * 32767).astype('<i2'); q8 = lambda A: np.round(np.clip(A, -1, 1) * 127).astype('i1')
        a = dict(POSITION=s.acc(q16(V[vi] / S), 5122, 'VEC3', True, mm=True), NORMAL=s.acc(q8(N0[vi]), 5120, 'VEC3', True), TEXCOORD_0=s.acc(np.round(uv * 65535).astype('<u2'), 5123, 'VEC2', True))
        for k, A in (attrs or {}).items(): a[k] = s.acc(np.asarray(A)[vi].reshape(-1, 1).astype('<f4'), 5126, 'SCALAR') if np.ndim(A) == 1 else s.acc(np.asarray(A)[vi].astype('u1'), 5121, 'VEC4')
        tg = []
        for k, W in shapes.items(): dN = SN[k] - N0 if k in SN else m.normals(W) - m.normals(); tg.append(dict(POSITION=s.acc(q16((W - V)[vi] / S), 5122, 'VEC3', True, mm=True), NORMAL=s.acc(q8(dN[vi]), 5120, 'VEC3', True)))
        I = inv.astype('<u2' if len(vi) < 65536 else '<u4').reshape(-1, 1); p = dict(attributes=a, indices=s.acc(I, 5123 if len(vi) < 65536 else 5125, 'SCALAR', target=34963), material=mat); p.update(dict(targets=tg) if tg else {}); M = dict(name=name, primitives=[p]); M.update(dict(weights=[0.] * len(tg), extras=dict(targetNames=list(shapes))) if tg else {}); s.j['meshes'].append(M); s.j['nodes'].append(dict(name=name, mesh=len(s.j['meshes']) - 1, scale=[S] * 3, translation=list(map(float, pos)), **(dict(extras=extra) if extra else {}))); s.j['scenes'][0]['nodes'].append(len(s.j['nodes']) - 1); log('mesh', name, 'tris', len(T), 'verts', len(vi)); return len(T)
    def empty(s, name, pos, **extra): s.j['nodes'].append(dict(name=name, translation=list(map(float, pos)), extras=extra)); s.j['scenes'][0]['nodes'].append(len(s.j['nodes']) - 1)
    def save(s, path):
        while len(s.bin) % 4: s.bin += b'\0'
        s.j['buffers'] = [dict(byteLength=len(s.bin))]; j = {k: v for k, v in s.j.items() if v != []}; J = json.dumps(j, separators=(',', ':')).encode(); J += b' ' * (-len(J) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<4sIIII', b'glTF', 2, 28 + len(J) + len(s.bin), len(J), 0x4E4F534A) + J + struct.pack('<II', len(s.bin), 0x004E4942) + s.bin)
        log('saved', path, os.path.getsize(path) // 1024, 'KB')

# ---------------------------------------------------------------- eyes, used by all three
def eyeball(r, n=28, rings=20, bulge=.10, iris=.55):
    """a ball looking along +Z; uv is a disc around the pupil, half of its radius for the iris (angle `iris` rad)"""
    t = np.concatenate([[0], np.linspace(.10, iris * 1.15, rings // 2), np.linspace(iris * 1.15, np.pi * .72, rings - rings // 2 + 1)[1:]]); V = [[0, 0, 1 + bulge]]; uv = [[.5, .5]]
    for a in t[1:]:
        for j in range(n):
            p = 2 * np.pi * j / n; k = 1 + bulge * (1 - sm(0, iris * 1.12, a)) ; V.append([np.sin(a) * np.cos(p) * k, np.sin(a) * np.sin(p) * k, np.cos(a) * k]); q = eye_uv(a, iris) ; uv.append([.5 + q * np.cos(p), .5 + q * np.sin(p)])
    F = [[0, 1 + j, 1 + (j + 1) % n, 1 + (j + 1) % n] for j in range(n)]
    for i in range(len(t) - 2):
        for j in range(n): a = 1 + i * n; F.append([a + j, a + n + j, a + n + (j + 1) % n, a + (j + 1) % n])
    F = np.array(F); m = Mesh(np.array(V) * r, F, np.array(uv)[F]); return m
def eye_uv(a, iris): return np.where(a < iris, .25 * a / iris, .25 + .245 * np.sqrt(np.clip((a - iris) / (2.27 - iris), 0, 1)))
def eye_texture(size, iris_a, iris_b, white, pupil=.36, veins=.5, seed=0, limbal=.75, wet=.05):
    """colour with the iris mask in alpha"""
    y, x = np.mgrid[0:size, 0:size]; x = (x + .5) / size - .5; y = .5 - (y + .5) / size; q = np.hypot(x, y); a = np.arctan2(y, x); r = q / .25; P = np.stack([np.cos(a) * 3, np.sin(a) * 3, r * .6], -1).reshape(-1, 3); sh = (size, size)
    fib = (ridge(P, 5., 3, seed) * .6 + ridge(P * [1, 1, .4], 11., 2, seed + 9) * .5).reshape(sh); cr = noise(P, 2.2, seed + 4).reshape(sh) * .12
    c = mixc(np.broadcast_to(np.asarray(iris_a, float), (*sh, 3)), iris_b, 1 - sm(.35, .8, r + cr)) * (.35 + 1.05 * np.clip(fib, 0, 1.3))[..., None]; c = c * (1 - limbal * sm(.72, 1., r))[..., None]; c = c * sm(pupil - .03, pupil + .05, r + cr * .15)[..., None]
    Q = np.stack([x, y, 0 * x], -1).reshape(-1, 3); w = noise(Q, 9., seed + 2).reshape(sh); v = np.clip(1 - np.abs(noise(Q + np.stack([noise(Q, 14., 5), noise(Q, 14., 6), 0 * Q[:, 0]], -1) * .02, 13., seed + 3).reshape(sh)) * 9, 0, 1) ** 2 * sm(.27, .47, q); v2 = np.clip(1 - np.abs(noise(Q, 34., seed + 7).reshape(sh)) * 7, 0, 1) ** 2 * sm(.3, .5, q)
    s = np.broadcast_to(np.asarray(white, float), (*sh, 3)) * (1 + .12 * w)[..., None]; s = mixc(s, s * [.95, .52, .45], np.clip(sm(.30, .5, q) * .5 * veins, 0, 1)); s = mixc(s, [.42, .03, .025], np.clip((v * .8 + v2 * .45) * veins, 0, 1)); k = sm(.965, 1.05, r); return mixc(c, s, k), 1 - k
