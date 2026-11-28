import os
URL=os.environ.get('PIANOLAB_URL','http://localhost:8765/index.html')
MIDI_DIR=os.path.expanduser(os.environ.get('PIANOLAB_MIDI_DIR','~/Downloads'))
LAUNCH={'executable_path':os.environ['PIANOLAB_CHROME']} if os.environ.get('PIANOLAB_CHROME') else {}
os.makedirs('shots',exist_ok=True)
import asyncio, glob, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH,args=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--autoplay-policy=no-user-gesture-required'])
        c=await b.new_context(viewport={'width':1280,'height':1000},permissions=['microphone'])
        pg=await c.new_page(); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and 'favicon' not in m.text and '404' not in m.text and errs.append(m.text))
        await pg.goto(URL); await pg.wait_for_timeout(500)
        await pg.click('#t-song')
        await pg.set_input_files('#gFile',glob.glob(os.path.join(MIDI_DIR,'*Travelers*.mid'))[0]); await pg.wait_for_timeout(300)
        await pg.fill('#gTo','2'); await pg.dispatch_event('#gTo','change')
        await pg.click('#gFree'); await pg.wait_for_timeout(300)
        # 1) real live run with fake mic for a few seconds
        await pg.click('#fsGo'); await pg.wait_for_timeout(9500)
        print('live sub:',await pg.text_content('#fsSub'))
        await pg.screenshot(path='shots/fs_live.png')
        await pg.click('#fsStop'); await pg.wait_for_timeout(500)
        print('after stop sub:',await pg.text_content('#fsSub'),'| res shown',await pg.is_visible('#fsRes'))
        # 2) synthetic take with known errors -> check analysis
        r=await pg.evaluate('''()=>{const notes=__pl.fsNotes();const fr=[];const plan=notes.map((n,i)=>({dt: i==1?0.25: i==3?-0.15:0, dc: i==2?-60: i==4?+30:0, oct:-12, skip:i==5, wrong:i==6?2:0}));
          for(let t=-0.5;t<notes[notes.length-1].e+0.4;t+=1/60){let m=null;for(let i=0;i<notes.length;i++){const n=notes[i],q=plan[i];if(q.skip)continue;if(t>=n.s+q.dt&&t<n.e-0.03){m=n.p+q.oct+q.wrong+q.dc/100}}fr.push({t,m})}
          const R=__pl.fsAnalyze(notes,fr);__pl.fsTest(notes,fr.map(f=>{if(f.m==null)return {...f,y:null,c:null};let b=notes[0],bd=1e9;for(const n of notes){const d=f.t<n.s?n.s-f.t:f.t>n.e?f.t-n.e:0;if(d<bd){bd=d;b=n}}const y=f.m+12*Math.round((b.p-f.m)/12);return {...f,y,c:bd===0?Math.round((y-b.p)*100):null}}));return R.map(r=>[r.st,r.cents,r.ms,r.sung,Math.round(r.tune*100)])}''')
        for i,x in enumerate(r): print(i,x)
        print('figs',[await pg.text_content(s) for s in ['#rHit','#rPitch','#rTime','#rTune']])
        print('trend',await pg.text_content('#rTrend'))
        print('work',await pg.inner_text('#rWork'))
        el=await pg.query_selector('#fsBand'); await el.screenshot(path='shots/fs_after.png')
        await pg.set_viewport_size({'width':400,'height':900}); await pg.wait_for_timeout(300)
        print('phone scrollWidth',await pg.evaluate('document.documentElement.scrollWidth'))
        print('ERRORS',errs); await b.close()
asyncio.run(main())
