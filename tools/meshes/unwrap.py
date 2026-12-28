"""Few, large, low-stretch charts: grow patches over the face graph, split any that is not a disk or stretches, flatten with LSCM + ARAP, pack."""
import numpy as np, heapq
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.linalg import splu, spsolve
def faces_adj(F):
    E={}; adj=[[] for _ in F]
    for i,f in enumerate(F):
        for a,b in((f[0],f[1]),(f[1],f[2]),(f[2],f[0])):
            k=(min(a,b),max(a,b))
            if k in E: j=E[k]; adj[i].append(j); adj[j].append(i)
            else: E[k]=i
    return adj
def grow(C,N,adj,seeds,w):
    lab=np.full(len(C),-1); D=np.full(len(C),1e9); h=[]
    for s,i in enumerate(seeds): D[i]=0; heapq.heappush(h,(0.,i,s))
    Ns=N[seeds]
    while h:
        d,i,s=heapq.heappop(h)
        if lab[i]>=0: continue
        lab[i]=s
        for j in adj[i]:
            if lab[j]<0:
                c=d+np.sqrt(((C[i]-C[j])**2).sum())*(1+w*max(0,1-N[j]@Ns[s])**2)
                if c<D[j]: D[j]=c; heapq.heappush(h,(c,j,s))
    return lab,D
def disk(F):
    e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); u,c=np.unique(e,axis=0,return_counts=True); chi=len(np.unique(F))-len(u)+len(F); return chi==1
def flatten(V,F):
    n=len(V); a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]; x=b-a; lx=np.linalg.norm(x,axis=1); x/=lx[:,None]; nn=np.cross(x,c-a); A2=np.linalg.norm(nn,axis=1); nn/=A2[:,None]; y=np.cross(nn,x)
    P=np.stack([np.zeros((len(F),2)),np.stack([lx,0*lx],1),np.stack([((c-a)*x).sum(1),((c-a)*y).sum(1)],1)],1)         # each face laid flat
    # LSCM: complex gradients must match, two far vertices pinned
    W=np.stack([P[:,2]-P[:,1],P[:,0]-P[:,2],P[:,1]-P[:,0]],1)/np.sqrt(A2)[:,None,None]; r=np.repeat(np.arange(len(F)),3); cc=F.ravel(); M=coo_matrix((W[...,0].ravel()+1j*W[...,1].ravel(),(r,cc)),shape=(len(F),n)).tocsc()
    i=np.argmax(((V-V.mean(0))**2).sum(1)); j=np.argmax(((V-V[i])**2).sum(1)); fr=np.setdiff1d(np.arange(n),[i,j]); L_=np.linalg.norm(V[i]-V[j]); B=-(M[:,[i,j]]@np.array([0,L_+0j])); Mf=M[:,fr]; z=np.zeros(n,complex); z[j]=L_; z[fr]=spsolve((Mf.conj().T@Mf).tocsc(),Mf.conj().T@B)
    U=np.stack([z.real,z.imag],1)
    def signed(U): u=U[F]; return np.cross(np.c_[u[:,1]-u[:,0],0*lx],np.c_[u[:,2]-u[:,0],0*lx])[:,2]
    if signed(U).sum()<0: U[:,1]*=-1
    # ARAP: local rotations, global cotangent solve
    cot=np.stack([(P[:,(k+1)%3]-P[:,k])@np.eye(2) for k in range(3)],1); ct=[]
    for k in range(3): p,q=P[:,(k+1)%3]-P[:,k],P[:,(k+2)%3]-P[:,k]; ct.append(np.clip((p*q).sum(1)/A2,.02,8))
    ct=np.stack(ct,1); I=[];J=[];S=[]
    for k in range(3):
        a_,b_=F[:,(k+1)%3],F[:,(k+2)%3]; w=ct[:,k]; I+=[a_,b_,a_,b_]; J+=[a_,b_,b_,a_]; S+=[w,w,-w,-w]
    K=coo_matrix((np.concatenate(S),(np.concatenate(I),np.concatenate(J))),shape=(n,n)).tocsc()+csr_matrix((np.full(1,1.),([0],[0])),shape=(n,n)).tocsc(); lu=splu(K)
    for _ in range(40):
        u=U[F]; H=np.zeros((len(F),2,2))
        for k in range(3): p=P[:,(k+1)%3]-P[:,(k+2)%3]; q=u[:,(k+1)%3]-u[:,(k+2)%3]; H+=ct[:,k][:,None,None]*q[:,:,None]*p[:,None,:]
        t=np.arctan2(H[:,1,0]-H[:,0,1],H[:,0,0]+H[:,1,1]); R=np.stack([np.stack([np.cos(t),-np.sin(t)],-1),np.stack([np.sin(t),np.cos(t)],-1)],1); rhs=np.zeros((n,2))
        for k in range(3):
            a_,b_=(k+1)%3,(k+2)%3; e=np.einsum('nij,nj->ni',R,P[:,a_]-P[:,b_])*ct[:,k][:,None]; np.add.at(rhs,F[:,a_],e); np.add.at(rhs,F[:,b_],-e)
        U=lu.solve(rhs)
    s=signed(U)/A2; return U,np.sqrt(np.clip(s,1e-6,None)),(s<=0).mean()
def upright(U,V):
    """Turn a chart so that up on the model is up on the map."""
    y=V[:,1]-V[:,1].mean(); u=U-U.mean(0); g=np.linalg.lstsq(u,y,rcond=None)[0]; g=g/(np.linalg.norm(g)+1e-9); R=np.array([[g[1],-g[0]],[g[0],g[1]]]); return u@R.T if np.linalg.norm(np.linalg.lstsq(u,y,rcond=None)[0])>.25 else u
def pack(sz,W=512,gap=8):
    """Skyline packing of boxes at the largest scale that fits."""
    def attempt(s):
        sky=np.zeros(W,int); pos=[None]*len(sz)
        for i in sorted(range(len(sz)),key=lambda i:-sz[i][1]*1.0-sz[i][0]*.2):
            w,h=int(np.ceil(sz[i][0]*s))+gap,int(np.ceil(sz[i][1]*s))+gap
            if w>W: return None
            top=np.array([sky[x:x+w].max() for x in range(0,W-w+1)]); x=int(np.argmin(top)); y=top[x]
            if y+h>W: return None
            sky[x:x+w]=y+h; pos[i]=(x+gap/2,y+gap/2)
        return pos
    lo,hi=10.,2000.
    for _ in range(40):
        m=(lo+hi)/2
        if attempt(m): lo=m
        else: hi=m
    return lo,attempt(lo)
def unwrap(V,F,k0=8,w=3.,limit=1.7,kmax=26,labels=None):
    tri=V[F]; C=tri.mean(1); N=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); N/=np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None]; adj=faces_adj(F)
    if labels is None:
        X=np.c_[C,N*.45]; seeds=[int(np.argmax(C[:,1]))]; d=((X-X[seeds[0]])**2).sum(1)
        while len(seeds)<k0: i=int(d.argmax()); seeds.append(i); d=np.minimum(d,((X-X[i])**2).sum(1))
    for it in range(60):
        if labels is None:
            for _ in range(3):
                lab,D=grow(C,N,adj,seeds,w)
                for s in range(len(seeds)):
                    m=np.where(lab==s)[0]; c=np.r_[C[m].mean(0),N[m].mean(0)/np.linalg.norm(N[m].mean(0))*.45]; seeds[s]=int(m[((np.c_[C[m],N[m]*.45]-c)**2).sum(1).argmin()])
            lab,D=grow(C,N,adj,seeds,w)
        else: lab=labels
        out=[];bad=None
        for s in np.unique(lab):
            m=np.where(lab==s)[0]; vi,f=np.unique(F[m],return_inverse=True); f=f.reshape(-1,3)
            if not disk(f): bad=(s,'topology'); break
            U,q,fl=flatten(V[vi],f); r=np.percentile(q,97)/np.percentile(q,3); out.append((m,vi,f,upright(U,V[vi]),r))
            if labels is None and (r>limit or fl>.003) and len(seeds)<kmax: bad=(s,'stretch %.2f'%r); break
        if bad is None: break
        m=np.where(lab==bad[0])[0]; seeds.append(int(m[D[m].argmax()]))
    assert bad is None,bad
    sc,pos=pack([np.ptp(o[3],axis=0) for o in out]); vm=[];F2=np.zeros_like(F);uv=[];off=0
    for (m,vi,f,U,r),p in zip(out,pos): F2[m]=f+off; vm.append(vi); u=(U-U.min(0))*sc+p; uv.append(np.c_[u[:,0],512-u[:,1]]/512); off+=len(vi)
    return np.concatenate(vm),F2,np.concatenate(uv),len(out),max(o[4] for o in out),sc
