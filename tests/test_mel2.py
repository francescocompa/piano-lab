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
        b=await p.chromium.launch(**LAUNCH,)
        pg=await b.new_page(viewport={'width':1280,'height':1000}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(300); await pg.click('#t-song')
        for k,ranges in [('14_3',[(1,4),(7,10),(19,22),(37,40),(55,58),(67,70)]),('Travelers',[(1,4),(9,12),(25,28)]),('Main_Theme',[(1,4),(5,8),(9,12),(17,20)])]:
            await pg.set_input_files('#gFile',F(k)); await pg.wait_for_timeout(300)
            for f,t in ranges:
                await pg.fill('#gFrom',str(f)); await pg.fill('#gTo',str(t)); await pg.dispatch_event('#gTo','change')
                src=await pg.evaluate('''([f,t])=>{const S=window.__song;return null}''',[f,t])
                print(k,f'{f}-{t}',(await pg.text_content('#lane')).replace('bar','|bar')[:90])
        print('ERRORS',errs); await b.close()
asyncio.run(main())
