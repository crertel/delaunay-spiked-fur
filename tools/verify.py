"""Compare the page's GLSL Delaunay lookup with SciPy at 262,144 points. Run: python tools/verify.py"""
from pathlib import Path
import numpy as np, json, base64
from scipy.spatial import Delaunay
from playwright.sync_api import sync_playwright
N=512; SPAN=16.0; OFF=np.array([3.0,-5.0])
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg=b.new_page(); pg.route('**/*fonts.g*',lambda r:r.abort()); pg.add_init_script("window.requestAnimationFrame=()=>0")
    pg.goto((Path(__file__).resolve().parents[1]/'index.html').as_uri()); code=pg.evaluate("document.getElementById('code').textContent")
    res=pg.evaluate("""([code,N,S,ox,oy])=>{const c=document.createElement('canvas');c.width=c.height=N;const gl=c.getContext('webgl2');
     const mk=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);return o};
     const H='#version 300 es\\nprecision highp float;precision highp int;\\n';
     const pr=gl.createProgram();gl.attachShader(pr,mk(gl.VERTEX_SHADER,H+'void main(){gl_Position=vec4(vec2(gl_VertexID%2,gl_VertexID/2)*4.-1.,0,1);}'));
     const f=mk(gl.FRAGMENT_SHADER,H+code+'uniform vec3 u;uniform float k;out vec4 o;void main(){float v=floor(clamp(delaunaySpike(gl_FragCoord.xy*u.z+u.xy,k),0.,1.)*65535.+.5);o=vec4(floor(v/256.)/255.,mod(v,256.)/255.,0,1);}');
     gl.attachShader(pr,f);gl.linkProgram(pr);if(!gl.getProgramParameter(pr,gl.LINK_STATUS))return gl.getShaderInfoLog(f);gl.useProgram(pr);
     gl.uniform3f(gl.getUniformLocation(pr,'u'),ox,oy,S/N);const out=[];
     for(const k of [0,3.2]){gl.uniform1f(gl.getUniformLocation(pr,'k'),k);gl.drawArrays(gl.TRIANGLES,0,3);const a=new Uint8Array(N*N*4);gl.readPixels(0,0,N,N,gl.RGBA,gl.UNSIGNED_BYTE,a);const v=[];for(let i=0;i<N*N;i++)v.push(a[i*4]*256+a[i*4+1]);out.push(v)}return out}""",[code,N,SPAN,*OFF.tolist()])
    b.close()
if isinstance(res,str): raise SystemExit(res)
g=np.array(res).reshape(2,N,N)/65535
u=np.uint32
def h(qx,qy):
    with np.errstate(over='ignore'):
        v=[ (qx+32768).astype(u),(qy+32768).astype(u),np.full(qx.shape,77,u)]
        v=[a*u(1664525)+u(1013904223) for a in v]
        def m(v): v[0]=v[0]+v[1]*v[2]; v[1]=v[1]+v[2]*v[0]; v[2]=v[2]+v[0]*v[1]
        m(v); v=[a^(a>>u(16)) for a in v]; m(v)
    return [a/2**32 for a in v]
X,Y=np.meshgrid(np.arange(-12,35),np.arange(-20,28)); r=h(X,Y)
s=np.c_[(X+.5+(r[0]-.5)*.8).ravel(),(Y+.5+(r[1]-.5)*.8).ravel()]
T=Delaunay(s); gx=(np.arange(N)+.5)*SPAN/N
P=np.stack(np.meshgrid(gx+OFF[0],gx+OFF[1]),-1).reshape(-1,2)
i=T.find_simplex(P); t=T.transform[i]; w=np.einsum('nij,nj->ni',t[:,:2],P-t[:,2]); w=np.c_[w,1-w.sum(1)]
x=(3*w.min(1)).reshape(N,N)
for k,G in zip((0,3.2),g):
    e=np.abs(G-x*np.exp(k*(x-1))); print('k',k,'max err %.5f'%e.max(),'mean %.6f'%e.mean(),'px off by >0.002:',int((e>.002).sum()),'of',N*N)
print('triangles covered',len(np.unique(i)))
bad=np.argwhere(np.abs(g[0]-x)>.002); from scipy.ndimage import label
lab,n=label(np.abs(g[0]-x)>.002,np.ones((3,3))); print('blobs',n,[int((lab==j).sum()) for j in range(1,n+1)][:20])
for j in range(1,min(n,6)+1):
    yx=np.argwhere(lab==j)[0]; k=yx[0]*N+yx[1]; tri=s[T.simplices[i[k]]]; p=P[k]
    print('p',p.round(3),'glsl x %.4f scipy %.4f'%(g[0][tuple(yx)],x[tuple(yx)]),'corner dist (cells)',np.abs(np.floor(tri)-np.floor(p)).max(), 'circumR %.2f'%(np.prod([np.linalg.norm(tri[a]-tri[a-1]) for a in range(3)])/(2*abs((tri[1]-tri[0])[0]*(tri[2]-tri[0])[1]-(tri[1]-tri[0])[1]*(tri[2]-tri[0])[0]))))
