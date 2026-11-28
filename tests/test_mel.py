import os
URL=os.environ.get('PIANOLAB_URL','http://localhost:8765/index.html')
MIDI_DIR=os.path.expanduser(os.environ.get('PIANOLAB_MIDI_DIR','~/Downloads'))
LAUNCH={'executable_path':os.environ['PIANOLAB_CHROME']} if os.environ.get('PIANOLAB_CHROME') else {}
os.makedirs('shots',exist_ok=True)
import asyncio, glob
from playwright.async_api import async_playwright
F=lambda k: glob.glob(os.path.join(MIDI_DIR,f'*{k}*.mid'))[0]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH,args=['--autoplay-policy=no-user-gesture-required'])
        pg=await b.new_page(viewport={'width':1280,'height':1000}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(300)
        await pg.click('#t-song')
        for k in ['14_3','Travelers','Main_Theme','Reprise']:
            await pg.set_input_files('#gFile',F(k)); await pg.wait_for_timeout(300)
            opts=await pg.eval_on_selector_all('#gHand option','o=>o.map(x=>x.textContent)'); sel=await pg.eval_on_selector('#gHand','s=>s.options[s.selectedIndex].textContent')
            # which source track per bar range: compare mel notes to tracks
            src=await pg.evaluate('''()=>{const S=window.__pl;return null}''')
            await pg.fill('#gFrom','1'); await pg.fill('#gTo','8'); await pg.dispatch_event('#gTo','change')
            lane=await pg.text_content('#lane')
            Z=await pg.eval_on_selector_all('.k','e=>e.filter(x=>x.querySelector(".kc").textContent==="Z").map(x=>x.dataset.m)')
            print(k,'| default:',sel,'| Z at',Z,'| lane:',lane[:80])
            if k=='14_3':
                await pg.fill('#gFrom','55'); await pg.fill('#gTo','58'); await pg.dispatch_event('#gTo','change')
                Z2=await pg.eval_on_selector_all('.k','e=>e.filter(x=>x.querySelector(".kc").textContent==="Z").map(x=>x.dataset.m)')
                print('  bars 55-58 lane:',(await pg.text_content('#lane'))[:80],'| Z still at',Z2)
                # play through wait mode and confirm Z doesn't move
                await pg.click('#gWait'); moves=set()
                for i in range(40):
                    t=await pg.query_selector('.k.target')
                    if not t: break
                    await t.dispatch_event('pointerdown'); await pg.mouse.up(); await pg.wait_for_timeout(30)
                    moves.add(tuple(await pg.eval_on_selector_all('.k','e=>e.filter(x=>x.querySelector(".kc").textContent==="Z").map(x=>x.dataset.m)')))
                print('  Z positions seen during wait mode:',moves,'|',await pg.text_content('#gScore'))
        for sd in ['organ','pluck','piano']:
            await pg.select_option('#snd',sd); await pg.wait_for_timeout(300)
            await pg.keyboard.down('KeyZ'); await pg.wait_for_timeout(300); await pg.keyboard.up('KeyZ')
        await pg.click('#gListen'); await pg.wait_for_timeout(1500); await pg.click('#gStop')
        await pg.select_option('#gCas','tempo'); await pg.click('#gCasGo'); await pg.wait_for_timeout(3500); await pg.screenshot(path='shots/mel_cas.png'); await pg.click('#gStop')
        print('ERRORS',errs); await b.close()
asyncio.run(main())
