#!/usr/bin/env python3
"""Timed lyrics for a Piano Lab song bundle (spec: docs/import-spec.md section 5).

1. LRCLIB (https://lrclib.net): /api/get with artist, title, album and duration (±2 s),
   then /api/search filtered to ±2 s.
2. On a miss: Whisper (mlx-whisper, else faster-whisper) on the separated vocal stem,
   words grouped into lines on the melody's phrase markers.

Writes "<title>.lrc" with timed lines only. Never prints or logs lyric text: the CLI
reports the source and line count.

Usage:
  python3 tools/lyrics.py "song.mp3" --midi "<title> - vocal melody.mid" [--vocals stem.flac] --out "<title>.lrc"
  options: --no-lrclib (Whisper only) · --no-whisper (LRCLIB only)
"""
import argparse, json, pathlib, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

LRCLIB = 'https://lrclib.net'
UA = 'piano-lab-helper/0.1'
TOLERANCE_S = 2.0
WHISPER_MLX = 'mlx-community/whisper-large-v3-turbo'
WHISPER_FASTER = 'small'


# ---------- song identity ----------

def probe(audio: pathlib.Path) -> dict:
    """artist, title, album (None when untagged) and duration in seconds.
    Asks ffprobe for those tags only, so embedded lyrics tags are never read."""
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                        'format=duration:format_tags=artist,title,album', '-of', 'json', str(audio)],
                       capture_output=True, text=True, check=True)
    fmt = json.loads(r.stdout).get('format', {})
    tags = {k.lower(): v for k, v in (fmt.get('tags') or {}).items()}
    info = {'artist': tags.get('artist') or None, 'title': tags.get('title') or None,
            'album': tags.get('album') or None, 'duration': float(fmt.get('duration') or 0)}
    if not (info['artist'] and info['title']):
        a, t = from_filename(audio.stem)
        info['artist'] = info['artist'] or a
        info['title'] = info['title'] or t
    return info


def from_filename(stem: str):
    stem = stem.replace(' (SPOTISAVER)', '').strip()
    m = re.split(r'\s[-–—]\s', stem, maxsplit=1)
    return (m[0].strip(), m[1].strip()) if len(m) == 2 else (None, stem)


def first_artist(artist: str) -> str:
    return re.split(r'\s*(?:/|,|;|&|\bfeat\.?|\bft\.?)\s*', artist or '', maxsplit=1)[0].strip()


def clean_title(title: str) -> str:
    t = re.sub(r'\s*[\[(][^\])]*[\])]', '', title or '')       # (Cinematic), [From …], (feat. …)
    t = re.sub(r'\s+[-–—]\s+.*$', '', t)                       # " - Remastered", " - Cinematic"
    return t.strip(' ?!') or title


# ---------- LRC text ----------

TAG = re.compile(r'\[(\d+):(\d{1,2}(?:[.:]\d{1,3})?)\]')
WORDTAG = re.compile(r'<\d+:\d{1,2}(?:[.:]\d{1,3})?>')
OFFSET = re.compile(r'^\[offset:\s*([+-]?\d+)\]', re.I)


def parse_lrc(text: str):
    """LRC text -> sorted [(seconds, line)]. Drops ID tags and word-level tags,
    splits lines that carry several timestamps, applies [offset:ms]."""
    out, offset = [], 0.0
    for raw in (text or '').splitlines():
        raw = raw.strip()
        m = OFFSET.match(raw)
        if m:
            offset = int(m.group(1)) / 1000.0
            continue
        times, pos = [], 0
        while True:
            m = TAG.match(raw, pos)
            if not m:
                break
            times.append(int(m.group(1)) * 60 + float(m.group(2).replace(':', '.')))
            pos = m.end()
        if not times:
            continue
        line = WORDTAG.sub('', raw[pos:]).strip()
        out.extend((max(0.0, t - offset), line) for t in times)
    out.sort(key=lambda x: x[0])
    return out


def fmt_time(t: float) -> str:
    t = max(0.0, t)
    m = int(t // 60)
    return f'[{m:02d}:{t - m * 60:05.2f}]'


def write_lrc(path: pathlib.Path, lines) -> int:
    path.write_text(''.join(f'{fmt_time(t)} {s}'.rstrip() + '\n' for t, s in lines), encoding='utf-8')
    return len(lines)


# ---------- LRCLIB ----------

class Http:
    """Sequential GETs, 300 ms apart, honouring 429 Retry-After. Swappable in tests."""
    def __init__(self, delay=0.3, timeout=10):
        self.delay, self.timeout, self.last = delay, timeout, 0.0

    def get(self, path, params):
        wait = self.last + self.delay - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        url = LRCLIB + path + '?' + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        for attempt in range(3):
            self.last = time.monotonic()
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}),
                                            timeout=self.timeout) as r:
                    return r.status, json.loads(r.read().decode('utf-8'))
            except urllib.error.HTTPError as e:
                if e.code in (429, 503) and attempt < 2:
                    time.sleep(min(30.0, float(e.headers.get('Retry-After') or 1)) + 0.2 * attempt)
                    continue
                return e.code, None
            except (urllib.error.URLError, TimeoutError, OSError, ValueError):
                return 0, None
        return 0, None


def lrclib_lookup(info: dict, http: Http = None):
    """Returns (status, record): status 'synced' (record has syncedLyrics), 'instrumental' or 'miss'.
    The record is only passed on, never printed."""
    http = http or Http()
    dur = info.get('duration') or 0
    ok = lambda r: isinstance(r, dict) and abs(float(r.get('duration') or 0) - dur) <= TOLERANCE_S
    if info.get('artist') and info.get('title'):
        st, rec = http.get('/api/get', {'track_name': info['title'], 'artist_name': info['artist'],
                                        'album_name': info.get('album'),
                                        'duration': int(round(dur)) if 1 <= dur <= 3600 else None})
        if st == 200 and isinstance(rec, dict):
            if rec.get('instrumental'):
                return 'instrumental', rec
            if rec.get('syncedLyrics'):
                return 'synced', rec
    queries = [{'track_name': info.get('title'), 'artist_name': first_artist(info.get('artist'))}]
    q = ' '.join(x for x in (first_artist(info.get('artist')), clean_title(info.get('title'))) if x)
    if q:
        queries.append({'q': q})
    for params in queries:
        if not (params.get('track_name') or params.get('q')):
            continue
        st, recs = http.get('/api/search', params)
        if st != 200 or not isinstance(recs, list):
            continue
        cands = [r for r in recs if ok(r) and r.get('syncedLyrics')]
        if cands:
            return 'synced', min(cands, key=lambda r: abs(float(r['duration']) - dur))
        if any(ok(r) and r.get('instrumental') for r in recs):
            return 'instrumental', next(r for r in recs if ok(r) and r.get('instrumental'))
    return 'miss', None


# ---------- melody (phrase markers and note spans, in seconds) ----------

def melody_times(midi_path: pathlib.Path):
    import mido
    t, phrases, notes, on = 0.0, [], [], {}
    for msg in mido.MidiFile(str(midi_path)):
        t += msg.time
        if msg.is_meta and msg.type == 'marker' and msg.text.strip().lower() == 'phrase':
            phrases.append(t)
        elif msg.type == 'note_on' and msg.velocity > 0:
            on[msg.note] = t
        elif msg.type in ('note_off', 'note_on') and msg.note in on:
            notes.append((on.pop(msg.note), t))
    notes.sort()
    if not phrases and notes:
        phrases = [notes[0][0]]
    return sorted(set(phrases)), notes


def offset_hint(lines, phrases):
    gaps = sorted(min(phrases, key=lambda p: abs(p - t)) - t for t, s in lines if s) if phrases else []
    return round(-gaps[len(gaps) // 2], 2) if gaps else None


# ---------- Whisper ----------

def whisper_backend():
    try:
        import mlx_whisper  # noqa: F401
        return 'mlx'
    except Exception:
        pass
    try:
        import faster_whisper  # noqa: F401
        return 'faster'
    except Exception:
        return None


def transcribe_words(vocals: pathlib.Path, backend=None):
    """-> [(start, end, word)] after dropping low-confidence segments."""
    backend = backend or whisper_backend()
    words = []
    if backend == 'mlx':
        import mlx_whisper
        res = mlx_whisper.transcribe(str(vocals), path_or_hf_repo=WHISPER_MLX, word_timestamps=True,
                                     condition_on_previous_text=False, verbose=None)
        for seg in res.get('segments', []):
            if seg.get('no_speech_prob', 0) > 0.6 or seg.get('avg_logprob', 0) < -1.0:
                continue
            words += [(w['start'], w['end'], w['word'].strip()) for w in seg.get('words', []) if w['word'].strip()]
    elif backend == 'faster':
        from faster_whisper import WhisperModel
        model = WhisperModel(WHISPER_FASTER, device='cpu', compute_type='int8')
        segs, _ = model.transcribe(str(vocals), word_timestamps=True, condition_on_previous_text=False)
        for seg in segs:
            if seg.no_speech_prob > 0.6 or seg.avg_logprob < -1.0:
                continue
            words += [(w.start, w.end, w.word.strip()) for w in (seg.words or []) if w.word.strip()]
    else:
        raise RuntimeError('no Whisper installed (pip install mlx-whisper)')
    return words


def words_to_lines(words, phrases, notes, near=0.5, lead=0.25, max_words=12, gap_clear=4.0):
    """Spec 5.3: keep words near a melody note, one line per phrase, split long lines,
    add an empty line to clear the display in long breaks. -> [(seconds, line)]"""
    import bisect
    starts = [n[0] for n in notes]
    def near_note(t):
        i = bisect.bisect_right(starts, t + near) - 1
        for j in range(max(0, i - 3), min(len(notes), i + 2)):
            s, e = notes[j]
            if s - near <= t <= e + near:
                return True
        return False
    kept = [w for w in words if near_note(w[0])]
    bounds = [p - lead for p in phrases] or [0.0]
    groups = {}
    for w in kept:
        k = max(0, bisect.bisect_right(bounds, w[0]) - 1)
        groups.setdefault(k, []).append(w)
    chunks = []
    for k in sorted(groups):
        todo = [sorted(groups[k])]
        while todo:
            g = todo.pop(0)
            if len(g) > max_words:
                cut = max(range(1, len(g)), key=lambda i: g[i][0] - g[i - 1][1])
                todo[:0] = [g[:cut], g[cut:]]
            else:
                chunks.append(g)
    lines = []
    for i, g in enumerate(chunks):
        lines.append((g[0][0], ' '.join(w[2] for w in g)))
        if i + 1 < len(chunks) and chunks[i + 1][0][0] - g[-1][1] > gap_clear:
            lines.append((g[-1][1] + 0.5, ''))
    return lines


# ---------- the step ----------

def make_lyrics(info: dict, midi_path: pathlib.Path, out_lrc: pathlib.Path, vocals: pathlib.Path = None,
                use_lrclib=True, use_whisper=True, http: Http = None, progress=None, need_vocals=None):
    """Runs the lyrics step. need_vocals() is called when Whisper needs a stem the caller
    didn't pass (the server re-separates); returns the stem path or None.
    Returns a meta dict (no lyric text): source, lines, lrclib_id, lrclib_duration_s,
    whisper_model, offset_hint_s, secs."""
    progress = progress or (lambda s: None)
    meta = {'source': 'none', 'lines': 0}
    t0 = time.monotonic()
    phrases, notes = melody_times(midi_path)
    if use_lrclib:
        progress('lyrics')
        st, rec = lrclib_lookup(info, http)
        if st == 'instrumental':
            meta.update(source='none', instrumental=True, lrclib_id=rec.get('id'))
            meta['secs'] = {'lyrics': round(time.monotonic() - t0, 1)}
            return meta
        if st == 'synced':
            lines = parse_lrc(rec['syncedLyrics'])
            if lines:
                meta.update(source='lrclib', lines=write_lrc(out_lrc, lines), lrclib_id=rec.get('id'),
                            lrclib_duration_s=rec.get('duration'), offset_hint_s=offset_hint(lines, phrases))
                meta['secs'] = {'lyrics': round(time.monotonic() - t0, 1)}
                return meta
    meta['secs'] = {'lyrics': round(time.monotonic() - t0, 1)}
    if use_whisper and whisper_backend():
        if not (vocals and vocals.exists()):
            vocals = need_vocals() if need_vocals else None
        if vocals and vocals.exists():
            progress('transcribe')
            t1 = time.monotonic()
            backend = whisper_backend()
            lines = words_to_lines(transcribe_words(vocals, backend), phrases, notes)
            meta['secs']['transcribe'] = round(time.monotonic() - t1, 1)
            if lines:
                meta.update(source='whisper', lines=write_lrc(out_lrc, lines),
                            whisper_model=WHISPER_MLX if backend == 'mlx' else f'faster-whisper {WHISPER_FASTER}',
                            offset_hint_s=offset_hint(lines, phrases))
    return meta


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio', type=pathlib.Path, help='the source mp3 (for tags and duration)')
    ap.add_argument('--midi', type=pathlib.Path, required=True)
    ap.add_argument('--vocals', type=pathlib.Path)
    ap.add_argument('--out', type=pathlib.Path, required=True)
    ap.add_argument('--no-lrclib', action='store_true')
    ap.add_argument('--no-whisper', action='store_true')
    a = ap.parse_args()
    info = probe(a.audio)
    meta = make_lyrics(info, a.midi, a.out, a.vocals, use_lrclib=not a.no_lrclib, use_whisper=not a.no_whisper)
    print(json.dumps(meta))  # counts and ids only, never lyric text


if __name__ == '__main__':
    main()
