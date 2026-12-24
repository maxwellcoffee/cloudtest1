"""Sculpting kit shared by the three quiet demons (abandon, grief, numb).
A coarse quad cage with one position set per shape key is subdivided (Catmull-Clark), displaced with noise at about a million quads, and
then baked down onto a light mesh taken from the same hierarchy, so shape keys, texture coordinates and detail always line up exactly.
Anatomy starts from MakeHuman's CC0 base mesh and CC0 morph targets. Needs numpy, scipy, pillow and gcc."""
import ctypes, gzip, io, json, os, struct, subprocess, time
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix, csr_matrix
from PIL import Image, ImageFilter
HERE = Path(__file__).resolve().parent; PLAY = Path(os.environ.get("DEMON_OUT", HERE.parent / "play" / "demons"))
CACHE = Path(os.environ.get("HUMAN_CACHE", HERE.parent / ".cache")); DATA = CACHE / "mpfb/data"; TMP = CACHE / "demons"; TMP.mkdir(exist_ok=True, parents=True)
T0 = time.time(); log = lambda *a: print("##", round(time.time() - T0, 1), *a, flush=True)
rng = np.random.default_rng(3)

# ---------------------------------------------------------------- fast bits in C
SRC = r"""
#include <math.h>
#include <stdlib.h>
#include <string.h>
static unsigned h3(int x,int y,int z,int s){unsigned h=x*374761393u+y*668265263u+z*2147483647u*3u+s*1274126177u;h=(h^(h>>13))*1274126177u;h^=h>>16;h*=2246822519u;return h^(h>>15);}
static float g(unsigned h,float x,float y,float z){h&=15;float u=h<8?x:y,v=h<4?y:(h==12||h==14?x:z);return((h&1)?-u:u)+((h&2)?-v:v);}
static float fd(float t){return t*t*t*(t*(t*6-15)+10);}
static float pn(float x,float y,float z,int s){int X=floorf(x),Y=floorf(y),Z=floorf(z);x-=X;y-=Y;z-=Z;float u=fd(x),v=fd(y),w=fd(z),r[2];
 for(int k=0;k<2;k++){float a=g(h3(X,Y,Z+k,s),x,y,z-k),b=g(h3(X+1,Y,Z+k,s),x-1,y,z-k),c=g(h3(X,Y+1,Z+k,s),x,y-1,z-k),d=g(h3(X+1,Y+1,Z+k,s),x-1,y-1,z-k);a+=u*(b-a);c+=u*(d-c);r[k]=a+v*(c-a);}
 return r[0]+w*(r[1]-r[0]);}
void fbm(const float*p,int n,int oct,float gain,int mode,int seed,float*o){for(int i=0;i<n;i++){float a=1,s=0,f=1,t=0;for(int k=0;k<oct;k++){float v=pn(p[3*i]*f+k*17.3f,p[3*i+1]*f+k*5.1f,p[3*i+2]*f,seed+k);if(mode==1)v=1-2*fabsf(v)*1.4f;else if(mode==2)v=2*fabsf(v)*1.4f-.5f;s+=a*v;t+=a;a*=gain;f*=2.03f;}o[i]=s/t;}}
void worley(const float*p,int n,int seed,float jit,float*f1,float*f2,float*id){for(int i=0;i<n;i++){int X=floorf(p[3*i]),Y=floorf(p[3*i+1]),Z=floorf(p[3*i+2]);float a=9,b=9,c=0;
 for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)for(int z=-1;z<2;z++){unsigned h=h3(X+x,Y+y,Z+z,seed);float q[3]={(h&1023)/1023.f,((h>>10)&1023)/1023.f,((h>>20)&1023)/1023.f};
  float dx=X+x+.5f+(q[0]-.5f)*jit-p[3*i],dy=Y+y+.5f+(q[1]-.5f)*jit-p[3*i+1],dz=Z+z+.5f+(q[2]-.5f)*jit-p[3*i+2],d=sqrtf(dx*dx+dy*dy+dz*dz);if(d<a){b=a;a=d;c=(h3(X+x,Y+y,Z+z,seed+7)&4095)/4095.f;}else if(d<b)b=d;}
 f1[i]=a;f2[i]=b;id[i]=c;}}
void raster(const float*uv,const int*t,int n,int N,int*id,float*bc){for(int i=0;i<n;i++){const float*a=uv+2*t[3*i],*b=uv+2*t[3*i+1],*c=uv+2*t[3*i+2];float d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]);if(fabsf(d)<1e-9f)continue;
 float x0=fminf(a[0],fminf(b[0],c[0])),x1=fmaxf(a[0],fmaxf(b[0],c[0])),y0=fminf(a[1],fminf(b[1],c[1])),y1=fmaxf(a[1],fmaxf(b[1],c[1]));
 for(int y=(int)fmaxf(0,ceilf(y0-.5f));y<=y1-.5f&&y<N;y++)for(int x=(int)fmaxf(0,ceilf(x0-.5f));x<=x1-.5f&&x<N;x++){float px=x+.5f,py=y+.5f,v=((px-a[0])*(c[1]-a[1])-(c[0]-a[0])*(py-a[1]))/d,w=((b[0]-a[0])*(py-a[1])-(px-a[0])*(b[1]-a[1]))/d;
  if(v>=-1e-3f&&w>=-1e-3f&&v+w<=1.001f){int k=y*N+x;id[k]=i;bc[2*k]=v;bc[2*k+1]=w;}}}}
/* small median-split BVH for ambient occlusion */
typedef struct{float lo[3],hi[3];int l,r,s,n;}Nd;static Nd*nd;static int nn;static int*ord;static float*cen;static const float*P;static const int*T;static int ax;
static int cmp(const void*a,const void*b){float d=cen[3**(int*)a+ax]-cen[3**(int*)b+ax];return d<0?-1:d>0;}
static int build(int s,int n){int k=nn++;Nd*q=nd+k;for(int a=0;a<3;a++){q->lo[a]=1e9;q->hi[a]=-1e9;}for(int i=s;i<s+n;i++)for(int j=0;j<3;j++)for(int a=0;a<3;a++){float v=P[3*T[3*ord[i]+j]+a];if(v<q->lo[a])q->lo[a]=v;if(v>q->hi[a])q->hi[a]=v;}
 q->s=s;q->n=n;q->l=-1;if(n<=4)return k;int b=0;for(int a=1;a<3;a++)if(q->hi[a]-q->lo[a]>q->hi[b]-q->lo[b])b=a;ax=b;qsort(ord+s,n,4,cmp);int m=n/2;int l=build(s,m),r=build(s+m,n-m);nd[k].l=l;nd[k].r=r;return k;}
static float hit(const float*o,const float*d,float tm){int st[64],sp=0;st[sp++]=0;float iv[3]={1/d[0],1/d[1],1/d[2]},best=tm;while(sp){Nd*q=nd+st[--sp];float t0=0,t1=best;for(int a=0;a<3;a++){float x=(q->lo[a]-o[a])*iv[a],y=(q->hi[a]-o[a])*iv[a];if(x>y){float z=x;x=y;y=z;}if(x>t0)t0=x;if(y<t1)t1=y;}if(t0>t1)continue;
 if(q->l>=0){st[sp++]=q->l;st[sp++]=q->r;continue;}for(int i=q->s;i<q->s+q->n;i++){const int*t=T+3*ord[i];const float*A=P+3*t[0],*B=P+3*t[1],*C=P+3*t[2];float e[3],f[3],h[3],s[3],z[3];for(int a=0;a<3;a++){e[a]=B[a]-A[a];f[a]=C[a]-A[a];s[a]=o[a]-A[a];}
  h[0]=d[1]*f[2]-d[2]*f[1];h[1]=d[2]*f[0]-d[0]*f[2];h[2]=d[0]*f[1]-d[1]*f[0];float det=e[0]*h[0]+e[1]*h[1]+e[2]*h[2];if(fabsf(det)<1e-14f)continue;det=1/det;float u=det*(s[0]*h[0]+s[1]*h[1]+s[2]*h[2]);if(u<0||u>1)continue;
  z[0]=s[1]*e[2]-s[2]*e[1];z[1]=s[2]*e[0]-s[0]*e[2];z[2]=s[0]*e[1]-s[1]*e[0];float v=det*(d[0]*z[0]+d[1]*z[1]+d[2]*z[2]);if(v<0||u+v>1)continue;float w=det*(f[0]*z[0]+f[1]*z[1]+f[2]*z[2]);if(w>1e-5f&&w<best)best=w;}}return best;}
void ao(const float*p,const int*t,int nt,const float*q,const float*N,int nq,int rays,float dist,float eps,float*o){P=p;T=t;nd=malloc(sizeof(Nd)*(2*nt+2));nn=0;ord=malloc(4*nt);cen=malloc(12*nt);for(int i=0;i<nt;i++){ord[i]=i;for(int a=0;a<3;a++)cen[3*i+a]=(p[3*t[3*i]+a]+p[3*t[3*i+1]+a]+p[3*t[3*i+2]+a])/3;}build(0,nt);
 for(int i=0;i<nq;i++){const float*n=N+3*i;float a[3]={0,0,0},b[3];if(fabsf(n[0])<.7f)a[0]=1;else a[1]=1;float k=a[0]*n[0]+a[1]*n[1];for(int j=0;j<3;j++)a[j]-=k*n[j];k=1/sqrtf(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]);for(int j=0;j<3;j++)a[j]*=k;b[0]=n[1]*a[2]-n[2]*a[1];b[1]=n[2]*a[0]-n[0]*a[2];b[2]=n[0]*a[1]-n[1]*a[0];
  float s=0,O[3];for(int j=0;j<3;j++)O[j]=q[3*i+j]+n[j]*eps;float rot=(h3(i,3,5,1)&1023)/1023.f*6.2832f;for(int r=0;r<rays;r++){float u=(r+.5f)/rays,ph=rot+r*2.39996f,sr=sqrtf(u),cz=sqrtf(1-u),cx=sr*cosf(ph),cy=sr*sinf(ph),d[3];for(int j=0;j<3;j++)d[j]=a[j]*cx+b[j]*cy+n[j]*cz;float h=hit(O,d,dist);s+=h/dist;}o[i]=s/rays;}
 free(nd);free(ord);free(cen);}
"""
so = TMP / f"still{abs(hash(SRC)) if 0 else __import__('zlib').crc32(SRC.encode())}.so"
if not so.exists():
    c = so.with_suffix(".c"); c.write_text(SRC); subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", str(so), str(c), "-lm"], check=True)
_C = ctypes.CDLL(str(so)); fp = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float)); ip = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_int)); f32 = lambda a: np.ascontiguousarray(a, np.float32); cf = ctypes.c_float
def fbm(p, scale=1., octaves=4, gain=.5, mode=0, seed=0):
    """Noise at points, about -1..1. mode 1 ridged, 2 billowy. scale may be a 3-vector (stretching)."""
    p = f32(np.asarray(p) * scale); o = np.empty(len(p), np.float32); _C.fbm(fp(p), len(p), octaves, cf(gain), mode, seed, fp(o)); return o.astype(float)
def worley(p, scale=1., seed=0, jitter=1.):
    p = f32(np.asarray(p) * scale); a, b, c = (np.empty(len(p), np.float32) for _ in range(3)); _C.worley(fp(p), len(p), seed, cf(jitter), fp(a), fp(b), fp(c)); return a.astype(float), b.astype(float), c.astype(float)
def occlusion(P, T, Q, N, rays=48, dist=.2, eps=.0015):
    P, Q, N = map(f32, (P, Q, N)); T = np.ascontiguousarray(T, np.int32); o = np.empty(len(Q), np.float32); _C.ao(fp(P), ip(T), len(T), fp(Q), fp(N), len(Q), rays, cf(dist), cf(eps), fp(o)); return o.astype(float)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, t: a + (b - a) * (t if np.ndim(t) < np.ndim(a) or np.ndim(t) == 0 else t); unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
tri = lambda F: np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
def normals(P, T):
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; n = np.cross(b - a, c - a); return unit(np.stack([np.bincount(T.ravel("F"), np.tile(n[:, k], 3), len(P)) for k in range(3)], 1))

# ---------------------------------------------------------------- anatomy
_z = TMP / "base.npz"
if not _z.exists():
    V, VT, F, FT, G, g = [], [], [], [], [], ""
    for l in open(DATA / "3dobjs/base.obj"):
        s = l.split()
        if not s: continue
        if s[0] == "v": V.append([float(x) for x in s[1:4]])
        elif s[0] == "vt": VT.append([float(x) for x in s[1:3]])
        elif s[0] == "g": g = s[1]
        elif s[0] == "f": a = [x.split("/") for x in s[1:]]; F.append([int(x[0]) - 1 for x in a]); FT.append([int(x[1]) - 1 for x in a]); G.append(g)
    np.savez(_z, V=V, VT=VT, F=F, FT=FT, G=G)
_b = np.load(_z); BV, BT, BF, BFT, BG = [_b[k] for k in ("V", "VT", "F", "FT", "G")]
_tc = {}
def target(name):
    """Morph target as an (n,3) offset. Bare names are expression units; 'l+r x' style names use '*' for both sides."""
    if "*" in name: a, b = ("left", "right") if "units" in name or "/" not in name else ("l", "r"); return target(name.replace("*", a)) + target(name.replace("*", b))
    if name not in _tc:
        p = DATA / "targets" / (name if "/" in name else "expression/units/caucasian/" + name); d = np.zeros_like(BV)
        a = np.array([l.split() for l in gzip.open(str(p) + ".target.gz", "rt") if l[0] not in "#\n"], float).reshape(-1, 4); d[a[:, 0].astype(int)] = a[:, 1:]; _tc[name] = d
    return _tc[name]
def blend(d): return sum((w * target(k) for k, w in d.items()), np.zeros_like(BV))
_i = coo_matrix((np.ones(len(BFT) * 3), (np.repeat(BFT[:, 0], 3), BFT[:, 1:].ravel())), (len(BT),) * 2)
from scipy.sparse.csgraph import connected_components
_isl = connected_components(_i, False)[1][BFT[:, 0]]
BC = BV[BF].mean(1); _at = lambda x, y, z: np.where((BG == "body") & (_isl == _isl[np.argmin(((BC - (x, y, z)) ** 2).sum(1) + 9 * (BG != "body"))]) & (BC[:, 1] > 5.9))[0]
FACE, MOUTH, EYER, EYEL = _at(0, 7.9, 1.5), _at(0, 6.6, .6), *(np.where((BG == 'body') & (_isl == k))[0] for k in sorted(np.where((np.bincount(_isl[BG == 'body']) == 293))[0], key=lambda k: BC[_isl == k, 0].mean()))
part = lambda g: np.where(BG == g)[0]

class Cage:
    """Quads with per-corner uv, any number of position sets, and any per-vertex scalars."""
    def __init__(s, F, UV, keys, w=None): s.F, s.UV, s.K, s.w = np.asarray(F), np.asarray(UV, float), {k: np.asarray(v, float) for k, v in keys.items()}, w or {}
    @staticmethod
    def of(faces, positions, w=None):
        """Cut faces out of the base mesh; positions: name -> (all base vertices, 3)."""
        u, F = np.unique(BF[faces], return_inverse=True); return Cage(F.reshape(-1, 4), BT[BFT[faces]], {k: v[u] for k, v in positions.items()}, {k: v[u] for k, v in (w or {}).items()})
    @staticmethod
    def join(parts):
        names = list(dict.fromkeys(k for p in parts for k in p.K)); ws = list(dict.fromkeys(k for p in parts for k in p.w)); o = 0; F = []
        for p in parts: F.append(p.F + o); o += len(p.K["base"])
        c = Cage(np.concatenate(F), np.concatenate([p.UV for p in parts]), {k: np.concatenate([p.K.get(k, p.K["base"]) for p in parts]) for k in names}, {k: np.concatenate([p.w.get(k, np.zeros(len(p.K["base"]))) for p in parts]) for k in ws})
        c.part = np.concatenate([np.full(len(p.K["base"]), i, float) for i, p in enumerate(parts)]); c.fpart = np.concatenate([np.full(len(p.F), i) for i, p in enumerate(parts)]); return c
def cc(F, n):
    """One Catmull-Clark step: new faces and the sparse matrix. Old vertices keep their numbers."""
    e = np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2); s = np.sort(e, 1); key = s[:, 0].astype(np.int64) * n + s[:, 1]; uq, first, inv, cnt = np.unique(key, return_index=True, return_inverse=True, return_counts=True)
    ne, nf = len(uq), len(F); E = s[first]; fi = np.repeat(np.arange(nf), 4); R, C, D = [], [], []
    def add(r, c, d): R.append(r); C.append(c); D.append(np.broadcast_to(d, len(r)))
    fpt = n + np.arange(nf); ept = n + nf + np.arange(ne)
    for k in range(4): add(fpt, F[:, k], .25)
    inner = cnt == 2; b = ~inner
    for k in range(2): add(ept[inner], E[inner, k], .25); add(ept[b], E[b, k], .5)
    m = inner[inv]
    for k in range(4): add(ept[inv[m]], F[fi[m], k], .0625)
    bd = np.zeros(n, bool); bd[E[b]] = True; val = np.bincount(E.ravel(), minlength=n).astype(float); val[val == 0] = 1
    v = np.arange(n); nv = ~bd; add(v[nv], v[nv], ((val - 3) / val)[nv])
    for k in range(4):                                          # Q/n from faces
        for j in range(4): q = nv[F[:, k]]; add(F[q, k], F[q, j], .25 / val[F[q, k]] ** 2)
    for a, c in ((0, 1), (1, 0)):                               # 2R/n from edge midpoints
        q = nv[E[:, a]]; add(E[q, a], E[q, a], 1 / val[E[q, a]] ** 2); add(E[q, a], E[q, c], 1 / val[E[q, a]] ** 2)
    add(v[bd], v[bd], .75); 
    for a, c in ((0, 1), (1, 0)): add(E[b, a], E[b, c], .125)
    S = coo_matrix((np.concatenate(D), (np.concatenate(R), np.concatenate(C))), (n + nf + ne, n)).tocsr(); ek = n + nf + inv.reshape(-1, 4)
    NF = np.stack([np.stack([F[:, k], ek[:, k], fpt, ek[:, k - 1]], 1) for k in range(4)], 1).reshape(-1, 4); return NF, S, E
def cuv(UV):
    c = UV.mean(1); return np.stack([np.stack([UV[:, k], (UV[:, k] + UV[:, (k + 1) % 4]) / 2, c, (UV[:, k] + UV[:, k - 1]) / 2], 1) for k in range(4)], 1).reshape(-1, 4, 2)
def laplace(F, n):
    e = np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]); e = np.unique(np.concatenate([e, e[:, ::-1]]), axis=0); A = csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); return csr_matrix((1 / np.asarray(A.sum(1)).ravel()[e[:, 0]], (e[:, 0], e[:, 1])), (n, n))

class Sculpt:
    """High level of a cage plus the bookkeeping needed to bake it down."""
    def __init__(s, cage, level=4):
        s.cage = cage; F, UV, n = cage.F, cage.UV, len(cage.K["base"]); s.F1 = None; s.K = dict(cage.K); s.w = dict(cage.w); s.w["part"] = getattr(cage, "part", np.zeros(n)); src = np.arange(len(F))
        for i in range(level):
            F, S, E = cc(F, len(s.K["base"])); UV = cuv(UV); s.K = {k: S @ v for k, v in s.K.items()}; s.w = {k: S @ v for k, v in s.w.items()}; src = np.repeat(src, 4)
            if i == 0: s.F1, s.UV1, s.E1 = F, UV, E
        s.w["part"] = np.round(s.w["part"]); s.F, s.UV, s.T, s.src = F, UV, tri(F), src; s.P = s.K["base"].copy(); s.P0 = s.P.copy(); s.N0 = s.N = normals(s.P, s.T); log("high", len(F), "quads")
    def push(s, h, along=None): s.P = s.P + (s.N if along is None else along) * np.asarray(h).reshape(-1, 1); s.N = normals(s.P, s.T)
    def cavity(s, rounds=6):
        """Convexity at small scale: >0 on edges, <0 in creases."""
        P = s.P; n = len(P); a = np.zeros((n, 3)); c = np.bincount(s.F.ravel(), minlength=n)
        for _ in range(rounds):
            m = P[s.F].mean(1); P = np.stack([np.bincount(s.F.ravel(), np.repeat(m[:, k], 4), n) / c for k in range(3)], 1)
        return ((s.P - P) * s.N).sum(1)
    def blur(s, x, rounds=4):
        n = len(x); c = np.bincount(s.F.ravel(), minlength=n)
        for _ in range(rounds): x = np.bincount(s.F.ravel(), np.repeat(x[s.F].mean(1), 4), n) / c
        return x
    def ao(s, rays=40, dist=.15):
        n3 = int(s.F.max() + 1)                                 # trace on every second level, then smooth up
        q = s.F.reshape(-1, 4, 4)[:, :, 0]; idx, F3 = np.unique(q, return_inverse=True); o = occlusion(s.P, s.T, s.P[idx], s.N[idx], rays, dist); r = np.zeros(n3); c = np.zeros(n3); r[idx] = o; c[idx] = 1
        for _ in range(3):
            a = np.bincount(s.F.ravel(), np.repeat((r[s.F] * c[s.F]).sum(1), 4), n3); b = np.bincount(s.F.ravel(), np.repeat(c[s.F].sum(1), 4), n3); m = b > 0; r[m] = a[m] / b[m]; c = m.astype(float)
        return r
    def low(s, edge, keep=None, only=None):
        """Light mesh: cage faces whose longest side is over `edge` are split once more. Returns triangles into the high mesh's vertex numbers, with corner uv."""
        F0, P = s.cage.F, s.P; n0 = len(s.cage.K["base"]); sz = np.max([np.linalg.norm(P[F0[:, k]] - P[F0[:, (k + 1) % 4]], axis=1) for k in range(4)], 0); fine = sz > (edge if np.ndim(edge) == 0 else edge); 
        if only is None: only = np.ones(len(F0), bool)
        F1 = s.F1.reshape(-1, 4, 4); U1 = s.UV1.reshape(-1, 4, 4, 2); mid = F1[:, :, 1]; split = np.zeros(int(s.F1.max()) + 1, bool); split[mid[fine & only].ravel()] = True; T, U = [], []
        for q, u in zip(F1[fine & only].reshape(-1, 4), U1[fine & only].reshape(-1, 4, 2)):
            a = np.linalg.norm(P[q[0]] - P[q[2]]) <= np.linalg.norm(P[q[1]] - P[q[3]]); t = [(0, 1, 2), (0, 2, 3)] if a else [(0, 1, 3), (1, 2, 3)]
            for j in t: T.append(q[list(j)]); U.append(u[list(j)])
        for i in np.where(~fine & only)[0]:
            q, u = F0[i], s.cage.UV[i]; sp = split[mid[i]]
            if not sp.any():
                a = np.linalg.norm(P[q[0]] - P[q[2]]) <= np.linalg.norm(P[q[1]] - P[q[3]])
                for j in ([(0, 1, 2), (0, 2, 3)] if a else [(0, 1, 3), (1, 2, 3)]): T.append(q[list(j)]); U.append(u[list(j)])
            else:
                ring, ru = [], []
                for k in range(4):
                    ring.append(q[k]); ru.append(u[k])
                    if sp[k]: ring.append(mid[i, k]); ru.append((u[k] + u[(k + 1) % 4]) / 2)
                c, cu = F1[i, 0, 2], u.mean(0)
                for k in range(len(ring)): T.append((ring[k], ring[(k + 1) % len(ring)], c)); U.append((ru[k], ru[(k + 1) % len(ring)], cu))
        return np.array(T), np.array(U)

# ---------------------------------------------------------------- atlas, baking
def place(UV, islands, boxes, turn=()):
    """Move uv islands (lists of face numbers) into boxes (x0,y0,x1,y1), keeping proportions."""
    UV = UV.copy()
    for i, (f, b) in enumerate(zip(islands, boxes)):
        u = UV[f].copy()
        if i in turn: u = np.stack([-u[..., 1], u[..., 0]], -1)
        lo, hi = u.reshape(-1, 2).min(0), u.reshape(-1, 2).max(0); sz = np.array([b[2] - b[0], b[3] - b[1]]); k = (sz / (hi - lo)).min(); UV[f] = np.array(b[:2]) + sz / 2 + (u - (lo + hi) / 2) * k
    return UV
class Bake:
    """uv in glTF convention (v down). hi: Sculpt; T,U: light triangles and corner uv."""
    def __init__(s, hi, T, U, N=1024, ss=2, hmask=None):
        s.N, M = N, N * ss; s.M = M; s.ss = ss; key = np.concatenate([T.reshape(-1, 1), np.round(U.reshape(-1, 2) * 65535).astype(np.int64)], 1); uq, inv = np.unique(key, axis=0, return_inverse=True)
        s.vid = uq[:, 0]; s.uv = uq[:, 1:] / 65535.; s.T = inv.reshape(-1, 3); s.hi = hi
        # weld normals across uv seams
        _, w = np.unique(s.vid, return_inverse=True); s.weld = w; s.pos = hi.P[s.vid]; s.nrm = s.norm(s.pos)
        idx = np.full(M * M, -1, np.int32); bc = np.zeros((M * M, 2), np.float32); hu = f32(hi.UV.reshape(-1, 2) * M); ht = tri(np.arange(len(hi.F) * 4).reshape(-1, 4)).astype(np.int32)
        if hmask is not None: ht = ht[np.tile(hmask, 2)]
        _C.raster(fp(hu), ip(np.ascontiguousarray(ht)), len(ht), M, ip(idx), fp(bc)); s.mask = idx >= 0; s.tv = hi.F.reshape(-1)[ht[idx[s.mask]]]; b = bc[s.mask]; s.bw = np.stack([1 - b.sum(1), b[:, 0], b[:, 1]], 1)
        lu = f32(s.uv * M); li = np.full(M * M, -1, np.int32); lb = np.zeros((M * M, 2), np.float32); lt = np.ascontiguousarray(s.T, np.int32); _C.raster(fp(lu), ip(lt), len(lt), M, ip(li), fp(lb)); s.li, s.lb = li, lb; log("low", len(s.T), "tris", len(s.uv), "verts; atlas use", round(s.mask.mean(), 2))
    def norm(s, p):
        q = np.zeros((s.weld.max() + 1, 3)); q[s.weld] = p; return normals(q, s.weld[s.T])[s.weld]
    def sample(s, x): x = np.asarray(x); x = x[:, None] if x.ndim == 1 else x; return np.einsum("ij,ijk->ik", s.bw, x[s.tv])
    def image(s, v, fill=None):
        """Texel values (n,c) -> N x N image, supersampled down, edges bled outwards."""
        c = v.shape[1]; M = s.M; a = np.zeros((M * M, c)); a[s.mask] = v; w = s.mask.astype(float); a = a.reshape(M, M, c); w = w.reshape(M, M)
        down = lambda x: x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, *x.shape[2:]).sum((1, 3))
        while a.shape[0] > s.N: a, w = down(a), down(w)
        pyr = [(a, w)]
        while pyr[-1][0].shape[0] > 1: pyr.append((down(pyr[-1][0]), down(pyr[-1][1])))
        o = None
        for a, w in pyr[::-1]:
            k = w[..., None]; v = a / np.maximum(k, 1e-9); o = v if o is None else np.where(k > 0, v, np.repeat(np.repeat(o, 2, 0), 2, 1))
        return o
    def normalmap(s, bump=None):
        """High normals written in the frame three.js derives from screen derivatives, so shading cancels exactly at rest."""
        n = unit(s.sample(s.hi.N) if bump is None else bump); m = s.mask; li = s.li[m]; ok = li >= 0; T = s.T[li]; b = s.lb[m]; w = np.stack([1 - b.sum(1), b[:, 0], b[:, 1]], 1); Nl = unit(np.einsum("ij,ijk->ik", w, s.nrm[T]))
        p, u = s.pos[s.T], s.uv[s.T]; q0, q1 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]; a, c = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; d = a[:, 0] * c[:, 1] - c[:, 0] * a[:, 1]; d = np.where(np.abs(d) < 1e-14, 1e-14, d)[:, None]
        g = np.cross(q0, q1); g2 = (g * g).sum(1, keepdims=True) + 1e-20; r0 = np.cross(q1, g) / g2; r1 = np.cross(g, q0) / g2
        gu = (r0 * a[:, :1] + r1 * c[:, :1])[li]; gv = (r0 * a[:, 1:] + r1 * c[:, 1:])[li]                # gradients of u and v on the triangle
        gu -= (gu * Nl).sum(1, keepdims=True) * Nl; gv -= (gv * Nl).sum(1, keepdims=True) * Nl; k = 1 / np.maximum(np.sqrt(np.maximum((gu * gu).sum(1), (gv * gv).sum(1))), 1e-9)[:, None]; A = np.stack([gu * k, -gv * k, Nl], 2)
        ok &= np.abs(np.linalg.det(A)) > .02; A[~ok] = np.eye(3); t = np.linalg.solve(A, n[..., None])[..., 0]; t[~ok] = (0, 0, 1); t = unit(t); t[:, 2] = np.maximum(t[:, 2], .08); return unit(s.image(unit(t)))
def webp(a, q=88, lossless=False):
    b = io.BytesIO(); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(b, "WEBP", quality=q, method=6, lossless=lossless, exact=False); return b.getvalue()
srgb = lambda x: np.where(x < .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])

# ---------------------------------------------------------------- compact glb (KHR_mesh_quantization + EXT_texture_webp: read by GLTFLoader without a decoder)
class Glb:
    def __init__(s): s.b = bytearray(); s.v, s.a, s.im, s.me, s.no, s.ma = [], [], [], [], [], []
    def view(s, d, **k):
        while len(s.b) % 4: s.b.append(0)
        s.v.append(dict(buffer=0, byteOffset=len(s.b), byteLength=len(d), **k)); s.b += d; return len(s.v) - 1
    def acc(s, x, kind, morph=False):
        x = np.asarray(x); n = len(x); c = 1 if x.ndim == 1 else x.shape[1]; ty = {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4"}[c]; norm = True
        if kind == "s16": q = np.round(np.clip(x, -1, 1) * 32767).astype("<i2"); ct = 5122
        elif kind == "s8": q = np.round(np.clip(x, -1, 1) * 127).astype("i1"); ct = 5120
        elif kind == "u16n": q = np.round(np.clip(x, 0, 1) * 65535).astype("<u2"); ct = 5123
        elif kind == "u8n": q = np.round(np.clip(x, 0, 1) * 255).astype("u1"); ct = 5121
        elif kind == "idx": q = x.astype("<u2" if x.max() < 65535 else "<u4"); ct = 5123 if x.max() < 65535 else 5125; norm = False
        A = dict(componentType=ct, count=n, type=ty)
        if norm: A["normalized"] = True
        if kind == "s16" and c == 3: A["min"] = q.min(0).tolist(); A["max"] = q.max(0).tolist()
        size = q.itemsize * c; pad = -size % 4 if kind != "idx" else 0
        if morph:
            nz = np.where((q != 0).any(1))[0]
            if len(nz) * (size + 2) < n * (size + pad) - 400:
                if len(nz) == 0: nz = np.array([0])
                A["sparse"] = dict(count=len(nz), indices=dict(bufferView=s.view(nz.astype("<u2").tobytes()), componentType=5123), values=dict(bufferView=s.view(q[nz].tobytes()))); s.a.append(A); return len(s.a) - 1
        if pad: q = np.concatenate([q.reshape(n, c), np.zeros((n, pad // q.itemsize), q.dtype)], 1); A["bufferView"] = s.view(q.tobytes(), byteStride=size + pad)
        else: A["bufferView"] = s.view(q.tobytes())
        s.a.append(A); return len(s.a) - 1
    def tex(s, data): s.im.append(dict(mimeType="image/webp", bufferView=s.view(data))); return len(s.im) - 1
    def mat(s, **k): s.ma.append(k); return len(s.ma) - 1
    def mesh(s, name, pos, nrm, T, uv=None, keys=None, mat=0, extra=None):
        at = dict(POSITION=s.acc(pos, "s16"), NORMAL=s.acc(nrm, "s8"))
        if uv is not None: at["TEXCOORD_0"] = s.acc(uv, "u16n")
        for k, v in (extra or {}).items(): at[k] = s.acc(*v)
        p = dict(attributes=at, indices=s.acc(T.ravel(), "idx"), material=mat); m = dict(name=name, primitives=[p])
        if keys: p["targets"] = [dict(POSITION=s.acc(d, "s16", True), NORMAL=s.acc(dn, "s8", True)) for d, dn in keys.values()]; m["extras"] = dict(targetNames=list(keys)); m["weights"] = [0] * len(keys)
        s.me.append(m); s.no.append(dict(name=name, mesh=len(s.me) - 1))
    def save(s, path):
        n = len(s.im); j = dict(asset=dict(version="2.0"), extensionsUsed=["KHR_mesh_quantization", "EXT_texture_webp"], extensionsRequired=["KHR_mesh_quantization", "EXT_texture_webp"], scene=0, scenes=[dict(nodes=list(range(len(s.no))))], nodes=s.no, meshes=s.me, materials=s.ma, accessors=s.a, bufferViews=s.v,
                 images=s.im, samplers=[dict(magFilter=9729, minFilter=9987)], textures=[dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=i))) for i in range(n)], buffers=[dict(byteLength=0)])
        while len(s.b) % 4: s.b.append(0)
        j["buffers"][0]["byteLength"] = len(s.b); js = json.dumps(j, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4); Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(s.b)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(s.b), b"BIN\0") + bytes(s.b)); log("wrote", path, os.path.getsize(path) // 1024, "KB", {m["name"]: j["accessors"][m["primitives"][0]["indices"]]["count"] // 3 for m in s.me})

def diffuse(F, P, rounds, k=.5):
    A = laplace(F, len(P))
    for _ in range(rounds): P = P + k * (A @ P - P)
    return P
def grid(X, wrap=False):
    """Quads and uv corners for a (rows, cols, 3) array of points; wrap closes the columns."""
    r, c = X.shape[:2]; m = c if wrap else c - 1; i, j = np.meshgrid(np.arange(r - 1), np.arange(m), indexing="ij"); i, j = i.ravel(), j.ravel(); q = lambda a, b: a * c + b % c
    F = np.stack([q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)], 1); uv = lambda a, b: np.stack([b / m, a / (r - 1)], 1); return F, np.stack([uv(i, j), uv(i, j + 1), uv(i + 1, j + 1), uv(i + 1, j)], 1)
def tube(path, rad, sides=6, up=(0, 1, 0)):
    """Rows of points round a path; rad per point."""
    path = np.asarray(path, float); t = unit(np.gradient(path, axis=0)); a = np.cross(t, up); a = np.where(np.linalg.norm(a, axis=1, keepdims=True) < .05, np.cross(t, (1, 0, 0)), a); a = unit(a); b = np.cross(t, a); w = np.arange(sides) / sides * 2 * np.pi; rad = np.broadcast_to(rad, len(path))
    return path[:, None] + rad[:, None, None] * (np.cos(w)[None, :, None] * a[:, None] + np.sin(w)[None, :, None] * b[:, None])
def head(*w):
    """Mix of whole heads [(macro names, weight)], each first moved and scaled so eyes and height agree with the adult base mesh."""
    eye = np.unique(BF[np.concatenate([EYEL, EYER])]); f = np.unique(BF[FACE]); ref = BV[eye].mean(0); h0 = np.ptp(BV[f, 1]); o = 0
    for names, k in w: v = BV + blend({"macrodetails/" + n: 1 for n in names}); c = v[eye].mean(0); o = o + k * ((v - c) * (h0 / np.ptp(v[f, 1])) + ref)
    return o
def discuv(F, P, centre, pole=(0, -.15, 1), rounds=80, box=(0, 0, 1, 1), curve=1., orig=0.):
    """Equal-area disc projection of the relaxed surface, seen from the front: one island, most texels on eyes and mouth. Faces over the back pole come back False."""
    L = diffuse(F, P, rounds); L = L + orig * (P - L); d = unit(L - centre); z = unit(np.array(pole, float)); x = unit(np.cross((0, 1, 0), z)); y = np.cross(z, x); t = np.arccos(np.clip(d @ z, -1, 1)); f = np.arctan2(d @ y, d @ x)
    r = np.sin(t / 2) ** curve / 2; uv = np.stack([.5 + r * np.cos(f), .5 - r * np.sin(f)], 1); U = uv[F]; a = U[:, 1] - U[:, 0]; b = U[:, 2] - U[:, 0]; c = U[:, 3] - U[:, 0]; ar = (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) + (b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0])
    big = np.linalg.norm(np.roll(U, -1, 1) - U, axis=2).max(1); ok = big < .12; g3 = np.linalg.norm(np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, 3]] - P[F[:, 1]]), axis=1); log("disc uv: flipped", int((np.sign(ar[ok]) != np.sign(np.median(ar[ok]))).sum()), "over pole", int((~ok).sum()), "texel mm (5,50,95%)", np.round(1000 * np.percentile(np.sqrt(g3[ok] / np.maximum(np.abs(ar[ok]), 1e-12)) / 1024 / (box[2] - box[0]), [5, 50, 95]), 2))
    return U * np.array([box[2] - box[0], box[3] - box[1]]) + np.array(box[:2]), ok
def fit(UV, box, swap=False):
    u = UV[..., ::-1] if swap else UV; return np.array(box[:2]) + u * np.array([box[2] - box[0], box[3] - box[1]])
def strip(X, box, wrap=False, swap=False, keys=None):
    X = np.asarray(X, float); F, UV = grid(X, wrap); return Cage(F, fit(UV, box, swap), {"base": X.reshape(-1, 3), **{k: np.asarray(v).reshape(-1, 3) for k, v in (keys or {}).items()}})
def finish(hi, bake, name, colour, rough, blue, bump=None, q=(86, 88, 80), aux=None, extra=None, paint=None, fill={}):
    """Writes play/demons/<name>.glb. colour (n,3) in display space, rough, blue (free channel) per texel of `bake`; aux(glb) may add meshes; fill: key -> extra movement of the high vertices."""
    g = Glb(); C = bake.image(np.clip(colour, 0, 1)); ORM = bake.image(np.clip(np.stack([bake.ao, rough, blue], 1), 0, 1)); N = bake.normalmap(bump) * .5 + .5
    if paint: paint(C, N, ORM)
    im = [webp(C, q[0]), webp(N, q[1]), webp(ORM, q[2])]; log("textures KB", [len(x) // 1024 for x in im]); [g.tex(x) for x in im]; g.mat(name=name, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2), metallicFactor=0), normalTexture=dict(index=1), occlusionTexture=dict(index=2))
    lv = bake.vid; D = hi.P - hi.K["base"]; Nb = hi.N0; a = (D * Nb).sum(1); tang = (D - a[:, None] * Nb)[lv]; keys = {}
    for k in hi.K:
        if k == "base": continue
        Nk = normals(hi.K[k], hi.T); p = hi.K[k][lv] + a[lv, None] * Nk[lv] + tang + (fill[k][lv] if k in fill else 0); dp = p - bake.pos; dp[np.abs(dp).max(1) < 2e-5] = 0; dn = bake.norm(p) - bake.nrm; dn[np.abs(dn).max(1) < .012] = 0; keys[k] = (dp, dn)
    g.mesh(name, bake.pos, bake.nrm, bake.T, bake.uv, {k: keys[k] for k in ("open", "blink", "snarl", "hurt", "soft")}, 0, extra)
    if aux: aux(g)
    PLAY.mkdir(exist_ok=True); g.save(PLAY / f"{name}.glb")
    if "PREVIEW" in os.environ:
        for n, x in (("c", C), ("n", N), ("o", ORM)): Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)).save(f"{os.environ['PREVIEW']}/{name}_{n}.png")
def carry(q, rim0, rim1, p=6):
    """Move inner surfaces (sockets, mouth) with the deformed rim they hang from."""
    d = np.linalg.norm(q[:, None] - rim0[None], axis=2) + 1e-5; w = d ** -p; w /= w.sum(1, keepdims=True); return q + w @ (rim1 - rim0)
def lipbag(face, mouth, box, rows=((1, 0), (.93, .009), (.80, .026), (.52, .042), (.22, .048), (.0005, .050)), rest=None):
    """The dark behind the lips: a bag drawn in from the lip edge itself (scale, depth per row), so no mix of shape keys can push it through the skin."""
    r = np.where(np.linalg.norm((face.K["base"] if rest is None else rest)[:, None] - mouth.K["base"][None], axis=2).min(1) < 2e-3)[0].tolist(); e = np.sort(np.stack([face.F, np.roll(face.F, -1, 1)], 2).reshape(-1, 2), 1); u, c = np.unique(e, axis=0, return_counts=True); nb = {i: [] for i in r}
    for i, j in u[c == 1].tolist():
        if i in nb and j in nb: nb[i].append(j); nb[j].append(i)
    r = [i for i in r if len(nb[i]) == 2]; lo = [r[0]]; j = nb[r[0]][0]
    while j != lo[0]: lo.append(j); j = next(q for q in nb[j] if q != lo[-2])
    bag = lambda v: np.stack([v.mean(0) + (v - v.mean(0)) * (k, k, k * k) + (0, 0, -z) for k, z in rows]); b = strip(bag(face.K["base"][lo]), box, True, keys={k: bag(v[lo]) for k, v in face.K.items() if k != "base"}); log("lip loop", len(lo))
    if normals(b.K["base"], tri(b.F))[-len(lo) * 2:, 2].mean() < 0: b.F = b.F[:, ::-1]; b.UV = b.UV[:, ::-1]
    b.rim = np.array(lo); return b
