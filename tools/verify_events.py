"""Play the same interactions on two versions of the page and compare the frames, to catch work that was skipped but shouldn't have been.

    python tools/verify_events.py --rev e14f186 --rev .
"""
import argparse, base64, io, numpy as np
from PIL import Image
from bench import Pages, diff
AT = "snap([Math.sin(%s)*.6,.1+Math.cos(%s*.7)*.4,.8])"
QUIETEN = ';if("drift"in st)st.drift=0'               # versions that still had drifting cells
rest = 170                                             # frames of nothing first, so every skip is in force when the event comes
EVENTS = {                                             # frame: script. Shots are taken 1, 10 and 60 frames after the last one.
    'paint':        {rest: 'st.view="paint";Object.assign(st,KITS[1].st());sync();strokeStart('+AT%(0,0)+')', **{rest+i: 'strokeTo('+AT%(i*.1, i*.1)+')' for i in range(1, 15)}, rest+15: 'strokeEnd()'},
    'comb':         {rest: 'st.view="paint";Object.assign(st,KITS[6].st());sync();strokeStart('+AT%(0,0)+')', **{rest+i: 'strokeTo('+AT%(i*.1, i*.1)+')' for i in range(1, 15)}, rest+15: 'strokeEnd()'},
    'fill, undo':   {rest: 'Object.assign(st,KITS[0].st());$("fill").onclick()', rest+20: '$("undo").onclick()'},
    'pet':          {rest+i: 'hold={...(hold||{at:null,dir:[0,0,0]}),down:true,to:'+AT%(i*.1, i*.1)+'}' for i in range(15)},
    'pet, let go':  {**{rest+i: 'hold={...(hold||{at:null,dir:[0,0,0]}),down:true,to:'+AT%(i*.1, i*.1)+'}' for i in range(15)}, rest+15: 'hold=null', rest+300: ''},
    'cells':        {rest: '$("vCells").onclick()'},
    'cells to fur': {rest: '$("vCells").onclick()', rest+150: '$("vFur").onclick()'},
    'fur in cells': {rest: '$("vCells").onclick()', rest+100: 'st.vary=.9;shiftAll(1,.2);shift=null;st.spike=.2', rest+150: '$("vFur").onclick()', rest+230: ''},
    **{f'{k} slider': {rest: f'(()=>{{const s=$("s-{k}");s.value={v};s.dispatchEvent(new Event("input"));s.dispatchEvent(new Event("change"))}})()'} for k, v in
       dict(cells=600, k=8, spike=.85, base=.2, clump=.1, droop=1.2, flick=0, vary=1, irr=0, strands=60).items()},
    'more strands': {rest: 'st.strands=60', rest+100: 'st.strands=200'},
    'new cells':    {rest: 'st.seed=77'},
    'reset':        {rest: 'st.vary=1;st.cells=500', rest+30: '$("reset").onclick()'+QUIETEN},
}
JS = r"""async([shape,ev,last])=>{await B.scene({shape,st:{}});const out=[];
 for(let i=0;i<=last+60;i++){if(ev[i])__ev(ev[i]);B.step({},i);if([1,10,60].includes(i-last))out.push(__ev('cv').toDataURL())}
 __ev('undo=[];redo=[];stroke=shift=null;clearTimeout(packT);packT=0');localStorage.clear();const e=B.gl.getError();if(e)console.error('GL error '+e);return out}"""
SWAP = r"""async()=>{await B.scene({shape:'ball',st:{}});for(let i=0;i<170;i++)B.step({},i);const out=[];
 for(const s of['cat','ball','tetra','wolf','cat']){await __ev('setShape')(s);__ev('vel=[0,0]');for(let i=0;i<120;i++)B.step({},i);out.push(__ev('cv').toDataURL())}return out}"""
LOSE = r"""async()=>{await B.scene({shape:'cat',st:{}});for(let i=0;i<170;i++)B.step({},i);const x=B.gl.getExtension('WEBGL_lose_context'),w=()=>new Promise(r=>setTimeout(r,300));
 x.loseContext();await w();x.restoreContext();await w();for(let i=0;i<120;i++)B.step({},i);return[__ev('cv').toDataURL()]}"""
# Both pages share one localStorage, so autosave is switched off: a map painted in one would turn up in the other.
QUIET = "localStorage.clear();__ev(\"pack=async()=>{}\")"
if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--rev', action='append', required=True); a = ap.parse_args(); assert len(a.rev) == 2; P = Pages(a.rev, size=(1100, 720)); worst = 0
    for p in P.p.values(): p.evaluate(QUIET)
    img = lambda u: np.asarray(Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGB')).astype(int)
    def show(name, js, arg=None):
        global worst
        x, y = [[img(u) for u in P.p[r].evaluate(js, arg)] for r in a.rev]; d = [diff(p, q) for p, q in zip(x, y)]; moved = diff(x[0], x[-1])['mean'] if len(x) > 1 else 0; worst = max(worst, *(q['over8'] for q in d))
        print(f'{name:<24}'+' | '.join(f"{q['mean']:.4f} {q['over8']:6.3f}%" for q in d), flush=True)
    print('mean difference and share of pixels off by >8, at 1, 10 and 60 frames after the event')
    for s in ('ball', 'cat'):
        for n, ev in EVENTS.items(): show(f'{s}, {n}', JS, [s, {str(k): v for k, v in ev.items()}, max(ev)])
    show('switching shapes', SWAP); show('context lost', LOSE)
    if P.errors: print('page errors:', *sorted(set(P.errors)), sep='\n  ')
    P.close(); print(f'worst: {worst:.3f}% of pixels')
