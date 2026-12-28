"""Every render in the report. Each is the live page's own shader, driven by hand; ablations edit its source text first."""
import json,sys,re,threading,http.server,functools,base64,io,os,time
from PIL import Image
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SRC=open(ROOT/'index.html').read()
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(ROOT))); threading.Thread(target=srv.serve_forever,daemon=True).start()
BASE=f'http://127.0.0.1:{srv.server_port}/'
INIT="""window.__q=[];window.requestAnimationFrame=f=>(__q.push(f),__q.length);window.__t=1000;window.__step=(d=33)=>{const q=__q;__q=[];__t+=d;q.forEach(f=>f(__t));return q.length};localStorage.clear();localStorage.setItem('spikefur',%s);"""
WOLF=dict(shape='wolf',cells=420,clump=.75,vary=.35); CAT=dict(shape='cat',cells=480,clump=.55,vary=.35)
def html(ground='#ffffff',defaults={},patch=[]):
    s=SRC.replace('Math.min(devicePixelRatio||1,2)','(devicePixelRatio||1)')
    if ground: s=re.sub(r"g:\['#\w+','#\w+'\]",f"g:['{ground}','{ground}']",s)
    for k,v in defaults.items(): s,n=re.subn(r"(\['%s','[^']*',[\d.]+,[\d.]+,[\d.]+,)[\d.]+"%k,r"\g<1>%s"%v,s); assert n==1,k
    for a,b in patch: assert s.count(a)>=1,a; s=s.replace(a,b)
    return s
class Shot:
    def __init__(s,b,state,dpr=2,vp=(640,720),**h):
        s.pg=b.new_context(viewport={'width':vp[0],'height':vp[1]},device_scale_factor=dpr).new_page(); s.pg.on('pageerror',lambda e:print('ERR',e)); s.pg.on('console',lambda m:m.type=='error' and 'ERR_' not in m.text and print('LOG',m.text[:300])); body=html(**h)
        s.pg.route('**/*fonts.g*',lambda r:r.abort()); s.pg.route('**/index.html',lambda r:r.fulfill(body=body,content_type='text/html')); s.pg.add_init_script(INIT%json.dumps(json.dumps({'drift':0,'strands':240,**state}))); s.pg.goto(BASE+'index.html')
        for _ in range(100):
            s.pg.wait_for_timeout(50)
            if s.pg.evaluate("document.getElementById('mapNote').textContent.length>0"): break
        s.pg.wait_for_timeout(250)
    def step(s,d=33,n=1): [s.pg.evaluate(f"__step({d})") for _ in range(n)]
    def set(s,k,v,done=True): s.pg.evaluate("([k,v,d])=>{const e=document.getElementById('s-'+k);e.value=v;e.dispatchEvent(new Event('input'));if(d)e.dispatchEvent(new Event('change'))}",[k,v,done])
    def grab(s,name,box=None,q=90,size=None):
        s.step(1); u=s.pg.evaluate("()=>{return document.getElementById('gl').toDataURL('image/png')}") if False else s.pg.evaluate("()=>{const b=new Promise(r=>r());let u;const q=__q;__q=[];__t+=1;if(!q.length)document.getElementById('s-size').dispatchEvent(new Event('change'));(q.length?q:__q.splice(0)).forEach(f=>f(__t));u=document.getElementById('gl').toDataURL('image/png');return u}")
        im=Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGB'); w,h=im.size
        if box: im=im.crop(tuple(int(v*(w if i%2==0 else h)) for i,v in enumerate(box)))
        if size: im=im.resize(size,Image.LANCZOS)
        im.save(f'fig/{name}.jpg',quality=q,subsampling=0); print(name,im.size,round(time.time()-T0),flush=True)
    def tiles(s,name):
        s.step(1); s.pg.wait_for_timeout(50); s.step(1)
        for i in range(5):
            u=s.pg.evaluate("i=>document.querySelectorAll('#tiles canvas')[i].toDataURL()",i); Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).save(f'fig/{name}{i}.png')
    def stroke(s,pts,n=8,up=True,step=False):
        f=lambda p:(p[0],p[1]); m=s.pg.mouse; m.move(*f(pts[0])); m.down()
        for a,b in zip(pts,pts[1:]):
            for i in range(1,n+1):
                m.move(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n); s.pg.wait_for_timeout(6)
                if step: s.step(33)
        if up: m.up()
    def tap(s,q): s.pg.evaluate("q=>document.querySelector(q).click()",q)
    def kit(s,n): s.pg.evaluate("n=>[...document.querySelectorAll('#kits button')].find(b=>b.textContent===n).click()",n)
    def close(s): s.pg.context.close()
SQ=(.0781,.0,.9219,1)           # square crop of the 640x540 stage
def main(which):
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        def one(name,state={},box=SQ,**h): s=Shot(b,state,**h); s.grab(name,box); s.close()
        if 'ball' in which:
            one('uniform',defaults=dict(base=.30,spike=0)); one('cells',{'view':'cells'}); one('tent',dict(clump=0),defaults=dict(k=0)); one('noclump',dict(clump=0)); one('final')
            one('k0',defaults=dict(k=0)); one('k8',defaults=dict(k=8))
        if 'shade' in which:
            base='vec3 base=coat(clamp(q,0.,1.))*(.82+.36*vA.w);'; out='o=vec4(film(c),vA.z);\n}`;\nconst F_DEPTH'; sh='float sh=through(vP,.006,13.,5);'; ao=re.search(r'float ao=.*?;',SRC).group(0)
            one('sh1',patch=[(out,out.replace('film(c)','film(uMid*1.6)'))]); one('sh2',patch=[(base,'vec3 base=mix(uMid,uTip,.18);'),(sh,'float sh=1.;'),(ao,'float ao=1.;')]); one('sh3',patch=[(base,'vec3 base=mix(uMid,uTip,.18);')])
        if 'pet' in which:
            s=Shot(b,dict(view='pet',strands=20)); s.step(33,2); hi=lambda n,box=None:(s.set('strands',240),s.pg.evaluate("()=>document.getElementById('ring').style.display='none'"),s.pg.evaluate("()=>document.getElementById('petMap').style.cssText='width:1px;min-width:0;left:-9px'"),s.grab(n,box or SQ),s.set('strands',20),s.pg.evaluate("()=>document.getElementById('petMap').style.cssText='width:600px;left:20px;top:20px'"),s.grab(n+'m',(20/640,20/540,620/640,320/540)),s.step(1))
            s.pg.mouse.move(310,270); s.pg.mouse.down(); s.step(33,14); hi('pet1'); s.pg.mouse.up(); s.tap('#fluff'); s.pg.mouse.move(5,5); s.step(200,14)
            s.stroke([(190,240),(320,270),(430,370)],n=7,step=True); s.pg.mouse.move(5,5); hi('pet2'); s.step(200,6); hi('pet3'); s.step(200,14); hi('pet4'); s.close()
        if 'paint' in which:
            s=Shot(b,dict(view='paint',strands=20,size=.36,flow=.9)); s.step(33,2); kit=s.kit
            kit('Shave'); s.stroke([(200,300),(330,330),(440,300)]); kit('Spikes'); s.stroke([(230,180),(320,150),(420,190)]); kit('Wet'); kit('Shag'); s.stroke([(230,420),(330,440),(420,410)]); s.pg.mouse.move(5,5); s.step(33,2); s.tiles('map'); s.set('strands',240); s.grab('painted',SQ); s.close()
        if 'shapes' in which:
            for n,st in(('wolf',WOLF),('cat',CAT),('tetra',dict(shape='tetra'))): one(n+'_fur',st); one(n+'_cells',{**st,'view':'cells'})
            s=Shot(b,{**WOLF,'strands':20}); s.step(); s.tiles('wmap'); s.close()
        if 'tail' in which:
            one('tail0',{**CAT,'flick':0,'yaw':.2,'pitch':.3},box=(.30,.64,.80,1),dpr=3); one('tail1',{**CAT,'flick':1,'yaw':.2,'pitch':.3},box=(.30,.64,.80,1),dpr=3)
        if 'flick' in which:
            V=dict(yaw=1.0,pitch=.06)
            one('flick0',{**WOLF,**V,'flick':0},dpr=3); one('flick1',{**WOLF,**V,'flick':1},dpr=3)
            s=Shot(b,{**WOLF,**V,'strands':20,'flick':1},dpr=3); s.step(); s.set('flick',1,False); s.step(100,8); s.pg.evaluate("()=>{const e=document.getElementById('s-strands');e.value=240;e.dispatchEvent(new Event('input'))}"); s.grab('flick2',SQ); s.close()
            one('tail0',{**CAT,'flick':0,'yaw':.2,'pitch':.3},box=(.30,.64,.80,1),dpr=3); one('tail1',{**CAT,'flick':1,'yaw':.2,'pitch':.3},box=(.30,.64,.80,1),dpr=3)
        if 'comb' in which:
            s=Shot(b,dict(shape='tetra',view='paint',strands=20,size=.34,flow=.9,yaw=.5)); s.step(33,2); s.set('strands',240); s.grab('comb0',SQ); s.set('strands',20); s.step(); s.kit('Comb'); s.stroke([(230,390),(400,300)]); s.pg.mouse.move(5,5); s.tap('#fill'); s.step(33,2); s.tiles('cmap'); s.set('strands',240); s.grab('comb1',SQ); s.close()
            s=Shot(b,{**WOLF,'view':'paint','strands':20,'size':.30,'flow':.9,'yaw':1.0,'pitch':.06}); s.step(33,2); s.kit('Comb'); s.stroke([(285,300),(360,280),(430,190)]); s.stroke([(285,340),(370,330),(440,240)]); s.pg.mouse.move(5,5); s.step(33,2); s.set('strands',240); s.grab('comb2',SQ); s.close()
        if 'plate' in which:
            for n,st,c in(('pl_ball',{},0),('pl_wolf',WOLF,2),('pl_tetra',dict(shape='tetra'),1),('pl_cat',CAT,3)): one(n,{**st,'coat':c},ground=None)
        if 'cover' in which:
            s=Shot(b,{**WOLF,'yaw':.55,'pitch':.10,'strands':260},dpr=4,ground=None); s.grab('cover',None,q=95); s.close()
        b.close()
T0=time.time(); main(sys.argv[1:])
