import os
URL=os.environ.get('PIANOLAB_URL','http://localhost:8765/index.html')
MIDI_DIR=os.path.expanduser(os.environ.get('PIANOLAB_MIDI_DIR','~/Downloads'))
LAUNCH={'executable_path':os.environ['PIANOLAB_CHROME']} if os.environ.get('PIANOLAB_CHROME') else {}
os.makedirs('shots',exist_ok=True)
import asyncio, glob
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH,args=['--autoplay-policy=no-user-gesture-required'])
        pg=await b.new_page(viewport={'width':1280,'height':900}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(300)
        lab=await pg.eval_on_selector_all('.k','e=>e.map(x=>x.dataset.m+":"+x.querySelector(".kc").textContent)')
        print('find: keys',len(lab),'unlabeled',[l for l in lab if l.endswith(':')]); print(' '.join(lab[:14]))
        await pg.keyboard.down('KeyQ'); await pg.wait_for_timeout(100); print('Q plays',await pg.eval_on_selector_all('.k.down','e=>e.map(x=>x.dataset.m)')); await pg.keyboard.up('KeyQ')
        await pg.keyboard.press('ArrowRight'); await pg.wait_for_timeout(100)
        print('after → base: Z on', await pg.eval_on_selector_all('.k','e=>e.filter(x=>x.querySelector(".kc").textContent==="Z").map(x=>x.dataset.m)'))
        await pg.keyboard.press('ArrowLeft')
        await pg.click('#t-song'); await pg.set_input_files('#gFile',glob.glob(os.path.join(MIDI_DIR,'*Travelers*.mid'))[0]); await pg.wait_for_timeout(300)
        await pg.click('#gWait'); await pg.wait_for_timeout(200)
        tg=await pg.eval_on_selector_all('.k.target','e=>e.map(x=>x.dataset.m+":"+x.querySelector(".kc").textContent)'); print('song target labeled:',tg)
        await pg.click('#t-find'); await pg.screenshot(path='shots/labels.png')
        print('ERRORS',errs); await b.close()
asyncio.run(main())
