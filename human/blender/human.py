"""Builds the human: rigged body, procedural skin, eyes, hair, clothing.

Anatomy starts from the CC0 MakeHuman base mesh (through the MPFB add-on). Everything
that gives it a surface - skin, irises, nails, every hair, cloth - is generated here.
"""
import math
import addon_utils
import bpy
import numpy as np
from mathutils import Matrix, Vector
from nodes import Graph, Sock

RNG = np.random.default_rng(7)
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
gs = lambda x, w: np.exp(-(x / w) ** 2)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a = bpy.context.preferences.addons.new()
    a.module = "bl_ext.user_default.mpfb"
    addon_utils.enable(a.module)


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def coords(me):
    a = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', a)
    return a.reshape(-1, 3).astype(float)


def normals(me):
    a = np.empty(len(me.vertices) * 3, 'f'); me.vertex_normals.foreach_get('vector', a)
    return a.reshape(-1, 3).astype(float)


def weights(o, name):
    i = o.vertex_groups[name].index
    w = np.zeros(len(o.data.vertices))
    for v in o.data.vertices:
        for g in v.groups:
            if g.group == i:
                w[v.index] = g.weight
    return w


def put(me, name, data):
    data = np.asarray(data, 'f')
    a = me.attributes.new(name, 'FLOAT_VECTOR' if data.ndim == 2 else 'FLOAT', 'POINT')
    a.data.foreach_set('vector' if data.ndim == 2 else 'value', data.ravel())


def keep(o, mask):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(~mask)[0]], context='VERTS')
    bm.to_mesh(o.data); bm.free()


# ---------------------------------------------------------------- body

FACE = {  # character: slightly asymmetric, as real faces are
    'nose/nose-hump-incr': .30, 'nose/nose-width2-decr': .2, 'nose/nose-scale-horiz-decr': .2,
    'chin/chin-prominent-incr': .25, 'chin/chin-width-incr': .2, 'cheek/l-cheek-bones-incr': .35, 'cheek/r-cheek-bones-incr': .3,
    'eyes/l-eye-height2-incr': .8, 'eyes/r-eye-height2-incr': .72, 'eyes/l-eye-bag-incr': .25, 'eyes/r-eye-bag-incr': .25,
    'eyes/l-eye-scale-incr': .15, 'eyes/r-eye-scale-incr': .15,
    'mouth/mouth-scale-horiz-decr': .3, 'mouth/mouth-scale-vert-decr': .3, 'mouth/mouth-upperlip-volume-decr': .3, 'mouth/mouth-laugh-lines-in': .35, 'mouth/mouth-lowerlip-volume-decr': .2, 'mouth/mouth-angles-up': .2,
    'neck/neck-scale-horiz-incr': .25, 'asym/asym-nose-1-l': .2, 'asym/asym-mouth-1-r': .2, 'asym/asym-brown-1-l': .25, 'asym/asym-jaw-1-r': .2,
}
UNITS = ['eyeBlinkLeft', 'eyeBlinkRight', 'eyeLookDownLeft', 'eyeLookDownRight', 'mouthSmileLeft', 'mouthSmileRight',
         'browInnerUp', 'eyeSquintLeft', 'eyeSquintRight', 'browOuterUpLeft', 'jawOpen']


UP = {}  # outward nail normal per finger: which way each finger's back faces


def make_body():
    from bl_ext.user_default.mpfb.services.humanservice import HumanService as H
    from bl_ext.user_default.mpfb.services.targetservice import TargetService as T
    d = T.get_default_macro_info_dict()
    d.update(gender=1., age=.60, muscle=.6, weight=.5, proportions=.7, height=.55)
    d['race'] = dict(asian=.25, caucasian=.45, african=.3)
    b = H.create_human(macro_detail_dict=d, mask_helpers=False)
    for t, w in FACE.items():
        T.load_target(b, T.target_full_path(t.split('/')[1]), weight=w, name=t.split('/')[1])
    T.bake_targets(b)
    rig = H.add_builtin_rig(b, "default")
    for u in UNITS:
        T.load_target(b, T.target_full_path(u), weight=0., name=u)
    b.name, rig.name = 'Body', 'Rig'
    me = b.data
    body = weights(b, 'body') > .5
    eye = {s: coords(me)[weights(b, f'helper-{s.lower()}-eye') > .5] for s in 'LR'}
    lash = {s + str(k): coords(me)[weights(b, f'helper-{s.lower()}-eyelashes-{k}') > .5] for s in 'LR' for k in (1, 2)}

    # the shirt is cut from the body-suit helper before that is thrown away
    shirt = b.copy(); shirt.data = me.copy(); link(shirt); shirt.name = 'Shirt'
    tights = weights(b, 'helper-tights') > .5
    keep(shirt, tights)
    legs = shirt.copy(); legs.data = shirt.data.copy(); link(legs); legs.name = 'Trousers'
    c0 = coords(me)
    keep(b, body & ~((c0[:, 2] < .96) & (np.abs(c0[:, 0]) < .30)))  # nothing exists under the clothes

    bones = rig.data.bones
    me = b.data
    co, no = coords(me), normals(me)
    put(me, 'rest', co)
    for n, g in dict(lip='lips', nail='fingernails', ear='ears').items():
        put(me, n, weights(b, g))
    # distance along each finger to its three joints, for creases that sit exactly on the joints
    jax = np.full((len(co), 3), -1.); dorsal = np.zeros(len(co)); nailw = weights(b, 'fingernails')
    nailp = np.full((len(co), 2), 1.)
    palm = np.full((len(co), 3), 5.)   # hand coordinates: wrist-to-knuckle 0..1, little-to-index finger -.5...5
    for s in 'LR':
        w0, k2, k3, k5 = (np.array(bones[n + '.' + s].head_local) for n in ('wrist', 'finger2-1', 'finger3-1', 'finger5-1'))
        m = (co[:, 0] * (1 if s == 'L' else -1) > .3)
        U = (k3 - w0) / ((k3 - w0) @ (k3 - w0)); A = k2 - k5; A = A - U * (A @ U) / (U @ U); A = A / (A @ (k2 - k5))
        palm[m, 0] = (co[m] - w0) @ U; palm[m, 1] = (co[m] - (k2 + k5) / 2) @ A
    put(me, 'palm', palm)
    for s in 'LR':
        W = np.stack([sum(weights(b, f'finger{f}-{k}.{s}') for k in (1, 2, 3)) + (weights(b, f'metacarpal{f-1}.{s}') if f > 1 else 0)
                      + .001 * weights(b, 'wrist.' + s) for f in range(1, 6)])
        own, tot = W.argmax(0), W.max(0)
        for f in range(1, 6):
            m = (own == f - 1) & (tot > .0005)
            tip = np.array(bones[f'finger{f}-3.{s}'].tail_local)
            isn = (nailw > .5) & (np.linalg.norm(co - tip, axis=1) < .03) & (own == f - 1)
            up = nrm(no[isn].mean(0)); UP[s, f] = up; c = co[isn].mean(0)
            ax3 = nrm(tip - np.array(bones[f'finger{f}-3.{s}'].head_local))
            side = nrm(np.cross(up, ax3))
            for k in (1, 2, 3):
                bn = bones[f'finger{f}-{k}.{s}']; h = np.array(bn.head_local)
                jax[m, k - 1] = (co[m] - h) @ nrm(np.array(bn.tail_local) - h)
            dorsal[m] = no[m] @ up
            nailp[m] = np.stack([(co[m] - c) @ ax3, (co[m] - c) @ side], 1)
    put(me, 'jax', jax); put(me, 'dorsal', dorsal); put(me, 'nailp', np.c_[nailp, np.zeros(len(co))])
    # blood close to the surface: nose tip, cheeks, ears, eyelids, knuckles, fingertips
    ec = (eye['L'].mean(0) + eye['R'].mean(0)) / 2
    hd = weights(b, 'ears')
    face = co[(co[:, 2] > ec[2] - .07) & (np.abs(co[:, 0]) < .02)]
    nose = face[face[:, 1].argmin()]
    ball = lambda p, r: gs(np.linalg.norm(co - p, axis=1), r)
    red = ball(nose, .020) * .9 + hd * .6
    for sx in (1, -1):
        red += .55 * ball(nose + [sx * .045, .025, .004], .024)
        e = eye['L' if sx > 0 else 'R'].mean(0)
        red += .35 * gs(np.linalg.norm(co - e - [0, -.012, 0], axis=1) - .008, .007)
    red += .7 * (gs(jax[:, 1], .007) + gs(jax[:, 0], .011) + gs(jax[:, 2], .005)) * np.clip(dorsal, 0, 1) + .45 * (jax[:, 2] > .012)
    put(me, 'red', np.clip(red, 0, 1))
    ea = weights(b, 'ears'); f, bd = growth(co, no, ea, weights(b, 'lips'), ec, nose)
    put(me, 'stub', np.maximum(f, bd * .55))
    b.data.materials.clear(); [b.data.materials.append(skin(k)) for k in ('face', 'arm')]
    for p in me.polygons:
        p.use_smooth = True; p.material_index = int(abs(p.center.x) > .19)
    b.modifiers.new('Subdivide', 'SUBSURF').levels = 2
    b.modifiers['Subdivide'].render_levels = 2
    b.add_rest_position_attribute = True
    return dict(legs=legs, body=b, rig=rig, shirt=shirt, eye=eye, lash=lash, nose=nose, ec=ec)


# ---------------------------------------------------------------- skin

def skin(part):
    """part is 'face' or 'arm': same flesh, but each only pays for the detail it shows."""
    face = part == 'face'
    g = Graph('Skin.' + part)
    p = g.attr('rest', True)
    x, y, z = p.xyz()
    red = g.attr('red')
    # --- colour: melanin mottling, haemoglobin, freckles
    base = g.mix(g.noise(p, 28, 4, .6), (.34, .170, .098), (.47, .262, .165))
    base = g.mix(g.noise(p, 420, 2) * .35, base, (.30, .135, .075))
    base = g.mix(red * g.step(g.noise(p, 60, 3), .2, .7) * .8, base, (.46, .125, .08))
    spots = g.step(g.voronoi(p, 170), .17, .06) * g.step(g.noise(p, 45, 2), .5, .66)
    base = g.mix(spots * .55, base, (.15, .065, .035))
    rough = .50 + (g.noise(p, 90, 3) - .5) * .25
    if face:
        lip = g.step(g.attr('lip'), .25, .8)
        stub = g.attr('stub')
        base = g.mix(stub * .62, base, (.050, .034, .028))
        base = g.mix(lip * .8, base, g.mix(g.noise(p, 300, 3), (.33, .115, .09), (.42, .175, .135)))
        zone = g.step(g.noise(p, 35, 2), .3, .6, .5, 1.)
        pores = g.step(g.voronoi(p, 760), .05, .5) * zone + g.step(g.voronoi(p, 1500), .05, .5) * .5
        fine = g.step(g.voronoi(g.scale(p, (1, 1, .7)), 1250, 'DISTANCE_TO_EDGE'), 0, .2)
        h = (pores * .000085 + fine * .00002 + g.noise(p, 300, 3) * .00012) * (1 - lip)
        h = h + g.math('SINE', x * 3400 + g.noise(p, 200, 2) * 9) * g.noise(p, 350, 2) * lip * .00007
        fz = z - 1.722  # forehead lines, broken up so they do not read as stripes
        h = h - g.math('POWER', g.math('SINE', fz * 420 + g.noise(p, 26, 2) * 7) * .5 + .5, 6.) * g.gauss(fz, .016) * g.gauss(x, .045) * g.step(y, -.11, -.13) * .00025
        rough = g.mix(lip, rough - red * .06, .42)
        coat = .06
    else:
        nail = g.step(g.attr('nail'), .45, .55); dorsal = g.attr('dorsal'); dors = g.step(dorsal, 0, .55)
        j1, j2, j3 = g.attr('jax', True).xyz()
        arm = g.step(g.math('ABSOLUTE', x), .27, .33); hand = g.step(j1, -.11, -.07)
        flow = g.new('ShaderNodeVectorMath', {0: g.noise(p, 22, 2, color=True), 1: (.02, .02, .02), 2: p}, operation='MULTIPLY_ADD')
        ridge = g.math('ABSOLUTE', g.noise(g.scale(Sock(g, flow.outputs[0]), (1.7, 1, .9)), 24, 0) - .5)
        vein = g.step(ridge, .05, .0) * arm * g.step(g.noise(p, 15, 1), .42, .6) * (1 - g.step(j1, -.012, .0))
        base = g.mix(vein * .22, base, (.20, .17, .15))
        base = g.mix(g.step(dorsal, .1, -.4) * hand * .55, base, (.56, .27, .18))
        na, ns, _ = g.attr('nailp', True).xyz()
        nailc = g.mix(g.step(na + ns * ns * 60, -.0035, -.0045) * .5 + g.step(na, .0052, .0058) * .8, (.56, .28, .21), (.72, .56, .47))
        base = g.mix(nail, base, nailc)
        fine = g.step(g.voronoi(g.scale(p, (1, 1, .75)), 900, 'DISTANCE_TO_EDGE'), 0, .16)
        coarse = g.step(g.voronoi(g.scale(p, (1, .8, 1)), 420, 'DISTANCE_TO_EDGE'), 0, .12)
        h = (fine * .00004 + coarse * .00006) * arm
        wob = (g.noise(p, 140, 2) - .5) * .0022
        for j, w, amp in ((j2, .0060, .00030), (j3, .0040, .00020), (j1, .0070, .00008)):
            a = j + wob
            h = h + g.math('SINE', a * (6.283 / .0021)) * g.gauss(a, w) * amp * (dors * .8 + .2)
        for j in (j2, j3):  # single deep flexion lines on the palm side
            h = h - g.gauss(j + wob * .5, .0007) * .0008 * (1 - dors)
        u, v, _ = g.attr('palm', True).xyz()
        ww = (g.noise(p, 60, 3) - .5) * .07; u = u + ww; v = v + ww * .6
        q = v + .5
        heart = g.gauss(u - (q * q * .30 + .70), .013) * g.step(v, .32, .18)
        headl = g.gauss(u - (v * .30 + .56 - v * v * .25), .012) * g.step(v, -.42, -.2) * g.step(v, .62, .5)
        r = g.math('SQRT', (u - .22) * (u - .22) + (v - .66) * (v - .66) * .8)
        life = g.gauss(r - .43, .013) * g.step(v, .60, .5) * g.step(u, .0, .15)
        minor = g.step(g.math('ABSOLUTE', g.noise(g.vec(u * 1.3, v * 2.2, 0.), 3.2, 1) - .5), .012, 0) * g.step(u, .1, .3) * g.step(u, 1.0, .85) * .35
        lines = (heart + headl + life + minor) * g.step(dorsal, -.1, -.5)
        h = h - lines * .0011
        base = g.mix(lines * .55, base, (.30, .10, .06))
        base = g.mix(g.step(dorsal, .0, -.4) * hand * g.step(g.noise(p, 120, 3), .45, .7) * .5, base, (.52, .17, .11))
        h = h * (1 - nail) + vein * .0004 + g.math('SINE', ns * 4200) * nail * .000012
        rough = g.mix(nail, rough + .05, .24)
        coat = nail * .5
    sh = g.principled(Base_Color=base, Roughness=rough, Subsurface_Weight=1., Subsurface_Radius=(1., .36, .20),
                      Subsurface_Scale=.0021, IOR=1.4, Coat_Weight=coat, Coat_Roughness=.25, Normal=g.bump(h, 1.))
    sh.s.node.subsurface_method = 'RANDOM_WALK'
    return g.done(sh)


# ---------------------------------------------------------------- eyes

def lathe(name, prof, seg=96):
    """Surface of revolution about -Y; prof is [(radius, forward)]."""
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    V = [(r * math.cos(t), -f, r * math.sin(t)) for r, f in prof for t in a]
    F = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k)
         for i in range(len(prof) - 1) for k in range(seg)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    me.polygons.foreach_set('use_smooth', [True] * len(F)); put(me, 'rest', np.array(V))
    return link(bpy.data.objects.new(name, me))


def make_eyes(h):
    eL = h['eye']['L']
    R = float(np.ptp(eL[:, 0])) / 2 + .00025; ri = R * .445; print('eye radius', R, np.ptp(eL, 0))
    lim = math.sqrt(R * R - ri * ri)
    t = np.linspace(math.pi * .97, math.asin(ri / R), 50)
    globe = [(R * math.sin(a), R * math.cos(a)) for a in t]
    iris = [(ri * k, lim - .0009 - .0006 * (1 - (k - .35) ** 2)) for k in np.linspace(.99, .30, 26)] + [(.0005, lim - .0035)]
    t2 = np.linspace(math.pi * .5, 0.004, 60)
    shell = []
    for a in t2:
        r = R + .00012 + .00105 * sm(np.array(ri * 1.25 - R * math.sin(a)), 0, ri * .95) * (a < 1)
        shell.append((float(r * math.sin(a)), float(r * math.cos(a))))
    g = Graph('Eye'); p = g.attr('rest', True); x, y, z = p.xyz()
    r = g.math('SQRT', x * x + z * z); k = r / ri; ang = g.math('ARCTAN2', x, z)
    fib = g.noise(g.vec(g.math('SINE', ang) * 9, g.math('COSINE', ang) * 9, k * .55), 3.2, 6, .72, .4)
    fib2 = g.noise(g.vec(g.math('SINE', ang) * 22, g.math('COSINE', ang) * 22, k * .8), 3, 3)
    col = g.mix(g.step(k + (fib - .5) * .5, .42, .80), (.30, .13, .035), (.115, .085, .04))
    col = g.mix(g.step(fib, .42, .62), col, (.42, .25, .09))
    col = g.mix(g.step(fib2, .55, .40) * .8, col, (.03, .014, .006))
    col = g.mix(g.step(k, .80, .99), col, (.012, .009, .008))
    col = g.mix(g.step(k, .385, .34), col, (0, 0, 0))
    vv = g.voronoi(g.new('ShaderNodeVectorMath', {0: g.noise(p, 190, 3, color=True), 1: (.0035,) * 3, 2: p}, operation='MULTIPLY_ADD') and
                   Sock(g, g.nt.nodes[-1].outputs[0]), 260, 'DISTANCE_TO_EDGE')
    scl = g.mix(g.step(k, 1.2, 2.2) * .55, (.74, .68, .62), (.66, .47, .41))
    scl = g.mix(g.step(vv, .035, 0) * g.step(k, 1.25, 1.9) * .55, scl, (.50, .10, .07))
    isI = g.step(k, 1.10, .96)
    sh = g.principled(Base_Color=g.mix(isI, scl, col), Roughness=.6, Subsurface_Weight=(1 - isI) * .4, Subsurface_Radius=(1, .7, .5),
                      Subsurface_Scale=.0008, Specular_IOR_Level=0., Normal=g.bump(fib * isI, .0006))
    eyem = g.done(sh)
    g = Graph('Cornea')
    f = Sock(g, g.new('ShaderNodeFresnel', {'IOR': 1.42}).outputs[0])
    p = g.attr('rest', True)
    m = g.new('ShaderNodeMixShader', {0: f})
    g.link(Sock(g, g.new('ShaderNodeBsdfTransparent').outputs[0]), m.inputs[1])
    g.link(Sock(g, g.new('ShaderNodeBsdfGlossy', {'Roughness': .03, 'Color': (1, 1, 1), 'Normal': g.bump(g.noise(p, 500, 2), .00004)}).outputs[0]), m.inputs[2])
    corn = g.done(Sock(g, m.outputs[0]))
    h['eyes'] = {}
    for s in 'LR':
        c = (h['eye'][s].min(0) + h['eye'][s].max(0)) / 2
        c[1] = h['eye'][s][:, 1].max() - R + .0001  # helper eye includes the cornea bulge at the front
        o = lathe('Eye.' + s, globe + iris); o.data.materials.append(eyem)
        q = lathe('Cornea.' + s, shell); q.data.materials.append(corn); q.parent = o; q.visible_shadow = False
        e = bpy.data.objects.new('EyeSocket.' + s, None); link(e); e.location = c
        o.parent = e
        attach(h['rig'], e, 'head')
        h['eyes'][s] = o


def attach(rig, o, bone):
    """Bone parenting without a jump."""
    m = o.matrix_world.copy() if o.matrix_world != Matrix() else Matrix.LocRotScale(o.location, o.rotation_euler, o.scale)
    o.parent, o.parent_type, o.parent_bone = rig, 'BONE', bone
    b = rig.data.bones[bone]
    o.matrix_parent_inverse = (rig.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    o.matrix_basis = m


# ---------------------------------------------------------------- hair

class Surface:
    def __init__(s, o):
        for m in o.modifiers:
            m.show_viewport = m.type == 'SUBSURF'
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        s.co, s.no = coords(me), normals(me)
        me.calc_loop_triangles(); n = len(me.loop_triangles)
        a = np.empty(n * 3, 'i'); me.loop_triangles.foreach_get('vertices', a); s.tri = a.reshape(-1, 3)
        l = np.empty(n * 3, 'i'); me.loop_triangles.foreach_get('loops', l)
        uv = np.empty(len(me.loops) * 2, 'f'); me.uv_layers[0].data.foreach_get('uv', uv)
        s.uv = uv.reshape(-1, 2)[l].reshape(-1, 3, 2)
        s.at = {}
        for k in ('lip', 'ear', 'dorsal'):
            v = np.empty(len(me.vertices), 'f'); me.attributes[k].data.foreach_get('value', v); s.at[k] = v
        v = np.empty(len(me.vertices) * 3, 'f'); me.attributes['jax'].data.foreach_get('vector', v); s.at['jax'] = v.reshape(-1, 3)
        ev.to_mesh_clear()
        for m in o.modifiers:
            m.show_viewport = True
        P = s.co[s.tri]; s.area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
        s.mid = P.mean(1)

    def sample(s, dens, n):
        """n random roots with probability proportional to dens (per vertex) times area."""
        w = dens[s.tri].mean(1) * s.area
        t = RNG.choice(len(w), n, p=w / w.sum())
        b = RNG.dirichlet((1, 1, 1), n)
        f = lambda A: (A[s.tri[t]] * b[..., None]).sum(1)
        return f(s.co), nrm(f(s.no)), (s.uv[t] * b[..., None]).sum(1), f

    def nearest(s, pts):
        P = s.co[s.tri]
        uv, no, out = [], [], []
        for p in pts:
            c = np.argsort(((s.mid - p) ** 2).sum(1))[:1][0]
            b = np.full(3, 1 / 3)
            out.append(P[c].mean(0)); uv.append(s.uv[c].mean(0)); no.append(s.no[s.tri[c]].mean(0))
        return np.array(out), nrm(np.array(no)), np.array(uv)


def hair_mat(name, melanin, red, rough=.32, var=.15):
    g = Graph(name)
    n = g.new('ShaderNodeBsdfHairPrincipled', model='CHIANG', parametrization='MELANIN')
    info = g.new('ShaderNodeHairInfo')
    grey = g.step(Sock(g, info.outputs['Random']), .93, .95)
    for k, v in {'Melanin': g.mix(grey, melanin, .12), 'Melanin Redness': red, 'Roughness': rough, 'Radial Roughness': .35, 'Random Color': var,
                 'Random Roughness': .2, 'Random': Sock(g, info.outputs['Random'])}.items():
        g.link(v, n.inputs[k])
    return g.done(Sock(g, n.outputs[0]))


def strands(h, name, P, uv, rad, mat, taper=.25):
    """P: (strands, points, 3). Bound to the skin so hairs follow blinks, breath and muscle."""
    n, k = P.shape[:2]
    cu = bpy.data.hair_curves.new(name); cu.add_curves([k] * n)
    cu.attributes['position'].data.foreach_set('vector', P.astype('f').ravel())
    r = np.outer(np.broadcast_to(rad, n), 1 - (1 - taper) * np.linspace(0, 1, k) ** 1.5)
    a = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')
    a.data.foreach_set('value', r.astype('f').ravel())
    a = cu.attributes.new('surface_uv_coordinate', 'FLOAT2', 'CURVE'); a.data.foreach_set('vector', uv.astype('f').ravel())
    cu.surface = h['body']; cu.surface_uv_map = h['body'].data.uv_layers[0].name
    cu.materials.append(mat)
    o = link(bpy.data.objects.new(name, cu)); o.parent = h['rig']
    ng = bpy.data.node_groups.get('FollowSkin')
    if not ng:
        ng = bpy.data.node_groups.new('FollowSkin', 'GeometryNodeTree')
        for io in ('INPUT', 'OUTPUT'):
            ng.interface.new_socket('Geometry', in_out=io, socket_type='NodeSocketGeometry')
        i, d, u = (ng.nodes.new(t) for t in ('NodeGroupInput', 'GeometryNodeDeformCurvesOnSurface', 'NodeGroupOutput'))
        ng.links.new(i.outputs[0], d.inputs[0]); ng.links.new(d.outputs[0], u.inputs[0])
    o.modifiers.new('Follow skin', 'NODES').node_group = ng
    return o


def growth(co, no, ear, lip, ec, nose):
    """Where hair grows: (scalp density, beard density) for any set of skin points."""
    (ex, ey, ez), (x, y, z) = ec, co.T
    ax = np.abs(x)
    # ---- scalp: hairline is a curve in (width, depth), receding slightly at the temples
    dep = y - (ey - .02)          # distance behind the brow plane
    front = ez + .078 - .010 * sm(ax, .0, .035) + .006 * gs(ax - .012, .012)
    fade = np.maximum(sm(z, front - .003, front + .007) * sm(ax, .075, .055),
                      sm(dep, .062, .072) * sm(z, ez - .012 - .5 * np.maximum(dep - .1, 0), ez + .004 - .5 * np.maximum(dep - .1, 0)))
    fade = np.maximum(fade, sm(dep, .052 + .25 * np.maximum(ez + .045 - z, 0), .064 + .25 * np.maximum(ez + .045 - z, 0)) * sm(z, ez + .0, ez + .02))
    fade = fade * (ear < .05) * (z > ez - .075)
    mz = nose[2] - .030                                         # mouth line
    line = nose[2] - .016 + .55 * np.maximum(ax - .032, 0)      # cheek line climbs to the sideburn
    beard = sm(z, line + .004, line - .010) * sm(z, ez - .137, ez - .118) * (dep < .092)
    beard = np.maximum(beard, gs(ax - .074, .012) * sm(dep, .035, .05) * sm(dep, .078, .066) * sm(z, ez + .01, ez - .01) * (z > ez - .08))
    beard *= sm(lip, .35, .02) * (ear < .05) * (1 - .75 * gs(z - (mz - .010), .004) * gs(ax - .016, .007))
    beard *= np.where((z > nose[2] - .013) & (ax < .034), 0, 1) * np.where(co[:, 1] > ey + .075, 0, 1)
    beard *= np.where((np.linalg.norm(co - [0, nose[1] + .02, mz], axis=1) < .02) & (no[:, 1] > -.05), 0, 1)
    return fade, beard


def flow(roots, no, comb, L, k=8, lift=.5, curl=0., clump=.0, clumps=0):
    """Grow strands: leave along the normal, bend towards the comb direction, clump at the tips."""
    n = len(roots); L = np.broadcast_to(L, n)
    t = np.linspace(0, 1, k)
    comb = nrm(comb - (comb * no).sum(1, keepdims=True) * no)
    a = lift + (0 - lift) * 0
    ph = RNG.uniform(0, 6.28, n); side = np.cross(no, comb)
    P = np.empty((n, k, 3)); P[:, 0] = roots
    for i in range(1, k):
        bend = t[i] ** .6
        d = nrm(no * (a * (1 - .78 * bend))[:, None] + comb * (.25 + bend)[..., None]) if np.ndim(a) else \
            nrm(no * a * (1 - .78 * bend) + comb * (.25 + bend))
        d = d + curl * (np.sin(ph + t[i] * 7)[:, None] * side + np.cos(ph * 1.7 + t[i] * 6)[:, None] * no * .5)
        P[:, i] = P[:, i - 1] + nrm(d) * (L / (k - 1))[:, None]
    if clumps:
        from scipy.spatial import cKDTree
        c = RNG.choice(n, clumps, replace=False)
        o = c[cKDTree(roots[c]).query(roots)[1]]
        w = clump * (t ** 1.4)[None, :, None]
        P = P + ((P[o] - roots[o][:, None]) * (L / L[o])[:, None, None] + roots[o][:, None] - P) * w
    return P


def make_hair(h, quality=1.):
    s = Surface(h['body']); h['surface'] = s
    co, no = s.co, s.no; ex, ey, ez = h['ec']; nose = h['nose']
    x, y, z = co.T; ax = np.abs(x)
    N = lambda n: int(n * quality)
    dark = hair_mat('Hair', .93, .35)
    ear = s.at['ear']
    # ---- scalp: hairline is a curve in (width, depth), receding slightly at the temples
    fade, beard = growth(co, no, ear, s.at['lip'], h['ec'], nose)
    r, n, uv, f = s.sample(fade, N(52000))
    top = sm(r[:, 2], ez + .035, ez + .092)
    comb = np.c_[r[:, 0] * 3 + .22, -.55 + 0 * top, -.45 * (1 - top) - .1]
    wave = np.stack([np.sin(r @ v * 70 + p) for v, p in (((1, 2, 0), 1), ((2, -1, 1), 4), ((0, 1, 2), 2))], 1)
    L = (.0075 + .026 * top ** 1.2) * RNG.uniform(.75, 1.1, len(r)) * (.5 + .5 * f(fade[:, None])[:, 0])
    P = flow(r, n, comb + wave * .28, L, 9, lift=.30 + .45 * top, curl=.16, clump=.55, clumps=N(1500))
    h['hair'] = strands(h, 'Hair', P, uv, .000042, dark)
    # ---- beard: short, denser on chin and moustache, kept off the lips and high cheeks
    r, n, uv, f = s.sample(beard, N(15000))
    dn = f(beard[:, None])[:, 0]
    comb = np.c_[r[:, 0] * 6, np.full(len(r), -.15), np.full(len(r), -1.)]
    P = flow(r, n, comb + RNG.normal(0, .35, r.shape), .0062 * (.35 + .65 * dn) * RNG.uniform(.5, 1.15, len(r)), 6, lift=.8, curl=.18)
    h['beard'] = strands(h, 'Beard', P, uv, .000045, hair_mat('BeardHair', .86, .5, .36, .3))
    # ---- brows
    Ps, us = [], []
    for sx in (1, -1):
        bx = x * sx
        arc = ez + .0215 + .0045 * np.sin(np.clip((bx - .012) / .045, 0, 1) * 2.3) - .004 * sm(bx, .045, .060)
        wid = .0052 * (1 - .65 * sm(bx, .030, .058))
        d = gs(z - arc, wid) ** 1.5 * sm(bx, .009, .015) * sm(bx, .061, .050) * (y < ey + .02)
        r, n, uv, f = s.sample(d, 620); u = np.clip((r[:, 0] * sx - .012) / .045, 0, 1)
        az = (r[:, 2] - f(arc[:, None])[:, 0]) / .005
        comb = np.c_[sx * (.35 + u), 0 * u, 1.0 - 1.35 * u - .5 * az] + RNG.normal(0, .13, r.shape)
        Ps.append(flow(r, n, comb, (.0085 - .0025 * u) * RNG.uniform(.6, 1.1, len(r)), 7, lift=.45, curl=.05)); us.append(uv)
    strands(h, 'Brows', np.concatenate(Ps), np.concatenate(us), .00004, dark)
    # ---- lashes: follow the MakeHuman lash strips, whose inner edge is the lid margin
    Ps, us = [], []
    for key, pts in h['lash'].items():
        sd, up = key[0], key[1]
        c = h['eyes'][sd].parent.matrix_world.translation if False else (h['eye'][sd].min(0) + h['eye'][sd].max(0)) / 2
        rr = np.linalg.norm(pts - c, axis=1)
        for zsel, cnt, LL in ((1, 130, .0088), (-1, 70, .0052)):
            e = pts[(rr < np.median(rr)) & ((pts[:, 2] - c[2]) * zsel > 0)]
            if len(e) < 4: continue
            e = e[e[:, 0].argsort()]
            i = np.sort(RNG.uniform(0, len(e) - 1.001, cnt)); j = i.astype(int); q = (i - j)[:, None]
            root = e[j] * (1 - q) + e[j + 1] * q
            u = (root[:, 0] - c[0]) / .015
            d0 = np.c_[u * .55, np.full(cnt, -1.), np.full(cnt, -.15 * zsel)] + RNG.normal(0, .09, (cnt, 3))
            ll = LL * (1 - .45 * np.abs(u) ** 2) * RNG.uniform(.7, 1.1, cnt)
            tt = np.linspace(0, 1, 7)
            P = root[:, None] + (nrm(d0)[:, None] * tt[None, :, None] + np.array([0, 0, zsel * .75])[None, None] * (tt ** 2)[None, :, None]) * ll[:, None, None]
            _, _, uv = s.nearest(root)
            Ps.append(P); us.append(uv)
    g = Graph('LashHair'); lashm = g.done(g.principled(Base_Color=(.006, .004, .003), Roughness=.4))
    h['lashes'] = strands(h, 'Lashes', np.concatenate(Ps), np.concatenate(us), .00006, lashm, taper=.1)
    # ---- forearm hair and facial down
    arm = sm(ax, .33, .40) * sm(s.at['jax'][:, 0], .03, .02) * np.clip(.35 + .65 * no[:, 1] * 0 + .3 * np.sign(s.at['dorsal']), .02, 1)
    arm *= np.where(s.at['jax'][:, 0] > -.9, np.clip(s.at['dorsal'], 0, 1) * .5, 1)
    r, n, uv, f = s.sample(arm, N(4200))
    comb = np.c_[np.sign(r[:, 0]) * .6, np.full(len(r), -.5), np.full(len(r), -.7)] + RNG.normal(0, .3, r.shape)
    P = flow(r, n, comb, .011 * RNG.uniform(.4, 1.2, len(r)), 6, lift=.35, curl=.12)
    strands(h, 'ArmHair', P, uv, .000020, hair_mat('BodyHair', .7, .5))
    down = (z > ez - .11) * (y < ey + .07) * (s.at['lip'] < .1) * (ear < .3)
    r, n, uv, f = s.sample(down.astype(float), N(16000))
    P = flow(r, n, np.c_[r[:, 0] * 8, 0 * r[:, 0], -np.ones(len(r))] + RNG.normal(0, .3, r.shape), .0014 * RNG.uniform(.5, 1.3, len(r)), 4, lift=.6)
    strands(h, 'Down', P, uv, .0000085, hair_mat('DownHair', .12, .4))


# ---------------------------------------------------------------- shirt

def make_shirt(h):
    o = h['shirt']; me = o.data
    o.shape_key_clear() if me.shape_keys else None
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, smooth=.6); bm.to_mesh(me); bm.free()
    co = coords(me); ax = np.abs(co[:, 0]); bones = h['rig'].data.bones
    nk = np.array(bones['neck01'].head_local) + [0, -.017, 0]; nr = .073
    a, b = (np.array(bones[n].head_local) for n in ('upperarm01.L', 'lowerarm01.L'))
    along = ((co * [1, 1, 1] + 0) * 1); along[:, 0] = ax
    t = (along - a) @ (b - a) / ((b - a) @ (b - a))
    m = (co[:, 2] > .84) & ((t < .74) | (ax < .19))
    rad = np.hypot(co[:, 0], co[:, 1] - nk[1])
    collar = (rad < nr) & (co[:, 2] > nk[2] - .12)
    keep(o, m & ~collar); me = o.data; co, no = coords(me), normals(me)
    n = len(co); E = np.array([e.vertices[:] for e in me.edges])
    rim = np.zeros(n, bool)
    cnt = {}
    for p in me.polygons:
        for k in p.edge_keys: cnt[k] = cnt.get(k, 0) + 1
    for k, c in cnt.items():
        if c == 1: rim[list(k)] = True
    # snap the cut edges to clean curves: a round neckline and flat sleeve hems
    d = co - [0, nk[1], 0]; rad = np.hypot(d[:, 0], d[:, 1]); ax = np.abs(co[:, 0])
    neck = rim & (rad < nr * 1.5) & (co[:, 2] > nk[2] - .14)
    co[neck, 0] *= nr / rad[neck]; co[neck, 1] = nk[1] + d[neck, 1] * nr / rad[neck]
    ng_ = np.where(neck)[0]; th = np.arctan2(co[ng_, 1] - nk[1], co[ng_, 0])
    har = lambda a: np.stack([np.ones_like(a), np.sin(a), np.cos(2 * a), np.sin(3 * a), np.cos(4 * a)], 1)  # left-right symmetric curve
    fit = np.linalg.lstsq(har(th), co[ng_, 2], rcond=None)[0]
    lift = har(th) @ fit - co[ng_, 2]
    dn = np.hypot(co[:, 0], co[:, 1] - nk[1]); near = np.where((dn < nr + .03) & (co[:, 2] > nk[2] - .16))[0]
    from scipy.spatial import cKDTree
    dd, ii = cKDTree(co[ng_]).query(co[near]); co[near, 2] += lift[ii] * np.exp(-(dd / .014) ** 2)
    # neighbours within a few cm follow the smoothed rim
    t = (np.c_[ax, co[:, 1:]] - a) @ (b - a) / ((b - a) @ (b - a)); slvrim = rim & (ax > .2)
    e = (b - a) * (.72 - t[slvrim])[:, None]; e[:, 0] *= np.sign(co[slvrim, 0]); co[slvrim] += e
    hemrim = rim & (co[:, 2] < 1.0); co[hemrim, 2] = co[hemrim, 2].mean()
    base = co.copy()
    # drape: relax the skin-tight shell, then push it outward so it hangs off the shoulders
    for _ in range(34):
        s = np.zeros_like(co); d = np.zeros(n)
        np.add.at(s, E[:, 0], co[E[:, 1]]); np.add.at(s, E[:, 1], co[E[:, 0]]); np.add.at(d, E.ravel(), 1)
        q = co + (s / d[:, None] - co) * .5; q[rim] = co[rim]; co = q
    ax = np.abs(co[:, 0]); t = (np.c_[ax, co[:, 1:]] - a) @ (b - a) / ((b - a) @ (b - a))
    slv = sm(ax, .17, .21)
    loose = .006 + .016 * sm(co[:, 2], 1.36, 1.15) * (1 - slv) +   .009 * slv * sm(t, .1, .7)
    push = np.maximum(((base - co) * no).sum(1), 0) + loose
    co = co + no * push[:, None]
    me.vertices.foreach_set('co', co.astype('f').ravel()); put(me, 'rest', co)
    rimd = np.where(rim, 1., 0.); put(me, 'hem', rimd)
    g = Graph('Cotton'); p = g.attr('rest', True); x, y, z = p.xyz()
    hem = g.attr('hem')
    rib = g.math('SINE', x * 5200) * g.math('SINE', z * 4200)
    c = g.mix(g.noise(p, 9, 3), (.052, .078, .092), (.075, .105, .118)); c = g.mix(rib * .25 + .25, c, (.12, .15, .16))
    c = g.mix(g.step(g.noise(p, 1500, 2), .62, .75) * .3, c, (.3, .32, .32))
    hh = rib * .00012 + g.noise(p, 700, 2) * .0002 + g.math('SINE', hem * 28) * .0003
    me.materials.clear()
    me.materials.append(g.done(g.principled(Base_Color=c, Roughness=.92, Sheen_Weight=.35, Sheen_Roughness=.5, Specular_IOR_Level=.2, Normal=g.bump(hh, 1.))))
    for p in me.polygons: p.use_smooth = True; p.material_index = 0
    me.update()
    for m in list(o.modifiers):
        if m.type != 'ARMATURE': o.modifiers.remove(m)
    o.modifiers.new('sub', 'SUBSURF').render_levels = 3; o.modifiers['sub'].levels = 2
    # folds: ridged, stretched noise that pulls from the armpits
    ng = bpy.data.textures.new('folds', 'CLOUDS'); ng.noise_scale = .075; ng.noise_depth = 2; ng.noise_type = 'SOFT_NOISE'
    e = link(bpy.data.objects.new('FoldSpace', None)); e.rotation_euler = (0, .5, 0); e.scale = (1.4, 1., .55)
    dm = o.modifiers.new('folds', 'DISPLACE'); dm.texture = ng; dm.strength = .020; dm.mid_level = .5; dm.texture_coords = 'OBJECT'; dm.texture_coords_object = e
    e.hide_viewport = False
    collar_band(h, o, nk, nr)
    k = o.modifiers.new('thick', 'SOLIDIFY'); k.thickness = .0022; k.offset = -1; k.use_rim = True
    return o


def collar_band(h, shirt, nk, nr):
    """A knitted rib band around the neckline, skinned like the shirt beneath it."""
    co = coords(shirt.data); d = co - nk; rad = np.hypot(d[:, 0], d[:, 1]); th = np.arctan2(d[:, 1], d[:, 0])
    ok = (co[:, 2] > nk[2] - .16) & (rad < nr + .035)
    n = 160; A = np.linspace(-np.pi, np.pi, n, endpoint=False); V = []
    prof = [(-.004, -.0005), (-.0045, .003), (0, .0048), (.006, .0052), (.012, .0048), (.0165, .003), (.017, -.001)]
    def z(a, r):
        w = ok * (1e-9 + np.exp(-(((th - a + np.pi) % (2 * np.pi) - np.pi) / .16) ** 2 - ((rad - r) / .009) ** 2))
        return (w * co[:, 2]).sum() / w.sum()
    for q, up in prof:
        for a in A:
            r = nr + q; V.append((r * math.cos(a), nk[1] + r * math.sin(a), z(a, max(r, nr + .002)) + up))
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(prof) - 1) for k in range(n)]
    me = bpy.data.meshes.new('Collar'); me.from_pydata([tuple(v) for v in V], [], F); V = np.array(V)
    put(me, 'rest', V); put(me, 'ang', np.tile(np.sin(A * 80), len(prof)))
    o = link(bpy.data.objects.new('Collar', me)); o.parent = h['rig']
    for p in me.polygons: p.use_smooth = True
    for i, v in enumerate(V):
        for g in shirt.data.vertices[int(((co - v) ** 2).sum(1).argmin())].groups:
            nme = shirt.vertex_groups[g.group].name
            (o.vertex_groups.get(nme) or o.vertex_groups.new(name=nme)).add([i], g.weight, 'REPLACE')
    m = o.modifiers.new('Armature', 'ARMATURE'); m.object = h['rig']
    o.modifiers.new('sub', 'SUBSURF').render_levels = 2
    g = Graph('Rib'); p = g.attr('rest', True); x, y, z_ = p.xyz()
    a = g.math('SINE', g.math('ARCTAN2', y - float(nk[1]), x) * 150)
    c = g.mix(a * .5 + .5, (.035, .052, .062), (.075, .105, .118))
    me.materials.append(g.done(g.principled(Base_Color=c, Roughness=.95, Sheen_Weight=.3, Specular_IOR_Level=.2, Normal=g.bump(a, .0006))))


def make_trousers(h):
    o = h['legs']; me = o.data
    if me.shape_keys: o.shape_key_clear()
    co = coords(me); keep(o, co[:, 2] < 1.0)
    co, no = coords(me), normals(me); co = co + no * (.006 + .010 * sm(co[:, 2], .75, .3))[:, None]
    me.vertices.foreach_set('co', co.astype('f').ravel()); put(me, 'rest', co)
    g = Graph('Twill'); p = g.attr('rest', True); x, y, z = p.xyz()
    tw = g.math('SINE', (x + z) * 4200)
    me.materials.clear(); me.materials.append(g.done(g.principled(Base_Color=g.mix(tw * .5 + .5, (.022, .021, .022), (.045, .042, .042)), Roughness=.9, Normal=g.bump(tw, .0002))))
    for p in me.polygons: p.use_smooth = True; p.material_index = 0
    me.update()
    for m in list(o.modifiers):
        if m.type != 'ARMATURE': o.modifiers.remove(m)
    o.modifiers.new('sub', 'SUBSURF').render_levels = 2


def build(quality=1.):
    reset()
    h = make_body(); make_eyes(h); make_hair(h, quality); make_shirt(h); make_trousers(h)
    return h
