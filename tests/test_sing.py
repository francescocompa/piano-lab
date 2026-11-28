import os
URL=os.environ.get('PIANOLAB_URL','http://localhost:8765/index.html')
MIDI_DIR=os.path.expanduser(os.environ.get('PIANOLAB_MIDI_DIR','~/Downloads'))
LAUNCH={'executable_path':os.environ['PIANOLAB_CHROME']} if os.environ.get('PIANOLAB_CHROME') else {}
os.makedirs('shots',exist_ok=True)
import asyncio, glob
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH,args=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--autoplay-policy=no-user-gesture-required'])
        c=await b.new_context(viewport={'width':1280,'height':900},permissions=['microphone'])
        pg=await c.new_page(); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and errs.append(m.text))
        await pg.goto(URL); await pg.wait_for_timeout(500)
        await pg.click('#t-song')
        await pg.set_input_files('#gFile',glob.glob(os.path.join(MIDI_DIR,'*Travelers*.mid'))[0]); await pg.wait_for_timeout(300)
        await pg.click('#gSing'); await pg.wait_for_timeout(1500)
        print('needle visible',await pg.is_visible('#gNeedle'),'msg',await pg.text_content('#gMsg'))
        print('lane',await pg.text_content('#lane'))
        # simulate singing each target: hz of target, 300ms held, then 100ms silence
        for i in range(40):
            t=await pg.query_selector('.k.target')
            if not t: break
            m=int(await t.get_attribute('data-m'))-12  # sing an octave lower
            f=440*2**((m-69)/12)
            await pg.evaluate('([f])=>{for(let k=0;k<20;k++)__pl.sf(f,16);for(let k=0;k<6;k++)__pl.sf(-1,16)}',[f])
        print('msg',await pg.text_content('#gMsg'),'| score',await pg.text_content('#gScore'))
        # a wrong pitch should not advance
        await pg.click('#gSing'); await pg.wait_for_timeout(1300)
        before=await pg.text_content('#gScore')
        await pg.evaluate('()=>{for(let k=0;k<30;k++)__pl.sf(311.1,16)}')
        print('wrong pitch msg',await pg.text_content('#gMsg'),'| unchanged',before==await pg.text_content('#gScore'))
        await pg.screenshot(path='shots/songsing.png')
        print('ERRORS',errs); await b.close()
asyncio.run(main())
