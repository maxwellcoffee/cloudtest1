"""The narrow dark line under things that stand on a table, shelf or counter. The light bake sees surfaces every two to three centimetres, or only at their corners, so a cup on a table had no
shadow at all. Here the shape of everything on a support is drawn in millimetres and the open sky above each point of the support is worked out from it: tight and dark at the edge, gone after a hand's width,
a little longer on the side away from the window. The result is one grey picture per room, laid over the supports as thin sheets that multiply (play/house/contact.js).

    from contact import contact
    contact([("table", TOP, x0, x1, z0, z1), ...], window=(0, 1), skip=("open_book",))        # right before finish()

window: the direction (x, z) towards the light. Things marked with ix() get a sheet of their own, because they can be picked up: contact_<name>. skip: hidden things. static=(..): ix things that never move away."""
import math
import bpy, bmesh
import numpy as np
from scipy.ndimage import gaussian_filter, minimum_filter, maximum_filter
from kit import P, image, log
RES, REACH = .0025, .14

def tris(o):
    me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles)
    if not n: return None
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1); t = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); return v[t.reshape(-1, 3)]
def points(T, step):      # points on every triangle, closer together than one pixel
    e = np.stack([np.linalg.norm(T[:, a] - T[:, b], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))], 1).max(1); n = np.clip(np.ceil(e / step), 1, 700).astype(int); out = []
    for k in np.unique(n): i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij"); ok = i + j <= k; a, b = i[ok] / k, j[ok] / k; w = np.stack([a, b, 1 - a - b], 1); q = T[n == k]; out += [np.einsum("wk,tkc->twc", w, q[s:s + 4000]).reshape(-1, 3) for s in range(0, len(q), 4000)]
    return np.concatenate(out)
def opening(lo, hi, wx, wz):
    """share of the light above each pixel that nothing standing near it takes away. lo, hi: underside and top of what stands there, inf / -inf where nothing does"""
    h, w = lo.shape; seen = np.zeros((h, w), np.float32); tot = 0; R = np.unique(np.round(np.geomspace(1, REACH / RES, 13)).astype(int)); pad = R[-1] + 1; L, H = (np.pad(a, pad, constant_values=c) for a, c in ((lo, np.inf), (hi, -np.inf)))
    for k in range(20):
        a = 2 * math.pi * (k + .5) / 20; dx, dz = math.cos(a), math.sin(a); g = 1 + .85 * (dx * wx + dz * wz); tot += g; b = np.zeros((h, w), np.float32)
        for r in R:
            i, j = pad + round(dz * r), pad + round(dx * r); l, u = L[i:i + h, j:j + w], H[i:i + h, j:j + w]; d = max(r - .5, .6) * RES; fade = 1 - (r * RES / REACH) ** 2; ok = u > -1
            q = np.where(ok, (u / np.hypot(np.where(ok, u, 0), d)) ** 2 * np.sign(np.maximum(u, 0)) - (np.where(ok, l, 0) / np.hypot(np.where(ok, l, 0), d)) ** 2, 0); np.maximum(b, np.nan_to_num(q) * fade, out=b)
        seen += g * b
    return 1 - seen / tot
def contact(supports, window=(0, 1), skip=(), static=(), low=.22, power=1.5, size=1024, tall=.30):
    wl = math.hypot(*window); wx, wz = window[0] / wl, window[1] / wl; things = []; bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.get("context") or o.get("hide") or o.name in skip or o.get("name") in skip: continue
        ms = [m for m in o.data.materials if m]
        if ms and all(m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value < .4 for m in ms if m.node_tree and "Principled BSDF" in m.node_tree.nodes): continue
        T = tris(o)
        if T is not None: things.append((o, T, T.min((0, 1)), T.max((0, 1))))
    cells = []
    for name, y, x0, x1, z0, z1 in supports:
        W, H = math.ceil((x1 - x0) / RES), math.ceil((z1 - z0) / RES); base = np.zeros((H, W), bool); parts = {}
        for o, T, a, b in things:
            if a[0] > x1 or b[0] < x0 or a[2] > z1 or b[2] < z0 or a[1] > y + tall or b[1] < y - .004: continue
            t = T[(T[..., 1].min(1) < y + tall) & (T[..., 1].max(1) > y - .004) & (T[..., 0].min(1) < x1) & (T[..., 0].max(1) > x0) & (T[..., 2].min(1) < z1) & (T[..., 2].max(1) > z0)]
            if not len(t): continue
            p = points(t, RES * .7); i, j = np.floor((p[:, 0] - x0) / RES).astype(int), np.floor((p[:, 2] - z0) / RES).astype(int); ok = (i >= 0) & (i < W) & (j >= 0) & (j < H) & (p[:, 1] < y + tall); p, i, j = p[ok], i[ok], j[ok]; d = p[:, 1] - y
            f = np.abs(d) < .0007; base[j[f], i[f]] = True; up = d > .0007
            if not up.any(): continue
            key = o.get("name") if o.get("ix") and o.get("name") not in static else ""; lo, hi = parts.setdefault(key, (np.full((H, W), np.inf, np.float32), np.full((H, W), -np.inf, np.float32))); np.minimum.at(lo, (j[up], i[up]), d[up].astype(np.float32)); np.maximum.at(hi, (j[up], i[up]), d[up].astype(np.float32))
        base = gaussian_filter(maximum_filter(base, 3).astype(np.float32), 1.) > .5
        for key, (lo, hi) in parts.items():
            if key:      # only what stands here, and only its own surroundings
                if lo.min() > .02: continue
                q = np.argwhere(hi > -1); m = int(REACH * .8 / RES); a, b = np.maximum(q.min(0) - m, 0), np.minimum(q.max(0) + m, (H, W)); s = slice(a[0], b[0]), slice(a[1], b[1])
            else: a, s = np.array((0, 0)), (slice(0, H), slice(0, W))
            f = opening(lo[s], hi[s], wx, wz); f = low + (1 - low) * gaussian_filter(np.clip(f, 0, 1), .7) ** power; f[~base[s]] = 1; e = (np.arange(f.shape[0]), np.arange(f.shape[1])); edge = np.minimum.outer(np.minimum(e[0], e[0][::-1]), np.minimum(e[1], e[1][::-1])) if key else np.full(f.shape, 9e9); f = 1 - (1 - f) * np.clip(edge / 12, 0, 1)
            if f.min() > .97: continue
            cells.append((key, y, x0 + a[1] * RES, z0 + a[0] * RES, f.astype(np.float32)))
    if not cells: return
    # all sheets in one picture, tallest first; it gets coarser until everything fits
    k = 1.
    while True:
        dims = [(max(2, round(c[4].shape[0] * k)), max(2, round(c[4].shape[1] * k))) for c in cells]; order = sorted(range(len(cells)), key=lambda i: -dims[i][0]); x = y_ = row = 0; at = {}; bad = False
        for i in order:
            h, w = dims[i]
            if x + w + 2 > size: x, y_, row = 0, y_ + row + 2, 0
            if w + 2 > size or y_ + h + 2 > size: bad = True; break
            at[i] = (x + 1, y_ + 1); x += w + 2; row = max(row, h)
        if not bad: break
        k *= .93
    from PIL import Image
    full = next(s for s in (128, 256, 512, 1024) if s >= y_ + row + 2); A = np.ones((full, size), np.float32)
    for i, (x, y0) in at.items(): h, w = dims[i]; A[y0:y0 + h, x:x + w] = np.asarray(Image.fromarray(cells[i][4]).resize((w, h), Image.LANCZOS))
    m = bpy.data.materials.new("contact"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexImage"); t.image = image("contact", np.repeat((A ** (1 / 2.2))[::-1, :, None], 3, 2)); nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Alpha"].default_value = .5; b.inputs["Roughness"].default_value = 1.
    groups = {}
    for i, c in enumerate(cells): groups.setdefault(c[0], []).append(i)
    for key, L in groups.items():
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
        for i in L:
            _, y, x0, z0, f = cells[i]; h, w = dims[i]; u, v = at[i]; X, Z = x0 + f.shape[1] * RES, z0 + f.shape[0] * RES; q = bm.faces.new([bm.verts.new(P(a, y + .0006, c)) for a, c in ((x0, Z), (X, Z), (X, z0), (x0, z0))])
            for l, (a, c) in zip(q.loops, ((0, 1), (1, 1), (1, 0), (0, 0))): l[uv].uv = ((u + a * w) / size, 1 - (v + c * h) / full)
        me = bpy.data.meshes.new("contact"); bm.normal_update(); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("contact_noshadow" + ("_" + key if key else ""), me); bpy.context.collection.objects.link(o); me.materials.append(m); o["name"] = o.name; o["ix"] = 1; o.hide_render = True
    log("contact:", len(supports), "surfaces,", len(groups), "sheets, picture", size, "x", full, "scale", round(k, 2))
