"""Small expression layer over Blender shader nodes, so materials read like maths."""
import bpy


class Sock:
    def __init__(s, g, sock):
        s.g, s.s = g, sock

    def _m(s, op, *a):
        return s.g.math(op, s, *a)

    __add__ = __radd__ = lambda s, o: s._m('ADD', o)
    __mul__ = __rmul__ = lambda s, o: s._m('MULTIPLY', o)
    __sub__ = lambda s, o: s._m('SUBTRACT', o)
    __rsub__ = lambda s, o: s.g.math('SUBTRACT', o, s)
    __truediv__ = lambda s, o: s._m('DIVIDE', o)
    __pow__ = lambda s, o: s._m('POWER', o)

    def xyz(s):
        n = s.g.new('ShaderNodeSeparateXYZ', {0: s})
        return [Sock(s.g, o) for o in n.outputs]


class Graph:
    def __init__(g, name):
        g.mat = bpy.data.materials.new(name)
        g.mat.use_nodes = True
        g.nt = g.mat.node_tree
        g.nt.nodes.clear()
        g.out = g.nt.nodes.new('ShaderNodeOutputMaterial')

    def link(g, v, inp):
        if isinstance(v, Sock):
            g.nt.links.new(v.s, inp)
        elif v is not None:
            if hasattr(inp.default_value, '__len__'):
                n = len(inp.default_value)
                v = (v,) * 3 if not hasattr(v, '__len__') else tuple(v)
                v = v[:n] if len(v) >= n else v + (1,) * (n - len(v))
            inp.default_value = v

    def new(g, kind, inputs=None, **props):
        n = g.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            g.link(v, n.inputs[k])
        return n

    def math(g, op, *a, clamp=False):
        return Sock(g, g.new('ShaderNodeMath', dict(enumerate(a)), operation=op, use_clamp=clamp).outputs[0])

    def attr(g, name, vec=False):
        n = g.new('ShaderNodeAttribute', attribute_name=name)
        return Sock(g, n.outputs['Vector' if vec else 'Fac'])

    def noise(g, v, scale, detail=3, rough=.55, dist=0, color=False):
        n = g.new('ShaderNodeTexNoise', {'Vector': v, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist})
        return Sock(g, n.outputs['Color' if color else 0])

    def voronoi(g, v, scale, feature='F1', rand=1., out=0):
        n = g.new('ShaderNodeTexVoronoi', feature=feature)
        g.link(v, n.inputs['Vector']); g.link(scale, n.inputs['Scale']); g.link(rand, n.inputs['Randomness'])
        return Sock(g, n.outputs[out])

    def step(g, x, a, b, lo=0., hi=1.):
        """Smoothstep from a to b, remapped to lo..hi."""
        n = g.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        for i, v in enumerate((x, a, b, lo, hi)):
            g.link(v, n.inputs[i])
        return Sock(g, n.outputs[0])

    def gauss(g, x, w):
        q = x / w
        return g.math('EXPONENT', q * q * -1.)

    def mix(g, f, a, b, mode='MIX'):
        n = g.new('ShaderNodeMix', data_type='RGBA', blend_type=mode)
        ins = [s for s in n.inputs if s.type == 'RGBA']
        g.link(f, n.inputs[0]); g.link(a, ins[0]); g.link(b, ins[1])
        return Sock(g, [s for s in n.outputs if s.type == 'RGBA'][0])

    def vec(g, x, y, z):
        return Sock(g, g.new('ShaderNodeCombineXYZ', {0: x, 1: y, 2: z}).outputs[0])

    def scale(g, v, s):
        return Sock(g, g.new('ShaderNodeVectorMath', {0: v, 1: s}, operation='MULTIPLY').outputs[0])

    def bump(g, h, dist, strength=1., normal=None):
        n = g.new('ShaderNodeBump', {'Height': h, 'Distance': dist, 'Strength': strength})
        if normal:
            g.link(normal, n.inputs['Normal'])
        return Sock(g, n.outputs[0])

    def principled(g, **k):
        n = g.new('ShaderNodeBsdfPrincipled', {a.replace('_', ' '): v for a, v in k.items()})
        return Sock(g, n.outputs[0])

    def done(g, shader):
        g.nt.links.new(shader.s, g.out.inputs[0])
        return g.mat
