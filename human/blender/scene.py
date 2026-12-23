"""The room, the light, the performance, and the first-person camera."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
import human
from human import link, UP
from nodes import Graph

from timeline import *


# ---------------------------------------------------------------- performance

class Actor:
    def __init__(s, h):
        s.h, s.rig = h, h['rig']; s.B = s.rig.data.bones; s.P = s.rig.pose.bones
        for p in s.P: p.rotation_mode = 'QUATERNION'
        s.keyed = set()
        s.eye = Vector(h['ec'])

    def rot(s, bone, axis, ang):
        """Rotate a bone about an axis given in rest (armature) space."""
        R = s.B[bone].matrix_local.to_quaternion()
        s.P[bone].rotation_quaternion = R.inverted() @ Quaternion(Vector(axis), ang) @ R
        s.keyed.add(bone)

    def arm(s, sd, W, fdir, dors, pole):
        """Two-bone reach to wrist position W, with forearm roll spread along the forearm."""
        B, P = s.B, s.P; n = lambda b: f'{b}.{sd}'
        frame = lambda a, b: (lambda x, z: Matrix((x, z.cross(x), z)).transposed())(a.normalized(), a.cross(b).normalized())
        a0, e0, w0 = (B[n(k)].head_local for k in ('upperarm01', 'lowerarm01', 'wrist'))
        A = P[n('upperarm01')].head.copy(); W = Vector(W)
        l1, l2 = (e0 - a0).length, (w0 - e0).length; d = W - A
        L = min(d.length, (l1 + l2) * .995); x = d.normalized()
        c = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); q = math.sqrt(max(1 - c * c, 0))
        y = (Vector(pole) - x * Vector(pole).dot(x)).normalized()
        E = A + (x * c + y * q) * l1; W = A + x * L
        u0, v0, u, v = e0 - a0, w0 - e0, E - A, W - E
        D1 = frame(u, v) @ frame(u0, v0).inverted()
        fr = lambda a, b: (lambda X, Z: Matrix((X, Z.cross(X), Z)).transposed())(a.normalized(), (a.cross(b)).normalized())
        z0, z1 = u0.cross(v0), u.cross(v)
        D2 = Matrix((v.normalized(), z1.normalized().cross(v.normalized()), z1.normalized())).transposed() @ \
            Matrix((v0.normalized(), z0.normalized().cross(v0.normalized()), z0.normalized())).transposed().inverted()
        k = [B[n(f'finger{i}-1')].head_local for i in (2, 3, 5)]
        f0 = k[1] - w0; dn = (k[0] - k[2]).cross(f0)
        if dn.dot(Vector(UP[sd, 3])) < 0: dn = -dn
        D3 = fr(Vector(fdir), Vector(dors)) @ fr(f0, dn).inverted()
        rel = (D3 @ D2.inverted()).to_quaternion(); ax = v.normalized(); p = Vector((rel.x, rel.y, rel.z)).dot(ax)
        tw = 2 * math.atan2(p, rel.w); tw = (tw + math.pi) % (2 * math.pi) - math.pi
        Rt = lambda m: Quaternion(ax, tw * m).to_matrix() @ D2
        seq = [('upperarm01', D1), ('upperarm02', D1), ('lowerarm01', Rt(.30)), ('lowerarm02', Rt(.78)), ('wrist', D3)]
        par = P[n('shoulder01')].matrix.to_3x3().normalized(); parb = 'shoulder01'
        for b, D in seq:
            Rb, Rp = (B[n(i)].matrix_local.to_3x3() for i in (b, parb))
            M = D @ Rb
            P[n(b)].rotation_quaternion = ((par @ Rp.inverted() @ Rb).inverted() @ M).to_quaternion()
            s.keyed.add(n(b)); par, parb = M, b

    def finger(s, sd, f, curl, spread=0.):
        up = Vector(UP[sd, f])
        for k, m in ((1, .8), (2, 1.15), (3, .75)):
            b = f'finger{f}-{k}.{sd}'; bn = s.B[b]; d = (bn.tail_local - bn.head_local).normalized()
            R = bn.matrix_local.to_quaternion()
            q = Quaternion(d.cross(-up).normalized(), curl * m * (.55 if f == 1 else 1))
            if k == 1: q = Quaternion(up, spread) @ q
            s.P[b].rotation_quaternion = R.inverted() @ q @ R; s.keyed.add(b)

    def pose(s, t, frame=None, hands=True):
        X = (1, 0, 0); h = s.h
        pitch, focus, lens, gx, gz = gaze(t)
        br = math.sin(2 * math.pi * t / 4.0 - 1.2)
        # neck and head carry most of the look; the eyes finish it. Tiny sway: nobody stands still.
        hp = pitch * .72 + .012 * wob(t, 1, .8); hy = .014 * wob(t, 2, .6)
        s.rot('spine02', X, -.008 * br); s.rot('spine01', X, -.010 * br)
        for b, m in (('neck01', .25), ('neck02', .25), ('neck03', .2), ('head', .3)):
            s.rot(b, (1, .0, .0), hp * m)
        q = s.P['head'].rotation_quaternion; R = s.B['head'].matrix_local.to_quaternion()
        s.P['head'].rotation_quaternion = q @ (R.inverted() @ Quaternion((0, 0, 1), hy) @ R)
        for sd, sx in (('L', 1), ('R', -1)):
            s.rot('clavicle.' + sd, (0, sx, 0), -.016 * br - .05 * keys(t, (1.4, 0), (2.8, 1), (7.4, 1), (8.8, 0)))
        bpy.context.view_layer.update()
        up = keys(t, (1.5, 0), (3.0, 1), (7.3, 1), (8.9, 0)) if hands else 0
        e = s.eye
        for sd, sx, lag in (('L', 1, 0), ('R', -1, .12)):
            u = keys(t - lag, (1.5, 0), (3.0, 1), (7.3, 1), (8.9, 0)) if hands else 0
            phi = math.pi * keys(t - lag, (5.15, 0), (6.25, .93), (7.2, .93), (8.4, .2))
            hi = e + Vector((sx * .105, -.285, -.262 + .006 * br + .006 * wob(t, 3 + sx)))
            lo = e + Vector((sx * .27, -.09, -.80))
            W = lo.lerp(hi, u) + Vector((sx * .06, -.10, 0)) * math.sin(math.pi * u)
            tilt = -.10 * sx + .05 * wob(t, 5 + sx, .8)
            fh = Vector((tilt, -.20, .97)); fl = Vector((0, -.25, -1)); fd = fl.lerp(fh, u)
            if u < 1: fd = (Quaternion(X, -1.6 * 0) @ Vector((tilt * u, -math.sin(math.pi * u) * .9 - .22, -math.cos(math.pi * u))))
            dh = Vector((sx * math.sin(phi), math.cos(phi), .12)); dl = Vector((sx * .95, -.3, 0))
            s.arm(sd, W, fd, dl.lerp(dh, u) if u < 1 else dh, (sx * .75, .25, -1))
            for f in range(1, 6):
                rest = (.10, .24, .30, .34, .38)[f - 1]
                tt = t - lag - .11 * (5 - f)
                c = rest + .85 * (ss(tt, 3.45, 4.0) - ss(tt, 4.2, 4.85)) + 1.0 * (ss(tt, 6.35, 6.8) - ss(tt, 6.95, 7.4)) * (.6 if f == 1 else 1)
                c += .035 * wob(t, f * 2 + sx, 1.3) - .10 * u * (f > 1)
                s.finger(sd, f, c, (0, .10, .02, -.06, -.15)[f - 1] * -sx * u * .9 * (-1 if sd == 'R' else -1))
        # eyelids, eyes, expression
        kb = h['body'].data.shape_keys.key_blocks; cl = 1 - lid(t); sm_ = keys(t, (9.0, 0), (10.6, 1))
        look = pitch * .28 + .004 * wob(t, 7)
        val = {'eyeBlinkLeft': cl, 'eyeBlinkRight': cl, 'eyeLookDownLeft': .5 * min(pitch * 2, 1) * (1 - cl), 'eyeLookDownRight': .5 * min(pitch * 2, 1) * (1 - cl),
               'mouthSmileLeft': .34 * sm_, 'mouthSmileRight': .25 * sm_, 'eyeSquintLeft': .08 * sm_, 'eyeSquintRight': .08 * sm_,
               'browInnerUp': .30 * (ss(t, 8.5, 9.0) - ss(t, 9.3, 10.5))}
        for k, v in val.items():
            kb[k].value = v
            if frame is not None: kb[k].keyframe_insert('value', frame=frame)
        for sd, sx in (('L', 1), ('R', -1)):
            o = h['eyes'][sd]; conv = math.atan(.031 / focus) * sx * .9
            o.rotation_euler = (look - gz * .8, 0, -conv + gx * .8 - hy)
            if frame is not None: o.keyframe_insert('rotation_euler', frame=frame)
        if frame is not None:
            for b in s.keyed: s.P[b].keyframe_insert('rotation_quaternion', frame=frame)
        bpy.context.view_layer.update()
        return s.camera_pose(t, pitch, focus, lens, gx, gz, hy, frame)

    def camera_pose(s, t, pitch, focus, lens, gx, gz, hy, frame):
        cam = s.h.get('pov')
        if not cam: return
        Mh = s.P['head'].matrix @ s.B['head'].matrix_local.inverted()
        cam.location = Mh @ (s.eye + Vector((0, -.045, .0)))
        q = Quaternion((0, 0, 1), hy + gx) @ Quaternion((1, 0, 0), math.pi / 2 - pitch + gz)
        roll = Quaternion((0, 0, 1), .012 * wob(t, 9, .7))
        cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = Quaternion((0, 0, 1), math.pi) @ q @ roll
        hand = sum((s.P[f'finger3-1.{k}'].head for k in 'LR'), Vector()) / 2
        near = max((hand - cam.location).length, .28); k = keys(t, (1.6, 1), (2.8, 0), (7.5, 0), (8.75, 1))
        focus = 1 / lerp(1 / near, 1 / (2 * MIRROR), k)   # accommodation is linear in dioptres
        cam.data.lens = lens; cam.data.dof.focus_distance = max(focus * (1 + .015 * wob(t, 11, 2)), .1)
        if frame is not None:
            cam.keyframe_insert('location', frame=frame); cam.keyframe_insert('rotation_quaternion', frame=frame)
            cam.data.keyframe_insert('lens', frame=frame); cam.data.dof.keyframe_insert('focus_distance', frame=frame)


# ---------------------------------------------------------------- room

def box(name, lo, hi, mat):
    lo, hi = Vector(lo), Vector(hi)
    v = [(x, y, z) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


def make_room(h):
    e = Vector(h['ec']); my = e.y - .045 - MIRROR; h['mirror_y'] = my
    w = WIN; X, Y1, H = w['x'], 2.6, 2.75
    g = Graph('Plaster'); p = g.new('ShaderNodeTexCoord').outputs['Object']; from nodes import Sock; p = Sock(g, p)
    n = g.noise(p, 2.2, 6, .62); c = g.mix(n, (.36, .27, .20), (.56, .45, .35)); c = g.mix(g.step(g.noise(p, 9, 5, .7), .5, .75) * .5, c, (.30, .23, .175))
    pl = g.done(g.principled(Base_Color=c, Roughness=.9, Normal=g.bump(g.noise(p, 14, 8, .7) + g.noise(p, 90, 3) * .15, .006)))
    g = Graph('Wood'); p = Sock(g, g.new('ShaderNodeTexCoord').outputs['Object'])
    wd = g.noise(g.scale(p, (1, 1, .08)), 60, 5, .65, 1.5); c = g.mix(wd, (.045, .020, .010), (.16, .080, .038))
    wood = g.done(g.principled(Base_Color=c, Roughness=.42, Normal=g.bump(wd, .0006)))
    g = Graph('Silver'); glass = g.done(Sock(g, g.new('ShaderNodeBsdfAnisotropic', {'Color': (.93, .945, .94), 'Roughness': 0.}).outputs[0]))
    walls = [box('Floor', (-2.2, my - .1, -.1), (X, Y1, 0), wood), box('Ceiling', (-2.2, my - .1, H), (X, Y1, H + .1), pl),
             box('WallBack', (-2.2, Y1, 0), (X, Y1 + .1, H), pl), box('WallSide', (-2.3, my - .1, 0), (-2.2, Y1, H), pl)]
    front = box('WallFront', (-2.2, my - .12, 0), (X, my - .02, H), pl)
    t = .16
    for lo, hi in (((X, my - .12, 0), (X + t, w['y0'], H)), ((X, w['y1'], 0), (X + t, Y1, H)),
                   ((X, w['y0'], 0), (X + t, w['y1'], w['z0'])), ((X, w['y0'], w['z1']), (X + t, w['y1'], H))):
        box('WallWindow', lo, hi, pl)
    for i in range(1, w['bars_y']):
        y = lerp(w['y0'], w['y1'], i / w['bars_y']); box('Bar', (X + .06, y - w['bar'] / 2, w['z0']), (X + .10, y + w['bar'] / 2, w['z1']), wood)
    for i in range(1, w['bars_z']):
        z = lerp(w['z0'], w['z1'], i / w['bars_z']); box('Bar', (X + .06, w['y0'], z - w['bar'] / 2), (X + .10, w['y1'], z + w['bar'] / 2), wood)
    # mirror, a real one: the face in it is traced, not composited
    hw, hh, cz, fr = .30, .40, e.z - .015, .032
    m = bpy.data.meshes.new('Mirror'); m.from_pydata([(-hw, my, cz - hh), (hw, my, cz - hh), (hw, my, cz + hh), (-hw, my, cz + hh)], [], [(0, 1, 2, 3)])
    m.materials.append(glass); mir = link(bpy.data.objects.new('Mirror', m))
    F = [box('Frame', a, b, wood) for a, b in (((-hw - fr, my - .02, cz - hh - fr), (-hw, my + .018, cz + hh + fr)), ((hw, my - .02, cz - hh - fr), (hw + fr, my + .018, cz + hh + fr)),
                                               ((-hw, my - .02, cz - hh - fr), (hw, my + .018, cz - hh)), ((-hw, my - .02, cz + hh), (hw, my + .018, cz + hh + fr)))]
    for f in F: f.modifiers.new('b', 'BEVEL').width = .004
    h['front'] = [front, mir] + F
    # something soft in the background to give the reflection depth
    door = box('Door', (-.95, Y1 - .05, 0), (-.05, Y1, 2.1), wood)
    for i in range(5):
        box('Book', (.35 + i * .055, Y1 - .22, 1.30), (.395 + i * .055, Y1 - .03, 1.30 + .20 + .02 * ((i * 7) % 5)), wood)
    box('Shelf', (.25, Y1 - .26, 1.26), (1.2, Y1, 1.30), wood)
    # light: the sun, and the sky seen through the window
    s = link(bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))); s.data.energy = 3.6; s.data.angle = .012; s.data.color = (1, .80, .58)
    s.rotation_euler = Vector(SUN).to_track_quat('-Z', 'Y').to_euler()
    a = link(bpy.data.objects.new('Sky', bpy.data.lights.new('Sky', 'AREA'))); a.data.shape = 'RECTANGLE'; a.data.energy = 85; a.data.color = (.80, .90, 1)
    a.data.size, a.data.size_y = w['y1'] - w['y0'], w['z1'] - w['z0']
    a.location = (X + .02, (w['y0'] + w['y1']) / 2, (w['z0'] + w['z1']) / 2); a.rotation_euler = Vector((-1, 0, 0)).to_track_quat('-Z', 'Y').to_euler(); a.visible_camera = False
    b = link(bpy.data.objects.new('Bounce', bpy.data.lights.new('Bounce', 'AREA'))); b.data.energy = 12; b.data.size = 1.6; b.data.color = (1, .82, .66)
    b.location = (-1.9, .2, 1.5); b.rotation_euler = Vector((1, -.25, .05)).to_track_quat('-Z', 'Y').to_euler(); b.visible_camera = b.visible_glossy = False
    w_ = bpy.data.worlds.new('World'); bpy.context.scene.world = w_; w_.use_nodes = True; w_.node_tree.nodes['Background'].inputs[0].default_value = (.35, .5, .8, 1)


def setup(h, res=(960, 540), spp=32):
    sc = bpy.context.scene; r = sc.render
    r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100; r.fps = FPS
    r.use_persistent_data = True
    c = sc.cycles; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.transmission_bounces = 4; c.transparent_max_bounces = 12
    c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False; c.use_light_tree = True
    sc.cycles_curves.shape = 'RIBBONS'
    sc.frame_start, sc.frame_end = 0, FRAMES - 1
    cam = link(bpy.data.objects.new('POV', bpy.data.cameras.new('POV'))); cam.data.clip_start = .07
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8; cam.data.dof.aperture_blades = 0
    h['pov'] = cam; sc.camera = cam
    make_room(h)
    return Actor(h)
