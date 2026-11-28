import os
URL=os.environ.get('PIANOLAB_URL','http://localhost:8765/index.html')
MIDI_DIR=os.path.expanduser(os.environ.get('PIANOLAB_MIDI_DIR','~/Downloads'))
LAUNCH={'executable_path':os.environ['PIANOLAB_CHROME']} if os.environ.get('PIANOLAB_CHROME') else {}
os.makedirs('shots',exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
D='tests/fixtures/'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH,args=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--autoplay-policy=no-user-gesture-required'])
        c=await b.new_context(viewport={'width':1280,'height':1100},permissions=['microphone']); pg=await c.new_page(); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(300); await pg.click('#t-song')
        await pg.set_input_files('#gFile',D+'test_melody.mid'); await pg.wait_for_timeout(300)
        print('song msg:',(await pg.text_content('#gMsg'))[:60],'| hand:',await pg.eval_on_selector('#gHand','s=>s.options[s.selectedIndex].textContent'))
        await pg.click('#gFree'); await pg.click('#kara summary')
        await pg.set_input_files('#bkFile',D+'test_backing.wav'); await pg.wait_for_timeout(500)
        print('backing:',await pg.text_content('#bkName'),'| backing select:',await pg.input_value('#fsBack'),'| beat:',await pg.input_value('#fsBeat'))
        await pg.fill('#lyText','phrase one\nphrase two\nphrase three\nphrase four')
        await pg.fill('#gFrom','1'); await pg.fill('#gTo','8'); await pg.dispatch_event('#gTo','change')
        await pg.evaluate("()=>{const s=document.getElementById('gSpd');s.value=100;s.dispatchEvent(new Event('input'))}")
        await pg.select_option('#fsCount','1')
        await pg.click('#fsGo'); seen=[]
        for i in range(24):
            await pg.wait_for_timeout(500)
            seen.append((round(await pg.evaluate("document.getElementById('bkAudio').currentTime"),2), await pg.text_content('#lyNow')))
        print('audio time / lyric over time:'); print(seen)
        await pg.screenshot(path='shots/kara.png')
        await pg.click('#fsStop')
        # reload page: backing persisted?
        await pg.reload(); await pg.wait_for_timeout(300); await pg.click('#t-song')
        await pg.click('#recent button'); await pg.wait_for_timeout(600)
        print('after reload backing:',await pg.text_content('#bkName'),'| lyrics kept:',(await pg.input_value('#lyText'))[:20])
        print('ERRORS',errs); await b.close()
asyncio.run(main())
