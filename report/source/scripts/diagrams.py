"""Diagrams, computed with the same formulas and constants as the shader."""
import numpy as np, matplotlib as mpl, glob
mpl.use('svg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap,to_rgb
for f in glob.glob('fonts/schib*'): fm.fontManager.addfont(f)
INK,PUR,MID,PALE,YEL,TEAL,GREY='#1d0b2e','#6a2aa3','#a566d1','#d9c2ec','#f2b632','#00897b','#8b8194'
mpl.rcParams.update({'font.family':'Schibsted Grotesk','font.size':8.5,'svg.fonttype':'path','axes.edgecolor':GREY,'axes.labelcolor':INK,'text.color':INK,'xtick.color':INK,'ytick.color':INK,'axes.linewidth':.6,'xtick.major.width':.6,'ytick.major.width':.6,'mathtext.fontset':'custom','mathtext.it':'Schibsted Grotesk','mathtext.rm':'Schibsted Grotesk'})
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); mix=lambda a,b,t:a+(b-a)*t
spike=lambda x,k:x*np.exp(k*(x-1)); mm=1/25.4
def fig(w,h,n=1,**k): f,a=plt.subplots(1,n,figsize=(w*mm,h*mm),**k); return f,a
def save(f,n): (f.savefig(f'fig/{n}.png',dpi=500) if n=='clump' else f.savefig(f'fig/{n}.svg',transparent=True)); plt.close(f)
def arrow(a,p,q,c=INK,lw=1.1,s=7,z=5): a.annotate('',xy=q,xytext=p,arrowprops=dict(arrowstyle='-|>',color=c,lw=lw,mutation_scale=s,shrinkA=0,shrinkB=0),zorder=z)

# 1. lifting, one dimension down: edges instead of triangles
f,a=fig(150,62); X=np.array([-2.75,-1.95,-1.1,-.3,.75,1.4,2.15,2.9]); x=np.linspace(-3.05,3.05,200); a.plot(x,x*x,color=PALE,lw=1.6,zorder=1)
A,B=X[0],X[-1]; steps=[]
while True:
    g=A+B; h=-A*B; steps.append((A,B,h)); gap=X*X-g*X-h; j=gap.argmin()
    if gap[j]>-1e-9: break
    if X[j]>0: B=X[j]
    else: A=X[j]
cm=LinearSegmentedColormap.from_list('',[PALE,MID,PUR])
for i,(A,B,h) in enumerate(steps):
    last=i==len(steps)-1; a.plot([A,B],[A*A,B*B],color=PUR if last else cm(.25+.5*i/len(steps)),lw=2.6 if last else 1.2,zorder=3); a.plot(0,h,'o',ms=6 if last else 4.5,color=YEL if last else 'white',mec=INK,mew=.9,zorder=6)
    if i==0: a.text(1.55,h+.55,'start',ha='center',va='bottom',fontsize=8)
a.plot(X,X*X,'o',ms=5.5,color=INK,zorder=5); a.plot(X,0*X-1.15,'o',ms=4.5,color=INK,clip_on=False)
for v in X: a.plot([v,v],[-1.15,v*v],color=GREY,lw=.5,ls=(0,(2,2)),zorder=0)
a.plot(0,-1.15,'o',ms=5,color=YEL,mec=INK,mew=.9,zorder=6); a.plot([0,0],[-1.15,steps[0][2]],color=INK,lw=.7,zorder=0); a.text(0,-1.62,'p',ha='center',va='top'); a.text(X[4]-.02,-1.62,'the cell',ha='left',va='top',fontsize=8); a.plot([X[3],X[4]],[-1.15,-1.15],color=PUR,lw=3,solid_capstyle='round',zorder=2)
a.text(-1.12,6.6,'every site lifted to\nits distance from p, squared',ha='center',va='top',fontsize=8); a.text(2.02,4.35,'swap 1',ha='right',va='bottom',fontsize=8); a.text(1.0,1.95,'swap 2',ha='center',va='bottom',fontsize=8); a.text(.92,.15,'swap 3: the lowest',ha='left',va='center',fontsize=8,bbox=dict(fc='white',ec='none',pad=1.2),zorder=4); a.text(-2.85,-1.62,'sites',ha='left',va='top',fontsize=8)
a.set(xlim=(-3.2,3.3),ylim=(-2.4,9.6)); a.axis('off'); f.subplots_adjust(0,0,1,1); save(f,'lift'); print('lift steps',len(steps)-1)

# 2. the profile
f,a=fig(88,60); x=np.linspace(0,1,300)
for k,c,lx in((0,PALE,.40),(1,'#bb8ade',.56),(3.2,PUR,.765),(8,INK,None)):
    a.plot(x,spike(x,k),color=c,lw=2.4 if k==3.2 else 1.8); a.text(*((lx-.02,spike(lx,k)+(.0 if k==3.2 else .015)) if lx else (.845,.025)),f'k = {k}',ha='right' if lx else 'left',va='bottom',fontsize=8.5)
a.set(xlim=(0,1.005),ylim=(0,1.03),xlabel='x, from the edge of the cell to its centre',ylabel='share of the full spike'); a.set_xticks([0,.5,1]); a.set_yticks([0,.5,1]); a.grid(axis='y',color='#e9e4ee',lw=.6); a.set_axisbelow(True)
for s in('top','right'): a.spines[s].set_visible(False)
f.subplots_adjust(.13,.205,.985,.97); save(f,'profile')

# 3. a row of cells in cross-section, with the clump off and on
def strands(a,clump,k=3.2,seed=3):
    r=np.random.default_rng(seed); W=.42; seg=[];col=[]
    for px in np.sort(r.random(620)*W*3):
        c=(np.floor(px/W)+.5)*W; X=1-abs(px-c)/(W/2); up=spike(X,k); L=(.08+.56*up)*(.72+.4*r.random()); j=(r.random()-.5)*mix(.75,.22,ss(0,.3,up)); b=(c-px)*clump*mix(.35,1.05,ss(0,.25,up))/max(L,.06); b/=max(1,abs(b)/1.5)
        t=np.linspace(0,1,14); d=np.stack([j+b*(.3+.7*t),np.ones(14)],1); d/=np.linalg.norm(d,axis=1)[:,None]; P=np.array([px,0])+d*(t*L)[:,None]; seg+=[P[i:i+2] for i in range(13)]; h=t[:-1]*L; col+=list(np.clip(.16+.2*t[:-1]+.95*h/.53,0,1))
    ramp=LinearSegmentedColormap.from_list('',['#2c0d4b','#7b35b8','#cfa2ea']); a.add_collection(LineCollection(seg,colors=ramp(np.array(col)),lw=.55)); a.plot([0,3*W],[0,0],color=INK,lw=1.2)
    for i in range(4): a.plot([i*W]*2,[-.035,0],color=INK,lw=1)
    a.set(xlim=(-.02,3*W+.02),ylim=(-.05,.73),aspect='equal'); a.axis('off')
f,(a,b)=fig(165,51,2); strands(a,0); strands(b,.8); f.subplots_adjust(0,0,1,1,wspace=.06); save(f,'clump')

# 4. the lookup on a curved surface
f,a=fig(82,34.5); sf=lambda x:.42*np.cos(x*1.25)-.10*np.sin(x*2.1); x=np.linspace(-1.75,1.75,200); a.fill_between(x,sf(x),-1,color='#f3ecf9',lw=0); a.plot(x,sf(x),color=INK,lw=1.3)
px=.12; p=np.array([px,sf(px)]); s=(sf(px+1e-4)-sf(px-1e-4))/2e-4; T=np.array([1,s])/np.hypot(1,s); N=np.array([-T[1],T[0]]); S=[np.array([v,sf(v)]) for v in(-1.45,-.62,.86,1.5)]
a.plot(*np.array([p-T*1.75,p+T*1.75]).T,color=MID,lw=1); q0,q1=S[1],S[2]; a.plot(*np.array([q0,q1]).T,color=PUR,lw=2.6,solid_capstyle='round',zorder=3)
for v in S: d=v-p; foot=p+T*(d@T); a.plot(*np.array([v,foot]).T,color=GREY,lw=.7,ls=(0,(2,2))); a.plot(*foot,'o',ms=3.6,color='white',mec=MID,mew=1,zorder=5); a.plot(*v,'o',ms=5.5,color=INK,zorder=6)
cr=lambda u,v:u[0]*v[1]-u[1]*v[0]; t=cr(q0-p,q1-q0)/cr(N,q1-q0); hit=p+N*t; a.plot(*np.array([hit-N*.12,p]).T,color=INK,lw=.8); arrow(a,p,p+N*.42); a.plot(*p,'o',ms=6,color=YEL,mec=INK,mew=.9,zorder=7); a.plot(*hit,'D',ms=4,color=YEL,mec=INK,mew=.8,zorder=7)
a.text(*(p+N*.45+[.04,0]),'normal',va='center',fontsize=8.5); a.text(p[0]-.07,p[1]-.0+.085,'p',ha='right',fontsize=9); a.text(*(p-T*1.62+[0,.07]),'tangent plane',fontsize=8.5,color=INK,ha='left'); a.text(q0[0]+.12,q0[1]-.36,'the cell p belongs to',fontsize=8.5,ha='left',va='top'); a.text(S[0][0]+.08,S[0][1]-.05,'site',fontsize=8.5,ha='left',va='top')
a.set(xlim=(-1.78,1.78),ylim=(-.50,.98),aspect='equal'); a.axis('off'); f.subplots_adjust(0,0,1,1); save(f,'surface')

# 5. what one frame of petting writes
def pet(moving,n=17,dt=1/60,frames=26):
    R,pr,sp=.42,.9,.7; g=np.linspace(-.95,.95,n*2-1),np.linspace(-.6,.6,n); Q=np.stack(np.meshgrid(*g),-1); v=np.zeros(Q.shape[:2]+(2,)); w=np.zeros(Q.shape[:2]); b=np.array([-.5,0.]) if moving else np.zeros(2); st=np.zeros(2)
    for _ in range(frames):
        a_=b.copy(); 
        if moving: b=b+[1/frames,0]
        ab=b-a_; l=np.hypot(*ab); k=1-np.exp(-dt*25); st=st+((ab/l*min(1,l/dt/.9) if l else 0*ab)-st)*k; mv=l/R; c=a_+ab*np.clip(((Q-a_)@ab)/max(ab@ab,1e-9),0,1)[...,None]; aw=(Q-c)/R; touch=1-ss(.35,1,np.linalg.norm(aw,axis=-1)); s2=st@st
        if s2>1e-6: aw=aw-st*(np.minimum(aw@st,0)/s2*np.sqrt(s2))[...,None]
        pu=st+aw*1.5*sp; pu=pu*(np.sqrt(pr)/np.maximum(1,np.linalg.norm(pu,axis=-1)))[...,None]; held=np.minimum(np.linalg.norm(v,axis=-1),1); turn=1-np.exp(-(mv*2.5+dt*mix(9,1,held))); press=1-np.exp(-(mv*2+dt*14)); v=v+(pu-v)*(touch*turn)[...,None]; w=np.maximum(w,w+(pr-w)*touch*press)
    return Q,v,w,b
f,(a,b,c)=fig(165,46,3,gridspec_kw=dict(width_ratios=[1.5,1.5,1.15]))
for ax,m in((a,False),(b,True)):
    Q,v,w,e=pet(m); ax.contourf(Q[...,0],Q[...,1],w,levels=np.linspace(.03,.95,20),cmap=LinearSegmentedColormap.from_list('',['#ffffff','#e6d3f4','#b98add'])); k=np.linalg.norm(v,axis=-1)>.04; ax.quiver(Q[k][:,0],Q[k][:,1],v[k][:,0],v[k][:,1],color=INK,scale=15,width=.006,headwidth=4,headlength=4.5,headaxislength=4)
    ax.add_patch(plt.Circle(e,.42,fill=False,color=YEL,lw=1.8)); ax.set(xlim=(-.98,.98),ylim=(-.6,.6),aspect='equal'); ax.axis('off')
t=np.linspace(0,1,100); c.plot(t,np.exp(-3*t),color=PUR,lw=2.2); c.plot(t,np.exp(-6*t),color=YEL,lw=2.2); c.text(.40,.36,'direction',fontsize=8.5); c.text(.03,.03,'pressure',fontsize=8.5,ha='left')
c.set(xlim=(0,1),ylim=(0,1.02),xlabel='time / spring-back time'); c.set_xticks([0,.5,1]); c.set_yticks([0,.5,1]); [c.spines[s].set_visible(False) for s in('top','right')]
f.subplots_adjust(0,.02,.985,.98,wspace=.10); p=c.get_position(); c.set_position([p.x0+.035,.26,p.width-.035,.70]); save(f,'petmap')

# 6. the edge flick: a rounded corner in profile
r=.20
def fld(p):
    x,y=p
    if y>-r and x>0: d=np.array([x,y+r]); l=np.hypot(*d); return d/l,l-r
    if y<=-r: return np.array([1.,0]),x-r
    return np.array([0.,1.]),y
def root(s): return (np.array([s,0.]),np.array([0.,1])) if s<0 else ((np.array([r*np.sin(s/r),r*np.cos(s/r)-r]),np.array([np.sin(s/r),np.cos(s/r)])) if s<r*np.pi/2 else (np.array([r,-r-(s-r*np.pi/2)]),np.array([1.,0])))
def strand(s,L,flick,j=0.):
    P,N=root(s); T=np.array([N[1],-N[0]]); flow=T*1.2; G=N+flow; G/=np.hypot(*G); lie=ss(.15,.8,1.2)*flick; ah=.8*max(L,.12); tr=max(fld(P+T*ah*.5)[0]@T,fld(P+T*ah)[0]@T); e=ss(.22,.75,tr)*lie; sl=.45*lie*(1-e); L=L+e*(.45*L+.10); out=[]
    for t in np.linspace(0,1,18):
        d=G+N*j+T*j*.5; d=d+(T*1.3+N*.14-d)*.85*e; q=P+d/np.hypot(*d)*t*L; n,h=fld(q); q=q-n*max(h-.02,0)*sl; n,h=fld(q); q=q+n*max(.05*t*min(1,L*3)-h,0); out.append(q)
    return np.array(out),e
f,(a,b,c)=fig(165,54,3); sk=np.array([root(s)[0] for s in np.linspace(-1.1,1.1,400)])
def skin(ax): ax.fill(np.r_[sk[:,0],[-1.2,-1.2]],np.r_[sk[:,1],[-1.2,0]],color='#f3ecf9',lw=0); ax.plot(*sk.T,color=INK,lw=1.3); ax.set(xlim=(-.80,.86),ylim=(-.86,.50),aspect='equal'); ax.axis('off')
skin(a); P,N=root(-.20)
for L,co,lab,dy in((.12,GREY,'short: still flat ahead',.30),(.68,TEAL,'long: turned away',.14)):
    q=P+np.array([.8*L,0]); n,_=fld(q); a.plot([P[0],q[0]],[P[1]+.012,q[1]+.012],color=co,lw=2.2 if L>.3 else 4,zorder=4 if L>.3 else 5,solid_capstyle='butt'); arrow(a,q,q+n*.24,co,1.6,8,6); a.plot(*q,'o',ms=4.5,color=co,zorder=7)
a.plot(*P,'o',ms=5.5,color=YEL,mec=INK,mew=.9,zorder=8); a.text(-.16,.29,'short hair:\nstill flat ahead',ha='center',va='bottom',fontsize=8.2); a.text(.56,.24,'long hair:\nturned away',ha='center',va='bottom',fontsize=8.2); a.text(-.20,-.06,'root',ha='right',va='top',fontsize=8.2)
rg=np.random.default_rng(2)
for ax,fl in((b,0),(c,1)):
    skin(ax); rg=np.random.default_rng(2)
    for s in np.linspace(-.85,.85,120): Q,e=strand(s,.36*(.8+.35*rg.random()),fl,(rg.random()-.5)*.22); cc=np.array(to_rgb(MID))*(1-e)+np.array(to_rgb(TEAL))*e; ax.plot(*Q.T,color=cc,lw=.8,zorder=2 if e<.3 else 3)
f.subplots_adjust(0,0,1,1,wspace=.02); save(f,'edge')
