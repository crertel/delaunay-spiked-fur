"""Build meshes/*.json for the page: geometry, UVs, fur flow, markings and the natural coat. Run: python tools/meshes/build.py"""
import numpy as np, fast_simplification, trimesh, zlib, base64, json, os
from pathlib import Path
OUT=Path(__file__).resolve().parents[2]/'meshes'
from sculpt import *
from unwrap import unwrap
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
mix=lambda a,b,t:a+(b-a)*(t[:,None] if np.ndim(a)>1 or np.ndim(b)>1 or (np.ndim(a)==1 and len(np.shape(a))==1 and np.size(a)==3 and np.ndim(t)==1) else t)
class Fur:
    """Per-vertex grooming: each .set() blends a region toward new values by weight w."""
    def __init__(s,n): s.n=n; s.c=np.zeros((n,4)); s.g=np.zeros((n,3)); s.m=np.zeros(n); s.f=np.zeros(n)
    def set(s,w,ctl=None,g=None,mark=None,fine=None):
        w=np.clip(np.broadcast_to(w,(s.n,)),0,1)[:,None]
        if ctl is not None: s.c+=(np.asarray(ctl,float)-s.c)*w
        if g is not None: s.g+=(np.broadcast_to(np.asarray(g,float),(s.n,3))-s.g)*w
        if mark is not None: s.m+=((np.broadcast_to(mark,(s.n,))-s.m)[:,None]*w)[:,0]
        if fine is not None: s.f+=((np.broadcast_to(fine,(s.n,))-s.f)[:,None]*w)[:,0]
ball=lambda q,c,r0,r1:1-ss(r0,r1,np.linalg.norm(q-np.array(c),axis=1))
def side(g,x): g=np.broadcast_to(np.asarray(g,float),(len(x),3)).copy(); g[:,0]*=np.sign(x); return g
def surf(f,P,n=12):
    P=np.array(P,np.float32)
    for _ in range(n): P=P-normal(f,P)*f(P)[:,None]
    return P
def tubemesh(P,r,k=6):
    P=np.array(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; u=np.cross(T,[.31,.2,.93]); u/=np.linalg.norm(u,axis=1)[:,None]; w=np.cross(T,u); r=np.broadcast_to(r,(len(P),))
    a=np.arange(k)/k*2*np.pi; N=(u[:,None]*np.cos(a)[None,:,None]+w[:,None]*np.sin(a)[None,:,None]); V=P[:,None]+N*r[:,None,None]
    F=[]
    for i in range(len(P)-1):
        for j in range(k): a0,b0=i*k+j,i*k+(j+1)%k; F+=[(a0,b0,a0+k),(b0,b0+k,a0+k)]
    return V.reshape(-1,3),np.array(F),N.reshape(-1,3)
def eyes(c,r,out):
    s=trimesh.creation.icosphere(3,1.0); V,F=s.vertices,s.faces; P=[]
    for sx in(1,-1):
        f=np.array([sx*out,.02,1.]); f/=np.linalg.norm(f); x=np.cross([0,1,0],f); x/=np.linalg.norm(x); y=np.cross(f,x); keep=(V[F]@f).mean(1)>-.25
        P.append((V*r+np.array([sx*c[0],c[1],c[2]]),F[keep],V,np.stack([V@x,V@y],1)*.5+.5,1))
    return P
def sdfpart(f,lo,hi,n,tris,mat):
    V,F=march(f,lo,hi,n); V,F=fast_simplification.simplify(V.astype(np.float32),F.astype(np.int32),target_count=tris); return(V,F,normal(f,V),np.zeros((len(V),2)),mat)
def mirtube(path,f,r,sink,mat,n=26):
    P=surf(f,spline(path,n)); N=normal(f,P); P=P-N*sink; out=[]
    for sx in(1,-1): V,F,NN=tubemesh(P*[sx,1,1],r); out.append((V,F,NN,np.zeros((len(V),2)),mat))
    return out,P
def neartube(q,P): from scipy.spatial import cKDTree; return cKDTree(P).query(q)[0]

def groom_wolf(p,n,mouth):
    q=mir(p); x,y,z=q.T; F=Fur(len(p)); X=p[:,0]
    F.set(1,(.13,.52,2.4,.40),side((.12,-1.15,.10),X),0)                                                  # neck and shoulders
    F.set(ss(.0,-.35,z)*ss(-.3,.1,y),(.12,.40,2.2,.35),side((.1,-.95,-.45),X))                             # nape
    skull=ss(-.02,.20,y); F.set(skull,(.055,.13,2.6,.05),side((.18,.10,-1.25),X))                          # skull
    F.set(ball(q,(.44,-.10,.00),.16,.42),(.11,.56,1.7,.22),side((.85,-.62,-.62),X))                        # cheek ruff
    F.set(ball(q,(.22,.10,.40),.12,.30),(.030,.02,3,.0),side((.55,-.05,-1.1),X),None,.7)                    # around the eyes
    mz=ss(.24,.44,z)*ss(-.42,-.28,y); F.set(mz,(.022,.004,3,.0),side((.25,-.10,-1.5),X),None,1)            # muzzle
    F.set(ss(.62,.85,z)*ss(-.42,-.28,y),(.013,.0,3,.0))
    e,u,h=ear(q.astype(np.float32),(.275,.43,-.12),(.46,.97,-.09),.215,.090,(.42,.05,1),.02)
    on=(1-ss(.0,.03,e))*ss(.03,.13,u[:,1]); up=np.array([.185,.54,.03]); up/=np.linalg.norm(up); F.set(on,(.030,.02,3,0),side(up*1.5,X),None,.8)
    F.set(on*ss(.50,.88,h),(.045,.09,1.6,0),None,None,.1)                                                  # ear-tip tuft
    F.set(ball(q,(.27,-.27,.10),.08,.24),(.085,.34,1.8,.12),side((.40,-.42,-1.15),X),None,.1)              # jaw corner fringe
    lean=np.array([.42,.05,1.]); lean/=np.linalg.norm(lean); nn=n.copy(); nn[:,0]*=np.sign(X); inn=on*ss(-.35,.25,nn@lean)*(1-ss(.62,.95,h))
    F.set(inn*(1-ss(.10,.17,np.abs(u[:,0]))),(.05,.16,1.4,.0),side(up*1.0+lean*.35,X)-side(np.array([1,0,0]),X)*(u[:,0]*3)[:,None],None,.4)
    # markings: dark cap, bridge, nape and ear backs; pale muzzle sides, cheeks, brows and bib
    F.set(1,mark=-.05); F.set(ss(.05,-.30,z)*ss(-.9,-.2,y),mark=-.5); F.set(skull*(1-ss(.16,.34,x)*ss(.1,.3,z)),mark=-.55)
    F.set(ss(.10,.0,y)*ss(-.18,.12,z),mark=.75); F.set(ball(q,(.42,-.12,.05),.12,.36),mark=.55); F.set(ss(-.35,-.55,y)*ss(.0,.2,z)*(1-ss(.18,.42,x)),mark=.95)
    F.set(mz,mark=.85); F.set(mz*ss(.02,.09,y)*(1-ss(.07,.15,x)),mark=-.45); F.set(ball(q,(.20,.33,.35),.05,.11),mark=.6); F.set(ball(q,(.2,.19,.40),.09,.125),mark=-.9)
    F.set(on*(1-inn),mark=-.65); F.set(inn,mark=.7); F.set(on*ss(.75,.95,h),mark=-1)
    dm=neartube(q,mouth); F.set(1-ss(.012,.03,dm),(.004,.0,3,0),mark=-.8)
    dens=1+2.2*F.f; dens*=(np.linalg.norm(q-WE,axis=1)>WER+.012)*(wolf_nose(p.astype(np.float32))>.004)*~((n[:,1]<-.7)&(y<-1.05)); return F,dens
def groom_cat(p,n,mouth):
    q=mir(p); x,y,z=q.T; F=Fur(len(p)); X=p[:,0]
    F.set(1,(.055,.16,2.6,.15),side((.15,-.95,-.55),X),0)
    F.set(ss(.25,.05,y)*ss(.02,.22,z)*ss(-.55,-.25,y),(.085,.34,2.2,.32),side((.10,-1.15,.0),X))              # bib
    F.set(ss(-.25,-.5,y)*ss(.14,.26,z)*(1-ss(.24,.30,x)),(.032,.03,3,.05),side((0,-1.3,.0),X),None,.5)        # forelegs
    F.set(ss(-.84,-.92,y)*ss(.2,.32,z),(.022,.01,3,0),side((0,-.4,1.1),X),None,.8)                             # paws
    head=ss(.12,.30,y); F.set(head,(.040,.05,2.8,.0),side((.30,.10,-1.2),X),None,.75)
    F.set(ball(q,(.37,.40,.12),.08,.26),(.07,.24,1.8,.12),side((.8,-.55,-.7),X))                               # cheeks
    F.set(head*ss(.28,.40,z),(.018,.004,3,0),side((.5,.18,-1.3),X),None,1)                                     # face
    e,u,h=ear(q.astype(np.float32),(.215,.71,.08),(.315,1.10,.06),.185,.075,(.30,.05,1),.02)
    on=(1-ss(.0,.03,e))*ss(.02,.10,u[:,1]); up=np.array([.10,.39,-.02]); up/=np.linalg.norm(up); F.set(on,(.022,.01,3,0),side(up*1.5,X),None,.9)
    F.set(on*ss(.55,.90,h),(.035,.08,1.5,0),None,None,.1)
    lean=np.array([.30,.05,1.]); lean/=np.linalg.norm(lean); nn=n.copy(); nn[:,0]*=np.sign(X); inn=on*ss(-.35,.25,nn@lean)*(1-ss(.6,.95,h))
    F.set(inn*(1-ss(.08,.14,np.abs(u[:,0]))),(.035,.14,1.3,0),side(up*.9+lean*.4,X)-side(np.array([1,0,0]),X)*(u[:,0]*3)[:,None],None,.4)
    from scipy.spatial import cKDTree
    dt,ti=cKDTree(TAIL).query(p); T=np.gradient(TAIL,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; tail=(1-ss(.0,.05,dt-TR[ti]))*ss(1,4,ti.astype(float))
    F.set(tail,(.075,.26,2.0,.12),T[ti]*1.15,None,0)
    F.set(tail*ss(19,25,ti.astype(float)),(.10,.42,1.6,.04))
    # tabby
    st=lambda v:ss(.15,.6,np.sin(v)); F.set(1,mark=-.02)
    F.set(st((y+.35*np.abs(z+.1))*21+1.5*np.sin(x*5))*ss(.12,.24,np.hypot(x,np.minimum(z-.1,0)))*ss(.25,.1,y)*ss(.30,.12,z),mark=-.75)
    F.set(ss(.12,.02,x)*ss(.0,-.2,z)*ss(.3,.1,y),mark=-.85); F.set(head*st(x*34+1.6)*ss(.62,.70,y)*(1-ss(.20,.26,x)),mark=-.7)
    F.set(head*st((y-.1*x)*38)*ss(.26,.33,x)*ss(.3,.36,y)*(1-ss(.58,.66,y)),mark=-.6)
    F.set(st((y)*30)*ss(-.3,-.42,y)*ss(.14,.26,z)*(1-ss(.24,.30,x))*ss(-.9,-.8,y),mark=-.5); F.set(tail,mark=np.where(np.sin(ti*1.15)>.1,-.8,-.0)); F.set(tail*ss(21,24,ti.astype(float)),mark=-.95)
    F.set(ss(.28,.1,y)*ss(.10,.28,z)*ss(-.6,-.3,y)*(1-ss(.12,.26,x)),mark=.95); F.set(ss(-.80,-.90,y)*ss(.22,.34,z)*(1-tail),mark=.95)
    F.set(head*ball(q,(.05,.35,.44),.09,.17),mark=.95); F.set(ball(q,(.17,.51,.42),.105,.14),mark=.45); F.set(on*(1-inn),mark=-.45); F.set(inn,mark=.6)
    dm=neartube(q,mouth); F.set(1-ss(.006,.016,dm),(.003,.0,3,0))
    dens=1+2.4*F.f; dens*=(np.linalg.norm(q-CE,axis=1)>CER+.010)*(cat_nose(p.astype(np.float32))>.003)*~((n[:,1]<-.7)&(y<-1.0)); return F,dens
def groom_tetra(p,n,_):
    F=Fur(len(p)); F.set(1,(.08,.50,3.2,.22),mark=0); return F,np.ones(len(p))

def tetragrid(f,n):
    V=[];F=[];lab=[]
    for k in range(4):
        a,b,c=[TV[j]*.80 for j in range(4) if j!=k]; o=len(V); ix={}
        for i in range(n+1):
            for j in range(n+1-i): ix[i,j]=o+len(ix); u,v=i/n,j/n; V.append(a*(1-u-v)+b*u+c*v)
        for i in range(n):
            for j in range(n-i):
                F.append((ix[i,j],ix[i+1,j],ix[i,j+1])); lab.append(k)
                if i+j<n-1: F.append((ix[i+1,j],ix[i+1,j+1],ix[i,j+1])); lab.append(k)
    return surf(f,np.array(V),40),np.array(F),np.array(lab)
def build(name,f,lo,hi,res,tris,groom,parts,mouth,meta):
    if name=='tetra': V,F,lab=tetragrid(f,30)
    else: V,F=march(f,lo,hi,res); V,F=fast_simplification.simplify(V.astype(np.float32),F.astype(np.int32),target_count=tris)
    for _ in range(0 if name=='tetra' else 3): V=(V-normal(f,V)*f(V.astype(np.float32))[:,None]).astype(np.float32)
    if name!='tetra': m=trimesh.Trimesh(V,F,process=True); m=max(m.split(only_watertight=False),key=lambda a:len(a.faces)); V,F=np.asarray(m.vertices),np.asarray(m.faces); lab=None
    N=normal(f,V)
    if (np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])*N[F].sum(1)).sum()<0: F=F[:,::-1]
    vm,F2,uv,charts,worst,sc=unwrap(V,F,labels=lab,**(dict(k0=12,kmax=24,limit=2.3) if name=='wolf' else dict(k0=16,kmax=28,limit=2.3) if name=='cat' else {}))
    V2,N2=V[vm],N[vm]; G,dens=groom(V2,N2,mouth); g=G.g-N2*(G.g*N2).sum(1)[:,None]
    tri=V2[F2]; area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1).sum()/2
    P=[V2];NN=[N2];UV=[uv];I=[F2];MT=[np.zeros(len(V2))]; off=len(V2)
    for v,i,n,t,mt in parts:
        if (np.cross(v[i[:,1]]-v[i[:,0]],v[i[:,2]]-v[i[:,0]])*n[i].sum(1)).sum()<0: i=i[:,::-1]
        P.append(v);NN.append(n);UV.append(t);I.append(i+off);MT.append(np.full(len(v),mt)); off+=len(v)
    P,NN,UV,I,MT=map(np.concatenate,(P,NN,UV,I,MT)); nf=len(V2); assert off<65536
    pad=lambda a:np.concatenate([a,np.zeros((off-nf,)+a.shape[1:])]); RANGE=np.array([.3,.9,10,1.5])
    q=lambda a,s,t:np.clip(np.round(a*s),np.iinfo(t).min,np.iinfo(t).max).astype(t).tobytes()
    raw=q(P,20000,np.int16)+q(np.clip(UV,0,1),65535,np.uint16)+I.astype(np.uint16).tobytes()+q(NN,127,np.int8)+q(pad(g),63,np.int8)+q(pad(G.m),127,np.int8)+q(pad(dens),70,np.uint8)+q(pad(G.f),255,np.uint8)+q(MT,1,np.uint8)+q(pad(G.c)/RANGE,255,np.uint8)
    out=dict(name=name,verts=int(off),furVerts=int(nf),tris=int(len(I)),furTris=int(len(F2)),**meta,data=base64.b64encode(zlib.compress(raw,9)).decode()); OUT.mkdir(exist_ok=True); json.dump(out,open(OUT/f'{name}.json','w'))
    from PIL import Image,ImageDraw
    im=Image.new('RGB',(512,512),(20,12,30)); dr=ImageDraw.Draw(im); m=(G.m[F2].mean(1)+1)/2
    for t,v in zip(uv[F2]*512,m): dr.polygon([tuple(a) for a in t],fill=tuple(int(x) for x in (60+190*v,40+180*v,90+160*v)))
    im.save(Path(__file__).with_name(name+'_uv.png'))
    print(name,'verts',off,'tris',len(I),'charts',charts,'stretch %.2f'%worst,'texels per unit %.0f'%sc,'area %.2f'%area,'KB',os.path.getsize(OUT/f'{name}.json')//1024,'y',V2[:,1].min().round(3),V2[:,1].max().round(3),'z',V2[:,2].min().round(2),V2[:,2].max().round(2))
if __name__=='__main__':
    lip,M=mirtube([(0,-.115,.90),(.055,-.140,.90),(.125,-.155,.78),(.185,-.165,.60),(.235,-.150,.42),(.285,-.105,.30)],wolf,.0105,.002,2); ph,M2=mirtube([(0,-.02,.93),(0,-.075,.92),(0,-.118,.90)],wolf,.008,.002,2,8)
    build('wolf',wolf,(-1,-1.2,-.8),(1,1.15,1.05),95,21000,groom_wolf,eyes(WE,WER,.36)+[sdfpart(wolf_nose,(-.15,-.1,.75),(.15,.16,1.0),150,1400,2)]+lip+ph[:1],np.vstack([M,M2]),dict(at=[0,-.06,.04],span=1.36,floor=-1.075,rest=.0,rad=.3))
    lip,M=mirtube([(0,.352,.52),(.030,.338,.52),(.062,.342,.50),(.090,.362,.47)],cat,.0052,.001,2,14); ph,M2=mirtube([(0,.410,.54),(0,.38,.53),(0,.352,.52)],cat,.0048,.001,2,6)
    wh=[]
    for sx in(1,-1):
        for k,(a,b) in enumerate([(.10,.40),(.01,.36),(-.10,.33),(.05,.38),(-.05,.345)]):
            s=surf(cat,[(.085+.012*(k%3),b,.50)])[0]; e=s+np.array([.52+.03*(k%2),a+.02,.04-.05*k*.4]); c=(s+e)/2+np.array([0,.07,.10]); t=np.linspace(0,1,9)[:,None]; P=(1-t)**2*s+2*t*(1-t)*c+t*t*e; v,i,n=tubemesh(P*[sx,1,1],.0034*(1-.8*t[:,0]),4); wh.append((v,i,n,np.zeros((len(v),2)),3))
    build('cat',cat,(-.7,-1.15,-.95),(1.05,1.2,1.05),95,21000,groom_cat,eyes(CE,CER,.24)+[sdfpart(cat_nose,(-.07,.37,.45),(.07,.48,.55),260,500,4)]+lip+ph[:1]+wh,np.vstack([M,M2]),dict(at=[.08,-.09,.0],span=1.46,floor=-1.045,rest=.0,rad=.25))
    build('tetra',tetra,(-1.3,-1.1,-1.3),(1.3,1.5,1.3),40,5000,groom_tetra,[],None,dict(at=[0,.17,0],span=1.52,floor=-.462,rest=.30,rad=.35))
