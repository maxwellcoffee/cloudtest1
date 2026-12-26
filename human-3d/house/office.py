"""The office and guest room: bed with a rumpled duvet, shoji screens, pink floor mattress, futon pile, long oak desk under the forest picture, red cabinets.
   office_art.py paints the pictures and cloth. x -9.6..-5, z 0.6..5.0, door in the north wall at x -7.45..-6.6, window in the south wall."""
import sys, pathlib, hashlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kit import *
import clutter as X, things as TH
import office_art as A
import drape as D
DRAFT = "draft" in sys.argv; F = room("office")["y"]; CEIL = room("office")["ceil"]; start("office"); sin, cos, pi = math.sin, math.cos, math.pi
lin = lambda *c: tuple((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (q / 255 for q in c))

kit_box = box
def box(name, *a, **k):                                             # one soft bevel whose shading leans on the big faces: a third of the points of a hard-edged one
    k.setdefault("seg", 1); o = kit_box(name, *a, **k)
    if not k.get("bevel", .004): return o
    for e in (o.data.attributes.get("sharp_edge"),):
        if e: o.data.attributes.remove(e)
    return mod(o, "WEIGHTED_NORMAL", keep_sharp=False, weight=60)

# ------------------------------------------------------------------ materials
forest = mat("forest", rough=.45, image=image("forest", A.flip(A.keep("forest", 5, A.forest)))); art = mat("paper", rough=.80, image=image("paper", A.flip(A.keep("atlas", 1, A.atlas))), two=True)
oak = mat("oak", rough=.52, image=image("oak", A.keep("oak", 5, lambda: A.oak(c=(200, 176, 146)))), scale=.8); pine = mat("pine", rough=.55, image=image("pine", A.keep("pine", 1, A.pine)), scale=1.6)
pk = A.keep("pink", 2, A.pink); pink = mat("pink", rough=.80, image=image("pink_c", pk[..., :3]), normal=image("pink_n", pk[..., 3:], True), scale=1 / .30)
cotN = image("cotton_n", A.keep("cotton", 2, A.cotton), True); COT, FUT = (.76, .745, .72), (.78, .705, .645); cotton = mat("cotton", COT, .92, normal=cotN, scale=2.0); futon = mat("futon", FUT, .94, normal=cotN, scale=2.6)
for m in (cotton, futon): q = m.node_tree.nodes.new("ShaderNodeVertexColor"); q.layer_name = "Col"; m.node_tree.links.new(q.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])   # see soft()
for m, k in ((cotton, .55), (futon, .30), (pink, .6)): [setattr(n.inputs["Strength"], "default_value", k) for n in m.node_tree.nodes if n.type == "NORMAL_MAP"]
matte = vcol("vcol", .82); gloss = vcol("gloss", .34); red = mat("red_lacquer", lin(156, 2, 16), .42); chrome = mat("chrome", (.62, .60, .57), .25, 1.); gold = mat("gold", lin(206, 158, 70), .28, 1.)
paper = mat("shoji_paper", (.80, .775, .735), .95, two=True); white = mat("paint", (.80, .785, .75), .45); wall = mat("closet_wall", (.865, .855, .835), .9); leather = mat("leather", lin(188, 78, 34), .42); opal = mat("opal", (.86, .85, .82), .32); blue = mat("blue_glass", lin(18, 132, 176), .08)
fleece = mat("fleece", lin(214, 206, 186), .95)   # the hide; its wool grows in the browser (play/house/fur.js)
BLACK, GREY, WHITE = lin(26, 26, 28), lin(70, 72, 78), lin(236, 233, 226)

# ------------------------------------------------------------------ helpers
def n3(p, f, seed=0):                                               # smooth value noise at points (n, 3)
    r = np.random.default_rng(seed); o = 0
    for k in range(7): d = r.normal(size=3); d *= f * r.uniform(.6, 1.6) / np.linalg.norm(d); o = o + np.sin(p @ d + r.uniform(0, 6.28) + 1.1 * np.sin(p @ (np.roll(d, 1) * .6) + k))
    return o / 2.6
def verts(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def setv(o, a): o.data.vertices.foreach_set("co", np.asarray(a, np.float32).ravel()); o.data.update(); return o
def move(objs, M):
    for o in objs: o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update(); return objs
def place(objs, x, y, z, ry=0, rx=0, rz=0):                         # built round the origin, then set down
    return move(objs, Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(-rz), 4, "Y"))
def cell(o, name):                                                  # squeeze 0..1 UVs into one cell of the atlas
    x, y, w, h = A.ATLAS[name]; uv = o.data.uv_layers.active.data; a = np.empty(len(uv) * 2, np.float32); uv.foreach_get("uv", a); a = np.clip(a.reshape(-1, 2), .01, .99); a = np.stack([(x + a[:, 0] * w) / 1024, 1 - (y + (1 - a[:, 1]) * h) / 1024], 1); uv.foreach_set("uv", a.astype(np.float32).ravel()); return o
def pic(name, w, h, at, ry=0, rx=0): return cell(picture("pic_" + name, w, h, art, at, ry, rx), name)
def leaf(name, w, d, at, ry=0, curl=.004, seed=0):                  # a sheet of paper lying down, picture side up
    r = np.random.default_rng(seed); a, b = r.uniform(-1, 1, 2); return cell(grid("sheet", w, d, 5, 6, art, at, ry, lambda x, z: (0, .0015 + curl * (a * (x / w) + b * (z / d)) ** 2 * 4 + curl * .3 * abs(sin(x * 30 + z * 22)), 0)), name)
def soft(o, col=None, amt=.30, reach=(3, 14), gain=(.0035, .012)):    # cloth colour in the points: a little darker and cooler down in the creases, measured from the shape itself
    me = o.data; v = verts(o).astype(np.float64); col = np.array(col or COT); e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); n = len(v); deg = np.maximum(1, np.bincount(e.ravel(), minlength=n)); N = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3); p = v.copy(); dark = np.zeros(n); k = 0
    for steps, g in zip(reach, gain):
        while k < steps: p = np.stack([np.bincount(e[:, 0], p[e[:, 1], c], n) + np.bincount(e[:, 1], p[e[:, 0], c], n) for c in range(3)], 1) / deg[:, None]; k += 1
        dark += .5 * np.clip(((p - v) * N).sum(1) / g, -.35, 1)
    c = col[None] * (1 - amt * dark[:, None] * np.array([1.0, .93, .82])[None]); c = np.clip(c, 0, 1); c = np.where(c <= .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055); a = me.color_attributes.get("Col") or me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); a.data.foreach_set("color_srgb", np.concatenate([c, np.ones((n, 1))], 1)[li].astype(np.float32).ravel()); return o
def pad(w, h, d, at, ry, col, m=None): return tint(box("pad", w, h, d, at, None, ry, bevel=.0015, seg=1), col, m or matte)
def plump(name, w, h, d, m, n=(26, 8, 24), ribs=0, r=.06, wr=.004, seed=1, seam=0):
    """a soft slab round the origin, base at y 0: rounded sides, optional stitched channels across z, a seam round the middle"""
    bm = bmesh.new(); G = {}; nx, ny, nz = n
    def vert(*k): return G.get(k) or G.setdefault(k, bm.verts.new((0, 0, 0)))
    for a, b, f in ((nx, nz, lambda i, k: (i, ny, nz - k)), (nx, nz, lambda i, k: (i, 0, k)), (nx, ny, lambda i, j: (i, j, nz)), (nx, ny, lambda i, j: (nx - i, j, 0)), (nz, ny, lambda k, j: (nx, j, nz - k)), (nz, ny, lambda k, j: (0, j, k))):
        for i in range(a):
            for j in range(b): bm.faces.new([vert(*f(*q)) for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
    q = np.array([(2 * i / nx - 1, 2 * j / ny - 1, 2 * k / nz - 1) for i, j, k in G])
    if ribs: t = (q[:, 2] * .5 + .5) * ribs; i = np.minimum(np.floor(t), ribs - 1); u = t - i; q[:, 2] = 2 * (i + u - .10 * np.sin(2 * pi * u)) / ribs - 1          # more points beside the seams
    H = np.array([w, h, d]) / 2; p = q * H; rr = min(r, *(H * .98)); c = np.clip(p, -(H - rr), H - rr); e = p - c; L = np.linalg.norm(e, axis=1); p = np.where(L[:, None] > 1e-6, c + e / np.maximum(L, 1e-6)[:, None] * rr, p); up = q[:, 1]
    if ribs:                                                         # stuffed channels: round between the seams, a sharp line where the thread pulls the cloth down
        t = (p[:, 2] / H[2] * .5 + .5) * ribs; k = np.abs(np.sin(t * pi)) ** .50; k = np.where((t < .5) | (t > ribs - .5), np.maximum(k, .86), k); p[:, 1] += np.where(up > 0, 1, .35) * np.abs(up) ** 2 * np.sign(up) * (k - .75) * .030; p[:, 0] -= np.sign(q[:, 0]) * (1 - k) * .009 * np.abs(q[:, 0]) ** 6
    p[:, 1] += np.sign(up) * np.abs(up) ** 3 * (1 - np.abs(q[:, 0]) ** 4) * (1 - np.abs(q[:, 2]) ** 4) * h * .06
    if seam: g = np.exp(-(up / .16) ** 2) * (np.maximum(np.abs(q[:, 0]), np.abs(q[:, 2])) > .98); p[:, [0, 2]] *= (1 - seam * g)[:, None]
    s = p + seed * 3.1; ridge = 1 - 2 * np.abs(np.clip(n3(s * np.array([1, 1, 1.3]), 24, seed), -1, 1)); dirv = p / np.maximum(np.linalg.norm(p / H, axis=1), 1e-6)[:, None] / H; dirv /= np.linalg.norm(dirv, axis=1)[:, None] + 1e-9; p += dirv * (wr * ridge + wr * n3(s, 60, seed + 1) * .5)[:, None]; p[:, 1] += h / 2
    for v, a in zip(G.values(), p): v.co = (a[0], -a[2], a[1])
    uvbox(bm); return from_bm(name, bm, m)
def cloth(name, o, solids, frames=60, bend=.6, stretch=20, mass=.25, dist=.008, ver=0, shrink=0., pin=None):
    """lets a sheet fall over solids and keeps the shape (cached)"""
    v = verts(o); key = hashlib.md5(repr((ver, frames, bend, stretch, mass, dist, shrink, v.shape, np.round(v, 3).tobytes(), [np.round(np.array(s.matrix_world.translation), 3).tolist() + [len(s.data.vertices)] for s in solids])).encode()).hexdigest()[:10]; f = A.CACHE / f"cloth_{name}_{key}.npy"
    if f.exists(): return setv(o, np.load(f))
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames; bpy.context.view_layer.update()
    for s in solids: s.modifiers.new("hit", "COLLISION"); s.collision.thickness_outer = dist; s.collision.cloth_friction = 20; s.collision.use_culling = False
    m = o.modifiers.new("c", "CLOTH"); q = m.settings; q.quality = 6; q.mass = mass; q.tension_stiffness = q.compression_stiffness = stretch; q.shear_stiffness = stretch * .5; q.bending_stiffness = bend; q.tension_damping = q.compression_damping = 10; q.air_damping = 2; q.shrink_min = shrink; m.collision_settings.distance_min = dist; m.collision_settings.collision_quality = 3; m.collision_settings.use_self_collision = True; m.collision_settings.self_distance_min = dist * .8; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    if pin is not None: g = o.vertex_groups.new(name="pin"); g.add([int(i) for i in pin], 1., "REPLACE"); q.vertex_group_mass = "pin"
    for k in range(1, frames + 1): sc.frame_set(k); k % 15 == 0 and log(name, k)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); a = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", a); o.modifiers.clear(); [s.modifiers.clear() for s in solids]; sc.frame_set(1); a = a.reshape(-1, 3); np.save(f, a); return setv(o, a)
def poly(name, pts, t, m, at=(0, 0, 0), ry=0, bevel=.004, holes=()):
    """a flat board of thickness t with this outline, standing in the x,y plane, face to +z"""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = t / 2 - bevel; cu.bevel_depth = bevel; cu.bevel_resolution = 1; cu.offset = -bevel
    for L in (pts, *holes):
        sp = cu.splines.new("POLY"); sp.points.add(len(L) - 1); sp.use_cyclic_u = True
        for q, (x, y) in zip(sp.points, L): q.co = (x, y, 0, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.materials.clear(); me.transform(Matrix.Rotation(pi / 2, 4, "X")); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); uvbox(bm); o = from_bm(name, bm, m, at, ry); bpy.data.meshes.remove(me); return sharp(o, 30)
def rrect(w, h, r, n=6, x=0, y=0): return [(x + sx * (w / 2 - r) + r * cos(a), y + sy * (h / 2 - r) + r * sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in np.radians(np.linspace(a0, a0 + 90, n + 1))]
def V(shape, *a, col, m=None, **k): i = max(j for j, q in enumerate(a) if isinstance(q, (tuple, list))); return tint(shape(*a[:i + 1], None, *a[i + 1:], **k), col, m or matte)    # a tinted prop: the usual arguments, without the material

def one(name, *objs):                                                # ix() for a mix of tinted and textured pieces: the textured ones get plain white, or they would turn black
    for o in objs:
        if not o.data.color_attributes.get("Col"): a = o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); a.data.foreach_set("color_srgb", np.ones(len(a.data) * 4, np.float32))
    return ix(name, *objs)

# ------------------------------------------------------------------ the closet beside the door; the bed stands against it
cx0, cz1 = -6.46, 1.98; box("closet", -5.0 - cx0, CEIL - F + .02, cz1 - .60, ((cx0 - 5.0) / 2, F - .01, (cz1 + .60) / 2), wall, bevel=.003)
dz, dw, dh = 1.62, .50, 2.0; box("closet_door", .022, dh, dw, (cx0 - .012, F + .012, dz), white, bevel=.003)
for z, w, y, h in ((dz - dw / 2 - .032, .055, 0, dh + .07), (dz + dw / 2 + .032, .055, 0, dh + .07), (dz, dw + .008, dh + .017, .053)): box("casing", .026, h, w, (cx0 - .012, F + y, z), white, bevel=.005)
lathe("knob", [(0, 0), (.026, 0), (.027, .004), (.012, .010), (.010, .026), (.022, .034), (.026, .046), (.020, .056), (0, .058)], (0, 0, 0), gold, 20); place([bpy.context.scene.objects["knob"]], cx0 - .022, F + .98, dz + .19, 0, 0, 90)
box("skirt", -5.07 - cx0, .07, .012, ((cx0 - 5.07) / 2, F, cz1 + .005), white, bevel=.003); box("skirt", .012, .07, .06, (cx0 - .006, F, cz1 - .03), white, bevel=.003)

# ------------------------------------------------------------------ the low bed: black steel, a mattress, and a duvet nobody straightened
bx0, bx1, bz0, bz1, BY = -7.10, -5.12, 2.15, 3.45, F + .30
for z in (bz0 + .03, bz1 - .03): V(box, "rail", bx1 - bx0, .035, .035, ((bx0 + bx1) / 2, BY - .035, z), col=BLACK, m=gloss)
for x in (bx0 + .02, -6.1, bx1 - .03): V(box, "rail", .035, .035, bz1 - bz0, (x, BY - .036, (bz0 + bz1) / 2), col=BLACK, m=gloss)
for x in np.linspace(bx0 + .16, bx1 - .16, 11): V(box, "slat", .055, .010, bz1 - bz0 - .04, (x, BY - .004, (bz0 + bz1) / 2), col=BLACK)
for x in (bx0 + .03, -6.1, bx1 - .04):
    for z in (bz0 + .03, bz1 - .03): V(box, "leg", .035, BY - F - .03, .035, (x, F, z), col=BLACK, m=gloss)
V(box, "head", .03, .10, bz1 - bz0, (bx1 + .012, BY - .02, (bz0 + bz1) / 2), col=BLACK, m=gloss)
place([soft(plump("mattress", 1.93, .17, 1.28, cotton, (20, 6, 16), r=.05, wr=.003, seed=5))], (bx0 + bx1) / 2, BY + .006, (bz0 + bz1) / 2)
for x, z, w, d, h, c in ((-6.55, 2.45, .52, .40, .17, lin(214, 214, 210)), (-5.95, 2.6, .44, .36, .19, lin(120, 96, 70)), (-6.62, 3.05, .36, .30, .14, lin(66, 74, 92))): V(box, "under_bed", w, h, d, (x, F, z), 6 * (x + 6), bevel=.012, col=c); V(box, "under_bed", w + .015, .022, d + .015, (x, F + h, z), 6 * (x + 6), bevel=.006, col=tuple(.8 * q for q in c))
BED = (1024, 1024); DV = (0, .27, 1, 1); PW = ((0, 0, .5, .265), (.5, 0, 1, .265))        # one picture for the bed linen: the duvet, below it the two pillows
DW, DD = 1.92, 1.72                                                    # the duvet as sewn (x, z)
def linen():                                                         # heights of every fold too small for the mesh, then colour and normals of the whole picture
    W, H = BED; col, nor = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 3), np.float32); base = (250, 245, 237)
    def put(box, h, size, seed):
        x0, y0, x1, y1 = [int(round(q * n)) for q, n in zip(box, (W, H, W, H))]; t = .022 * D.slow(*h.shape, 90, seed) + .012 * D.slow(*h.shape, 9, seed + 1); sun = (.35, -.94) if box is DV else (.8, .5)
        col[y0:y1, x0:x1] = D.shade(h, size, base, sun, k=.50, deep=.17, tone=t); nor[y0:y1, x0:x1] = D.normal(h - D.blur(h, 5) * .35 + D.weave(*h.shape, size), size, 1.)
    x0, y0, x1, y1 = [int(round(q * n)) for q, n in zip(DV, (W, H, W, H))]; h = duvet_folds(y1 - y0, x1 - x0); put(DV, h, (DW, DD), 3)
    for k, (box, w, d) in enumerate(((PW[0], .46, .66), (PW[1], .42, .60))):
        n = int(round((box[3] - box[1]) * H)), int(round((box[2] - box[0]) * W)); size = (d, w); h = D.folds_at_corners(*n, size, seed=20 + k, A=.50) + D.creases(*n, size, 46, (.05, .20), (.003, .009), .32, 30 + k, bend=4) + D.hem(*n, size, inset=.012, depth=.0022, pucker=.0012, seed=5 + k); put(box, h, size, 13 + k)
    return np.concatenate([col, nor], -1)
def pull(x, y):                                                      # which way the cloth pulls: along the bed in the middle, straight down at the sides, turning at the thrown-back corner
    return .5 + 1.1 * sin(2.1 * x + .7) * cos(1.7 * y - .4) + (1.0 if y < .36 else 0) + .5 * cos(3.1 * x + 2.2 * y)
def duvet_folds(h, w):                                                 # a filled quilt: broad soft puffs, a few long folds from the edge, hardly any small wrinkles
    return .014 * D.slow(h, w, 150, 51) + .0045 * D.slow(h, w, 70, 52) + D.creases(h, w, (DW, DD), 40, (.30, .95), (.024, .050), .28, 41, pull, .28, 1.0) + D.creases(h, w, (DW, DD), 90, (.10, .36), (.009, .018), .24, 42, pull, .5, 3) + D.creases(h, w, (DW, DD), 260, (.03, .12), (.003, .006), .24, 43, pull, .8, 5) + D.hem(h, w, (DW, DD), inset=.030, depth=.004, pucker=.0022)
def duvet():
    nx, nz = 118, 108; X0, Z0 = -6.355, 2.775; rx, rz = np.meshgrid(np.linspace(-.5, .5, nx + 1), np.linspace(.5, -.5, nz + 1))      # u to the east, v to the north
    x, z = rx * DW * .915, rz * DD * .915; y = .024 * np.sin(23 * z + 5 * x + 1.2 * np.sin(4 * x)) + .021 * np.sin(19 * x + 9 * z + 1.5 * np.sin(5 * z) + 1) + .010 * np.sin(33 * z - 17 * x) + .05 * np.exp(-((x + .28 + .5 * z) / .13) ** 2) * (.6 + .4 * np.sin(5 * z)) + .012
    solids = [D.sd_box(((bx0 + bx1) / 2, BY + .09, (bz0 + bz1) / 2), ((bx1 - bx0) / 2 + .01, .09, (bz1 - bz0) / 2 + .01), .045), D.sd_box((-5.8, F + 1, cz1 - .05), (.8, 1, .05), .01), D.sd_floor(F)]
    v = (D.drop(np.stack([X0 + x, BY + .215 + np.maximum(y, -.015), Z0 + z], -1), (DW, DD), solids, A.CACHE, "duvet", bend=.30, thick=.02, ver=1))
    lim = F + .285; v[..., 1] = np.where(v[..., 1] < lim, lim - .055 * (1 - np.exp(-(lim - v[..., 1]) / .055)), v[..., 1]); v = D.B(v)      # a stuffed corner does not hang down like a table cloth
    nx, nz = 88, 80; U, W_ = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, nz + 1)); a, b = 2 * U - 1, 2 * W_ - 1; U, W_ = .5 + a / 2 * (1 - .13 * np.abs(b) ** 5), .5 + b / 2 * (1 - .13 * np.abs(a) ** 5)      # the stuffing keeps the corners round
    S = D.gsmooth(D.sample(D.gsmooth(v, 2), U, W_), 1); h = D.blur(duvet_folds(int(1024 * .73), 1024), 4); N = D.gnormal(D.gsmooth(S, 4)); edge = np.minimum(np.minimum(U, 1 - U) * DW, np.minimum(W_, 1 - W_) * DD)
    puff = .020 + .022 * np.clip(edge / .16, 0, 1) ** .6 + .011 * D.slow(nz + 1, nx + 1, 5, 5); S = S + N * (puff + 1.0 * D.sample(h, U, W_))[..., None]; return D.sheet("duvet", S, bedding, DV, thick=.034, lip=2, back=.07)
def tucked(Vt, Vb, w, l, s0=.30):   # the two corners on the aisle do not hang down in a point: they are turned in under the edge
    R, C = Vt.shape[:2]; U, V = np.meshgrid(np.linspace(0, 1, C), np.linspace(0, 1, R))
    for end in (0, 1):
        a, b = U * w, (V if end == 0 else 1 - V) * l; s = (a + b) / 1.4142; t = np.maximum(s0 - s, 0); a2, b2 = a + 1.4142 * t, b + 1.4142 * t; u, v = a2 / w, b2 / l; v = v if end == 0 else 1 - v; A_, B_ = D.sample_n(Vt, u, v), D.sample_n(Vb, u, v); n = D.sample_n(D.gnormal(D.gsmooth(Vt + Vb, 6)), u, v); m = (A_ + B_) / 2; h = np.maximum(((A_ - B_) * n).sum(-1), .004)[..., None] * .5; k = np.clip(t / .05, 0, 1)[..., None]; k = k * k * (3 - 2 * k); inn = m - n * (h * 2 + .006) * k
        on = (t > 0)[..., None]; Vt, Vb = np.where(on, inn + n * h * (1 - 2 * k), Vt), np.where(on, inn - n * h * (1 - 2 * k), Vb)
    return Vt, Vb
def duvet2(ver=1):                                                     # the duvet as it really lies: two sheets of soft cotton with a thin down filling, thrown down and pushed up in folds (drape.Cloth)
    W_, L_ = 2.20, 2.00; nu, nv = 135, 124; U, V_ = np.meshgrid(np.linspace(-.5, .5, nu + 1), np.linspace(.5, -.5, nv + 1)); n1, n2, n3_, n4 = (D.slow(nv + 1, nu + 1, q, 60 + k) for k, q in enumerate((22, 26, 10, 13))); X0, Z0 = -6.355, 2.775; FL = 3.2 * D.blur(D.creases(nv + 1, nu + 1, (W_, L_), 46, (.45, 1.2), (.040, .070), .55, 77, lambda x, y: .75 + .9 * np.sin(2.2 * x) * np.cos(1.8 * y), .35, 1.0), 1)   # u to the east, v to the north
    P0 = np.stack([X0 + U * W_ * .785 + .07 * n1, BY + .29 + .030 * n3_ + .040 * n4 + FL + .05 * np.exp(-((U + .15 + .3 * V_) / .08) ** 2), Z0 + V_ * L_ * .73 + .07 * n2], -1)
    k = D.Cloth(); D.pouch(k, P0, (W_, L_), None, .06, .03, press=1.15, gap=.012, bend=.022, shear=.40, squash=1.)
    solids = [D.box_s(((bx0 + bx1) / 2, BY + .02, (bz0 + bz1) / 2), ((bx1 - bx0) / 2 + .012, .168, (bz1 - bz0) / 2 + .012), .05), D.box_s((-5.8, F + 1, cz1 - .05), (.8, 1, .055), .01, mu=.3), D.plane_s((0, 1, 0), F + .03), D.plane_s((0, 0, -1), -3.60, .3)]
    Vt, Vb = k.run(solids, 1.1, A.CACHE, "duvet2", thick=.0135, dist=.004, mu=.9, damp=3.0, dt=1 / 800, ver=ver); Vt, Vb = tucked(Vt, Vb, W_, L_); log("duvet", Vt.reshape(-1, 3).min(0).round(3), Vt.reshape(-1, 3).max(0).round(3)); size = (W_, L_); px = (1024, 640)
    f = D.creases(*px, size, 130, (.12, .60), (.008, .022), .27, 43, pull, .40, bend=3) + D.creases(*px, size, 160, (.05, .16), (.004, .008), .15, 44, pull, .5, bend=6) + D.hem(*px, size, "lrbt", .016, .0022, .0020, 5)
    return D.filled("duvet", Vt, Vb, lambda c, n: mat("duvet", rough=.93, image=image("duvet_c", c), normal=image("duvet_n", n, True)), (76, 70), (1024, 1024), size, (247, 241, 231), f, share=.625, thread=lambda h, w, s_: D.threads(h, w, s_, .002, .008, .3, 3, .012), deep=.95, warm=(.80, .92, 1.0), to=(-.35, .5, .75), lean=.26, reach=.14)
def pillow(w, d, h, box, seed, dent, at, ry, rz):                      # long side along v of the bed: u of its picture runs along z
    t, l = D.cushion(w, d, h, (22, 30), seed=seed, dent=dent); out = []
    for q, up in ((t, 1), (l, 0)):
        q = q[::-1]; B = np.stack([q[..., 0], -q[..., 2], q[..., 1]], -1); B = B if up else B[:, ::-1]; o = D.sheet("pillow", B, bedding, (0, 0, 1, 1), under=False); uv = o.data.uv_layers.active.data; a = np.empty(len(uv) * 2, np.float32); uv.foreach_get("uv", a); a = a.reshape(-1, 2); a = a if up else np.stack([1 - a[:, 0], a[:, 1]], 1)
        a = np.stack([box[0] + (box[2] - box[0]) * np.clip(a[:, 1], .004, .996), box[1] + (box[3] - box[1]) * np.clip(1 - a[:, 0], .004, .996)], 1); uv.foreach_set("uv", a.astype(np.float32).ravel()); out.append(o)
    return place(out, *at, ry, 0, rz)
bl = A.keep("linen", 6, linen); bedding = mat("bedding", rough=.93, image=image("linen_c", bl[..., :3]), normal=image("linen_n", bl[..., 3:], True)); duvet2()
pillow(.46, .66, .15, PW[0], 8, (.02, .04, .028, .13), (-5.42, BY + .245, 2.47), 6, -7); pillow(.42, .60, .14, PW[1], 12, (.0, -.03, .024, .12), (-5.40, BY + .24, 3.08), -9, -5)
ob = grid("open_l", .15, .21, 6, 4, art, (0, 0, 0), 0, lambda x, z: (0, .012 * sin((x / .15 + .5) * pi) + .004, 0)), grid("open_r", .15, .21, 6, 4, art, (.15, 0, 0), 0, lambda x, z: (0, .014 * sin((x / .15 + .5) * pi) + .004, 0)); cell(ob[0], "book_l"); cell(ob[1], "book_r")
cv = V(box, "cover", .315, .004, .22, (.075, -.004, 0), bevel=.0015, col=lin(120, 60, 52)); BOOK = [*ob, cv]                                   # someone's place, kept open on the pillow side

# ------------------------------------------------------------------ shoji: one screen folded beside the bed, one flat against the east wall
def panel(w, h, cols, rows, back=False):
    L = []; s, t = .030, .020
    for x in (-w / 2 + s / 2, w / 2 - s / 2): L.append(box("stile", s, h, t, (x, 0, 0), pine, bevel=.002, seg=1))
    for o in L:                                                      # grain runs up the stiles
        u = o.data.uv_layers.active.data; a = np.empty(len(u) * 2, np.float32); u.foreach_get("uv", a); u.foreach_set("uv", a.reshape(-1, 2)[:, ::-1].ravel())
    for y in (.04, h - s - .001): L.append(box("rail", w - 2 * s, s, t, (0, y, 0), pine, bevel=.002, seg=1))
    if not back:
        for i in range(1, cols): L.append(box("mullion", .009, h - .07 - s, .008, (-w / 2 + s + (w - 2 * s) * i / cols, .07, .005), pine, bevel=0))
        for j in range(1, rows): L.append(box("mullion", w - 2 * s, .009, .007, (0, .07 + (h - .07 - s) * j / rows, .0045), pine, bevel=0))
    L.append(box("paper", w - 2 * s + .004, h - .07 - s + .004, .002, (0, .069, -.001), paper, bevel=0)); L[-1].name = "paper"; return L
SH = 1.76
def screen(x, z, ang, w, back=False, hinge=True, h=SH):               # panels end to end; ang = heading of each
    hd = 0
    for k, a in enumerate(ang):
        a_ = math.radians(a); mx, mz = x + cos(a_) * w / 2, z - sin(a_) * w / 2; place(panel(w, h, 4, 13, back), mx, F, mz, a + (180 if back else 0)); x += cos(a_) * (w + .006); z -= sin(a_) * (w + .006)
        if hinge and k < len(ang) - 1:
            for y in (.35, h - .35): cyl("pin", .006, .05, (x, F + y, z), gold, n=10, bevel=0)
screen(-5.13, 3.62, (176, 2, 174.5), .46)                             # zigzag, nearly closed
place([], 0, 0, 0)
for k, z in enumerate((3.98, 4.43)): place(panel(.44, SH, 4, 13, True), -5.115 - .012 * k, F, z, -90, 0, 0)

# ------------------------------------------------------------------ on the floor along the window wall
place([plump("mattress_pink", 1.86, .115, .76, pink, (30, 6, 16), r=.045, wr=.0035, seed=3, seam=.006)], -6.20, F, 4.40, .8)
fan = [V(cyl, "fan", .165, .045, (0, 0, 0), bevel=.012, n=40, col=BLACK), V(cyl, "fan", .148, .006, (0, .044, 0), bevel=.002, n=40, col=lin(40, 40, 42))]
for k in range(5): fan.append(tint(tube("ring", [(.13 * (1 - k * .19) * cos(a), .052, .13 * (1 - k * .19) * sin(a)) for a in np.linspace(0, 2 * pi, 8, endpoint=False)], .0022, None, 4, True, res=2), lin(16, 16, 17)))
place(fan, -5.44, F + .168, 4.868, 0, 80)
V(box, "outlet", .072, .115, .008, (-7.61, F + .355, 4.926), bevel=.003, col=WHITE); [V(box, "slot", .003, .010, .001, (-7.61 + dx, F + .355 + dy, 4.9215), bevel=0, col=lin(40, 38, 36)) for dy in (.078, .083) for dx in (-.007, .007)]; V(box, "plug", .030, .036, .034, (-7.61, F + .371, 4.905), bevel=.007, col=BLACK, m=gloss)
# its lead: out of the plug, one loop hanging against the wall, down the skirting and along the floor to the foot of the housing
TH.cord("cord", [(-7.61, F + .372, 4.890), (-7.612, F + .335, 4.878), (-7.606, F + .285, 4.890), (-7.578, F + .245, 4.894), (-7.590, F + .205, 4.890), (-7.632, F + .212, 4.886), (-7.640, F + .250, 4.884), (-7.612, F + .272, 4.880), (-7.604, F + .235, 4.880), (-7.630, F + .150, 4.884), (-7.690, F + .070, 4.872), (-7.765, F + .024, 4.830), (-7.87, F + .02, 4.775), (-8.00, F + .02, 4.792), (-8.12, F + .02, 4.815), (-8.23, F + .02, 4.800), (-8.315, F + .035, 4.775), (-8.352, F + .090, 4.762), (-8.362, F + .135, 4.752)], .0042, BLACK, None, F + .016, 6, .018); V(box, "tie", .012, .016, .012, (-7.608, F + .262, 4.882), 20, bevel=.003, col=lin(206, 204, 198))

# the oil heater, with two foam blocks on it: one pressed body with narrow slots; a rounded housing with a grey face and two rockers at the window end
hx, hz = -8.62, 4.72; KO, KE = lin(24, 24, 27), lin(33, 33, 37)
TH.radiator(hx - .190, hx + .172, hz, F + .085, F + .625, .150, gloss, None)
q = tint(poly("housing", rrect(.178, .590, .050, 8), .078, gloss, (0, 0, 0), bevel=.013), KO); q.matrix_world = Matrix.Translation(P(hx + .206, F + .352, hz)) @ Matrix.Rotation(pi / 2, 4, "Z")
q = tint(poly("face", rrect(.128, .530, .036, 6), .006, matte, (0, 0, 0), bevel=.002), lin(46, 46, 50)); q.matrix_world = Matrix.Translation(P(hx + .2475, F + .352, hz)) @ Matrix.Rotation(pi / 2, 4, "Z")
for y, t in ((.462, 7), (.410, -7)): V(box, "bezel", .007, .050, .038, (hx + .250, F + y - .025, hz + .026), bevel=.003, col=lin(16, 16, 18), m=gloss); V(box, "rocker", .010, .038, .027, (hx + .256, F + y - .019, hz + .026), 0, 0, t, bevel=.004, seg=2, col=lin(206, 206, 202), m=gloss)
V(cyl, "dial", .026, .016, (hx + .249, F + .300, hz - .004), rz=-90, n=24, bevel=.005, col=lin(30, 30, 33), m=gloss); V(cyl, "dialring", .033, .003, (hx + .2495, F + .300, hz - .004), rz=-90, n=24, bevel=.001, col=lin(66, 66, 70), m=gloss); V(box, "mark", .002, .012, .003, (hx + .266, F + .306, hz - .004), bevel=0, col=lin(214, 214, 210))
[V(box, "vent", .0015, .0030, .070, (hx + .2512, F + .128 + .010 * k, hz), bevel=0, col=lin(12, 12, 13)) for k in range(5)]; tint(tube("handle", [(hx + .206, F + .640, hz - .070), (hx + .206, F + .672, hz - .058), (hx + .206, F + .678, hz), (hx + .206, F + .672, hz + .058), (hx + .206, F + .640, hz + .070)], .009, gloss, 8), KO, gloss); tint(tube("trim", [(hx + .1635, F + .22, hz + .082), (hx + .1635, F + .50, hz + .082), (hx + .1635, F + .632, hz + .050), (hx + .1635, F + .644, hz)], .0022, gloss, 5), lin(150, 150, 152), gloss)
for x in (-.12, .17): tint(tube("foot", [(hx + x, F + .034, hz - .135), (hx + x, F + .062, hz - .085), (hx + x, F + .088, hz), (hx + x, F + .062, hz + .085), (hx + x, F + .034, hz + .135)], .013, gloss, 8), KO, gloss); [V(cyl, "wheel", .024, .018, (hx + x - .009, F + .024, hz + s * .135), rz=90, bevel=.005, n=16, col=BLACK, base=False) for s in (-1, 1)]
TOPH = F + .6235                                                      # cut foam: soft edges, hollow where it was pressed, never quite square
for (w, h, d, x, z, ry, c, e, sd) in ((.128, .034, .168, .088, .002, 6, (226, 226, 224), (204, 203, 200), 3), (.170, .046, .152, -.082, .004, -4, (214, 206, 150), (196, 160, 132), 8)):
    q = plump("foam", w, h, d, None, (12, 4, 12), r=.013, wr=.0016, seed=sd); v = verts(q); u, t, y = v[:, 0] / w * 2, v[:, 1] / d * 2, v[:, 2] / h; v[:, 0] += .004 * t * (sd % 2 * 2 - 1) + .003 * u * t; v[:, 2] = np.maximum(0, v[:, 2] - y * (.006 * np.exp(-((u - .2) ** 2 + (t + .1) ** 2) / .35) + .003 * np.abs(u) ** 6)); setv(q, v); tint(q, lin(*c)); place([q], hx + x, TOPH, hz + z, ry)
    q = plump("foam", w * .996, h * .34, d * .996, None, (6, 2, 6), r=.004, wr=.0008, seed=sd); tint(q, lin(*e)); place([q], hx + x, TOPH - .0005, hz + z, ry)

# three folded futons, still warm from the sun; each is its own thing so they can become a 
FX, FZ = -8.33, 2.42
for k, (dx, dz, ry, y) in enumerate(((.00, .0, 3, 0), (.012, -.012, 1, .150), (-.01, .01, 5, .300))):
    a, b = plump("fold", .66, .083, .60, futon, (10, 5, 24), 4, r=.040, wr=.0035, seed=20 + k), plump("fold", .66, .083, .60, futon, (10, 5, 24), 4, r=.040, wr=.0035, seed=30 + k); place([b], 0, .070, 0); [soft(q, FUT, .34, (2, 6), (.004, .009)) for q in (a, b)]; fold = tint(tube("piping", [(-.325, .076, -.29), (-.33, .078, .0), (-.325, .076, .29), (0, .074, .305), (.325, .076, .29)], .0035, None, 6, res=4), lin(176, 156, 138)); o = one(f"futon_{k}", a, b, fold); place([o], FX + dx, F + y, FZ + dz, ry)
def roof():                                                          # a sheet for the fort: hidden until they build one
    n = 34; W, D = 1.75, 1.16; o = grid("fort_roof", W, D, n, 26, cotton, (0, 0, 0), 0, None); v = verts(o); x, z = v[:, 0], -v[:, 1]; pk = np.maximum(.0, 1 - np.abs(x + .52) / .30) ** 1.5 + np.maximum(0, 1 - np.abs(x - .55) / .30) ** 1.5; sag = -.055 * np.cos(np.clip(x / .55, -1, 1) * pi / 2) * (1 - .3 * (z / D) ** 2); hang = -np.maximum(0, np.abs(x) - .60) * 1.6; hz_ = -np.maximum(0, np.abs(z) - .36) * 1.05
    v[:, 2] = .05 * pk + sag + hang + hz_ + .012 * n3(np.stack([x, z, 0 * x], 1), 16, 2) + .022 * np.sin(x * 21 + 2 * np.sin(z * 4)) * np.clip((np.abs(z) - .3) * 3, 0, 1); v[:, 0] *= 1 - .12 * np.clip(np.abs(x) - .6, 0, 1); v[:, 1] *= 1 - .18 * np.clip(np.abs(z) - .36, 0, 1) / .3; setv(o, v); mod(o, "SOLIDIFY", thickness=.008, offset=0); o.data.shade_smooth(); soft(o); ix("fort_roof", o); pivot(o, 0, 0, 0); o.matrix_world = Matrix.Translation(P(-6.2, F + 1.300, 4.33)); return o
ROOF = roof()

# ------------------------------------------------------------------ the red cabinets along the west wall
XW = -9.525
def locker(z0, z1, h, d):
    x1 = XW + d; w = z1 - z0; box("locker", d, h - .045, w, (XW + d / 2, F + .045, (z0 + z1) / 2), red, bevel=.006); n = 3
    for x in (XW + .04, x1 - .04):
        for z in (z0 + .04, z1 - .04): V(cyl, "foot", .014, .05, (x, F, z), n=10, bevel=0, col=BLACK)
    for k in range(n):
        dw = w / n; z = z0 + dw * (k + .5); box("ldoor", .012, h - .075, dw - .012, (x1 + .005, F + .060, z), red, bevel=.003)
        for s in range(5): box("louvre", .006, .006, dw * .45, (x1 + .013, F + h - .15 + s * .014, z), red, bevel=.002, seg=1)
        V(cyl, "lock", .011, .012, (x1 + .010, F + h * .52, z + dw * .36), rz=-90, n=16, col=WHITE, m=chrome); box("pull", .010, .055, .012, (x1 + .016, F + h * .52 + .025, z + dw * .36), chrome, bevel=.003)
locker(1.46, 2.92, .57, .43)
pz, pw, pd, ph = 1.14, .46, .58, .63; box("pedestal", pd - .02, ph - .05, pw, (XW + (pd - .02) / 2, F + .05, pz), red, bevel=.006); box("pedestal", pd + .012, .016, pw + .012, (XW + pd / 2, F + ph, pz), red, bevel=.004)
for x in (XW + .05, XW + pd - .07):
    for z in (pz - .18, pz + .18): V(cyl, "castor", .022, .02, (x, F + .024, z), rx=90, n=14, col=BLACK, base=False)
def drawer(y, h, name=None):
    x = XW + pd - .02; L = [box("drawer", .020, h, pw - .012, (x + .010, F + y, pz), red, bevel=.004), tube("handle", [(x + .020, F + y + h * .60, pz - .062), (x + .040, F + y + h * .56, pz - .050), (x + .046, F + y + h * .52, pz), (x + .040, F + y + h * .56, pz + .050), (x + .020, F + y + h * .60, pz + .062)], .0045, chrome, 8)]; return L
drawer(.055, .175); drawer(.236, .175); drawer(.417, .195); V(cyl, "lock", .011, .006, (XW + pd, F + .575, pz - .17), rz=-90, n=16, col=WHITE, m=chrome)

# printer, power bank, sheets, the orange bag, the lap board
T = F + .57; pr = [V(box, "printer", .25, .185, .36, (0, 0, 0), bevel=.022, seg=3, col=lin(232, 229, 220), m=gloss), V(box, "printer", .13, .012, .27, (.015, .180, 0), rz=-6, bevel=.004, col=lin(28, 28, 30), m=gloss), V(box, "printer", .02, .035, .27, (.120, .055, 0), bevel=.003, col=lin(30, 30, 32)), V(box, "printer", .15, .008, .24, (.19, .012, 0), bevel=.003, col=lin(222, 218, 208), m=gloss), leaf("plain", .16, .21, (.19, .022, 0), 90)]
for k in range(4): pr.append(V(box, "printer", .10, .002, .24, (.015, .193, 0), rz=-6, bevel=0, col=lin(60 + k * 8, 60 + k * 8, 62 + k * 8), m=gloss)); pr[-1].matrix_world.translation.x += (k - 1.5) * .024
place(pr, XW + .165, T, 2.62, -4)
V(box, "bank", .075, .020, .13, (-9.22, T + .001, 2.21), 14, bevel=.006, col=lin(228, 226, 222), m=gloss); tint(tube("bank_cord", [(-9.24, T + .012, 2.15), (-9.27, T + .006, 2.08), (-9.36, T + .005, 2.12), (-9.30, T + .005, 2.02), (-9.19, T + .005, 1.98), (-9.16, T + .008, 2.03)], .0028, None, 6), BLACK)
V(box, "board", .335, .004, .37, (-9.30, T + .001, 1.86), -6, bevel=.001, col=lin(118, 110, 98)); cell(o := grid("chalk", .33, .365, 1, 1, art, (-9.30, T + .0068, 1.86), -6), "chalk")
pad(.245, .022, .31, (-9.31, T + .001, 1.60), 84, lin(110, 84, 58)); pad(.235, .012, .31, (-9.30, T + .024, 1.61), 80, lin(38, 66, 150)); pad(.222, .014, .30, (-9.295, T + .037, 1.62), 82, lin(238, 237, 233)); leaf("sketch", .215, .295, (-9.295, T + .052, 1.62), 82, .001, 3)
def bag():
    n, m_ = 30, 13; W, H, D = .33, .185, .115; bm = bmesh.new(); rows = []
    for j in range(m_ + 1):
        t = j / m_; y = H * t; prof = (1 - t ** 2.2) ** .55 * (1 - .15 * (1 - t)) if t < 1 else .0; hw = W / 2 * (.94 + .06 * sin(pi * t)) * (1 - .10 * t ** 3); row = []
        for i in range(n): a = 2 * pi * i / n; ca, sa = cos(a), sin(a); x = hw * math.copysign(abs(ca) ** .55, ca); z = D / 2 * (prof + .06) * math.copysign(abs(sa) ** .8, sa); g = .008 * sin(x * 60 + y * 25) * sin(pi * t) + .006 * sin(x * 120 - y * 60); yy = y - .030 * t * (1 - (2 * x / W) ** 2) ; row.append(bm.verts.new((x, -(z + g * math.copysign(1, sa)), yy)))
        rows.append(row)
    for j in range(m_): [bm.faces.new((rows[j][i], rows[j][(i + 1) % n], rows[j + 1][(i + 1) % n], rows[j + 1][i])) for i in range(n)]
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.calc_volume(signed=True) < 0 and bmesh.ops.reverse_faces(bm, faces=bm.faces); uvbox(bm); L = [from_bm("bag", bm, leather)]
    zip_ = tube("zip", [(x, H + .002 - .030 * (1 - (2 * x / W) ** 2), 0) for x in np.linspace(-.145, .145, 7)], .0035, gold, 6); L.append(zip_)
    P0 = [(-.148, .172, .0), (-.13, .11, .058), (-.06, .055, .075), (.03, .045, .078), (.11, .09, .064), (.148, .172, .0)]
    q = tube("path", P0, .001, None, 4, res=16); v = verts(q).reshape(-1, 4 if len(q.data.vertices) % 4 == 0 else 1, 3).mean(1) if False else None; bpy.data.objects.remove(q)
    t = np.linspace(0, len(P0) - 1, 400); c = np.stack([np.interp(t, range(len(P0)), np.array(P0)[:, k]) for k in range(3)], 1)
    for _ in range(3): c[1:-1] = (c[:-2] + c[1:-1] * 2 + c[2:]) / 4
    for _ in range(40): c[1:-1] = (c[:-2] + c[1:-1] + c[2:]) / 3
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); N = int(s[-1] / .0135)
    for k in range(N):                                                # chain links, every other one turned
        p = np.array([np.interp((k + .5) / N * s[-1], s, c[:, i]) for i in range(3)]); d = np.array([np.interp((k + .9) / N * s[-1], s, c[:, i]) for i in range(3)]) - p; bm = bmesh.new(); R, rr = .0090, .0022; vs = [[bm.verts.new(((R + rr * cos(b)) * cos(a) * 1.15, (R + rr * cos(b)) * sin(a) * .72, rr * sin(b))) for b in np.linspace(0, 2 * pi, 4, endpoint=False)] for a in np.linspace(0, 2 * pi, 8, endpoint=False)]
        for i in range(8): [bm.faces.new((vs[i][j], vs[(i + 1) % 8][j], vs[(i + 1) % 8][(j + 1) % 4], vs[i][(j + 1) % 4])) for j in range(4)]
        o = from_bm("link", bm, gold); o.matrix_world = Matrix.Translation(P(*p)) @ Vector((d[0], -d[2], d[1])).to_track_quat("X", "Z").to_matrix().to_4x4() @ Matrix.Rotation(pi / 2 * (k % 2) + .3, 4, "X"); L.append(o)
    return L
place(bag(), -9.39, T + .068, 1.485, 74, -14, 4)
def lapboard():                                                      # mint body with a triangular grip, a pink writing face, a hollow for the belly
    def outline(k):
        up = [(-.10, .43), (-.085, .455), (.085, .455), (.10, .43), (.115, .375), (.15, .345), (.27, .325), (.31, .285)]; lo = [(.315, .06), (.285, .01), (.23, .0), (.17, .022), (.09, .065), (0, .08)]; return up, lo
    up, lo = outline(0); body = up + lo + [(-x, y) for x, y in lo[-2::-1]] + [(-x, y) for x, y in up[:3:-1]]; tri = [(-.074, .432), (.074, .432), (0, .330)][::-1]; face = [(-.285, .295), (.285, .295), (.300, .28), (.300, .07), (.27, .022), (.225, .014), (.175, .034), (.09, .080), (0, .094), (-.09, .080), (-.175, .034), (-.225, .014), (-.27, .022), (-.300, .07), (-.300, .28)][::-1]
    def round_(L):                                                   # corners cut twice: they read as curves
        for _ in range(2): L = [q for a, b in zip(L, L[1:] + L[:1]) for q in ((a[0] * .78 + b[0] * .22, a[1] * .78 + b[1] * .22), (a[0] * .22 + b[0] * .78, a[1] * .22 + b[1] * .78))]
        return L
    body, face, tri = round_(body), round_(face), [q for a, b in zip(tri, tri[1:] + tri[:1]) for q in ((a[0] * .92 + b[0] * .08, a[1] * .92 + b[1] * .08), (a[0] * .08 + b[0] * .92, a[1] * .08 + b[1] * .92))]
    a = tint(poly("lap", body[::-1], .020, None, bevel=.004, holes=[tri]), lin(74, 212, 176), gloss); b = tint(poly("lap", face, .008, None, (0, 0, .011), bevel=.003), lin(236, 178, 204), gloss); L = [a, b] + [V(cyl, "rivet", .005, .003, (x, y, .011), rx=90, n=10, bevel=0, col=lin(190, 220, 210)) for x, y in ((-.16, .320), (.16, .320))]; return L
place(lapboard(), -9.005, F + .004, 1.80, 90, -11)
pic("poster", .46, .92, (-9.522, F + 1.52, 1.42), 90)
V(box, "switch", .008, .115, .072, (-9.526, F + 1.12, .93), bevel=.003, col=WHITE); V(box, "switch", .010, .045, .018, (-9.522, F + 1.155, .93), bevel=.003, col=WHITE)

# ------------------------------------------------------------------ the desk
DX, DZ, DW, DL, DT = -9.155, 3.96, .74, 1.86, F + .745; top = poly("desk", rrect(DL, DW, .05), .026, oak, (0, 0, 0), bevel=.004); top.data.transform(Matrix.Rotation(-pi / 2, 4, "X")); top.matrix_world = Matrix.Translation(P(DX, DT - .013, DZ)) @ Matrix.Rotation(pi / 2, 4, "Z")
for z in (3.22, 4.70): V(box, "leg", .07, .68, .10, (DX - .08, F + .03, z), bevel=.008, col=lin(196, 196, 194), m=gloss); V(box, "foot", .60, .035, .075, (DX, F, z), bevel=.01, col=lin(196, 196, 194), m=gloss); V(box, "arm", .56, .03, .06, (DX, DT - .058, z), bevel=.005, col=lin(196, 196, 194), m=gloss)
V(box, "beam", .05, .05, 1.42, (DX - .08, DT - .078, DZ), bevel=.004, col=lin(196, 196, 194), m=gloss); V(box, "controls", .05, .022, .13, (DX + .33, DT - .049, 3.30), rz=-8, bevel=.005, col=BLACK, m=gloss); [V(box, "key", .004, .006, .010, (DX + .357, DT - .043, 3.26 + .02 * k), bevel=0, col=lin(210, 210, 210)) for k in range(5)]

# the forest, a good metre wide, standing on the back of the desk and leaning on the wall
PW, PH, lean = 1.17, .775, -4.0; py = DT + .035 + PH / 2 * cos(math.radians(lean)); pw_ = picture("forest_pic", PW, PH, forest, (-9.482, py, 3.885), 90, lean); M = pw_.matrix_world.copy()
for sx, sy, a, b in ((0, 1, PW + .10, .034), (0, -1, PW + .10, .034), (1, 0, .034, PH + .03), (-1, 0, .034, PH + .03)): q = V(box, "frame", a, b, .030, (0, 0, 0), bevel=.004, base=False, col=lin(20, 18, 17), m=gloss); q.matrix_world = M @ Matrix.Translation((sx * (PW / 2 + .033), .004, sy * (PH / 2 + .033)))
for sx, sy, a, b in ((0, 1, PW + .032, .016), (0, -1, PW + .032, .016), (1, 0, .016, PH), (-1, 0, .016, PH)): q = box("fillet", a, b, .012, (0, 0, 0), gold, bevel=.002, seg=1, base=False); q.matrix_world = M @ Matrix.Translation((sx * (PW / 2 + .008), -.004, sy * (PH / 2 + .008)))
ix("forest", pw_)
for u, v_, t in ((-.113, -.212, 4), (.097, -.198, -3)): n = tint(grid("note", .076, .076, 7, 9, None, (0, 0, 0), 0, lambda x, z: (0, 0 + 3.2 * max(0, z + .014 + .25 * x * (1 if u > 0 else -1)) ** 2, 0)), lin(179, 255, 255)); n.matrix_world = M @ Matrix.Translation((u, -.006, v_)) @ Matrix.Rotation(math.radians(t), 4, "Y") @ Matrix.Rotation(pi / 2, 4, "X")

# globe lamp at the near corner
G0 = (-9.33, 3.10); V(lathe, "lamp_base", [(0, 0), (.060, 0), (.062, .006), (.050, .018), (.030, .026), (.030, .034), (0, .034)], (G0[0], DT, G0[1]), n=28, col=WHITE, m=gloss)
lathe("lamp_globe", [(max(1e-4, .136 * sin(a)), .164 - .136 * cos(a)) for a in np.linspace(.20, pi, 20)], (G0[0], DT, G0[1]), opal, 32); ix("lamp_globe", bpy.context.scene.objects["lamp_globe"])
V(box, "speaker", .085, .125, .085, (-8.955, DT, 3.12), 24, bevel=.016, seg=3, col=lin(58, 68, 82)); tint(tube("cable", [(-8.99, DT + .02, 3.10), (-9.03, DT + .004, 3.03), (-9.0, DT - .03, 2.985), (-8.97, F + .45, 2.965), (-9.02, F + .22, 2.96), (-9.05, F + .02, 3.02)], .003, None, 6), BLACK)
WHC = lin(232, 230, 224); tint(tube("cable", [(-8.96, DT + .075, 3.165), (-9.06, DT + .05, 3.22), (-9.13, DT + .005, 3.34), (-9.17, DT + .004, 3.60), (-9.16, DT + .004, 3.90), (-9.19, DT + .004, 4.14), (-9.11, DT + .004, 4.25), (-9.01, DT + .004, 4.17)], .0026, None, 6), WHC); V(box, "tip", .008, .006, .026, (-8.995, DT + .001, 4.155), 35, bevel=.002, col=WHC)
for k, (a, b) in enumerate(((3.0, .0), (3.03, .03))): tint(tube("cable", [(-9.06 + b, DT - .02, a), (-9.0 + b, F + .52, a - .02), (-9.10 - b, F + .30, a + .02), (-8.97 - b, F + .14, a), (-9.10, F + .02, a + .06)], .0026, None, 6), WHC)

# what lies on it, from the window end to the lamp
def stone(x, z, r, c, sq=(1.2, .62, .9), y=0, m=None, s=1):               # a pebble from a wash: a few worn flats, one long side, bands and pits in the colour
    o = ball("stone", 1, (0, 0, 0), None, 3 if r > .0145 else 2); v = verts(o).astype(float); d = v / np.linalg.norm(v, axis=1)[:, None]; g = np.random.default_rng(s * 7 + 1); n = g.normal(0, 1, (9, 3)); n /= np.linalg.norm(n, axis=1)[:, None]; q = d @ n.T; h = g.uniform(.78, .98, 9); R = -np.log(np.exp(-14 * np.minimum(np.where(q > .1, h / np.maximum(q, .1), 3), 1.08)).sum(1)) / 14; R = np.clip(R, .55, 1.08) * (1 + .05 * n3(d, 2.4, s)); p = d * R[:, None] * r * np.array([sq[0], sq[2], sq[1]]) * (1 + g.uniform(-.14, .14, 3)); p[:, 2] = np.maximum(p[:, 2], -.86 * r * sq[1]); setv(o, p)
    band = np.exp(-(((d @ n[0]) * 2.4 + .5 * n3(d, 3, s + 4)) % 1 - .5) ** 2 / .012) * g.uniform(.1, .9); pit = np.clip(n3(d, 16, s + 5) - .9, 0, 1); X.shade(o, np.array(c) * (1 + .22 * n3(d, 4, s + 6))[:, None] * (1 - .5 * pit)[:, None] + (.16 + .5 * np.array(c)) * (band * .55)[:, None], m or gloss); place([o], x, DT + r * sq[1] * .86 + y, z, s * 37); return o
for x, z, w, h, d, c in ((-9.41, 4.80, .09, .055, .06, (150, 62, 40)), (-9.45, 4.71, .05, .085, .05, (172, 84, 50)), (-9.36, 4.74, .045, .035, .05, (120, 48, 34))): V(box, "woodbox", w, h, d, (x, DT, z), x * 40, bevel=.004, col=lin(*c))
for k in range(9): a = k * .7; tint(tube("sprig", [(-9.44, DT + .08, 4.72), (-9.44 + .02 * cos(a), DT + .11, 4.72 + .02 * sin(a)), (-9.44 + .045 * cos(a), DT + .125 + .012 * (k % 3), 4.72 + .045 * sin(a))], .0022, None, 4, res=2), lin(120, 96, 60))
V(cyl, "disc_stand", .018, .010, (-9.36, DT, 4.60), n=18, col=lin(200, 176, 130)); V(cyl, "disc_stand", .003, .035, (-9.36, DT + .008, 4.60), n=8, bevel=0, col=lin(200, 176, 130)); V(cyl, "disc", .040, .010, (-9.36, DT + .078, 4.60), rx=90, ry=70, n=30, col=lin(238, 206, 172), base=False)
leaf("plain", .15, .21, (-9.02, DT, 4.74), 96, .003, 5); leaf("page", .21, .29, (-9.00, DT + .001, 4.46), 96, .002, 6); stone(-9.05, 4.50, .034, lin(28, 26, 48), s=3); stone(-8.98, 4.43, .016, lin(206, 160, 82), s=4); stone(-9.03, 4.40, .018, lin(214, 174, 110), s=5)
pad(.21, .008, .16, (-9.22, DT, 4.40), 78, lin(236, 230, 200)); bg = ball("blue_globe", .036, (-9.21, DT + .008 + .035, 4.38), blue, 3); veins = [tint(tube("vein", [(-9.21 + .0362 * sin(t) * cos(p + t * .8), DT + .043 + .0362 * cos(t), 4.38 + .0362 * sin(t) * sin(p + t * .8)) for t in np.linspace(.3, 2.8, 6)], .0013, None, 4, res=3), lin(110, 206, 226), gloss) for p in (0, 1.4, 2.9, 4.4)]; one("blue_globe", bg, *veins)
leaf("plain", .09, .12, (-9.36, DT, 4.46), 80, .002, 7); leaf("plain", .10, .13, (-9.36, DT, 4.32), 100, .002, 8)
for x, z, r, c, s in ((-9.26, 4.00, .026, (20, 20, 22), 6), (-9.27, 3.85, .020, (58, 42, 44), 7), (-9.235, 3.78, .019, (30, 32, 30), 8), (-9.24, 3.93, .010, (140, 196, 160), 9), (-9.255, 3.38, .014, (150, 206, 170), 10), (-9.27, 3.46, .013, (146, 178, 214), 11), (-9.27, 3.42, .018, (240, 156, 178), 12)): stone(x, z, r, lin(*c), s=s)
V(lathe, "cactus", [(0, 0), (.011, 0), (.014, .02), (.014, .05), (.010, .068), (0, .074)], (-9.41, DT, 4.16), n=12, col=lin(48, 84, 50)); V(ball, "clementine", .015, (-9.17, DT + .013, 3.69), sub=2, squash=(1, .85, 1), col=lin(240, 120, 20)); V(cyl, "thimble", .009, .02, (-9.17, DT, 3.58), n=12, col=BLACK)
def mermaid(x, z): return [V(lathe, "body", [(0, 0), (.006, .001), (.011, .012), (.013, .03), (.009, .046), (.012, .056), (.010, .064), (.005, .068), (0, .069)], (x, DT, z), n=14, col=lin(224, 176, 150)), V(ball, "head", .014, (x, DT + .080, z), sub=2, col=lin(228, 182, 156)), V(ball, "hair", .017, (x - .003, DT + .087, z), sub=2, squash=(1.1, 1, 1.15), col=lin(58, 92, 190)), V(ball, "hair", .013, (x - .006, DT + .066, z + .010), sub=2, squash=(.8, 1.6, .8), col=lin(58, 92, 190)), tint(tube("tail", [(x, DT + .012, z), (x + .018, DT + .008, z + .014), (x + .020, DT + .012, z + .034), (x + .012, DT + .022, z + .046)], .007, None, 8), lin(110, 200, 180))]
def curly(x, z): return [V(lathe, "skirt", [(0, .02), (.026, .020), (.024, .028), (.012, .046), (.010, .066), (.004, .072), (0, .072)], (x, DT, z), n=16, col=lin(36, 128, 84)), V(ball, "head", .019, (x, DT + .088, z), sub=2, col=lin(196, 140, 110))] + [V(ball, "hair", .012, (x - .004 + .018 * cos(a), DT + .101 + .006 * sin(3 * a), z + .018 * sin(a)), sub=1, col=lin(222, 206, 188)) for a in np.linspace(0, 2 * pi, 7, endpoint=False)] + [V(cyl, "leg", .005, .024, (x, DT, z + s * .010), n=8, bevel=0, col=lin(196, 140, 110)) for s in (-1, 1)]
mermaid(-9.33, 3.945); curly(-9.31, 3.705)
pic("card_pink", .105, .145, (-9.375, DT + .073, 3.805), 92, -9); pic("card_red", .095, .130, (-9.375, DT + .066, 3.56), 84, -9)
V(lathe, "bottle", [(0, 0), (.015, 0), (.016, .004), (.016, .058), (.007, .070), (.007, .080), (.010, .081), (.010, .100), (0, .101)], (-9.29, DT, 3.635), n=18, col=lin(18, 17, 18), m=gloss); V(cyl, "label", .0165, .026, (-9.29, DT + .018, 3.635), n=18, bevel=0, col=lin(232, 176, 188)); o = V(cyl, "crystal", .017, .058, (-9.25, DT, 3.60), n=6, r2=.007, bevel=.002, col=lin(232, 224, 200), m=gloss)
for z, c, r in ((3.485, (24, 24, 26), .026), (3.41, (30, 28, 34), .024)): V(lathe, "cup", [(0, 0), (r, 0), (r, .075), (r - .002, .075), (r - .003, .006), (0, .006)], (-9.345, DT, z), n=20, col=lin(*c), m=gloss)
rg = np.random.default_rng(5)
for k, c in enumerate(((240, 210, 60), (54, 120, 200), (236, 230, 210), (220, 90, 60), (240, 236, 226), (60, 60, 64), (180, 140, 90), (90, 170, 130), (230, 226, 216), (200, 60, 90))):
    z = 3.485 if k % 2 else 3.41; a, b, L = rg.uniform(-9, 9), rg.uniform(-11, 11), rg.uniform(.13, .19); V(cyl, "pen", .0042, L, (-9.345 + rg.uniform(-.008, .008), DT + .008, z + rg.uniform(-.008, .008)), n=8, rx=a, rz=b, bevel=0, col=lin(*c), m=gloss)
pad(.215, .010, .30, (-9.03, DT, 3.52), 104, lin(170, 40, 48)); pad(.210, .007, .295, (-9.03, DT + .010, 3.52), 104, lin(240, 239, 236)); leaf("page", .208, .292, (-9.03, DT + .0175, 3.52), 104, .001, 11)
pen = [V(cyl, "pen_b", .0055, .128, (0, 0, 0), n=12, bevel=.001, col=lin(236, 234, 228), m=gloss), V(cyl, "pen_t", .0055, .014, (0, -.014, 0), r2=.0055, n=12, bevel=0, col=lin(190, 170, 120), m=gloss)]; pen[1].scale = (1, 1, 1); PEN = ix("pen", *pen); pivot(PEN, 0, -.014, 0); PEN.matrix_world = Matrix.Translation(P(-9.00, DT + .025, 3.44)) @ Matrix.Rotation(math.radians(20), 4, "Z") @ Matrix.Rotation(pi / 2, 4, "Y")

# the rest of the heap: figures that lean on each other, papers under things, leads that run through it all
def idol(x, z, h, cols, seed, lean=(0, 0), ry=0):                    # a hand-made clay figure: robe, arms round something, head, hair; uneven like a thing that was pinched, not turned
    g = np.random.default_rng(seed); robe, skin, hair = (lin(*c) for c in cols); w = h * g.uniform(.24, .34); o = V(lathe, "idol", [(0, 0), (w * .95, 0), (w * 1.05, h * .06), (w * .86, h * .24), (w * .62, h * .44), (w * .70, h * .56), (w * .42, h * .66), (w * .20, h * .70), (0, h * .71)], (0, 0, 0), n=20, col=robe, m=gloss); v = verts(o); d = v / h; v *= 1 + .07 * n3(d, 9, seed)[:, None]; v[:, 1] *= g.uniform(.7, .85); setv(o, v); X.shade(o, np.array(robe) * (1 + .30 * n3(d, 12, seed + 1))[:, None], gloss)
    hd = V(ball, "idol", h * .13, (g.uniform(-.02, .02) * h, h * .80, h * .02), sub=2, squash=(.92, 1.12, 1), col=skin); hr = ball("idol", h * .155, (0, h * .83, -h * .035), None, 3, (1, 1.1, .95)); v = verts(hr); e = v / (h * .155); v *= (1 + .16 * n3(e, 7, seed + 2))[:, None]; setv(hr, v); X.shade(hr, np.array(hair) * (1 + .4 * n3(e, 14, seed + 3))[:, None], gloss)
    arms = [tint(tube("idol", [(q * w * .55, h * .60, 0), (q * w * .95, h * .44, h * .08), (q * w * .25, h * g.uniform(.34, .46), h * .20)], h * .045, None, 6, res=3), skin if seed % 2 else robe, gloss) for q in (-1, 1)]; place([o, hd, hr, *arms], x, DT, z, ry, *lean)
idol(-9.225, 3.690, .098, ((34, 118, 82), (206, 158, 128), (150, 96, 62)), 3, (6, -5), 70); idol(-9.285, 3.625, .118, ((26, 24, 30), (196, 150, 124), (22, 18, 20)), 4, (-7, 6), 110); idol(-9.262, 3.745, .084, ((196, 150, 118), (218, 178, 150), (120, 70, 48)), 6, (0, 9), 40); idol(-9.335, 3.905, .092, ((66, 82, 170), (214, 172, 146), (52, 84, 186)), 7, (5, 8), 80); idol(-9.318, 3.770, .128, ((168, 160, 150), (186, 178, 168), (150, 144, 138)), 8, (-9, 0), 95)
o = V(ball, "leafshell", 1, (0, 0, 0), sub=3, col=WHITE, m=gloss); v = verts(o).astype(float); v[:, 1] = v[:, 1] * .006 + .010 * (1 - v[:, 0] ** 2 - v[:, 2] ** 2) + .0012 * np.sin(np.arctan2(v[:, 2] + 1.05, v[:, 0]) * 26); v[:, 0] *= .021 * (1 - .35 * v[:, 2]); v[:, 2] = (v[:, 2] + 1) * .030; setv(o, v); X.shade(o, np.array(lin(226, 214, 158)) * (1 + .12 * np.sin(np.arctan2(v[:, 2] + .001, v[:, 0]) * 26))[:, None], gloss); place([o], -9.178, DT, 3.640, 78, -14, 6)
for x, z, q, c, sd in ((-9.215, 3.600, .015, (238, 122, 34), 21), (-9.190, 3.560, .012, (52, 40, 40), 22), (-9.225, 3.545, .017, (212, 176, 140), 23), (-9.288, 3.545, .013, (92, 70, 58), 24), (-9.205, 3.755, .014, (96, 92, 88), 25), (-9.170, 3.815, .013, (44, 40, 46), 26), (-9.30, 3.52, .012, (196, 90, 70), 27), (-9.20, 3.46, .010, (120, 196, 196), 28), (-9.185, 3.43, .012, (196, 214, 160), 29)): stone(x, z, q, lin(*c), s=sd)
o = V(lathe, "heart", [(0, .004), (.028, .004), (.034, .010), (.032, .018), (.028, .017), (0, .012)], (0, 0, 0), n=30, col=lin(238, 178, 196), m=gloss); v = verts(o); a = np.arctan2(v[:, 1], v[:, 0]); v[:, :2] *= (.80 + .30 * np.abs(np.sin(a)) ** .5 * (np.sin(a) > 0) + .16 * np.exp(-((a + pi / 2) / .35) ** 2))[:, None]; setv(o, v); place([o], -9.245, DT, 3.395, 64); [stone(-9.245 + dx, 3.395 + dz, .007, lin(*c), y=.013, s=sd) for dx, dz, c, sd in ((.008, .006, (150, 60, 90), 31), (-.010, .003, (222, 222, 210), 32), (0, -.010, (80, 140, 170), 33))]
X.tangle("lead", -9.285, DT + .001, 3.455, .036, 5, .0016, lin(20, 20, 22), gloss, 5, ((-9.225, DT + .003, 3.425), (-9.19, DT + .002, 3.36))); V(box, "case", .046, .026, .060, (-9.298, DT, 3.452), 24, 0, 8, bevel=.009, seg=3, col=lin(26, 26, 30), m=gloss)
X.tangle("lead", -9.115, DT + .001, 3.245, .050, 4, .0024, WHC, gloss, 8, ((-9.07, DT + .004, 3.13), (-9.01, DT + .003, 3.05), (-8.97, DT - .03, 2.990), (-8.985, F + .50, 2.972))); X.run("lead", ((-9.17, DT + .003, 3.60), (-9.215, DT + .004, 3.50), (-9.16, DT + .008, 3.37), (-9.13, DT + .010, 3.28), (-9.06, DT + .012, 3.20)), .0018, lin(28, 28, 30), gloss, 9, .008, lie=DT + .002)
X.sheaf("sheet", (-9.385, DT, 4.42), (.15, .21), 5, matte, 11, 84, ((.80, .79, .76), (.74, .72, .74), (.72, .80, .82)), .0010, 14, .020, .014, lines=4); X.sheaf("sheet", (-9.045, DT, 4.60), (.20, .27), 4, matte, 12, 96, ((.82, .81, .78), (.80, .78, .70)), .0010, 12, .022, .016, lines=6); X.sheaf("slip", (-9.13, DT, 4.13), (.055, .12), 3, matte, 13, 30, ((.80, .79, .76), (.82, .76, .50)), .0008, 40, .02, .02, lines=3)
X.sheaf("sheet", (-9.045, DT, 3.52), (.232, .315), 3, matte, 14, 112, ((.80, .79, .76), (.74, .75, .80)), .0008, 5, .012, .010)      # under the notebook, sticking out
X.crumple("note", .020, (-8.96, DT, 3.73), lin(238, 236, 230), matte, 15, 3, (1.1, .7, 1)); V(cyl, "tape", .026, .016, (-9.395, DT, 3.335), n=30, bevel=.002, col=lin(206, 190, 150), m=gloss); V(cyl, "tape", .017, .0165, (-9.395, DT, 3.335), n=24, bevel=0, col=lin(90, 80, 66))
for (x, z, ry, L_, c) in ((-9.11, 3.77, 62, .135, (30, 60, 150)), (-9.095, 3.80, 85, .14, (214, 190, 60)), (-9.14, 4.02, 20, .15, (40, 40, 44))): q = V(cyl, "pen", .0040, L_, (0, 0, 0), n=8, bevel=0, col=lin(*c), m=gloss); q.matrix_world = Matrix.Translation(P(x, DT + .0043, z)) @ Matrix.Rotation(math.radians(ry), 4, "Z") @ Matrix.Rotation(pi / 2, 4, "Y")
# between desk and red cabinet: every lead of the room comes down here, knotted, with a power strip hanging in it
for k in range(9): g_ = np.random.default_rng(60 + k); c_ = WHC if k % 3 else BLACK; X.run("lead", ((-9.02 + .03 * k * .7, DT - .012 if k % 2 else DT + .004, 3.045), (-8.965 + .012 * k, DT - .05, 2.985 + .003 * k), (-9.0 + g_.normal(0, .025), F + .52, 2.975), (-8.97 + g_.normal(0, .030), F + .34, 2.985 + g_.normal(0, .008)), (-8.98 + g_.normal(0, .04), F + .20, 2.98), (-9.03 + g_.normal(0, .05), F + .05 + .004 * k, 2.99 + g_.normal(0, .02)), (-9.12 - .02 * k, F + .008, 3.04 + .02 * k)), .0024 if k % 2 else .0030, c_, gloss, 61 + k, .014, lie=F + .005)
X.tangle("lead", -8.985, F + .30, 2.985, .040, 3, .0026, WHC, gloss, 77, flat=3.); X.tangle("lead", -9.02, F + .004, 3.10, .085, 5, .0030, BLACK, gloss, 78); X.tangle("lead", -8.95, F + .010, 3.06, .070, 4, .0026, WHC, gloss, 79)
q = [V(box, "strip", .058, .036, .27, (0, 0, 0), bevel=.007, col=lin(226, 224, 218), m=gloss)] + [V(box, "plug", .034, .036, .032, (.004 * (-1) ** k, .034, -.095 + .058 * k), 8 * (-1) ** k, bevel=.005, col=WHITE if k % 2 else BLACK, m=gloss) for k in range(4)]; place(q, -8.965, F + .195, 2.99, 72, 78, 12)

# under it: the bin with its bag, tidy enough
lathe_b = V(lathe, "bin", [(0, 0), (.105, 0), (.112, .01), (.135, .30), (.138, .30), (.130, .29), (.108, .014), (0, .012)], (-9.12, F, 3.30), n=30, col=BLACK, m=gloss); X.sack("liner", .285, .235, .285, (-9.12, F + .105, 3.30), lin(62, 64, 72), gloss, 41, 20, 1.02); X.crumple("bagtop", .115, (-9.07, F + .245, 3.33), lin(84, 87, 97), gloss, 42, 4, (1.1, .62, 1), 40, .5); X.crumple("bagtop", .075, (-9.19, F + .260, 3.25), lin(70, 72, 82), gloss, 43, 3, (1.2, .7, 1), 30, .5)
for k, (x, z, y) in enumerate(((-9.13, 3.24, .305), (-9.06, 3.25, .29), (-8.90, 3.42, .0))): X.crumple("crumple", .040, (x, F + y, z), WHITE, matte, 50 + k)

# ------------------------------------------------------------------ the chair that turns, with a sheepskin on it
def chair():
    L = []; K = lin(40, 41, 45)
    for k in range(5): a = k * 2 * pi / 5 + .3; e = (.27 * cos(a), .27 * sin(a)); L.append(tint(tube("star", [(0, .115, 0), (e[0] * .5, .105, e[1] * .5), (e[0], .075, e[1])], .017, None, 8), K)); [L.append(V(cyl, "castor", .026, .016, (e[0] - sin(a) * s, .027, e[1] + cos(a) * s), rx=90, ry=-math.degrees(a), n=14, bevel=.004, base=False, col=BLACK)) for s in (-.013, .013)]; L.append(V(cyl, "castor", .009, .04, (e[0], .035, e[1]), n=8, bevel=0, col=BLACK))
    L += [V(cyl, "post", .027, .20, (0, .10, 0), n=18, col=K), V(cyl, "post", .014, .16, (0, .28, 0), n=14, col=lin(90, 92, 96), m=gloss), V(box, "plate", .22, .04, .20, (0, .385, 0), bevel=.012, col=BLACK), tint(tube("lever", [(.0, .40, .06), (.02, .398, .20), (.02, .392, .255)], .005, None, 6), BLACK)]
    s = plump("seat", .47, .075, .47, None, (12, 5, 12), r=.036, wr=.0, seed=1); tint(s, GREY); v = verts(s); v[:, 2] += -.018 * np.exp(-((v[:, 0]) ** 2 + v[:, 1] ** 2) / .02) - .05 * np.clip(-v[:, 1] - .15, 0, 1); q = np.hypot(v[:, 0], v[:, 1]); v[:, :2] *= (1 - .16 * np.clip((q - .24) / .09, 0, 1))[:, None]; setv(s, v); place([s], 0, .425, 0); L.append(s)
    b = plump("back", .42, .30, .050, None, (16, 11, 4), r=.024, wr=0, seed=2); v = verts(b); x, y = v[:, 0].copy(), v[:, 2] - .15; k = np.clip((np.abs(x) / .21) ** 3 * (np.abs(y) / .15) ** 3, 0, 1); v[:, 0] *= 1 - .20 * k; v[:, 2] = .15 + y * (1 - .20 * k); v[:, 1] += (x / .21) ** 2 * -.055 + .020 * (1 - (y / .15) ** 2); setv(b, v); tint(b, GREY); place([b], 0, .615, -.255, 0, -5); L.append(b)     # hollow side faces +z, where the sitter looks
    L += [tint(tube("spine", [(0, .40, -.08), (0, .395, -.235), (0, .46, -.300), (0, .60, -.305), (0, .74, -.288)], .015, None, 8), K), V(box, "spine", .09, .10, .03, (0, .70, -.290), bevel=.012, col=K)]
    # a sheepskin thrown over the seat, a little askew: dented where one sits, rolled over the edge and hanging down unevenly, longest at the front corners. The wool grows in the browser
    n = 44; o = grid("skin", .56, .60, n, n, fleece, (0, .515, .005), 0, lambda x, z: (0, 0, 0)); v = verts(o); x, z = v[:, 0] / .28, -v[:, 1] / .30; t = np.maximum(np.abs(x), np.abs(z)); a = np.arctan2(z, x); u, w = np.cos(a), np.sin(a); R = (np.abs(u) ** 4.2 + np.abs(w) ** 4.2) ** (-1 / 4.2); corner = np.exp(-((np.abs(u) - np.abs(w)) / .30) ** 2)
    r0, rb = .206, .036; hang = .050 + .038 * corner * (1 + .5 * np.sign(w)) + .016 * np.sin(3 * a + .8) + .012 * np.sin(7 * a + 2); reach = t * (r0 + rb * pi / 2 + hang); th = np.clip((reach - r0) / rb, 0, pi / 2); drop = np.maximum(0, reach - r0 - rb * pi / 2); rad = (np.where(reach > r0, r0 + rb * np.sin(th), reach) + drop * (.10 + .22 * np.sin(6 * a + 1.3) * corner)) * R; y = -rb * (1 - np.cos(th)) - drop
    lump = np.stack([u * rad, w * rad * 1.03, y], 1); y = y + (.010 * n3(lump, 22, 3) + .005 * n3(lump, 55, 5)) * np.clip(1.3 - th, 0, 1) - .014 * np.exp(-(rad / .12) ** 2); rad = rad + .010 * n3(lump, 26, 9) * np.clip(th, 0, 1); v = np.stack([u * rad + .008, -w * rad * 1.03, y], 1); setv(o, v); normals_up = o.data; normals_up.update(); return L + [o]
CH = (-8.36, 3.78); c = one("chair", *chair()); pivot(c, 0, 0, 0); c.matrix_world = Matrix.Translation(P(CH[0], F, CH[1])) @ Matrix.Rotation(math.radians(-90 + 28), 4, "Z")    # faces the desk, turned a little

# ------------------------------------------------------------------ signs of life
place(BOOK, -6.32, F + .117, 4.50, 24)
def slipper(left, seed):                                             # a felt slide: foot-shaped sole with a pressed hollow, a band sewn over it, its lining showing, trodden and dusty
    n, m_ = 22, 9; t = np.linspace(0, 1, n + 1); zz = -.130 + .260 * t; hw = .0345 + .0135 * np.sin(np.clip((t - .30) / .70, 0, 1) * pi * .78) - .004 * np.sin(t * pi * 2); hw *= np.sqrt(np.clip(1 - (np.abs(2 * t - 1)) ** 9, .02, 1)) ; cx = (.010 * np.sin(np.clip((t - .35) / .65, 0, 1) * pi / 2) - .004 * np.cos(t * 3)) * (1 if left else -1)
    U_ = np.linspace(-1, 1, m_ + 1); top = [[(cx[j] + hw[j] * u, .022 - .008 * np.exp(-((t[j] - .16) / .13) ** 2 - (u / .7) ** 2) - .006 * np.exp(-((t[j] - .72) / .16) ** 2 - (u / .75) ** 2) + .003 * abs(u) ** 4 + .006 * max(0, t[j] - .85) * 6, zz[j]) for u in U_] for j in range(n + 1)]; ring = lambda y, k: [[(cx[j] + hw[j] * k * u, y + .004 * max(0, t[j] - .85) * 6, zz[j] * (1 if k > .98 else .985)) for u in (-1, 1)] for j in range(n + 1)]
    bm = bmesh.new(); T_ = [[bm.verts.new(P(*q)) for q in row] for row in top]; B_ = [[bm.verts.new(P(*q)) for q in row] for row in ring(.008, 1.03)]; C_ = [[bm.verts.new(P(*q)) for q in row] for row in ring(.0, .97)]
    for j in range(n):
        for i in range(m_): bm.faces.new((T_[j][i], T_[j][i + 1], T_[j + 1][i + 1], T_[j + 1][i]))
        for a_, b_ in ((T_, B_), (B_, C_)):
            for e, e2 in ((0, 0), (-1, 1)): bm.faces.new((a_[j][e], a_[j + 1][e], b_[j + 1][e2], b_[j][e2]))
    for j in (0, n): bm.faces.new([T_[j][i] for i in range(m_ + 1)] + [B_[j][1], C_[j][1], C_[j][0], B_[j][0]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); so = from_bm("slipper", bm, None); v = verts(so); w = np.exp(-(((v[:, 1] + .09) / .03) ** 2 + (v[:, 0] / .025) ** 2)) + np.exp(-(((v[:, 1] - .10) / .03) ** 2 + (v[:, 0] / .028) ** 2)); X.shade(so, np.where((v[:, 2] > .011)[:, None], np.array(lin(178, 150, 130)) * (1 - .38 * np.clip(w, 0, 1) + .10 * n3(v, 60, seed))[:, None], np.array(lin(112, 88, 74))[None]), matte); sharp(so, 40); L = [so]
    nu, nv = 18, 10; W_ = []
    for a_ in np.linspace(0, 1, nv + 1):
        row = []
        for u in np.linspace(-1, 1, nu + 1): z = .010 + .092 * a_ - .018 * (1 - abs(u)) * (1 - a_) + .008 * u * (1 if left else -1); tj = np.clip((z + .130) / .260, 0, 1); h_ = np.interp(tj, t, hw) + .004; c0 = np.interp(tj, t, cx); an = u * pi / 2 * 1.06; row.append((c0 + h_ * math.sin(an), .012 + (.050 - .014 * a_ + .0025 * math.sin(a_ * 9 + u * 3)) * max(0, math.cos(an)) ** .72, z))
        W_.append(row)
    A_ = np.array(W_); bm = bmesh.new(); vv = [[bm.verts.new(P(*q)) for q in row] for row in W_]; [bm.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i])) for j in range(nv) for i in range(nu)]; up = from_bm("slipper", bm, None); v = verts(up); X.shade(up, np.array(lin(158, 104, 104)) * (1 + .10 * n3(v, 70, seed + 1) - .22 * np.clip(1 - v[:, 2] / .030, 0, 1))[:, None], matte); mod(up, "SOLIDIFY", thickness=.005, offset=-1); L.append(up)
    for a_ in (0, 1): L.append(tint(tube("slipper", [tuple(q) for q in A_[a_ * nv][::3]], .0032, None, 6, res=4), lin(214, 192, 176)))
    return L
place(slipper(True, 3), -7.36, F, 4.16, 78); place(slipper(False, 5), -7.385, F + .004, 4.285, 118, 0, 9)
X.skirt((-9.45, 4.919), (-5.10, 4.919), F, (0, -1), matte, 5); X.sill((-8.55, 4.985), (-6.85, 4.985), F + 1.1942, .05, (0, -1), matte, 6, 3)
X.cloth_heap("sock", .19, .10, .050, (-6.98, F, 3.93), lin(58, 60, 70), matte, 7, 40, 24, 18)

TEXTURED = {"duvet"} | {m.name for m in (bedding, forest, art, oak, pine, pink, cotton, futon)}
for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and o.data.uv_layers.active]:      # plain paint needs no picture coordinates; flat zero lets neighbouring faces share their points
    keep_ = [m.name in TEXTURED for m in o.data.materials]
    if all(keep_): continue
    uv = o.data.uv_layers.active.data; a = np.empty(len(uv) * 2, np.float32); uv.foreach_get("uv", a); a = a.reshape(-1, 2)
    for q in o.data.polygons:
        if not keep_[q.material_index]: a[q.loop_start:q.loop_start + q.loop_total] = 0
    uv.foreach_set("uv", a.ravel())
CO = {m.name for m in (matte, gloss, cotton, futon)}
for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.get("ix")]:               # and what nobody reads is not shipped
    names = {m.name for m in o.data.materials}
    if not names & TEXTURED: [o.data.uv_layers.remove(q) for q in list(o.data.uv_layers)]
    if not names & CO: [o.data.color_attributes.remove(q) for q in list(o.data.color_attributes)]
D = {}
for o in bpy.context.scene.objects:
    if o.type == "MESH": k = o.name.split(".")[0]; D[k] = D.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
log("heaviest", sorted(D.items(), key=lambda q: -q[1])[:44])
log("built", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH"), "triangles")
if __name__ == "__main__":
    out = BUILD.parent / "w_house" / "office" / "pv"; args = [a for a in sys.argv[1:] if a not in ("draft", "preview")]
    if "preview" in sys.argv:
        context("shell"); ROOF.hide_render = True; E = F + 1.55
        VIEWS = dict(door=((-7.25, E, .95), (-6.55, F + .7, 3.6), 68), south=((-7.9, E, 1.05), (-8.35, F + .72, 4.3), 66), desk=((-8.1, E + .05, 2.55), (-9.0, F + .72, 4.05), 70), corner=((-7.45, E, 2.75), (-5.75, F + .65, 4.5), 70), window=((-7.6, E, 2.5), (-7.75, F + 1.25, 5.0), 66), forest=((-8.0, F + 1.35, 3.85), (-9.5, F + 1.12, 3.95), 72), printer=((-8.2, F + 1.5, 2.6), (-9.45, F + .75, 2.9), 70), red=((-8.05, F + 1.55, 2.2), (-9.3, F + .52, 1.75), 72), bed=((-7.6, E, 3.0), (-5.2, F + .55, 2.7), 70), futon=((-7.55, F + 1.45, 2.0), (-8.55, F + .3, 2.5), 58), chair=((-7.6, F + 1.35, 3.1), (-8.5, F + .5, 3.95), 46), back=((-6.2, E, 4.55), (-8.2, F + .6, 1.6), 74))
        for k, (e, t, f) in VIEWS.items():
            if args and k not in args: continue
            bpy.context.scene.cycles.transparent_max_bounces = 40; preview(out / f"{k}.png", e, t, f, (360, 640) if DRAFT else (540, 960), 16 if DRAFT else 40, 2.3)
    else:
        from contact import contact
        contact([("desk", DT, DX - DW / 2, DX + DW / 2, DZ - DL / 2, DZ + DL / 2), ("heater", TOPH, hx - .185, hx + .160, hz - .074, hz + .074)], window=(.35, 1), skip=("fort_roof",))
        ROOF.hide_render = True; finish(quality=76)                         # hidden in the .blend too, so the light bake does not see the 
