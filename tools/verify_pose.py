"""Check that the fur follows a mesh that moves, using nothing but setPose().

    python tools/verify_pose.py [--shots folder]

Turning the mesh under a still camera must give the same picture as turning the camera round a still mesh. The light goes
with the camera, so any data left behind in the old pose shows up as a difference. Trailing is off for that, as the turn is a
jump. It gets its own checks: the same movement at other frame rates, and coming to rest without a jerk. Then the cat is bent and twisted, which has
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
 async turn(c,a,mesh){await B.scene(c);__ev('st.loose=0');__ev('SF').at=[0,__ev('SF').at[1],0];__ev('shape().blob=[SF.at[0],SF.at[2],3]');if(mesh)V.set(()=>[-a,0]);else V.rest(), __ev('st.yaw+='+a);for(let i=0;i<50;i++)B.step(c,i);return __ev('cv').toDataURL()},
 async bend(c,at){await B.scene(c);const out=[];for(let i=0;i<=Math.max(...at);i++){const t=i/20;V.set((x,y)=>[(y+.3)*.9*Math.sin(t),(y+1)*.22*Math.sin(t*1.3)]);B.step(c,i);if(at.includes(i))out.push(__ev('cv').toDataURL())}
  V.rest();return out},
 // Bend by drawing into poseTexture() with a shader, as GPU skinning would, or by setPose() with the same numbers.
 async skin(c,gpu){await B.scene(c);V.rest();for(let i=0;i<30;i++){const a=.5*Math.sin(i/9),b=.2*Math.sin(i/7);
   if(!gpu)V.set((x,y)=>[a*y,b*(y-__ev('SF.floor'))]);else{const t=__ev('poseTexture()'),g=__ev('G'),gl=g.gl,M=__ev('SF');
    if(!V.pr||V.gl!==gl){V.gl=gl;const s=(k,x)=>{const o=gl.createShader(k);gl.shaderSource(o,'#version 300 es\nprecision highp float;precision highp int;\n'+x);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(o));return o},p=V.pr=gl.createProgram();
     gl.attachShader(p,s(gl.VERTEX_SHADER,`uniform sampler2D rest;uniform vec3 c;uniform vec2 ab;uniform int half_;flat out vec3 o_;
      void main(){ivec2 z=textureSize(rest,0);int h=z.y/2;ivec2 at=ivec2(gl_VertexID%512,gl_VertexID/512);vec3 p=texelFetch(rest,at,0).xyz,n=texelFetch(rest,at+ivec2(0,h),0).xyz;
      float a=ab.x*p.y,b=ab.y*(p.y-c.y);p-=c;mat3 R=mat3(cos(a),0,-sin(a),0,1,0,sin(a),0,cos(a)),Q=mat3(cos(b),-sin(b),0,sin(b),cos(b),0,0,0,1);
      o_=half_==0?Q*R*p+c:Q*R*n;gl_PointSize=1.;gl_Position=vec4((vec2(at+ivec2(0,half_*h))+.5)/vec2(z)*2.-1.,0,1);}`));
     gl.attachShader(p,s(gl.FRAGMENT_SHADER,'flat in vec3 o_;out vec4 o;void main(){o=vec4(o_,0);}'));gl.linkProgram(p);V.fb=gl.createFramebuffer();V.va=gl.createVertexArray()}
    const n=M.P.length/3,h=Math.ceil(n/512)*2,u=k=>gl.getUniformLocation(V.pr,k);gl.bindFramebuffer(gl.FRAMEBUFFER,V.fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('cannot draw into the vertex texture');
    gl.viewport(0,0,512,h);gl.disable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);const was=gl.getParameter(gl.VERTEX_ARRAY_BINDING);gl.bindVertexArray(V.va);gl.useProgram(V.pr);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,g.rest);gl.uniform1i(u('rest'),0);gl.uniform3f(u('c'),M.at[0],M.floor,M.at[2]);gl.uniform2f(u('ab'),a,b);
    for(const k of[0,1]){gl.uniform1i(u('half_'),k);gl.drawArrays(gl.POINTS,0,n)}gl.bindVertexArray(was);gl.bindFramebuffer(gl.FRAMEBUFFER,null)}
   B.step(c,i)}
  const u=__ev('cv').toDataURL();V.rest();for(let i=0;i<3;i++)B.step(c,i);return[u,__ev('cv').toDataURL()]},
 // Pet or paint by dragging across the screen. The hand must land on the same fur however the mesh was turned.
 async touch(c,a,mesh,paint){await B.scene(c);__ev('st.loose=0');const M=__ev('SF');M.at=[0,M.at[1],0];__ev('shape().blob=[0,0,3]');V.rest();if(mesh)V.set(()=>[-a,0]);else __ev('st.yaw+='+a);B.step(c,0);
  if(paint)__ev('Object.assign(st,KITS[0].st())');const r=__ev('cv').getBoundingClientRect(),q=__ev('cam');let hits=0;
  for(let i=0;i<=30;i++){const e={clientX:r.left+q.cx-90+i*5,clientY:r.top+q.cy+40*Math.sin(i/6)},p=__ev('aim')(e);if(p){hits++;if(!paint){window.hp=p;__ev('hold=hold||{at:null,down:true,dir:[0,0,0]};hold.to=hp')}else if(!i||!__ev('!!stroke'))__ev('strokeStart')(p);else __ev('strokeTo')(p)}B.step(c,i)}
  if(paint)__ev('strokeEnd')();for(let i=0;i<(paint?170:1);i++)B.step(c,i);const u=__ev('cv').toDataURL();__ev('hold=null');return[u,hits]},
 // Trailing: shake the mesh for a second at some frame rate, and look at the end of it. Then let it settle.
 async shake(c,fps,loose,after){await B.scene(c);__ev('st.loose='+loose);V.rest();const out=[],end=Math.round(fps);for(let i=0;i<=end;i++){const t=i/fps;V.set((x,y)=>[(y+1)*.35*Math.sin(t*9),0]);B.step(c,i,1/fps)}out.push(__ev('cv').toDataURL());
  if(after){for(let i=0;i<after;i++){B.step(c,i,1/fps);if(i>150)out.push(__ev('cv').toDataURL())}}return out},
 async back(c,move){await B.scene(c);__ev('st.loose=0');V.rest();for(let i=0;i<40;i++){if(move)V.set((x,y)=>[y*Math.sin(i/9),0]);B.step(c,i)}if(move)V.rest();for(let i=0;i<5;i++)B.step(c,i);return __ev('cv').toDataURL()}}"""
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
    print('dragging a hand or brush over a turned mesh against a turned camera (and, for scale, against no touch)')
    for s in ('ball', 'wolf', 'cat'):
        for name, st, paint in (('pet', dict(view='pet'), 0), ('paint', dict(view='paint'), 1)):
            c = dict(shape=s, st=st); (x, h), (y, _) = (p.evaluate('([c,m,q])=>V.touch(c,1.1,m,q)', [c, m, paint]) for m in (1, 0)); z = p.evaluate('([c])=>V.turn(c,1.1,1)', [c])
            d, e = diff(img(x), img(y)), diff(img(x), img(z)); worst = max(worst, d['over8']); print(f"{s+', '+name:<25} {d['mean']:7.3f} {d['over8']:7.3f}%   ({e['over8']:.1f}%, {h} of 31 on the fur)", flush=True)
    print('shaking the mesh for a second at 30 and 144 frames a second against 60 (and, for scale, against no trailing)')
    for s in ('ball', 'wolf', 'cat'):
        c = dict(shape=s, st={}); y, z = (img(p.evaluate('([c,l])=>V.shake(c,60,l,0)', [c, l])[0]) for l in (.5, 0))
        for f in (30, 144): d = diff(img(p.evaluate('([c,f])=>V.shake(c,f,.5,0)', [c, f])[0]), y); print(f"{s+f', {f}':<25} {d['mean']:7.3f} {d['over8']:7.3f}%   ({diff(y, z)['over8']:.1f}%)", flush=True)
        a = [img(u) for u in p.evaluate('([c])=>V.shake(c,60,.5,200)', [c])]; jerk = max(diff(u, v)['over8'] for u, v in zip(a[1:], a[2:])); d = diff(a[-1], z); worst = max(worst, jerk, d['over8'])
        print(f"{s+', settled':<25} {d['mean']:7.3f} {d['over8']:7.3f}%   (largest step on the way: {jerk:.3f}%)", flush=True)
    print('posed by a shader against posed by script, then both back at rest')
    for s in ('ball', 'wolf', 'cat'):
        x, y = (p.evaluate('([c,g])=>V.skin(c,g)', [dict(shape=s, st={}), g]) for g in (1, 0))
        for n, i in (('bent', 0), ('back', 1)): d = diff(img(x[i]), img(y[i])); worst = max(worst, d['over8']); print(f"{s+', '+n:<25} {d['mean']:7.3f} {d['over8']:7.3f}%", flush=True)
        if out: Image.fromarray(img(x[0]).astype('uint8')).save(out/f'skin-{s}.png')
    if out:
        for s in ('cat', 'wolf'):
            for i, u in enumerate(p.evaluate('([c,a])=>V.bend(c,a)', [dict(shape=s, st={}), [0, 25, 50, 75, 100, 125]])): Image.fromarray(img(u).astype('uint8')).save(out/f'bend-{s}-{i}.png')
    if P.errors: print('page errors:', *sorted(set(P.errors)), sep='\n  ')
    P.close(); print(f'worst: {worst:.3f}% of pixels')
