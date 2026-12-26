"""Shared tools for building the house. Every room script does:

    import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from kit import *
    start("office")
    ...                       # build in house metres with three.js axes: x east, y up, z SOUTH (see play/house/plan.json)
    finish()                  # writes play/house/office.glb and the .blend used for the light bake

Run: bash $S/run.sh v/bin/python -u /home/user/cloudtest1/human-3d/house/office.py [preview]
"""
import bpy, bmesh, json, math, os, pathlib, sys, time
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
HERE = pathlib.Path(__file__).resolve().parent; PLAY = HERE.parent / "play" / "house"; PLAN = json.loads((PLAY / "plan.json").read_text())
BUILD = pathlib.Path(os.environ.get("HUMAN_CACHE", HERE.parent / ".cache")) / "house_build"; BUILD.mkdir(parents=True, exist_ok=True)
PART = None; T0 = time.time(); log = lambda *a: print("##", round(time.time() - T0, 1), *a, flush=True)

def P(x, y, z): return Vector((x, -z, y))                 # house (three.js) point -> Blender point
def room(id): return PLAN["rooms"][id]                     # {'x0','z0','x1','z1','y','ceil'}; y is the floor height

def start(part):
    global PART; PART = part; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.threads_mode = "FIXED"; s.render.threads = 2; s.unit_settings.system = "METRIC"

# ---- materials: reuse them, every material is a draw call (aim for 20 or fewer per part)
_m = {}
def mat(name, color=(.8, .8, .8), rough=.7, metal=0., image=None, normal=None, emit=None, alpha=1., two=False, scale=None):
    """color is linear RGB. image/normal: bpy images (see image()); they use the active UV map. scale tiles them."""
    if name in _m: return _m[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    def tex(img, data=False):
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = img
        if data: img.colorspace_settings.name = "Non-Color"
        if scale: mp = nt.nodes.new("ShaderNodeMapping"); uv = nt.nodes.new("ShaderNodeTexCoord"); mp.inputs["Scale"].default_value = (*(scale if hasattr(scale, "__len__") else (scale, scale)), 1); nt.links.new(uv.outputs["UV"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n
    if image: nt.links.new(tex(image).outputs["Color"], b.inputs["Base Color"])
    if normal: nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tex(normal, True).outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    if emit: b.inputs["Emission Color"].default_value = (*emit[:3], 1); b.inputs["Emission Strength"].default_value = emit[3] if len(emit) > 3 else 1
    if alpha < 1: b.inputs["Alpha"].default_value = alpha
    m.use_backface_culling = not two; _m[name] = m; return m
def image(name, arr, linear=False):
    """numpy HxWx3 (0..1, sRGB unless linear, row 0 at the BOTTOM) -> packed image"""
    h, w = arr.shape[:2]; im = bpy.data.images.new(name, w, h, is_data=linear); a = np.ones((h, w, 4), np.float32); a[..., :3] = np.clip(arr[..., :3], 0, 1); im.pixels.foreach_set(a.ravel()); im.update(); im.pack(); return im
def vcol(name="vcol", rough=.75, two=False):
    """One matte material coloured by vertex colours: put dozens of small props in a single draw call. Colour objects with tint()."""
    if name in _m: return _m[name]
    m = mat(name, rough=rough, two=two); n = m.node_tree.nodes.new("ShaderNodeVertexColor"); n.layer_name = "Col"; m.node_tree.links.new(n.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]); return m
def tint(o, color, m=None):
    a = o.data.color_attributes.get("Col") or o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); srgb = [12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055 for c in color]; a.data.foreach_set("color_srgb", np.tile([*srgb, 1.], len(a.data)).astype(np.float32)); setm(o, m or vcol()); return o
def setm(o, m): o.data.materials.clear(); o.data.materials.append(m); return o

# ---- shapes. at = (x, y, z) in house metres; ry = turn about the vertical in degrees (three.js sense); bevel in metres
def _obj(name, me, m, at=(0, 0, 0), ry=0, rx=0, rz=0):
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.matrix_world = Matrix.Translation(P(*at)) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(-rz), 4, "Y")
    if m: o.data.materials.append(m)
    return o
def from_bm(name, bm, m, at=(0, 0, 0), ry=0, rx=0, rz=0, smooth=True):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth: me.shade_smooth()
    return _obj(name, me, m, at, ry, rx, rz)
def box(name, w, h, d, at, m, ry=0, rx=0, rz=0, bevel=.004, seg=2, base=True):
    """w along x, h up, d along z. at is the centre of the BASE (base=False: the centre)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
    if base: bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, .45 * min(w, h, d)), segments=seg, affect="EDGES", profile=.7)
    uvbox(bm); o = from_bm(name, bm, m, at, ry, rx, rz, smooth=bool(bevel))
    if bevel: sharp(o)
    return o
def cyl(name, r, h, at, m, r2=None, n=28, ry=0, rx=0, rz=0, bevel=.003, base=True):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h, calc_uvs=True)
    if base: bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6], offset=min(bevel, .4 * h), segments=2, affect="EDGES")
    uvbox(bm); o = from_bm(name, bm, m, at, ry, rx, rz); sharp(o); return o
def ball(name, r, at, m, sub=3, squash=(1, 1, 1), ry=0):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); bmesh.ops.scale(bm, vec=(squash[0], squash[2], squash[1]), verts=bm.verts); uvbox(bm); return from_bm(name, bm, m, at, ry)
def lathe(name, pts, at, m, n=36, ry=0):
    """pts: [(radius, height), ...] from bottom to top"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); rows = [[bm.verts.new((r * math.cos(a), r * math.sin(a), h)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)] for r, h in pts]
    for j in range(len(rows) - 1):
        for i in range(n): f = bm.faces.new((rows[j][i], rows[j][(i + 1) % n], rows[j + 1][(i + 1) % n], rows[j + 1][i])); [setattr(l[uv], "uv", c) for l, c in zip(f.loops, ((i / n, j / (len(rows) - 1)), ((i + 1) / n, j / (len(rows) - 1)), ((i + 1) / n, (j + 1) / (len(rows) - 1)), (i / n, (j + 1) / (len(rows) - 1))))]
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); o = from_bm(name, bm, m, at, ry); sharp(o, 40); return o
def tube(name, pts, r, m, n=8, closed=False, at=(0, 0, 0), res=6):
    """a smooth pipe, cable or rope through house points"""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = max(1, n // 4); cu.resolution_u = res; cu.use_fill_caps = True; sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1); sp.use_cyclic_u = closed
    for b, p in zip(sp.bezier_points, pts): b.co = P(*p); b.handle_left_type = b.handle_right_type = "AUTO"
    t = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(t); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); me.name = name; me.materials.clear(); me.shade_smooth(); return _obj(name, me, m, at)
def grid(name, w, d, nx, nz, m, at=(0, 0, 0), ry=0, fn=None, thick=0):
    """a sheet in x,z with nx by nz cells; fn(x, z) -> (dx, dy, dz) shapes it. Rugs, blankets, cloth."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); V = []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = (i / nx - .5) * w, (j / nz - .5) * d; dx, dy, dz = fn(x, z) if fn else (0, 0, 0); V.append(bm.verts.new((x + dx, -(z + dz), dy)))
    for j in range(nz):
        for i in range(nx):
            k = j * (nx + 1) + i; f = bm.faces.new((V[k + nx + 1], V[k + nx + 2], V[k + 1], V[k]))
            for l, (a, b) in zip(f.loops, ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j))): l[uv].uv = (a / nx, 1 - b / nz)
    o = from_bm(name, bm, m, at, ry)
    if thick: mod(o, "SOLIDIFY", thickness=thick, offset=-1)
    return o
def picture(name, w, h, m, at, ry=0, rx=0, frame=None, fw=.03, fd=.025):
    """a flat picture whose face looks along the wall's outward normal. ry: 0 faces +z (south), 90 faces +x, 180 faces -z, -90 faces -x. rx < 0 leans it back. at = centre."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); v = [bm.verts.new((x * w / 2, 0, y * h / 2)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f = bm.faces.new(v); [setattr(l[uv], "uv", c) for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1)))]
    o = from_bm(name, bm, m, at, ry, rx, smooth=False)
    if frame:
        for sx, sy, a, b in ((0, 1, w + 2 * fw, fw), (0, -1, w + 2 * fw, fw), (1, 0, fw, h), (-1, 0, fw, h)):
            q = box(name + "_f", a, b, fd, (0, 0, 0), frame, bevel=.003, base=False); q.matrix_world = o.matrix_world @ Matrix.Translation((sx * (w + fw) / 2, -fd * .25, sy * (h + fw) / 2))
    return o
def mod(o, kind, **k):
    m = o.modifiers.new(kind, kind); [setattr(m, a, b) for a, b in k.items()]; bpy.context.view_layer.objects.active = o; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me; return o
def subsurf(o, n=2): return mod(o, "SUBSURF", levels=n)
def sharp(o, deg=35):
    try: o.data.set_sharp_from_angle(angle=math.radians(deg))
    except Exception: pass
    return o
def uvbox(bm, s=1.):
    """box-projected UVs in metres, so tiled textures keep their real size"""
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap"); bm.normal_update()
    for f in bm.faces:
        a = max(range(3), key=lambda i: abs(f.normal[i]))
        for l in f.loops: c = l.vert.co; l[uv].uv = ((c.y, c.z) if a == 0 else (c.x, c.z) if a == 1 else (c.x, c.y)) if s == 1. else tuple(q * s for q in ((c.y, c.z) if a == 0 else (c.x, c.z) if a == 1 else (c.x, c.y)))
def rug_fur(name, base, count, length, m, seed=1, droop=.6, width=.006):
    """short flat tufts scattered over a mesh: sheepskin, faux fur. Keep count modest (each tuft is 2 triangles)."""
    rng = np.random.default_rng(seed); me = base.data; me.calc_loop_triangles(); tr = np.array([[tuple(base.matrix_world @ me.vertices[i].co) for i in t.vertices] for t in me.loop_triangles]); nn = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0]); A = np.linalg.norm(nn, axis=1); up = nn / A[:, None]; k = rng.choice(len(tr), count, p=A / A.sum()); r = rng.random((count, 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]
    p = tr[k, 0] + r[:, :1] * (tr[k, 1] - tr[k, 0]) + r[:, 1:] * (tr[k, 2] - tr[k, 0]); d = up[k] + rng.normal(0, droop, (count, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; s = np.cross(d, rng.normal(0, 1, (count, 3))); s /= np.linalg.norm(s, axis=1)[:, None]; L = length * (.6 + .8 * rng.random((count, 1)))
    v = np.stack([p - s * width / 2, p + s * width / 2, p + d * L * .6 + s * width * .4 - np.array([0, 0, 1]) * L * .08, p + d * L - np.array([0, 0, 1]) * L * .25], 1).reshape(-1, 3); i = np.arange(count) * 4; me2 = bpy.data.meshes.new(name); me2.from_pydata(v.tolist(), [], np.concatenate([np.stack([i, i + 1, i + 2], 1), np.stack([i, i + 2, i + 3], 1)]).tolist()); me2.shade_smooth(); o = bpy.data.objects.new(name, me2); bpy.context.collection.objects.link(o); o.data.materials.append(m); return o

def ix(name, *objs):
    """Marks objects as one movable or touchable thing: they are joined, keep their own node called `name` in the glb, and part.node(name) finds it in <part>.js.
    Its origin is the centre of its base unless you set one with pivot()."""
    o = join(name, objs); return o
def pivot(o, x, y, z):
    """move an object's origin to a house point without moving its mesh (hinges, hanging points)"""
    M = Matrix.Translation(P(x, y, z)); o.data.transform(M.inverted() @ o.matrix_world); o.matrix_world = M; return o
def join(name, objs):
    objs = [o for o in objs if o]; bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.data = o.data.copy() if o.data.users > 1 else o.data; o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = o.data.name = name; o["name"] = name; o["ix"] = 1; W = o.matrix_world; c = [W @ Vector(b) for b in o.bound_box]; lo = [min(v[i] for v in c) for i in range(3)]; hi = [max(v[i] for v in c) for i in range(3)]; pivot(o, (lo[0] + hi[0]) / 2, lo[2], -(lo[1] + hi[1]) / 2); return o

def pack(path, short=True):
    """rewrites the glb with small vertex formats (8-bit normals, 16-bit UVs where they fit), without attributes a material never reads and without doubled corners: about a third smaller, same picture.
       short=False keeps full normals, for rooms whose script reads .normal.array"""
    import struct
    b = path.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); d = b[28 + n:]; A, BV = j["accessors"], j["bufferViews"]; T = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32}; K = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    def rd(a): v = BV[a["bufferView"]]; k = K[a["type"]]; x = np.frombuffer(d, T[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k); return x.astype(np.float32) / {5121: 255., 5123: 65535.}.get(a["componentType"], 1.) if a.get("normalized") else x
    out, nv, na = bytearray(), [], []
    def view(raw_, target=None, stride=None): out.extend(b"\0" * (-len(out) % 4)); nv.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(raw_), **({"target": target} if target else {}), **({"byteStride": stride} if stride else {})}); out.extend(raw_); return len(nv) - 1
    def acc(x, ct, ty, norm=False, target=34962, **k): na.append({"bufferView": view(x.tobytes(), target, x.shape[1] * x.itemsize if target == 34962 else None), "componentType": ct, "count": len(x), "type": ty, **({"normalized": True} if norm else {}), **k}); return len(na) - 1
    for m in j["meshes"]:
        for p in m["primitives"]:
            a, mt = p["attributes"], j["materials"][p["material"]]; q = {}; pos = rd(A[a["POSITION"]]).astype(np.float32); nr = np.zeros((len(pos), 4), np.int8); nr[:, :3] = np.round(np.clip(rd(A[a["NORMAL"]]), -1, 1) * 127); nr = nr if short else rd(A[a["NORMAL"]]).astype(np.float32); cols = [pos.view(np.uint8).reshape(len(pos), -1), np.ascontiguousarray(nr).view(np.uint8).reshape(len(pos), -1)]; u = c4 = None
            if "TEXCOORD_0" in a: u = rd(A[a["TEXCOORD_0"]]).astype(np.float32); u = np.round(u * 65535).astype(np.uint16) if u.min() >= 0 and u.max() <= 1 else u; cols.append(np.ascontiguousarray(u).view(np.uint8).reshape(len(pos), -1))
            if "COLOR_0" in a: c = rd(A[a["COLOR_0"]]); c4 = np.full((len(c), 4), 65535, np.uint16); c4[:, :3] = np.clip(np.round(c[:, :3] * 65535), 0, 65535); cols.append(c4.view(np.uint8).reshape(len(pos), -1))
            _, first, inv = np.unique(np.concatenate(cols, 1), axis=0, return_index=True, return_inverse=True); order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); first = first[order]; i = rank[inv.ravel()][rd(A[p["indices"]]).ravel()]   # equal corners become one
            pos, nr = pos[first], nr[first]; q["POSITION"] = acc(pos, 5126, "VEC3", min=pos.min(0).tolist(), max=pos.max(0).tolist()); na.append({"bufferView": view(nr.tobytes(), 34962, 4 if short else 12), "componentType": 5120 if short else 5126, "count": len(pos), "type": "VEC3", **({"normalized": True} if short else {})}); q["NORMAL"] = len(na) - 1
            if u is not None: q["TEXCOORD_0"] = acc(u[first], 5123, "VEC2", True) if u.dtype == np.uint16 else acc(u[first], 5126, "VEC2")
            if c4 is not None: q["COLOR_0"] = acc(c4[first], 5123, "VEC4", True)
            i = i.astype(np.uint16 if len(pos) < 65535 else np.uint32); p["indices"] = acc(i[:, None], 5123 if i.itemsize == 2 else 5125, "SCALAR", target=34963); p["attributes"] = q
    for im in j.get("images", []): v = BV[im["bufferView"]]; im["bufferView"] = view(d[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])
    j["accessors"], j["bufferViews"], j["buffers"] = na, nv, [{"byteLength": len(out)}]; j["extensionsUsed"] = sorted({*j.get("extensionsUsed", []), "KHR_mesh_quantization"}); j["extensionsRequired"] = sorted({*j.get("extensionsRequired", []), "KHR_mesh_quantization"}); out.extend(b"\0" * (-len(out) % 4)); j["buffers"][0]["byteLength"] = len(out); t = json.dumps(j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(out)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(out), b"BIN\0") + bytes(out)); log("packed", round(path.stat().st_size / 1e6, 2), "MB")
def finish(tex=1024, quality=82, small=True, short=True):
    """joins everything static by material, saves the .blend for the light bake, exports the glb"""
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.get("context")]; groups = {}
    for o in list(objs):
        if o.get("ix"): continue
        if len(o.data.materials) > 1:
            bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.separate(type="MATERIAL"); bpy.ops.object.mode_set(mode="OBJECT")
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.get("context") and not o.get("ix")]: groups.setdefault(o.data.materials[0].name if o.data.materials else "none", []).append(o)
    for k, L in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in L: o.data = o.data.copy() if o.data.users > 1 else o.data; o.select_set(True)
        bpy.context.view_layer.objects.active = L[0]
        if len(L) > 1: bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active; o.name = f"{PART}_{k}"; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    keep = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.get("context")]
    for im in bpy.data.images:
        if max(im.size) > tex: k = tex / max(im.size); im.scale(int(im.size[0] * k), int(im.size[1] * k))
    bpy.ops.wm.save_as_mainfile(filepath=str(BUILD / f"{PART}.blend"), compress=True); bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in keep]; dst = PLAY / f"{PART}.glb"
    bpy.ops.export_scene.gltf(filepath=str(dst), export_format="GLB", use_selection=True, export_apply=True, export_animations=False, export_extras=True, export_image_format="WEBP", export_image_quality=quality, export_yup=True)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in keep); log("exported", dst.name, round(dst.stat().st_size / 1e6, 2), "MB,", tris, "triangles,", len(keep), "objects,", len({m.name for o in keep for m in o.data.materials if m}), "materials")
    if small: pack(dst, short)

def context(*parts):
    """bring in finished neighbours (the shell above all) for previews; they are never exported"""
    for p in parts:
        f = BUILD / f"{p}.blend"
        if not f.exists(): continue
        with bpy.data.libraries.load(str(f)) as (a, b): b.objects = a.objects
        for o in b.objects:
            if o and o.type == "MESH": bpy.context.collection.objects.link(o); o["context"] = 1
def preview(path, eye, target, fov=62, size=(540, 720), samples=24, exposure=1.0):
    """a quick lit picture, camera at house point eye looking at target. Same sun as the game."""
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 6; s.render.resolution_x, s.render.resolution_y = size; s.render.resolution_percentage = 100; s.view_settings.view_transform = "AgX"; s.view_settings.exposure = exposure
    if not s.world: w = s.world = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .70, .80, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 5.5
    if "Sun" not in bpy.data.objects: l = bpy.data.lights.new("Sun", "SUN"); l.energy = 9; l.color = (1, .78, .55); l.angle = .01; o = bpy.data.objects.new("Sun", l); bpy.context.collection.objects.link(o); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = P(-.42, .235, .88).to_track_quat("Z", "Y")
    c = bpy.data.objects.get("Cam") or bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"));  c.name not in bpy.context.collection.objects and bpy.context.collection.objects.link(c); c.data.clip_start = .03; c.data.sensor_fit = "VERTICAL"; c.data.angle = math.radians(fov); e = P(*eye); c.matrix_world = Matrix.Translation(e) @ (P(*target) - e).to_track_quat("-Z", "Y").to_matrix().to_4x4(); s.camera = c; s.render.filepath = str(path); bpy.ops.render.render(write_still=True); log("preview", path)
