"""Signed-distance sculpts. +z is forward, +y up, left/right mirrored in x."""
import numpy as np
A=lambda *v:np.array(v,np.float32)
L=lambda v:np.sqrt((v*v).sum(-1))
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def ell(p,c,r,rot=None):
    q=p-A(*c)
    if rot is not None: q=q@rot
    r=A(*r); k0=L(q/r); k1=L(q/(r*r)); return k0*(k0-1)/np.maximum(k1,1e-6)
def cone(p,a,b,ra,rb):
    a,b=A(*a),A(*b); ba=b-a; h=np.clip(((p-a)@ba)/(ba@ba),0,1); return L(p-a-h[...,None]*ba)-(ra+(rb-ra)*h)
def tube(p,pts,rs,k=.03):
    d=None
    for i in range(len(pts)-1):
        c=cone(p,pts[i],pts[i+1],rs[i],rs[i+1]); d=c if d is None else np.minimum(d,c)
    return d
def rot(ax,deg):
    t=np.radians(deg); c,s=np.cos(t),np.sin(t)
    return {'x':np.array([[1,0,0],[0,c,-s],[0,s,c]],np.float32),'y':np.array([[c,0,s],[0,1,0],[-s,0,c]],np.float32),'z':np.array([[c,-s,0],[s,c,0],[0,0,1]],np.float32)}[ax]
def spline(P,n):
    P=np.array(P,float); P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); out=[]
    for t in np.linspace(0,len(P)-3-1e-6,n):
        i=int(t); f=t-i; a,b,c,d=P[i:i+4]; out.append(.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3))
    return np.array(out)
def mir(p): q=p.copy(); q[...,0]=np.abs(q[...,0]); return q
def ear(q,base,tip,w,th,lean,scoop):
    """Upright pointed ear: a flat cone with a scooped front. q is already mirrored."""
    b,t=A(*base),A(*tip); y=t-b; H=np.sqrt(y@y); y=y/H; f=A(*lean); f=f-y*(f@y); f/=np.sqrt(f@f); x=np.cross(y,f)
    l=q-b; u=np.stack([l@x,l@y,l@f],-1); h=np.clip(u[...,1]/H,0,1); W=w*(1-h)**.72*(1+.25*h)+.012
    outer=L(np.stack([u[...,0]/W,u[...,2]/(th*(1-.7*h)+.012)],-1)); d=(outer-1)*np.minimum(W,th*(1-.7*h)+.012)
    d=smax(d,u[...,1]-H,.03); d=smax(d,-u[...,1]-.12,.03)
    inn=L(np.stack([u[...,0]/(W*.74),(u[...,2]-th*.95*(1-.5*h))/(th*1.25*(1-.55*h)+.01)],-1)); di=(inn-1)*np.minimum(W*.7,th); di=smax(di,u[...,1]-H*.86,.04); di=smax(di,.03-u[...,1],.05)
    return smax(d,-di,scoop),u,h

# ------------------------------------------------ wolf: anthro head on an upright neck
def lids(q,c,r,up,lo,out=.018):
    """Eyelids: a slightly larger ball kept only above plane up=(slant, height) and below plane lo."""
    l=q-c; R=L(l)-(r+out); z=l[...,2]
    n=A(-np.sin(up[0]),np.cos(up[0]),.0); m=A(-np.sin(lo[0]),np.cos(lo[0]),.0)
    return np.minimum(smax(R,up[1]-l@n,.012),smax(R,l@m-lo[1],.012))
WE=A(.190,.190,.352); WER=.086
def wolf(p):
    q=mir(p)
    d=ell(q,(0,.20,-.10),(.45,.38,.44))                                    # skull
    d=smin(d,ell(q,(.27,.00,.02),(.27,.29,.30)),.14)                       # cheeks
    d=smin(d,cone(q,(0,.00,.20),(0,-.055,.74),.255,.158),.13)              # muzzle
    d=smin(d,cone(q,(0,.17,.30),(0,.045,.80),.135,.095),.07)               # bridge
    d=smin(d,ell(q,(.095,-.045,.68),(.120,.108,.19)),.05)                  # whisker pads
    d=smin(d,cone(q,(0,-.185,.16),(0,-.205,.64),.195,.092),.04)            # lower jaw
    d=smin(d,ell(q,(.18,.305,.27),(.17,.070,.12),rot('z',16)),.08)         # brow
    d=smin(d,cone(q,(0,-.05,-.20),(0,-.75,-.20),.37,.38),.16)              # neck
    d=smin(d,cone(q,(0,-1.02,-.16),(.46,-1.06,-.18),.33,.24),.30)          # shoulders
    d=smin(d,ell(q,(0,-.86,.06),(.36,.36,.26)),.18)                        # chest
    d=smax(d,-(L(q-A(.198,.192,.44))-.088),.05)                            # eye sockets
    d=smin(d,lids(q,WE,WER,(.42,.030),(.30,-.040)),.022)
    e,u,h=ear(q,(.275,.43,-.12),(.46,.97,-.09),.215,.090,(.42,.05,1),.02)
    d=smin(d,e,.08)
    return smax(d,-(p[...,1]+1.10),.05)
def wolf_nose(p):
    q=mir(p); d=ell(q,(0,.055,.872),(.098,.066,.066)); d=smin(d,ell(q,(0,-.005,.876),(.048,.055,.052)),.03)
    return smax(d,-ell(q,(.052,.040,.934),(.023,.017,.03),rot('z',25)),.012)
# ------------------------------------------------ cat: sitting, tail curled round to the front
TAIL=spline([(0,-.86,-.52),(.32,-.95,-.66),(.66,-.955,-.42),(.80,-.96,.02),(.66,-.96,.44),(.36,-.955,.70),(.10,-.95,.80)],26)
TR=np.interp(np.linspace(0,1,26),[0,.1,.8,1],[.12,.105,.10,.06])
def cat(p):
    q=mir(p)
    d=ell(q,(0,-.60,-.16),(.47,.47,.50))                                   # hips
    d=smin(d,ell(q,(0,-.14,.04),(.33,.46,.33)),.20)                        # chest
    d=smin(d,ell(q,(.36,-.72,.06),(.19,.29,.36)),.08)                      # haunch
    d=smin(d,cone(q,(.155,-.30,.24),(.150,-.94,.36),.125,.088),.08)        # foreleg
    d=smin(d,ell(q,(.150,-.955,.43),(.108,.082,.145)),.05)                 # forepaw
    d=smin(d,ell(q,(.37,-.965,.34),(.115,.075,.19)),.05)                   # hind paw
    d=smin(d,ell(q,(0,.50,.12),(.400,.340,.345)),.10)                      # head
    d=smin(d,ell(q,(.165,.40,.24),(.185,.165,.18)),.08)                    # cheek
    d=smin(d,ell(q,(.058,.375,.425),(.078,.062,.075)),.05)                 # whisker pads
    d=smin(d,ell(q,(0,.322,.385),(.075,.05,.065)),.04)                     # chin
    d=smin(d,cone(q,(0,.56,.38),(0,.435,.465),.07,.04),.06)                # bridge
    d=smax(d,-(L(q-A(.172,.515,.485))-.090),.04)
    d=smin(d,lids(q,CE,CER,(.14,.074),(.10,-.072)),.02)
    e,u,h=ear(q,(.215,.71,.08),(.315,1.10,.06),.185,.075,(.30,.05,1),.02)
    d=smin(d,e,.06)
    d=smin(d,tube(p,TAIL,TR),.05)
    return smax(d,-(p[...,1]+1.045),.03)
CE=A(.168,.508,.372); CER=.102
def cat_nose(p):
    q=mir(p); d=ell(q,(0,.432,.502),(.036,.020,.022)); return smin(d,ell(q,(0,.415,.500),(.014,.018,.017)),.02)
# ------------------------------------------------ tetrahedron, standing on a face
TV=np.array([(1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)],float); 
def _ori():
    n=-TV[0]/np.sqrt(3); t=np.array([0,-1.,0]); v=np.cross(n,t); c=n@t; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
TV=TV@_ori().T; TV=TV@rot('y',25).T.astype(float)
def tetra(p,s=.80,r=.17):
    n=-(TV/np.sqrt(3)).astype(np.float32); f=(p@n.T)-(s-r)/1.0/np.sqrt(3)*1.0
    # exact outside distance to the inner solid by projecting onto its faces, edges and corners
    V=(TV*(s-r)).astype(np.float32); inside=f.max(-1); d=np.full(p.shape[:-1],9.,np.float32)
    for i in range(4):
        a,b,c=[V[j] for j in range(4) if j!=i]; ba,cb,ac=b-a,c-b,a-c; nn=np.cross(ba,ac); pa,pb,pc=p-a,p-b,p-c
        s_=np.sign(pa@np.cross(ba,nn))+np.sign(pb@np.cross(cb,nn))+np.sign(pc@np.cross(ac,nn))
        ed=lambda e,q:((q-np.clip((q@e)/(e@e),0,1)[...,None]*e)**2).sum(-1)
        t=np.where(s_<2,np.minimum(np.minimum(ed(ba,pa),ed(cb,pb)),ed(ac,pc)),(pa@nn)**2/(nn@nn)); d=np.minimum(d,np.sqrt(t))
    return np.where(inside<0,-d,d)-r
def march(f,lo,hi,n):
    from skimage.measure import marching_cubes
    ax=[np.linspace(lo[i],hi[i],int(np.ceil((hi[i]-lo[i])*n))) for i in range(3)]; g=np.stack(np.meshgrid(*ax,indexing='ij'),-1).astype(np.float32)
    v=np.concatenate([f(g[i:i+8]) for i in range(0,g.shape[0],8)]); V,F,_,_=marching_cubes(v,0,spacing=[a[1]-a[0] for a in ax]); return V+np.array(lo),F
def normal(f,p,e=.003): 
    p=np.asarray(p,np.float32); g=np.stack([f(p+A(*o))-f(p-A(*o)) for o in np.eye(3)*e],-1); return g/np.maximum(L(g)[...,None],1e-9)
if __name__=='__main__':
    import sys
    from PIL import Image
    def view(fs,cols,yaw,pit,c,W=330,S=1.35):
        y,x=np.mgrid[0:W,0:W]; sx=(x/W-.5)*2*S; sy=-(y/W-.5)*2*S; cy,syw,cp,sp=np.cos(yaw),np.sin(yaw),np.cos(pit),np.sin(pit)
        f=A(syw*cp,sp,cy*cp); r=A(cy,0,-syw); u=np.cross(f,r); o=(A(*c)+sx[...,None]*r+sy[...,None]*u+f*3).astype(np.float32); t=np.zeros((W,W),np.float32); al=np.ones((W,W),bool)
        for _ in range(70):
            i=np.where(al); 
            if not len(i[0]): break
            p=o[i]-f*t[i][:,None]; d=np.min([g(p) for g in fs],0); t[i]+=d*.85; al[i]=(d>.0015)&(t[i]<5)
        h=t<5; im=np.full((W,W,3),236.); p=(o-f*t[...,None])[h]; D=np.array([g(p) for g in fs]); k=D.argmin(0); N=np.zeros_like(p)
        for j,g in enumerate(fs):
            m=k==j
            if m.any(): N[m]=normal(g,p[m])
        l=r*-.5+u*.7+f*.6; l=l/np.sqrt(l@l); s=np.clip(N@l,0,1)*.75+.25+.12*(N@u); im[h]=np.array(cols)[k]*s[:,None]; return np.clip(im,0,255).astype(np.uint8)
    eye=lambda c,r:(lambda p:L(mir(p)-c)-r)
    rows=[]
    for fs,cols,c in (([wolf,eye(WE,WER),wolf_nose],[(205,195,190),(240,200,60),(40,36,40)],(0,-.06,.05)),([cat,eye(CE,CER),cat_nose],[(205,195,190),(120,190,90),(210,120,120)],(.05,.0,0)),([tetra],[(205,195,190)],(0,0,0))):
        rows.append(np.hstack([view(fs,cols,y,pt,c) for y,pt in((0,.05),(.6,.15),(1.57,.05),(-2.4,.25))]))
    Image.fromarray(np.vstack(rows)).save('clay.png')
