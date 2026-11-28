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
        await pg.goto(URL); await pg.wait_for_timeout(400)
        tgt=await pg.text_content('#fPrompt')
        # hold a key via the Mac keyboard: find its code
        codes={'Do':'KeyZ','Re':'KeyX','Mi':'KeyC','Fa':'KeyV','Sol':'KeyB','La':'KeyN','Si':'KeyM'}
        await pg.keyboard.down(codes['Re' if tgt!='Re' else 'Mi'])
        await pg.wait_for_timeout(600)
        print('held keys while down:',await pg.eval_on_selector_all('.k.down','e=>e.map(x=>x.dataset.m)'))
        await pg.keyboard.up(codes['Re' if tgt!='Re' else 'Mi']); await pg.wait_for_timeout(100)
        print('after release:',await pg.eval_on_selector_all('.k.down','e=>e.map(x=>x.dataset.m)'),'| msg',await pg.text_content('#fMsg'))
        # mouse hold on correct key
        box=await (await pg.query_selector(f'.k.w[data-m="{ {"Do":60,"Re":62,"Mi":64,"Fa":65,"Sol":67}.get(tgt,60) }"]')).bounding_box()
        await pg.mouse.move(box['x']+box['width']/2,box['y']+box['height']-20); await pg.mouse.down(); await pg.wait_for_timeout(500)
        print('mouse held:',await pg.eval_on_selector_all('.k.down','e=>e.map(x=>x.dataset.m)'),'| msg',await pg.text_content('#fMsg'))
        await pg.mouse.up(); await pg.wait_for_timeout(100)
        print('mouse released:',await pg.eval_on_selector_all('.k.down','e=>e.map(x=>x.dataset.m)'))
        print('ERRORS',errs); await b.close()
asyncio.run(main())
