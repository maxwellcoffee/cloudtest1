"""The light of the house: sky light and every bounce (the sun's too) for all rooms together. The direct sun is not baked, so people cast real shadows in it.

    bash $S/run.sh v/bin/python -u REPO/house/bake.py [look|draft|final] [--write] [--fresh] [--reuse] [--no-capture] [--threads=2]

look: a quick preview from the coarse pass alone. --write: only step 4 again (about two minutes), with the light of the last run of that quality.
One run does everything, writes REPO/play/house/light/ and says how long it took. It can be stopped and started again: finished pieces are kept in house_build/light/first and /<quality>
as long as no room, the sky or this file's settings changed (--reuse takes them anyway when the counts still fit: for trying out step 4; --fresh never does).
  1. capture  the game's own page is opened without people: which things stand where, which are hidden, and the sky the game uses
  2. geometry comes from play/house/*.glb, so vertex i here is vertex i in the game. Big flat surfaces get a second unwrap (charts, packed per part), all else light per vertex
  3. sample points (texels, vertices, and a coarse grid of points in the air of every room) are baked in Cycles as swarms of tiny squares that no ray can see: first coarsely with
     whole light paths, then finely with a single bounce onto a house that glows with the first result
  4. noise is smoothed inside each surface only, then graded (paint white, corners and what lies under furniture deeper) and written: <part>.webp (12 bits of light in two halves,
     two colour ratios) + <part>.json, grid.json (zlib in base64: a file nobody can look into keeps the page from being shared), gloss.webp (what a polished floor mirrors), a panorama per room for reflections and for the people, index.json
play/house/light.js reads it. A mesh that no longer matches (name, counts, checksum) falls back to the grid."""
import bpy, json, math, os, pathlib, pickle, re, subprocess, sys, time, hashlib, struct, io, zlib
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).resolve().parent; PLAY = HERE.parent / "play"; SRC = PLAY / "house"; OUT = SRC / "light"; PLAN = json.loads((SRC / "plan.json").read_text())
CACHE = pathlib.Path(os.environ.get("HUMAN_CACHE", HERE.parent / ".cache")); WORK = CACHE / "house_build" / "light"; WORK.mkdir(parents=True, exist_ok=True); OUT.mkdir(exist_ok=True)
PARTS = ["shell", "living_n", "living_s", "movement", "dining", "kitchen", "hall", "bathroom", "office", "bedroom"]
QUALITY = next((q for q in ("final", "look") if q in sys.argv), "draft"); ARG = {a.split("=")[0]: (a.split("=") + [""])[1] for a in sys.argv if a.startswith("--")}
# texel: scale of the lightmaps; rays per texel, per vertex, per point in the air; panorama size and rays
FIRST = dict(texel=2.0, tex=96, vert=32); Q = dict(look=dict(texel=2.0, tex=0, vert=0, air=24, pano=(256, 128, 24)), draft=dict(texel=2.0, tex=24, vert=12, air=96, pano=(192, 96, 48)), final=dict(texel=1.0, tex=128, vert=64, air=384, pano=(256, 128, 192)))[QUALITY]
TEXEL, TEXEL_SMALL, TEXEL_OUT, SIDE = .034, .022, .16, 512       # metres per lightmap texel: rooms, small things, outside; samples are baked SIDE*SIDE at a time
PAINT = re.compile(r"^(wall|ceiling|popcorn|popcorn_soft|trim|board|block|wall_low|closet_wall)$")      # white paint: the names shell.js uses too
LUM = np.array((.2126, .7152, .0722)); T0 = time.time(); log = lambda *a: print("##", round(time.time() - T0, 1), *a, flush=True)

# ------------------------------------------------------------------ 1. what the game shows
LAB = r'''<!DOCTYPE html><meta charset=utf-8><style>html,body{margin:0;height:100%}canvas{display:block;width:100%;height:100%}</style>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.min.js","three-mesh-bvh":"https://cdn.jsdelivr.net/npm/three-mesh-bvh@0.9.2/build/index.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.180.0/examples/jsm/"}}</script><canvas id=v></canvas>
<script type=module>
import * as THREE from 'three';import {createWorld,height} from './world.js';import {createHouse,PARTS} from './house.js';
const canvas=document.getElementById('v'),renderer=new THREE.WebGLRenderer({canvas}),scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(62,1,.04,2600),world=createWorld(scene,renderer);
const stub=new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>0:k==='then'||k===Symbol.iterator?undefined:stub,apply:()=>stub,set:()=>true}),soft=o=>new Proxy(o,{get:(t,k)=>k in t?t[k]:k==='then'?undefined:stub,set:(t,k,v)=>(t[k]=v,true)});
const who=n=>soft({name:n,pos:new THREE.Vector3(60,0,60),vel:new THREE.Vector3(),yaw:0,speed:0,man:new THREE.Group(),b:{},time:0}),him=who('Max'),her=who('Kuan Yin');
const G=soft({THREE,scene,cam,renderer,world,canvas,height,H:height,time:0,test:true,still:false,noLight:true,mode:'walk',him,her,me:her,other:him,pair:[him,her],hero:him,moves:undefined,audio:undefined,on:()=>()=>{},emit(){},addUpdate:()=>()=>{},wait:()=>new Promise(()=>{}),showSelf(){},interact:soft({add:o=>o,busy:false}),ui:soft({say:async()=>{},choose:async()=>-1}),fetchBytes:async u=>{const r=await fetch(u);if(!r.ok)throw new Error(u+' '+r.status);return r.arrayBuffer()}});
const house=G.house=await createHouse(G);for(const id of PARTS)await house.loadPart(id);
// a few seconds of ordinary life, so everything is where it rests
for(let i=0;i<90;i++){world.update(1/60,cam.position.copy(house.at(3,1.5,0)));house.update(1/60)}scene.updateMatrixWorld(true);
const inv=house.group.matrixWorld.clone().invert(),out=[];for(const id in house.parts){const p=house.parts[id];if(!p.gltf)continue;const{associations,json}=p.gltf.parser;p.root.traverse(o=>{if(!o.isMesh)return;const a=associations.get(o);if(a?.meshes===undefined)return;const n=a.nodes??associations.get(o.parent)?.nodes;let v=true;for(let q=o;q&&q!==p.root;q=q.parent)v&&=q.visible;out.push({part:id,node:n,prim:a.primitives??0,visible:v&&!(o.material.transparent&&o.material.opacity<.05),m:inv.clone().multiply(o.matrixWorld).toArray(),op:o.material.transparent?o.material.opacity:1})})}
// the sky as every material sees it, row 0 at the bottom, three.js equirectangular
const W=512,H=256,m=world.skyMat.clone();m.uniforms.uDisc.value=0;m.uniforms.uWarm.value=1;m.uniforms.uMood.value=0;m.uniforms.uTime.value=0;m.toneMapped=false;m.side=THREE.DoubleSide;m.depthTest=false;m.vertexShader='varying vec3 d;varying vec2 vU;void main(){vU=uv;gl_Position=vec4(position.xy,0.,1.);}';m.fragmentShader='varying vec2 vU;\n'+m.fragmentShader.replace('varying vec3 d;','').replace('void main(){','void main(){float a=(vU.x-.5)*6.28318531,b=(vU.y-.5)*3.14159265;vec3 d=vec3(cos(b)*cos(a),sin(b),cos(b)*sin(a));');
const es=new THREE.Scene(),sq=new THREE.Mesh(new THREE.PlaneGeometry(2,2),m);sq.frustumCulled=false;es.add(sq);const rt=new THREE.WebGLRenderTarget(W,H,{type:THREE.FloatType,colorSpace:THREE.LinearSRGBColorSpace});renderer.shadowMap.enabled=false;renderer.setRenderTarget(rt);renderer.render(es,new THREE.Camera());const px=new Float32Array(W*H*4);renderer.readRenderTargetPixels(rt,0,0,W,H,px);const sky=[];for(let i=0;i<W*H;i++)sky.push(+px[i*4].toFixed(4),+px[i*4+1].toFixed(4),+px[i*4+2].toFixed(4));
const s=world.sun,d=s.position.clone().sub(s.target.position).normalize();self.result=JSON.stringify({meshes:out,sky,w:W,h:H,sun:{dir:d.toArray(),color:s.color.toArray(),power:s.intensity}});self.ready=true;
</script>'''
NODE = r'''const{chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path'),[,,play,lab,out,web]=process.argv,mt={'.js':'text/javascript','.html':'text/html','.json':'application/json','.webp':'image/webp'};
(async()=>{const srv=http.createServer((q,r)=>{const u=decodeURI(q.url.split(/[?#]/)[0]),f=u==='/lab.html'?lab:path.join(play,u);if(!fs.existsSync(f)||!fs.statSync(f).isFile()){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mt[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)}).listen(0);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),p=await b.newPage({viewport:{width:64,height:64}});p.setDefaultTimeout(400000);p.on('pageerror',e=>{console.log('page error',e.message);process.exit(1)});p.on('console',m=>m.type()==='error'&&!/404/.test(m.text())&&console.log(m.text().slice(0,300)));
if(web){await p.route('**/three-mesh-bvh@**',r=>r.fulfill({path:web+'/b/package/build/index.module.js',contentType:'text/javascript'}));await p.route('**/cdn.jsdelivr.net/npm/three@0.180.0/**',r=>r.fulfill({path:web+'/t/package/'+r.request().url().split('three@0.180.0/')[1],contentType:'text/javascript'}))}
await p.goto('http://localhost:'+srv.address().port+'/lab.html');await p.waitForFunction('self.ready');fs.writeFileSync(out,await p.evaluate('self.result'));await b.close();srv.close()})().catch(e=>{console.log(e);process.exit(1)});'''
def pack(name, z):
    import base64; t = json.dumps({"what": "baked light, zlib then base64", "data": base64.b64encode(z).decode()}); (OUT / f"{name}.json").write_text(t); return len(t)

def capture():
    f = WORK / "capture.json"
    if "--no-capture" not in ARG:
        (WORK / "lab.html").write_text(LAB); (WORK / "lab.js").write_text(NODE); web = CACHE / "web"
        r = subprocess.run(["node", str(WORK / "lab.js"), str(PLAY), str(WORK / "lab.html"), str(WORK / "capture.new"), str(web) if (web / "t").exists() else ""], capture_output=True, text=True, timeout=500)
        if r.returncode == 0: (WORK / "capture.new").replace(f)
        log("capture", "ok" if r.returncode == 0 else "FAILED, " + ("using the last one" if f.exists() else "using the files as they are"), r.stdout[-600:], r.stderr[-300:])
    return json.loads(f.read_text()) if f.exists() else None

# ------------------------------------------------------------------ 2. geometry, straight from the glb files
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
def read_glb(path):
    b = path.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); body = b[28 + n:]
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; d = np.dtype(CT[a["componentType"]]); k = NC[a["type"]]; off = v.get("byteOffset", 0) + a.get("byteOffset", 0); st = v.get("byteStride", d.itemsize * k)
        r = np.ndarray((a["count"], k), d, body, off, (st, d.itemsize)).copy()
        if a.get("normalized") and d.kind in "iu": r = np.maximum(r / np.iinfo(d).max, -1.)
        return r.astype(np.int64) if a["type"] == "SCALAR" else r.astype(np.float64)
    return j, acc, body
def node_world(j):
    W = {}
    def go(i, M):
        n = j["nodes"][i]; L = np.eye(4)
        if "matrix" in n: L = np.array(n["matrix"], float).reshape(4, 4).T
        else:
            x, y, z, w = n.get("rotation", (0, 0, 0, 1)); s = n.get("scale", (1, 1, 1)); L[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * s; L[:3, 3] = n.get("translation", (0, 0, 0))
        W[i] = M @ L; [go(c, W[i]) for c in n.get("children", [])]
    [go(i, np.eye(4)) for i in j["scenes"][j.get("scene", 0)]["nodes"]]; return W
def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def albedo(j, body, pr, acc, n, cache):
    """a colour per vertex: factor x vertex colour x blurred texture"""
    from PIL import Image
    m = j["materials"][pr["material"]] if "material" in pr else {}; p = m.get("pbrMetallicRoughness", {}); c = np.tile(np.array(p.get("baseColorFactor", (1, 1, 1, 1)), float), (n, 1)); A = pr["attributes"]
    if "COLOR_0" in A: k = acc(A["COLOR_0"]); c[:, :3] *= k[:, :3]
    t = p.get("baseColorTexture")
    if t is not None and "TEXCOORD_0" in A:
        tx = j["textures"][t["index"]]; s = tx.get("extensions", {}).get("EXT_texture_webp", {}).get("source", tx.get("source"))
        if s not in cache: v = j["bufferViews"][j["images"][s]["bufferView"]]; o = v.get("byteOffset", 0); im = np.asarray(Image.open(io.BytesIO(body[o:o + v["byteLength"]])).convert("RGBA").resize((32, 32), Image.BOX), float) / 255; im[..., :3] = lin(im[..., :3]); cache[s] = im
        uv = acc(A["TEXCOORD_0"]); x = t.get("extensions", {}).get("KHR_texture_transform", {}); uv = uv * np.array(x.get("scale", (1, 1))) + np.array(x.get("offset", (0, 0))); q = (np.floor((uv % 1) * 32).astype(int)) % 32; c *= cache[s][q[:, 1], q[:, 0]]
    c[:, :3] *= 1 - .45 * p.get("metallicFactor", 1.); c[:, :3] = c[:, :3] * .65 + (c[:, :3] @ LUM)[:, None] * .35; return np.clip(c, 0, .9), m.get("alphaMode", "OPAQUE")
class Mesh: pass
def shape(o):
    """pieces built inside out are turned the right way for sampling; hair, wool and needles (swarms of tiny loose blades) are marked"""
    _, w = np.unique(np.round(o.p * 2e3).astype(np.int64), axis=0, return_inverse=True); w = w.ravel()[o.t]; n = w.max() + 1; c = connected_components(coo_matrix((np.ones(w.size), (np.r_[w[:, 0], w[:, 1], w[:, 2]], np.r_[w[:, 1], w[:, 2], w[:, 0]])), (n, n)), False)[1]; ft = c[w[:, 0]]; m = c.max() + 1; P = o.p[o.t]; sg = np.sign(np.linalg.det(o.M[:3, :3])) or 1
    k = np.bincount(ft, minlength=m); cen = np.stack([np.bincount(ft, P.mean(1)[:, i], m) for i in range(3)], 1) / np.maximum(k, 1)[:, None]; Q_ = P - cen[ft][:, None]; vol = np.bincount(ft, (Q_[:, 0] * np.cross(Q_[:, 1], Q_[:, 2])).sum(1), m) * sg / 6
    e = np.sort(np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), 1); u, cnt = np.unique(e, axis=0, return_counts=True); op = np.zeros(m, bool); op[c[u[cnt != 2, 0]]] = True; bad = ~op & (vol < -1e-9) & (k > 3)
    if bad.any(): v = np.zeros(o.n, bool); v[o.t[bad[ft]].ravel()] = True; o.nor[v] *= -1
    o.solid = ~op[ft]; r_ = np.zeros(m); np.maximum.at(r_, np.repeat(ft, 3), np.linalg.norm(Q_, axis=2).ravel()); o.hairy = float(((k[ft] <= 6) & (r_[ft] < .09)).mean()) > .5
def load(cap):
    seen = {(c["part"], c["node"], c["prim"]): c for c in cap["meshes"]} if cap else {}; L = []
    for part in PARTS:
        f = SRC / f"{part}.glb"
        if not f.exists(): log("no", f.name, "yet"); continue
        j, acc, body = read_glb(f); W = node_world(j); imgs = {}
        for i, nd in enumerate(j["nodes"]):
            if "mesh" not in nd or i not in W: continue
            for k, pr in enumerate(j["meshes"][nd["mesh"]]["primitives"]):
                c = seen.get((part, i, k)); name = nd.get("name") or next((q.get("name") for q in j["nodes"] if i in q.get("children", [])), str(i)); o = Mesh(); o.part, o.key = part, f"{name}#{k}"
                if c and not c["visible"]: continue
                raw = acc(pr["attributes"]["POSITION"]); o.n = len(raw); o.t = (acc(pr["indices"]).reshape(-1, 3) if "indices" in pr else np.arange(o.n).reshape(-1, 3)); o.M = np.array(c["m"], float).reshape(4, 4).T if c else W[i]
                s = np.arange(0, o.n, max(1, o.n >> 6)); o.sum = float((raw[s] * [1, 2, 3]).sum(1) @ (np.arange(len(s)) % 7 + 1)); o.p = raw @ o.M[:3, :3].T + o.M[:3, 3]; N = acc(pr["attributes"]["NORMAL"]) if "NORMAL" in pr["attributes"] else np.tile((0, 1, 0), (o.n, 1)); N = N @ np.linalg.inv(o.M[:3, :3]); o.nor = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
                o.alb, o.mode = albedo(j, body, pr, acc, o.n, imgs); o.ghost = o.mode == "BLEND"; o.mat = j["materials"][pr["material"]].get("name", "") if "material" in pr else ""; o.white = np.ones(o.n) if PAINT.match(o.mat) else .6 * smoothstep(.42, .70, o.alb[:, :3].min(1)); o.paint = bool(PAINT.match(o.mat)); o.ix = bool(nd.get("extras", {}).get("ix")); shape(o); o.moves = bool(o.ix and name.startswith(("blind_", "cords_", "front_door"))); L.append(o)
    log(len(L), "meshes,", sum(o.n for o in L), "vertices,", sum(len(o.t) for o in L), "triangles"); return L

# ------------------------------------------------------------------ 3. second unwrap: big flat pieces become charts
def outside(p):
    x, y, z = p.T; r = np.ones(len(p), bool)
    for R in PLAN["rooms"].values(): r &= ~((x > R["x0"] - .03) & (x < R["x1"] + .03) & (z > R["z0"] - .03) & (z < R["z1"] + .03) & (y > R["y"] - .06) & (y < R["ceil"] + .04))
    return r
def charts(o):
    P = o.p[o.t]; nn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(nn, axis=1); fn = nn / np.maximum(A, 1e-12)[:, None]; A = A / 2; T = len(o.t); _, weld = np.unique(np.round(o.p * 2e3).astype(np.int64), axis=0, return_inverse=True); w = weld.ravel()[o.t]
    e = np.sort(np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), axis=1); f = np.tile(np.arange(T), 3); k = np.lexsort((e[:, 1], e[:, 0])); e, f = e[k], f[k]; same = (e[1:] == e[:-1]).all(1); a, b = f[:-1][same], f[1:][same]
    edge = np.max([np.linalg.norm(P[:, i] - P[:, (i + 1) % 3], axis=1) for i in range(3)], axis=0)
    def comps(ok): c = coo_matrix((np.ones(ok.sum()), (a[ok], b[ok])), (T, T)); return connected_components(c, False)[1]
    dot = (fn[a] * fn[b]).sum(1); lab = comps(dot > .94); best = []
    for turn in (0, 1):
        n = lab.max() + 1; area = np.bincount(lab, A, n); mean = np.stack([np.bincount(lab, A * fn[:, i], n) for i in range(3)], 1); mean /= np.maximum(np.linalg.norm(mean, axis=1), 1e-12)[:, None]; flat = np.ones(n); np.minimum.at(flat, lab, np.where(A > 1e-9, (fn * mean[lab]).sum(1), 1)); big = np.bincount(lab, A * edge, n) / np.maximum(area, 1e-12)
        good = (area > .012) & (big > .15) & (flat > .72)
        if turn == 0:   # curved shells: cut by main direction and try again
            bad = (area > .012) & (big > .15) & (flat <= .72)
            if not bad.any(): break
            ax = np.argmax(np.abs(fn), 1) * 2 + (np.take_along_axis(fn, np.argmax(np.abs(fn), 1)[:, None], 1)[:, 0] > 0); key = np.where(bad[lab], lab * 7 + 1 + ax, lab * 7); ok = key[a] == key[b]; lab = comps(ok & ((dot > .94) | bad[lab[a]]))
    order = np.argsort(lab, kind="stable"); cut = np.searchsorted(lab[order], np.arange(n + 1)); return [(order[cut[i]:cut[i + 1]], mean[i], area[i]) for i in np.nonzero(good)[0]]
def flatten(o, tris, N, area):
    """rectangle on the chart's plane with the least area; returns axes, origin, size"""
    V = np.unique(o.t[tris]); h = np.array((0, 1, 0)) if abs(N[1]) < .8 else np.array((1, 0, 0)); u = np.cross(h, N); u /= np.linalg.norm(u); v = np.cross(N, u); q = np.stack([o.p[V] @ u, o.p[V] @ v], 1); best = None
    from scipy.spatial import ConvexHull
    try: hq = q[ConvexHull(q).vertices]
    except Exception: hq = q
    d = np.diff(np.r_[hq, hq[:1]], axis=0); an = np.unique(np.round(np.r_[0, np.arctan2(d[:, 1], d[:, 0]) % (np.pi / 2)], 4))
    for a in an[:200]:
        c, s = math.cos(a), math.sin(a); r = hq @ np.array(((c, -s), (s, c))); lo, hi = r.min(0), r.max(0); m = np.prod(hi - lo + .01)
        if best is None or m < best[0] - 1e-6: best = (m, a)
    a = best[1]; c, s = math.cos(a), math.sin(a); U, W = u * c + v * s, -u * s + v * c; q = np.stack([o.p[V] @ U, o.p[V] @ W], 1); lo, hi = q.min(0), q.max(0)
    if hi[1] - lo[1] > hi[0] - lo[0]: U, W = W, -U; q = np.stack([o.p[V] @ U, o.p[V] @ W], 1); lo, hi = q.min(0), q.max(0)
    return U, W, lo, hi - lo
def unwrap(L, fine):
    """per part: chart list with places in the atlas; marks the triangles"""
    atlas = {}
    for part in PARTS:
        C = []
        for o in L:
            if o.part != part: continue
            o.chart = np.full(len(o.t), -1)
            if o.ghost or o.mode == "MASK" or o.key.startswith(("blind_", "cords_")): continue      # slats change their shape, the door only turns
            for tris, N, area in charts(o):
                U, W, lo, sz = flatten(o, tris, N, area); out = part == "shell" and outside(o.p[o.t[tris]].mean(1) + N * .05).mean() > .5; tx = max(TEXEL_OUT, math.sqrt(area) / 60) if out else fine * (TEXEL_SMALL if area < .5 else TEXEL)
                w, h = (max(2, int(math.ceil(s / tx)) + 1) for s in sz)
                thin = not out and min(sz) < .12 and max(sz) > .3     # boards, slats, rails: light changes slowly along them
                if out and min(sz) < .04: h = 2
                if thin: w = max(2, int(math.ceil(sz[0] / (.05 * fine))) + 1); h = max(2, int(math.ceil(sz[1] / (.03 * fine))) + 1)
                c = Mesh(); c.o, c.tris, c.N, c.U, c.W, c.lo, c.w, c.h = o, tris, N, U, W, lo, w, h; c.step = (max(sz[0], 1e-4) / (w - 1), max(sz[1], 1e-4) / (h - 1)); c.id = len(C); o.chart[tris] = c.id; C.append(c)
        if not C: continue
        area = sum((c.w + 2) * (c.h + 2) for c in C); AW = max(256, max(c.w for c in C) + 2, min(2048, 2 ** math.ceil(math.log2(math.sqrt(area * 1.1))))); shelves = []; y = 0
        for c in sorted(C, key=lambda c: (-c.h, -c.w)):
            s = next((s for s in shelves if s[2] + c.w + 2 <= AW), None)
            if s is None: s = [y, c.h + 2, 0]; shelves.append(s); y += c.h + 2
            c.x, c.y = s[2] + 1, s[0] + 1; s[2] += c.w + 2
        atlas[part] = (C, AW, (y + 3) // 4 * 4); log(part, "lightmap", AW, "x", atlas[part][2], len(C), "charts,", sum(c.w * c.h for c in C), "texels,", sum((o.chart >= 0).sum() for o in L if o.part == part), "of", sum(len(o.t) for o in L if o.part == part), "triangles")
    return atlas
def rasterize(c):
    """for each texel of the chart: a point on the surface, its normal, covered or not"""
    o = c.o; P = o.p[o.t[c.tris]]; q = np.stack([(P @ c.U - c.lo[0]) / c.step[0], (P @ c.W - c.lo[1]) / c.step[1]], 2); best = np.full((c.h, c.w), 1e9); pos = np.zeros((c.h, c.w, 3)); nor = np.zeros((c.h, c.w, 3)); Ns = o.nor[o.t[c.tris]]
    lo = np.maximum(np.floor(q.min(1)).astype(int) - 1, 0); hi = np.minimum(np.ceil(q.max(1)).astype(int) + 1, (c.w - 1, c.h - 1))
    for i in range(len(q)):
        a, b, d = q[i]; e, f = b - a, d - a; D = e[0] * f[1] - e[1] * f[0]
        if abs(D) < 1e-9: continue
        xs, ys = np.meshgrid(np.arange(lo[i, 0], hi[i, 0] + 1), np.arange(lo[i, 1], hi[i, 1] + 1)); r = np.stack([xs, ys], -1) - a; u = (r[..., 0] * f[1] - r[..., 1] * f[0]) / D; v = (e[0] * r[..., 1] - e[1] * r[..., 0]) / D
        inside = (u >= 0) & (v >= 0) & (u + v <= 1); bar = np.stack([1 - u - v, u, v], -1)
        if not inside.all():   # nearest point on the triangle for texels just outside
            m = ~inside; pt = np.stack([xs, ys], -1)[m].astype(float); bd = np.full(len(pt), 1e9); bb = np.zeros((len(pt), 3))
            for s, t in ((0, 1), (1, 2), (2, 0)):
                A, B = q[i, s], q[i, t]; g = B - A; k = np.clip(((pt - A) @ g) / max(g @ g, 1e-12), 0, 1); dd = np.linalg.norm(pt - A - k[:, None] * g, axis=1); z = dd < bd; bd[z] = dd[z]; w = np.zeros((len(pt), 3)); w[:, s] = 1 - k; w[:, t] = k; bb[z] = w[z]
            bar[m] = bb; dist = np.zeros(inside.shape); dist[m] = bd
        else: dist = np.zeros(inside.shape)
        sl = (slice(lo[i, 1], hi[i, 1] + 1), slice(lo[i, 0], hi[i, 0] + 1)); z = dist < best[sl]; best[sl] = np.where(z, dist, best[sl]); pos[sl] = np.where(z[..., None], bar @ P[i], pos[sl]); nor[sl] = np.where(z[..., None], bar @ Ns[i], nor[sl])
    ok = best < 1.05; m = np.pad(ok, 1); sx = m[1:-1, 2:].astype(float) - m[1:-1, :-2]; sy = m[2:, 1:-1].astype(float) - m[:-2, 1:-1]   # edge texels look from a little further in, not from inside the next wall
    pos += (sx * .32 * c.step[0])[..., None] * c.U + (sy * .32 * c.step[1])[..., None] * c.W; ln = np.linalg.norm(nor, axis=2); nor = np.where(ln[..., None] > .2, nor / np.maximum(ln, 1e-9)[..., None], c.N); return pos, nor, ok

# ------------------------------------------------------------------ 4. sample points and Cycles
DIRS = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
def B3(p): return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)            # house -> Blender axes
def beside(o):
    """where the light of each vertex is measured: a little towards the middle of its triangles; and how long their edges are"""
    P = o.p[o.t]; cen = P.mean(1); e = np.linalg.norm(P[:, 1] - P[:, 0], axis=1); k = o.t.ravel(); cnt = np.maximum(np.bincount(k, minlength=o.n), 1); m = np.stack([np.bincount(k, np.repeat(cen[:, i], 3), o.n) for i in range(3)], 1) / cnt[:, None]; ed = np.bincount(k, np.repeat(e, 3), o.n) / cnt; d = m - o.p; d -= o.nor * np.minimum((d * o.nor).sum(1), 0)[:, None]; l = np.linalg.norm(d, axis=1); m = o.p + d * (np.minimum(.25 * l, .015) / np.maximum(l, 1e-9))[:, None]; return m, ed
def sunk(p, n):
    """what stands on the floor reaches a few millimetres into it, and the floor slab has no underside: measured there, every foot, tub, box and leg found bright desert light from below, and white things
    got brighter towards a dark floor. True for such points; and how high the floor is there"""
    i, w = rooms_at(p); y = np.array([PLAN["rooms"][q]["y"] for q in i])[w.argmax(1)]; return ~outside(p + n * .05 + (0, .05, 0)) & (n[:, 1] < .5) & (p[:, 1] < y + .008), y
def lift(p, n):
    """they are measured just above the floor instead: the light at the foot of a thing, not under it"""
    u, y = sunk(p, n); u &= p[:, 1] > y - .05; p = p.copy(); p[u, 1] = y[u] + .012; return p
def samples(L, atlas, air):
    pos, nor, size, at = [], [], [], 0
    def add(p, n, s): nonlocal at; pos.append(lift(p + n * .002, n)); nor.append(n); size.append(np.broadcast_to(np.asarray(s, float), len(p))); a = at; at += len(p); return slice(a, at)
    for part, (C, AW, AH) in atlas.items():
        for c in C: p, n, c.ok = rasterize(c); c.s = add(p[c.ok], n[c.ok], .25 * min(*c.step, .16)); c.pos = p; c.nor = n
    for o in L:
        m, ed = beside(o); o.s = add(m, o.nor, np.clip(.15 * ed, .0008, .01))
    grid = {}
    if not air: return np.concatenate(pos), np.concatenate(nor), np.concatenate(size), grid
    for id, R in PLAN["rooms"].items():
        ax = [np.linspace(a + m, b - m, max(2, int(round((b - a - 2 * m) / .5)) + 1)) for a, b, m in ((R["x0"], R["x1"], .2), (R["y"], R["ceil"], .12), (R["z0"], R["z1"], .2))]; g = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3); p = np.repeat(g, 6, 0); n = np.tile(DIRS, (len(g), 1)); grid[id] = (ax, add(p + n * .015, n, .015))
    return np.concatenate(pos), np.concatenate(nor), np.concatenate(size), grid
def build_scene(L, cap):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.render.threads_mode = "FIXED"; s.render.threads = int(ARG.get("--threads") or 2); s.cycles.max_bounces = 7; s.cycles.diffuse_bounces = 7; s.cycles.transparent_max_bounces = 12; s.cycles.use_adaptive_sampling = False; s.cycles.sample_clamp_indirect = 6; s.render.use_persistent_data = True; s.view_settings.view_transform = "Raw"
    def material(name, cut):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); c = nt.nodes.new("ShaderNodeVertexColor"); c.layer_name = "Col"; nt.links.new(c.outputs["Color"], d.inputs["Color"]); end = d.outputs[0]
        if cut: x = nt.nodes.new("ShaderNodeMixShader"); t = nt.nodes.new("ShaderNodeBsdfTransparent"); nt.links.new(c.outputs["Alpha"], x.inputs[0]); nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(end, x.inputs[2]); end = x.outputs[0]
        nt.links.new(end, out.inputs["Surface"]); return m
    mats = material("solid", False), material("leaf", True)
    for cut in (0, 1):
        M = [o for o in L if not o.ghost and (o.mode == "MASK") == bool(cut) and "gravel" not in o.key]   # the ground outside is part of the sky picture, already sunlit
        if not M: continue
        n = np.cumsum([0] + [o.n for o in M]); V = B3(np.concatenate([o.p for o in M])); T = np.concatenate([o.t + k for o, k in zip(M, n)]); me = bpy.data.meshes.new("house%d" % cut); mesh_from(me, V, T); a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([o.alb for o in M]).astype(np.float32).ravel()); me.materials.append(mats[cut]); PLACE[me.name] = M; bpy.context.collection.objects.link(bpy.data.objects.new(me.name, me))
    w = s.world = bpy.data.worlds.new("sky"); w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    if cap: im = bpy.data.images.new("sky", cap["w"], cap["h"], float_buffer=True, is_data=True); px = np.ones((cap["w"] * cap["h"], 4), np.float32); px[:, :3] = np.array(cap["sky"], np.float32).reshape(-1, 3); im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = im; nt.links.new(e.outputs[0], bg.inputs[0])
    else: bg.inputs[0].default_value = (.62, .60, .58, 1)
    sun = cap["sun"] if cap else dict(dir=(.7257, .5153, -.4552), color=(1, .72, .29), power=13); l = bpy.data.lights.new("Sun", "SUN"); l.energy = sun["power"]; l.color = sun["color"]; l.angle = .0093; so = bpy.data.objects.new("Sun", l); bpy.context.collection.objects.link(so); so.rotation_mode = "QUATERNION"; so.rotation_quaternion = Vector(B3(np.array(sun["dir"], float))).to_track_quat("Z", "Y"); portals(); M = [o for o in L if not o.ghost and o.mode != "MASK"]; tree = bvh(M); T = np.concatenate([o.t + k for o, k in zip(M, np.cumsum([0] + [o.n for o in M]))]); A = np.concatenate([o.alb for o in M])
    return s, bg, so, patches(L, sun, tree, lambda f: A[T[f]].mean(0)[:3]), np.array(sun["dir"], float)
def bvh(M): n = np.cumsum([0] + [o.n for o in M]); return BVHTree.FromPolygons([tuple(v) for v in np.concatenate([o.p for o in M]).tolist()], np.concatenate([o.t + k for o, k in zip(M, n)]).tolist(), all_triangles=True)
PLACE = {}
def glow(atlas):
    """second pass: every surface shines with what the first pass found, so one bounce is enough. Six times cheaper than whole paths, and calmer."""
    H = sum(a[2] for a in atlas.values()) + 4; W = max(a[1] for a in atlas.values()); pic = np.zeros((H, W, 4), np.float32); pic[..., 3] = 1; at = {}; y = 4      # the first rows stay black, for what has light per vertex
    for part, (C, AW, AH) in atlas.items(): pic[y:y + AH, :AW, :3] = C[0].picture; at[part] = y; y += AH
    im = bpy.data.images.new("glow", W, H, float_buffer=True, is_data=True); im.pixels.foreach_set(pic.ravel()); im.update(); im.pack()
    for name, M in PLACE.items():
        me = bpy.data.meshes[name]; uv, gl = [], []
        for o in M:
            k = o.t.ravel(); ch = np.repeat(o.chart, 3); q = np.full((len(k), 2), 1.5); g = o.found[k].copy(); lm = ch >= 0; g[lm] = 0
            for cid in np.unique(ch[lm]): c = atlas[o.part][0][cid]; r = np.nonzero(ch == cid)[0]; p = o.p[k[r]]; q[r, 0] = c.x + .5 + (p @ c.U - c.lo[0]) / c.step[0]; q[r, 1] = at[o.part] + c.y + .5 + (p @ c.W - c.lo[1]) / c.step[1]
            uv.append(q / (W, H)); gl.append(np.c_[g, np.ones(len(g))])
        me.uv_layers.new(name="LM").data.foreach_set("uv", np.concatenate(uv).astype(np.float32).ravel()); me.color_attributes.new("Found", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.concatenate(gl).astype(np.float32).ravel())
        m = me.materials[0]; m.cycles.emission_sampling = "NONE"; nt = m.node_tree; N = nt.nodes.new; d = next(n for n in nt.nodes if n.type == "BSDF_DIFFUSE"); t = N("ShaderNodeTexImage"); t.image = im; t.interpolation = "Linear"; u = N("ShaderNodeUVMap"); u.uv_map = "LM"; f = N("ShaderNodeVertexColor"); f.layer_name = "Found"; a = N("ShaderNodeVectorMath"); b = N("ShaderNodeVectorMath"); b.operation = "MULTIPLY"; e = N("ShaderNodeEmission"); add = N("ShaderNodeAddShader"); to = d.outputs[0].links[0].to_socket; col = d.inputs[0].links[0].from_socket
        for x, y_ in ((u.outputs[0], t.inputs[0]), (t.outputs[0], a.inputs[0]), (f.outputs[0], a.inputs[1]), (a.outputs[0], b.inputs[0]), (col, b.inputs[1]), (b.outputs[0], e.inputs[0]), (d.outputs[0], add.inputs[0]), (e.outputs[0], add.inputs[1]), (add.outputs[0], to)): nt.links.new(x, y_)
    s = bpy.context.scene; s.cycles.max_bounces = 1; s.cycles.diffuse_bounces = 1
def windows():
    for w in PLAN["walls"]:
        a, b = np.array(w["a"], float), np.array(w["b"], float); u = (b - a) / np.linalg.norm(b - a)
        for o in w["open"]:
            if o["kind"] == "window": c = a + u * (o["s"] + o["e"]) / 2; yield np.array((c[0], (o["y0"] + o["y1"]) / 2, c[1])), np.array((u[0], 0, u[1])), o["e"] - o["s"], o["y1"] - o["y0"]
def portals():
    """tells Cycles that the sky comes in through the windows"""
    for i, (c, u, w, h) in enumerate(windows()):
        n = np.cross(u, (0, 1, 0)); n = n if not outside((c + n * .4)[None])[0] else -n; l = bpy.data.lights.new("portal", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = w, h; l.cycles.is_portal = True; o = bpy.data.objects.new("portal", l); bpy.context.collection.objects.link(o); X = B3(u); Z = -B3(n); Y = np.cross(Z, X); from mathutils import Matrix
        M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = X, Y, Z, B3(c - n * .12); o.matrix_world = Matrix(M.tolist())
def patches(L, sun, tree, owner):
    """the first bounce of the sun, laid out by hand: every spot indoors that the sun reaches through the windows becomes a small glowing tile. Far less noise than waiting for rays to find it."""
    d = np.array(sun["dir"], float); d /= np.linalg.norm(d); X = np.cross((0, 1, 0), d); X /= np.linalg.norm(X); Y = np.cross(d, X); a = .025; V, C = [], []; E = np.array(sun["color"], float) * sun["power"]; seen = set()
    for c, u, w, h in windows():
        q = np.array([c + u * i * w / 2 + np.array((0, 1, 0)) * j * h / 2 for i in (-1, 1) for j in (-1, 1)]); xs, ys = np.floor((q @ X) / a), np.floor((q @ Y) / a); z = (q @ d).max()
        for i in range(int(xs.min()), int(xs.max()) + 1):
            for j in range(int(ys.min()), int(ys.max()) + 1):
                if (i, j) in seen: continue
                o = X * (i + .5) * a + Y * (j + .5) * a + d * (z + 12); p, n, f, _ = tree.ray_cast(o.tolist(), (-d).tolist())
                if p is None: continue
                p = np.array(p); n = np.array(n); n = n if n @ d > 0 else -n; k = n @ d
                if k < .06 or outside(p[None])[0]: continue
                seen.add((i, j)); alb = owner(f); V += [p + n * .0008 + (o_ - d * (o_ @ n) / k) for o_ in (-X * a / 2 - Y * a / 2, X * a / 2 - Y * a / 2, X * a / 2 + Y * a / 2, -X * a / 2 + Y * a / 2)]; C.append((alb, E * k))
    if not C: return None
    log(len(C), "tiles lit by the sun indoors"); me = bpy.data.meshes.new("tiles"); mesh_from(me, B3(np.array(V)), np.arange(len(V)).reshape(-1, 4)); alb = np.repeat([c[0] for c in C], 4, 0); em = alb * np.repeat([c[1] for c in C], 4, 0) / np.pi
    for name, v in (("Col", alb), ("Glow", em)): me.color_attributes.new(name, "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[v, np.ones(len(v))].astype(np.float32).ravel())
    m = bpy.data.materials.new("tiles"); m.use_nodes = True; m.cycles.emission_sampling = "FRONT"; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; ad = N("ShaderNodeAddShader"); df = N("ShaderNodeBsdfDiffuse"); e = N("ShaderNodeEmission"); a1, a2 = N("ShaderNodeVertexColor"), N("ShaderNodeVertexColor"); a1.layer_name, a2.layer_name = "Col", "Glow"; g = N("ShaderNodeNewGeometry"); inv = N("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; out = N("ShaderNodeOutputMaterial")
    for x, y in ((a1.outputs[0], df.inputs[0]), (a2.outputs[0], e.inputs[0]), (g.outputs["Backfacing"], inv.inputs[1]), (inv.outputs[0], e.inputs[1]), (df.outputs[0], ad.inputs[0]), (e.outputs[0], ad.inputs[1]), (ad.outputs[0], out.inputs[0])): nt.links.new(x, y)
    me.materials.append(m); o = bpy.data.objects.new("tiles", me); bpy.context.collection.objects.link(o); return o
def mesh_from(me, V, T):
    me.vertices.add(len(V)); me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel()); me.loops.add(T.size); me.loops.foreach_set("vertex_index", np.asarray(T, np.int32).ravel()); me.polygons.add(len(T)); k = T.shape[1]; me.polygons.foreach_set("loop_start", np.arange(len(T), dtype=np.int32) * k); me.update(calc_edges=True)
def swarm(P, N, S):
    """one tiny square per sample; square i owns pixel i of the target picture"""
    P, N = B3(P), B3(N); n = len(P); h = np.where(np.abs(N[:, 2:3]) < .9, (0, 0, 1.), (1., 0, 0)); u = np.cross(h, N); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(N, u); u, v = u * S[:, None], v * S[:, None]
    V = np.stack([P - u - v, P + u - v, P + u + v, P - u + v], 1).reshape(-1, 3); me = bpy.data.meshes.new("swarm"); mesh_from(me, V, np.arange(4 * n).reshape(-1, 4)); i = np.arange(n); x, y = i % SIDE, i // SIDE; uv = np.stack([np.stack([x + a, y + b], 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], 1) / SIDE
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel()); o = bpy.data.objects.new("swarm", me); bpy.context.collection.objects.link(o)
    for a in ("camera", "diffuse", "glossy", "transmission", "volume_scatter", "shadow"): setattr(o, "visible_" + a, False)
    m = bpy.data.materials.get("target")
    if not m: m = bpy.data.materials.new("target"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); q = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(d.outputs[0], q.inputs[0]); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.new("target", SIDE, SIDE, float_buffer=True, is_data=True); nt.nodes.active = t
    me.materials.append(m); return o
def bake(s, P, N, S, spp, folder, tag, sign, kind=dict(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"})):
    """radiosity / pi at every sample, in two independent halves: what differs between them is noise"""
    out = np.zeros((2, len(P), 3), np.float32); im = lambda: bpy.data.materials["target"].node_tree.nodes["Image Texture"].image; CH = SIDE * SIDE; n = math.ceil(len(P) / CH); buf = np.empty(CH * 4, np.float32); s.cycles.samples = max(1, spp // 2)
    for c in range(n):
        f = WORK / folder / f"{tag}_{c}.npy"; sl = slice(c * CH, min(len(P), (c + 1) * CH))
        if f.exists() and (f.with_suffix(".sig").read_text() == sign or "--reuse" in ARG and np.load(f, mmap_mode="r").shape[1] == sl.stop - sl.start): out[:, sl] = np.load(f); continue
        t = time.time(); o = swarm(P[sl], N[sl], S[sl]); bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        for h in (0, 1, 0, 1):
            if out[h, sl].any(): continue      # the third and fourth turn only when a half came back quite empty: the very first bake after the kind of light changes sometimes does
            s.cycles.seed = 11 + c * 7 + h * 1000; bpy.ops.object.bake(margin=0, use_clear=True, **kind); im().pixels.foreach_get(buf); out[h, sl] = buf.reshape(-1, 4)[:sl.stop - sl.start, :3]
        me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me); f.parent.mkdir(exist_ok=True); np.save(f, out[:, sl]); f.with_suffix(".sig").write_text(sign); log("baked", tag, c + 1, "of", n, "in", round(time.time() - t, 1), "s")
    return out
WALLS = re.compile(r"^(wall|wall_low|ceiling|popcorn|popcorn_soft|block|closet_wall)$")
def cover(s, L, P, N, S, spp, folder, sign):
    """how much of what a sample sees within a metre is furniture: 0 in the open and in the bare corner of a room, towards 1 under a table. A desk shades the wall under it far more than the even light of a small room would tell."""
    was = [(o, o.hide_render) for o in bpy.context.scene.objects if o.type == "MESH"]; [setattr(o, "hide_render", True) for o, _ in was]; M = [o for o in L if not o.ghost and o.part != "shell" and o.mode != "MASK" and not o.hairy and not WALLS.match(o.mat)]; n = np.cumsum([0] + [o.n for o in M])
    me = bpy.data.meshes.new("things"); mesh_from(me, B3(np.concatenate([o.p for o in M])), np.concatenate([o.t + k for o, k in zip(M, n)])); m = bpy.data.materials.new("things"); m.use_nodes = True; me.materials.append(m); ob = bpy.data.objects.new("things", me); bpy.context.collection.objects.link(ob); d = s.world.light_settings.distance; s.world.light_settings.distance = 1.0
    r = 1 - bake(s, P, N, S, spp, folder, "cover", sign, dict(type="AO")).mean((0, 2)); s.world.light_settings.distance = d; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); [setattr(o, "hide_render", h) for o, h in was]; return r
def turn_sheets(L):
    """cloth, shades and leaves are single sheets seen from both sides but hold one light: where a sheet's normal looks straight into something (a quilt modelled face down on the bed), measure on the open side"""
    M = [o for o in L if not o.ghost and o.mode != "MASK"]; cast = bvh(M).ray_cast; count = 0
    def shut(p, n):
        h = (0, 1., 0) if abs(n[1]) < .9 else (1., 0, 0); u = np.cross(h, n); u /= max(np.linalg.norm(u), 1e-9); v = np.cross(n, u); q = p + n * .004; return sum(cast(q.tolist(), d.tolist(), .12)[0] is not None for d in (n, n * .5 + u * .866, n * .5 - u * .866, n * .5 + v * .866, n * .5 - v * .866)) >= 4
    for o in L:
        o.sheet = np.zeros(o.n, bool); o.sheet[o.t[~o.solid].ravel()] = True
        if o.hairy or not o.sheet.any() or np.ptp(o.p, axis=0).max() > 6: continue
        for i in np.nonzero(o.sheet)[0]:
            if shut(o.p[i], o.nor[i]) and not shut(o.p[i], -o.nor[i]): o.nor[i] *= -1; count += 1
    log(count, "sheet vertices measured from the open side")
def probe_rays(L, P, N, sundir):
    """valid: not buried inside something solid (sees mostly its back faces; loose sheets such as slats and cloth do not count). sunny: the sun can reach it when blinds and door are out of the way"""
    M = [o for o in L if not o.ghost and o.mode != "MASK"]; tree = bvh(M); solid = np.concatenate([o.solid for o in M]).tolist(); h = np.where(np.abs(N[:, 1:2]) < .9, (0, 1., 0), (1., 0, 0)); u = np.cross(h, N); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(N, u)
    D = np.stack([N, N * .5 + u * .866, N * .5 - u * .866, N * .5 + v * .866, N * .5 - v * .866], 1); back = np.zeros(len(P), np.uint8); cast = tree.ray_cast; Pl = P.tolist(); Dl = D.tolist()
    for i, p in enumerate(Pl):
        b = 0
        for d in Dl[i]:
            q = cast(p, d, .7); nn = q[1]
            if nn is not None and solid[q[2]] and nn[0] * d[0] + nn[1] * d[1] + nn[2] * d[2] > .02: b += 1
            elif b == 0 and d is Dl[i][1]: break      # two clear directions are enough
        back[i] = b
    cast = bvh([o for o in M if not o.moves]).ray_cast; sd = tuple(sundir); sunny = np.zeros(len(P), bool)
    for i in np.nonzero(N @ sundir > -.2)[0].tolist(): sunny[i] = cast(Pl[i], sd)[0] is None
    return back < 4, sunny

# ------------------------------------------------------------------ 5. smoothing, writing
def calm(A, ok):
    """single sparks (a ray that found the sun by luck) come down to their neighbourhood"""
    from scipy.ndimage import uniform_filter
    l = (A @ LUM) * ok; m = uniform_filter(l, 7, mode="constant") / np.maximum(uniform_filter(ok.astype(float), 7, mode="constant"), 1e-3); return A * np.where(l > 2 * m + 1e-4, (2 * m + 1e-4) / np.maximum(l, 1e-9), 1)[..., None]
def smooth_chart(A, B, ok, pos, rounds, noise=0):
    """a-trous filter over the chart's own texels, only as strong as the noise seen between two half renders"""
    A, B = calm(A, ok), calm(B, ok); x = (A + B) / 2
    def sh(a, dy, dx):
        r = np.zeros_like(a); h, w = a.shape[:2]
        if abs(dy) >= h or abs(dx) >= w: return r
        r[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)] = a[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)]; return r
    own = var = ((A - B) @ LUM) ** 2 / 4 * ok; w = ok.astype(float)
    for d in (1, 2):   # local estimate of the noise
        v2, w2 = var.copy(), w.copy()
        for dy in (-d, 0, d):
            for dx in (-d, 0, d):
                if dy or dx: v2 += sh(var, dy, dx); w2 += sh(w, dy, dx)
        var = np.where(w2 > 0, v2 / np.maximum(w2, 1e-9), 0) * ok; w = ok.astype(float)
    var = np.maximum(var, own)      # a lone bright texel knows that it is noise
    if noise: var = np.maximum(var, noise ** 2)
    for r in range(rounds):
        d = 2 ** r; l = x @ LUM; s = 2.3 * np.sqrt(var) + 1e-4 + .024 * l; num = x * ok[..., None]; den = ok.astype(float); nv = var * ok
        for dy, ky in ((-d, .6), (0, 1), (d, .6)):
            for dx, kx in ((-d, .6), (0, 1), (d, .6)):
                if not (dy or dx): continue
                q, ql, qo, qv = sh(x, dy, dx), sh(l, dy, dx), sh(ok, dy, dx), sh(var, dy, dx); k = ky * kx * np.exp(-np.abs(ql - l) / (2.2 * s)) * qo; num += q * k[..., None]; den += k; nv += qv * k * k
        g = den > 0; x = np.where(g[..., None], num / np.maximum(den, 1e-9)[..., None], x); var = np.where(g, nv / np.maximum(den, 1e-9) ** 2, 0)
    # last, take the steps out of soft edges: a small round blur that stops only at hard ones
    l = np.log(np.maximum(x @ LUM, 1e-7)); num = np.zeros_like(x); den = np.zeros(ok.shape)
    for dy in range(-2, 3):
        for dx in range(-2, 3): qo = sh(ok, dy, dx); k = math.exp(-(dx * dx + dy * dy) / 2.6) * np.exp(-((sh(l, dy, dx) - l) / .45) ** 2) * qo; num += sh(x, dy, dx) * k[..., None]; den += k
    return np.where((den > 1e-6)[..., None], num / np.maximum(den, 1e-6)[..., None], x)
def fill(x, ok):
    """grow known texels outward until the picture is full"""
    x = x * ok[..., None]; ok = ok.copy()
    for _ in range(max(ok.shape)):
        if ok.all() or not ok.any(): break
        p = np.pad(x, ((1, 1), (1, 1), (0, 0))); m = np.pad(ok.astype(float), 1); s = sum(p[1 + a:p.shape[0] - 1 + a, 1 + b:p.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)); c = sum(m[1 + a:m.shape[0] - 1 + a, 1 + b:m.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)); new = ~ok & (c > 0); x[new] = s[new] / c[new][:, None]; ok |= new
    return x
def smooth_mesh(o, A, B, ok):
    x = (A + B) / 2; e = np.concatenate([o.t[:, [0, 1]], o.t[:, [1, 2]], o.t[:, [2, 0]]]); _, w = np.unique(np.c_[np.round(o.p * 2e3), np.round(o.nor * 4)].astype(np.int64), axis=0, return_inverse=True); w = w.ravel(); n = w.max() + 1; i, j = w[e].T; i, j = np.r_[i, j], np.r_[j, i]; k0 = i != j; i, j = i[k0], j[k0]
    c = np.bincount(w, ok, n); f = lambda v: np.bincount(w, v * ok, n) / np.maximum(c, 1); X = np.stack([f(x[:, q]) for q in range(3)], 1); var = f(((A - B) @ LUM) ** 2 / 4) / np.maximum(c, 1); ok = (c > 0).astype(float); N = np.zeros((n, 3)); N[w] = o.nor; P = np.zeros((n, 3)); P[w] = o.p; S_ = np.zeros(n, bool); S_[w] = o.sheet; dn = (N[i] * N[j]).sum(1); kn = np.clip(np.where(S_[i] & S_[j], np.abs(dn), dn), 0, 1) ** 4; L = np.linalg.norm(P[i] - P[j], axis=1); kn = kn * np.exp(-L / .06)
    d = np.bincount(i, ok[j], n); l = X @ LUM; m = np.bincount(i, ok[j] * l[j], n) / np.maximum(d, 1); X *= np.where((d >= 2) & (l > 4 * m + 1e-4), (4 * m + 1e-4) / np.maximum(l, 1e-9), 1)[:, None]; var = np.where(d > 0, (var + np.bincount(i, var[j], n)) / (1 + d), var)
    for _ in range(4):
        l = X @ LUM; s = np.sqrt(var) + 1e-4 + .01 * l; k = kn * np.exp(-np.abs(l[i] - l[j]) / (2.2 * (s[i] + s[j]) / 2)) * ok[j]; den = ok + np.bincount(i, k, n); X2 = np.stack([X[:, q] * ok + np.bincount(i, k * X[j, q], n) for q in range(3)], 1); g = den > 1e-6; X[g] = X2[g] / den[g][:, None]; var = np.where(g, (var + np.bincount(i, k * k * var[j], n)) / np.maximum(den, 1e-6) ** 2, var); ok = np.maximum(ok, g * .5)
    for _ in range(12):   # buried vertices take the light of their neighbours
        bad = ok == 0
        if not bad.any(): break
        c = np.bincount(i, ok[j], n); X2 = np.stack([np.bincount(i, ok[j] * X[j, q], n) for q in range(3)], 1); g = bad & (c > 0)
        if not g.any(): break
        X[g] = X2[g] / c[g][:, None]; ok[g] = .25
    g = ok > 0
    if g.any() and (o.hairy or not g.all()):
        t = cKDTree(P[g]); q = slice(None) if o.hairy else ~g; d, k = t.query(P[q], k=min(48 if o.hairy else 4, int(g.sum()))); m = X[g][k.reshape(len(k), -1)].mean(1); X[q] = m if not o.hairy else np.where(g[:, None], X * .2 + m * .8, m)      # loose blades share the light of the tuft; what is wholly buried takes the nearest
    return X[w]
RNG = np.random.default_rng(5)
# Indoors the light is really thirty times weaker than outside and very orange (it comes off the sand). The eye gets used to both, room by room, and sees white paint as white. So:
# every room gets its own level and its own white balance (they slide into each other through the openings); the slow part of the light on paint is evened out, its corners stay.
LEVEL, SOFT, ROOMS, WHITE, WARM, TINT = .108, .88, .18, .88, .24, .70                           # mean light in the air of a room; contrast inside a room; how much of the difference between rooms stays; how much of a room's own colour goes, and how much of it comes back on things that are not white; what is left of local tints (a couch on the wall beside it)
P_LIFT, P_SOFT, P_TINT = 2.40, 1.6, .60; SEAM = .74; P_TOP, P_EVEN = .36, .65      # paint: how much brighter, contrast of the slow light, local tints; how bright the thin side of a board stays beside its wall; the light of a white ceiling in the open, and how much of the difference to it is left on dimmer paint: shaded walls stay white
P_DOWN, P_UP = 1.0, .40                                                              # what is darker, or brighter, than the slow light of its wall: how much of that is left. Never above 1: it draws bands and halos
CORNER, P_CORNER, P_BEAMS, FLOOR, UNDER = .85, .46, .32, .18, .08                                  # how much corners darken things, paint, and the white ceiling between the beams; how much more a floor darkens under and beside furniture, and the darkest it gets there compared with a floor in the open
P_LEAST, P_TOUCH, P_ROOM = .16, .85, .9                                                                        # paint never falls below this share of its open light (the bounce inside a gap that the noise filter loses), but for what lies wholly behind or inside something; how much a wall darkens where most of what it sees within a metre is furniture: under a table, or in the last hand's breadth above a sofa (cover .35, a hand off: 8 %; .49, at the seam: a third); how much of a room's own darkness its white paint does not show
GAP = .16                                                                            # the least light in a crack between two cabinet doors (of the level of the room): a texel is wider than the crack and mostly buried, so it found none, and the edges were drawn with a black dashed line
C_FLOOR, C_THING = .55, .35                                                          # how much furniture (see cover()) shades a floor and other furniture. Paint has P_TOUCH instead, a narrow one: the light found
# on a wall already knows the sofa before it, and counting it three times over (as cover, as crease, as contrast) drew soot halos a foot wide round everything that stood by a white wall
PAINTED = {}                                                                         # id -> how bright the slow light on its paint is, against the air in the middle
PLANK = dict(movement=(1.11, 1.12, 1.21), dining=(1.62, 1.50, 1.34), kitchen=(1.38, 1.22, 1.08), hall=(.96, .89, .78), bathroom=(1.02, 1.0, 1.04)); PLANK_SOFT = .62   # the dark boards: light that white walls and a white ceiling send down, more than the brown paint of the capture did; measured against the stills room by room, with their tint. And how much contrast is left between a lit and a hidden stretch
CARPET = dict(living=(.43, .455, .50), office=(.76, .80, .87), bedroom=(.68, .72, .79))     # the same for the carpet: a floor of dark wool stays clearly darker, and cooler, than white walls, and sun on it stands out
ROOM = {}                                                                            # id -> level, white balance
# material: how much more or less light it gets than it should, the least it gets (of the level of its room), and what is left of that on its underside. The field stones and the mortar deep between them would be
# black holes beside a white wall; the beams are dark and heavy in the video, their undersides darkest
TRIM_LIGHT = {"stoneN": (1.7, .50, 1), "stoneE": (1.7, .50, 1), "beam": (1.25, 0, .55)}
WEAK = dict(thing=(.44, .46), paint=(.10, .60))                                      # dark boards send little light back up: how much darker white things, and white walls, get towards such a floor, and from which height (m)
SLAT = (.52, 1.10)                                                                   # a slat of a blind is dark along its upper edge, under the next one, and light along the lower
def slatted(o, x):
    if o.mat != "blind": return x
    _, w = np.unique(np.round(o.p * 2e3).astype(np.int64), axis=0, return_inverse=True); w = w.ravel(); t = w[o.t]; n = w.max() + 1; c = connected_components(coo_matrix((np.ones(t.size), (np.r_[t[:, 0], t[:, 1], t[:, 2]], np.r_[t[:, 1], t[:, 2], t[:, 0]])), (n, n)), False)[1][w]; m = c.max() + 1
    y = o.p[:, 1]; lo, hi = np.full(m, 9e9), np.full(m, -9e9); np.minimum.at(lo, c, y); np.maximum.at(hi, c, y); h = (hi - lo)[c]; f = (y - lo[c]) / np.maximum(h, 1e-6); k = SLAT[1] + (SLAT[0] - SLAT[1]) * smoothstep(0, 1, f); return x * np.where((h > .004) & (h < .06), k, 1)[:, None]
def weak(o, x, p, n):
    w0 = float(o.white.mean()) / (1. if o.part == "shell" else .6); d, h = WEAK["paint" if o.part == "shell" else "thing"]
    if w0 < .05 or o.mat in ("ceiling", "popcorn", "popcorn_soft"): return x
    s = x.shape; q = p.reshape(-1, 3); up = np.broadcast_to(n, s).reshape(-1, 3)[:, 1]; i, w = rooms_at(q); w = w * (w > 1e-3); y = w @ np.array([PLAN["rooms"][k]["y"] for k in i]) / np.maximum(w.sum(1), 1e-3)
    k = 1 - d * min(w0, 1) * (w @ np.array([float(PLAN["rooms"][k]["floor"] == "plank") for k in i])) * (1 - smoothstep(.0, h, q[:, 1] - y)) * (1 - smoothstep(.2, .7, up)); return (x.reshape(-1, 3) * np.where(outside(q), 1, k)[:, None]).reshape(s)
def trimmed(o, x, p, n):
    x = weak(o, x, p, n)
    if x.ndim == 2 and len(x) == o.n: x = slatted(o, x)
    if o.mat == "carpet" and o.part == "shell": s_ = x.shape; q = p.reshape(-1, 3); i, w = rooms_at(q); f = np.ones(len(q)) if abs(float(np.median(np.broadcast_to(n, s_).reshape(-1, 3)[:, 1]))) < .8 else rug_shade(q); return (x.reshape(-1, 3) * f[:, None] * np.where(outside(q)[:, None], 1, w @ np.array([CARPET.get(k, CARPET["living"]) for k in i]))).reshape(x.shape)
    if o.mat not in TRIM_LIGHT: return x
    g, low, under = TRIM_LIGHT[o.mat]; s = x.shape; x = x.reshape(-1, 3); inn = ~outside(p.reshape(-1, 3)); l = np.maximum(x @ LUM, 1e-7); f = low * tune(p.reshape(-1, 3))[2]; k = np.hypot(l * g, f) / l * (1 - (1 - under) * smoothstep(.3, .9, -np.broadcast_to(n, s).reshape(-1, 3)[:, 1])); return (x * np.where(inn, k, 1)[:, None]).reshape(s)
def meet_rooms(G, grid, ok, first):
    for id, (ax, sl) in grid.items():
        at = slice(sl.start - first, sl.stop - first); q = G[:, at].mean(0).reshape(-1, 6, 3); g = ok[at].reshape(-1, 6).all(1); q = q[g].mean(1) if g.any() else q.mean(1); m = np.median(q, 0); y = m @ LUM; wb = (m / y) ** -WHITE; ROOM[id] = (float(y), wb / ((wb * m / y) @ LUM))
    mid = math.exp(np.mean([math.log(v[0]) for v in ROOM.values()])); ROOM["_"] = (mid, np.ones(3)); log("rooms:", {k: (round(v[0], 4), v[1].round(2).tolist()) for k, v in ROOM.items()})
def rooms_at(p):
    """weights of the rooms at a point, wide enough to slide through an opening"""
    ids = list(PLAN["rooms"]); w = np.zeros((len(p), len(ids)))
    for k, id in enumerate(ids): R = PLAN["rooms"][id]; d = np.minimum.reduce([p[:, 0] - R["x0"], R["x1"] - p[:, 0], p[:, 2] - R["z0"], R["z1"] - p[:, 2]]); t = np.clip((d + .35) / .7, 0, 1); w[:, k] = t * t * (3 - 2 * t) + 1e-7 * np.exp(-np.abs(d))
    return ids, w / w.sum(1)[:, None]
def tune(p):
    ids, w = rooms_at(p); mid = ROOM["_"][0]; ly = w @ np.log([ROOM[i][0] for i in ids]); wb = w @ np.array([ROOM[i][1] for i in ids]); y = np.exp(ly); return y, wb, LEVEL * (y / mid) ** ROOMS
def grade(x, p, white=None, base=None, ao=None, floor=False, cov=None, crease=None, shape_=None):
    """x: light found, p: where (a little in front of the surface). Outside nothing changes."""
    sh = x.shape; x = x.reshape(-1, 3); p = p.reshape(-1, 3); inn = ~outside(p); y, wb, lev = tune(p); warm = wb ** (-WARM * (1 - (0 if white is None else np.broadcast_to(white, sh[:-1]).reshape(-1, 1)))); g = x * wb * warm; l = np.maximum(g @ LUM, 1e-7); r = l / y; k = lev * r ** SOFT; t = np.full(len(x), TINT)
    if white is not None:      # white: 1 for paint, a little less for a white fridge or cloth, 0 for everything with a colour
        a = np.broadcast_to(white, sh[:-1]).ravel(); ids, w = rooms_at(p); mine = np.exp(w @ np.log([PAINTED.get(i, 1.) for i in ids])) ** P_ROOM; b = r ** .6 if base is None else np.maximum(base.ravel() / y, 1e-6) / mine; pk = LEVEL * (lev / LEVEL) ** .7 * P_LIFT * np.clip(np.hypot(b, .33), 0, 2.2) ** P_SOFT; q = np.ones(len(x)) if base is None else np.maximum(r / (b * mine), .02); c = np.zeros(len(x)) if cov is None or base is None else cov.ravel(); m = P_LEAST * (1 - smoothstep(.85, .98, c)); pk = pk * (pk / P_TOP) ** (P_EVEN - 1); pk = pk if shape_ is None else pk ** (1 - FORM) * np.exp(w @ np.log([TOP[i] for i in ids]) * FORM) * shape_[0].ravel() * shape_[1].ravel(); pk = pk * (1 - P_TOUCH * smoothstep(.25, .72, c)) * np.where(q > 1, q ** P_UP, m + (1 - m) * np.minimum(q, 1) ** P_DOWN); k = np.exp(np.log(k) * (1 - a) + np.log(pk) * a); t = t + (P_TINT - t) * a
    if floor == "plank": ids, w = rooms_at(p); f = w @ np.array([PLANK.get(i, (1, 1, 1)) for i in ids]); k = lev * r ** PLANK_SOFT * (f @ LUM); g = g * f; l = np.maximum(g @ LUM, 1e-7)
    if ao is not None and floor: k = np.maximum(k * np.clip(ao.ravel(), .1, 1) ** FLOOR, np.minimum(k, lev * UNDER))
    elif ao is not None:   # for paint only the corners of the bare room count: what furniture hides is added back
        k = k * np.clip(ao.ravel() + (0 if cov is None or white is None else .95 * a * cov.ravel()), .3, 1) ** (CORNER if white is None else CORNER + ((crease or P_CORNER) - CORNER) * a)
    if cov is not None: k = k * np.clip(1 - np.clip(cov.ravel(), 0, 1), .15, 1) ** (C_FLOOR if floor else C_THING if white is None else C_THING * (1 - a))
    if white is not None and not floor: k = np.hypot(k, GAP * lev * (1 - a))
    c = l[:, None] + (g - l[:, None]) * t[:, None]; return np.where(inn[:, None], c * (k / l)[:, None], x).reshape(sh)
# FORM IN THE WHITE. The light really found on white paint has bounced so often that every wall ends at the same white, and window wall, corner, casing and blind melt into one sheet. So the slow light of the paint
# follows the windows for the larger part (FORM): what faces them is as white as ever, the wall they sit in and the far end of the ceiling lie lower, everything falls off softly into the corners. Worked out from
# the plan, not from noisy light, so it has no blotch and no border. TOP: the light of the brightest paint of a room. LOW: what a wall gets that sees no window at all, ceiling. TRIM: casings and skirting on it
FORM, TOP, LOW, TRIM = .78, dict(living=.52, movement=.50, dining=.47, kitchen=.47, hall=.45, bathroom=.52, office=.50, bedroom=.60), (.44, .50), 1.32
NOOK = dict(wall=(.34, .40), eave=(.24, .30), ceil=(.34, .45), foot=(.12, .35))       # how much light is gone right in a corner, and over which length (m) it comes back: wall to wall, wall to ceiling, ceiling to wall, wall to floor
OWN = (.21, 1.4)                                                                     # and how much darker the wall right round a window reads, over which length: the eye is on the window there
RUG = .75                                                                            # how much of that fall-off a carpet floor shows, too
EDGE = (.24, .042)                                                                   # the thin soft shade of a casing, a sill or a skirting on the wall beside it, on the side away from the light
ZONES = [("living",), ("movement", "dining", "kitchen"), ("hall",), ("bathroom",), ("office",), ("bedroom",)]
def emitters():
    """per zone: points on its windows (and, weaker, on the openings to brighter rooms), their normals into the room and what they send"""
    f = globals().get("EMIT"); inn = lambda r, x, z: r["x0"] < x < r["x1"] and r["z0"] < z < r["z1"]
    if f: return f
    E = [[] for _ in ZONES]
    for w in PLAN["walls"]:
        a, b = np.array(w["a"], float), np.array(w["b"], float); u = (b - a) / np.linalg.norm(b - a)
        for o in w["open"]:
            if o["kind"] == "door": continue
            mid = a + u * (o["s"] + o["e"]) / 2
            for sg in (1, -1):
                n = np.array((-u[1], u[0])) * sg; q = mid + n * .4; z = next((i for i, ids in enumerate(ZONES) if any(inn(PLAN["rooms"][k], *q) for k in ids)), None)
                if z is None: continue
                S, Y = np.meshgrid(np.linspace(o["s"], o["e"], 13)[1::2], np.linspace(o["y0"], o["y1"], 9)[1::2], indexing="ij"); p = np.stack([a[0] + u[0] * S, Y, a[1] + u[1] * S], -1).reshape(-1, 3); E[z].append((p, np.array((n[0], 0, n[1])), (o["e"] - o["s"]) * (o["y1"] - o["y0"]) / len(p) * (1. if o["kind"] == "window" else .30), o["kind"] == "window"))
    globals()["EMIT"] = E; return E
def form(p, n):
    """p on a face with normal n (one each): share of the light of the brightest paint that it gets"""
    n = np.broadcast_to(n, p.shape); ids, w = rooms_at(p + n * .1); zone = np.array([next(i for i, z in enumerate(ZONES) if k in z) for k in ids])[w.argmax(1)]; out = np.ones(len(p)); flow = np.zeros_like(p)
    for z, E in enumerate(emitters()):
        m = np.nonzero(zone == z)[0]
        if not len(m) or not E: continue
        e = np.zeros(len(m)); v = np.zeros((len(m), 3)); q, nn = p[m] + n[m] * .02, n[m]
        for P_, wn, A_, _ in E:
            for s_ in P_: d = s_ - q; r2 = (d * d).sum(1) + .12; d /= np.sqrt(r2)[:, None]; g = A_ * np.maximum(-(d @ wn), 0) / r2; v += d * g[:, None]; e += g * np.clip((d * nn).sum(1) * .92 + .08, 0, None) / np.pi
        top = globals().setdefault("FORM_REF", {}); up = nn[:, 1] < -.6
        if z not in top: g = e[~up & (np.abs(nn[:, 1]) < .3)]; top[z] = float(np.quantile(g, .80)) if len(g) else float(np.quantile(e, .8)); top[z, 1] = float(np.quantile(e[up], .93)) if up.any() else top[z]      # the first call is the shell, with all its walls
        t = e / top[z]; t = np.minimum(1.85 * t / (t + .85), 1.12); t = np.where(up, np.minimum(e / top[z, 1], 1) ** .75, t); lo = np.where(up, LOW[1], LOW[0]); f = lo + (1 - lo) * t
        R = [PLAN["rooms"][k] for k in ZONES[z]]; x0, x1, z0, z1 = min(r["x0"] for r in R), max(r["x1"] for r in R), min(r["z0"] for r in R), max(r["z1"] for r in R); y0, y1 = R[0]["y"], R[0]["ceil"]
        near = lambda d, k: 1 - NOOK[k][0] * np.exp(-(np.maximum(d, 0) / NOOK[k][1]) ** 1.25); flat_ = np.abs(nn[:, 1]) > .6; onx, onz = np.abs(nn[:, 0]) > .7, np.abs(nn[:, 2]) > .7
        for d, own in ((q[:, 0] - x0, onx), (x1 - q[:, 0], onx), (q[:, 2] - z0, onz), (z1 - q[:, 2], onz)): f *= np.where(own, 1, np.where(flat_, near(d, "ceil"), near(d, "wall")))
        for P_, wn, _, win in E:      # the wall this window sits in
            lo_, hi_ = P_.min(0) - .16, P_.max(0) + .16; own = (np.abs((q - P_[0]) @ wn) < .3) & (nn @ wn > .8) & win; d = np.linalg.norm(np.maximum(np.maximum(lo_ - q, q - hi_), 0) * (1 - np.abs(wn)), axis=1); f *= np.where(own, 1 - OWN[0] * np.exp(-(d / OWN[1]) ** 1.5), 1)
        f *= np.where(flat_, 1, near(y1 - q[:, 1], "eave") * near(q[:, 1] - y0, "foot")); out[m] = f; flow[m] = v / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]
    return out, flow
def rug_shade(p):
    """a carpet floor lies a good deal darker along the walls and in the corners the windows do not reach"""
    k = np.ones(len(p)); q = p.copy(); f, _ = form(p, np.array((0., 1., 0.)))
    for ids in ZONES:
        R = [PLAN["rooms"][i] for i in ids]; m = (p[:, 0] > R[0]["x0"] - .1) & (p[:, 0] < R[0]["x1"] + .1) & (p[:, 2] > R[0]["z0"] - .1) & (p[:, 2] < R[0]["z1"] + .1)
        if m.sum() > 50: k[m] = np.clip(f[m] / np.quantile(f[m], .75), 0, 1.05)
    return 1 - RUG * (1 - k)
def beside_trim(p, n, flow, T):
    """the soft shade a casing throws on the wall: only on the side away from the light, never a line all round"""
    n = np.broadcast_to(n, p.shape); k = np.ones(len(p))
    if T is None: return k
    ok = np.nonzero((np.abs(n[:, 1]) < .3) & np.isfinite(T[0].query(p, k=1, distance_upper_bound=.16)[0]))[0]
    if not len(ok): return k
    a = np.array([(lambda h: (0, 0, 9) if h is None else tuple(np.array(h) - q))(T[1](q.tolist())[0]) for q in p[ok]]) * -1; n = n[ok]; through = np.abs((a * n).sum(1) + .03) > .07; a -= n * (a * n).sum(1)[:, None]      # the exact way from the casing to here, along the wall
    l = flow[ok] - n * (flow[ok] * n).sum(1)[:, None]; own = np.clip(1.5 * np.linalg.norm(l, axis=1) - .3, 0, 1)[:, None]; l = l * own + np.array((.15, .9, 0)) * (1 - own); l -= n * (l * n).sum(1)[:, None]
    r = np.linalg.norm(a, axis=1); s_ = -(a * l).sum(1) / np.maximum(r * np.linalg.norm(l, axis=1), 1e-6); k[ok] = 1 - EDGE[0] * smoothstep(-.2, .7, s_) * np.exp(-(r / EDGE[1]) ** 1.5 * .5) * ~through; return k
def slow_light(P, N, X, open_):
    """the light of the wider surroundings on the same face (a wall, a ceiling), so that corners can be told from the general brightness. Works across charts, so it leaves no seams. open_: how much a texel counts; what lies behind or under furniture does not, nor do window frames, or the wall beside them would seem too bright or too dark."""
    ax = np.argmax(np.abs(N), 1); side = ax * 2 + (np.take_along_axis(N, ax[:, None], 1)[:, 0] > 0); cell = .20; ok = open_ > .05; key = np.c_[np.floor(P / cell).astype(np.int64), side]; ids, w = rooms_at(P + N * .1); zone = np.array([0 if i in ("movement", "dining", "kitchen") else 1 + ids.index(i) for i in ids])[w.argmax(1)]; key = np.c_[key, zone]
    _, inv = np.unique(key[ok], axis=0, return_inverse=True); inv = inv.ravel(); n = inv.max() + 1; c = np.bincount(inv, open_[ok], n); far = np.c_[P, side * 9., zone * 90.]; q = np.stack([np.bincount(inv, far[ok][:, i] * open_[ok], n) for i in range(5)], 1) / c[:, None]; v = np.bincount(inv, np.log(np.maximum((X @ LUM)[ok], 1e-6)) * open_[ok], n) / c; w = np.sqrt(c / c.mean()); T = cKDTree(q)
    def blur(at, val, wt, sig, k):
        out = np.zeros(len(at))
        for a in range(0, len(at), 100000): d, i = T.query(at[a:a + 100000], k=min(k, n)); g = np.exp(-(d / sig) ** 2 / 2) * wt[i] + 1e-12 * (d < 1e3); out[a:a + 100000] = (g * val[i]).sum(1) / g.sum(1)
        return out
    return np.exp(blur(far, blur(q, v, w, .90, 400), np.ones(n), .24, 40))
def enc(x, R): return np.clip(np.floor(np.sqrt(np.clip(x / R, 0, 1)) * 255 + RNG.random(x.shape)), 0, 255).astype(np.uint8)
def deep(pic, R):
    """12 bits of brightness and two colour ratios in one lossless picture: no steps on a white wall. Below it lie the low four bits, three rows to one."""
    y = np.maximum(pic @ LUM, 1e-9); q = np.round(np.sqrt(np.clip(y / R, 0, 1)) * 4095).astype(int); c = np.clip(np.round(128 + 84 * np.log(np.maximum(pic[..., (0, 2)], 1e-9) / y[..., None])), 0, 255).astype(np.uint8); H, W = y.shape; h = -(-H // 3); lo = np.zeros((h * 3, W), np.uint8); lo[:H] = q & 15
    return np.concatenate([np.stack([c[..., 0], (q >> 4).astype(np.uint8), c[..., 1]], -1), np.stack([lo[:h], lo[h:2 * h], lo[2 * h:]], -1)])
def panos(s, bg, sun, tiles, sign):
    """what the middle of each room sees all round, sun patches and all"""
    W, H, spp = Q["pano"]; f = WORK / QUALITY / "pano.npz"
    if f.exists() and (str(np.load(f)["sign"]) == sign or "--reuse" in ARG): return dict(np.load(f))
    c = bpy.data.cameras.new("eye"); co = bpy.data.objects.new("eye", c); bpy.context.collection.objects.link(co); s.camera = co; c.type = "PANO"; c.panorama_type = "EQUIRECTANGULAR"; co.rotation_euler = (math.pi / 2, 0, 0); s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100; s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_depth = "32"; s.cycles.use_denoising = True
    def shot(name): s.render.filepath = str(WORK / (name + ".exr")); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(s.render.filepath, check_existing=False); a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(H, W, 4)[..., :3]
    # which way does each pixel look? let the renderer say
    nt = s.world.node_tree; old = bg.inputs[0].links[0].from_socket if bg.inputs[0].links else None; tc = nt.nodes.new("ShaderNodeTexCoord"); ma = nt.nodes.new("ShaderNodeVectorMath"); ma.operation = "MULTIPLY_ADD"; ma.inputs[1].default_value = ma.inputs[2].default_value = (.5, .5, .5); nt.links.new(tc.outputs["Generated"], ma.inputs[0]); nt.links.new(ma.outputs[0], bg.inputs[0]); hid = [o for o in bpy.context.scene.objects if o.type == "MESH"]; [setattr(o, "hide_render", True) for o in hid]
    sun.hide_render = True; bg.inputs[1].default_value = 1; s.cycles.samples = 4; s.cycles.use_denoising = False; d = shot("dirs") * 2 - 1; d = d / np.linalg.norm(d, axis=2)[..., None]; h = np.stack([d[..., 0], d[..., 2], -d[..., 1]], -1); [setattr(o, "hide_render", False) for o in hid]
    if old: nt.links.new(old, bg.inputs[0])
    u, v = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H); a, b = (u - .5) * 2 * np.pi, (v - .5) * np.pi; want = np.stack([np.cos(b) * np.cos(a), np.sin(b), np.cos(b) * np.sin(a)], -1); _, idx = cKDTree(h.reshape(-1, 3)).query(want.reshape(-1, 3)); sun.hide_render = False; s.cycles.samples = spp
    if tiles: tiles.hide_render = True      # here the real sun shines, on surfaces that already glow with everything else
    s.cycles.max_bounces = s.cycles.diffuse_bounces = 0; s.world.cycles.sampling_method = "NONE"; [setattr(o, "hide_render", True) for o in bpy.data.objects if o.name.startswith("portal")]
    s.cycles.use_denoising = True; s.cycles.use_denoising = True; r = {}
    for id, R in PLAN["rooms"].items(): p = ((R["x0"] + R["x1"]) / 2, R["y"] + 1.35, (R["z0"] + R["z1"]) / 2); co.location = B3(np.array(p)); r[id] = shot("pano").reshape(-1, 3)[idx].reshape(H, W, 3)
    log("panoramas done"); np.savez(f, sign=sign, **r); return r

def sheen(p, W=128, H=64, side=math.radians(7), tall=math.radians(15)):
    """the same view as a polished floor gives it back: soft, and drawn out upwards"""
    if p.shape[0] % H or p.shape[1] % W: p = p[(np.arange(2 * H) * p.shape[0]) // (2 * H)][:, (np.arange(2 * W) * p.shape[1]) // (2 * W)]      # the smaller pictures of a draft
    h, w = p.shape[0] // H, p.shape[1] // W; q = np.minimum(p, np.quantile(p, .997)).reshape(H, h, W, w, 3).mean((1, 3)); el = ((np.arange(H) + .5) / H - .5) * np.pi; az = (np.arange(W) + .5) / W * 2 * np.pi; out = np.zeros_like(q)
    k = np.exp(-((el[:, None] - el[None]) / tall) ** 2 / 2) * np.cos(el)[None]; q = np.einsum("ij,jwc->iwc", k / k.sum(1)[:, None], q); da = np.abs((az[:, None] - az[None] + np.pi) % (2 * np.pi) - np.pi)
    for i in range(H): k = np.exp(-(da * max(np.cos(el[i]), .08) / side) ** 2 / 2); out[i] = (k / k.sum(1)[:, None]) @ q[i]
    return out
def pictures(part, atlas, X, valid, rounds, noise=0):
    C, AW, AH = atlas[part]; T = Tl = None; pic = np.zeros((AH, AW, 3)); full = np.zeros((AH, AW), bool)
    for c in C:
        A, B = np.zeros((2, c.h, c.w, 3)); A[c.ok], B[c.ok] = X[0, c.s], X[1, c.s]; good = c.ok.copy(); good[c.ok] = valid[c.s]
        if not good.any():      # wholly buried (the back of a board): the light of the nearest spot that faces about the same way, never black
            if T is None: q = [(c_.pos[c_.ok][v] + c_.N * .3, X[:, c_.s][:, v].mean(0)) for c_ in C for v in [valid[c_.s]] if v.any()]; T = cKDTree(np.concatenate([a for a, _ in q])); Tl = np.concatenate([b for _, b in q])
            good = c.ok; k = T.query(c.pos[c.ok] + c.N * .3, k=6)[1]; A[c.ok] = B[c.ok] = Tl[k].mean(1)
        q = np.pad(fill(smooth_chart(A, B, good, c.pos, rounds, noise), good), ((1, 1), (1, 1), (0, 0)), mode="edge"); w = slice(c.y - 1, c.y + c.h + 1), slice(c.x - 1, c.x + c.w + 1); pic[w] = q; full[w] = True
    return pic, full
def gather(s, L, atlas, P, N, S, valid, q, folder, sign):
    nv = sum(o.n for o in L); end = min(o.s.start for o in L); X = np.zeros((2, end + nv, 3), np.float32)      # samples: texels, vertices, then the air
    for tag, i in (("tex", np.nonzero(valid[:end])[0]), ("vert", end + np.nonzero(valid[end:end + nv])[0])): X[:, i] = bake(s, P[i], N[i], S[i], q[tag], folder, tag, sign)      # buried ones cost nothing
    return X
def rays(L, P, N, sd, folder, sign):
    f = WORK / folder / "rays.npz"; f.parent.mkdir(exist_ok=True)
    if f.exists(): z = np.load(f); ok = str(z["sign"]) == sign or "--reuse" in ARG and len(z["valid"]) == len(P)
    else: ok = False
    if not ok: v, u = probe_rays(L, P, N, sd); np.savez(f, sign=sign, valid=v, sunny=u); log("rays done;", int((~v).sum()), "of", len(P), "samples are buried"); return v, u
    return z["valid"], z["sunny"]

def main():
    cap = capture(); L = load(cap); turn_sheets(L); h = hashlib.sha1(); [h.update(np.round(o.p, 4).tobytes() + np.round(o.alb, 3).tobytes() + np.round(o.nor, 3).tobytes()) for o in L]; h.update(json.dumps(cap and [cap["sky"][::97], cap["sun"]]).encode()); h.update(json.dumps([FIRST, SIDE, TEXEL, "charts 3"]).encode()); sign = h.hexdigest()
    if "--fresh" in ARG: sign += str(T0)
    nv = sum(o.n for o in L); atlas = unwrap(L, FIRST["texel"]); P, N, S, _ = samples(L, atlas, False); end = len(P) - nv; log("first pass:", end, "texels,", nv, "vertices"); s, bg, sun, tiles, sd = build_scene(L, cap); sun.hide_render = True
    valid, sunny = rays(L, P, N, sd, "first", sign); valid = hidden(L, atlas, valid); X = gather(s, L, atlas, P, N, S, valid, FIRST, "first", sign); vv, vs = valid[end:], sunny[end:]
    for o in L: o.found = smooth_mesh(o, X[0, o.s], X[1, o.s], valid[o.s].astype(float))
    for part in atlas: atlas[part][0][0].picture = pictures(part, atlas, X, valid, 5)[0]
    glow(atlas); sign += json.dumps(Q); atlas = unwrap(L, Q["texel"]) if Q["texel"] != FIRST["texel"] else atlas; P, N, S, grid = samples(L, atlas, True); end = min(o.s.start for o in L); first = end + nv; log("second pass:", end, "texels,", nv, "vertices,", len(P) - first, "in the air")
    i = np.r_[0:end, first:len(P)]; v, u = rays(L, P[i], N[i], sd, QUALITY, sign); valid = np.r_[v[:end], vv, v[end:]]; sunny = np.r_[u[:end], vs, u[end:]]; valid = hidden(L, atlas, valid); X = gather(s, L, atlas, P, N, S, valid, Q, QUALITY, sign) if Q["tex"] else X; G = bake(s, P[first:], N[first:], S[first:], Q["air"], QUALITY, "air", sign); pan = panos(s, bg, sun, tiles, sign)
    s.world.light_settings.distance = .75; i = np.nonzero(valid[:end])[0]; AO = np.ones(end, np.float32); AO[i] = bake(s, P[i], N[i], S[i], 64, QUALITY, "near", sign, dict(type="AO")).mean((0, 2)) if Q["tex"] else 1      # how open the nearest .75 m are: corners, and the walls behind things
    i = np.nonzero(valid[:first])[0]; COV = np.zeros(first, np.float32); COV[i] = cover(s, L, P[i], N[i], S[i], 64, QUALITY, sign)
    state = dict(AO=AO, COV=COV, L=L, atlas=atlas, X=X, G=G, valid=valid, sunny=sunny, pan=pan, grid=grid, first=first, lifted=True); pickle.dump(state, open(WORK / (QUALITY + ".state"), "wb"), 4); write(**state)

def seams(M, C, pic, cut, pad):
    """the thin sides of boards and casings: never much darker than the wall they lie on, or a window gets drawn round with a pencil"""
    W = [c for c in C if c.o.paint and "trim" not in c.o.key and c.ok.sum() > 60]; T = [c for c in C if "trim" in c.o.key]
    if not W or not T: return
    q = [(c.pos[c.ok][::3], cut(c, pic)[1:-1, 1:-1][c.ok][::3]) for c in W]; tree = cKDTree(np.concatenate([a for a, _ in q])); wall = np.concatenate([b for _, b in q]) @ LUM
    def lift(p, x, least=SEAM):
        d, i = tree.query(p, k=24, distance_upper_bound=.16); ok = np.isfinite(d); m = np.where(ok, wall[np.minimum(i, len(wall) - 1)], 0).sum(1) / np.maximum(ok.sum(1), 1); l = np.maximum(x @ LUM, 1e-6); return x * (np.maximum(l, least * m) / l)[:, None]
    for c in T: a = cut(c, pic); a[:] = lift(pad(c.pos).reshape(-1, 3), a.reshape(-1, 3)).reshape(a.shape)
    for o in M:
        if "trim" not in o.key: continue
        # bevels, laps and steps thinner than a pixel: a darker one shows as a dashed line of dots wherever it happens to hit a sample. They take the full light of the wall beside them
        P = o.p[o.t]; w = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / np.maximum(np.max([np.linalg.norm(P[:, i] - P[:, (i + 1) % 3], axis=1) for i in range(3)], axis=0), 1e-9); thin = np.ones(o.n, bool); thin[o.t[w > .0055].ravel()] = False
        o.light = np.where(thin[:, None], lift(o.p, o.light, 1.), lift(o.p, o.light))

def hidden(L, atlas, valid, lifted=True):
    """floor right under a mat, a rug or a hem is black, and with texels of three centimetres that black ran out round it like a drawn line: it takes the light of the open floor beside it. lifted=False: a state
    from before lift(), what was measured inside the floor is dropped. In both cases what lies deeper under a floor than lift() reaches (the back of the carpeted steps) is dropped: it lay in open desert light
    that ran round the edge onto the top"""
    valid = valid.copy(); lost = [0, 0]; under = lambda p, n: (lambda u, y: u if not lifted else u & (p[:, 1] < y - .045))(*sunk(p, n))
    def built_in(q):   # the back of the carpeted steps inside the wall
        u = np.zeros(len(q), bool)
        for t in PLAN.get("steps", ()): u |= (q[:, 0] > t["x0"] - .1) & (q[:, 0] < t["x0"] + .082) & (q[:, 1] < t["y"] + .005) & (q[:, 2] > t["z0"] - .1) & (q[:, 2] < t["z1"] + .1)
        return u
    for o in L: q = beside(o)[0]; u = under(q, o.nor) | (built_in(q) if o.part == "shell" and o.mat == "carpet" else False); lost[0] += int((u & valid[o.s]).sum()); valid[o.s] &= ~u
    lay = bvh([o for o in L if not o.ghost and o.part != "shell" and o.mode != "MASK"]).ray_cast
    for part, (C, _, _) in atlas.items():
        for c in C:
            q = c.pos[c.ok]; u = under(q, np.tile(c.N, (len(q), 1))) | (built_in(q) if part == "shell" and c.o.mat == "carpet" and np.ptp(c.pos[c.ok][:, 0]) < 3 else False)
            if part == "shell" and c.o.mat in ("plank", "carpet") and c.N[1] > .9: u |= np.array([lay(v, (0, 1, 0), .05)[0] is not None for v in (q + (0, .001, 0)).tolist()], bool)
            lost[1] += int((u & valid[c.s]).sum()); valid[c.s] &= ~u
    log("hidden after all:", lost, "vertices and texels"); return valid

def write(L, atlas, X, G, valid, sunny, pan, grid, first, AO, COV=None, lifted=False):
    from PIL import Image
    valid = hidden(L, atlas, valid, lifted)
    if COV is None: log("this state is from before cover(): nothing under furniture gets darker. Run the whole bake"); COV = np.zeros(first, np.float32)
    meet_rooms(G, grid, valid[first:], first); end = len(AO); idx = dict(v=3, quality=QUALITY, parts={}, rooms={}, panos={}); total = 0
    for part in PARTS:
        M = [o for o in L if o.part == part]
        if not M: continue
        at = atlas.get(part); R = 0; info = idx["parts"][part] = dict(meshes={}); pic = None
        tr = [q[~outside(q)] for c in at[0] if c.o.mat == "trim" for q in (c.pos[c.ok] + c.N * .02,)] if at and part == "shell" else []; T = (cKDTree(np.concatenate(tr)), bvh([o for o in M if o.mat == "trim"]).find_nearest) if tr else None
        def shape_of(o, p, n):   # see form(): only white paint of the building; casings, skirting and sills a step lighter than the wall they are on
            if not o.paint: return None
            q = p.reshape(-1, 3); f, flow = form(q, np.broadcast_to(n, p.shape).reshape(-1, 3)); return (np.minimum(f * TRIM, np.maximum(f, 1.04)), np.ones(len(q))) if o.mat == "trim" else (f, beside_trim(q, np.broadcast_to(n, p.shape).reshape(-1, 3), flow, T))
        if at and part == "shell": form(*(np.concatenate(a_) for a_ in zip(*[(c.pos[c.ok][::3], np.tile(c.N, (len(c.pos[c.ok][::3]), 1))) for c in at[0] if c.o.paint and not outside(c.pos[c.ok][:1] + c.N * .1)[0]])))      # sets the measure: the brightest walls
        for o in M: a = X[:, o.s]; o.light = grade(smooth_mesh(o, a[0], a[1], valid[o.s].astype(float)), o.p + o.nor * .1, o.white, floor=part == "shell" and o.mat == "carpet", cov=None if o.hairy or o.mode == "MASK" else smooth_mesh(o, *(np.repeat(COV[o.s][:, None], 3, 1),) * 2, valid[o.s].astype(float))[:, 0], shape_=shape_of(o, o.p, o.nor)); o.light = trimmed(o, o.light, o.p + o.nor * .1, o.nor)
        if at:
            C, AW, AH = at; raw, full = pictures(part, atlas, X, valid, 5 if QUALITY == "final" else 6); pic = raw.copy(); near = pictures(part, atlas, np.broadcast_to(AO[None, :, None], (2, len(AO), 3)), valid, 4, .08)[0]; veil = pictures(part, atlas, np.broadcast_to(COV[None, :end, None], (2, end, 3)), valid, 4, .05)[0]; cut = lambda c, a: a[c.y - 1:c.y + c.h + 1, c.x - 1:c.x + c.w + 1]; pad = lambda a: np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
            D = [c for c in C if c.o.paint]; base = {}
            if D: sz = np.cumsum([0] + [(c.h + 2) * (c.w + 2) for c in D]); b = slow_light(np.concatenate([pad(c.pos).reshape(-1, 3) for c in D]), np.repeat([c.N for c in D], np.diff(sz), 0), np.concatenate([cut(c, raw).reshape(-1, 3) for c in D]), np.concatenate([np.pad(c.ok, 1).ravel() * (c.o.mat != "trim") * (1 - smoothstep(.10, .40, cut(c, veil)[..., 0].ravel())) for c in D])); p_ = np.concatenate([pad(c.pos).reshape(-1, 3) + c.N * .1 for c in D]); i_, w_ = rooms_at(p_); w_ = np.where(outside(p_) | (np.repeat([c.o.mat == "trim" for c in D], np.diff(sz))), -1, w_.argmax(1)); y_ = tune(p_)[0]; [PAINTED.setdefault(id_, float(np.median((b / y_)[w_ == k]))) for k, id_ in enumerate(i_) if part == "shell" and (w_ == k).sum() > 200]; base = {c.id: b[sz[i]:sz[i + 1]].reshape(c.h + 2, c.w + 2) for i, c in enumerate(D)}
            for c in C: cut(c, pic)[:] = trimmed(c.o, grade(cut(c, raw), pad(c.pos) + c.N * .1, c.o.white[c.o.t[c.tris]].mean(), base.get(c.id), cut(c, near)[..., 0], (c.N[1] > .9 and not c.o.paint and float(np.median(c.pos[..., 1])) < .3 or part == "shell" and c.o.mat == "carpet") and (c.o.mat if c.o.mat == "plank" else True), cut(c, veil)[..., 0], P_BEAMS if c.o.mat == "ceiling" else None, shape_of(c.o, pad(c.pos), c.N)), pad(c.pos) + c.N * .1, c.N)
            seams(M, C, pic, cut, pad)
        vals = np.concatenate([o.light.max(1) for o in M] + ([pic[full].max(1)] if pic is not None else [])); R = float(np.clip(np.quantile(vals, .9985) * 1.1, .05, 1.7)); info["R"] = round(R, 4)
        if pic is not None: Image.fromarray(deep(pic, R)).save(OUT / f"{part}.webp", lossless=True, quality=100, method=6, exact=True); info["tex"] = [AW, AH]; total += (OUT / f"{part}.webp").stat().st_size
        elif (OUT / f"{part}.webp").exists(): (OUT / f"{part}.webp").unlink()
        blob = bytearray()
        def put(a): o_ = len(blob); blob.extend(np.ascontiguousarray(a).tobytes()); blob.extend(b"\0" * (-len(blob) % 4)); return o_
        for o in M:
            e = dict(n=o.n, t=int(o.t.size), c=round(o.sum, 3), l=put(enc(o.light, R).T), m=[round(float(v), 4) for v in o.M.T.ravel()])   # colour planes one after the other: they pack better
            lit = [sunny[o.s].any()] + [sunny[c.s].any() for c in (at[0] if at else []) if c.o is o]; e["sun"] = int(any(lit)); lm = o.chart >= 0
            if lm.any():
                # corners of charts get their own vertex when another chart (or none) already uses it
                k = o.t.ravel(); ch = np.repeat(o.chart, 3); pair = np.stack([k, ch], 1); U, inv = np.unique(pair, axis=0, return_inverse=True); inv = inv.ravel(); firstv = np.unique(U[:, 0], return_index=True)[1]; isf = np.zeros(len(U), bool); isf[firstv] = True; new = np.where(isf, U[:, 0], 0); new[~isf] = o.n + np.arange((~isf).sum()); src = U[~isf, 0]; ni = new[inv]; pt = np.nonzero(ni != k)[0]; uv = np.full((o.n + len(src), 2), 65535, np.uint16); cs = np.nonzero(U[:, 1] >= 0)[0]
                for cid in np.unique(U[cs, 1]):
                    c = at[0][cid]; r = np.nonzero(U[:, 1] == cid)[0]; p = o.p[U[r, 0]]; x = c.x + .5 + (p @ c.U - c.lo[0]) / c.step[0]; y = c.y + .5 + (p @ c.W - c.lo[1]) / c.step[1]; uv[new[r]] = np.stack([np.clip(np.round(x / AW * 65535), 0, 65500), np.clip(np.round(y / AH * 65535), 0, 65500)], 1)
                e["lm"] = [len(src), put(src.astype(np.uint32)), len(pt), put(pt.astype(np.uint32)), put(ni[pt].astype(np.uint32)), put(uv)]
            info["meshes"][o.key] = e
        z = zlib.compress(bytes(blob), 9); pack(part, z); info["bytes"] = len(blob); total += len(z); log(part, "range", info["R"], "vertex data", round(len(z) / 1e3), "kB", "picture", round((OUT / f"{part}.webp").stat().st_size / 1e3) if pic is not None else 0, "kB")
    blob = bytearray(); ok = valid[first:]
    for id, (ax, sl) in grid.items():
        sl = slice(sl.start - first, sl.stop - first); n = [len(a) for a in ax]; g = G[:, sl].mean(0); g = grade(g, np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3).repeat(6, 0)).reshape(*n, 6, 3); o_ = ok[sl].reshape(*n, 6).mean(-1) > .7
        for _ in range(8):   # points inside furniture take their neighbours' light
            if o_.all() or not o_.any(): break
            p = np.pad(g * o_[..., None, None], ((1, 1),) * 3 + ((0, 0),) * 2); m = np.pad(o_.astype(float), 1); s_ = sum(np.roll(p, d, a) for a in range(3) for d in (-1, 1))[1:-1, 1:-1, 1:-1]; c = sum(np.roll(m, d, a) for a in range(3) for d in (-1, 1))[1:-1, 1:-1, 1:-1]; new = ~o_ & (c > 0); g[new] = s_[new] / c[new][:, None, None]; o_ = o_ | new
        R = float(np.quantile(g, .998) * 1.1); idx["rooms"][id] = dict(o=[round(float(a[0]), 3) for a in ax], s=[round(float(a[1] - a[0]), 4) for a in ax], n=n, R=round(R, 4), at=len(blob)); blob.extend(enc(g, R).tobytes())
    total += pack("grid", zlib.compress(bytes(blob), 9)); strip = []; gloss = []
    for id in PLAN["rooms"]: p = np.maximum(pan[id], 0); R_ = PLAN["rooms"][id]; p = grade(p, np.broadcast_to(np.array(((R_["x0"] + R_["x1"]) / 2, R_["y"] + 1.35, (R_["z0"] + R_["z1"]) / 2)), p.shape)); R = float(np.quantile(p, .999)); idx["panos"][id] = dict(R=round(R, 4), row=len(strip)); gloss.append((sheen(p), R)); strip.append(np.clip(np.round(np.cbrt(np.clip(p / R, 0, 1)) * 255), 0, 255).astype(np.uint8))
    a = np.concatenate(strip); Image.fromarray(a).save(OUT / "panos.webp", quality=92, method=6); idx["pano"] = [a.shape[1], strip[0].shape[0]]; g = np.concatenate([np.clip(np.round(np.cbrt(np.clip(p / R, 0, 1)) * 255), 0, 255).astype(np.uint8) for p, R in gloss]); Image.fromarray(g).save(OUT / "gloss.webp", quality=92, method=6); idx["gloss"] = [g.shape[1], gloss[0][0].shape[0]]; total += (OUT / "gloss.webp").stat().st_size; total += (OUT / "panos.webp").stat().st_size
    (OUT / "index.json").write_text(json.dumps(idx, separators=(",", ":"))); total += (OUT / "index.json").stat().st_size; log("light of the house written:", round(total / 1e6, 2), "MB,", QUALITY)
if "--write" in ARG: write(**pickle.load(open(WORK / (QUALITY + ".state"), "rb")))      # step 4 alone, with the light of the last run
else: main()
