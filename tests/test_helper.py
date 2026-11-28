#!/usr/bin/env python3
"""Lyrics step and helper server (T1b.2, T1b.3), with synthetic fixtures only.
No network: LRCLIB is a fake, the pipeline is a stub. Run: .venv/bin/python tests/test_helper.py"""
import http.client, json, pathlib, re, shutil, sys, tempfile, threading, time

HERE = pathlib.Path(__file__).resolve().parent
FIX = HERE / 'fixtures'
sys.path.insert(0, str(HERE.parent / 'tools'))
import lyrics as LY  # noqa: E402
import server as SV  # noqa: E402

PAGE_TAG = re.compile(r'^\[(\d+):(\d+(?:\.\d+)?)\]\s*')  # the page's lyricLines() regex
fails = []


def check(name, cond):
    print(('ok   ' if cond else 'FAIL ') + name)
    if not cond:
        fails.append(name)


# ---------- LRC ----------
raw = '\n'.join(['[ar:Someone]', '[ti:Something]', '[offset:+500]', '[00:10.50][00:40.50] alpha <00:10.80>beta',
                 '[00:05.00] gamma', '[00:20.00]', 'no time here', '[01:02.345] delta'])
lines = LY.parse_lrc(raw)
check('parse_lrc drops ID tags and untimed lines', len(lines) == 5)
check('parse_lrc applies offset and sorts', all(abs(a - b) < 0.006 for a, b in
      zip([t for t, _ in lines], [4.5, 10.0, 19.5, 40.0, 61.845])))
check('parse_lrc splits multi-timestamp lines and strips word tags',
      [s for _, s in lines].count('alpha beta') == 2)
with tempfile.TemporaryDirectory() as td:
    p = pathlib.Path(td) / 'x.lrc'
    n = LY.write_lrc(p, lines)
    out = p.read_text().splitlines()
    check('write_lrc: every line matches the page regex', n == 5 and all(PAGE_TAG.match(x) for x in out))
    check('write_lrc: no ID tags', not any(re.match(r'^\[[a-z]+:', x) for x in out))
    check('write_lrc round-trips times', [round(t, 2) for t, _ in LY.parse_lrc(p.read_text())] ==
          [round(t, 2) for t, _ in lines])
check('fixture lrc is all timed', all(PAGE_TAG.match(x) for x in (FIX / 'test_lyrics.lrc').read_text().splitlines()))

# ---------- names ----------
check('from_filename', LY.from_filename('Some Artist - A Song - Cinematic (SPOTISAVER)') ==
      ('Some Artist', 'A Song - Cinematic'))
check('first_artist', LY.first_artist('A One/B Two/C Three') == 'A One' and LY.first_artist('A, B') == 'A')
check('clean_title', LY.clean_title('Song? [From The Motion Picture "X"]') == 'Song' and
      LY.clean_title('Song - Cinematic') == 'Song' and LY.clean_title('Song (feat. Z)') == 'Song')


# ---------- LRCLIB (fake) ----------
class FakeHttp:
    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def get(self, path, params):
        self.calls.append((path, params))
        return self.routes(path, params)


SYN = '[00:01.00] one\n[00:02.00] two'
info = {'artist': 'A One/B Two', 'title': 'Song [Extra]', 'album': 'Alb', 'duration': 200.4}
h = FakeHttp(lambda p, q: (200, {'id': 1, 'duration': 200, 'syncedLyrics': SYN}) if p == '/api/get' else (200, []))
st, rec = LY.lrclib_lookup(info, h)
check('lrclib get hit', st == 'synced' and rec['id'] == 1 and h.calls[0][1]['duration'] == 200)


def search_only(p, q):
    if p == '/api/get':
        return 404, None
    return 200, [{'id': 2, 'duration': 230, 'syncedLyrics': SYN},  # other version: too long
                 {'id': 3, 'duration': 201.9, 'syncedLyrics': SYN},
                 {'id': 4, 'duration': 200, 'syncedLyrics': None, 'plainLyrics': 'x'}]
h = FakeHttp(search_only)
st, rec = LY.lrclib_lookup(info, h)
check('lrclib search filters by ±2 s', st == 'synced' and rec['id'] == 3)
check('lrclib search uses first artist', h.calls[1][1].get('artist_name') == 'A One')
h = FakeHttp(lambda p, q: (404, None) if p == '/api/get' else (200, [{'id': 2, 'duration': 230, 'syncedLyrics': SYN}]))
st, _ = LY.lrclib_lookup(info, h)
check('lrclib: only other-length versions -> miss, with cleaned q retry',
      st == 'miss' and any(c[1].get('q') == 'A One Song' for c in h.calls))
h = FakeHttp(lambda p, q: (200, {'id': 5, 'duration': 200, 'instrumental': True, 'syncedLyrics': None}))
check('lrclib instrumental', LY.lrclib_lookup(info, h)[0] == 'instrumental')
h = FakeHttp(lambda p, q: (0, None))
check('lrclib network error -> miss', LY.lrclib_lookup(info, h)[0] == 'miss')

# ---------- Whisper words -> lines (synthetic words on the fixture melody) ----------
phrases, notes = LY.melody_times(FIX / 'test_melody.mid')
check('fixture melody: 4 phrases', phrases == [0.0, 4.0, 8.0, 12.0])
words = [(0.1, 0.3, 'w1'), (0.5, 0.7, 'w2'), (4.05, 4.3, 'w3'), (3.9, 4.0, 'w4')]  # w4: just before phrase 2
words += [(8.0 + i * 0.12, 8.1 + i * 0.12, f'x{i}') for i in range(14)]
words += [(30.0, 30.2, 'ghost')]  # far from any note: dropped
ln = LY.words_to_lines(words, phrases, notes)
texts = [s for _, s in ln]
check('words: ghost dropped', not any('ghost' in s for s in texts))
check('words: grouped by phrase', texts[0] == 'w1 w2' and texts[1] == 'w4 w3')
check('words: long line split', sum(1 for s in texts if s.startswith('x')) == 2)
check('words: break line added before a long gap',
      LY.words_to_lines([(0.1, 0.3, 'a'), (12.1, 12.3, 'b')], phrases, notes)[1][1] == '')

# ---------- make_lyrics end to end with fake LRCLIB ----------
with tempfile.TemporaryDirectory() as td:
    out = pathlib.Path(td) / 's.lrc'
    m = LY.make_lyrics(info, FIX / 'test_melody.mid', out, use_whisper=False,
                       http=FakeHttp(lambda p, q: (200, {'id': 9, 'duration': 200, 'syncedLyrics': SYN})))
    check('make_lyrics lrclib -> file + meta counts', m['source'] == 'lrclib' and m['lines'] == 2 and out.exists()
          and 'syncedLyrics' not in json.dumps(m))
    out2 = pathlib.Path(td) / 'n.lrc'
    m = LY.make_lyrics(info, FIX / 'test_melody.mid', out2, use_whisper=False, http=FakeHttp(lambda p, q: (404, None)))
    check('make_lyrics miss without whisper -> none, no file', m['source'] == 'none' and not out2.exists())

# ---------- server ----------
PORT = 47899
ORIGIN = 'https://francescocompa.github.io'
seen = {}


def stub_pipeline(job, src, info_, f, opts, reuse):
    seen['reuse'] = reuse
    d = f['dir']
    d.mkdir(parents=True, exist_ok=True)
    if not reuse:
        for st in ('separate', 'melody', 'backing'):
            job.enter(st)
            time.sleep(seen.get('delay', 0.05))
        shutil.copy(FIX / 'test_melody.mid', f['melody'])
        shutil.copy(FIX / 'test_backing.wav', f['backing'])
    else:
        job.skip('separate', 'melody', 'backing')
    job.enter('lyrics')
    shutil.copy(FIX / 'test_lyrics.lrc', f['lyrics'])
    job.finish('lyrics')
    job.skip('transcribe')
    return {'melody': {'notes': 16, 'phrases': 4}, 'lyrics': {'source': 'lrclib', 'lines': 4}}


def req(method, path, body=None, origin=ORIGIN, host=f'127.0.0.1:{PORT}', ctype=None):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=5)
    hd = {'Host': host}
    if origin:
        hd['Origin'] = origin
    if ctype:
        hd['Content-Type'] = ctype
    c.request(method, path, body=body, headers=hd)
    r = c.getresponse()
    data = r.read()
    c.close()
    return r.status, dict(r.getheaders()), data


def wait_job(job, limit=10):
    t0 = time.time()
    while time.time() - t0 < limit:
        s, _, d = req('GET', f'/api/jobs/{job}')
        v = json.loads(d)
        if v['state'] not in ('queued', 'running'):
            return v
        time.sleep(0.05)
    return v


root = pathlib.Path(tempfile.mkdtemp())
# a Phase 1 flat pair (legacy layout)
shutil.copy(FIX / 'test_melody.mid', root / 'Old Song - vocal melody.mid')
shutil.copy(FIX / 'test_backing.wav', root / 'Old Song - instrumental.m4a')
srv, helper = SV.serve(PORT, root, stub_pipeline)
threading.Thread(target=srv.serve_forever, daemon=True).start()
try:
    s, hd, d = req('GET', '/api/health')
    check('health 200 with CORS for the Pages origin', s == 200 and hd.get('Access-Control-Allow-Origin') == ORIGIN
          and json.loads(d)['app'] == 'piano-lab-helper')
    s, hd, _ = req('GET', '/api/health', origin='https://evil.example')
    check('other origin -> 403, no CORS header', s == 403 and 'Access-Control-Allow-Origin' not in hd)
    s, _, _ = req('GET', '/api/health', host='attacker.example:47899')
    check('wrong Host -> 421 (DNS rebinding)', s == 421)
    s, hd, _ = req('OPTIONS', '/api/import')
    check('preflight 204 with methods and headers', s == 204 and 'POST' in hd.get('Access-Control-Allow-Methods', '')
          and hd.get('Access-Control-Allow-Headers') == 'Content-Type')
    check('no PNA header', 'Access-Control-Allow-Private-Network' not in hd)
    s, _, _ = req('GET', '/api/health', origin=None)
    check('no Origin (curl) allowed', s == 200)

    s, _, d = req('GET', '/api/bundles')
    rows = json.loads(d)
    check('legacy flat pair listed, no lyrics', any(r['id'] == 'Old Song' and r['lyrics'] == 'none' and r['ready']
                                                    for r in rows))
    s, _, d = req('GET', '/api/bundles/Old%20Song/melody.mid')
    check('legacy melody served', s == 200 and d[:4] == b'MThd')
    s, _, _ = req('GET', '/api/bundles/Old%20Song/lyrics.lrc')
    check('legacy lyrics 404', s == 404)
    s, _, _ = req('GET', '/api/bundles/..%2F..%2Fetc/meta.json')
    check('unknown id -> 404', s == 404)

    s, _, d = req('POST', '/api/import?name=bad.mp3', body=b'not audio at all', ctype='audio/mpeg')
    check('unreadable upload -> 400 decode', s == 400 and json.loads(d)['error']['code'] == 'decode')

    wav = (FIX / 'test_backing.wav').read_bytes()
    s, hd, d = req('POST', '/api/import?name=' + 'Test%20Artist%20-%20Test%20Song%20(SPOTISAVER).wav', body=wav,
                   ctype='audio/wav')
    j = json.loads(d)
    check('import -> 202 with job and id', s == 202 and j['id'] == 'Test Artist - Test Song' and
          hd.get('Access-Control-Allow-Origin') == ORIGIN)
    v = wait_job(j['job'])
    check('job done, stages reported', v['state'] == 'done' and [x['id'] for x in v['stages']][:2] ==
          ['prepare', 'separate'] and v['stages'][-1]['state'] == 'skipped' and seen['reuse'] is False)
    meta = json.loads((root / 'Test Artist - Test Song' / 'meta.json').read_text())
    check('meta.json written, no lyric text', meta['v'] == 1 and meta['lyrics']['lines'] == 4 and
          len(meta['source']['sha256']) == 64 and 'line' not in json.dumps(meta['lyrics']).replace('lines', ''))
    for fn, ok in (('melody.mid', lambda b: b[:4] == b'MThd'), ('backing.m4a', lambda b: b[:4] == b'RIFF'),
                   ('lyrics.lrc', lambda b: len(b.splitlines()) == 4)):
        s, hd, d = req('GET', f'/api/bundles/Test%20Artist%20-%20Test%20Song/{fn}')
        check(f'bundle {fn} served with CORS', s == 200 and ok(d) and hd.get('Access-Control-Allow-Origin') == ORIGIN)

    s, _, d = req('POST', '/api/import?name=renamed.wav', body=wav, ctype='audio/wav')
    check('same file again (by sha) -> 200 done, nothing re-run', s == 200 and json.loads(d)['state'] == 'done'
          and json.loads(d)['id'] == 'Test Artist - Test Song')

    s, _, d = req('POST', '/api/import?name=Old%20Song.wav', body=wav + b'\0', ctype='audio/wav')  # other sha
    j = json.loads(d)
    v = wait_job(j['job'])
    check('legacy song import reuses melody+backing, adds lyrics', s == 202 and v['state'] == 'done' and
          seen['reuse'] is True and (root / 'Old Song' / 'Old Song.lrc').exists() and
          (root / 'Old Song' / 'Old Song - vocal melody.mid').exists() and
          not (root / 'Old Song - vocal melody.mid').exists())

    seen['delay'] = 0.6
    s, _, d = req('POST', '/api/import?name=Slow.wav&fresh=1', body=wav, ctype='audio/wav')
    slow = json.loads(d)
    time.sleep(0.1)
    s, _, d = req('GET', f"/api/jobs/{slow['job']}")
    v = json.loads(d)
    check('running job reports pct and eta', v['state'] == 'running' and any('pct' in x for x in v['stages'])
          and v['eta_s'] >= 0)
    s, _, d = req('POST', '/api/import?name=Other.wav&fresh=1', body=wav, ctype='audio/wav')
    check('second import while busy -> 409 with current job', s == 409 and json.loads(d)['job'] == slow['job'])
    s, _, _ = req('POST', f"/api/jobs/{slow['job']}/cancel")
    v = wait_job(slow['job'])
    check('cancel stops after the current stage', s == 200 and v['state'] == 'cancelled')
finally:
    srv.shutdown()
    shutil.rmtree(root, ignore_errors=True)

print(f'\n{len(fails)} failed' if fails else '\nall passed')
sys.exit(1 if fails else 0)
