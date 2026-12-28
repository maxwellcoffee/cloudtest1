"""Pearl, the dog of the game: a small, elderly, creamy white poodle. Everything is computed here.

    dog.py tex     the tile of the coat below the curls, grown strand by strand and rendered (slow, once): dog_tex/coat.npy
    dog.py         wool and lock textures (drawn once: dog_tex/wool.npz, lock.npz), body, ears, face, skeleton, skin weights, curl roots -> play/dog.glb   (OUT=<file> to put it elsewhere). How to run it: README.md, "Rebuild the characters"

Axes are those of the game: x to the dog's left, y up, z forward, metres, feet at y = 0. The glb holds
    fur, wet, eyes   ordinary skinned meshes     coils   POINTS: one root per ringlet or wave, bent in dog.js from the strip 'coil'     curls   POINTS: one root per soft tuft 'card' (wool between the ringlets, short fur of the face, fluff of the back, single flyaway hairs)
"""
import json, math, os, pathlib, struct, sys, io, time
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
CACHE = pathlib.Path(os.environ.get("HUMAN_CACHE", HERE / ".cache")) / "dog_tex"; CACHE.mkdir(parents=True, exist_ok=True); DST = pathlib.Path(os.environ.get("OUT", HERE / "play/dog.glb"))
T0 = time.time(); log = lambda *a: print("##", round(time.time() - T0, 1), *a, flush=True)
rng = np.random.default_rng(11); nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

# ================================================================ 1. curls -> textures (1 unit = 1 cm, seen from +z, growing along +y)
def lock(kind, n, r=rng, k=44):
    """one lock of hair as n strands of k points, root at the origin. ring: a ringlet seen nearly end-on, cork: a ringlet from the side, wave: long loose locks, fuzz: a short soft tuft, wisp: a few fine single curls"""
    t = np.linspace(0, 1, k)[None, :]; one = np.ones((n, 1)); u = lambda a, b, s=(n, 1): r.uniform(a, b, s); sm = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
    if kind in ("ring", "cork", "wisp"):
        hand = r.choice([-1, 1]); stray = r.random((n, 1)) < (.07 if kind != "wisp" else .5); wisp = kind == "wisp"
        if kind == "ring": R, turns, tilt, yc, drift, sp, w = r.uniform(.62, .76), r.uniform(1.05, 1.60), r.uniform(.30, .95), r.uniform(1.00, 1.18), r.uniform(.05, .55), r.uniform(.02, .34), r.uniform(.150, .185)
        elif kind == "cork": R, turns, tilt, yc, drift, sp, w = r.uniform(.46, .58), r.uniform(1.6, 2.2), r.uniform(.95, 1.20), .60, r.uniform(1.15, 1.35), r.uniform(.15, .35), r.uniform(.135, .165)
        else: R, turns, tilt, yc, drift, sp, w = .62, 1.35, .6, .95, .55, .3, .34
        m = 3; b = r.integers(0, m, (n, 1)); pick = lambda a, c: r.uniform(a, c, m)[b]; own = r.permutation(np.linspace(-1, 1, m))[b] * r.uniform(.7, 1.1); lag = u(-.03, .03) + (0 if wisp else pick(-.07, .07)) + stray * u(-.10, .10) + (u(-.35, .35) if wisp else 0); th = -np.pi / 2 + hand * 2 * np.pi * turns * t * (1 + lag); rr = (R + own * .13 * np.minimum(1, t * 4)) * (1 - sp * t) * (1 + u(-.07, .07) + stray * u(-.15, .18) + (u(-.35, .25) if wisp else 0)); go = sm(0, .16, t)
        x, y, z = rr * np.cos(th), yc + drift * t + rr * np.sin(th) * np.cos(tilt), .30 + (0 if wisp else pick(-.08, .12)) + .55 * np.sin(np.pi * t * .8) - rr * np.sin(th) * np.sin(tilt); x, y, z = x * go, y * go, z * go + .02
        a, d = u(0, 6.28), np.sqrt(u(0, 1)) * w * (1 + .5 * stray); fan = (.75 + .25 * go) * (1 - .62 * sm(.55, 1, t) + stray * .5 * t); q = a + 1.6 * t * hand; e = d * np.cos(q) * fan; f = d * np.sin(q) * fan * .62; x = x + e * np.cos(th); y = y + e * np.sin(th); z = z + f      # the lock is a flat, slowly turning ribbon of hair
        cut = 1 - u(0, .08) - (0 if wisp else pick(0, .22)) - (u(0, .3) if wisp else 0)          # not all hairs end together
        i = np.clip(t * cut * (k - 1), 0, k - 1.001); j = i.astype(int); m = i - j; g = lambda v: np.take_along_axis(np.broadcast_to(v, (n, k)), np.broadcast_to(j, (n, k)), 1) * (1 - m) + np.take_along_axis(np.broadcast_to(v, (n, k)), np.broadcast_to(j + 1, (n, k)), 1) * m; x, y, z = g(x), g(y), g(z)
    elif kind == "wave":
        L, waves, m = r.uniform(2.3, 2.45), r.uniform(1.7, 2.5), 5; c = r.integers(0, m, (n, 1)); pick = lambda a, b: r.uniform(a, b, m)[c]; cx = (np.linspace(-.60, .60, m) + r.normal(0, .05, m))[c]; cl, cp, ca, cw, cb = pick(.62, 1.), pick(0, 6.28), pick(.09, .17), pick(.85, 1.15), pick(-.25, .25); stray = (r.random((n, 1)) < .10)
        T = t * cl * (1 - u(0, .28) * u(0, 1)); th = cp + 2 * np.pi * waves * cw * T * (1 + u(-.02, .02) + stray * u(-.12, .12)); A = ca * np.minimum(1, .25 + 2.2 * t) * (1 + u(-.10, .10) + stray * u(0, .5)); a, d = u(0, 6.28), np.sqrt(u(0, 1)) * (.150 + .04 * stray); fan = 1.15 - .98 * t ** 1.3
        x = cx * (1 - .30 * t) + A * np.cos(th) + d * np.cos(a) * fan + cb * T * T + stray * u(-.12, .12) * t; y = L * T + .04 * np.sin(2 * th); z = .2 + (np.abs(cx) < .4) * .12 + .22 * np.sin(np.pi * t * .9) + A * np.sin(th) * .9 + d * np.sin(a) * fan
    else:
        L, m = r.uniform(2.2, 2.4), 9; c = r.integers(0, m, (n, 1)); pick = lambda a, b: r.uniform(a, b, m)[c]; cx = (np.linspace(-.72, .72, m) + r.normal(0, .05, m))[c]; cl, cb, cp, cz = pick(.5, 1.) * (1 - .35 * np.abs(cx)), pick(-.60, .60), pick(0, 6.28), pick(0, .25); stray = (r.random((n, 1)) < .10); a, d = u(0, 6.28), np.sqrt(u(0, 1)) * .16; fan = 1.2 - 1.05 * t + stray * u(-.4, .8) * t
        x = cx * (1 + .10 * t) + d * np.cos(a) * fan + cb * t ** 1.8 + .10 * np.sin(cp + 5 * t) * t + stray * u(-.3, .3) * t * t; y = L * cl * t * (1 - u(0, .30)) - np.abs(cb) * t ** 3 * .35; z = .1 + cz + .28 * np.sin(np.pi * t * .85) + d * np.sin(a) * fan
    return np.stack(np.broadcast_arrays(x, y, z), -1).astype(np.float32)

def shoot(strands, radius, frame, size, name, samples, step=1):
    """strands [n k 3] in frame (x0, y0, x1, y1) -> rgba and normal, both [h w c], row 0 at the bottom"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.threads_mode = "FIXED"; s.render.threads = 2; s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = False; s.cycles.max_bounces = 5; s.cycles.diffuse_bounces = 5; s.cycles.transparent_max_bounces = 4
    s.render.film_transparent = True; s.view_settings.view_transform = "Raw"; s.render.resolution_x = s.render.resolution_y = size; s.render.resolution_percentage = 100; s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_mode = "RGBA"; s.render.image_settings.color_depth = "16"; s.cycles.pixel_filter_type = "GAUSSIAN"; s.cycles.filter_width = 1.2; s.cycles_curves.shape = "THICK"
    n, k = strands.shape[:2]; cu = bpy.data.hair_curves.new("fur"); cu.add_curves([k] * n); cu.attributes["position"].data.foreach_set("vector", strands.ravel()); rad = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); t = np.linspace(0, 1, k); rad.data.foreach_set("value", (np.broadcast_to(radius, n)[:, None] * (1.05 - .55 * t ** 2)).ravel().astype(np.float32)); o = bpy.data.objects.new("fur", cu); bpy.context.collection.objects.link(o)
    w = s.world = bpy.data.worlds.new("w"); w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = .62
    m = bpy.data.materials.new("m"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); dif, tr, mix = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader"); dif.inputs[0].default_value = tr.inputs[0].default_value = (.93, .885, .80, 1); mix.inputs[0].default_value = .28; nt.links.new(dif.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2]); glo, shy = nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeMixShader"); glo.inputs["Roughness"].default_value = .42; shy.inputs[0].default_value = .16; nt.links.new(mix.outputs[0], shy.inputs[1]); nt.links.new(glo.outputs[0], shy.inputs[2]); nt.links.new(shy.outputs[0], out.inputs[0]); cu.materials.append(m)
    pl = bpy.data.meshes.new("skin"); pl.from_pydata([(-20, -20, -.03), (40, -20, -.03), (40, 40, -.03), (-20, 40, -.03)], [], [(0, 1, 2, 3)]); po = bpy.data.objects.new("skin", pl); bpy.context.collection.objects.link(po); po.visible_camera = False; dk = bpy.data.materials.new("dk"); dk.use_nodes = True; dk.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.10, .07, .05, 1); pl.materials.append(dk)      # it lets no light in from behind: roots and gaps go dark
    l = bpy.data.lights.new("s", "SUN"); l.energy = 2.0; l.angle = .35; lo = bpy.data.objects.new("s", l); bpy.context.collection.objects.link(lo); lo.rotation_euler = (math.radians(36), math.radians(8), 0)   # from the root side: above, on the flanks and legs
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); bpy.context.collection.objects.link(c); s.camera = c; x0, y0, x1, y1 = frame; c.data.type = "ORTHO"; c.data.ortho_scale = max(x1 - x0, y1 - y0); c.location = ((x0 + x1) / 2, (y0 + y1) / 2, 20); s.render.pixel_aspect_x = 1
    def go(f):
        s.render.filepath = str(f); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(str(f)); im.colorspace_settings.name = "Non-Color"; a = np.zeros(size * size * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(size, size, 4)
    rgba = go(CACHE / f"{name}_c.exr"); geo, em, add = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeVectorMath"); add.operation = "MULTIPLY_ADD"; add.inputs[1].default_value = add.inputs[2].default_value = (.5, .5, .5); nt.links.new(geo.outputs["Normal"], add.inputs[0]); nt.links.new(add.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0]); s.cycles.samples = 16; s.cycles.max_bounces = 0; nor = go(CACHE / f"{name}_n.exr"); log(name, "rendered", n, "strands"); return rgba, nor

def textures(what):
    big = int(os.environ.get("TEX", 1280))
    # the coat below: the same curls packed close, a tile of 8 cm that repeats
    W, S = 8., []; N = 150; g = rng.random((N, 2)); 
    for _ in range(12):                                        # spread the roots evenly
        d = g[:, None] - g[None]; d -= np.round(d); l = np.linalg.norm(d, axis=-1) + np.eye(N); g = (g + (d / l[..., None] * np.maximum(0, .096 - l)[..., None]).sum(1) * .3) % 1
    for i in range(N):
        a = lock(["ring", "ring", "ring", "cork"][i % 4], 110, k=30) * rng.uniform(.62, .84); a[..., 1] -= .85; th = rng.uniform(0, 6.28); co, si = math.cos(th), math.sin(th); b = a.copy(); b[..., 0] = a[..., 0] * co - a[..., 1] * si + g[i, 0] * W; b[..., 1] = a[..., 0] * si + a[..., 1] * co + g[i, 1] * W; b[..., 2] = a[..., 2] * .8 + rng.uniform(0, .25)
        for dx in (-W, 0, W):
            for dy in (-W, 0, W):
                e = b + np.array([dx, dy, 0], np.float32)
                if e[..., 0].max() > -.6 and e[..., 0].min() < W + .6 and e[..., 1].max() > -.6 and e[..., 1].min() < W + .6: S.append(e)
    m = 9000; p = rng.random((m, 1, 2)) * (W + 1) - .5; t = np.linspace(0, 1, 30)[None, :, None]; d = nrm(rng.normal(0, 1, (m, 1, 2))); e = np.concatenate([p + d * t * .8 + .12 * np.sin(t * 9 + rng.random((m, 1, 1)) * 6) * d[..., ::-1] * [1, -1], np.broadcast_to(.02 + .15 * np.sin(np.pi * t), (m, 30, 1))], -1); S.append(e.astype(np.float32))
    c, n = shoot(np.concatenate(S), .0145, (0, 0, W, W), min(1024, big), "coat", int(os.environ.get("SPP", 48))); np.save(CACHE / "coat.npy", np.concatenate([c, n], -1))

if __name__ == "__main__" and sys.argv[1:2] == ["tex"]: textures(sys.argv[2:] or ["coat"]); sys.exit()

def stamp(P, wd, val, H, W):
    """many hairs drawn as round splats, the nearest on top. P [n k 3] in pixels (x, y up, z), wd and val [n k] -> brightness, cover, height, sideways normal"""
    n, k = P.shape[:2]; r = int(np.ceil(wd.max() / 2)); X, Y, Z, V, D = [], [], [], [], []; d = np.gradient(P, axis=1)[..., :2]; d /= np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-6)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            q = np.hypot(dx, dy) / np.maximum(wd / 2, .5); on = q <= 1.05; 
            if not on.any(): continue
            a = P[on]; side = (dx * d[on][:, 1] - dy * d[on][:, 0]) / np.maximum(wd[on] / 2, .5); h = np.sqrt(np.clip(1 - q[on] ** 2, 0, 1)); X.append(np.round(a[:, 0]).astype(int) + dx); Y.append(np.round(a[:, 1]).astype(int) + dy); Z.append(a[:, 2] + h * wd[on] * .5); V.append(val[on] * (.80 + .20 * h)); D.append(np.stack([side * d[on][:, 1], -side * d[on][:, 0]], 1))
    X, Y, Z, V = (np.concatenate(q) for q in (X, Y, Z, V)); D = np.concatenate(D); m = (X >= 0) & (X < W) & (Y >= 0) & (Y < H); o = np.argsort(Z[m], kind="stable"); I = (Y[m] * W + X[m])[o]; img, al, hgt, nn = np.zeros(H * W), np.zeros(H * W), np.zeros(H * W), np.zeros((H * W, 2)); img[I] = V[m][o]; al[I] = 1; hgt[I] = Z[m][o]; nn[I] = D[m][o]; return img.reshape(H, W), al.reshape(H, W), hgt.reshape(H, W), nn.reshape(H, W, 2)
def kept(name, f):
    p = CACHE / (name + ".npz")
    if p.exists(): z = np.load(p); return z["c"], z["a"], z["n"]
    c, a, n = f(); np.savez(p, c=c, a=a, n=n); return c, a, n
def reduce(q, img, al, hgt, nn): f = lambda a: a.reshape(a.shape[0] // q, q, a.shape[1] // q, q, *a.shape[2:]).mean((1, 3)); A = f(al); c = f(img * al) / np.maximum(A, 1e-3); n = f(nn * al[..., None]) / np.maximum(A, 1e-3)[..., None]; return c, A, f(hgt * al) / np.maximum(A, 1e-3), n

def wool(n=320, r=None):
    """sixteen cells: two rows of wool tufts (many fine curly hairs that lean together in soft clumps and end singly), a row of short soft face fur, a row of a few single hairs for the outline -> colour, cover, normal"""
    r = r or np.random.default_rng(23); q = 3; S = n * q; rows = []
    for row in range(4):
        out = []
        for col in range(4):
            loose = row == 1; fur, wisp = row == 2, row == 3; m, k = [330, 260, 420, 13][row], 420; C = [11, 8, 12, 9][row]; c = r.integers(0, C, m)[:, None]; t = np.linspace(0, 1, k)[None]; g = lambda a, b: r.uniform(a, b, C)[c]; u = lambda a, b: r.uniform(a, b, (m, 1)); lean, cl, ph, tu, ra = g(-.62, .62), g(.62, 1.), g(0, 6.28), g(1.0, 2.1) * r.choice([-1, 1], C)[c], g(.065, .125) * [1, 1.2, .28, 1.25][row]; tu = tu * [1, 1, .30, .9][row]; lean = lean * [1, 1, .60, 1][row]; stray = (r.random((m, 1)) < (1 if wisp else .20)); x0 = (r.permutation(np.linspace(-.25, .25, C)))[c] + r.normal(0, .035, (m, 1)); cl = cl * (1 - .50 * (np.abs(x0) / .30) ** 2)
            L = cl * [.84, .96, .92, .96][row] * u(.62, 1.0); T = t * L; th = ph + 6.28 * tu * t * (1 + stray * u(-.3, .3)) + u(-.35, .35); R = (ra * (1 + u(-.25, .25)) + stray * u(0, .05)) * np.minimum(1, t * 3); off = u(-1, 1) * .050 * (1.1 - .75 * t)
            x = x0 * (.80 + .55 * t) + lean * T * .75 + R * np.cos(th) + off + stray * u(-.10, .10) * t * t; y = .012 + T * np.sqrt(np.maximum(.2, 1 - (lean * .75) ** 2)) + R * np.sin(th) * .55; z = .25 * g(0, 1) + .10 * np.sin(3.1 * t) + R * np.sin(th) + .02 * u(-1, 1); x = .47 * np.tanh(x / .47)
            wd = np.broadcast_to(u(.0075, .0110) * (1.25 if wisp else 1) * (1.08 - .62 * t ** 2) * S, (m, k)); lit = .5 + .5 * np.sin(th + .6); val = (.80 + .20 * np.clip((z - z.min()) / np.ptp(z), 0, 1)) * (.90 + .10 * lit) * u(.92, 1.04) * g(.95, 1.03) * (.86 + .14 * np.minimum(1, t * 2.2)); val = np.minimum(1.04, val * (1.12 if wisp else 1)); P = np.stack([(x + .5) * S, np.clip(y, .004, .99) * S, z * S], -1); out.append(reduce(q, *stamp(P, wd, np.broadcast_to(val, (m, k)), S, S)))
        rows.append([np.concatenate([o[i] for o in out], 1) for i in range(4)])
    c, a, h, nn = (np.concatenate([q_[i] for q_ in rows], 0) for i in range(4)); N = nrm(np.concatenate([nn * .55, np.ones((*a.shape, 1))], -1)); return c[..., None] ** np.array([.94, 1.02, 1.16]) * np.array([1., .985, .95]), a, N
def strands_atlas(n=512, r=None):
    """four locks side by side (u across, v from root to tip): fine hairs lying softly together, loose at both edges, running out to a point of a few single hairs"""
    r = r or np.random.default_rng(5); q = 4; H, W, out = n * 2, n // 4 * q, []
    for k in range(4):
        m, K = 210, 700; t = np.linspace(0, 1, K)[None]; u = lambda a, b: r.uniform(a, b, (m, 1)); C = 4; c = r.integers(0, C, m)[:, None]; cx = (np.linspace(-.15, .15, C) + r.normal(0, .02, C))[c]; stray = r.random((m, 1)) < .24; own = r.normal(0, .115, (m, 1)); narrow = np.interp(t, [0, .10, .5, 1], [.55, 1, .92, .30])
        x = .5 + (own + cx * .55) * narrow + .016 * np.sin(6.28 * (t * u(.6, 1.8) + u(0, 1))) + stray * (u(-.24, .24) * t ** 1.3 + .05 * np.sin(6.28 * (t * u(1., 3.) + u(0, 1))) * t ** .5); L = np.where(r.random((m, 1)) < .55, u(.86, 1.0), u(.55, .90)); y = .003 + t * L * .99; z = .5 * np.sqrt(np.clip(1 - ((x - .5) / .36) ** 2, 0, 1)) + u(-.12, .12) - .5 * stray * r.random((m, 1)); x = np.clip(x, .02, .98)
        wd = np.broadcast_to(u(.020, .030) * (1.05 - .6 * t ** 2) * W, (m, K)); val = u(.90, 1.03) * r.uniform(.95, 1.02, C)[c] * (.93 + .07 * z / .6); out.append(reduce(q, *stamp(np.stack([x * W, y * H, z * W], -1), wd, np.broadcast_to(val, (m, K)), H, W)) )
    c, a, h, nn = (np.concatenate([o[i] for o in out], 1) for i in range(4)); N = nrm(np.concatenate([nn * .40, np.ones((*a.shape, 1))], -1)); return c[..., None] ** np.array([.94, 1.02, 1.16]) * np.array([1., .985, .95]), a, N

# ================================================================ 2. the skeleton: joints of the standing dog, all axes along the world's (dog.js turns them)
BONES = [("root", None, (0, 0, 0)), ("hips", "root", (0, .262, -.115)), ("spine1", "hips", (0, .272, -.055)), ("spine2", "spine1", (0, .275, .005)), ("chest", "spine2", (0, .268, .060)), ("neck1", "chest", (0, .292, .112)), ("neck2", "neck1", (0, .326, .143)), ("head", "neck2", (0, .364, .163)),
    ("jaw", "head", (0, .364, .205)), ("tongue1", "jaw", (0, .3625, .229)), ("tongue2", "tongue1", (0, .3625, .247)), ("tongue3", "tongue2", (0, .3625, .261)), ("tail1", "hips", (0, .276, -.170)), ("tail2", "tail1", (0, .293, -.188)), ("tail3", "tail2", (0, .308, -.197))]
for s, k in (("L", 1), ("R", -1)):
    BONES += [("lid" + s, "head", (.0238 * k, .3985, .2278)), ("ear1" + s, "head", (.046 * k, .420, .168)), ("ear2" + s, "ear1" + s, (.066 * k, .388, .170)), ("ear3" + s, "ear2" + s, (.0715 * k, .354, .172)),
        ("scap" + s, "chest", (.036 * k, .294, .078)), ("arm" + s, "scap" + s, (.046 * k, .212, .116)), ("fore" + s, "arm" + s, (.050 * k, .165, .070)), ("paw" + s, "fore" + s, (.050 * k, .072, .082)), ("toe" + s, "paw" + s, (.050 * k, .020, .096)),
        ("thigh" + s, "hips", (.040 * k, .246, -.122)), ("shin" + s, "thigh" + s, (.050 * k, .168, -.084)), ("hock" + s, "shin" + s, (.050 * k, .085, -.158)), ("foot" + s, "hock" + s, (.050 * k, .020, -.146))]
BI = {b[0]: i for i, b in enumerate(BONES)}; BP = np.array([b[2] for b in BONES], np.float64)

# ================================================================ 3. the body as soft volumes. Every volume belongs to a bone, which also gives the skin weights
def ell(p, c, r): c, r = np.asarray(c), np.asarray(r); q = (p - c) / r; k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / r, axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def cap(p, a, b, ra, rb, flat=1.): S = np.array([1 / flat, 1, 1]); a, b, p = np.asarray(a) * S, np.asarray(b) * S, p * S; d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return (np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)) * (flat if flat < 1 else 1)
def smin(L, k): L = np.stack(L); m = L.min(0); return m - k * np.log(np.exp(-(L - m) / k).sum(0))
BODY = [("hips", ell, (0, .262, -.117), (.069, .076, .071)), ("spine1", ell, (0, .264, -.058), (.069, .076, .062)), ("spine2", ell, (0, .256, .000), (.068, .076, .060)), ("chest", ell, (0, .248, .058), (.067, .081, .066)), ("chest", ell, (0, .244, .100), (.054, .062, .045)),
    ("neck1", cap, (0, .282, .094), (0, .322, .134), .061, .057), ("neck2", cap, (0, .326, .138), (0, .366, .156), .053, .046), ("head", ell, (0, .400, .178), (.050, .045, .052)), ("head", ell, (0, .431, .170), (.048, .036, .049)), ("head", ell, (0, .428, .205), (.034, .022, .024)), ("head", cap, (0, .3845, .212), (0, .3770, .2655), .0262, .0176),
    ("tail1", cap, (0, .270, -.163), (0, .292, -.187), .0150, .0115), ("tail2", cap, (0, .292, -.188), (0, .307, -.197), .0115, .0108), ("tail3", cap, (0, .309, -.197), (0, .318, -.198), .0108, .0100)]
for s, k in (("L", 1), ("R", -1)):
    BODY += [("head", ell, (.025 * k, .375, .200), (.024, .024, .026)), ("head", ell, (.036 * k, .384, .188), (.026, .031, .030)), ("scap" + s, ell, (.034 * k, .252, .090), (.036, .052, .040)), ("arm" + s, cap, (.045 * k, .215, .106), (.049 * k, .172, .078), .033, .030), ("fore" + s, cap, (.050 * k, .163, .072), (.050 * k, .080, .081), .0255, .0190), ("paw" + s, cap, (.050 * k, .072, .083), (.050 * k, .030, .092), .0185, .0180), ("toe" + s, ell, (.050 * k, .0190, .101), (.0225, .0185, .0265)),
        ("thigh" + s, ell, (.040 * k, .222, -.108), (.036, .058, .050)), ("thigh" + s, cap, (.045 * k, .205, -.105), (.050 * k, .170, -.090), .036, .031), ("shin" + s, cap, (.050 * k, .165, -.088), (.050 * k, .090, -.150), .0285, .0185), ("hock" + s, cap, (.050 * k, .085, -.156), (.050 * k, .030, -.147), .0180, .0178), ("foot" + s, ell, (.050 * k, .0190, -.136), (.0222, .0185, .0265))]
EARS = [(n + s, f, *(tuple(np.array(q) * ([k, 1, 1])) if hasattr(q, "__len__") else q for q in a), .46) for s, k in (("L", 1), ("R", -1)) for n, f, *a in (("ear1", cap, (.042, .424, .168), (.064, .392, .169), .020, .027), ("ear2", cap, (.0655, .391, .169), (.0715, .356, .171), .027, .031), ("ear3", cap, (.0715, .355, .171), (.0705, .328, .171), .031, .026))]
EYE = np.array([.0238, .3985, .2278]); RE = .0116
def field(p, prims, k=.012): return smin([f(p, *a) for _, f, *a in prims], k)
def f_body(p): d = field(p, BODY); s = p * [1, 1, 1]; s = np.concatenate([np.abs(p[..., :1]), p[..., 1:]], -1); e = np.linalg.norm(s - EYE - [.0005, 0, .001], axis=-1) - .0132; return -smin([-d, e], .0022)
def f_ears(p): return field(p, EARS, .008)
def f_jaw(p): return smin([cap(p, (0, .3580, .205), (0, .3545, .2600), .0150, .0104), ell(p, (0, .3545, .225), (.0165, .0125, .034))], .004)
def f_nose(p): p = p - np.array([0, -.0008, .0088]); q = np.concatenate([np.abs(p[..., :1]), p[..., 1:]], -1); d = smin([ell(p, (0, .3864, .2728), (.0106, .0082, .0080)), ell(p, (0, .3808, .2745), (.0052, .0060, .0053))], .002); h = np.linalg.norm((q - [.0057, .3845, .2805]) * [1, 1.2, .8], axis=-1) - .0026; g = np.hypot(p[..., 0] / .7, p[..., 2] - .2815) - .0011; return -smin([-d, h, g], .0007)

def nets(f, lo, hi, h):
    """a closed surface round f < 0: naive surface nets, then slid onto the exact surface"""
    ax = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]; n = [len(a) for a in ax]; G = np.stack(np.meshgrid(*ax, indexing="ij"), -1); v = np.stack([f(G[i]) for i in range(n[0])]).astype(np.float32); s = v < 0; c = np.zeros([q - 1 for q in n], np.int32)
    for a in (0, 1):
        for b in (0, 1):
            for d in (0, 1): c += s[a:n[0] - 1 + a, b:n[1] - 1 + b, d:n[2] - 1 + d]
    I = np.argwhere((c > 0) & (c < 8)); idx = -np.ones(c.shape, np.int64); idx[tuple(I.T)] = np.arange(len(I)); P, W = np.zeros((len(I), 3)), np.zeros((len(I), 1)); K = np.array([(a, b, d) for a in (0, 1) for b in (0, 1) for d in (0, 1)])
    for a in range(8):
        for b in range(a + 1, 8):
            if np.abs(K[a] - K[b]).sum() != 1: continue
            va, vb = v[tuple((I + K[a]).T)], v[tuple((I + K[b]).T)]; m = (va < 0) != (vb < 0); t = np.where(m, va / np.where(va == vb, 1, va - vb), 0)[:, None]; P += (K[a] + t * (K[b] - K[a])) * m[:, None]; W += m[:, None]
    P = (P / W + I) * h + np.array(lo); Q = []
    for d in range(3):
        u, w = (d + 1) % 3, (d + 2) % 3; a = [slice(1, -1)] * 3; a[d] = slice(0, -1); b = list(a); b[d] = slice(1, None); A, B = s[tuple(a)], s[tuple(b)]
        for flip in (0, 1):
            E = np.argwhere((A & ~B) if not flip else (~A & B)); o = np.ones(3, int); o[d] = 0; E = E + o; eu, ew = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[w]; q = np.stack([idx[tuple((E - x).T)] for x in (eu + ew, ew, 0 * eu, eu)], 1); Q.append(q if not flip else q[:, ::-1])
    Q = np.concatenate(Q); assert (Q >= 0).all()
    for _ in range(3): P -= f(P)[:, None] * grad(f, P)
    return P, Q
def grad(f, p, e=4e-4): return nrm(np.stack([f(p + e * np.eye(3)[i]) - f(p - e * np.eye(3)[i]) for i in range(3)], -1))
def thin(P, Q, tris, keep=None):
    """fewer triangles where the shape is simple; keep: 0..1 per vertex, how much to protect"""
    import bpy
    me = bpy.data.meshes.new("t"); me.from_pydata(P.tolist(), [], Q.tolist()); o = bpy.data.objects.new("t", me); bpy.context.collection.objects.link(o); m = o.modifiers.new("d", "DECIMATE"); m.ratio = tris / (2 * len(Q)); m.use_collapse_triangulate = True
    if keep is not None:
        g = o.vertex_groups.new(name="k"); [g.add([i], float(w), "REPLACE") for i, w in enumerate(1 - keep)]; m.vertex_group = "k"; m.vertex_group_factor = 3.
    e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); e.calc_loop_triangles(); p = np.zeros(len(e.vertices) * 3); e.vertices.foreach_get("co", p); t = np.zeros(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get("vertices", t); bpy.data.objects.remove(o); return p.reshape(-1, 3), t.reshape(-1, 3)
def skin(p, prims, k=.0085, T=None):
    """weights from the volumes: each vertex belongs to the bones whose volumes it is on, softly"""
    W = np.zeros((len(p), len(BONES))); D = np.stack([f(p, *a) for _, f, *a in prims], 1); D -= D.min(1, keepdims=True)
    for i, q in enumerate(prims): W[:, BI[q[0]]] += np.exp(-D[:, i] / k)
    for a, b in (("L", "R"), ("R", "L")):                      # nothing of the left leg pulls at the right one
        m = p[:, 0] * (1 if a == "L" else -1) < -.004; W[np.ix_(m, [BI[n + a] for n in ("scap", "arm", "fore", "paw", "toe", "thigh", "shin", "hock", "foot", "ear1", "ear2", "ear3")])] = 0
    W /= W.sum(1, keepdims=True)
    if T is not None:
        from scipy.sparse import coo_matrix
        e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(p), len(p))).tocsr(); A.data[:] = 1; d = np.asarray(A.sum(1))
        for _ in range(3): W = .5 * W + .5 * (A @ W) / d
    return W
def four(W): J = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, J, 1); w /= w.sum(1, keepdims=True); q = np.round(w * 255).astype(int); q[:, 0] += 255 - q.sum(1); return J.astype(np.uint8), q.astype(np.uint8)
def rigid(p, b): W = np.zeros((len(p), len(BONES))); W[:, BI[b]] = 1; return W

# ================================================================ 4. colours (linear)
CREAM, WARM, WHITE = np.array([.91, .825, .695]), np.array([.86, .725, .565]), np.array([.965, .920, .835]); mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]; step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def noise(p, s, seed=0): r = np.random.default_rng(seed); K = r.normal(0, 1, (10, 3)) * s; f = r.uniform(0, 6.28, 10); return np.sin(p @ K.T + f).mean(-1) * 1.6      # smooth, about -1 .. 1
def coat(p, ear=False):
    a = np.abs(p[:, 0]); c = mix(WHITE, CREAM, .35 + .45 * noise(p, 38) + .25 * noise(p, 110, 1)); c = mix(c, WARM, .34 * step(.10, .02, p[:, 1])); c = mix(c, WARM, .42 * step(.225, .262, p[:, 2]) * step(.33, .35, p[:, 1]))          # feet, muzzle
    if ear: c = mix(c, WARM, .22 + .30 * noise(p, 60, 2) + .20 * step(.40, .33, p[:, 1]))
    q = np.stack([a, p[:, 1], p[:, 2]], 1); A, B = np.array([.0165, .3875]), np.array([.0205, .3740]); t = np.clip(((q[:, :2] - A) @ (B - A)) / ((B - A) @ (B - A)), 0, 1); d = np.linalg.norm(q[:, :2] - A - t[:, None] * (B - A), axis=1); c = mix(c, np.array([.60, .33, .205]), .34 * step(.0060, .0010, d) * (1 - .65 * t) * step(.205, .222, p[:, 2]))      # a very light tear stain
    side = step(.0150, .0215, a) * step(.032, .024, a) * step(.222, .236, p[:, 2]) * step(.392, .384, p[:, 1]) * step(.352, .360, p[:, 1]); c = c * (1 - .07 * side)[:, None]      # the muzzle stands out from the cheeks
    e = np.linalg.norm(q - EYE, axis=1); c = mix(mix(c, np.array([.50, .37, .30]), .35 * step(.0205, .0172, e)), np.array([.045, .028, .022]), step(.0172, .0156, e)); return c
def shade(p, n, fs):
    """how open the place is: between the legs, under the ears and in the folds of the neck it is darker"""
    o = np.ones(len(p)); full = lambda q: np.min([f(q) for f in fs], 0)
    for h, w in ((.012, .30), (.030, .32), (.060, .25)): o -= w * np.clip(1 - full(p + n * h) / h, 0, 1.3)
    return np.clip(o, .28, 1)

# ================================================================ 5. where each curl card is rooted, which way it lies, how long it is
def rand_on(P, T, n):
    A = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) / 2; t = rng.choice(len(T), n, p=A / A.sum()); r = rng.random((n, 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]; b = np.stack([1 - r.sum(1), r[:, 0], r[:, 1]], 1); return t, b, A.sum()
def curls(P, T, N, W, kind, O, wooly=False):
    from scipy.spatial import cKDTree
    t, b, area = rand_on(P, T, {"body": 130000, "ears": 20000, "jaw": 5000, "lid": 3000}[kind]); at = lambda X: (X[T[t]] * b[..., None]).sum(1); p, n, w, o = at(P), nrm(at(N)), at(W), (O[T[t]] * b).sum(1); a = np.abs(p[:, 0]); q = np.stack([a, p[:, 1], p[:, 2]], 1); B = lambda *k: sum(w[:, BI[x]] for x in k); M = len(p)
    legs = sum(B(*(x + s for x in ("arm", "fore", "paw", "thigh", "shin", "hock"))) for s in "LR"); low = step(.060, .035, p[:, 1]); head = B("head", "jaw"); eye = np.linalg.norm(q - EYE, axis=1); nose = np.linalg.norm(p - [0, .384, .286], axis=1); muz = head * step(.198, .220, p[:, 2]) * step(.418, .404, p[:, 1]); face = np.maximum(muz, head * step(.048, .032, eye)); cheek = head * step(.176, .190, p[:, 2]) * step(.428, .412, p[:, 1]); face = np.maximum(face, cheek); top = head * step(.400, .418, p[:, 1]) * (1 - face); tail = B("tail1", "tail2", "tail3")
    fluff = np.clip(step(.225, .285, p[:, 1]) * step(.075, -.02, p[:, 2]) + .8 * step(-.10, -.15, p[:, 2]) * step(.17, .23, p[:, 1]) + .22 * noise(p, 30, 9), 0, 1) * (1 - np.clip(legs * 1.2, 0, 1)) * (1 - head)      # back and rump: brushed-out fluff; shoulders, flanks and legs: ringlets
    kn, L, Wd, gap, lift, jit = np.zeros(M, int), np.full(M, .0066), np.full(M, .0036), np.full(M, .0086), np.full(M, .0085), np.full(M, 1.0); flow = np.tile(np.array([0, -.75, -.65]), (M, 1)); u = rng.random(M)
    def put(m, k=None, l=None, wd=None, g=None, li=None, j=None, f=None):
        if k is not None: kn[m] = k if np.isscalar(k) else k[m]
        for arr, v in ((L, l), (Wd, wd), (gap, g), (lift, li), (jit, j)):
            if v is not None: arr[m] = v if np.isscalar(v) else v[m]
        if f is not None: flow[m] = np.broadcast_to(f, (M, 3))[m]
    def waves(m, share, l, wd, g): e = m & (u < share); kn[e] = 1; L[e] = l; Wd[e] = wd; gap[e] = g
    if wooly: put(u < 2, k=4, l=.0120, wd=.0150, g=.0076, li=.85, j=1.6); put(fluff > .35, l=.0175, wd=.0205, g=.0068, li=.85, j=1.9); put(legs > .5, l=.0105, wd=.0135, g=.0074, li=.8, f=(0, -1, -.1)); put(low > .5, l=.0080, wd=.0105, g=.0066, li=.6, f=(0, -.8, .5)); put(tail > .5, l=.0125, wd=.0150, g=.0070, li=1.0, f=(0, .4, -.7)); put(head > .5, l=.0150, wd=.0180, g=.0082, li=.9, f=p - [0, .425, .235]); put(top > .5, l=.0190, wd=.0210, g=.0082, li=1.0, f=p - [0, .452, .200]); kind == "ears" and put(u < 2, l=.0190, wd=.0170, g=.0085, li=.45, j=.5, f=(0, -1, 0))
    elif kind == "ears": put(u < 2, l=.0052, wd=.0026, g=.0074, li=.0060, j=.45, f=(0, -1, 0)); waves(p[:, 1] > 0, .80, .036, .0030, .0068); L[(kn == 1) & (p[:, 1] < .352)] = .026
    elif kind == "jaw": put(u < 2, k=2, l=.0140, wd=.0150, g=.0042, li=.34, j=.35, f=p - [0, .362, .285]); flow[:, 1] -= .012
    elif kind == "lid": pole = np.array([0, math.sin(math.radians(146)), math.cos(math.radians(146))]); put(u < 2, k=2, l=.0100, wd=.0090, g=.0026, li=.13, j=.30, f=-np.tile(pole, (M, 1))); put(n @ np.array([0, math.sin(math.radians(56)), math.cos(math.radians(56))]) > .80, l=.0046, wd=.0060, li=.06)
    else:
        put(u < 2, l=.0060, wd=.0027, g=.0072, li=.0078); waves(p[:, 1] > .27, .26, .024, .0025, .0080); gap = gap * (1 + 1.1 * fluff); Wd = Wd * (1 - .15 * fluff); lift = lift * (1 - .25 * fluff); put(legs > .5, k=0, l=.0047, wd=.0023, g=.0064, li=.0056, j=.9, f=(0, -1, -.1)); put(low > .5, k=0, l=.0038, wd=.0020, g=.0054, li=.0040, j=.7, f=(0, -.8, .5)); put(tail > .5, k=0, l=.0042, wd=.0021, g=.0072, li=.0045, j=1.4, f=(0, .4, -.7))
        put(head > .5, k=0, l=.0050, wd=.0024, g=.0072, li=.0066, j=.9, f=p - [0, .425, .235]); waves(head > .5, .45, .021, .0025, .0074); put(top > .5, k=0, l=.0054, wd=.0025, g=.0074, li=.0075, j=1.0, f=p - [0, .452, .200]); waves(top > .5, .60, .026, .0026, .0074)
        put(face > .5, k=2, l=.0130, wd=.0135, g=.0038, li=.46, j=.45, f=p - [0, .389, .292]); put(cheek > .5, l=.0165, wd=.0165, g=.0044, li=.55, j=.6); put((muz > .5) & (nose < .026), l=.0075, wd=.0080, g=.0027, li=.26); put((muz > .5) & (p[:, 1] < .374), l=.0075, wd=.0090, g=.0028, li=.36)
        brow = (head > .5) & (eye < .036) & (p[:, 1] > .404); put(brow, k=2, l=.0125, wd=.0130, g=.0040, li=.70, j=.40, f=np.stack([np.sign(p[:, 0]) * .30, np.full(M, .9), np.full(M, .10)], 1)); rim = (head > .5) & (eye < .0285); put(rim, k=2, l=.0082, wd=.0070, g=.0022, li=.46, j=.25, f=np.stack([np.sign(p[:, 0]) * (a - EYE[0]), p[:, 1] - EYE[1], np.zeros(M)], 1))
    size = 1 + .20 * np.clip(noise(p, 26, 7), -1.2, 1.2) * (kn < 2); L, Wd, gap = L * size, Wd * np.sqrt(size), gap * size                                              # patches of tighter and of looser curls
    gap *= 1 + .35 * step(.55, .34, o); s = rng.uniform(.80, 1.22, M); L, Wd = L * s, Wd * s ** .5 * rng.uniform(.88, 1.12, M); reach = np.where(kn == 0, L * 2.4, L)
    f = flow - (flow * n).sum(1, keepdims=True) * n + 1e-6 * np.roll(n, 1, 1); f = nrm(f); g = np.cross(n, f); th = rng.normal(0, 1, M) * jit * .62; f = f * np.cos(th)[:, None] + g * np.sin(th)[:, None]
    ok = eye > .0160; clear = .0150 if kind != "ears" else .024; g_ = np.cross(n, f)
    for x in (.35, .7, 1.):
        for y in (-.42, 0, .42): e = p + f * reach[:, None] * x + g_ * (Wd * y * np.where(kn >= 2, 1, 0))[:, None] + n * (np.where(kn >= 2, L * np.minimum(lift, .5) * .6 * x, 0))[:, None]; e[:, 0] = np.abs(e[:, 0]); ok &= (np.linalg.norm(e - EYE, axis=1) > clear) | (kind == "lid")
    if kind == "body": la = np.abs(np.arctan2(p[:, 0], p[:, 2] - .238)); lipy = .3652 + .0045 * np.clip(la - .8, 0, 1); near = (p[:, 2] > .225) & (a < .026) & (la < 1.12); ok &= ~(near & (np.abs(p[:, 1] - lipy) < .0019)); ok &= ~(near & (p[:, 1] > lipy) & ((p + f * reach[:, None] * .75)[:, 1] < lipy + .0006))
    if kind == "lid": ok = np.abs((n @ pole) - .55) < .36; ok &= ~((n @ np.array([0, math.sin(math.radians(56)), math.cos(math.radians(56))]) > .72) & (n @ pole < .50))
    if kind == "body": ok &= (np.abs(f_nose(p)) > .0022) & (f_nose(p + f * reach[:, None] * .8) > .001) & ~((p[:, 2] > .232) & (p[:, 1] < .3655) & (n[:, 1] < -.55) & (a < .013)); ok &= f_ears(p) > -.004; ok &= ~((p[:, 1] < .006))
    if kind == "jaw": ok &= (p[:, 1] < .3585) & (f_body(p) > -.001) & (n[:, 1] < .45)
    if kind == "ears": ok &= f_body(p) > -.003
    ok &= o > .285; I = rng.permutation(np.flatnonzero(ok)); tree = cKDTree(p[I]); dead = np.zeros(len(I), bool); keep = []
    for i in range(len(I)):
        if dead[i]: continue
        keep.append(I[i]); dead[tree.query_ball_point(p[I[i]], gap[I[i]])] = True
    if wooly:
        gone = face[keep] < .5; keep = [x for x, g0 in zip(keep, gone) if g0]
    if kind in ("body", "ears") and not wooly:
        free = np.flatnonzero(ok & (face < .5) & (eye > .036) & (low < .5)); e = rng.choice(free, min(len(free), {"body": 700, "ears": 90}[kind]), False); keep = [x for x in keep if x not in set(e)] + list(e); kn[e] = 3; small = np.where(legs[e] > .5, .72, 1); L[e] = rng.uniform(.018, .027, len(e)) * small; Wd[e] = rng.uniform(.016, .024, len(e)) * small; lift[e] = rng.uniform(.55, 1.25, len(e))
    k = np.array(keep); c = (coat(p[k], kind == "ears") if kind != "lid" else coat(p[k] * [1, 0, 0] + EYE * [0, 1, 1] + [0, .026, -.004], False) * .91) * rng.uniform(.93, 1.07, (len(k), 1)) * (.78 + .26 * o[k, None]); out = {}
    for name, m in (("coils", kn[k] < 2), ("curls", kn[k] >= 2)):
        i, l, wd, li = k[m], L[k[m]], Wd[k[m]], lift[k[m]] * rng.uniform(.65, 1.35, m.sum()); wave = kn[i] == 1
        if name == "coils": q = np.stack([np.where(wave, rng.uniform(.0028, .0048, len(i)), l) / .012, wd * 1.16 / .012, np.where(wave, .5 + rng.uniform(.9, 1.7, len(i)) / 6, rng.uniform(.85, 1.70, len(i)) / 4), np.where(wave, l / .06, li / .02)], 1)
        else: q = np.stack([np.where(kn[i] == 3, rng.integers(12, 16, len(i)), np.where(kn[i] == 4, np.where(fluff[i] > .4, rng.integers(0, 8, len(i)), rng.integers(4, 8, len(i))), rng.integers(8, 12, len(i)))) / 17., l / .06, wd / .06, li / 1.6], 1)
        out[name] = dict(p=p[i], n=n[i], t=f[i], w=w[i], c=c[m], q=np.clip(q, 0, 1) * 255); log(name, "on", kind, len(i), "area", round(area, 4))
    return out

# ================================================================ 6. the glb, written by hand: skeleton, meshes, curl roots, four textures
def webp(a, q, lossless=False):
    from PIL import Image
    f = io.BytesIO(); Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype(np.uint8)).save(f, "WEBP", quality=q, method=6, lossless=lossless, exact=True); return f.getvalue()
def write(path, meshes, cards, images, mats):
    J = {"asset": {"version": "2.0", "generator": "dog.py"}, "extensionsUsed": ["EXT_texture_webp"], "extensionsRequired": ["EXT_texture_webp"], "scene": 0, "buffers": [{}], "bufferViews": [], "accessors": [], "meshes": [], "nodes": [], "skins": [], "materials": mats, "images": [], "textures": [], "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}, {"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}]}; blob = bytearray()
    def view(b, target=None):
        while len(blob) % 4: blob.append(0)
        v = {"buffer": 0, "byteOffset": len(blob), "byteLength": len(b)}; blob.extend(b); target and v.update(target=target); J["bufferViews"].append(v); return len(J["bufferViews"]) - 1
    def acc(a, kind, norm=False, target=34962, box=False):
        a = np.ascontiguousarray(a); d = {"bufferView": view(a.tobytes(), target), "componentType": {"float32": 5126, "uint8": 5121, "uint16": 5123, "uint32": 5125}[a.dtype.name], "count": len(a), "type": kind}; norm and d.update(normalized=True); box and d.update(min=a.min(0).tolist(), max=a.max(0).tolist()); J["accessors"].append(d); return len(J["accessors"]) - 1
    f32 = lambda a: np.asarray(a, np.float32); col = lambda c: np.concatenate([np.clip(c, 0, 1) * 255 + .5, np.full((len(c), 1), 255)], 1).astype(np.uint8)
    for i, (name, b) in enumerate(images.items()): J["images"].append({"name": name, "mimeType": "image/webp", "bufferView": view(b)}); J["textures"].append({"sampler": 1 if name.startswith(("cards", "lock")) else 0, "extensions": {"EXT_texture_webp": {"source": i}}})
    for n, parent, p in BONES: J["nodes"].append({"name": n, "translation": (np.array(p) - (BP[BI[parent]] if parent else 0)).round(6).tolist()})
    for n, parent, _ in BONES:
        if parent: J["nodes"][BI[parent]].setdefault("children", []).append(BI[n])
    ib = np.tile(np.eye(4), (len(BONES), 1, 1)); ib[:, 3, :3] = -BP; J["skins"].append({"joints": list(range(len(BONES))), "skeleton": 0, "inverseBindMatrices": acc(f32(ib).reshape(-1, 16), "MAT4", target=None)}); top = [0]; tris = {}
    for name, m in meshes.items():
        j, w = four(m["w"]); A = {"POSITION": acc(f32(m["p"]), "VEC3", box=True), "NORMAL": acc(f32(m["n"]), "VEC3"), "COLOR_0": acc(col(m["c"]), "VEC4", True), "JOINTS_0": acc(j, "VEC4"), "WEIGHTS_0": acc(w, "VEC4", True)}; pr = {"attributes": A}
        if "uv" in m: A["TEXCOORD_0"] = acc(f32(m["uv"]), "VEC2")
        if "t" in m: A["TANGENT"] = acc(f32(np.concatenate([m["t"], np.ones((len(m["t"]), 1))], 1)), "VEC4"); A["_CURL"] = acc(np.round(m["q"]).astype(np.uint8), "VEC4"); pr["mode"] = 0
        else: pr["indices"] = acc(m["f"].astype(np.uint16 if len(m["p"]) < 65535 else np.uint32).ravel(), "SCALAR", target=34963); pr["material"] = m["mat"]; tris[name] = len(m["f"])
        J["meshes"].append({"name": name, "primitives": [pr]}); J["nodes"].append({"name": name, "mesh": len(J["meshes"]) - 1, **({} if "t" in m else {"skin": 0})}); top.append(len(J["nodes"]) - 1)
    for name, X, uv, T, mat in cards: J["meshes"].append({"name": name, "primitives": [{"attributes": {"POSITION": acc(f32(X), "VEC3", box=True), "NORMAL": acc(f32(np.tile([0, 0, 1], (len(X), 1))), "VEC3"), "TEXCOORD_0": acc(f32(uv), "VEC2")}, "indices": acc(T.astype(np.uint16).ravel(), "SCALAR", target=34963), "material": mat}]}); J["nodes"].append({"name": name, "mesh": len(J["meshes"]) - 1}); top.append(len(J["nodes"]) - 1)
    J["scenes"] = [{"nodes": top}]
    while len(blob) % 4: blob.append(0)
    J["buffers"][0]["byteLength"] = len(blob); js = json.dumps(J, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4); path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(blob)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(blob), b"BIN\0") + blob); n = [len(meshes[k]["p"]) * len(c[3]) for k, c in zip(("curls", "coils"), cards)]; log("wrote", path, round(path.stat().st_size / 1e6, 2), "MB; triangles", tris, "+ cards", n[0], "+ coils", n[1], "=", sum(tris.values()) + sum(n))

def bleed(a, alpha, n=24):
    """colour under the transparent parts, so the mipmaps have no dark edges"""
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    i = distance_transform_edt(alpha < .6, return_distances=False, return_indices=True); b = a[i[0], i[1]]; b = np.stack([gaussian_filter(b[..., k], 3) for k in range(a.shape[-1])], -1); m = np.clip(alpha * 1.6, 0, 1)[..., None]; return a * m + b * (1 - m)
def split(P, T, N, k=12.5):
    """box-projected uvs in tiles of 1 / k metres: vertices on a border between two directions are doubled"""
    fn = np.abs(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])); ax = np.argmax(fn * [1.05, .9, 1.], 1); key = (T * 3 + ax[:, None]).ravel(); u, inv = np.unique(key, return_inverse=True); v, a = u // 3, u % 3; q = P[v]; uv = np.where((a == 0)[:, None], q[:, [2, 1]], np.where((a == 1)[:, None], q[:, [0, 2]], q[:, [0, 1]] + .03)) * k; return v, inv.reshape(-1, 3), uv
def ball(c, r, nu=14, nv=9, cut=None, squash=(1, 1, 1)):
    """a sphere with its pole along +z; cut: keep only this much of it (0..1)"""
    v = np.linspace(0, np.pi * (cut or 1), nv + 1); u = np.linspace(0, 2 * np.pi, nu, endpoint=False); n = np.array([[math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)] for a in v for b in u]); T = [(j * nu + i, (j + 1) * nu + i, (j + 1) * nu + (i + 1) % nu) for j in range(nv) for i in range(nu)] + [(j * nu + i, (j + 1) * nu + (i + 1) % nu, j * nu + (i + 1) % nu) for j in range(1, nv) for i in range(nu)]; return np.asarray(c) + n * r * squash, n, np.array(T)

LIP = []
def build():
    s2 = lambda x: np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055); gain = 2.05; deep = lambda x: .95 * np.clip(x * gain, 0, 1.05) ** np.array([1.30, 1.34, 1.39]); c, al, n = kept("wool", wool); c = np.clip(bleed(c, al, 8), 0, 1); n = bleed(n * .5 + .5, al); al = np.clip(al * 1.15, 0, 1)
    b = np.load(CACHE / "coat.npy"); d = np.clip(deep(b[..., :3] / np.maximum(b[..., 3:4], .05)), 0, 1); m = nrm(np.clip(b[..., 4:7] / np.maximum(b[..., 7:8], .05), 0, 1) * 2 - 1 + [0, 0, .4]); soft = d.mean((0, 1)); d = soft * 1.12 + (d - soft) * .45; images = {"coat": webp(s2(d), 84), "coat_n": webp(m * .5 + .5, 84), "cards": webp(np.concatenate([s2(c), al[..., None]], -1), 86), "cards_n": webp(n, 86)}; lc, la, ln = kept("lock", strands_atlas); lc = bleed(np.clip(lc, 0, 1), la, 6); images["lock"] = webp(np.concatenate([s2(lc), la[..., None]], -1), 86); images["lock_n"] = webp(ln * .5 + .5, 84); log("textures", {k: len(v) // 1000 for k, v in images.items()}, "kB; mean card", c[al > .5].mean(0).round(2), "coat", d.mean((0, 1)).round(2))
    fs = [f_body, f_ears]; M = {}; parts = {}
    def fur(name, f, prims, lo, hi, h, tris, keep=None, ear=False):
        P, Q = nets(f, lo, hi, h); P, T = thin(P, Q, tris, keep(P) if keep else None); N = grad(f, P, 1.2e-3 if name != "jaw" else 5e-4); fl = (np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]) * N[T[:, 0]]).sum(1).mean() < 0; T = T[:, ::-1] if fl else T; W = skin(P, prims, T=T) if prims else rigid(P, "jaw"); O = shade(P, N, fs); C = coat(P, ear) * (.52 + .36 * O[:, None]); parts[name] = (P, T, N, W, O); face = step(.030, .018, np.linalg.norm(np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - EYE, axis=1)) if name == 'body' else 0; P = P - N * (.0042 * (1 - step(.215, .24, P[:, 2]) * .72 - np.minimum(face, .5) * .5) if name != 'jaw' else .0008)[:, None] if name != 'jaw' else P - N * .0006; log(name, len(P), "vertices", len(T), "triangles"); return P, T, N, W, O, C
    P, T, N, W, O, C = fur("body", f_body, BODY, (-.092, -.006, -.236), (.092, .482, .304), .0033, 10500, lambda P: .85 * step(.195, .225, P[:, 2]) * step(.33, .35, P[:, 1]) + .25 * step(.06, .04, P[:, 1]))
    lips = step(.2335, .2385, P[:, 2]) * step(.3658, .3632, P[:, 1]) * step(-.2, -.6, N[:, 1]); C = mix(C, np.array([.030, .016, .013]), lips); L = [(P, T, N, W, C)]; q = fur("ears", f_ears, EARS, (-.116, .255, .12), (.116, .456, .225), .0040, 2200, ear=True); L.append((*q[:4], q[5]))
    P, T, N, W, O, C = fur("jaw", f_jaw, None, (-.022, .334, .184), (.022, .378, .276), .0018, 900); y = step(.3585, .3610, P[:, 1]) * step(.226, .231, P[:, 2]); C = mix(C, np.array([.035, .016, .014]), y); C = mix(C, np.array([.34, .085, .080]), y * step(.0085, .006, np.hypot(P[:, 0], np.maximum(0, P[:, 2] - .259)))); L.append((P, T, N, W, C)); o = 0
    for s, k in (("L", 1), ("R", -1)):                         # eyelids: furred like the face, with a thin dark lash line
        P, N, T = ball((0, 0, 0), .0126, 20, 7, .52); th = math.radians(-146); R = np.array([[1, 0, 0], [0, math.cos(th), -math.sin(th)], [0, math.sin(th), math.cos(th)]]); a = np.arccos(np.clip(N[:, 2], -1, 1)) / np.pi; L.append((P @ R.T + EYE * [k, 1, 1], T, N @ R.T, rigid(P, "lid" + s), mix(CREAM * [.62, .56, .49], np.array([.03, .018, .014]), step(.425, .46, a))))
    F = [[] for _ in range(6)]
    for P, T, N, W, C in L: v, t, uv = split(P, T, N); [F[i].append(x) for i, x in enumerate((P[v], N[v], W[v], C[v], uv, t + o))]; o += len(v)
    P, N, W, C, uv, T = map(np.concatenate, F); parts["lid"] = tuple(np.concatenate(x) for x in zip(*[(q[0], q[1] + i * len(q[0]), q[2], q[3], np.ones(len(q[0]))) for i, q in enumerate(L[-2:])])); M["fur"] = dict(p=P, n=N, w=W, c=C, uv=uv, f=T, mat=0)
    # nose, tongue, claws, lids, rims
    F = []; P, Q = nets(f_nose, (-.014, .369, .269), (.014, .397, .2955), .00095); P, T = thin(P, Q, 1500); N = grad(f_nose, P, 5e-4); T = T if (np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]) * N[T[:, 0]]).sum(1).mean() > 0 else T[:, ::-1]; h = np.linalg.norm((np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - [.0057, .3837, .2893]) * [1, 1.2, .8], axis=1); c = mix(np.array([.012, .0085, .0075]), np.array([.030, .019, .015]), .5 + .5 * noise(P, 700, 4)); F.append((P, N, rigid(P, "head"), mix(c, np.array([.006, .004, .004]), step(.0034, .0024, h)), T))
    nz, nx = 15, 9; V, K = [], []                              # tongue: a soft strip, thicker in the middle, with a furrow
    for side in (1, -1):
        for z in (1 - (1 - np.linspace(0, 1, nz)) ** 1.35):
            for x in np.linspace(-1, 1, nx):
                w = .0104 * (1 - .12 * z) * math.sqrt(max(0, 1 - max(0, (z - .74) / .26) ** 2.6)) + .0002; e = math.sqrt(max(0, 1 - x * x * .98)); V.append((x * w, .3630 + side * (.0013 * e) + (.0012 * x * x - .0003 * math.exp(-(x / .16) ** 2)) * (1 if side > 0 else .6), .223 + .0465 * z)); K.append((z, x, side))
    V, K = np.array(V), np.array(K); T = []
    for s in (0, 1):
        for j in range(nz - 1):
            for i in range(nx - 1): a0 = s * nz * nx + j * nx + i; q = [(a0, a0 + nx, a0 + nx + 1), (a0, a0 + nx + 1, a0 + 1)]; T += q if s == 0 else [t[::-1] for t in q]
    T = np.array(T); N = np.zeros_like(V); fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); [np.add.at(N, T[:, i], fn) for i in range(3)]; N = nrm(N + np.stack([K[:, 1] * 1e-6, 0 * K[:, 0], K[:, 0] * 0], 1)); W = np.zeros((len(V), len(BONES))); z = V[:, 2]; t1, t2 = step(.239, .251, z), step(.254, .265, z); W[:, BI["tongue1"]] = 1 - t1; W[:, BI["tongue2"]] = t1 * (1 - t2); W[:, BI["tongue3"]] = t1 * t2
    F.append((V, N, W, mix(np.array([.50, .135, .140]), np.array([.62, .215, .205]), .5 + .5 * noise(V, 900, 5)) * (1 - .25 * np.exp(-(K[:, 1:2] / .12) ** 2)), T))
    ph = np.linspace(-1.28, 1.28, 41); yl = .3652 + .0045 * np.clip(np.abs(ph) - .8, 0, 1); D = np.stack([np.sin(ph), 0 * ph, np.cos(ph)], 1); O_ = np.stack([0 * ph, yl, np.full(41, .238)], 1); hit = np.full(41, .004)
    for _ in range(60): hit += np.clip(-f_body(O_ + D * hit[:, None]), -.002, .002) * .8
    C_ = O_ + D * (hit + .0002)[:, None]; tn = nrm(np.gradient(C_, axis=0)); r_ = (.0016 * (1.02 - step(.7, 1.30, np.abs(ph))))[:, None]; V = []; T = []; N = []
    for i in range(41):
        for a_ in np.linspace(0, 2 * np.pi, 6, endpoint=False): w_ = D[i] * math.cos(a_) + np.array([0, 1, 0]) * math.sin(a_) * .75; V.append(C_[i] + w_ * r_[i]); N.append(nrm(w_))
    T = np.array([t for i in range(40) for a_ in range(6) for t in ((i * 6 + a_, i * 6 + (a_ + 1) % 6, i * 6 + 6 + a_), (i * 6 + (a_ + 1) % 6, i * 6 + 6 + (a_ + 1) % 6, i * 6 + 6 + a_))]); F.append((np.array(V), np.array(N), rigid(np.array(V), "head"), np.tile([.026, .014, .012], (len(V), 1)), T)); LIP.append(C_)
    for s, k in (("L", 1), ("R", -1)):
        e = EYE * [k, 1, 1]; P, N, T = ball(e + np.array([.0002 * k, 0, -.0035]), .0134, 20, 8, .60); F.append((P, N, rigid(P, "head"), np.tile([.022, .013, .011], (len(P), 1)), T))
        for leg, cz in (("toe", .1235), ("foot", -.1132)):
            for x in (-.0118, -.0041, .0041, .0118):
                b = np.array([.050 * k + x, .0125, cz - abs(x) * .45]); r = .0021; ring = [b + [r * math.cos(a), r * math.sin(a), 0] for a in np.linspace(0, 6.28, 6)[:-1]]; P = np.array(ring + [b + [x * .08, -.0078, .0092]]); T = np.array([(i, (i + 1) % 5, 5) for i in range(5)]); N = nrm(P - b - [0, -.002, 0]); F.append((P, N, rigid(P, leg + s), np.tile([.045, .032, .026], (6, 1)), T))
    o, G = 0, []
    for P, N, W, C, T in F: G.append((P, N, W, C, T + o)); o += len(P)
    P, N, W, C, T = map(np.concatenate, zip(*G)); M["wet"] = dict(p=P, n=N, w=W, c=C, f=T, mat=1); G, o = [], 0
    for k in (1, -1): P, N, T = ball(EYE * [k, 1, 1], RE, 20, 12); d = np.degrees(np.arccos(np.clip(N @ nrm(np.array([.16 * k, 0, 1.])), -1, 1))); c = mix(np.array([.004, .003, .003]), np.array([.011, .0055, .003]), step(30, 36, d)); c = mix(c, np.array([.006, .003, .002]), step(46, 52, d)); c = mix(c, np.array([.030, .020, .016]), step(66, 76, d)); G.append((P, N, rigid(P, "head"), c, T + o)); o += len(P)
    P, N, W, C, T = map(np.concatenate, zip(*G)); M["eyes"] = dict(p=P, n=N, w=W, c=C, f=T, mat=2)
    ZZ = [curls(p[0], p[1], p[2], p[3], k, p[4]) for k, p in parts.items()] + [curls(p[0], p[1], p[2], p[3], k, p[4], True) for k, p in parts.items() if k in ("body", "ears")]
    for name in ("curls", "coils"): Z = {k: np.concatenate([z[name][k] for z in ZZ]) for k in ZZ[0][name]}; i = rng.permutation(len(Z["p"])); M[name] = {k: v[i] for k, v in Z.items()}
    ny = 4; X = np.array([(x, j / (ny - 1), 0) for j in range(ny) for x in (-.5, 0, .5)]); T = np.array([t for j in range(ny - 1) for i in (0, 1) for a in (3 * j + i,) for t in ((a, a + 1, a + 4), (a, a + 4, a + 3))]); tx = lambda i: {"index": i}
    mats = [{"name": "coat", "pbrMetallicRoughness": {"baseColorTexture": tx(0), "metallicFactor": 0, "roughnessFactor": .86}, "normalTexture": tx(1)}, {"name": "wet", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": .42}, "doubleSided": True}, {"name": "eye", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": .06}}, {"name": "curls", "pbrMetallicRoughness": {"baseColorTexture": tx(2), "metallicFactor": 0, "roughnessFactor": .8}, "normalTexture": tx(3), "doubleSided": True, "alphaMode": "MASK", "alphaCutoff": .4}, {"name": "coils", "pbrMetallicRoughness": {"baseColorTexture": tx(4), "metallicFactor": 0, "roughnessFactor": .62}, "normalTexture": tx(5), "doubleSided": True, "alphaMode": "MASK", "alphaCutoff": .4}]; SEG, W3 = 11, 3; XC = np.array([(x, j / SEG, w) for w in range(W3) for j in range(SEG + 1) for x in (-.5, .5)]); TC = np.array([t for w in range(W3) for j in range(SEG) for a in (2 * (w * (SEG + 1) + j),) for t in ((a, a + 1, a + 3), (a, a + 3, a + 2))])
    write(DST, M, [("card", X, np.stack([X[:, 0] + .5, 1 - X[:, 1]], 1), T, 3), ("coil", XC, np.stack([XC[:, 0] + .5, XC[:, 1]], 1), TC, 4)], images, mats)
if __name__ == "__main__": build()
