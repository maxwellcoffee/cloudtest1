#!/usr/bin/env python3
"""Build assets/human.glb from the CC0 MakeHuman base mesh and system assets.

  python3 tools/build_human.py <makehuman checkout>/makehuman/data <system assets dir> assets/human.glb

Steps: blend shape targets on the base mesh, fit clothes / hair / brows / lashes / eyes to
the result, hide skin under clothing, Catmull-Clark subdivide every part once, transfer
skin weights and the blink / smile / brow morphs, then write a skinned GLB in metres.
Bones have identity rest rotations, so the runtime can pose them in world axes.
"""
import json, struct, sys
from collections import defaultdict
import numpy as np
from scipy import sparse

DATA, PACK, OUT = sys.argv[1:4]
SCALE = 0.1  # decimetres -> metres
T = DATA + '/targets/'

SHAPE = {
    'macrodetails/caucasian-male-young': .50, 'macrodetails/african-male-young': .14,
    'macrodetails/asian-male-young': .14, 'macrodetails/caucasian-male-old': .22,
    'macrodetails/universal-male-young-averagemuscle-averageweight': .55,
    'macrodetails/universal-male-young-maxmuscle-averageweight': .23,
    'macrodetails/universal-male-old-averagemuscle-averageweight': .22,
    'macrodetails/height/male-young-averagemuscle-averageweight-maxheight': .18,
    'macrodetails/proportions/male-young-averagemuscle-averageweight-idealproportions': .55,
}
MORPHS = {
    'blink': {'expression/units/caucasian/eye-left-closure': 1, 'expression/units/caucasian/eye-right-closure': 1},
    'smile': {'expression/units/caucasian/mouth-corner-puller': 1},
    'browUp': {'expression/units/caucasian/eyebrows-left-up': 1, 'expression/units/caucasian/eyebrows-right-up': 1},
}
# name, mhclo, carries face morphs
PARTS = [
    ('outfit', 'clothes/male_casualsuit05/male_casualsuit05', False),
    ('shoes', 'clothes/shoes01/shoes01', False),
    ('hair', 'hair/short02/short02', False),
    ('brows', 'eyebrows/eyebrow012/eyebrow012', True),
    ('lashes', 'eyelashes/eyelashes01/eyelashes01', True),
    ('eyes', 'eyes/high-poly/high-poly', False),
]


def load_obj(path):
    v, vt, faces, group = [], [], [], ''
    for line in open(path):
        p = line.split()
        if not p: continue
        if p[0] == 'v': v.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': vt.append([float(x) for x in p[1:3]])
        elif p[0] == 'g': group = p[1]
        elif p[0] == 'f':
            c = [q.split('/') for q in p[1:]]
            faces.append((group, [int(q[0]) - 1 for q in c], [int(q[1]) - 1 for q in c]))
    return np.array(v), np.array(vt), faces


def target(name, n):
    d = np.zeros((n, 3))
    for line in open(T + name + '.target'):
        if line[0] == '#' or not line.strip(): continue
        p = line.split()
        d[int(p[0])] = [float(x) for x in p[1:4]]
    return d


def load_mhclo(path):
    rows, off, scale, hidden, mode = [], [], {}, set(), None
    for line in open(path):
        p = line.split()
        if not p or p[0][0] == '#': continue
        if p[0] in ('x_scale', 'y_scale', 'z_scale'): scale[p[0][0]] = (int(p[1]), int(p[2]), float(p[3]))
        elif p[0] == 'verts': mode = 'v'
        elif p[0] == 'delete_verts': mode = 'd'
        elif mode == 'v' and p[0].lstrip('-').isdigit():
            if len(p) == 1:
                rows.append(([int(p[0])] * 3, [1, 0, 0])); off.append([0, 0, 0])
            else:
                rows.append(([int(x) for x in p[:3]], [float(x) for x in p[3:6]]))
                off.append([float(x) for x in p[6:9]] if len(p) >= 9 else [0, 0, 0])
        elif mode == 'd':
            i = 0
            while i < len(p):
                if i + 2 < len(p) and p[i + 1] == '-':
                    hidden.update(range(int(p[i]), int(p[i + 2]) + 1)); i += 3
                else:
                    hidden.add(int(p[i])); i += 1
    return rows, np.array(off), scale, hidden


def fit_matrix(rows, n):
    r = np.repeat(np.arange(len(rows)), 3)
    return sparse.csr_matrix((np.ravel([w for _, w in rows]), (r, np.ravel([i for i, _ in rows]))), (len(rows), n))


def subdivide(n, faces, fuv, uvs):
    """One Catmull-Clark step as a linear operator, so positions, weights and morphs all share it."""
    edges, eface = {}, defaultdict(list)
    for fi, f in enumerate(faces):
        for a, b in zip(f, f[1:] + f[:1]):
            k = (min(a, b), max(a, b))
            edges.setdefault(k, len(edges)); eface[k].append(fi)
    nf, ne = len(faces), len(edges)
    R, C, W = [], [], []
    add = lambda r, c, w: (R.append(r), C.append(c), W.append(w))
    fbase, ebase = n, n + nf
    for fi, f in enumerate(faces):
        for v in f: add(fbase + fi, v, 1 / len(f))
    vf, ve, vb = defaultdict(list), defaultdict(list), defaultdict(list)
    for fi, f in enumerate(faces):
        for v in f: vf[v].append(fi)
    for k, e in edges.items():
        fs = eface[k]
        if len(fs) == 2:
            for v in k: add(ebase + e, v, .25)
            for fi in fs:
                for v in faces[fi]: add(ebase + e, v, .25 / len(faces[fi]))
        else:
            for v in k: add(ebase + e, v, .5); vb[v].append(k)
        for v in k: ve[v].append(k)
    for v in range(n):
        if v in vb:
            if len(vb[v]) == 2:
                add(v, v, .75)
                for k in vb[v]: add(v, k[0] + k[1] - v, .125)
            else: add(v, v, 1)
        elif v in vf:
            m = len(vf[v])
            add(v, v, (m - 3) / m)
            for fi in vf[v]:
                for q in faces[fi]: add(v, q, 1 / m / m / len(faces[fi]))
            for k in ve[v]:
                for q in k: add(v, q, 2 / m / m / 2)
        else: add(v, v, 1)
    S = sparse.csr_matrix((W, (R, C)), (n + nf + ne, n))
    out, ouv, newuv, seen = [], [], [list(u) for u in uvs], {}
    def mid(key, ids):
        if key not in seen: seen[key] = len(newuv); newuv.append(list(np.mean([uvs[i] for i in ids], 0)))
        return seen[key]
    for fi, (f, t) in enumerate(zip(faces, fuv)):
        m = len(f); c = mid(('f', fi), t)
        E = [ebase + edges[(min(f[i], f[(i + 1) % m]), max(f[i], f[(i + 1) % m]))] for i in range(m)]
        EU = [mid((min(t[i], t[(i + 1) % m]), max(t[i], t[(i + 1) % m])), (t[i], t[(i + 1) % m])) for i in range(m)]
        for i in range(m):
            out.append([f[i], E[i], fbase + fi, E[i - 1]]); ouv.append([t[i], EU[i], c, EU[i - 1]])
    return S, np.array(out), np.array(ouv), np.array(newuv)


def compact(faces):
    used = sorted({v for f in faces for v in f})
    m = {v: i for i, v in enumerate(used)}
    return used, [[m[v] for v in f] for f in faces]


def finish(P, Q, QU, UV, W, morphs):
    """Smooth normals on the welded surface, then split at UV seams and triangulate."""
    tri = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); tuv = np.concatenate([QU[:, [0, 1, 2]], QU[:, [0, 2, 3]]])
    fn = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    N = np.zeros_like(P)
    for i in range(3): np.add.at(N, tri[:, i], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    pairs, inv = np.unique(np.stack([tri.ravel(), tuv.ravel()], 1), axis=0, return_inverse=True)
    v, t = pairs[:, 0], pairs[:, 1]
    top = np.argsort(-W[v], axis=1)[:, :4]
    w = np.take_along_axis(W[v], top, 1); w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    uv = UV[t].copy(); uv[:, 1] = 1 - uv[:, 1]
    return dict(p=P[v], n=N[v], uv=uv, j=np.where(w > 0, top, 0), w=w, m={k: d[v] for k, d in morphs.items()}, i=inv.reshape(-1))


# ---- body -------------------------------------------------------------------------------
V, VT, F = load_obj(DATA + '/3dobjs/base.obj')
n = len(V)
for name, k in SHAPE.items(): V = V + k * target(name, n)
D = {m: sum(k * target(t, n) for t, k in d.items()) for m, d in MORPHS.items()}

rig = json.load(open(DATA + '/rigs/default.mhskel')); wj = json.load(open(DATA + '/rigs/default_weights.mhw'))['weights']
def ancestors_first(b):
    p = rig['bones'][b]['parent']
    return (ancestors_first(p) if p else []) + [b]
keep = []
drop = ('oculi', 'orbicularis', 'temporalis', 'levator', 'risorius', 'oris', 'special', 'tongue', 'breast', 'toe2', 'toe3', 'toe4', 'toe5')
for b in rig['bones']:
    for a in ancestors_first(b):
        if a not in keep and not a.startswith(drop): keep.append(a)
bone_id = {b: i for i, b in enumerate(keep)}
def owner(b):
    while b not in bone_id: b = rig['bones'][b]['parent']
    return bone_id[b]
W = np.zeros((n, len(keep)))
for b, lst in wj.items():
    for i, w in lst: W[i, owner(b)] += w
joint = lambda name: V[rig['joints'][name]].mean(0)
head = np.array([joint(rig['bones'][b]['head']) for b in keep]); tail = np.array([joint(rig['bones'][b]['tail']) for b in keep])

hidden, meshes, fitted = set(), {}, []
for name, path, face in PARTS:
    rows, off, scale, hid = load_mhclo(f'{PACK}/{path}.mhclo')
    s = np.array([abs(V[scale[a][0], i] - V[scale[a][1], i]) / scale[a][2] if a in scale else 1 for i, a in enumerate('xyz')])
    M = fit_matrix(rows, n)
    _, vt, of = load_obj(f'{PACK}/{path}.obj')
    fitted.append((name, M @ V + off * s, M @ W, {k: M @ d for k, d in D.items()} if face else {}, vt, of))
    if name in ('outfit', 'shoes'): hidden |= hid

ground = min(p[:, 1].min() for nm, p, *_ in fitted if nm == 'shoes')
origin = np.array([0, ground, 0])

def build(name, P, Wt, mor, uv, faces, fuv, levels=1):
    used, faces = compact(faces)
    P, Wt, mor = P[used], Wt[used], {k: d[used] for k, d in mor.items()}
    faces = [list(f) for f in faces]
    for _ in range(levels):
        S, q, qu, uv = subdivide(len(P), faces, fuv, uv)
        P, Wt, mor = S @ P, S @ Wt, {k: S @ d for k, d in mor.items()}
        faces, fuv = q.tolist(), qu.tolist()
    m = finish((P - origin) * SCALE, np.array(faces), np.array(fuv), uv, Wt, {k: d * SCALE for k, d in mor.items()})
    meshes[name] = m
    print(f'{name:8s} {len(m["p"]):6d} verts {len(m["i"]) // 3:6d} tris')

bf = [(f, t) for g, f, t in F if g == 'body' and not all(v in hidden for v in f)]
build('skin', V, W, D, VT, [f for f, _ in bf], [t for _, t in bf])
for name, P, Wt, mor, vt, of in fitted:
    build(name, P, Wt, mor, vt, [f for _, f, _ in of], [t for _, _, t in of])

# ---- glb --------------------------------------------------------------------------------
blob, views, acc = bytearray(), [], []
def put(a, kind, target=None, mm=False):
    a = np.ascontiguousarray(a)
    while len(blob) % 4: blob.append(0)
    views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, **({'target': target} if target else {})})
    blob.extend(a.tobytes())
    c = {'f': 5126, 'H': 5123, 'I': 5125, 'B': 5121}[a.dtype.char if a.dtype.char != 'd' else 'f']
    acc.append({'bufferView': len(views) - 1, 'componentType': c, 'count': len(a), 'type': kind,
                **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if mm else {})})
    return len(acc) - 1

f32 = lambda a: np.asarray(a, np.float32)
hp, tp = (head - origin) * SCALE, (tail - origin) * SCALE
nodes = []
for i, b in enumerate(keep):
    p = rig['bones'][b]['parent']; p = owner(p) if p else None
    nodes.append({'name': b.replace('.', '_'), 'translation': (hp[i] - (hp[p] if p is not None else 0)).tolist(),
                  'extras': {'tail': (tp[i] - hp[i]).round(5).tolist()}})
    if p is not None: nodes[p].setdefault('children', []).append(i)
ibm = np.tile(np.eye(4), (len(keep), 1, 1)); ibm[:, 3, :3] = -hp
gl = {'asset': {'version': '2.0', 'generator': 'build_human.py', 'copyright': 'CC0 - MakeHuman'}, 'meshes': [], 'materials': [],
      'skins': [{'joints': list(range(len(keep))), 'skeleton': 0, 'inverseBindMatrices': put(f32(ibm).reshape(-1, 16), 'MAT4')}]}
roots = [0]
for name, m in meshes.items():
    at = {'POSITION': put(f32(m['p']), 'VEC3', 34962, True), 'NORMAL': put(f32(m['n']), 'VEC3', 34962), 'TEXCOORD_0': put(f32(m['uv']), 'VEC2', 34962),
          'JOINTS_0': put(m['j'].astype(np.uint8), 'VEC4', 34962), 'WEIGHTS_0': put(f32(m['w']), 'VEC4', 34962)}
    prim = {'attributes': at, 'indices': put(m['i'].astype(np.uint32), 'SCALAR', 34963), 'material': len(gl['materials'])}
    mesh = {'name': name, 'primitives': [prim]}
    if m['m']:
        prim['targets'] = [{'POSITION': put(f32(d), 'VEC3', 34962, True)} for d in m['m'].values()]
        mesh['weights'] = [0] * len(m['m']); mesh['extras'] = {'targetNames': list(m['m'])}
    gl['materials'].append({'name': name}); gl['meshes'].append(mesh)
    roots.append(len(nodes)); nodes.append({'name': name, 'mesh': len(gl['meshes']) - 1, 'skin': 0})
while len(blob) % 4: blob.append(0)
gl.update(nodes=nodes, scenes=[{'nodes': roots}], scene=0, bufferViews=views, accessors=acc, buffers=[{'byteLength': len(blob)}])
js = json.dumps(gl, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
with open(OUT, 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + blob)
print(OUT, f'{(28 + len(js) + len(blob)) / 1e6:.2f} MB; height {(max(m["p"][:, 1].max() for m in meshes.values())):.2f} m; {len(keep)} bones')
