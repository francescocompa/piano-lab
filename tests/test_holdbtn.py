import os
URL=os.environ.get('PIANOLAB_URL','http://localhost:8765/index.html')
MIDI_DIR=os.path.expanduser(os.environ.get('PIANOLAB_MIDI_DIR','~/Downloads'))
LAUNCH={'executable_path':os.environ['PIANOLAB_CHROME']} if os.environ.get('PIANOLAB_CHROME') else {}
os.makedirs('shots',exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH,args=['--autoplay-policy=no-user-gesture-required'])
        pg=await b.new_page(viewport={'width':1280,'height':900}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(300)
        # count live oscillators by hooking hold()
        await pg.evaluate("()=>{const C=window.AudioContext;window.__osc=0;const o=C.prototype.createOscillator;C.prototype.createOscillator=function(){const x=o.call(this);window.__osc++;const st=x.stop.bind(x);x.stop=(t)=>{window.__stops=(window.__stops||0)+1;return st(t)};return x}}")
        await pg.select_option('#fMode','ear'); await pg.wait_for_timeout(2500)
        bx=await (await pg.query_selector('#fAgain')).bounding_box()
        await pg.mouse.move(bx['x']+10,bx['y']+10); await pg.mouse.down(); await pg.wait_for_timeout(2500)
        a=await pg.evaluate('[window.__osc,window.__stops||0]'); await pg.mouse.up(); await pg.wait_for_timeout(200)
        b2=await pg.evaluate('[window.__osc,window.__stops||0]')
        print('find hold: oscs created/stopped while held',a,'after release',b2)
        # quick click keyboard activation
        await pg.focus('#fAgain'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(200); print('keyboard Enter ok')
        await pg.click('#t-sing'); bx=await (await pg.query_selector('#sAgain')).bounding_box()
        await pg.mouse.move(bx['x']+10,bx['y']+10); await pg.mouse.down(); await pg.wait_for_timeout(1500); m1=await pg.text_content('#sMsg'); await pg.mouse.up(); await pg.wait_for_timeout(100)
        print('sing hold msg:',m1,'| after:',await pg.text_content('#sMsg'))
        print('ERRORS',errs); await b.close()
asyncio.run(main())
