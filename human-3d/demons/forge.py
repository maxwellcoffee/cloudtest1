"""Sculpting kit for the rage, jealousy and control demon heads.

Forms are signed distance fields blended on a grid, meshed with surface nets, subdivided, then displaced and painted
per vertex. A decimated copy gets the detail baked into textures (Cycles) and is posed into shape keys.
Everything is in glTF axes: +X the viewer's right, +Y up, +Z out of the face. Metres.

Mouths and eyes are sculpted open, where there is room to model lips, lids and teeth; the resting face is that pose closed again."""
import sys, os, json, struct, io, time
import numpy as np, bpy
from scipy.spatial import cKDTree
from scipy import ndimage

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'play', 'demons'))
WORK = os.environ.get('DEMON_WORK', os.path.join(os.path.dirname(os.path.abspath(__file__)), '__pycache__')); os.makedirs(WORK, exist_ok=True)
F4 = np.float32
_t0 = time.time()
def log(*a): print(f'[{time.time()-_t0:6.1f}]', *a, flush=True)
def lerp(a, b, t): return a + (b - a) * t
def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bump(x, w): return np.exp(-(x / w) ** 2)
def rot(yaw=0, pitch=0, roll=0):
    """Degrees. yaw turns toward +X, pitch tips the nose down, roll turns the crown toward -X."""
    y, p, r = np.radians([yaw, pitch, roll]); cy, sy, cp, sp, cr, sr = np.cos(y), np.sin(y), np.cos(p), np.sin(p), np.cos(r), np.sin(r)
    return np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])

# ---------------------------------------------------------------- noise
def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.uint32) * np.uint32(374761393) + iy.astype(np.uint32) * np.uint32(668265263) + iz.astype(np.uint32) * np.uint32(1440662683) + np.uint32(seed * 1013 + 7))
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177); return h ^ (h >> np.uint32(16))
_G = np.array([[1,1,0],[-1,1,0],[1,-1,0],[-1,-1,0],[1,0,1],[-1,0,1],[1,0,-1],[-1,0,-1],[0,1,1],[0,-1,1],[0,1,-1],[0,-1,-1],[1,1,0],[-1,1,0],[0,-1,1],[0,-1,-1]], F4)
def noise(P, f=1, seed=0):
    p = P.astype(F4) * F4(f) if np.isscalar(f) else P.astype(F4) * np.asarray(f, F4); i = np.floor(p).astype(np.int32); q = p - i; u = q * q * q * (q * (q * 6 - 15) + 10); out = 0
    for dx in (0, 1):
        wx = u[:, 0] if dx else 1 - u[:, 0]
        for dy in (0, 1):
            wy = u[:, 1] if dy else 1 - u[:, 1]
            for dz in (0, 1):
                g = _G[_hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed) & 15]
                out = out + (g[:, 0] * (q[:, 0] - dx) + g[:, 1] * (q[:, 1] - dy) + g[:, 2] * (q[:, 2] - dz)) * wx * wy * (u[:, 2] if dz else 1 - u[:, 2])
    return out
def fbm(P, f=1, o=4, seed=0, gain=.5, ridged=False):
    s = 0; a = 1; n = 0
    for k in range(o):
        v = noise(P, np.asarray(f) * 2.03 ** k if not np.isscalar(f) else f * 2.03 ** k, seed + k * 17); s = s + a * ((1 - 2 * np.abs(v)) if ridged else v); n += a; a *= gain
    return s / n
_cells, _shape = {}, None   # cells only where there is surface
def worley(P, cell, seed=0, jitter=.9, scale=(1, 1, 1)):
    """Returns F1, F2, id of nearest cell, all in metres."""
    s = np.asarray(scale, F4); p = P * s; k = (cell, seed, jitter, tuple(scale))
    if k not in _cells:
        c = np.unique(np.floor((_shape * s + .6) / cell).astype(np.int64), axis=0)
        for ax in (0, 1, 2): e = np.eye(3, dtype=np.int64)[ax]; c = np.unique(np.vstack([c, c + e, c - e]), axis=0)
        for ax in (0, 1, 2) if cell > .02 else (): e = np.eye(3, dtype=np.int64)[ax]; c = np.unique(np.vstack([c, c + e, c - e]), axis=0)
        r = np.stack([_hash(c[:, 0], c[:, 1], c[:, 2], seed + 100 * q) % 65521 / 65521. for q in (1, 2, 3)], 1); pts = ((c + .5 + (r - .5) * jitter) * cell - .6).astype(F4); _cells[k] = pts, cKDTree(pts)
    pts, tree = _cells[k]; d, i = tree.query(p, 2); a, b = pts[i[:, 0]], pts[i[:, 1]]
    edge = np.abs(((p - (a + b) / 2) * (b - a)).sum(1)) / np.linalg.norm(b - a, axis=1)   # distance to the wall between two cells
    return d[:, 0], edge, i[:, 0]
def cellrand(i, seed=0): return (_hash(i, i * 0 + 3, i * 0 + 11, seed) % 10007) / 10007.
def spline(pts, n=40):
    """Catmull-Rom through points (any number of columns)."""
    p = np.asarray(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); t = np.linspace(0, len(p) - 3 - 1e-6, n); i = t.astype(int); u = (t - i)[:, None]; a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
class Curve:
    """Distance to a curve and the parameter 0..1 along it, for carving strokes."""
    def __init__(s, pts, n=160, mirror=False): s.p = spline(pts, n); s.n = n; s.m = mirror; s.t = cKDTree(s.p[:, :3])
    def __call__(s, P, far=.06):
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]] if s.m else P; d, i = s.t.query(Q, distance_upper_bound=far, workers=1); hit = np.isfinite(d); d = np.where(hit, d, far); return d, np.where(hit, i, 0) / (s.n - 1)
def stroke(P, pts, width, mirror=True, taper=.15, far=None):
    d, t = Curve(pts, mirror=mirror)(P, far or width * 4); return bump(d, width) * step(0, taper, t) * step(1, 1 - taper, t)

# ---------------------------------------------------------------- distance fields
def ell(p, r):
    r = np.asarray(r, F4); k0 = np.sqrt((p[0] / r[0]) ** 2 + (p[1] / r[1]) ** 2 + (p[2] / r[2]) ** 2); k1 = np.sqrt((p[0] / r[0] ** 2) ** 2 + (p[1] / r[1] ** 2) ** 2 + (p[2] / r[2] ** 2) ** 2); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def box(p, r, e=0):
    q = [np.abs(p[i]) - r[i] + e for i in range(3)]; return np.sqrt(sum(np.maximum(c, 0) ** 2 for c in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - e
def capsule(p, a, b, ra, rb):
    a, b = np.asarray(a, F4), np.asarray(b, F4); d = b - a; h = np.clip(sum((p[i] - a[i]) * d[i] for i in range(3)) / max(float(d @ d), 1e-12), 0, 1); return np.sqrt(sum((p[i] - a[i] - h * d[i]) ** 2 for i in range(3))) - (ra + (rb - ra) * h)
def cyl(p, r, h, e=0):   # along local y
    q0 = np.sqrt(p[0] ** 2 + p[2] ** 2) - r + e; q1 = np.abs(p[1]) - h + e; return np.sqrt(np.maximum(q0, 0) ** 2 + np.maximum(q1, 0) ** 2) + np.minimum(np.maximum(q0, q1), 0) - e
def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
class Vol:
    def __init__(s, lo, hi, h=.0035):
        s.h = h; s.lo = np.asarray(lo, float); s.n = np.ceil((np.asarray(hi) - s.lo) / h).astype(int) + 1; s.ax = [(s.lo[i] + np.arange(s.n[i]) * h).astype(F4) for i in range(3)]; s.d = np.full(s.n, .2, F4)
    def do(s, f, c=None, r=None, op='add', k=.01, sym=False):
        """f(p) -> distance on the block around centre c with half size r. sym mirrors in X."""
        if c is None: sl = [slice(None)] * 3
        else:
            r = np.broadcast_to(np.asarray(r, float), 3) + k + 2 * s.h; lo, hi = np.asarray(c) - r, np.asarray(c) + r
            if sym: hi[0] = max(abs(lo[0]), abs(hi[0])); lo[0] = -hi[0]
            sl = [slice(max(0, int((lo[i] - s.lo[i]) / s.h)), max(0, int((hi[i] - s.lo[i]) / s.h) + 2)) for i in range(3)]
        x, y, z = s.ax[0][sl[0]][:, None, None], s.ax[1][sl[1]][None, :, None], s.ax[2][sl[2]][None, None, :]
        if 0 in (x.size, y.size, z.size): return s
        d = f((np.abs(x) if sym else x, y, z)); a = s.d[tuple(sl)]
        s.d[tuple(sl)] = smin(a, d, k) if op == 'add' else -smin(-a, d, k) if op == 'sub' else -smin(-a, -d, k); return s
    def ell(s, c, r, k=.02, R=None, op='add', sym=False):
        c = np.asarray(c, float); m = None if R is None else np.linalg.inv(R).astype(F4)
        def f(p):
            q = [p[i] - F4(c[i]) for i in range(3)]
            if m is not None: q = [m[i, 0] * q[0] + m[i, 1] * q[1] + m[i, 2] * q[2] for i in range(3)]
            return ell(q, r)
        return s.do(f, c, max(np.atleast_1d(r)) if R is not None else r, op, k, sym)
    def local(s, f, c, r, R=None, k=.004, op='add', sym=False):
        """f in a frame centred at c and turned by R."""
        c = np.asarray(c, float); m = np.eye(3, dtype=F4) if R is None else np.linalg.inv(R).astype(F4)
        def g(p): q = [p[i] - F4(c[i]) for i in range(3)]; return f([m[i, 0] * q[0] + m[i, 1] * q[1] + m[i, 2] * q[2] for i in range(3)])
        return s.do(g, c, r, op, k, sym)
    def tube(s, pts, k=.008, n=14, op='add', sym=False, flat=None):
        """Rows are x y z radius. Smoothly tapered tube."""
        p = spline(pts, n); whole = [np.full((1, 1, 1), .2, F4)]
        lo, hi = (p[:, :3] - p[:, 3:]).min(0), (p[:, :3] + p[:, 3:]).max(0)
        def f(q):
            d = None
            for a, b in zip(p[:-1], p[1:]): e = capsule(q, a[:3], b[:3], a[3], b[3]); d = e if d is None else np.minimum(d, e)
            return d
        return s.do(f, (lo + hi) / 2, (hi - lo) / 2, op, k, sym)
    def cast(s, o, d, far=.45):
        """First surface hit coming in from outside along the ray o + t d. Returns t."""
        o, d = np.atleast_2d(o).astype(float), np.atleast_2d(d).astype(float); d = d / np.linalg.norm(d, axis=1)[:, None]; o = np.broadcast_to(o, d.shape); t = np.linspace(far, 0, 320); P = o[:, None] + t[None, :, None] * d[:, None]
        v = ndimage.map_coordinates(s.d, ((P - s.lo) / s.h).reshape(-1, 3).T, order=1, mode='nearest').reshape(len(d), -1) < 0; return np.where(v.any(1), t[v.argmax(1)], np.nan)
    def mesh(s, keep=1, smooth=2):
        """Surface nets."""
        d = s.d; n = d.shape; ins = d < 0
        c = sum(ins[i:n[0]-1+i, j:n[1]-1+j, k:n[2]-1+k].astype(np.int8) for i in (0, 1) for j in (0, 1) for k in (0, 1)); act = (c > 0) & (c < 8); idx = np.argwhere(act); vid = np.full(act.shape, -1, np.int32); vid[act] = np.arange(len(idx))
        co = {o: d[idx[:, 0] + o[0], idx[:, 1] + o[1], idx[:, 2] + o[2]] for o in np.ndindex(2, 2, 2)}; acc = np.zeros((len(idx), 3)); cnt = np.zeros(len(idx))
        for ax in range(3):
            for o in co:
                if o[ax]: continue
                q = list(o); q[ax] = 1; a, b = co[o], co[tuple(q)]; x = (a < 0) != (b < 0); t = np.where(x, a / np.where(x, a - b, 1), 0); v = np.tile(np.array(o, float), (len(idx), 1)); v[:, ax] = t; acc += v * x[:, None]; cnt += x
        V = s.lo + (idx + acc / cnt[:, None]) * s.h; Q = []
        for ax in range(3):
            u, w = (ax + 1) % 3, (ax + 2) % 3; sl0 = [slice(1, -1)] * 3; sl0[ax] = slice(0, -1); sl1 = list(sl0); sl1[ax] = slice(1, None); a, b = ins[tuple(sl0)], ins[tuple(sl1)]; e = np.argwhere(a != b); off = np.ones(3, int); off[ax] = 0; e = e + off; du = np.eye(3, dtype=int)[u]; dw = np.eye(3, dtype=int)[w]
            q = np.stack([vid[tuple((e - g).T)] for g in (du + dw, dw, 0 * du, du)], 1); fl = ~ins[tuple(e.T)]; q[fl] = q[fl][:, ::-1]; Q.append(q)
        F = np.vstack(Q); F = F[(F >= 0).all(1)]
        if keep:
            from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
            e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]]]); _, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V),) * 2), directed=False); cn = np.bincount(l); ok = cn[l] >= (cn.max() if keep == 1 else keep); m = np.cumsum(ok) - 1; F = m[F[ok[F[:, 0]]]]; V = V[ok]
        for lam in [.5, -.52] * smooth:
            A = np.zeros_like(V); C = np.zeros(len(V))
            for i in range(4):
                for j in (1, 3): np.add.at(A, F[:, i], V[F[:, (i + j) % 4]]); np.add.at(C, F[:, i], 1)
            V = V + lam * (A / C[:, None] - V)
        return V, F

# ---------------------------------------------------------------- faces: lids and jaws that can close
class Eye:
    """Ball at c radius R looking along yaw/pitch. Lids meet along up(x), low(x): elevations in radians for x in -1..1."""
    def __init__(s, c, R, yaw=0, pitch=0, roll=0, up=.7, low=-.5, w=.86, skew=0, lid=.008, close=.25, frame=np.eye(3)):
        s.c, s.R, s.M, s.w, s.lid, s.close = np.asarray(c, float), R, frame @ rot(yaw, pitch, roll), w, lid, close; s.um, s.lm, s.skew = up, low, skew
    def U(s, x): u = np.clip(np.abs(x / s.w - s.skew * (1 - (x / s.w) ** 2)), 0, 1); return s.mid(x) + (s.um - s.mid(x)) * (1 - u ** 2.2) ** .75
    def L(s, x): u = np.clip(np.abs(x / s.w + s.skew * (1 - (x / s.w) ** 2)), 0, 1); return s.mid(x) + (s.lm - s.mid(x)) * (1 - u ** 2.2) ** .75
    def mid(s, x): return 0 * x
    def loc(s, P): return (P - s.c) @ s.M
    def carve(s, V, k=.012, kc=.005):
        V.local(lambda p: np.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2) - (s.R + s.lid), s.c, s.R + s.lid, k=k)
        V.local(lambda p: np.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2) - s.R * 1.005, s.c, s.R, k=0, op='sub')
        def f(p):
            x = p[0] / s.R; rho = np.sqrt(p[1] ** 2 + p[2] ** 2); a = np.arctan2(p[1], p[2]); return np.maximum(np.maximum(a - s.U(x), s.L(x) - a) * rho, np.maximum((np.abs(x) - s.w) * s.R, np.maximum(-p[2] + .15 * s.R, np.maximum(s.R * .9 - np.sqrt(rho ** 2 + p[0] ** 2), np.sqrt(rho ** 2 + p[0] ** 2) - s.R - s.lid * 1.4))))
        V.local(f, s.c, s.R * 1.6, s.M, k=kc, op='sub')
    def rim(s, V, r=None, k=.0025):
        """Rolled edge along both lids, so the opening is a smooth cord and the lids overlap a little when shut. After carve()."""
        r = r or s.lid * .5; q = s.R + s.lid * .5; x = np.linspace(-.985, .985, 19) * s.w
        for f, sg in ((s.U, 1), (s.L, -1)): a = f(x) + sg * .55 * r / q; h = np.sqrt(1 - x ** 2); V.tube(np.c_[np.c_[x, h * np.sin(a), h * np.cos(a)] * q @ s.M.T + s.c, r * (.62 + .38 * np.sqrt(1 - (x / s.w) ** 2))], k=k, n=40)
        V.local(lambda p: np.sqrt(p[0] ** 2 + p[1] ** 2 + p[2] ** 2) - s.R * 1.005, s.c, s.R, k=0, op='sub')
    def shut(s, P, amt=1.):
        """Displacement that closes the lids by amt, a number or (upper, lower)."""
        up, low = np.broadcast_to(amt, 2)
        p = s.loc(P); r = np.linalg.norm(p, axis=1); x = np.clip(p[:, 0] / s.R, -1.2, 1.2); a = np.arctan2(p[:, 1], p[:, 2]); u, l = s.U(x), s.L(x); c = l + s.close * (u - l) ; e = np.abs(x) > s.w
        near = step(s.R * 1.5, s.R * 1.2, r) * step(s.R * 1.12, s.R * .8, np.abs(p[:, 0]))
        hi = (c - u) * step(1.15, 0, a - u) * up; lo = (c - l) * step(.9, 0, l - a) * low; da = np.where(a > (u + l) / 2, hi, lo) * near; ca, sa = np.cos(da), np.sin(da)
        q = np.c_[p[:, 0], p[:, 1] * ca + p[:, 2] * sa, p[:, 2] * ca - p[:, 1] * sa]; return (q - p) @ s.M.T
class Frame:
    """Sculpt in a turned local frame: same calls as Vol, coordinates local to origin c and rotation R."""
    def __init__(s, V, c, R): s.V, s.c, s.R = V, np.asarray(c, float), R
    def out(s, p): return np.asarray(p, float) @ s.R.T + s.c
    def into(s, P): return (P - s.c) @ s.R
    def do(s, f, c, r, op='add', k=.01, sym=False):
        m = s.R.T.astype(F4); r = np.broadcast_to(np.asarray(r, float), 3)
        def g(p): q = [p[i] - F4(s.c[i]) for i in range(3)]; return f([m[i, 0] * q[0] + m[i, 1] * q[1] + m[i, 2] * q[2] for i in range(3)])
        s.V.do(g, s.out(c), np.abs(s.R) @ r, op, k)
        if sym: h = lambda q: f([-q[0], q[1], q[2]]); s.do(h, np.asarray(c) * [-1, 1, 1], r, op, k)
    def ell(s, c, r, k=.02, R=None, op='add', sym=False):
        c = np.asarray(c, float); m = np.eye(3) if R is None else np.linalg.inv(R)
        def f(p): q = [p[i] - F4(c[i]) for i in range(3)]; return ell([F4(m[i, 0]) * q[0] + F4(m[i, 1]) * q[1] + F4(m[i, 2]) * q[2] for i in range(3)], r)
        s.do(f, c, max(np.atleast_1d(r)), op, k, sym)
    def tube(s, pts, k=.008, n=14, op='add', sym=False):
        p = np.asarray(pts, float)
        for sx in ((1, -1) if sym else (1,)): s.V.tube(np.c_[s.out(p[:, :3] * [sx, 1, 1]), p[:, 3]], k, n, op)
    def cast(s, o, d, far=.158): d = np.atleast_2d(d); return s.V.cast(s.out(o), d @ s.R.T, far)
def sheet(C, thick):
    """Closed thin shell round a grid of points C[u, v]; thick[u, v] is the half thickness."""
    nu, nv = C.shape[:2]; a, b = np.gradient(C, axis=0), np.gradient(C, axis=1); n = np.cross(a, b); n /= np.linalg.norm(n, axis=2)[..., None] + 1e-12; V = np.vstack([(C + n * thick[..., None]).reshape(-1, 3), (C - n * thick[..., None]).reshape(-1, 3)]); g = np.arange(nu * nv).reshape(nu, nv); q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4); m = nu * nv
    rim = np.concatenate([g[:, 0][::-1], g[0, 1:], g[1:, -1], g[-1, 1:-1][::-1]]) ; nx = np.roll(rim, -1); return V, np.vstack([q, q[:, ::-1] + m, np.c_[rim, nx, nx + m, rim + m][:, ::-1]])
def join(*vf): n = 0; V, F = [], []; [(V.append(v), F.append(f + sum(map(len, V[:-1])))) for v, f in vf]; return np.vstack(V), np.vstack(F)
class Jaw:
    """Hinge along X at (0,y,z). mid(x): elevation of the lip line; half(x): half gap, zero at the corners; turn: rotation that shuts it."""
    def __init__(s, y, z, mid, H, xc, turn=None, p=.6, s_=.7, mask=None): s.y, s.z, s.mid, s.H, s.xc, s.p, s.s = y, z, mid, H, xc, p, s_; s.turn = turn or 2 * H; s.mask = mask   # mask(P): where the skin may follow
    def half(s, x): return s.H * np.maximum(1 - (x / s.xc) ** 2, 0) ** s.p
    def ang(s, y, z): return np.arctan2(y - s.y, z - s.z), np.sqrt((y - s.y) ** 2 + (z - s.z) ** 2)
    def slot(s, deep=.05):
        def f(p): a, rho = s.ang(p[1], p[2]); return np.maximum(np.maximum((np.abs(a - s.mid(p[0])) - s.half(p[0])) * rho, np.abs(p[0]) - s.xc), deep - rho)
        return f
    def rigid(s, P, th): ca, sa = np.cos(th), np.sin(th); y, z = P[:, 1] - s.y, P[:, 2] - s.z; return np.c_[P[:, 0], s.y + y * ca + z * sa, s.z + z * ca - y * sa]
    def close(s, P, k=1.):
        """Skin follows: lips meet, corners stay put, the chin swings fully."""
        a, rho = s.ang(P[:, 1], P[:, 2]); h = s.half(P[:, 0]); m = s.mid(P[:, 0]); al = a - m; al = np.where(al > np.pi, al - 2 * np.pi, al)
        d = np.where(al >= h, 0, np.where(al > -h, h - al, s.turn - (s.turn - 2 * h) * np.exp(-np.maximum(-h - al, 0) / s.s))); d = d * step(-2.9, -1.9, np.where((a > 0) & (al < 0), -3.1, a)) * (1 if s.mask is None else s.mask(P)); th = d * k; return s.rigid(P, th)
def lips(V, J, r=.012, n=17, k=.012, out=0., up=1., low=1., inset=.98):
    """Rolls a lip along each edge of the open mouth. Returns the edge points (upper, lower)."""
    x = np.linspace(-1, 1, n) * J.xc * inset; E = []
    for sg, m in ((1, up), (-1, low)):
        a = J.mid(x) + sg * J.half(x); D = np.c_[0 * x, np.sin(a), np.cos(a)]; O = np.c_[x, 0 * x + J.y, 0 * x + J.z]; b = a + sg * .03; t = V.cast(O, np.c_[0 * x, np.sin(b), np.cos(b)]); t = np.where(np.isfinite(t), t, np.nanmin(t)); t = ndimage.gaussian_filter1d(t, 1, mode='nearest') + out - r * .55; E.append(O + D * t[:, None])
    for e, m in zip(E, (up, low)): V.tube(np.c_[e, r * m * (.6 + .4 * np.sqrt(np.maximum(1 - np.linspace(-1, 1, n) ** 2, 0)))], k=k, n=30)
    return E
def push(P, c, r, d, mirror=True):
    """Soft brush: moves a neighbourhood of c (radius r, scalar or per axis) by d."""
    out = np.zeros_like(P)
    for sx in ((1, -1) if mirror else (1,)): q = (P - np.array([c[0] * sx, c[1], c[2]])) / np.asarray(r, float); w = np.exp(-(q ** 2).sum(1) * 1.4)[:, None]; out += w * np.array([d[0] * sx, d[1], d[2]])
    return out

# ---------------------------------------------------------------- Blender side
def _obj(name, V, F, cols=None):
    F = np.asarray(F); k = F.shape[1]; me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, F4).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, k, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update(calc_edges=True)
    for n, c in (cols or {}).items(): a = me.attributes.new(n, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[c, np.ones(len(c))].astype(F4).ravel())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
def _get(me):
    V = np.empty(len(me.vertices) * 3, F4); me.vertices.foreach_get('co', V); n = len(me.polygons); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', L); return V.reshape(-1, 3).astype(float), L.reshape(n, -1) if n and len(L) % n == 0 else L
def _mod(o, kind, **kw):
    m = o.modifiers.new('m', kind); [setattr(m, k, v) for k, v in kw.items()]; me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old); return o
def subdiv(V, F, n):
    """Catmull-Clark, settled on the limit surface. Done here because the modifier needs several GB on these meshes."""
    V = np.asarray(V, float); F = np.asarray(F, np.int64)
    for _ in range(n):
        k = F.shape[1]; q = len(V); a = F.ravel(); b = np.roll(F, -1, 1).ravel(); h = np.minimum(a, b) * q + np.maximum(a, b); u, e, c = np.unique(h, return_inverse=True, return_counts=True); del h; e0, e1 = u // q, u % q; f = V[F].mean(1); mid = (V[e0] + V[e1]) / 2; add = lambda i, x, m: np.stack([np.bincount(i, x[:, d], m) for d in range(3)], 1)
        ep = (mid * 2 + add(e, np.repeat(f, k, 0), len(u))) / (2 + c)[:, None]; bd = c == 1; ep[bd] = mid[bd]; val = np.bincount(a, minlength=q)[:, None] + 1e-9; R = (add(a, mid[e], q) + add(b, mid[e], q)) / (2 * val); vp = (add(a, np.repeat(f, k, 0), q) / val + 2 * R + (val - 3) * V) / val
        i = np.r_[e0[bd], e1[bd]]
        if len(i): m = np.r_[mid[bd], mid[bd]]; w = np.bincount(i, minlength=q); z = w > 0; vp[z] = (V[z] + (add(i, m, q) / np.maximum(w, 1)[:, None])[z]) / 2
        e = e.reshape(F.shape) + q; F = np.stack([F, e, np.repeat(np.arange(len(F))[:, None] + q + len(u), k, 1), np.roll(e, 1, 1)], 2).reshape(-1, 4); V = np.vstack([vp, ep, f])
    if n:
        q = len(V); E, D, val = np.zeros((q, 3)), np.zeros((q, 3)), np.bincount(F.ravel(), minlength=q)[:, None]
        for i in range(4):
            for d in range(3): E[:, d] += np.bincount(F[:, i], V[F[:, i - 1], d] + V[F[:, i - 3], d], q) / 2; D[:, d] += np.bincount(F[:, i], V[F[:, i - 2], d], q)
        L = (val ** 2 * V + 4 * E + D) / np.maximum(val * (val + 5), 1); h = np.sort(np.stack([F.ravel(), np.roll(F, -1, 1).ravel()]), 0); h = h[0] * q + h[1]; u, c = np.unique(h, return_counts=True); o = np.zeros(q, bool); o[np.r_[u[c == 1] // q, u[c == 1] % q]] = True; V = np.where(o[:, None], V, L)
    return V, F.astype(np.int32)
def normals(V, F):
    F = np.asarray(F); T = F if F.shape[1] == 3 else np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; n = np.cross(b - a, c - a); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-20; N = np.zeros_like(V)
    for i, (p, q, r) in enumerate(((a, b, c), (b, c, a), (c, a, b))):
        u, w = q - p, r - p; an = np.arccos(np.clip((u * w).sum(1) / (np.linalg.norm(u, axis=1) * np.linalg.norm(w, axis=1) + 1e-20), -1, 1))
        for k in range(3): N[:, k] += np.bincount(T[:, i], n[:, k] * an, len(V))
    return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-20)
class Part:
    """paint(P, N) -> dict(d displacement, col rgb linear, rough, metal, glow)."""
    def __init__(s, name, V, F, paint, tris, uv=1., low=None, sub=2, K=24, soft=3, charts=None, focus=None, dense=2.6): s.focus = focus; s.dense = dense; s.sub, s.K, s.soft, s.charts = sub, K, soft, charts; s.name, s.V, s.F, s.paint, s.tris, s.uv, s.low = name, V, F, paint, tris, uv, low   # low: hand-made (V, triangles) in place of a decimated copy
    def level(s, n):
        V, F = subdiv(s.V, s.F, n) if n else (s.V, s.F); N = normals(V, F); one = np.ones(len(V), F4); global _shape; _shape = s.V.astype(F4); _cells.clear(); a = {}; C = 80000
        for i in range(0, len(V), C): b = s.paint(V[i:i + C], N[i:i + C]); m = len(V[i:i + C]); [a.setdefault(k, []).append((np.asarray(x) * np.ones((m, 3) if k == 'col' else m)).astype(F4)) for k, x in b.items()]
        a = {k: np.concatenate(x) for k, x in a.items()}; d = a.get('d', 0 * one)
        return V + N * d[:, None], F, dict(col=np.clip(a['col'], 0, 1), orm=np.c_[a['rough'] * one, a.get('metal', 0) * one, a.get('glow', 0) * one].clip(0, 1))
def scene(engine_samples=16):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = engine_samples; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2; return sc
def mat(glowcol=(1, .2, .03), glow=3., eye=False):
    m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; c = nt.nodes.new('ShaderNodeAttribute'); c.attribute_name = 'col'; o = nt.nodes.new('ShaderNodeAttribute'); o.attribute_name = 'orm'; s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(o.outputs['Color'], s.inputs[0]); nt.links.new(c.outputs['Color'], b.inputs['Base Color']); nt.links.new(s.outputs[0], b.inputs['Roughness']); nt.links.new(s.outputs[1], b.inputs['Metallic'])
    x = nt.nodes.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; x.inputs[1].default_value = glow; nt.links.new(s.outputs[2], x.inputs[0]); nt.links.new(x.outputs[0], b.inputs['Emission Strength']); b.inputs['Emission Color'].default_value = (*glowcol, 1); return m
def clear():
    for c in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.lights, bpy.data.cameras): [c.remove(x) for x in list(c)]
def preview(name, items, views=((0, 0), (40, 5), (90, 0)), size=420, spp=12, dist=1.9, glowcol=(1, .2, .03), glow=3., aim=(0, 0, 0), fov=26):
    """items: list of (V, F, cols). Quick look in Cycles."""
    clear(); sc = scene(spp); m = mat(glowcol, glow)
    if os.environ.get('CLAY'): items = [(V, F, dict(col=np.full((len(V), 3), .32), orm=np.tile([.5, 0, 0], (len(V), 1)))) for V, F, c in items]
    if os.environ.get('VIEWS'): views = [tuple(map(float, v.split(','))) for v in os.environ['VIEWS'].split()]
    for i, (V, F, c) in enumerate(items): o = _obj(f'p{i}', V, F, c); o.data.materials.append(m)
    w = bpy.data.worlds[0] if bpy.data.worlds else bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .6, .8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    from mathutils import Vector
    def light(p, e, s, c): l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = s; l.color = c; o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    light((1.3, 1.4, 1.5), 45, .5, (1, .8, .55)); light((-1.6, .5, -1.2), 30, .5, (.7, .8, 1))
    cam = bpy.data.cameras.new('c'); cam.angle = np.radians(fov); co = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(co); sc.camera = co; sc.render.resolution_x = sc.render.resolution_y = size; sc.view_settings.view_transform = 'AgX'; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; fs = []
    for i, (yaw, el) in enumerate(views):
        y, e = np.radians([yaw, el]); d = np.array([np.sin(y) * np.cos(e), np.sin(e), np.cos(y) * np.cos(e)]); z = d; x = np.cross((0, 1, 0), z); x /= np.linalg.norm(x); u = np.cross(z, x); from mathutils import Matrix
        M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, u, z, np.array(aim) + d * dist; co.matrix_world = Matrix(M.tolist()); f = f'{WORK}/{name}_{i}.png'; sc.render.filepath = f; bpy.ops.render.render(write_still=True); fs.append(f)
    from PIL import Image; im = [Image.open(f).convert('RGB') for f in fs]; S = Image.new('RGB', (size * len(im), size)); [S.paste(a, (k * size, 0)) for k, a in enumerate(im)]; S.save(f'{WORK}/{name}.png'); [os.remove(f) for f in fs]; log('preview', name)

def quick(name, items, views, size=560, width=.72, aim=(0, 0, 0), glowcol=(1, .16, .02), clay=False, ss=2, ns=4):
    """Point-splat look at the sculpt, no ray tracing: seconds instead of minutes."""
    from PIL import Image; n = size * ss; A = []
    Ps, Ns, Cs, Os = [], [], [], []
    for V, F, c in items:
        N = normals(V, F); k = F.shape[1]; g = [(a, b) for a in np.linspace(.5 / ns, 1 - .5 / ns, ns) for b in np.linspace(.5 / ns, 1 - .5 / ns, ns)] if k == 4 else [(a, b) for a in np.linspace(.05, .95, 9) for b in np.linspace(.05, .95, 9) if a + b < 1]
        for a, b in g:
            w = [(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b] if k == 4 else [1 - a - b, a, b]
            for L, X in ((Ps, V), (Ns, N), (Cs, c['col']), (Os, c['orm'])): L.append(sum(F4(w[i]) * X.astype(F4)[F[:, i]] for i in range(k)))
    P, N, C, O = map(np.vstack, (Ps, Ns, Cs, Os))
    if clay: C = C * 0 + .34; O = O * 0 + [.45, 0, 0]
    for yaw, el in views:
        y, e = np.radians([yaw, el]); z = np.array([np.sin(y) * np.cos(e), np.sin(e), np.cos(y) * np.cos(e)]); x = np.cross((0, 1, 0), z); x /= np.linalg.norm(x); u = np.cross(z, x); D = 2.2; q = P - np.array(aim); dz = q @ z; s = D / (D - dz); px = ((q @ x) * s / width + .5) * n; py = (.5 - (q @ u) * s / width) * n; ok = ((N @ z) > -.15) & (px > 0) & (px < n) & (py > 0) & (py < n); ix = py[ok].astype(int) * n + px[ok].astype(int); d = dz[ok].astype(F4); zb = np.full(n * n, -9, F4); np.maximum.at(zb, ix, d); win = d >= zb[ix] - 1e-7; id_ = np.full(n * n, -1); id_[ix[win]] = np.flatnonzero(ok)[win]
        g = id_ >= 0; i = id_[g]; dep = np.where(g, zb, -.35).reshape(n, n); occ = sum(np.clip((ndimage.uniform_filter(np.minimum(dep, .5), int(r * ss)) - dep) / t, -.3, 1) for r, t in ((7, .006), (25, .022), (70, .06))).ravel()[g]; ao = np.clip(1 - .55 * occ, .08, 1.25)
        nn = N[i] / np.linalg.norm(N[i], axis=1)[:, None]; col = 0
        for l, lc, sp in (((.65, .6, .62), (2.9, 2.35, 1.7), 1), ((-.8, .25, -.55), (1.2, 1.5, 2.0), .8), ((-.4, .1, .9), (.35, .38, .45), .3)):
            l = np.array(l) / np.linalg.norm(l); h = l + z; h /= np.linalg.norm(h); nl = np.clip(nn @ l, 0, 1)[:, None]; r = O[i, :1].clip(.12, 1); a2 = r ** 4; nh = np.clip(nn @ h, 0, 1)[:, None]; spec = a2 / (np.pi * (nh ** 2 * (a2 - 1) + 1) ** 2) * .25; F0 = lerp(.04, C[i], O[i, 1:2]); col = col + nl * np.array(lc) * (C[i] * (1 - O[i, 1:2]) / 1. + F0 * spec * 3 * sp)
        col = col * ao[:, None] + C[i] * (np.array([.42, .5, .62]) * (.6 + .4 * nn[:, 1:2])) * ao[:, None] * .9 + O[i, 2:3] * np.array(glowcol) * 2.2
        im = np.tile(np.array([.27, .3, .35]) , (n * n, 1)); col = 1.18 * col; im[g] = col / (col.max(1, keepdims=True) * .55 + 1) ; im = srgb(im * 1.05).reshape(n, n, 3).reshape(size, ss, size, ss, 3).mean((1, 3)); A.append(im)
    Image.fromarray((np.hstack(A).clip(0, 1) * 255).astype(np.uint8)).save(f'{WORK}/{name}.png'); log('quick', name)

def look(name, ps, eyes, pose=None, **k):
    """Draft view of the parts. eyes: (Eye, texture) pairs."""
    lv = int(os.environ.get('LV', 0)); it = [p.level(lv) for p in ps]
    if pose: it = [(pose(v, p.name), f, c) for p, (v, f, c) in zip(ps, it)]
    for E, tex in eyes:
        v, f, u = eyeball(E.R, nu=64, nv=60); n = len(tex); ij = (u * (n - 1)).clip(0, n - 1).astype(int); t = tex[ij[:, 1], ij[:, 0]]; it.append((v + E.c, f, dict(col=t[:, :3], orm=np.c_[0 * t[:, 0] + .13, 0 * t[:, 0], t[:, 3]])))
    if os.environ.get('AIM'): a = list(map(float, os.environ['AIM'].split(','))); k.update(aim=a[:3], width=a[3])
    vs = [tuple(map(float, v.split(','))) for v in os.environ.get('VIEWS', '0,0 40,5 90,0').split()]; quick(name + os.environ.get('TAG', ''), it, vs, clay=bool(os.environ.get('CLAY')), ns=6 if lv == 0 else 3, **k)

def charts(P, T, K, soft):
    """Cuts a mesh into about K compact patches that lie nearly flat (variational shape approximation)."""
    import heapq; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    nf = len(T); a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; n = np.cross(b - a, c - a); ar = np.linalg.norm(n, axis=1) / 2 + 1e-12; cen = (a + b + c) / 3; e = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); f = np.tile(np.arange(nf), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; m = (e[1:] == e[:-1]).all(1); A, B = f[:-1][m], f[1:][m]; G = coo_matrix((np.ones(2 * len(A)), (np.r_[A, B], np.r_[B, A])), (nf, nf)).tocsr(); G.data[:] = 1; s = n / 2
    for _ in range(soft): s = s + G @ s; s /= 1.0
    s = s / (np.linalg.norm(s, axis=1)[:, None] + 1e-20); nc, comp = connected_components(G, directed=False); lab = np.full(nf, -1); base = 0; nb = [G.indices[G.indptr[i]:G.indptr[i + 1]] for i in range(nf)]; tot = ar.sum()
    for q in range(nc):
        I = np.flatnonzero(comp == q); k = min(len(I), max(3 if len(I) > 8 else 1, int(round(K * ar[I].sum() / tot)))); scale = np.sqrt(ar[I].sum() / k); seeds = [I[0]]; d = np.full(len(I), 9e9)
        for _ in range(k): d = np.minimum(d, np.linalg.norm(cen[I] - cen[seeds[-1]], axis=1) / scale + 1.5 * (1 - s[I] @ s[seeds[-1]])); seeds.append(I[d.argmax()])
        seeds = seeds[1:]; N, C = s[seeds].copy(), cen[seeds].copy()
        for it in range(5):
            lab[I] = -1; H = [(0., int(f), j) for j, f in enumerate(seeds)]; heapq.heapify(H)
            while H:
                w, f0, j = heapq.heappop(H)
                if lab[f0] >= 0: continue
                lab[f0] = base + j
                for g in nb[f0]:
                    if lab[g] < 0: heapq.heappush(H, (1 - float(s[g] @ N[j]) + .10 * float(np.linalg.norm(cen[g] - C[j])) / scale, int(g), j))
            if it == 4: break
            for j in range(k):
                M = I[lab[I] == base + j]
                if len(M): N[j] = (s[M] * ar[M, None]).sum(0); N[j] /= np.linalg.norm(N[j]) + 1e-20; C[j] = np.average(cen[M], axis=0, weights=ar[M]); seeds[j] = M[(1 - s[M] @ N[j] + .10 * np.linalg.norm(cen[M] - C[j], axis=1) / scale).argmin()]
        base += k
    return lab
def thin(V, F, tris, focus=None, dense=2.6):
    """Collapse to a triangle count. focus(P) 0..1 marks places (lids, lips) that keep about `dense` times the vertices."""
    def cut(V, F, n, w=None, k=0):
        o = _mod(_obj('l', V, F), 'TRIANGULATE')
        for _ in range(3):
            m = len(o.data.polygons)
            if m <= n * 1.02: break
            kw = {}
            if w is not None and _ == 0: g = o.vertex_groups.new(name='w'); q = np.round(w * 10).astype(int); [g.add(np.flatnonzero(q == j).tolist(), .5 + .05 * j, 'REPLACE') for j in range(11) if (q == j).any()]; kw = dict(vertex_group='w', vertex_group_factor=k, invert_vertex_group=True)
            o = _mod(o, 'DECIMATE', ratio=n / m, **kw)
        r = _get(o.data); bpy.data.objects.remove(o); return r
    if focus is None: return cut(V, F, tris)
    V, F = cut(V, F, tris * 5); w = focus(V); goal = min(.7, w.mean() * dense); lo, hi, best = -8., 2., (9, None)
    for _ in range(7):   # find the weight that gives the wanted share
        k = (lo + hi) / 2; r = cut(V, F, tris, w, 10 ** k); s = focus(r[0]).mean(); lo, hi = (k, hi) if s < goal else (lo, k)
        if abs(s - goal) < best[0]: best = (abs(s - goal), r)
    log('focus', round(float(w.mean()), 3), '->', round(float(focus(best[1][0]).mean()), 3)); return best[1]
def owner(uv, part, n):
    """Which part each texel belongs to, spread outward past the island edges."""
    from PIL import Image, ImageDraw; im = Image.new('L', (n, n), 255); d = ImageDraw.Draw(im); [d.polygon([(float(u) * n, (1 - float(v)) * n) for u, v in t], fill=int(p)) for t, p in zip(uv, part)]
    a = np.asarray(im); i = ndimage.distance_transform_edt(a == 255, return_distances=False, return_indices=True); return a[tuple(i)]
def forge(parts, tex=1024, ao_spp=16, margin=.003, cage=.007):
    """Low mesh, uv, and baked images; one part at a time to stay small in memory. Returns dict(P, T, part, uv(per corner), img{col,nor,orm,ao})."""
    clear(); sc = scene(1); gap = 1.5; lows = []
    for p in parts:
        if p.low: v, f = p.low
        else:
            V, F, c = p.level(p.sub - 1); v, f = thin(V, F, p.tris, p.focus, p.dense); V = F = c = None
        lows.append((v, np.asarray(f))); log(p.name, 'low', len(f)); bpy.data.orphans_purge()
    n = np.cumsum([0] + [len(v) for v, _ in lows]); P = np.vstack([v for v, _ in lows]); T = np.vstack([f + n[i] for i, (_, f) in enumerate(lows)]); part = np.concatenate([np.full(len(v), i) for i, (v, _) in enumerate(lows)]); tp = part[T[:, 0]]
    if os.environ.get('UVONLY'): np.savez(f'{WORK}/uv_{parts[0].name}.npz', **{f'v{i}': a for i, (a, _) in enumerate(lows)}, **{f'f{i}': a for i, (_, a) in enumerate(lows)})
    lab, m0 = [], 0
    for p, (v, f) in zip(parts, lows): l = p.charts if p.charts is not None else charts(v, f, p.K, p.soft); lab.append(l + m0); m0 += l.max() + 1
    lab = np.concatenate(lab); log('charts', m0); k = np.array([p.uv for p in parts])[part][:, None]; X = P + np.c_[part * gap, 0 * part, 0 * part]; lo = _obj('low', X * k, T); lo.data.uv_layers.new(name='uv'); vl = bpy.context.view_layer; vl.objects.active = lo; lo.select_set(True)
    ed = np.empty(len(lo.data.edges) * 2, np.int32); lo.data.edges.foreach_get('vertices', ed); ed = np.sort(ed.reshape(-1, 2), 1); q = len(P); e = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); h = e[:, 0].astype(np.int64) * q + e[:, 1]; o = np.argsort(h); h = h[o]; same = np.r_[h[1:] == h[:-1], False]; W = X * k; area = np.linalg.norm(np.cross(W[T[:, 1]] - W[T[:, 0]], W[T[:, 2]] - W[T[:, 0]]), axis=1) / 2
    for it in range(7):   # unwrap; if charts come out squashed, use the slower solver and split what is still bad
        l3 = np.tile(lab, 3)[o]; cut = np.zeros(len(h), bool); cut[same] = l3[same] != l3[np.flatnonzero(same) + 1]; lo.data.edges.foreach_set('use_seam', np.isin(ed[:, 0].astype(np.int64) * q + ed[:, 1], h[cut])); lo.data.update()
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='MINIMUM_STRETCH' if it else 'ANGLE_BASED', fill_holes=True, iterations=20, margin=0); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
        uv = np.empty(len(lo.data.loops) * 2, F4); lo.data.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2).astype(float); m = lab.max() + 1; den = lambda: np.sqrt(np.bincount(lab, np.nan_to_num(np.abs(np.linalg.det(uv[:, 1:] - uv[:, :1])) / 2, nan=0), m) / (np.bincount(lab, area, m) + 1e-15)); dn = den(); ref = np.median(dn[dn > 0]); far = np.zeros(m); wide = np.zeros(m)
        for c in np.unique(lab): I = lab == c; far[c] = np.ptp(np.nan_to_num(uv[I], nan=9e9).reshape(-1, 2), 0).max(); wide[c] = np.linalg.norm(np.ptp(W[T[I]].reshape(-1, 3), 0))
        for c in np.flatnonzero((np.bincount(lab, minlength=m) > 0) & ((dn < ref * .4) | (dn > ref * 2.5) | (far > 3 * ref * wide) | (np.bincount(lab, ~np.isfinite(uv).all((1, 2)), m) > 0))):   # a chart the solver could not open: project it flat
            I = np.flatnonzero(lab == c); q3 = W[T[I]]; nn = np.cross(q3[:, 1] - q3[:, 0], q3[:, 2] - q3[:, 0]).sum(0); _, _, vt = np.linalg.svd(np.r_[nn[None] / (np.linalg.norm(nn) + 1e-15)]); uv[I] = (q3 - q3.mean((0, 1))) @ vt[1:].T * ref
        lo.data.uv_layers[0].data.foreach_set('uv', uv.astype(F4).ravel()); b = np.abs(np.linalg.det(uv[:, 1:] - uv[:, :1])) / 2; low = np.sqrt(b / (area + 1e-15)) < .5 * ref; tot = np.bincount(lab, area, m); bad = np.flatnonzero((np.bincount(lab, area * low, m) > .04 * tot) & (np.bincount(lab, minlength=m) > 12)); log('squashed charts', len(bad), 'area', round(float((area * low).sum() / area.sum()), 4))
        if not len(bad) or (area * low).sum() < (.01 if it else .03) * area.sum(): break
        if not it: continue
        for c in bad: I = np.flatnonzero(lab == c); lab[I] = lab.max() + 1 + charts(P, T[I], 3, 2)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin_method='FRACTION', margin=margin, rotate=True, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.empty(len(lo.data.loops) * 2, F4); lo.data.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2); log('unwrapped', round(float(np.abs(np.linalg.det(uv[:, 1:] - uv[:, :1])).sum() / 2), 2), 'filled'); assert np.abs(np.linalg.det(uv[:, 1:] - uv[:, :1])).sum() > .5, 'the unwrap failed'
    if os.environ.get('UVONLY'):
        from PIL import Image, ImageDraw; im = Image.new('RGB', (900, 900), (20, 20, 20)); dr = ImageDraw.Draw(im); C = np.random.default_rng(1).integers(60, 255, (lab.max() + 1, 3)); [dr.polygon([(float(a) * 900, (1 - float(b)) * 900) for a, b in t], fill=tuple(map(int, C[j]))) for t, j in zip(uv, lab)]; im.save(f'{WORK}/uv.png'); sys.exit()
    m = bpy.data.materials.new('bake'); m.use_nodes = True; nt = m.node_tree; ti = nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active = ti; hm = bpy.data.materials.new('hi'); hm.use_nodes = True; h = hm.node_tree; h.nodes.clear(); at = h.nodes.new('ShaderNodeAttribute'); em = h.nodes.new('ShaderNodeEmission'); ou = h.nodes.new('ShaderNodeOutputMaterial'); h.links.new(at.outputs['Color'], em.inputs[0]); h.links.new(em.outputs[0], ou.inputs[0]); own = owner(uv, tp, tex)
    bk = sc.render.bake; bk.cage_extrusion = cage; bk.max_ray_distance = cage * 3; bk.margin = 8
    def bake(kind):
        im = bpy.data.images.new('b', tex, tex, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; ti.image = im; bpy.ops.object.bake(type=kind); a = np.empty(tex * tex * 4, F4); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(tex, tex, 4)[::-1, :, :3]
    lo.data.vertices.foreach_set('co', P.astype(F4).ravel()); lo.data.update(); lo.data.materials.append(m); bk.use_selected_to_active = False; sc.cycles.samples = ao_spp; sc.world = bpy.data.worlds[0] if bpy.data.worlds else bpy.data.worlds.new('w'); sc.world.light_settings.distance = .12; img = dict(ao=bake('AO')[..., 0].copy()); sc.cycles.samples = 1; log('ao'); bpy.data.objects.remove(lo); bk.use_selected_to_active = True; img.update({i: np.zeros((tex, tex, 3), F4) for i in ('col', 'orm', 'nor')})
    for i, p in enumerate(parts):
        sel = tp == i; o = _obj('lo', lows[i][0], lows[i][1]); l = o.data.uv_layers.new(name='uv'); l.data.foreach_set('uv', uv[sel].astype(F4).ravel()); o.data.materials.append(m); V, F, c = p.level(p.sub); hi = _obj('hi', V, F, c); nf = len(F); V = F = c = None; hi.data.materials.append(hm); hi.select_set(True); o.select_set(True); vl.objects.active = o; w = own == i
        for key, kind in (('col', 'EMIT'), ('orm', 'EMIT'), ('nor', 'NORMAL')): at.attribute_name = key; img[key][w] = bake(kind)[w]
        bpy.data.objects.remove(hi); bpy.data.objects.remove(o); [bpy.data.meshes.remove(x) for x in list(bpy.data.meshes)]; log('baked', p.name, nf)
    clear(); return dict(P=P, T=T, part=part, uv=uv, img=img)

# ---------------------------------------------------------------- textures and file
def iris(n, inner, outer, ring, white, vein, pupil=.045, r=.13, slit=0, glow=.0, seed=0, veins=1., flat=False):
    """Linear rgb + glow, looking straight at the eye. r: iris radius, pupil radius (slit > 0 stretches it)."""
    y, x = np.mgrid[0:n, 0:n] / (n - 1) - .5; d = np.hypot(x, y); a = np.arctan2(y, x); f = lambda k, s, w=1.: noise(np.c_[np.cos(a).ravel() * k, np.sin(a).ravel() * k, (d * w).ravel()], 1, s).reshape(n, n); A = np.asarray
    fib = .5 + .55 * f(9, 1, 14) + .45 * f(22, 2, 8); t = np.clip((d - pupil) / (r - pupil), 0, 1); c = lerp(A(inner), A(outer), np.clip(t * 1.15 + .3 * (fib - .5), 0, 1)[..., None]) * (.45 + 1.0 * fib)[..., None]; c = lerp(c, A(ring), (step(.72, 1, t) * .9)[..., None])
    px, py = (y, x) if flat else (x, y); p = np.sqrt((px * (1 + slit)) ** 2 + (py / (1 + slit * .28)) ** 2); pu = step(pupil * 1.08, pupil * .9, p); c = c * (1 - pu)[..., None]
    q = np.c_[x.ravel(), y.ravel(), 0 * x.ravel() + seed]; v = np.exp(-(fbm(q + .03 * np.c_[noise(q, 9, 5), noise(q, 9, 6), 0 * x.ravel()], 7, 3, 7).reshape(n, n) / .012) ** 2) * step(r, .36, d) * veins; w = lerp(A(white) * (1 - .35 * step(.2, .42, d))[..., None], A(vein), (v * .8)[..., None]); w = lerp(w, A(vein), (.45 * step(.26, .46, d) * veins)[..., None]); s = step(r * .97, r * 1.05, d); return np.dstack([lerp(c, w, s[..., None]).clip(0, 1), (1 - s) * (1 - pu) * glow * (.5 + .5 * fib)])
def srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
def webp(a, q, size=None, lossless=False):
    from PIL import Image; im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); im = im.resize((size, size), Image.LANCZOS) if size and size != im.width else im; b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=6, lossless=lossless); return b.getvalue()
def eyeball(R, cornea=.09, nu=28, nv=18):
    """Pole at +Z. uv looks straight at the iris: radius .5 is the equator."""
    P, U = [[0, 0, R * (1 + cornea)]], [[.5, .5]]
    for j in range(1, nv + 1):
        a = np.pi * .62 * (j / nv) ** 1.15; r = R * (1 + cornea * np.clip(1 - (a / .62) ** 2, 0, 1) ** 1.0)
        for i in range(nu): t = 2 * np.pi * i / nu; P.append([r * np.sin(a) * np.cos(t), r * np.sin(a) * np.sin(t), r * np.cos(a)]); U.append([.5 + a / np.pi * .8 * np.cos(t), .5 - a / np.pi * .8 * np.sin(t)])
    T = [[0, 1 + i, 1 + (i + 1) % nu] for i in range(nu)]
    for j in range(nv - 1):
        for i in range(nu): a, b = 1 + j * nu + i, 1 + j * nu + (i + 1) % nu; T += [[a, a + nu, b], [b, a + nu, b + nu]]
    return np.array(P), np.array(T), np.array(U)
class Glb:
    """Small writer: positions 16 bit, normals 8 bit (KHR_mesh_quantization), WebP textures."""
    def __init__(s): s.b = bytearray(); s.g = dict(asset=dict(version='2.0', generator='forge.py'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987)], accessors=[], bufferViews=[], extensionsUsed=['KHR_mesh_quantization', 'EXT_texture_webp'], extensionsRequired=['KHR_mesh_quantization', 'EXT_texture_webp'])
    def view(s, raw, **k): s.b += b'\0' * (-len(s.b) % 4); s.g['bufferViews'].append(dict(buffer=0, byteOffset=len(s.b), byteLength=len(raw), **k)); s.b += raw; return len(s.g['bufferViews']) - 1
    def acc(s, a, ct, typ, stride=None, **k): v = s.view(a.tobytes(), **(dict(byteStride=stride, target=34962) if stride else dict(target=34963))); s.g['accessors'].append(dict(bufferView=v, componentType=ct, count=len(a), type=typ, **k)); return len(s.g['accessors']) - 1
    def pos(s, P, S): q = np.round(P / S * 32767).astype(np.int16); assert np.abs(P).max() <= S; return s.acc(np.c_[q, 0 * q[:, 0]].astype(np.int16), 5122, 'VEC3', 8, normalized=True, min=(q.min(0) / 32767).tolist(), max=(q.max(0) / 32767).tolist())
    def delta(s, D, S, unit):
        """Morph offsets. Mostly-still ones are stored sparse."""
        ct, ty, m = (5122, np.int16, 32767) if not unit else (5120, np.int8, 127); q = np.round(np.clip(D / S, -1, 1) * m).astype(ty); I = np.flatnonzero((np.abs(q) > (2 if unit else 1)).any(1)); lim = dict(min=(q.min(0) / m).tolist(), max=(q.max(0) / m).tolist())
        if not len(I): I = np.array([0])
        if len(I) > .6 * len(q): return s.acc(np.c_[q, 0 * q[:, 0]].astype(ty), ct, 'VEC3', 4 * q.itemsize, normalized=True, **lim)
        s.g['accessors'].append(dict(componentType=ct, count=len(q), type='VEC3', normalized=True, sparse=dict(count=len(I), indices=dict(bufferView=s.view(I.astype(np.uint16).tobytes()), componentType=5123), values=dict(bufferView=s.view(q[I].tobytes()))), **lim)); return len(s.g['accessors']) - 1
    def nrm(s, N): q = np.round(np.clip(N, -1, 1) * 127).astype(np.int8); return s.acc(np.c_[q, 0 * q[:, 0]].astype(np.int8), 5120, 'VEC3', 4, normalized=True)
    def texture(s, raw): s.g['images'].append(dict(bufferView=s.view(raw), mimeType='image/webp')); s.g['textures'].append(dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=len(s.g['images']) - 1)))); return len(s.g['textures']) - 1
    def material(s, **k): s.g['materials'].append(k); return len(s.g['materials']) - 1
    def mesh(s, name, P, N, UV, T, m, S=.6, morph=None, at=(0, 0, 0)):
        A = dict(POSITION=s.pos(P, S), NORMAL=s.nrm(N), TEXCOORD_0=s.acc(np.round(np.clip(UV, 0, 1) * 65535).astype(np.uint16), 5123, 'VEC2', 4, normalized=True)); pr = dict(attributes=A, indices=s.acc(T.astype(np.uint16 if len(P) < 65535 else np.uint32).ravel(), 5123 if len(P) < 65535 else 5125, 'SCALAR'), material=m); me = dict(name=name, primitives=[pr])
        if morph: pr['targets'] = [dict(POSITION=s.delta(q - P, S, False), NORMAL=s.delta(n - N, 1., True)) for q, n in morph.values()]; me['weights'] = [0] * len(morph); me['extras'] = dict(targetNames=list(morph))
        s.g['meshes'].append(me); s.g['nodes'].append(dict(name=name, mesh=len(s.g['meshes']) - 1, scale=[S] * 3, translation=list(map(float, at)))); s.g['scenes'][0]['nodes'].append(len(s.g['nodes']) - 1)
    def save(s, f):
        s.b += b'\0' * (-len(s.b) % 4); s.g['buffers'] = [dict(byteLength=len(s.b))]; j = json.dumps(s.g, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
        with open(f, 'wb') as h: h.write(struct.pack('<4sIII4s', b'glTF', 2, 28 + len(j) + len(s.b), len(j), b'JSON') + j + struct.pack('<I4s', len(s.b), b'BIN\0') + s.b)
        log('wrote', f, os.path.getsize(f) // 1024, 'KB', sum(s.g['accessors'][p['indices']]['count'] // 3 for m in s.g['meshes'] for p in m['primitives']), 'tris')
def corners(b, sel, poses):
    """Split welded vertices at uv seams for the triangles in sel. poses: dict name->positions. Returns P,N,UV,T,morph."""
    T, uv = b['T'][sel], b['uv'][sel]; c = np.c_[T.ravel(), np.round(uv.reshape(-1, 2) * 65535)].astype(np.int64); u, inv = np.unique(c, axis=0, return_inverse=True); vi = u[:, 0]; UV = u[:, 1:] / 65535.; UV = np.c_[UV[:, 0], 1 - UV[:, 1]]; N = {k: normals(p, b['T']) for k, p in poses.items()}
    base = poses['base']; return base[vi], N['base'][vi], UV, inv.reshape(-1, 3), {k: (p[vi], N[k][vi]) for k, p in poses.items() if k != 'base'}

def deliver(name, parts, pose, poses, eyes, iris_tex, eye_at=None, q=(78, 74, 78), extra=None, ao_min=0., **k):
    """Bake, pose, write play/demons/<name>.glb. Textures: colour, normal, AO/rough/metal, glow mask, eye colour, eye glow."""
    f = f'{WORK}/{name}_bake.npz'
    if os.environ.get('REUSE') and os.path.exists(f): z = np.load(f); b = dict(P=z['P'], T=z['T'], part=z['part'], uv=z['uv'], img={i: z['i_' + i] for i in ('col', 'orm', 'nor', 'ao')})
    else: b = forge(parts, **k); np.savez(f, P=b['P'], T=b['T'], part=b['part'], uv=b['uv'], **{'i_' + i: a.astype(np.float16) for i, a in b['img'].items()})
    im = b['img']; im['ao'] = np.maximum(im['ao'], ao_min); g = Glb(); sm = lambda a, n: a.reshape(n, len(a) // n, n, len(a) // n, *a.shape[2:]).mean((1, 3)) if n < len(a) else a
    tc = g.texture(webp(srgb(im['col'].astype(float)), q[0])); tn = g.texture(webp(im['nor'].astype(float), q[1])); to = g.texture(webp(sm(np.dstack([im['ao'], im['orm'][..., 0], im['orm'][..., 1]]).astype(float), 512), q[2])); tg = g.texture(webp(np.repeat(sm(im['orm'][..., 2:].astype(float), 512), 3, 2), 78))
    ei = iris_tex; ec = g.texture(webp(srgb(ei[..., :3]), 85)); eg = g.texture(webp(np.repeat(ei[..., 3:], 3, 2), 80))
    m = g.material(name='skin', pbrMetallicRoughness=dict(baseColorTexture=dict(index=tc), metallicRoughnessTexture=dict(index=to)), normalTexture=dict(index=tn), occlusionTexture=dict(index=to), emissiveTexture=dict(index=tg), emissiveFactor=[1, 1, 1]); me = g.material(name='eye', pbrMetallicRoughness=dict(baseColorTexture=dict(index=ec), metallicFactor=0, roughnessFactor=.12), emissiveTexture=dict(index=eg), emissiveFactor=[1, 1, 1])
    Ps = {i: pose(b['P'], b['part'], **p) for i, p in poses.items()}; [log(i, 'moves up to', round(float(np.abs(p - Ps['base']).max()), 3)) for i, p in Ps.items()]
    P, N, UV, T, M = corners(b, np.ones(len(b['T']), bool), Ps); log('verts', len(P)); g.mesh('head', P, N, UV, T, m, S=.62, morph=M)
    for i, E in enumerate(eyes): p, t, u = eyeball(E.R, getattr(E, 'cornea', .09)); g.mesh(f'eye{i}', p, normals(p, t), u, t, me, S=.08, at=E.c)
    if extra: extra(g, b, Ps, m)
    if eye_at: g.g['nodes'][0].setdefault('extras', {}).update(keys=list(poses), eyes=[[[round(float(v), 5) for v in eye_at(i, p)] for p in poses.values()] for i in range(len(eyes))])   # eye centres per shape key
    g.save(f'{OUT}/{name}.glb')
