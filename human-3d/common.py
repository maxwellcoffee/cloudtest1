import os, pathlib, math
import bpy, numpy as np
HERE = pathlib.Path(__file__).resolve().parent
CACHE = pathlib.Path(os.environ.get("HUMAN_CACHE", HERE / ".cache"))
MH = CACHE / "mh/usr/share/makehuman/data"

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def mesh_obj(name, verts, faces, uvs=None, smooth_shade=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if uvs is not None:
        l = me.uv_layers.new(name="UVMap"); idx = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", idx)
        l.data.foreach_set("uv", np.asarray(uvs, np.float32)[idx].ravel())
    if smooth_shade: me.shade_smooth()
    return o

def set_attr(me, name, vals, kind="FLOAT"):
    a = me.attributes.get(name) or me.attributes.new(name, kind, "POINT")
    a.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.asarray(vals, np.float32).ravel())

def coords(me):
    c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", c); return c.reshape(-1, 3)

class NT:
    """Tiny node-graph helper: nt('ShaderNodeX', {input: value-or-socket}, prop=value) -> node."""
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        try: self.mat.use_nodes = True
        except Exception: pass
        self.t = self.mat.node_tree; self.t.nodes.clear()
    def __call__(self, kind, inp=None, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (inp or {}).items(): self.set(n.inputs[k], v)
        return n
    def set(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): self.t.links.new(v.outputs[0], sock)
        else:
            if sock.type == "RGBA" and len(v) == 3: v = (*v, 1)
            sock.default_value = v
    def attr(self, name, out="Fac"): return self("ShaderNodeAttribute", attribute_name=name).outputs[out]
    def math(self, op, a, b=0.0, clamp=False):
        n = self("ShaderNodeMath", operation=op, use_clamp=clamp); self.set(n.inputs[0], a); self.set(n.inputs[1], b); return n.outputs[0]
    def mix(self, f, a, b, mode="MIX"):
        n = self("ShaderNodeMix", data_type="RGBA", blend_type=mode, clamp_factor=True)
        self.set(n.inputs[0], f); self.set(n.inputs[6], a); self.set(n.inputs[7], b); return n.outputs[2]
    def ramp(self, f, lo, hi, a=0.0, b=1.0):
        return self("ShaderNodeMapRange", {0: f, 1: lo, 2: hi, 3: a, 4: b}, interpolation_type="SMOOTHSTEP").outputs[0]
    def noise(self, vec, scale, detail=4.0, rough=.55, out=0):
        return self("ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough}).outputs[out]
    def scale(self, vec, s):
        return self("ShaderNodeVectorMath", {0: vec, 1: s}, operation="MULTIPLY").outputs[0]
    def img(self, path, color=True, **k):
        im = path if isinstance(path, bpy.types.Image) else bpy.data.images.load(str(path), check_existing=True)
        if not color: im.colorspace_settings.name = "Non-Color"
        return self("ShaderNodeTexImage", image=im, **k)
    def bump(self, h, dist, strength=1.0, normal=None):
        d = {"Height": h, "Distance": dist, "Strength": strength}
        if normal is not None: d["Normal"] = normal
        return self("ShaderNodeBump", d).outputs[0]
    def out(self, sh, disp=None):
        o = self("ShaderNodeOutputMaterial", {"Surface": sh})
        if disp: self.set(o.inputs["Displacement"], disp)
        return self.mat
