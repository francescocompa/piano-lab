import os
URL=os.environ.get('PIANOLAB_URL','http://localhost:8765/index.html')
MIDI_DIR=os.path.expanduser(os.environ.get('PIANOLAB_MIDI_DIR','~/Downloads'))
LAUNCH={'executable_path':os.environ['PIANOLAB_CHROME']} if os.environ.get('PIANOLAB_CHROME') else {}
os.makedirs('shots',exist_ok=True)
import asyncio, glob, json, sys
from playwright.async_api import async_playwright
FILES=sorted(glob.glob(os.path.join(MIDI_DIR,'*.mid')))
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH,args=['--autoplay-policy=no-user-gesture-required'])
        pg=await b.new_page(viewport={'width':1280,'height':900})
        errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and errs.append(m.text))
        await pg.goto(URL); await pg.wait_for_timeout(800)
        await pg.screenshot(path='shots/find.png')
        for f in FILES:
            data=list(open(f,'rb').read())
            r=await pg.evaluate('''d=>{const s=__pl.parseMidi(new Uint8Array(d).buffer);return {tracks:s.tracks.map(t=>[t.name,t.notes.length]),total:s.total,bpm:s.bpm,dur:s.sec(s.maxTick)}}''',data)
            print(f.split('/')[-1][9:], json.dumps(r))
        # song flow with Travelers
        await pg.click('#t-song')
        trav=[f for f in FILES if 'Travelers' in f][0]
        await pg.set_input_files('#gFile',trav); await pg.wait_for_timeout(300)
        print('hand opts',await pg.eval_on_selector_all('#gHand option','o=>o.map(x=>x.textContent+"="+x.value)'), 'sel',await pg.input_value('#gHand'))
        print('msg',await pg.text_content('#gMsg'))
        await pg.click('#gWait'); await pg.wait_for_timeout(200)
        print('lane',await pg.text_content('#lane'))
        await pg.screenshot(path='shots/song.png')
        # one wrong note then all right
        await pg.keyboard.press('KeyJ') if False else None
        n=0
        while n<200:
            t=await pg.query_selector('.k.target')
            if not t: break
            await t.dispatch_event('pointerdown'); n+=1; await pg.wait_for_timeout(20)
        print('presses',n,'msg',await pg.text_content('#gMsg'),'score',await pg.text_content('#gScore'))
        # listen briefly on both hands bars 9-10
        await pg.select_option('#gHand','all'); await pg.fill('#gFrom','9'); await pg.fill('#gTo','10'); await pg.dispatch_event('#gTo','change')
        await pg.click('#gListen'); await pg.wait_for_timeout(1500)
        print('playing keys',await pg.eval_on_selector_all('.k.play','e=>e.map(x=>x.dataset.m)'))
        await pg.click('#gStop')
        # reprise default track
        rep=[f for f in FILES if 'Reprise' in f][0]
        await pg.set_input_files('#gFile',rep); await pg.wait_for_timeout(300)
        print('reprise opts',await pg.eval_on_selector_all('#gHand option','o=>o.map(x=>x.textContent)'),'sel',await pg.input_value('#gHand'))
        # find mode by keyboard
        await pg.click('#t-find'); q=await pg.text_content('#fPrompt'); print('find prompt',q)
        await pg.click('#t-sing'); await pg.click('#sStart'); await pg.wait_for_timeout(500)
        print('mic off shown', await pg.is_visible('#micOff'))
        await pg.screenshot(path='shots/sing.png')
        await pg.set_viewport_size({'width':400,'height':860}); await pg.click('#t-song'); await pg.wait_for_timeout(300)
        await pg.screenshot(path='shots/phone.png',full_page=True)
        sw=await pg.evaluate('document.documentElement.scrollWidth'); print('phone scrollWidth',sw)
        print('ERRORS',errs)
        await b.close()
asyncio.run(main())
