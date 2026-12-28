"""Numbers quoted in the report, from a direct port of the GLSL lookup."""
import numpy as np
from scipy.optimize import brentq
rng=np.random.default_rng(1)
def solve(d,trace=False):
    z=(d*d).sum(1); S=np.c_[d,z]; T=np.array([[0,9,1e3],[-9,-6,1e3],[9,-6,1e3]],float); idx=[-1,-2,-3]
    def bary(T,x):
        a,b,c=T[:,:2]; cr=lambda u,v:u[0]*v[1]-u[1]*v[0]; k=cr(b-a,c-a); u=cr(b-x,c-x)/k; v=cr(c-x,a-x)/k; return np.array([u,v,1-u-v])
    w=bary(T,np.zeros(2)); H=[]
    for k in range(24):
        e,f=T[1]-T[0],T[2]-T[0]; D=e[0]*f[1]-e[1]*f[0]; g=np.array([e[2]*f[1]-f[2]*e[1],f[2]*e[0]-e[2]*f[0]])/D; h=T[0,2]-g@T[0,:2]; H.append(h); gap=S[:,2]-S[:,:2]@g-h; j=gap.argmin()
        if gap[j]>-1e-5: break
        u=bary(T,S[j,:2]); r=np.where(u>1e-9,w/np.maximum(u,1e-9),1e9); i=r.argmin(); T[i]=S[j]; idx[i]=j; w=np.maximum(bary(T,np.zeros(2)),0)
    return T,w,idx,H
sites=lambda n:np.stack(np.meshgrid(np.arange(-3,n+3),np.arange(-3,n+3)),-1)+.5+(rng.random((n+6,n+6,2))-.5)*.8
G=sites(40); X=[];K=[]
for _ in range(20000):
    p=rng.random(2)*40; c=np.floor(p).astype(int)+3; d=G[c[1]-2:c[1]+3,c[0]-2:c[0]+3].reshape(-1,2)-p; T,w,i,H=solve(d); X.append(3*w.min()); K.append(len(H)-1); assert all(a>=b-1e-6 for a,b in zip(H,H[1:]))
X=np.array(X);K=np.array(K); print('swaps mean %.2f median %d 99%% %d max %d'%(K.mean(),np.median(K),np.percentile(K,99),K.max()),'| height under p never rises: ok')
print('P(x>t) vs (1-t)^2:',[(t,round((X>t).mean(),3),round((1-t)**2,3)) for t in(.25,.5,.75)])
mean=lambda k:1/3 if k<1e-6 else 2*((k-2)+(k+2)*np.exp(-k))/k**3
for k in(0,1,2,3.2,5,8,10):
    s=X*np.exp(k*(X-1)); half=brentq(lambda x:x*np.exp(k*(x-1))-.5,1e-6,1); print('k',k,'mean sampled %.4f formula %.4f'%(s.mean(),mean(k)),'| above half height: x>%.3f = %.1f%% of the cell'%(half,100*(1-half)**2))
np.savez('solver.npz',G=G)
