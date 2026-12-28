"""Time what the main thread does while someone is using the page: brushing, dragging sliders, moving the pointer.

    python tools/bench_input.py --rev e14f186 --rev .
"""
import argparse
from bench import Pages
from pathlib import Path
JS = r"""async c=>{
 await B.scene(c);const E=__ev,r={},med=a=>a.sort((x,y)=>x-y)[a.length>>1];
 const T=(k,n,f)=>{const a=[];for(let i=0;i<n;i++){const t=performance.now();f(i);a.push(performance.now()-t)}r[k]=med(a)};
 for(let i=0;i<20;i++)B.step(c,i);B.sync();
 // Run what the page queues for the next frame straight away, so it lands inside the timing.
 const raf=window.requestAnimationFrame;let q=[];window.requestAnimationFrame=f=>(q.push(f),q.length);const flush=()=>{const x=q;q=[];x.forEach(f=>f(0))};
 E('st.view="paint";sync()');flush();
 const spots=[...Array(600)].map((_,i)=>B.snap([Math.sin(i/20)*.7,Math.cos(i/20*.7)*.4,.8])),at=a=>spots[Math.round(a*20)%600],dab=E('dab'),render=E('render');
 T('dab, small brush',30,i=>dab(at(i*.1),.1,.5,[[0,.5],[1,.5],[2,.5],[3,.5]]));
 T('dab, default brush',30,i=>dab(at(i*.1),.34,.5,[[0,.5],[1,.5],[2,.5],[3,.5]]));
 T('dab, comb',30,i=>dab(at(i*.1),.34,.5,[],1.2,[0,-1,0]));
 E('strokeStart')(at(0));flush();const to=E('strokeTo');
 T('paint: event + frame',30,i=>{to(at((i+1)*.15));flush();render(1/60,1/60);B.sync()});E('strokeEnd()');flush();
 E('st.view="fur";sync()');const slide=(id,v)=>{const s=document.getElementById('s-'+id);s.value=v;s.dispatchEvent(new Event('input'))};
 T('spikiness slider + frame',20,i=>{slide('k',2+i*.2);flush();render(1/60,1/60);B.sync()});document.getElementById('s-k').dispatchEvent(new Event('change'));flush();
 T('cells slider + frame',20,i=>{slide('cells',300+i*20);flush();render(1/60,1/60);B.sync()});
 T('new cells + frame',20,i=>{E('st.seed=(st.seed%9999)+1;patchDirty=true');render(1/60,1/60);B.sync()});
 T('pointer to surface',60,i=>E('aim')({clientX:400+i*5,clientY:450+i*2}));
 window.requestAnimationFrame=raf;clearTimeout(E('packT'));return r}"""
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--rev', action='append'); a = ap.parse_args(); revs = a.rev or ['.']
    P = Pages(revs)
    for s in ('ball', 'cat'):
        g = [P.p[r].evaluate(JS, dict(shape=s, st={})) for r in revs]
        print(f'{s+", ms median":<28}'+''.join(f'{Path(r).name[-11:]:>12}' for r in revs))
        for k in g[0]: print(f'{k:<28}'+''.join(f'{x[k]:12.2f}' for x in g))
    if P.errors: print(*sorted(set(P.errors)), sep='\n')
    P.close()
