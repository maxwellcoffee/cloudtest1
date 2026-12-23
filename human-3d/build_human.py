#!/usr/bin/env python3
"""Build site/human.glb: a clothed, rigged, animated adult human with body morphs.

Usage: build_human.py <path to the CC0 'mpfb2' data folder>   (see README.md)
Working units are decimetres (as in the source mesh); the GLB is in metres.
"""
import sys, json, gzip, struct, io, os
import numpy as np, scipy.sparse as sp
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R
from PIL import Image

D = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)
norm = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
def smooth(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

# ---------------------------------------------------------------- source mesh
V=[]; UV=[]; G={}; g=None
for l in open(f'{D}/3dobjs/base.obj'):
    p=l.split()
    if not p: continue
    if p[0]=='v': V.append([float(c) for c in p[1:4]])
    elif p[0]=='vt': UV.append([float(c) for c in p[1:3]])
    elif p[0]=='g': g=p[1]
    elif p[0]=='f':
        q=[[int(c) for c in s.split('/')[:2]] for s in p[1:]]
        if len(q)==3: q.append(q[2])
        G.setdefault(g,[]).append(q)
V=np.array(V); UV=np.array(UV); N0=len(V)
G={k:np.array(v)-1 for k,v in G.items()}
def target(path):
    out=np.zeros((N0,3))
    for l in gzip.open(f'{D}/targets/{path}.target.gz','rt'):
        p=l.split()
        if len(p)==4 and p[0][0]!='#': out[int(p[0])]=[float(c) for c in p[1:]]
    return out
RACE=['african','asian','caucasian']
def body(g,age='young',mus='average',wt='average'):
    m='macrodetails/'
    return (V+sum(target(f'{m}{r}-{g}-{age}') for r in RACE)/3
        + target(f'{m}universal-{g}-{age}-{mus}muscle-{wt}weight')
        + .5*target(f'{m}proportions/{g}-{age}-{mus}muscle-{wt}weight-idealproportions'))
mix=lambda **k:(body('female',**k)+body('male',**k))/2
BASE=mix()
_u=lambda n:np.mean([target(f'expression/units/{r}/{n}') for r in RACE],0)
REST=.22*(_u('eye-left-opened-up')+_u('eye-right-opened-up'))  # relaxed, open eyes
def face(names): return BASE+sum(w*np.mean([target(f'expression/units/{r}/{n}') for r in RACE],0) for n,w in names)
SHAPES={
 'masculine':body('male'), 'muscular':BASE+1.5*(mix(mus='max')-BASE), 'slim':BASE+1.3*(mix(wt='min')-BASE),
 'heavy':BASE+2.4*(mix(wt='max')-BASE), 'older':mix(age='old'),
 'blink':face([('eye-left-closure',1),('eye-right-closure',1)]),
 'smile':face([('mouth-corner-puller',1),('mouth-elevation',.35),('eye-left-slit',.25),('eye-right-slit',.25)]),
}
NAMES=list(SHAPES); ALL=[P+REST for P in [BASE]+[SHAPES[k] for k in NAMES]]; ALL[1+NAMES.index('blink')]-=REST; BASE=ALL[0]

# ---------------------------------------------------------------- skeleton
rig=json.load(open(f'{D}/rigs/standard/rig.mixamo.json')); rig=rig.get('bones',rig)
short=lambda s:s.split(':')[-1]
par={short(k):short(b['parent']) for k,b in rig.items()}
BONES=[]
def walk_tree(p):
    for k in sorted(par):
        if par[k]==p: BONES.append(k); walk_tree(k)
walk_tree(''); BI={b:i for i,b in enumerate(BONES)}
def joint_pos(P):
    out=np.zeros((len(BONES),3))
    for k,b in rig.items():
        h=b['head']; s=h['strategy']
        if s=='CUBE': idx=np.unique(G[h['cube_name']][:,:,0])
        elif s=='MEAN': idx=h['vertex_indices']
        else: idx=[h['vertex_index']]
        out[BI[short(k)]]=P[idx].mean(0)
    return out
JB=joint_pos(BASE)
W=sp.lil_matrix((N0,len(BONES)))
for k,l in json.load(open(f'{D}/rigs/standard/weights.mixamo.json'))['weights'].items():
    for i,w in l: W[i,BI[short(k)]]=w
W=W.tocsr(); W=sp.diags(1/np.maximum(np.asarray(W.sum(1)).ravel(),1e-9))@W   # source weights are not normalised
ARM=[i for b,i in BI.items() if ('Arm' in b or 'Hand' in b)]
armw=np.asarray(W[:,ARM].sum(1)).ravel()

# ---------------------------------------------------------------- topology helpers
def subdivide(M,F,C):
    """Catmull-Clark as a sparse operator, so it applies to every morph alike."""
    n=M.shape[0]; nf=len(F)
    e=np.stack([F,np.roll(F,-1,1)],2).reshape(-1,2)
    key,inv,cnt=np.unique(np.sort(e,1),axis=0,return_inverse=True,return_counts=True); inv=inv.ravel(); ne=len(key)
    FP=sp.csr_matrix((np.full(nf*4,.25),(np.repeat(np.arange(nf),4),F.ravel())),(nf,n))
    fi=np.repeat(np.arange(nf),4); bd=cnt!=2
    mid=sp.csr_matrix((np.full(ne*2,.5),(np.repeat(np.arange(ne),2),key.ravel())),(ne,n))
    ef=sp.csr_matrix((np.where(bd[inv],0,.5),(inv,fi)),(ne,nf))@FP
    EP=sp.diags(np.where(bd,1,.5))@mid+.5*ef
    val=np.bincount(key.ravel(),minlength=n).astype(float); val[val==0]=1
    nfv=np.bincount(F.ravel(),minlength=n).astype(float); nfv[nfv==0]=1
    Q=sp.csr_matrix((1/nfv[F.ravel()],(F.ravel(),fi)),(n,nf))@FP
    Rm=sp.csr_matrix((1/val[key.ravel()],(key.ravel(),np.repeat(np.arange(ne),2))),(n,ne))@mid
    VP=sp.diags(1/val)@Q+sp.diags(2/val)@Rm+sp.diags((val-3)/val)
    be=key[bd]; isb=np.zeros(n,bool); isb[be.ravel()]=True
    BM=sp.csr_matrix((np.full(len(be)*2,.125),(be.ravel(),be[:,::-1].ravel())),(n,n))+.75*sp.identity(n)
    VP=sp.diags((~isb).astype(float))@VP+sp.diags(isb.astype(float))@BM
    E=inv.reshape(nf,4)+n; c=np.arange(nf)+n+ne
    F2=np.stack([np.stack([F[:,k],E[:,k],c,E[:,k-1]],1) for k in range(4)],1).reshape(-1,4)
    m=C.mean(1); h=(C+np.roll(C,-1,1))/2
    C2=np.stack([np.stack([C[:,k],h[:,k],m,h[:,k-1]],1) for k in range(4)],1).reshape(-1,4,2)
    return sp.vstack([VP,EP,FP]).tocsr()@M,F2,C2
def compact(M,F):
    u,i=np.unique(F,return_inverse=True); return M[u],i.reshape(F.shape)
def tri(F): return np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]])
def clip(M,T,f):
    """Keep the part of the triangle mesh where vertex field f<0 (exact cut line)."""
    new={}; rows=[]; out=[]; n=M.shape[0]
    e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); d=np.abs(f[e[:,0]]-f[e[:,1]]); near=np.zeros(n); np.maximum.at(near,e[:,0],d)
    f=np.where(np.abs(f)<.3*near,0,f)      # snap close vertices onto the cut: no slivers
    def cut(a,b):
        if f[a]==0: return a
        if f[b]==0: return b
        k=(min(a,b),max(a,b))
        if k not in new:
            t=f[k[0]]/(f[k[0]]-f[k[1]]); new[k]=n+len(rows); rows.append((k[0],k[1],t))
        return new[k]
    s=f<=0
    for t in T:
        c=s[t].sum()
        if c==3: out.append(t); continue
        if c==0: continue
        poly=[]
        for i in range(3):
            a,b=t[i],t[(i+1)%3]
            if s[a]: poly.append(a)
            if s[a]!=s[b]: poly.append(cut(a,b))
        poly=[v for i,v in enumerate(poly) if v!=poly[i-1]]
        for i in range(1,len(poly)-1): out.append([poly[0],poly[i],poly[i+1]])
    if rows:
        r=np.array(rows); a=r[:,:2].astype(int); k=np.arange(len(r))
        M=sp.vstack([M,sp.csr_matrix((np.r_[1-r[:,2],r[:,2]],(np.r_[k,k],np.r_[a[:,0],a[:,1]])),(len(r),n))@M]).tocsr()
    return compact(M,np.array(out))
def normals(P,T):
    n=np.zeros_like(P); c=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]])
    for k in range(3): np.add.at(n,T[:,k],c)
    return norm(n)
def laplacian(T,n):
    e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); s=np.sort(e,1)
    k,c=np.unique(s,axis=0,return_counts=True); b=k[c==1]
    B=np.zeros(n,bool); B[b.ravel()]=True
    keep=~(B[k[:,0]]|B[k[:,1]])|(c==1)       # borders slide only along themselves
    A=sp.lil_matrix((n,n)); kk=k
    i=np.r_[kk[:,0],kk[:,1]]; j=np.r_[kk[:,1],kk[:,0]]; w=np.where(B[i]&np.r_[c!=1,c!=1],0,1.)
    A=sp.csr_matrix((w,(i,j)),(n,n)); d=np.asarray(A.sum(1)).ravel(); d[d==0]=1
    return sp.diags(1/d)@A, e[np.isin(np.char.add(np.char.add(s[:,0].astype(str),'_'),s[:,1].astype(str)),np.char.add(np.char.add(b[:,0].astype(str),'_'),b[:,1].astype(str)))]
_g=[rng.random((48,48,48)) for _ in range(4)]
def noise(P,f,k=0): return map_coordinates(_g[k],((np.asarray(P)*f)%48).T,order=1,mode='grid-wrap')*2-1

J=lambda n,P=JB:P[BI[n]]
AX=np.array([1.,0,0]); 
def arm_t(P):
    out=np.zeros(len(P))
    for s,sg in (('Left',1),('Right',-1)):
        a=J(s+'Arm'); d=J(s+'ForeArm')-a; m=P[:,0]*sg>0
        out[m]=((P-a)@d/(d@d))[m]
    return out
neck=J('Neck'); hip=J('Hips'); ank=J('LeftFoot')[1]; eyeC=BASE[np.unique(G['helper-l-eye'][:,:,0])].mean(0)
HEM=J('LeftUpLeg')[1]-.35; WAIST=HEM+.75; SLEEVE=.66
collar=lambda P:P[:,1]+.55*(P[:,2]-neck[2])-(neck[1]+.12)
parts=[]   # each: name, material, list of (P,N) per shape, T, uv corners, W, colour

def split(T,CU):
    """Weld (vertex, uv) pairs into render vertices."""
    k=np.concatenate([T.reshape(-1,1),np.round(CU.reshape(-1,2)*8192)],1)
    u,first,inv=np.unique(k,axis=0,return_index=True,return_inverse=True)
    return u[:,0].astype(int),CU.reshape(-1,2)[first],inv.reshape(T.shape)
def add(name,mat,geo,T,CU,Wm,col=None,bone=None):
    vi,uv,T2=split(T,CU)
    parts.append(dict(name=name,mat=mat,geo=[(p[vi],n[vi]) for p,n in geo],T=T2,uv=uv,
        W=None if Wm is None else Wm[vi],col=None if col is None else col[vi],bone=bone))

# ---------------------------------------------------------------- skin
I=sp.identity(N0,format='csr')
bf=G['body']; F=bf[:,:,0]; C=UV[bf[:,:,1]]
at=arm_t(BASE)
vis=((armw>.5)&(at>SLEEVE-.22))|((armw<=.5)&(collar(BASE)>-.32))
fm=vis[F].any(1)
M,F1=compact(I,F[fm]); M,F2,C2=subdivide(M,F1,C[fm])
skinT=tri(F2); skinC=np.concatenate([C2[:,[0,1,2]],C2[:,[0,2,3]]])
geo=[(M@P,normals(M@P,skinT)) for P in ALL]
add('Skin','skin',geo,skinT,skinC,M@W)
SP,SN=geo[0]; skinAll=[p for p,_ in geo]

# ---------------------------------------------------------------- garments
hf=G['helper-tights']; tM,tF=compact(I,hf[:,:,0]); tM,tF,_=subdivide(tM,tF,np.zeros((len(hf),4,2)))
tT=tri(tF)
def garment(name,mat,cuts,offset,folds,its,rim,shade):
    M,T=tM,tT
    for f in cuts: M,T=clip(M,T,f(M@BASE,np.asarray(M@armw)))
    n=M.shape[0]; L,be=laplacian(T,n); B0=M@BASE; aw=np.asarray(M@armw)
    off=offset(B0,aw)[:,None]; fo=folds(B0,aw)[:,None]
    bv=np.unique(be); mp=-np.ones(n,int); mp[bv]=np.arange(len(bv))
    a,b=be[:,0],be[:,1]
    T3=np.concatenate([T,np.stack([b,a,n+mp[a]],1),np.stack([b,n+mp[a],n+mp[b]],1)])
    isb=np.zeros(n,bool); isb[np.unique(be)]=True; geo=[]
    for S in ALL:
        P=M@S
        for k in [.5,-.53]*25: P[isb]+=k*(L@P-P)[isb]      # Taubin: smooths the hems without shrinking them
        for _ in range(its): q=P[isb]; P=.5*P+.5*(L@P); P[isb]=q
        N=normals(P,T); P=P+N*(off+fo); N=normals(P,T)
        inn=P[bv]-N[bv]*rim
        geo.append((np.r_[P,inn],np.r_[N,-N[bv]]))
    P=geo[0][0]; th=np.arctan2(P[:,0],P[:,2]-hip[2])/(2*np.pi)
    U=np.stack([th*60,P[:,1]*6],1)[T3]; w=U[:,:,0]; U[:,:,0]=np.where((w.max(1)-w.min(1)>30)[:,None]&(w<0),w+60,w)
    c=shade(B0,aw); add(name,mat,geo,T3,U,sp.vstack([M@W,(M@W)[bv]]).tocsr(),np.r_[c,c[bv]*.8])
def ripple(P,f,k): return 1-np.abs(noise(P*np.array([1,.45,1]),f,k))*2
def tee_fold(P,a):
    y=P[:,1]; low=smooth(neck[1]-1.5,HEM,y)*(a<.5)
    diag=np.sin(y*4.2+np.abs(P[:,0])*2.6+noise(P,.9,1)*2.2)
    return .035*ripple(P,1.1,0)*low+.03*diag*low*smooth(1.0,1.9,np.abs(P[:,0]))+.02*np.sin(arm_t(P)*18+noise(P,1.5,2)*3)*(a>.5)*smooth(SLEEVE,SLEEVE-.25,arm_t(P))
def pant_fold(P,a):
    y=P[:,1]; kn=J('LeftLeg')[1]
    s=np.sin(y*7+noise(P,1.2,1)*3.0+np.arctan2(P[:,0],P[:,2])*1.0)
    return .035*s*np.exp(-((y-ank-.7)/.75)**2)+.022*s*np.exp(-((y-kn)/.8)**2)+.02*ripple(P,1.,2)*smooth(HEM,HEM-.6,y)
band=lambda d,w:1-.16*smooth(w,w*.75,d)
garment('Shirt','shirt',
  [lambda P,a:HEM-P[:,1], lambda P,a:np.where(a>.5,arm_t(P),0)-SLEEVE, lambda P,a:collar(P)],
  lambda P,a:np.where(a>.5,.065+.085*smooth(.25,SLEEVE,arm_t(P)),.07+.16*smooth(neck[1]-1,HEM,P[:,1])-.03*smooth(-.4,0,collar(P))),
  tee_fold,9,.05,lambda P,a:band(-collar(P),.17)*band(np.where(a>.5,SLEEVE-arm_t(P),9),.07)*band(np.where(a>.5,9,P[:,1]-HEM),.2))
garment('Trousers','trousers',
  [lambda P,a:P[:,1]-WAIST, lambda P,a:np.where(a>.5,1.,-1.), lambda P,a:ank+.12-P[:,1]],
  lambda P,a:.07+.15*smooth(HEM-1,ank+.8,P[:,1])*(.45+.55*smooth(ank+.1,ank+1.,P[:,1])),
  pant_fold,5,.05,lambda P,a:band(P[:,1]-ank-.12,.3))

# ---------------------------------------------------------------- shoes
def tube(path,r,k=6):
    d=norm(np.gradient(path,axis=0)); u=norm(np.cross(d,[0,1,.3])); v=np.cross(d,u); a=np.arange(k)/k*2*np.pi
    P=(path[:,None]+r*(np.cos(a)[None,:,None]*u[:,None]+np.sin(a)[None,:,None]*v[:,None])).reshape(-1,3)
    i,j=np.meshgrid(np.arange(len(path)-1),np.arange(k),indexing='ij'); q=lambda i,j:(i*k+j%k).ravel()
    return P,tri(np.stack([q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)],1))
footv=np.unique(bf[:,:,0]); GROUND=[]
def shoe(P,sd):
    sg=1 if sd=='Left' else -1; Jp=joint_pos(P); a=Jp[BI[sd+'Foot']]; t=Jp[BI[sd+'ToeBase']]
    q=P[footv]; q=q[(q[:,0]*sg>0)&(q[:,1]<a[1]+.35)]
    f=norm(np.array([t[0]-a[0],0,t[2]-a[2]])); r=np.cross([0,1,0],f); o=np.array([a[0],q[:,1].min(),a[2]])
    s=(q-o)@f; x=(q-o)@r; y=q[:,1]-o[1]; s0,s1=s.min()-.05,s.max()+.09; L=s1-s0
    n=34; u=.5-.5*np.cos(np.linspace(0,np.pi,n)); S=s0+u*L; lo=[];hi=[];top=[]
    for c in np.clip(S,s0+.22,s1-.35):
        m=np.abs(s-c)<.16; mm=m&(y<.55); lo.append(x[mm].min()); hi.append(x[mm].max()); top.append(y[m].max())
    g=lambda z:gaussian_filter(np.array(z),2,mode='nearest')
    lo,hi,top=g(lo)-.06,g(hi)+.06,g(top)+.06
    un=(S-s0)/L; tp=np.where(un<.42,np.maximum(top,.86),top); tp=np.minimum(tp,.98-.0*un); tp=np.maximum(gaussian_filter(tp,1.5),.44)
    cap=np.sqrt(np.clip(1-np.clip((un-.80)/.2,0,1)**2.4,0,1))*np.sqrt(np.clip(1-np.clip((.13-un)/.13,0,1)**2.6,0,1))
    mid=(lo+hi)/2; hw=(hi-lo)/2*np.maximum(cap,.02); base=.0; h=.2
    vert=np.sqrt(np.clip(1-np.clip((un-.86)/.14,0,1)**3,0,1))*np.clip(1-np.clip((.05-un)/.05,0,1)**3,.25,1)
    ang=np.linspace(-.12,np.pi+.12,19); w=lambda s_,x_,y_:o+np.outer(s_,f)+np.outer(x_,r)+np.outer(y_-.17,[0,1,0])
    rings=[]
    for i in range(n):
        ca,sa=np.cos(ang),np.sin(ang); e=.72
        taper=1-.38*np.clip(sa,0,1)**1.5*(.5+.5*smooth(.75,.35,un[i]))
        X=mid[i]+hw[i]*np.sign(ca)*np.abs(ca)**e*taper; Y=h-.03+(tp[i]-h+.17)*vert[i]*np.sign(sa)*np.abs(sa)**.85
        rings.append(w(np.full(19,S[i]),X,Y))
    U=np.concatenate(rings); i,j=np.meshgrid(np.arange(n-1),np.arange(18),indexing='ij'); k=lambda i,j:(i*19+j).ravel()
    UT=tri(np.stack([k(i,j),k(i,j+1),k(i+1,j+1),k(i+1,j)],1))
    # sole: closed outline extruded, with a soft edge
    out=np.r_[np.stack([S,mid+hw*1.0+.05*cap],1),np.stack([S,mid-hw-.05*cap],1)[::-1]]
    out[0,0]-=.04; out[2*n-1,0]-=.04; out[n-1,0]+=.05; out[n,0]+=.05
    cen=np.array([S.mean(),mid.mean()]); lev=[(0,.93),(.03,.985),(.09,1),(.2,1),(.24,.985),(.25,.9)]
    spring=lambda s_:.13*smooth(.72,1.05,(s_-s0)/L)**1.5
    SS=[]; m=len(out)
    for yy,sc in lev:
        c=out if sc==1 else out-norm(out-np.stack([out[:,0].clip(S[6],S[-7]),np.full(m,mid.mean())],1))*(1-sc)*.7
        SS.append(w(c[:,0],c[:,1],yy+spring(c[:,0])*(1 if yy<.1 else .55)))
    SV=np.concatenate(SS+[w(cen[:1],cen[1:],np.zeros(1))]); i,j=np.meshgrid(np.arange(len(lev)-1),np.arange(m),indexing='ij'); k=lambda i,j:(i*m+j%m).ravel()
    ST=tri(np.stack([k(i,j),k(i,j+1),k(i+1,j+1),k(i+1,j)],1)); jj=np.arange(m)
    ST=np.r_[ST,np.stack([(jj+1)%m,jj,np.full(m,len(lev)*m)],1)]
    # laces across the instep
    LV=[];LT=[];c0=0
    grid=U.reshape(n,19,3)
    for q_ in np.linspace(.46,.70,6):
        z=np.interp(q_,un,np.arange(n)); i0=int(z); pth=grid[i0]*(1-z+i0)+grid[i0+1]*(z-i0); pth=pth[6:13]
        cc=CubicSpline(np.arange(7),pth)(np.linspace(0,6,13)); cc[1:-1,1]+=.018
        p,tt=tube(cc,.026); LV.append(p);LT.append(tt+c0);c0+=len(p)
    return [(U,UT),(SV,ST),(np.concatenate(LV),np.concatenate(LT))]
def rigid(P,sd):
    a,t=J(sd+'Foot'),J(sd+'ToeBase'); f=norm(t-a); k=smooth(-.25,.25,(P-t)@norm(np.array([f[0],0,f[2]])))
    w=np.zeros((len(P),len(BONES))); w[:,BI[sd+'ToeBase']]=k; w[:,BI[sd+'Foot']]=1-k; return sp.csr_matrix(w)
sh=[[shoe(S,s) for s in ('Left','Right')] for S in ALL]
GROUND=[min(x[0][1][0][:,1].min(),x[1][1][0][:,1].min()) for x in sh]
def orient(P,T):   # outward winding
    c=P.mean(0); n=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]); return T if ((P[T[:,0]]-c)*n).sum()>0 else T[:,::-1]
for pi,(nm,mt) in enumerate((('Shoe uppers','shoe'),('Soles','sole'),('Laces','sole'))):
    A,B=sh[0][0][pi],sh[0][1][pi]; Ta,Tb=orient(*A) if pi<2 else A[1],orient(*B) if pi<2 else B[1]
    T=np.r_[Ta,Tb+len(A[0])]; Wm=sp.vstack([rigid(A[0],'Left'),rigid(B[0],'Right')]).tocsr(); geo=[]
    for x in sh: P=np.r_[x[0][pi][0],x[1][pi][0]]; geo.append((P,normals(P,T)))
    p=geo[0][0]; add(nm,mt,geo,T,(p[:,[0,2]]*8)[T],Wm)

# ---------------------------------------------------------------- eyes and lashes
for s in 'lr':
    e=G[f'helper-{s}-eye']; M,F1=compact(I,e[:,:,0]); M,F2,_=subdivide(M,F1,np.zeros((len(e),4,2))); T=tri(F2)
    P=M@BASE; c=(P.max(0)+P.min(0))/2; r=(P.max(0)-P.min(0))[:2].max()/2
    uv=(P[:,:2]-c[:2])/r*.5*np.array([1,-1])+.5; uv[P[:,2]<c[2]]=[.02,.5]
    add(f'Eye {s.upper()}','eye',[(M@S,normals(M@S,T)) for S in ALL],T,uv[T],None,bone='Head')
# ---------------------------------------------------------------- hair
HC=np.array([0,eyeC[1],.25]); mask=lambda n:np.asarray(Image.open(f'{D}/textures/mpfb_{n}.jpg').convert('L'),float)/255
def samp(im,uv): h=im.shape[0]; return map_coordinates(im,[(1-uv[:,1])*(h-1),uv[:,0]*(h-1)],order=1,mode='nearest')
vuv=np.zeros((len(SP),2)); vuv[skinT.ravel()]=skinC.reshape(-1,2)
ear=samp(gaussian_filter(mask('ears'),6),vuv)
az=lambda P:np.degrees(np.arctan2(np.abs(P[:,0]),P[:,2]-HC[2]))
def hairline(P):  # >0 inside the hair
    return P[:,1]-HC[1]-np.interp(az(P),[0,20,38,52,62,74,84,100,118,135,155,180],[.79,.80,.76,.54,.30,-.12,-.12,.22,.20,-.35,-.62,-.66])+.035*noise(P,9)
head=np.where((SP[:,1]>HC[1]-1.2))[0]; tree=cKDTree(SP[head])
hl=hairline(SP)-3*np.clip(ear-.08,0,1)
capf=-(hl-.035); capf[SP[:,1]<HC[1]-1]=1
cM,cT=clip(sp.identity(len(SP),format='csr'),skinT,capf)
cg=[]
for p in skinAll: P=cM@p; n=normals(P,cT); cg.append((P+n*.035,n))
add('Hair base','hair',cg,cT,np.zeros((len(cT),3,2)),None,np.full(cM.shape[0],.5),bone='Head')
def surf(p): # nearest skin point and normal, blended
    d,i=tree.query(p,k=4); w=1/(d+1e-3); w/=w.sum(1,keepdims=True); i=head[i]
    return (SP[i]*w[...,None]).sum(1),norm((SN[i]*w[...,None]).sum(1))
def roots(n,f):
    t=skinT[(f[skinT]>0).all(1)]; a=np.linalg.norm(np.cross(SP[t[:,1]]-SP[t[:,0]],SP[t[:,2]]-SP[t[:,0]]),axis=1)
    k=t[rng.choice(len(t),n,p=a/a.sum())]; b=rng.dirichlet([1,1,1],n); return (SP[k]*b[...,None]).sum(1)
PART=.42
def flow(P,jit):
    top=smooth(.42,.88,P[:,1]-HC[1]-.12*smooth(HC[2],HC[2]-.6,P[:,2]))[:,None]
    side=np.tanh((P[:,0]-PART)/.07); down=np.array([0,-1,-.35])   # combed away from a side parting
    away=norm(np.stack([side,np.zeros(len(P)),np.where(side>0,-.25,-.55)],1))
    return norm(away*top*1.4+down*(1-top)*1.1+jit*.8)
def ribbons(paths,nor,width,taper):
    n,k,_=paths.shape; d=norm(np.gradient(paths,axis=1)); s=norm(np.cross(d,nor)); w=(width[:,None]*taper[None])[...,None]
    P=np.stack([paths-s*w,paths+s*w],2).reshape(-1,3); N=np.repeat(nor.reshape(-1,3),2,0)
    q=np.arange(n)[:,None]*2*k+np.arange(k-1)[None]*2; q=q.ravel()
    return P,N,tri(np.stack([q,q+1,q+3,q+2],1))
f=hl.copy(); f[SP[:,1]<HC[1]-1]=-1
NS=10500; p=roots(NS,f); K=6; top=smooth(.35,.95,p[:,1]-HC[1]); edge=smooth(0,.25,hairline(p))
clump=noise(p,3.2,1); length=(.15+.50*top)*(.75+.5*rng.random(NS))*(.6+.4*edge)
lift=(.045+.17*top*(.7+.5*clump))*(.35+.65*edge)*(.45+.65*rng.random(NS))
jit=rng.normal(0,.13,(NS,3))+np.stack([noise(p,2.6,k) for k in (0,2,3)],1)*.38
pts=[];nrm=[];q=p
for i in range(K):
    b,n=surf(q); t=i/(K-1); h=.01+lift*np.sin(np.pi*min(t*.75+.08,1))
    pts.append(b+n*h[:,None]); nrm.append(n); fl=flow(b,jit); fl=norm(fl-n*(fl*n).sum(1,keepdims=True)); q=b+fl*(length/(K-1))[:,None]
paths=np.stack(pts,1); nr=np.stack(nrm,1); nr=norm(nr+rng.normal(0,.22,(NS,1,3)))
P1,N1,T1=ribbons(paths,nr,.0070*(.7+.7*rng.random(NS)),np.array([.8,1,1,.9,.65,.12]))
sc=np.repeat((.62+.55*rng.random(NS)+.12*clump),K*2)*np.tile(np.repeat(np.linspace(.6,1.1,K),2),NS)
# brows
bp=[];bn=[];bw=[]; front=head[(SN[head,2]>.1)]
ft=cKDTree(SP[front][:,:2])
def onface(x,y):
    d,i=ft.query(np.stack([x,y],1),k=4); w=1/(d+1e-3); w/=w.sum(1,keepdims=True); i=front[i]
    return np.stack([x,y,(SP[i,2]*w).sum(1)],1),norm((SN[i]*w[...,None]).sum(1))
nb=300
for sg in (1,-1):
    u=rng.random(nb); t=rng.random(nb)-.5
    hgt=np.interp(u,[0,.15,.6,1],[.05,.075,.05,.012]); x=eyeC[0]-.165+u*.42; y=eyeC[1]+.165+np.interp(u,[0,.35,.68,1],[0,.045,.062,-.02])+t*hgt
    a=np.interp(u,[0,.2,.7,1],[1.15,.5,.0,-.35])-t*.8+rng.normal(0,.12,nb); ln=.06*(.7+.5*rng.random(nb)); P=[];N=[]
    for i in range(4):
        q_,n_=onface(sg*(x+np.cos(a)*ln*i/3),y+np.sin(a)*ln*i/3); P.append(q_+n_*(.006+.006*np.sin(i))); N.append(n_)
    bp.append(np.stack(P,1)); bn.append(np.stack(N,1))
bp=np.concatenate(bp); bn=np.concatenate(bn)
P2,N2,T2=ribbons(bp,bn,.0026*(.7+.6*rng.random(len(bp))),np.array([.8,1,.8,.15])); c2=np.repeat(.55+.3*rng.random(len(bp)),8)
def carry(P): # morph strands with the skin beneath them
    d,i=tree.query(P,k=6); w=1/(d+.02); w/=w.sum(1,keepdims=True); i=head[i]
    return [P+((s-SP)[i]*w[...,None]).sum(1) for s in skinAll]
lp=[];ln_=[]
for s in 'lr':
    e=np.unique(G[f'helper-{s}-eye'][:,:,0]); c=(BASE[e].max(0)+BASE[e].min(0))/2
    for k,cnt,ln,cv in (('2',54,.062,.022),('1',26,.026,-.006)):
        P=BASE[np.unique(G[f'helper-{s}-eyelashes-{k}'][:,:,0])]; x=np.abs(P[:,0]); d=np.linalg.norm(P-c,axis=1); q=np.linspace(x.min(),x.max(),9); rt=[]
        for lo,hi in zip(q,q[1:]): m=np.where((x>=lo)&(x<=hi))[0]; rt.append(P[m[np.argmin(d[m])]])
        rt=np.array(rt); u=np.sort(rng.random(cnt)*.96+.02); z=np.linspace(0,1,len(rt)); r0=np.stack([np.polyval(np.polyfit(z,rt[:,i],3),u) for i in range(3)],1)
        out=norm(r0-c); sg=1 if s=='l' else -1; fan=(u-.35)*.9+rng.normal(0,.08,cnt)
        dr=norm(np.stack([sg*fan,out[:,1]*.45+(.0 if k=='2' else -.25),np.full(cnt,1.)],1)); L_=ln*(.75+.4*rng.random(cnt))*(.7+.45*u)
        lp.append(np.stack([r0+dr*(L_*t)[:,None]+np.array([0,1,0])*cv*t*t for t in np.linspace(0,1,4)],1)); ln_.append(np.repeat(np.cross(dr,[1.,0,0])[:,None],4,1)*(1 if k=='2' else -1))
lp=np.concatenate(lp); P3,N3,T3_=ribbons(lp,norm(np.concatenate(ln_)),np.full(len(lp),.0015),np.array([1.1,1,.7,.12]))
add('Lashes','lash',[(q,N3) for q in carry(P3)],T3_,np.zeros((len(T3_),3,2)),None,bone='Head')
for nm,P,N,T,c in (('Hair',P1,N1,T1,sc),('Eyebrows',P2,N2,T2,c2)):
    add(nm,'hair',[(q,N) for q in carry(P)],T,np.zeros((len(T),3,2)),None,c,bone='Head')

# ---------------------------------------------------------------- textures
TS=2048
def raster(T,CU,P):
    out=np.zeros((TS,TS,3),np.float32); hit=np.zeros((TS,TS),bool); xy=CU*[TS,-TS]+[0,TS]
    for t,c in zip(T,xy):
        lo=np.maximum(np.floor(c.min(0)).astype(int)-1,0); hi=np.minimum(np.ceil(c.max(0)).astype(int)+2,TS)
        if (hi<=lo).any(): continue
        X,Y=np.meshgrid(np.arange(lo[0],hi[0])+.5,np.arange(lo[1],hi[1])+.5); a,b,d=c
        den=(b[1]-d[1])*(a[0]-d[0])+(d[0]-b[0])*(a[1]-d[1])
        if abs(den)<1e-9: continue
        u=((b[1]-d[1])*(X-d[0])+(d[0]-b[0])*(Y-d[1]))/den; v=((d[1]-a[1])*(X-d[0])+(a[0]-d[0])*(Y-d[1]))/den; w=1-u-v
        m=(u>-.15)&(v>-.15)&(w>-.15); sl=np.s_[lo[1]:hi[1],lo[0]:hi[0]]; q=u[...,None]*P[t[0]]+v[...,None]*P[t[1]]+w[...,None]*P[t[2]]
        inside=(u>=0)&(v>=0)&(w>=0); m&=inside|~hit[sl]; out[sl][m]=q[m]; hit[sl]|=inside
    return out,hit
uvF,hit=raster(tri(F1:=F[fm]),np.concatenate([C[fm][:,[0,1,2]],C[fm][:,[0,2,3]]]),BASE)
Q=uvF.reshape(-1,3); nz=lambda f,k=0:noise(Q,f,k).reshape(TS,TS)
blob=lambda c,r:np.exp(-((uvF-np.array(c))**2/np.array(r)**2).sum(-1))
lips,ears_,nails=[gaussian_filter(mask(n),s) for n,s in (('lips',2.5),('ears',8),('fingernails',1.5))]
ex,ey,ez=eyeC; nose=SP[head][np.argmax(SP[head][:,2])]
fc=np.zeros((TS,TS))
for s in (1,-1):
    fc+=.55*blob([s*(ex+.08),ey-.42,ez+.05],[.26,.22,.5])
    for b in ('HandIndex2','HandMiddle2','HandRing2','HandPinky2','HandIndex1','HandMiddle1','HandRing1','HandPinky1'): fc+=.35*blob(J(('Left' if s>0 else 'Right')+b),[.1]*3)
    fc+=.3*blob(J(('Left' if s>0 else 'Right')+'ForeArm'),[.4]*3)
fc+=.7*blob(nose,[.17,.16,.3])+.5*ears_
fc=np.clip(fc+.12*nz(2)+.10*nz(6,1),0,1)
col=np.ones((TS,TS,3))*[.93,.825,.755]
mul=lambda a,c:col.__imul__(1-a[...,None]*(1-np.array(c)))
mul(fc,[.985,.87,.84]); mul(np.clip(lips,0,1)*.85,[.84,.65,.64]); mul(np.clip(nails,0,1)*.6,[1.0,.93,.92])
sock=sum(blob([s*ex,ey-.14,ez+.1],[.2,.09,.3])+.6*blob([s*(ex-.03),ey+.09,ez+.1],[.2,.07,.3]) for s in (1,-1)); mul(np.clip(sock,0,1),[.93,.86,.87])
col*=(1+.022*nz(1.3,2)+.02*nz(9,3)+.022*nz(26,1))[...,None]
fr=np.clip(nz(17,2)*nz(23,3)-.42,0,1)*3; mul(np.clip(fr,0,1)*.35,[.82,.70,.62])
pores=nz(40)*.5+nz(75,1)*.6+nz(20,2)*.35; lipv=lips*np.sin(uvF[...,0]*260+nz(12)*2)*.18
hgt=gaussian_filter(pores*(1-lips)*(1-nails)+lipv,.7)
def nmap(h,s):
    gy,gx=np.gradient(h); n=norm(np.dstack([-gx*s,gy*s,np.ones_like(h)])); return ((n*.5+.5)*255).round().astype(np.uint8)
bg=col[hit].mean(0); col[~hit]=np.where((uvF[~hit]!=0).any(1,keepdims=True),col[~hit],bg)
def enc(a,fmt='JPEG',**k): b=io.BytesIO(); Image.fromarray(a).save(b,fmt,**k); return b.getvalue(),'image/'+fmt.lower()
IMG={'skin':enc((np.clip(col,0,1)*255).astype(np.uint8),quality=90),'skinN':enc(np.where(hit[...,None],nmap(hgt,.4),np.uint8([128,128,255])),quality=88)}
X,Y=np.meshgrid(np.linspace(-1,1,512),np.linspace(-1,1,512)); r=np.hypot(X,Y); a=np.arctan2(Y,X); ir=.46
fib=gaussian_filter(rng.random((512,512)),[1.2,9],mode='wrap'); fib=(fib-fib.mean())/fib.std()
fb=map_coordinates(fib,[(a/(2*np.pi)%1)*511,np.clip(r/ir,0,1)*511],order=1)
iris=np.array([.27,.17,.10])*(1+.28*fb)[...,None]; iris=iris*(1-.5*smooth(.7,1,r/ir))[...,None]+np.array([.10,.05,.01])*np.exp(-((r/ir-.5)/.16)**2)[...,None]
scl=np.array([.90,.875,.85])*(1-.22*smooth(.45,1,r))[...,None]; scl=scl*np.stack([1+0*r,1-.12*smooth(.55,1,r),1-.14*smooth(.55,1,r)],-1)
k=smooth(ir-.03,ir+.03,r)[...,None]; eye=iris*(1-k)+scl*k; eye*=(1-.55*np.exp(-((r-ir)/.03)**2))[...,None]; pk=smooth(ir*.36,ir*.42,r)[...,None]; eye=eye*pk+.012*(1-pk)
eye*=(1-.45*smooth(.02,-.55,Y))[...,None]
IMG['eye']=enc((np.clip(eye,0,1)*255).astype(np.uint8),quality=93)
wx,wy=np.meshgrid(np.arange(256),np.arange(256)); kn=np.abs(np.sin(wx*np.pi/16))*.9+.5*np.sin(wy*2*np.pi/16+np.abs((wx%16)-8)*.6)
IMG['knit']=enc(nmap(gaussian_filter(kn+.25*rng.random((256,256)),.8,mode='wrap'),.5),quality=90)

# ---------------------------------------------------------------- animation (authored as world-space joint turns)
pidx=[BI.get(par[b],-1) for b in BONES]
rx,ry,rz=[lambda d,a=a:R.from_euler(a,d,degrees=True) for a in 'xyz']
ID=R.identity()
def arc(a,b):  # shortest turn taking direction a to b
    a,b=norm(np.asarray(a,float)),norm(np.asarray(b,float)); c=np.cross(a,b); n=np.linalg.norm(c)
    return ID if n<1e-9 else R.from_rotvec(c/n*np.arctan2(n,a@b))
SEG={(s,k):J(s+b)-J(s+a) for s in ('Left','Right') for k,a,b in (('u','Arm','ForeArm'),('f','ForeArm','Hand'),('h','Hand','HandMiddle1'))}
def arm(sd,u,f,h,roll=0):  # aim upper arm, forearm, hand; +x is outwards, roll twists the palm inwards
    sg=1 if sd=='Left' else -1; m=lambda v:np.array(v,float)*[sg,1,1]
    A=arc(SEG[sd,'u'],m(u))*ID; F=arc(A.apply(SEG[sd,'f']),m(f))*A
    F=R.from_rotvec(norm(m(f))*np.radians(roll*sg*.6))*F; H=R.from_rotvec(norm(m(h))*np.radians(roll*sg*.4))*arc(F.apply(SEG[sd,'h']),m(h))*F
    return A,F,H
def slerp(a,b,q): return a*R.from_rotvec((a.inv()*b).as_rotvec()*q)
dirv=lambda fwd,out:np.array([np.sin(np.radians(out)),-np.cos(np.radians(fwd))*np.cos(np.radians(out)),np.sin(np.radians(fwd))*np.cos(np.radians(out))])
def curl(sd,deg,L):
    for fn in ('Index','Middle','Ring','Pinky'):
        a,b=J(sd+'Hand'+fn+'1'),J(sd+'Hand'+fn+'2'); d=norm(b-a); ac=norm(J(sd+'HandPinky1')-J(sd+'HandIndex1'))
        th=J(sd+'HandThumb3')-J(sd+'HandIndex1'); n=np.cross(d,ac); n*=np.sign(n@th) or 1; ax=norm(np.cross(d,n))
        k={'Index':.8,'Middle':1,'Ring':1.1,'Pinky':1.15}[fn]
        for i,m in ((1,.8),(2,1.1),(3,.8)): L[f'{sd}Hand{fn}{i}']=R.from_rotvec(ax*np.radians(deg*k*m))
def fk(Gm,Lm,hips):
    n=len(BONES); g=[None]*n; loc=[None]*n; pos=np.zeros((n,3))
    for i,b in enumerate(BONES):
        pr=pidx[i]; pg=g[pr] if pr>=0 else ID
        if b in Gm: g[i]=Gm[b]; loc[i]=pg.inv()*g[i]
        else: loc[i]=Lm.get(b,ID); g[i]=pg*loc[i]
        pos[i]=hips if pr<0 else pos[pr]+pg.apply(JB[i]-JB[pr])
    return g,loc,pos
def soles(sd): P=sh[0][0 if sd=='Left' else 1][1][0]; return P[P[:,1]<P[:,1].min()+.12]
SOLE={s:soles(s) for s in ('Left','Right')}
def lowest(g,pos):
    m=9e9
    for s in SOLE:
        P=SOLE[s]; t=JB[BI[s+'ToeBase']]; f=P[:,2]>t[2]+.1
        for sel,b in ((~f,s+'Foot'),(f,s+'ToeBase')): m=min(m,(pos[BI[b]]+g[BI[b]].apply(P[sel]-JB[BI[b]]))[:,1].min())
    return m
def leg_ik(Gm,hips,pel,spread=0):
    for s in ('Left','Right'):
        i=BI[s+'UpLeg']; h=hips+pel.apply(JB[i]-JB[0]); k,a=J(s+'Leg'),J(s+'Foot'); u0=k-JB[i]; l0=a-k; L1,L2=np.linalg.norm(u0),np.linalg.norm(l0)
        sg=1 if s=='Left' else -1; tgt=a+np.array([sg*spread,0,0]); d=tgt-h; D_=min(np.linalg.norm(d),(L1+L2)*.9995); d=norm(d)
        fw=norm(np.array([sg*(.12+spread*.35),0,1.])); fw=norm(fw-d*(fw@d)); c=(L1**2+D_**2-L2**2)/(2*L1*D_); kn=h+d*L1*c+fw*L1*np.sqrt(max(0,1-c*c))
        side=norm(np.cross(-d,fw)); s0=np.array([1.,0,0])
        def fr(v,x): y=norm(-v); x=norm(x-y*(x@y)); return np.stack([x,y,np.cross(x,y)],1)
        Gm[s+'UpLeg']=R.from_matrix(fr(kn-h,side)@fr(u0,s0).T); Gm[s+'Leg']=R.from_matrix(fr(tgt-kn,side)@fr(l0,s0).T); Gm[s+'Foot']=ry(sg*spread*9); Gm[s+'ToeBase']=Gm[s+'Foot']
WAVE_ROLL=0
def idle(p,wave=0.,squat=0.):
    w=2*np.pi*p; br=np.sin(3*w); sw=np.sin(w); L={}; hips=JB[0]+np.array([.13*sw,-.07-.03*np.cos(2*w)-3.3*squat,-1.35*squat])
    pel=rz(-1.0*sw)*ry(1.2*np.sin(w+.6))*rx(26*squat); Gm={'Hips':pel}
    Gm['Spine']=rz(.6*sw)*rx(.4+28*squat); Gm['Spine1']=rz(1.0*sw)*rx(-.6-.5*br+27*squat); Gm['Spine2']=rz(.7*sw)*ry(.8*np.sin(w+1))*rx(-1-.9*br+24*squat)
    Gm['Neck']=ry(2*np.sin(w+1.4))*rx(3+8*squat); Gm['Head']=ry(5*np.sin(w+1.8)+2*np.sin(2*w)-6*wave)*rx(1+1.2*np.sin(2*w+.5)+2*squat)*rz(3*wave)
    for s,sg in (('Left',1),('Right',-1)):
        k=squat; A,F_,H=arm(s,dirv(-3+82*k,11+.7*br-3*k),dirv(13+1.5*np.sin(w+sg)+72*k,2-9*k),dirv(16+70*k,-3-6*k),10); c=17+18*k
        if s=='Right' and wave>0:
            o=np.sin(p*2*np.pi*5); o2=np.sin(p*2*np.pi*5-.6); up_=lambda t,z:np.array([np.sin(np.radians(t)),np.cos(np.radians(t)),z])
            B=arm(s,dirv(14,72),up_(12+17*o,.22),up_(12+27*o2,.12),WAVE_ROLL)
            A0=slerp(A,B[0],wave); F_=A0*slerp(A.inv()*F_,B[0].inv()*B[1],wave); H=F_*slerp(arm(s,dirv(-3,11),dirv(13,2),dirv(16,-3),10)[1].inv()*arm(s,dirv(-3,11),dirv(13,2),dirv(16,-3),10)[2],B[1].inv()*B[2],wave); A=A0; c=17*(1-wave)+4
        L[s+'Shoulder']=rz(sg*(-7+7*squat+.8*br+(9*wave if s=='Right' else 0)*1)); Gm[s+'Arm']=A; Gm[s+'ForeArm']=F_; Gm[s+'Hand']=H; curl(s,c,L)
    leg_ik(Gm,hips,pel,.42*smooth(0,1,1.) if squat_mode else 0); return Gm,L,hips
squat_mode=False
per=lambda xs,ys:CubicSpline(np.r_[xs,1+xs[0]],np.r_[ys,ys[0]],bc_type='periodic')
hipc=per([0,.12,.3,.5,.62,.75,.88],[27,22,6,-11,-6,16,28]); knee=per([0,.13,.3,.42,.52,.62,.72,.84,.95],[4,15,7,6,14,40,59,34,5])
foot=per([0,.08,.2,.38,.48,.6,.7,.82,.93],[-18,-2,0,2,14,48,42,8,-14]); toe=per([0,.1,.38,.5,.6,.7,.85],[0,0,0,-16,-26,-6,0])
def gait(p):
    w=2*np.pi*p; pel=ry(-5*np.cos(w))*rz(-3*np.sin(w+.35))*rx(3); Gm={'Hips':pel}; L={}
    Gm['Spine']=ry(-2*np.cos(w))*rz(-1*np.sin(w))*rx(3); Gm['Spine1']=ry(2*np.cos(w))*rx(3); Gm['Spine2']=ry(6*np.cos(w))*rz(1*np.sin(w))*rx(2.5)
    Gm['Neck']=ry(2*np.cos(w))*rx(4); Gm['Head']=rx(1+.8*np.sin(2*w))
    for s,sg,o in (('Left',1,0),('Right',-1,.5)):
        q=(p+o)%1; h,k,f,t=[float(c(q)) for c in (hipc,knee,foot,toe)]
        Gm[s+'UpLeg']=rx(-h)*rz(-sg*2.2); Gm[s+'Leg']=rx(k-h)*rz(-sg*1.6); Gm[s+'Foot']=rx(f)*ry(sg*3); Gm[s+'ToeBase']=rx(f+t)*ry(sg*3)
        L[s+'Shoulder']=rz(-7*sg); c=np.cos(2*np.pi*q); sw=24*c-2; el=20+11*max(-c,-.6)
        Gm[s+'Arm'],Gm[s+'ForeArm'],Gm[s+'Hand']=arm(s,dirv(-sw,10),dirv(el-sw,-1),dirv(el-sw+3,-4),10); curl(s,24,L)
    hips=JB[0]+np.array([.18*np.sin(w),0,0]); g,_,pos=fk(Gm,L,hips); hips[1]+=GROUND[0]-lowest(g,pos); return Gm,L,hips
def clipd(fn,dur,fps=30):
    n=int(dur*fps); H=[];Q=[]
    for i in range(n+1):
        Gm,L,h=fn((i%n)/n if True else 0); _,loc,_=fk(Gm,L,h); H.append(h); Q.append([l.as_quat() for l in loc])
    Q=np.array(Q); H=np.array(H)
    for i in range(1,len(Q)): f=(Q[i]*Q[i-1]).sum(1)<0; Q[i][f]*=-1
    if fn is gait: H[:,1]=np.r_[gaussian_filter(H[:-1,1],1.2,mode='wrap'),0]; H[-1,1]=H[0,1]
    return np.arange(n+1)/fps,H,Q
env=lambda p:float(smooth(0,.16,p)*smooth(1,.84,p))
ANIM={'Idle':clipd(idle,9),'Walk':clipd(gait,1.1),'Wave':clipd(lambda p:idle(p,wave=env(p)),4)}
squat_mode=True; ANIM['Squat']=clipd(lambda p:idle(p,squat=(.5-.5*np.cos(2*np.pi*p))**1.0),3.2)

# ---------------------------------------------------------------- GLB
buf=bytearray(); views=[]; acc=[]
def view(b,target=None):
    while len(buf)%4: buf.append(0)
    v=dict(buffer=0,byteOffset=len(buf),byteLength=len(b)); 
    if target: v['target']=target
    buf.extend(b); views.append(v); return len(views)-1
TY={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4',16:'MAT4'}; CT={'f':5126,'H':5123,'I':5125,'B':5121}
def accessor(a,ch,target=None,mm=False,normd=False):
    a=np.asarray(a); k=1 if a.ndim==1 else a.shape[1]; a=a.astype({'f':'<f4','H':'<u2','I':'<u4','B':'u1'}[ch])
    d=dict(bufferView=view(a.tobytes(),target),componentType=CT[ch],count=len(a),type=TY[k])
    if mm: d['min']=np.atleast_1d(a.min(0)).tolist(); d['max']=np.atleast_1d(a.max(0)).tolist()
    if normd: d['normalized']=True
    acc.append(d); return len(acc)-1
def delta(a,mm):
    a=a.astype('<f4'); ix=np.where(np.abs(a).max(1)>(2e-6 if mm else 2e-3))[0]
    if len(ix)>.7*len(a): return accessor(a,'f',34962,mm)
    if not len(ix): ix=np.array([0])
    v=a[ix]; z=len(ix)<len(a)
    d=dict(componentType=5126,count=len(a),type='VEC3',sparse=dict(count=len(ix),indices=dict(bufferView=view(ix.astype('<u4').tobytes()),componentType=5125),values=dict(bufferView=view(v.tobytes()))))
    if mm: d['min']=np.minimum(v.min(0),0 if z else 9e9).tolist(); d['max']=np.maximum(v.max(0),0 if z else -9e9).tolist()
    acc.append(d); return len(acc)-1
texs=list(IMG); tx=lambda n,**k:dict(index=texs.index(n),**k)
def mat(n,c,r,**k):
    p=dict(baseColorFactor=c+[1],roughnessFactor=r,metallicFactor=0); e=k.pop('tex',None)
    if e: p['baseColorTexture']=tx(e)
    return dict(name=n,pbrMetallicRoughness=p,**k)
MATS=[mat('skin',[1,1,1],.52,tex='skin',normalTexture=tx('skinN',scale=.8)),mat('shirt',[.80,.78,.74],.92,doubleSided=True,normalTexture=tx('knit',scale=.35)),mat('trousers',[.035,.045,.07],.88,normalTexture=tx('knit',scale=.3)),
 mat('shoe',[.55,.09,.05],.6),mat('sole',[.85,.84,.80],.7),mat('eye',[1,1,1],.12,tex='eye'),mat('lash',[.012,.009,.008],.7,doubleSided=True),mat('hair',[.07,.04,.025],.5,doubleSided=True)]
MI={m['name']:i for i,m in enumerate(MATS)}
S=.1; JJ=[joint_pos(P)-[0,g,0] for P,g in zip(ALL,GROUND)]
nodes=[]; 
for i,b in enumerate(BONES):
    o=JJ[0][i]-(JJ[0][pidx[i]] if pidx[i]>=0 else 0); nodes.append(dict(name=b,translation=(o*S).tolist(),children=[k for k in range(len(BONES)) if pidx[k]==i]))
ibm=np.tile(np.eye(4),(len(BONES),1,1)); ibm[:,3,:3]=-JJ[0]*S
skin=dict(joints=list(range(len(BONES))),skeleton=0,inverseBindMatrices=accessor(ibm.reshape(-1,16),'f'),name='Skeleton')
meshes=[]; top=[0]; tris=0; hb=BI['Head']
for p in parts:
    org=[JJ[i][hb]+[0,GROUND[i],0] if p['bone'] else np.array([0,GROUND[i],0]) for i in range(len(ALL))]
    P=[(g[0]-o)*S for g,o in zip(p['geo'],org)]; N=[g[1] for g in p['geo']]
    at=dict(POSITION=accessor(P[0],'f',34962,True),NORMAL=accessor(N[0],'f',34962),TEXCOORD_0=accessor(p['uv']*[1,-1]+[0,1] if p['mat']=='skin' else p['uv'],'f',34962))
    if p['col'] is not None: at['COLOR_0']=accessor(np.repeat((np.clip(p['col'],0,1)[:,None]*255).round(),4,1)*[1,1,1,0]+[0,0,0,255],'B',34962,normd=True)
    if p['W'] is not None:
        w=p['W'].toarray(); ix=np.argsort(-w,1)[:,:4]; ww=np.take_along_axis(w,ix,1); assert ww.sum(1).min()>.1,p['name']; ww/=ww.sum(1,keepdims=True); ix[ww==0]=0
        at['JOINTS_0']=accessor(ix,'B',34962); at['WEIGHTS_0']=accessor(ww,'f',34962)
    flat=p['name'] in ('Hair','Eyebrows','Hair base','Lashes')
    tg=[dict(POSITION=delta(P[i]-P[0],True),**({} if flat else dict(NORMAL=delta(N[i]-N[0],False)))) for i in range(1,len(ALL))]
    meshes.append(dict(name=p['name'],primitives=[dict(attributes=at,indices=accessor(p['T'].ravel(),'I',34963),material=MI[p['mat']],targets=tg)],weights=[0]*len(NAMES),extras=dict(targetNames=NAMES)))
    nd=dict(name=p['name'],mesh=len(meshes)-1); nodes.append(nd); tris+=len(p['T'])
    if p['W'] is not None: nd['skin']=0; top.append(len(nodes)-1)
    else: nodes[hb]['children'].append(len(nodes)-1)
for n in nodes:
    if n.get('children')==[]: del n['children']
anims=[]
for nm,(t,H,Q) in ANIM.items():
    ti=accessor(t,'f',mm=True); s_=[dict(input=ti,output=accessor((H-[0,GROUND[0],0])*S,'f'))]; ch=[dict(sampler=0,target=dict(node=0,path='translation'))]
    for i in range(len(BONES)): s_.append(dict(input=ti,output=accessor(Q[:,i],'f'))); ch.append(dict(sampler=i+1,target=dict(node=i,path='rotation')))
    anims.append(dict(name=nm,samplers=s_,channels=ch))
ims=[dict(bufferView=view(b),mimeType=m,name=n) for n,(b,m) in IMG.items()]
nodes.append(dict(name='Human',children=top,extras=dict(bones=BONES,parents=pidx,joints=np.round(JJ[0]*S,5).tolist(),jointDelta={n:np.round((JJ[i+1]-JJ[0])*S,5).tolist() for i,n in enumerate(NAMES)})))
js=dict(asset=dict(version='2.0',generator='build_human.py'),scene=0,scenes=[dict(nodes=[len(nodes)-1])],nodes=nodes,meshes=meshes,materials=MATS,skins=[skin],animations=anims,textures=[dict(source=i,sampler=0) for i in range(len(texs))],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],images=ims,accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(buf))])
while len(buf)%4: buf.append(0)
js['buffers'][0]['byteLength']=len(buf); jb=json.dumps(js,separators=(',',':')).encode(); jb+=b' '*(-len(jb)%4)
out=f'{HERE}/site/human.glb'
with open(out,'wb') as f:
    f.write(struct.pack('<4sII',b'glTF',2,28+len(jb)+len(buf))); f.write(struct.pack('<I4s',len(jb),b'JSON')+jb); f.write(struct.pack('<I4s',len(buf),b'BIN\0')+buf)
allp=np.concatenate([p['geo'][0][0] for p in parts]); print('height m',round((allp[:,1].max()-GROUND[0])*S,3),'tris',tris,'MB',round(os.path.getsize(out)/1e6,1),{p['name']:len(p['uv']) for p in parts})
