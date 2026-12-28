"""Check that the fur follows a mesh that moves, using nothing but setPose().

    python tools/verify_pose.py [--shots folder]

Turning the mesh under a still camera must give the same picture as turning the camera round a still mesh. The light goes
with the camera, so any data left behind in the old pose shows up as a difference. Then the cat is bent and twisted, which has
no right answer to compare with: look at the pictures. Last, a mesh sent back to rest must match one that never moved.
"""
import argparse
from pathlib import Path
from PIL import Image
from bench import Pages, diff
from verify_events import QUIET, img
COMB = 'if(!combMine){touched();for(const o of SF.list)layDir(o,[1,-.4,-.5],1.2,1)}'
SETUP = r"""
window.V={ // Turn every vertex by f(x,y,z) = [angle about the vertical axis, sideways bend]. The axis goes through the point the camera circles.
 pose(f){const M=__ev('SF'),c=M.at,n=M.P.length,P=new Float32Array(n),N=new Float32Array(n);
  for(let i=0;i<n;i+=3){const[a,b]=f(M.P[i],M.P[i+1],M.P[i+2]);let x=M.P[i]-c[0],y=M.P[i+1],z=M.P[i+2]-c[2],u=M.N[i],v=M.N[i+1],w=M.N[i+2];
   let s=Math.sin(a),k=Math.cos(a);[x,z]=[x*k+z*s,z*k-x*s];[u,w]=[u*k+w*s,w*k-u*s];
   s=Math.sin(b);k=Math.cos(b);const o=M.floor;y-=o;[x,y]=[x*k+y*s,y*k-x*s];[u,v]=[u*k+v*s,v*k-u*s];P[i]=x+c[0];P[i+1]=y+o;P[i+2]=z+c[2];N[i]=u;N[i+1]=v;N[i+2]=w}
  return[P,N]},
 rest(){__ev('setPose')(__ev('SF').P,__ev('SF').N)},
 set(f){const[P,N]=V.pose(f);__ev('setPose')(P,N)},
 // The shadow map is centred on the origin, so the camera has to circle that too, or the shadow's grain would differ.
 async turn(c,a,mesh){await B.scene(c);__ev('SF').at=[0,__ev('SF').at[1],0];__ev('shape().blob=[SF.at[0],SF.at[2],3]');if(mesh)V.set(()=>[-a,0]);else V.rest(), __ev('st.yaw+='+a);for(let i=0;i<50;i++)B.step(c,i);return __ev('cv').toDataURL()},
 async bend(c,at){await B.scene(c);const out=[];for(let i=0;i<=Math.max(...at);i++){const t=i/20;V.set((x,y)=>[(y+.3)*.9*Math.sin(t),(y+1)*.22*Math.sin(t*1.3)]);B.step(c,i);if(at.includes(i))out.push(__ev('cv').toDataURL())}
  V.rest();return out},
 async back(c,move){await B.scene(c);V.rest();for(let i=0;i<40;i++){if(move)V.set((x,y)=>[y*Math.sin(i/9),0]);B.step(c,i)}if(move)V.rest();for(let i=0;i<5;i++)B.step(c,i);return __ev('cv').toDataURL()}}"""
if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--shots'); a = ap.parse_args()
    P = Pages(['.'], size=(1100, 760)); p = P.p['.']; p.evaluate(QUIET); p.evaluate(SETUP); worst = 0
    out = Path(a.shots) if a.shots else None
    if out: out.mkdir(parents=True, exist_ok=True)
    print('turned mesh against turned camera (and, for scale, against a camera one degree off)')
    for s in ('ball', 'wolf', 'tetra', 'cat'):
        for name, c in (('as it comes', dict(shape=s, st={})), ('combed', dict(shape=s, st={}, js=COMB)), ('petted', dict(shape=s, st=dict(view='pet'), pet=1)), ('cells view', dict(shape=s, st=dict(view='cells')))):
            for ang in (.7, 2.6):
                x, y, z = (img(p.evaluate('([c,a,m])=>V.turn(c,a,m)', [c, g, m])) for g, m in ((ang, 1), (ang, 0), (ang+.01745, 0))); d, e = diff(x, y), diff(x, z); worst = max(worst, d['over8'])
                print(f"{s+', '+name:<20} {ang:3}  {d['mean']:7.3f} {d['over8']:7.3f}%   ({e['over8']:.1f}%)", flush=True)
                if out and ang == 2.6: Image.fromarray(__import__('numpy').hstack([x, y]).astype('uint8')).save(out/f"turn-{s}-{name.replace(' ', '-')}.png")
    for s in ('ball', 'cat'):
        x, y = (img(p.evaluate('([c,m])=>V.back(c,m)', [dict(shape=s, st={}), m])) for m in (1, 0)); d = diff(x, y); worst = max(worst, d['over8']); print(f"{s+', moved and back':<25} {d['mean']:7.3f} {d['over8']:7.3f}%")
    if out:
        for s in ('cat', 'wolf'):
            for i, u in enumerate(p.evaluate('([c,a])=>V.bend(c,a)', [dict(shape=s, st={}), [0, 25, 50, 75, 100, 125]])): Image.fromarray(img(u).astype('uint8')).save(out/f'bend-{s}-{i}.png')
    if P.errors: print('page errors:', *sorted(set(P.errors)), sep='\n  ')
    P.close(); print(f'worst: {worst:.3f}% of pixels')
