#!/usr/bin/env python3
"""Piano Lab helper: a localhost-only server that turns an mp3 into a song bundle
(vocal melody, backing audio, timed lyrics) for the page. Spec: docs/import-spec.md.

  .venv/bin/python tools/server.py [--port 47811] [--root ~/Downloads/karaoke]

Binds 127.0.0.1 only. Never logs lyric text.
"""
import argparse, hashlib, http.server, json, os, pathlib, re, shutil, sys, tempfile, threading, time, traceback, uuid
import urllib.parse

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lyrics as LY  # noqa: E402

PORT = 47811
ROOT = pathlib.Path.home() / 'Downloads' / 'karaoke'
ORIGINS = {'https://francescocompa.github.io', 'http://localhost:8765', 'http://127.0.0.1:8765'}
MAX_UPLOAD = 60 * 1024 * 1024
TIMINGS = pathlib.Path.home() / '.cache' / 'piano-lab-models' / 'timings.json'
MEL, BAK, VOC = ' - vocal melody.mid', ' - instrumental.m4a', ' - vocals.flac'

STAGES = [('prepare', 'Reading the mp3'), ('separate', 'Separating the voice'),
          ('melody', 'Finding the sung melody'), ('backing', 'Making the backing track'),
          ('lyrics', 'Looking up the lyrics'), ('transcribe', 'Listening for the words')]
# seconds of work per second of audio (first-run defaults from Phase 1's M1 runs), lyrics in plain seconds
DEFAULT_SPEED = {'prepare': 0.01, 'separate': 0.75, 'melody': 0.15, 'backing': 0.02, 'lyrics': 3.0,
                 'transcribe': 0.15}


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def safe_title(name: str) -> str:
    t = pathlib.Path(name or 'song').stem.replace(' (SPOTISAVER)', '')
    t = re.sub(r'[/:\\\x00-\x1f]', '-', t).strip(' .')[:150]
    return t or 'song'


# ---------- bundles ----------

class Bundles:
    def __init__(self, root: pathlib.Path):
        self.root = root
        self.lock = threading.Lock()

    def files(self, bid: str, d: pathlib.Path = None) -> dict:
        d = d or self.root / bid
        return {'dir': d, 'melody': d / f'{bid}{MEL}', 'backing': d / f'{bid}{BAK}', 'vocals': d / f'{bid}{VOC}',
                'lyrics': d / f'{bid}.lrc', 'meta': d / 'meta.json'}

    def scan(self) -> dict:
        """id -> files dict, for folder bundles and Phase 1's flat pairs (legacy)."""
        out = {}
        if not self.root.is_dir():
            return out
        for p in self.root.iterdir():
            if p.is_dir() and (p / f'{p.name}{MEL}').exists():
                out[p.name] = self.files(p.name)
        for p in self.root.glob(f'*{MEL}'):
            bid = p.name[:-len(MEL)]
            if bid not in out and (self.root / f'{bid}{BAK}').exists():
                f = self.files(bid, self.root)
                f['meta'] = None
                f['legacy'] = True
                out[bid] = f
        return out

    def meta(self, f) -> dict:
        try:
            return json.loads(f['meta'].read_text()) if f.get('meta') and f['meta'].exists() else {}
        except Exception:
            return {}

    def listing(self):
        rows = []
        for bid, f in self.scan().items():
            m = self.meta(f)
            src = (m.get('lyrics') or {}).get('source')
            rows.append({'id': bid, 'title': m.get('title') or bid, 'artist': m.get('artist'),
                         'lyrics': src or ('lrclib' if f['lyrics'].exists() else 'none'),
                         'ready': f['melody'].exists() and f['backing'].exists(),
                         'created': m.get('created') or time.strftime(
                             '%Y-%m-%dT%H:%M:%SZ', time.gmtime(f['melody'].stat().st_mtime))})
        return sorted(rows, key=lambda r: r['created'], reverse=True)

    def find(self, sha: str, title: str):
        b = self.scan()
        for bid, f in b.items():
            if sha and self.meta(f).get('source', {}).get('sha256') == sha:
                return bid
        return title if title in b else None

    def adopt(self, bid: str) -> dict:
        """Move a flat Phase 1 pair into its own folder. Never deletes."""
        with self.lock:
            f = self.scan().get(bid)
            if f and f.get('legacy'):
                d = self.root / bid
                d.mkdir(exist_ok=True)
                for k in ('melody', 'backing', 'vocals', 'lyrics'):
                    if f[k].exists() and not (d / f[k].name).exists():
                        shutil.move(str(f[k]), str(d / f[k].name))
                log('adopted legacy bundle', bid)
            return self.files(bid)


# ---------- jobs ----------

class Cancelled(Exception):
    pass


class Job:
    def __init__(self, bid, duration):
        self.id = uuid.uuid4().hex[:12]
        self.bid, self.duration = bid, duration
        self.state, self.error, self.cancel = 'queued', None, False
        self.stages = {k: {'id': k, 'label': lab, 'state': 'waiting'} for k, lab in STAGES}
        self.started = {}
        self.current = None

    def enter(self, stage):
        if self.cancel:
            raise Cancelled()
        now = time.monotonic()
        if self.current and self.stages[self.current]['state'] == 'running':
            self.finish(self.current)
        self.current = stage
        self.stages[stage]['state'] = 'running'
        self.started[stage] = now

    def finish(self, stage, state='done'):
        st = self.stages[stage]
        if stage in self.started and state == 'done':
            st['s'] = round(time.monotonic() - self.started[stage], 1)
        st['state'] = state
        st.pop('pct', None)

    def skip(self, *stages):
        for s in stages:
            if self.stages[s]['state'] == 'waiting':
                self.stages[s]['state'] = 'skipped'

    def estimate(self, stage, speed):
        v = speed.get(stage, DEFAULT_SPEED[stage])
        return v if stage == 'lyrics' else v * max(1.0, self.duration)

    def view(self, speed):
        stages, eta = [], 0.0
        for k, _ in STAGES:
            st = dict(self.stages[k])
            if st['state'] == 'running':
                el = time.monotonic() - self.started[k]
                est = self.estimate(k, speed)
                st['pct'] = int(min(95, 100 * el / est)) if est else 0
                eta += max(0.0, est - el)
            elif st['state'] == 'waiting' and not (k == 'transcribe'):
                eta += self.estimate(k, speed)
            stages.append(st)
        return {'state': self.state, 'stage': self.current, 'stages': stages, 'id': self.bid,
                'eta_s': int(eta) if self.state in ('queued', 'running') else 0, 'error': self.error}


def load_speed():
    try:
        return {**DEFAULT_SPEED, **json.loads(TIMINGS.read_text())}
    except Exception:
        return dict(DEFAULT_SPEED)


def save_speed(job, speed):
    for k, st in job.stages.items():
        if st.get('s') is not None and st['state'] == 'done':
            got = st['s'] if k == 'lyrics' else st['s'] / max(1.0, job.duration)
            got = min(got, 4 * DEFAULT_SPEED[k])  # a one-off (first model download) mustn't skew the estimates
            speed[k] = round(0.5 * speed.get(k, got) + 0.5 * got, 4)
    try:
        TIMINGS.parent.mkdir(parents=True, exist_ok=True)
        TIMINGS.write_text(json.dumps(speed))
    except Exception:
        pass


def real_pipeline(job: Job, src: pathlib.Path, info: dict, f: dict, opts: dict, reuse: bool):
    """The work, stage by stage. Returns the meta dict to write."""
    import extract_melody as EX
    d = f['dir']
    d.mkdir(parents=True, exist_ok=True)
    meta = {}
    if not reuse:
        stats = EX.run(src, d, title=job.bid, keep_vocals=True, progress=job.enter)
        meta['melody'] = {k: stats.get(k) for k in ('notes', 'phrases', 'range', 'bpm')}
    else:
        job.skip('separate', 'melody', 'backing')
    for k in ('prepare', 'separate', 'melody', 'backing'):
        if job.stages[k]['state'] == 'running':
            job.finish(k)
    if f['lyrics'].exists() and not opts.get('lyrics'):
        job.skip('lyrics', 'transcribe')
        return meta

    def need_vocals():
        job.stages['separate']['state'] = 'waiting'
        job.enter('separate')
        s = EX.run(src, d, title=job.bid, keep_vocals=True, progress=lambda st: None, stages=('separate',))
        job.finish('separate')
        return pathlib.Path(s['vocals']) if s.get('vocals') else None

    def prog(stage):
        job.enter(stage)
    lm = LY.make_lyrics(info, f['melody'], f['lyrics'], f['vocals'], use_lrclib=opts.get('lyrics') != 'whisper',
                        use_whisper=opts.get('lyrics') != 'lrclib', progress=prog, need_vocals=need_vocals)
    for k in ('lyrics', 'transcribe', 'separate'):
        if job.stages[k]['state'] == 'running':
            job.finish(k)
    job.skip('lyrics', 'transcribe')
    lm.pop('secs', None)
    meta['lyrics'] = lm
    return meta


class Helper:
    def __init__(self, root=ROOT, pipeline=real_pipeline):
        self.bundles = Bundles(root)
        self.pipeline = pipeline
        self.jobs = {}
        self.active = None
        self.lock = threading.Lock()
        self.speed = load_speed()

    def busy(self):
        return self.active is not None and self.jobs[self.active].state in ('queued', 'running')

    def start(self, upload: pathlib.Path, name: str, opts: dict):
        title = safe_title(name)
        sha = hashlib.sha256(upload.read_bytes()).hexdigest()
        try:
            info = LY.probe(upload)
        except Exception:
            upload.unlink(missing_ok=True)
            raise ValueError('decode')
        if not info.get('duration'):
            upload.unlink(missing_ok=True)
            raise ValueError('decode')
        existing = None if opts.get('fresh') else self.bundles.find(sha, title)
        bid = existing or title
        f = self.bundles.adopt(bid) if existing else self.bundles.files(bid)
        reuse = bool(existing) and f['melody'].exists() and f['backing'].exists()
        job = Job(bid, info.get('duration') or 1.0)
        if reuse and f['lyrics'].exists() and not opts.get('lyrics'):
            for k in job.stages:
                job.stages[k]['state'] = 'skipped'
            job.state = 'done'
            self.jobs[job.id] = job
            upload.unlink(missing_ok=True)
            return job, True
        with self.lock:
            if self.busy():
                upload.unlink(missing_ok=True)
                return None, False
            self.jobs[job.id] = job
            self.active = job.id
        threading.Thread(target=self._run, args=(job, upload, info, f, opts, reuse, sha, name), daemon=True).start()
        return job, False

    def _run(self, job, upload, info, f, opts, reuse, sha, name):
        job.state = 'running'
        log('import', job.bid, 'reuse' if reuse else 'full', f"{job.duration:.0f}s audio")
        try:
            job.enter('prepare')
            job.finish('prepare')
            meta = self.pipeline(job, upload, info, f, opts, reuse)
            old = self.bundles.meta(f)
            if not (meta.get('melody') or old.get('melody')) and f['melody'].exists():
                try:  # a Phase 1 bundle: count what its MIDI holds
                    ph, ns = LY.melody_times(f['melody'])
                    meta['melody'] = {'notes': len(ns), 'phrases': len(ph)}
                except Exception:
                    pass
            new = {'v': 1, 'id': job.bid, 'title': info.get('title') or job.bid, 'artist': info.get('artist'),
                   'album': info.get('album'),
                   'source': {'file': pathlib.Path(name).name, 'sha256': sha, 'duration_s': round(job.duration, 1)},
                   'melody': meta.get('melody') or old.get('melody'),
                   'lyrics': meta.get('lyrics') or old.get('lyrics') or {'source': 'none', 'lines': 0},
                   'stages_s': {k: st['s'] for k, st in job.stages.items() if st.get('s') is not None},
                   'created': old.get('created') or time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
            f['dir'].mkdir(parents=True, exist_ok=True)
            f['dir'].joinpath('meta.json').write_text(json.dumps(new, indent=1, ensure_ascii=False))
            job.state = 'done'
            save_speed(job, self.speed)
            ly = new['lyrics']
            log('done', job.bid, 'lyrics:', ly.get('source'), ly.get('lines'), 'lines', new['stages_s'])
        except Cancelled:
            job.state = 'cancelled'
            log('cancelled', job.bid)
        except Exception as e:
            code = 'decode' if job.current == 'prepare' else 'separate' if job.current == 'separate' else \
                'disk' if isinstance(e, OSError) else 'internal'
            job.state = 'error'
            job.error = {'code': code, 'message': {
                'decode': "That file couldn't be read as audio.",
                'separate': "Separating the voice failed.",
                'disk': "Couldn't write the song files on the Mac.",
            }.get(code, 'Something went wrong in the helper.')}
            if job.current and job.stages[job.current]['state'] == 'running':
                job.finish(job.current, 'error')
            log('error', job.bid, type(e).__name__)
            traceback.print_exc(limit=3)
        finally:
            upload.unlink(missing_ok=True)


# ---------- HTTP ----------

CT = {'melody.mid': 'audio/midi', 'backing.m4a': 'audio/mp4', 'lyrics.lrc': 'text/plain; charset=utf-8',
      'meta.json': 'application/json'}


def make_handler(helper: Helper, port: int, origins: set):
    hosts = {f'127.0.0.1:{port}', f'localhost:{port}'}

    class H(http.server.BaseHTTPRequestHandler):
        server_version = 'piano-lab-helper/0.1'

        def log_message(self, fmt, *args):  # quiet: stage logs only
            pass

        def guard(self):
            if self.headers.get('Host') not in hosts:
                self.reply(421, {'error': 'wrong host'}, cors=False)
                return False
            o = self.headers.get('Origin')
            if o is not None and o not in origins:
                self.reply(403, {'error': 'origin not allowed'}, cors=False)
                return False
            return True

        def cors(self):
            o = self.headers.get('Origin')
            if o in origins:
                self.send_header('Access-Control-Allow-Origin', o)
                self.send_header('Vary', 'Origin')

        def reply(self, code, obj=None, body=None, ctype='application/json', cors=True):
            data = body if body is not None else (json.dumps(obj).encode() if obj is not None else b'')
            self.send_response(code)
            if cors:
                self.cors()
            if data or code != 204:
                self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            if data and self.command != 'HEAD':
                self.wfile.write(data)

        def do_OPTIONS(self):
            if not self.guard():
                return
            self.send_response(204)
            self.cors()
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.send_header('Access-Control-Max-Age', '600')
            self.send_header('Content-Length', '0')
            self.end_headers()

        def do_GET(self):
            if not self.guard():
                return
            u = urllib.parse.urlparse(self.path)
            parts = [urllib.parse.unquote(p) for p in u.path.strip('/').split('/')]
            if parts == ['api', 'health']:
                return self.reply(200, {'app': 'piano-lab-helper', 'v': 1, 'busy': helper.busy(),
                                        'whisper': LY.whisper_backend()})
            if parts == ['api', 'bundles']:
                return self.reply(200, helper.bundles.listing())
            if len(parts) == 4 and parts[:2] == ['api', 'bundles'] and parts[3] in CT:
                f = helper.bundles.scan().get(parts[2])  # ids come from our own listing only
                if not f:
                    return self.reply(404, {'error': 'no such song'})
                key = {'melody.mid': 'melody', 'backing.m4a': 'backing', 'lyrics.lrc': 'lyrics',
                       'meta.json': 'meta'}[parts[3]]
                p = f.get(key)
                if not p or not p.exists():
                    return self.reply(404, {'error': 'not in this bundle'})
                return self.reply(200, body=p.read_bytes(), ctype=CT[parts[3]])
            if len(parts) == 3 and parts[:2] == ['api', 'jobs']:
                j = helper.jobs.get(parts[2])
                return self.reply(200, j.view(helper.speed)) if j else self.reply(404, {'error': 'no such job'})
            self.reply(404, {'error': 'not found'})

        def do_POST(self):
            if not self.guard():
                return
            u = urllib.parse.urlparse(self.path)
            parts = u.path.strip('/').split('/')
            q = dict(urllib.parse.parse_qsl(u.query))
            if parts == ['api', 'import']:
                n = int(self.headers.get('Content-Length') or 0)
                if n <= 0:
                    return self.reply(400, {'error': 'empty upload'})
                if n > MAX_UPLOAD:
                    return self.reply(413, {'error': 'file too large'})
                # busy is checked after reading the body (in start), so the client gets the 409, not a broken pipe
                name = q.get('name') or 'song.mp3'
                ext = pathlib.Path(name).suffix.lower()
                fd, tmp = tempfile.mkstemp(suffix=ext if re.fullmatch(r'\.[a-z0-9]{1,5}', ext or '') else '.mp3')
                with os.fdopen(fd, 'wb') as out:
                    left = n
                    while left:
                        chunk = self.rfile.read(min(1 << 20, left))
                        if not chunk:
                            break
                        out.write(chunk)
                        left -= len(chunk)
                opts = {'fresh': q.get('fresh') == '1', 'lyrics': q.get('lyrics') if q.get('lyrics') in
                        ('whisper', 'lrclib', 'redo') else None}
                try:
                    job, done = helper.start(pathlib.Path(tmp), name, opts)
                except ValueError:
                    return self.reply(400, {'error': {'code': 'decode',
                                                      'message': "That file couldn't be read as audio."}})
                if job is None:
                    return self.reply(409, {'busy': True, 'job': helper.active})
                if done:
                    return self.reply(200, {'job': job.id, 'id': job.bid, 'state': 'done'})
                return self.reply(202, {'job': job.id, 'id': job.bid})
            if len(parts) == 4 and parts[:2] == ['api', 'jobs'] and parts[3] == 'cancel':
                j = helper.jobs.get(parts[2])
                if not j:
                    return self.reply(404, {'error': 'no such job'})
                j.cancel = True
                return self.reply(200, {'job': j.id, 'cancel': True})
            self.reply(404, {'error': 'not found'})

    return H


def serve(port=PORT, root=ROOT, pipeline=real_pipeline, extra_origins=()):
    helper = Helper(pathlib.Path(root), pipeline)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), make_handler(helper, port, ORIGINS | set(extra_origins)))
    srv.daemon_threads = True
    return srv, helper


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', type=int, default=PORT)
    ap.add_argument('--root', type=pathlib.Path, default=ROOT)
    a = ap.parse_args()
    a.root.mkdir(parents=True, exist_ok=True)
    srv, helper = serve(a.port, a.root)
    log(f'Piano Lab helper on http://127.0.0.1:{a.port} · songs in {a.root} · whisper: {LY.whisper_backend()}')
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
