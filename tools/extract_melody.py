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

Requires: pip install "audio-separator[cpu]" audioread librosa mido numpy ; ffmpeg on PATH.
The vocal model (Kim_Vocal_2.onnx, ~67 MB) is downloaded from GitHub on first run.
"""
import argparse, pathlib, subprocess, sys, tempfile, urllib.request
import numpy as np

MODEL_URL = "https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/{}"
SR, HOP = 22050, 256
NAMES = ['Do', 'Do#', 'Re', 'Re#', 'Mi', 'Fa', 'Fa#', 'Sol', 'Sol#', 'La', 'La#', 'Si']


def ensure_model(model_dir: pathlib.Path, name: str) -> None:
    model_dir.mkdir(parents=True, exist_ok=True)
    dest = model_dir / name
    if not dest.exists():
        print(f"Downloading {name} …")
        urllib.request.urlretrieve(MODEL_URL.format(name), dest)


def separate(src: pathlib.Path, work: pathlib.Path, model_dir: pathlib.Path, model: str):
    from audio_separator.separator import Separator
    ensure_model(model_dir, model)
    sep = Separator(model_file_dir=str(model_dir), output_dir=str(work), output_format='WAV')
    sep.load_model(model_filename=model)
    outs = sep.separate(str(src))
    voc = next(o for o in outs if '(Vocals)' in o)
    ins = next(o for o in outs if '(Instrumental)' in o)
    return work / voc, work / ins


def track_pitch(vocals: pathlib.Path):
    import librosa
    y, _ = librosa.load(str(vocals), sr=SR, mono=True)
    f0, voiced, prob = librosa.pyin(y, fmin=65, fmax=1050, sr=SR, frame_length=2048, hop_length=HOP)
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=HOP)[0][:len(f0)]
    times = librosa.times_like(f0, sr=SR, hop_length=HOP)
    midi = librosa.hz_to_midi(f0)
    floor = max(0.005, float(np.percentile(rms[voiced], 10)) * 0.2) if voiced.any() else 0.005
    midi[~(voiced & (rms > floor) & (prob > 0.05))] = np.nan  # drop separation bleed and breaths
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


def segment(times, midi, min_dur=0.09, max_gap=0.15, change_frames=3):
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


def write_midi(path, notes, beats, phrase_gap=0.5):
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
    last_end = -1e9
    for s, e, p in notes:
        ts, te = tick(s), max(tick(e), tick(s) + 1)
        if s - last_end > phrase_gap:
            ev.append((ts, 1, mido.MetaMessage('marker', text='phrase')))
        ev.append((ts, 3, mido.Message('note_on', note=p, velocity=90)))
        ev.append((te, 2, mido.Message('note_off', note=p, velocity=0)))
        last_end = e
    ev.sort(key=lambda x: (x[0], x[1]))
    mid = mido.MidiFile(ticks_per_beat=tpb)
    tr = mido.MidiTrack(); mid.tracks.append(tr)
    tr.append(mido.MetaMessage('track_name', name='Vocal melody'))
    last = 0
    for t, _, m in ev:
        tr.append(m.copy(time=t - last)); last = t
    mid.save(str(path))
    return sum(1 for _, k, _ in ev if k == 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio', type=pathlib.Path)
    ap.add_argument('--out', type=pathlib.Path, default=pathlib.Path('out'))
    ap.add_argument('--model', default='Kim_Vocal_2.onnx')
    ap.add_argument('--model-dir', type=pathlib.Path, default=pathlib.Path.home() / '.cache' / 'piano-lab-models')
    ap.add_argument('--vocals', type=pathlib.Path, help='already-separated vocals; skips separation')
    ap.add_argument('--start', type=float, help='seconds; process only a section (for testing)')
    ap.add_argument('--duration', type=float)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    title = a.audio.stem.replace(' (SPOTISAVER)', '')
    with tempfile.TemporaryDirectory() as td:
        work = pathlib.Path(td)
        src = work / 'mix.wav'
        cmd = ['ffmpeg', '-loglevel', 'error', '-y']
        if a.start is not None:
            cmd += ['-ss', str(a.start)]
        if a.duration is not None:
            cmd += ['-t', str(a.duration)]
        subprocess.run(cmd + ['-i', str(a.audio), '-ac', '2', '-ar', '44100', str(src)], check=True)
        if a.vocals:
            vocals, inst = a.vocals, None
        else:
            vocals, inst = separate(src, work, a.model_dir, a.model)
        times, midi = track_pitch(vocals)
        notes = segment(times, midi)
        tempo, beats = beat_grid(src)
        mid_path = a.out / f'{title} - vocal melody.mid'
        phrases = write_midi(mid_path, notes, beats)
        if inst:
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(inst), '-c:a', 'aac', '-b:a', '192k',
                            str(a.out / f'{title} - instrumental.m4a')], check=True)
    ps = [n[2] for n in notes]
    rng = f"{NAMES[min(ps) % 12]}{min(ps) // 12 - 1}–{NAMES[max(ps) % 12]}{max(ps) // 12 - 1}" if ps else '—'
    print(f"{title}: {len(notes)} notes, {phrases} phrases, range {rng}, ~{tempo:.0f} bpm -> {a.out}")


if __name__ == '__main__':
    main()
