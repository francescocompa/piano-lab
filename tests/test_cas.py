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
        pg=await b.new_page(viewport={'width':1280,'height':1000}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(300)
        await pg.click('#t-song'); await pg.set_input_files('#gFile',glob.glob(os.path.join(MIDI_DIR,'*Travelers*.mid'))[0]); await pg.wait_for_timeout(300)
        await pg.click('#gCasGo'); await pg.wait_for_timeout(1500)
        await pg.screenshot(path='shots/cas1.png')
        await pg.wait_for_timeout(1200)
        # wrong key first
        await pg.keyboard.press('KeyZ'); 
        n=0
        while n<400:
            st=await pg.evaluate('__pl.casState()')
            if st['ci']>=st['n']: break
            t=await pg.query_selector('.k.target')
            if not t: await pg.wait_for_timeout(100); n+=1; continue
            L=await t.eval_on_selector('.kc','e=>e.textContent')
            await pg.keyboard.down(('Digit' if L.isdigit() else 'Key')+L); await pg.wait_for_timeout(60); await pg.keyboard.up(('Digit' if L.isdigit() else 'Key')+L)
            await pg.wait_for_timeout(80); n+=1
            if n==8: await pg.screenshot(path='shots/cas2.png')
        await pg.wait_for_timeout(300)
        print('wait mode:',await pg.text_content('#gMsg'),'|',await pg.text_content('#gScore'))
        # keep tempo, no input
        await pg.select_option('#gCas','tempo'); await pg.fill('#gTo','1'); await pg.dispatch_event('#gTo','change')
        await pg.evaluate("()=>{const s=document.getElementById('gSpd');s.value=100;s.dispatchEvent(new Event('input'))}")
        await pg.click('#gCasGo'); await pg.wait_for_timeout(9000)
        print('tempo mode:',await pg.text_content('#gMsg'),'|',await pg.text_content('#gScore'))
        await pg.set_viewport_size({'width':400,'height':900}); await pg.wait_for_timeout(200); print('phone sw',await pg.evaluate('document.documentElement.scrollWidth'))
        print('ERRORS',errs); await b.close()
asyncio.run(main())
