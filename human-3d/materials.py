from common import *

def skin(tex, eyeC, value=.80, tan=(1.0, .87, .77), lip=(.36, .115, .085), lip_amt=.55, freckle=.22):
    n = NT("Skin"); co = n.attr("rest_co", "Vector")
    base = n.img(tex)
    big, mid = n.noise(co, 45, 5), n.noise(co, 260, 4)
    c = n("ShaderNodeHueSaturation", {"Saturation": 1.02, "Value": value, "Color": base}).outputs[0]
    c = n.mix(1.0, c, tan, "MULTIPLY")                                    # sun-tanned
    c = n.mix(n.math("MULTIPLY", n.ramp(big, .35, .7), .30), c, (.40, .155, .085))    # blotchy tone
    red = n.math("MULTIPLY", n.attr("redness"), n.ramp(mid, .25, .75, .35, .8))
    c = n.mix(n.math("MULTIPLY", red, .55), c, (.50, .125, .075))
    fre = n("ShaderNodeTexVoronoi", {"Vector": n("ShaderNodeVectorMath", {0: co, 1: n.scale(n.noise(co, 300, 2, out=1), (.004,)*3)}, operation="ADD").outputs[0], "Scale": 260, "Randomness": 1}).outputs[0]
    spots = n.math("MULTIPLY", n.ramp(fre, .30, .12), n.ramp(n.noise(co, 60, 2), .50, .62))
    c = n.mix(n.math("MULTIPLY", spots, freckle), c, (.17, .062, .03))                    # freckles / sun spots
    c = n.mix(n.math("MULTIPLY", n.attr("liptint"), lip_amt), c, lip)
    c = n.mix(n.math("MULTIPLY", n.attr("undereye"), .40), c, (.24, .095, .075))
    c = n.mix(n.math("MULTIPLY", n.attr("stubble"), .30), c, (.085, .055, .043))      # follicles under the beard
    # pores + micro creases, measured in metres
    warp = n("ShaderNodeVectorMath", {0: co, 1: n.scale(n.noise(co, 500, 2, out=1), (.0012,)*3)}, operation="ADD").outputs[0]
    pore = n("ShaderNodeTexVoronoi", {"Vector": warp, "Scale": 950}).outputs[0]
    crease = n("ShaderNodeTexVoronoi", {"Vector": warp, "Scale": 620}, feature="DISTANCE_TO_EDGE").outputs[0]
    notlip = n.ramp(n.attr("liptint"), 0, 1, 1, .15)
    h = n.math("ADD", n.math("MULTIPLY", n.ramp(pore, 0, .45), .55), n.math("MULTIPLY", n.ramp(crease, 0, .12), .45))
    h = n.math("MULTIPLY", h, notlip)
    liplines = n.math("MULTIPLY", n.noise(n.scale(co, (900, 100, 90)), 1, 3), n.math("MULTIPLY", n.attr("liptint"), 1.6))
    lum = n("ShaderNodeRGBToBW", {0: base}).outputs[0]                                # photo wrinkles as height
    nrm = n.bump(lum, .0035, .55)
    nrm = n.bump(n.noise(co, 130, 5, .6), .0011, .5, nrm)
    nrm = n.bump(n.math("ADD", h, liplines), .00022, .75, nrm)
    # age: forehead lines and crow's feet, drawn from the rest-pose position
    sp = n("ShaderNodeSeparateXYZ", {0: co}).outputs; wz = n.math("ADD", sp[2], n.math("MULTIPLY", n.noise(n.scale(co, (1, 1, .4)), 30, 4), .013))
    wz = n.math("SUBTRACT", wz, n.math("MULTIPLY", n.math("MULTIPLY", sp[0], sp[0]), 2.2))
    fl = n.ramp(n.math("SINE", n.math("MULTIPLY", wz, 2 * math.pi / .0098)), -.1, 1.0)
    fl = n.math("MULTIPLY", n.math("MULTIPLY", fl, n.attr("forehead")), n.ramp(n.noise(co, 55, 2), .36, .62, 0, 1))
    cf = 0.0
    for s, sg in (("L", 1), ("R", -1)):
        c0 = eyeC[s] + [sg * .010, 0, -.001]
        an = n.math("ARCTAN2", n.math("SUBTRACT", sp[2], float(c0[2])), n.math("MULTIPLY", n.math("SUBTRACT", sp[0], float(c0[0])), sg))
        an = n.math("ADD", an, n.math("MULTIPLY", n.noise(co, 120, 2), .35)); w = n.ramp(n.math("SINE", n.math("MULTIPLY", an, 17.0)), .1, 1.0)
        cf = n.math("ADD", cf, n.math("MULTIPLY", w, n.math("GREATER_THAN", n.math("MULTIPLY", sp[0], sg), 0)))
    cf = n.math("MULTIPLY", cf, n.attr("crow"))
    age = n.math("MAXIMUM", fl, cf); nrm = n.bump(n.math("MULTIPLY", age, -1.0), .0012, .55, nrm)
    c = n.mix(n.math("MULTIPLY", age, .08), c, (.20, .075, .045))
    ro = n.math("ADD", n.ramp(mid, .2, .8, .40, .56), n.math("MULTIPLY", n.attr("oily"), -.11))
    b = n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": ro, "IOR": 1.4, "Normal": nrm,
        "Subsurface Weight": 1.0, "Subsurface Radius": (1, .32, .16), "Subsurface Scale": .0036, "Subsurface Anisotropy": .75,
        "Coat Weight": n.math("MULTIPLY", n.attr("liptint"), .25), "Coat Roughness": .3}, subsurface_method="RANDOM_WALK_SKIN")
    return n.out(b)

def eye_outer():
    n = NT("Eye cornea + sclera"); co = n("ShaderNodeTexCoord").outputs["Object"]; th = n.attr("theta")
    v = n("ShaderNodeVectorMath", {0: co, 1: n.scale(n.noise(co, 300, 3, out=1), (.004,)*3)}, operation="ADD").outputs[0]
    ve = n("ShaderNodeTexVoronoi", {"Vector": v, "Scale": 230}, feature="DISTANCE_TO_EDGE").outputs[0]
    veins = n.math("MULTIPLY", n.ramp(ve, .035, 0), n.math("MULTIPLY", n.ramp(th, 28, 62), n.ramp(n.noise(co, 160), .4, .65)))
    c = n.mix(n.ramp(th, 25, 75), (.50, .43, .37), (.42, .22, .17))
    c = n.mix(n.math("MULTIPLY", veins, .6), c, (.42, .05, .035))
    scl = n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .16, "IOR": 1.38, "Subsurface Weight": .6,
        "Subsurface Radius": (1, .5, .35), "Subsurface Scale": .002, "Normal": n.bump(n.noise(co, 420, 2), .0002, .25)})
    glass = n("ShaderNodeBsdfGlass", {"Roughness": 0.0, "IOR": 1.336})
    lp = n("ShaderNodeLightPath"); pas = n.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"])
    cor = n("ShaderNodeMixShader", {0: pas, 1: glass, 2: n("ShaderNodeBsdfTransparent")})
    return n.out(n("ShaderNodeMixShader", {0: n.ramp(th, LIMBUS - 2.6, LIMBUS + 1.2), 1: cor, 2: scl}))
LIMBUS = 22.0

def iris():
    n = NT("Iris"); uv = n("ShaderNodeUVMap").outputs[0]
    s = n("ShaderNodeSeparateXYZ", {0: uv}); r = s.outputs[1]
    a = n.math("MULTIPLY", s.outputs[0], 2 * math.pi)
    p = lambda k, kr: n("ShaderNodeCombineXYZ", {0: n.math("MULTIPLY", n.math("COSINE", a), k), 1: n.math("MULTIPLY", n.math("SINE", a), k), 2: n.math("MULTIPLY", r, kr)}).outputs[0]
    fib = n.noise(p(17, 2.2), 1, 5, .65); fib2 = n.noise(p(5, 5), 1, 4)
    c = n.mix(n.ramp(fib, .32, .68), (.020, .028, .026), (.15, .17, .145))              # grey-green stroma
    c = n.mix(n.math("MULTIPLY", n.ramp(r, .74, .45), n.ramp(fib2, .3, .6, .5, 1)), c, (.21, .105, .032))   # amber collarette
    c = n.mix(n.ramp(r, .80, .99), c, (.012, .014, .016))
    c = n.mix(n.ramp(r, .43, .39), c, (.0005,)*3)
    b = n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .55, "Specular IOR Level": .2, "Normal": n.bump(fib, .0004, .7)})
    return n.out(b)

def tear():
    n = NT("Tear line")
    g = n("ShaderNodeBsdfPrincipled", {"Base Color": (1, 1, 1), "Roughness": .02, "IOR": 1.336, "Transmission Weight": 1.0})
    lp = n("ShaderNodeLightPath")
    return n.out(n("ShaderNodeMixShader", {0: lp.outputs["Is Shadow Ray"], 1: g, 2: n("ShaderNodeBsdfTransparent")}))

def hair(name, melanin, red, grey=0.0, rough=.32):
    n = NT(name); rnd = n("ShaderNodeHairInfo").outputs["Random"]
    m = n.ramp(rnd, 0, 1, melanin - .10, melanin + .06)
    if grey: m = n.mix(n.ramp(n.noise(n("ShaderNodeCombineXYZ", {0: n.math("MULTIPLY", rnd, 997.)}), 1, 0), .5 - grey, .5 - grey - .01), (melanin,)*3, (.09,)*3)
    b = n("ShaderNodeBsdfHairPrincipled", {"Melanin": m, "Melanin Redness": red, "Roughness": rough, "Radial Roughness": .45, "Random Roughness": .2, "Coat": .05},
          parametrization="MELANIN")
    return n.out(b)

def cloth(name, tex, nrm, ao=None, tint=(1, 1, 1), weave=2400., dust=.35, rough=.88, nstr=1.0, twill=False):
    n = NT(name); uv = n("ShaderNodeUVMap").outputs[0]; co = n.attr("rest_co", "Vector")
    c = n.mix(1, n.img(tex), tint, "MULTIPLY")
    if ao: c = n.mix(.75, c, n.img(ao, False), "MULTIPLY")
    c = n.mix(n.ramp(n.noise(co, 9, 6, .65), .3, .75, 0, .45), c, n.mix(1, c, (1.5, 1.42, 1.3), "MULTIPLY"))   # sun fade
    z = n("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    d = n.math("MULTIPLY", n.math("ADD", n.ramp(z, .62, .03, .12, .95), n.ramp(z, 1.40, 1.54, 0, .35)), n.ramp(n.noise(co, 14, 8, .7), .38, .72, .05, 1))
    c = n.mix(n.math("MULTIPLY", d, dust), c, (.47, .315, .185))
    u = n("ShaderNodeSeparateXYZ", {0: uv}); w = weave
    s1 = n.math("SINE", n.math("MULTIPLY", n.math("ADD", u.outputs[0], u.outputs[1]) if twill else u.outputs[0], w * 2 * math.pi))
    s2 = n.math("SINE", n.math("MULTIPLY", u.outputs[1], w * 2 * math.pi))
    wv = n.math("ADD", s1, n.math("MULTIPLY", s2, .25 if twill else 1.0))
    fuzz = n.noise(uv, w * .6, 3)
    nm = n("ShaderNodeNormalMap", {"Color": n.img(nrm, False), "Strength": nstr}).outputs[0] if nrm else None
    bm = n.bump(n.noise(co, 38, 6, .6), .006, .35, nm)
    bm = n.bump(n.math("ADD", wv, fuzz), .00012, .6, bm)
    c = n.mix(n.ramp(wv, 0, -1.6, 0, .28), c, (.02, .02, .02))
    b = n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": rough, "Specular IOR Level": .25, "Normal": bm,
        "Sheen Weight": .22, "Sheen Roughness": .45, "Sheen Tint": (1, .93, .84)})
    return n.out(b)

def scarf():
    n = NT("Scarf"); uv = n("ShaderNodeUVMap").outputs[0]; u = n("ShaderNodeSeparateXYZ", {0: uv}).outputs
    c = n.mix(n.ramp(n.noise(uv, 9, 6, .65), .3, .7), (.215, .060, .032), (.36, .135, .075))
    st = n.math("SINE", n.math("MULTIPLY", u[1], 2 * math.pi / .075)); c = n.mix(n.ramp(st, .90, .93, 0, .7), c, (.52, .40, .27))
    c = n.mix(n.math("MULTIPLY", n.ramp(n.noise(uv, 16, 8, .7), .42, .75), .45), c, (.47, .315, .185))
    k = 2 * math.pi * 900; a = n.math("SINE", n.math("MULTIPLY", u[0], k)); b_ = n.math("SINE", n.math("MULTIPLY", u[1], k)); wv = n.math("ADD", a, b_)
    slub = n.noise(n.scale(uv, (40, 900, 1)), 1, 3); c = n.mix(n.ramp(wv, .2, -1.6, 0, .35), c, (.06, .02, .012))
    nm = n.bump(n.math("ADD", wv, slub), .00035, .8, n.bump(n.noise(uv, 45, 5), .003, .35))
    b = n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .92, "Specular IOR Level": .2, "Normal": nm, "Sheen Weight": .35, "Sheen Roughness": .4, "Sheen Tint": (1, .85, .7)})
    tr = n("ShaderNodeBsdfTranslucent", {0: c, "Normal": nm})
    return n.out(n("ShaderNodeMixShader", {0: .18, 1: b, 2: tr}))

def leather(name, tex):
    n = NT(name); co = n.attr("rest_co", "Vector")
    c = n.mix(1, n.img(tex), (.62, .55, .50), "MULTIPLY"); z = n("ShaderNodeSeparateXYZ", {0: co}).outputs[2]
    d = n.math("MULTIPLY", n.ramp(z, .13, .0, .25, .95), n.ramp(n.noise(co, 40, 8, .7), .32, .65, .1, 1))
    c = n.mix(n.math("MULTIPLY", d, .75), c, (.50, .34, .20))
    h = n("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 700}, feature="DISTANCE_TO_EDGE").outputs[0]
    b = n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": n.math("ADD", .42, n.math("MULTIPLY", d, .4)),
        "Normal": n.bump(h, .0003, .5, n.bump(n("ShaderNodeRGBToBW", {0: n.img(tex)}).outputs[0], .003, .5))})
    return n.out(b)

def mouth(name, tex):
    n = NT(name)
    return n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": n.img(tex), "Roughness": .25, "Subsurface Weight": .4, "Subsurface Scale": .002}))

def sand():
    n = NT("Sand"); co = n("ShaderNodeTexCoord").outputs["Object"]
    c = n.mix(n.ramp(n.noise(co, 1.3, 8, .6), .3, .7), (.50, .325, .19), (.60, .41, .25))
    g = n.noise(co, 900, 3, .8)
    c = n.mix(n.ramp(g, .35, .65, 0, .35), c, (.27, .165, .095))
    nm = n.bump(g, .0012, .6, n.bump(n.noise(co, 60, 6, .7), .006, .4))
    return n.out(n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .92, "Specular IOR Level": .2, "Normal": nm}))
