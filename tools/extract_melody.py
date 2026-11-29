#!/usr/bin/env python3
"""Turn a song you own into karaoke material for Piano Lab.

Outputs, next to each other in --out:
  <title> - vocal melody.mid   single track "Vocal melody", beat-aligned bars,
                               a marker at the start of every sung phrase
  <title> - instrumental.m4a   the song with vocals removed, for "Backing audio"

MIDI time 0 equals audio time 0, so Piano Lab can sync the backing audio to it.

Usage:
  python3 tools/extract_melody.py "song.mp3" [--out out/] [--start 40 --duration 20]
  python3 tools/extract_melody.py "song.mp3" --vocals vocals.wav   # skip separation
  python3 tools/extract_melody.py "song.mp3" --keep-vocals         # also keep the vocal stem (.flac)
  python3 tools/extract_melody.py "song.mp3" --model best           # slow, best separation (batch runs)

The helper server (tools/server.py) calls run() directly.

Requires: pip install "audio-separator[cpu]" audioread librosa mido numpy ; ffmpeg on PATH.
Separation models (--model), downloaded from GitHub on first use:
  fast (default)   Kim_Vocal_2 (~67 MB), about 3-4 min per song on an M1
  blend            Kim_Vocal_2 + UVR-MDX-NET-Inst_HQ_4 (+59 MB) averaged, about 6-7 min, slightly better
  best             BS-Roformer 1297 (~640 MB), about 35 min per song; for batch runs
  or any audio-separator model filename.
"""
import argparse, pathlib, subprocess, sys, tempfile, urllib.request
import numpy as np

MODEL_URL = "https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/{}"
SR, HOP = 22050, 256
MODELS = {'blend': ['Kim_Vocal_2.onnx', 'UVR-MDX-NET-Inst_HQ_4.onnx'],
          'fast': ['Kim_Vocal_2.onnx'],
          'best': ['model_bs_roformer_ep_317_sdr_12.9755.ckpt']}
VOICED_PROB = 0.05   # pYIN: quiet frames less sure than this are not singing
LOUD_RATIO = 0.2     # x the 95th percentile loudness (-14 dB): voiced frames this loud count too, ...
LOUD_SPAN = 9        # ... unless further than this many semitones from the sure frames within 1 s
RMS_FLOOR = 1.0      # x the 10th percentile loudness of voiced frames
CHANGE_FRAMES = 5    # frames on another semitone before a new note starts
PHRASE_GAP, MIN_PHRASE, MAX_PHRASE, JOIN_GAP = 0.5, 2.0, 15.0, 1.5  # seconds
NAMES = ['Do', 'Do#', 'Re', 'Re#', 'Mi', 'Fa', 'Fa#', 'Sol', 'Sol#', 'La', 'La#', 'Si']


def ensure_model(model_dir: pathlib.Path, name: str) -> None:
    model_dir.mkdir(parents=True, exist_ok=True)
    dest = model_dir / name
    if not dest.exists():
        print(f"Downloading {name} …")
        urllib.request.urlretrieve(MODEL_URL.format(name), dest)


def restore_level(mix, voc, ins):
    """audio-separator writes stems at their own level. Fit one gain per stem so that
    voice + instrumental add up to the original mix again."""
    A = np.stack([voc.ravel(), ins.ravel()], 1)
    g = np.linalg.lstsq(A.T @ A, A.T @ mix.ravel(), rcond=None)[0]
    g = [float(x) if 0.5 <= x <= 3 else 1.0 for x in g]  # a silent stem has no meaningful gain
    return voc * g[0], ins * g[1]


def separate(src: pathlib.Path, work: pathlib.Path, model_dir: pathlib.Path, model: str):
    """-> (vocals.wav, instrumental.wav). A preset with several models averages their stems."""
    import soundfile as sf
    from audio_separator.separator import Separator
    mix, sr = sf.read(str(src), dtype='float32', always_2d=True)
    stems = []
    for name in MODELS.get(model, [model]):
        ensure_model(model_dir, name)
        sep = Separator(model_file_dir=str(model_dir), output_dir=str(work), output_format='WAV')
        sep.load_model(model_filename=name)
        outs = sep.separate(str(src))
        voc, ins = (sf.read(str(work / next(o for o in outs if tag in o)), dtype='float32', always_2d=True)[0]
                    for tag in ('(Vocals)', '(Instrumental)'))
        n = min(len(mix), len(voc), len(ins))
        stems.append(restore_level(mix[:n], voc[:n], ins[:n]))
    n = min(len(v) for v, _ in stems)
    paths = []
    for k, fname in enumerate(('vocals.wav', 'instrumental.wav')):
        y = np.mean([s[k][:n] for s in stems], axis=0)
        y *= min(1.0, 0.99 / max(float(np.abs(y).max()), 1e-9))  # no clipping
        sf.write(str(work / fname), y, sr, subtype='PCM_16')
        paths.append(work / fname)
    return tuple(paths)


def track_pitch(vocals: pathlib.Path):
    import librosa
    y, _ = librosa.load(str(vocals), sr=SR, mono=True)
    f0, voiced, prob = librosa.pyin(y, fmin=65, fmax=1050, sr=SR, frame_length=2048, hop_length=HOP)
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=HOP)[0][:len(f0)]
    times = librosa.times_like(f0, sr=SR, hop_length=HOP)
    midi = librosa.hz_to_midi(f0)
    floor = max(0.005, float(np.percentile(rms[voiced], 10)) * RMS_FLOOR) if voiced.any() else 0.005
    loud = rms > float(np.percentile(rms, 95)) * LOUD_RATIO  # full voice can score a very low pYIN probability
    singing = voiced & (rms > floor)  # the rest is separation bleed and breaths
    sure = singing & (prob > VOICED_PROB)
    keep = sure | (singing & loud)
    win = int(SR / HOP)  # 1 s
    sure_midi = np.where(sure, midi, np.nan)
    for i in np.flatnonzero(keep & ~sure):  # drop octave slips among the unsure frames
        near = sure_midi[max(0, i - win):i + win + 1]
        near = near[~np.isnan(near)]
        if len(near) >= 10 and abs(midi[i] - np.median(near)) > LOUD_SPAN:
            keep[i] = False
    midi[~keep] = np.nan
    return times, midi


def nanmedian_filter(x, k=5):
    out = np.full_like(x, np.nan)
    h = k // 2
    for i in range(len(x)):
        w = x[max(0, i - h):i + h + 1]
        w = w[~np.isnan(w)]
        if len(w) and not np.isnan(x[i]):
            out[i] = np.median(w)
    return out


def segment(times, midi, min_dur=0.09, max_gap=0.15, change_frames=CHANGE_FRAMES):
    """Voiced frames -> notes. A note ends on silence longer than max_gap, or when the
    rounded pitch stays on another semitone for change_frames frames."""
    sm = nanmedian_filter(midi)
    dt = times[1] - times[0]
    notes, cur, gap, other = [], None, 0, []
    def close(end_i):
        nonlocal cur
        if cur is None:
            return
        s, frames = cur
        if frames and (end_i - s) * dt >= min_dur:
            notes.append([times[s], times[end_i - 1] + dt, int(round(np.median(frames)))])
        cur = None
    for i, v in enumerate(sm):
        if np.isnan(v):
            gap += 1
            if cur and gap * dt > max_gap:
                close(i - gap + 1); other = []
            continue
        gap = 0
        q = int(round(v))
        if cur is None:
            cur = (i, [v]); other = []; continue
        if q == int(round(np.median(cur[1]))):
            cur[1].append(v); other = []
        else:
            other.append((i, v))
            if len(other) >= change_frames:
                close(other[0][0])
                cur = (other[0][0], [o[1] for o in other]); other = []
    close(len(sm))
    merged = []  # join same-pitch fragments split by a tiny gap
    for n in notes:
        if merged and merged[-1][2] == n[2] and n[0] - merged[-1][1] < 0.08:
            merged[-1][1] = n[1]
        else:
            merged.append(n)
    return merged


def beat_grid(mix: pathlib.Path):
    import librosa
    y, _ = librosa.load(str(mix), sr=SR, mono=True)
    tempo, frames = librosa.beat.beat_track(y=y, sr=SR, hop_length=HOP, units='frames')
    beats = librosa.frames_to_time(frames, sr=SR, hop_length=HOP)
    if len(beats) < 4:
        beats = np.arange(0, len(y) / SR, 0.5)
    return float(np.atleast_1d(tempo)[0]), beats


def split_phrases(notes, phrase_gap=PHRASE_GAP, min_len=MIN_PHRASE, max_len=MAX_PHRASE, join_gap=JOIN_GAP):
    """Notes -> indices of the notes that start a sung phrase.
    1. A rest longer than phrase_gap starts a phrase.
    2. A phrase shorter than min_len (or of one note) joins its nearer neighbour, if the rest
       between them is at most join_gap and the result stays within max_len.
    3. A phrase longer than max_len is cut at its longest rest, as often as needed."""
    if not notes:
        return []
    groups, end = [[0, 1]], notes[0][1]  # [first, past-last] note index
    for i in range(1, len(notes)):
        if notes[i][0] - end > phrase_gap:
            groups.append([i, i + 1])
        else:
            groups[-1][1] = i + 1
        end = max(end, notes[i][1])
    start = lambda g: notes[g[0]][0]
    stop = lambda g: max(n[1] for n in notes[g[0]:g[1]])
    length = lambda g: stop(g) - start(g)
    while True:
        short = sorted((k for k, g in enumerate(groups) if length(g) < min_len or g[1] - g[0] == 1),
                       key=lambda k: length(groups[k]))
        for k in short:
            options = []
            for a, b in ((k - 1, k), (k, k + 1)):
                if a >= 0 and b < len(groups):
                    rest = start(groups[b]) - stop(groups[a])
                    if rest <= join_gap and stop(groups[b]) - start(groups[a]) <= max_len:
                        options.append((rest, a))
            if options:
                a = min(options)[1]
                groups[a:a + 2] = [[groups[a][0], groups[a + 1][1]]]
                break
        else:
            break
    def cut(g):
        if length(g) <= max_len or g[1] - g[0] < 2:
            return [g]
        def score(i):  # prefer cuts that leave two real phrases, then the longest rest, then the middle
            left, right = [g[0], i], [i, g[1]]
            return (min(length(left), length(right)) >= min_len, notes[i][0] - stop(left),
                    -abs(notes[i][0] - (start(g) + stop(g)) / 2))
        i = max(range(g[0] + 1, g[1]), key=score)
        return cut([g[0], i]) + cut([i, g[1]])
    return [part[0] for g in groups for part in cut(g)]


def write_midi(path, notes, beats):
    import mido
    tpb = 480
    ib = float(np.median(np.diff(beats)))
    b0 = float(beats[0])
    pick = int(round(b0 / ib))  # beats before the first detected beat, as a pickup bar
    grid_t = [0.0] + ([b0] if pick else []) + list(beats[1:] if not pick else beats[1:])
    grid_k = [0] + ([pick * tpb] if pick else [])
    for i in range(1, len(beats)):
        grid_k.append((pick + i) * tpb)
    if not pick:
        grid_t = [0.0] + list(beats[1:]); grid_k = [0] + [i * tpb for i in range(1, len(beats))]
        # first beat is at ~0: treat the region 0..beats[1] as beat 0
    end_t = max([n[1] for n in notes] + [grid_t[-1]]) + 2 * ib
    while grid_t[-1] < end_t:
        grid_t.append(grid_t[-1] + ib); grid_k.append(grid_k[-1] + tpb)
    gt, gk = np.array(grid_t), np.array(grid_k)
    tick = lambda t: int(round(np.interp(t, gt, gk)))
    ev = []
    for i in range(1, len(gt)):
        us = int(round((gt[i] - gt[i - 1]) / ((gk[i] - gk[i - 1]) / tpb) * 1e6))
        ev.append((int(gk[i - 1]), 0, mido.MetaMessage('set_tempo', tempo=max(1, us))))
    if pick:
        ev.append((0, 0, mido.MetaMessage('time_signature', numerator=pick, denominator=4)))
    ev.append((pick * tpb if pick else 0, 0, mido.MetaMessage('time_signature', numerator=4, denominator=4)))
    starts = set(split_phrases(notes))
    for i, (s, e, p) in enumerate(notes):
        ts, te = tick(s), max(tick(e), tick(s) + 1)
        if i in starts:
            ev.append((ts, 1, mido.MetaMessage('marker', text='phrase')))
        ev.append((ts, 3, mido.Message('note_on', note=p, velocity=90)))
        ev.append((te, 2, mido.Message('note_off', note=p, velocity=0)))
    ev.sort(key=lambda x: (x[0], x[1]))
    mid = mido.MidiFile(ticks_per_beat=tpb)
    tr = mido.MidiTrack(); mid.tracks.append(tr)
    tr.append(mido.MetaMessage('track_name', name='Vocal melody'))
    last = 0
    for t, _, m in ev:
        tr.append(m.copy(time=t - last)); last = t
    mid.save(str(path))
    return sum(1 for _, k, _ in ev if k == 1)


DEFAULT_MODEL_DIR = pathlib.Path.home() / '.cache' / 'piano-lab-models'


def song_title(audio: pathlib.Path) -> str:
    return audio.stem.replace(' (SPOTISAVER)', '')


def run(audio: pathlib.Path, out: pathlib.Path, title: str = None, model='fast',
        model_dir: pathlib.Path = DEFAULT_MODEL_DIR, vocals_in: pathlib.Path = None,
        start: float = None, duration: float = None, keep_vocals=False, progress=None,
        stages=('separate', 'melody', 'backing')):
    """The whole extraction, callable from the helper server.
    progress(stage) is called as each stage starts: prepare, separate, melody, backing.
    stages: which outputs to make. 'separate' alone (with keep_vocals) only writes the vocal stem.
    Returns a stats dict."""
    progress = progress or (lambda s: None)
    out.mkdir(parents=True, exist_ok=True)
    title = title or song_title(audio)
    stats = {'title': title}
    with tempfile.TemporaryDirectory() as td:
        work = pathlib.Path(td)
        src = work / 'mix.wav'
        progress('prepare')
        cmd = ['ffmpeg', '-loglevel', 'error', '-y']
        if start is not None:
            cmd += ['-ss', str(start)]
        if duration is not None:
            cmd += ['-t', str(duration)]
        subprocess.run(cmd + ['-i', str(audio), '-ac', '2', '-ar', '44100', str(src)], check=True)
        if vocals_in:
            vocals, inst = vocals_in, None
        else:
            progress('separate')
            vocals, inst = separate(src, work, model_dir, model)
            if keep_vocals:
                stem = out / f'{title} - vocals.flac'
                subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(vocals), '-c:a', 'flac',
                                str(stem)], check=True)
                stats['vocals'] = str(stem)
        if 'melody' in stages:
            progress('melody')
            times, midi = track_pitch(vocals)
            notes = segment(times, midi)
            tempo, beats = beat_grid(src)
            mid_path = out / f'{title} - vocal melody.mid'
            stats['phrases'] = write_midi(mid_path, notes, beats)
            ps = [n[2] for n in notes]
            stats.update(notes=len(notes), bpm=round(tempo),
                         range=f"{NAMES[min(ps) % 12]}{min(ps) // 12 - 1}–{NAMES[max(ps) % 12]}{max(ps) // 12 - 1}"
                         if ps else '—')
        if inst and 'backing' in stages:
            progress('backing')
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(inst), '-c:a', 'aac', '-b:a', '256k',
                            str(out / f'{title} - instrumental.m4a')], check=True)
    return stats


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio', type=pathlib.Path)
    ap.add_argument('--out', type=pathlib.Path, default=pathlib.Path('out'))
    ap.add_argument('--model', default='fast', help='blend, fast, best, or a model filename')
    ap.add_argument('--model-dir', type=pathlib.Path, default=DEFAULT_MODEL_DIR)
    ap.add_argument('--vocals', type=pathlib.Path, help='already-separated vocals; skips separation')
    ap.add_argument('--keep-vocals', action='store_true',
                    help='also write "<title> - vocals.flac" (the separated stem, for the Whisper lyrics fallback)')
    ap.add_argument('--start', type=float, help='seconds; process only a section (for testing)')
    ap.add_argument('--duration', type=float)
    a = ap.parse_args()
    s = run(a.audio, a.out, model=a.model, model_dir=a.model_dir, vocals_in=a.vocals,
            start=a.start, duration=a.duration, keep_vocals=a.keep_vocals)
    print(f"{s['title']}: {s['notes']} notes, {s['phrases']} phrases, range {s['range']}, ~{s['bpm']} bpm -> {a.out}")


if __name__ == '__main__':
    main()
