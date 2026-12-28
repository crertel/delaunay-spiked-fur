"""Time each render pass, and grab matched frames, for any version of index.html.

    python tools/bench.py                          # the working copy
    python tools/bench.py --rev e14f186            # the same scenes on an old commit
    python tools/bench.py --rev e14f186 --rev .    # both, interleaved, plus a pixel comparison

Seed, viewport, pixel ratio, camera, strand count and time step are fixed, and the page's own loop (with its automatic
quality reduction) never runs. The hook is injected while the page loads, so nothing here is needed inside index.html.
GPU times come from EXT_disjoint_timer_query_webgl2, one query per draw call; "wall" is a separate run without queries.
Needs Playwright and a Chromium: set CHROMIUM to its path to use a system one. nix-shell tools/ provides the rest.
"""
import argparse, functools, http.server, io, json, os, subprocess, threading
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PASSES = ['pet', 'cell', 'bake', 'lag', 'pose', 'shadow', 'back', 'skin', 'fur']
HOOK = """window.__ev=s=>eval(s);raf=1;      // raf=1: tick() believes a frame is already queued, so the page's loop stays idle
start();"""
LIB = r"""
window.B={
 ev:s=>__ev(s),
 // The point of the skin nearest p, the same way in every version: from the texels of the maps.
 snap(p){const{list:L,TP:A,TN:N}=__ev('SF');let b=9,o=0;for(const q of L){const d=(A[q]-p[0])**2+(A[q+1]-p[1])**2+(A[q+2]-p[2])**2;if(d<b){b=d;o=q}}return{p:[...A.subarray(o,o+3)],n:[...N.subarray(o,o+3)]}},
 // Wrap every draw call in a timer query named after the program it uses.
 arm(){const g=__ev('G'),gl=g.gl;if(B.gl===gl)return;B.gl=gl;B.x=gl.getExtension('EXT_disjoint_timer_query_webgl2');B.live=[];B.on=false;B.out={};
  const names=new Map();for(const k in g)if(g[k]&&g[k].p instanceof WebGLProgram)names.set(g[k].p,{dep:'shadow',bare:'shadow',depth:'shadow'}[k]||k);
  let cur='?';const up=gl.useProgram;gl.useProgram=function(p){cur=names.get(p)||'?';return up.call(gl,p)};
  for(const f of['drawArrays','drawElements','drawArraysInstanced']){const d=gl[f];gl[f]=function(...a){if(!B.on||!B.x)return d.apply(gl,a);
    const q=gl.createQuery();gl.beginQuery(B.x.TIME_ELAPSED_EXT,q);d.apply(gl,a);gl.endQuery(B.x.TIME_ELAPSED_EXT);B.live.push([B.frame,cur,q])}}},
 // Untimed work after every frame. Without it a faster version leaves the GPU idle, the GPU lowers its clock, and every pass looks slower.
 ballast(){const gl=B.gl;if(!B.bp){const c=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);return o},p=B.bp=gl.createProgram();
   gl.attachShader(p,c(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){gl_Position=vec4(vec2(gl_VertexID%2,gl_VertexID/2)*4.-1.,0,1);}'));
   gl.attachShader(p,c(gl.FRAGMENT_SHADER,'#version 300 es\nprecision highp float;out vec4 o;void main(){vec4 v=gl_FragCoord*.001;for(int i=0;i<900;i++)v=sin(v.yzwx*1.7+v);o=v;}'));gl.linkProgram(p);
   B.bt=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,B.bt);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA8,1024,1024);B.bf=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,B.bf);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,B.bt,0)}
  const on=B.on;B.on=false;gl.useProgram(B.bp);gl.disable(gl.DEPTH_TEST);gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);gl.bindFramebuffer(gl.FRAMEBUFFER,B.bf);gl.viewport(0,0,1024,1024);gl.drawArrays(gl.TRIANGLES,0,3);gl.bindFramebuffer(gl.FRAMEBUFFER,null);B.on=on},
 async drain(){const gl=B.gl;let bad=false;while(B.live.length){const[f,n,q]=B.live[0];if(!gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE)){await new Promise(r=>setTimeout(r,1));continue}
   (B.out[f]??={})[n]=(B.out[f][n]||0)+gl.getQueryParameter(q,gl.QUERY_RESULT)/1e6;gl.deleteQuery(q);B.live.shift()}
   if(B.x&&gl.getParameter(B.x.GPU_DISJOINT_EXT))B.out={};},
 async scene(c){
  const coat=Math.min(c.st?.coat||0,__ev('COATS.length')-1);c={...c,st:{...c.st,coat}};          // older versions have fewer coats
  __ev(`Object.assign(st,DEF(),${JSON.stringify({strands:150,seed:4,drift:0,wind:0,...c.st,shape:c.shape})});quality=1`);
  await __ev(`setShape`)(c.shape,true);
  __ev(`Object.assign(st,shape0(${JSON.stringify(c.shape)}),${JSON.stringify(c.st||{})});if(typeof driftT!=='undefined')driftT=0;if(typeof windT!=='undefined')windT=0;grow=st.view==='cells'?0:1;vel=[0,0];hold=ringAt=null;petLeft=0;patchDirty=false;if(typeof sway!=='undefined'){moving=false;moveBy=moveT=0;setPose(SF.P,SF.N)}if(G)G.fresh=true`);
  B.arm()},
 step(c,i,dt=1/60){if(c.spin)__ev(`st.yaw+=${c.spin}`);
  if(c.pet){const a=i*.12;__ev(`hold=hold||{at:null,down:true,dir:[0,0,0]};hold.to=B.snap([${Math.sin(a)*.6},${Math.cos(a*.7)*.4},.9])`)}
  if(c.js)__ev(c.js);
  const t=performance.now();if(c.sway&&__ev("typeof sway!=='undefined'")){__ev('moving=true');__ev('sway')(dt)}__ev('render')(dt,dt);return performance.now()-t},
 sync(){B.gl.readPixels(0,0,1,1,B.gl.RGBA,B.gl.UNSIGNED_BYTE,new Uint8Array(4))},
 async run(c,n,warm){await B.scene(c);const cpu=[];for(let i=0;i<warm;i++){B.step(c,i);B.ballast();if(i%8===7)B.sync()}
  B.out={};B.on=true;for(let i=0;i<n;i++){B.frame=i;cpu.push(B.step(c,warm+i));B.ballast();if(i%8===7){B.on=false;await B.drain();B.on=true}}B.on=false;await B.drain();
  B.sync();const t=performance.now();for(let i=0;i<n;i++){B.step(c,warm+n+i);if(i%4===3)B.sync()}B.sync();
  return{frames:Object.values(B.out),cpu,wall:(performance.now()-t)/n}},
 async shots(c,at){await B.scene(c);const out=[];for(let i=0;i<=Math.max(...at);i++){B.step(c,i);if(at.includes(i))out.push(__ev('cv').toDataURL('image/png'))}return out}
};"""
SCENES = {
    **{f'{s} still': dict(shape=s, st={}) for s in ('ball', 'wolf', 'tetra', 'cat')},
    # Older versions had drifting cells and wind on one setting, drift. Give them both, to time what each did when idle.
    **{f'{s} moving': dict(shape=s, st=dict(drift=.25, wind=.25)) for s in ('ball', 'wolf', 'tetra', 'cat')},
    # The Move button: every vertex moves every frame. Versions without it hold still.
    **{f'{s} swaying': dict(shape=s, st={}, sway=1) for s in ('ball', 'wolf', 'tetra', 'cat')},
    'ball turning': dict(shape='ball', st={}, spin=.02),
    'cat petting': dict(shape='cat', st=dict(view='pet'), pet=1),
    'cat colour maps': dict(shape='cat', st=dict(coat=4)),
    'cat 4x away': dict(shape='cat', st=dict(far=4)),
    'cat 8x away': dict(shape='cat', st=dict(far=8)),
    'cat 1000 cells': dict(shape='cat', st=dict(cells=1000)),
    'ball cells view': dict(shape='ball', st=dict(view='cells')),
}

def source(rev):
    html = (ROOT/'index.html').read_text() if rev == '.' else Path(rev).read_text() if rev.endswith('.html') else subprocess.check_output(['git', 'show', f'{rev}:index.html'], cwd=ROOT, text=True)
    assert html.count('\nstart();\n') == 1, f'{rev}: no start() to hook'
    return html.replace('\nstart();\n', '\n'+HOOK+'\n')

class Pages:
    """One browser with one page per version, served from the repo with index.html swapped."""
    def __init__(self, revs, size=(1440, 900), dpr=1, angle='gl', init=''):
        h = functools.partial(type('Q', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None}), directory=str(ROOT))
        self.srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h); threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.pw = sync_playwright().start()
        self.b = self.pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'), headless=False, args=['--headless=new', '--ignore-gpu-blocklist', '--enable-gpu', f'--use-angle={angle}', *(['--enable-features=Vulkan'] if angle == 'vulkan' else [])])
        self.p, self.errors = {}, []
        for r in revs:
            pg = self.b.new_page(viewport=dict(width=size[0], height=size[1]), device_scale_factor=dpr)
            html = source(r); pg.route('**/*fonts.g*', lambda x: x.abort())
            pg.route('**/index.html', (lambda html: lambda x: x.fulfill(body=html, content_type='text/html'))(html))
            pg.on('pageerror', lambda e, r=r: self.errors.append(f'{r}: {e}')); pg.on('console', lambda m, r=r: m.type in ('error', 'warning') and 'ERR_FAILED' not in m.text and self.errors.append(f'{r}: {m.text}'))
            pg.add_init_script(init); pg.goto(f'http://127.0.0.1:{self.srv.server_port}/index.html'); pg.evaluate(LIB)
            pg.wait_for_function("__ev('!!SF')"); assert pg.evaluate("__ev('!!G')"), pg.evaluate("document.getElementById('note').textContent")
            self.p[r] = pg
    def gpu(self): return next(iter(self.p.values())).evaluate("(()=>{const g=__ev('G').gl;return g.getParameter(g.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)})()")
    def shots(self, r, scene, at): return [np.asarray(Image.open(io.BytesIO(__import__('base64').b64decode(u.split(',')[1]))).convert('RGB')).astype(int) for u in self.p[r].evaluate('([c,a])=>B.shots(c,a)', [scene, at])]
    def close(self): self.b.close(); self.pw.stop(); self.srv.shutdown()

def diff(a, b):
    d = np.abs(a-b).max(-1); return dict(mean=float(d.mean()), over8=float((d > 8).mean()*100), max=int(d.max()))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rev', action='append', help='a commit, a path to an .html file, or . for the working copy'); ap.add_argument('--scene', action='append'); ap.add_argument('--frames', type=int, default=120); ap.add_argument('--warm', type=int, default=60)
    ap.add_argument('--rounds', type=int, default=2); ap.add_argument('--dpr', type=float, default=1); ap.add_argument('--angle', default='gl'); ap.add_argument('--json'); ap.add_argument('--shots', help='folder for the matched frames')
    a = ap.parse_args(); revs = a.rev or ['.']; P = Pages(revs, dpr=a.dpr, angle=a.angle); print(P.gpu()); res = {}
    names = [n for n in SCENES if not a.scene or any(s in n for s in a.scene)]
    print(f"{'GPU ms, median':<17}{'version':<12}"+''.join(f'{p:>8}' for p in PASSES)+f"{'sum':>8}{'p95':>8}{'wall':>8}{'cpu':>7}")
    for n in names:
        got = {r: dict(frames=[], cpu=[], wall=[]) for r in revs}
        for _ in range(a.rounds):                      # interleaved, so clocks and heat treat the versions alike
            for r in revs:
                x = P.p[r].evaluate('([c,n,w])=>B.run(c,n,w)', [SCENES[n], a.frames, a.warm]); got[r]['frames'] += x['frames']; got[r]['cpu'] += x['cpu']; got[r]['wall'].append(x['wall'])
        for r in revs:
            f = got[r]['frames']; tot = [sum(x.values()) for x in f] or [0]; row = {p: float(np.median([x.get(p, 0) for x in f] or [0])) for p in PASSES}
            row.update(sum=float(np.median(tot)), p95=float(np.percentile(tot, 95)), wall=min(got[r]['wall']), cpu=float(np.median(got[r]['cpu']))); res.setdefault(n, {})[r] = row
            print(f'{n:<17}{Path(r).name[-11:]:<12}'+''.join(f'{row[p]:8.3f}' for p in PASSES)+f"{row['sum']:8.3f}{row['p95']:8.3f}{row['wall']:8.2f}{row['cpu']:7.2f}", flush=True)
        if len(revs) == 2 or a.shots:
            s = {r: P.shots(r, SCENES[n], [0, 45, 90]) for r in revs}
            if len(revs) == 2: d = [diff(x, y) for x, y in zip(*s.values())]; res[n]['diff'] = d; print(' '*17+'pixels: '+' | '.join(f"mean {x['mean']:.4f}, {x['over8']:.3f}% differ by >8, max {x['max']}" for x in d), flush=True)
            if a.shots:
                Path(a.shots).mkdir(parents=True, exist_ok=True)
                for r in revs: Image.fromarray(s[r][-1].astype('uint8')).save(Path(a.shots)/f"{n.replace(' ', '-')}-{Path(r).name}.png")
    if P.errors: print('page errors:', *sorted(set(P.errors)), sep='\n  ')
    if a.json: Path(a.json).write_text(json.dumps(res, indent=1))
    P.close()
