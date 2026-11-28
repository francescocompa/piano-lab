#!/usr/bin/env python3
"""Mechanical checks on extract_melody.py output (PLAN T1.3).
Usage: .venv/bin/python tools/check_extraction.py ~/Downloads ~/Downloads/karaoke "<title>" ["<title>" ...]
<title> is the mp3 name without " (SPOTISAVER).mp3". Prints numbers only."""
import pathlib, subprocess, sys
import mido, numpy as np

SR, HOP = 8000, 80  # 10 ms frames
NAMES = ['Do', 'Do#', 'Re', 'Re#', 'Mi', 'Fa', 'Fa#', 'Sol', 'Sol#', 'La', 'La#', 'Si']
name = lambda p: f"{NAMES[p % 12]}{p // 12 - 1}"


def decode(p):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', str(p), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def best_lag(a, b, maxlag):
    """lag (samples) by which b is late relative to a"""
    n = min(len(a), len(b))
    a, b = a[:n] - a[:n].mean(), b[:n] - b[:n].mean()
    size = 1 << int(np.ceil(np.log2(2 * n)))
    c = np.fft.irfft(np.conj(np.fft.rfft(a, size)) * np.fft.rfft(b, size), size)
    lags = np.r_[0:maxlag + 1, -maxlag:0]
    return int(lags[np.argmax(c[lags])])


def rms(y):
    n = len(y) // HOP
    return np.sqrt((y[:n * HOP].reshape(n, HOP) ** 2).mean(1))


src_dir, out_dir = map(pathlib.Path, sys.argv[1:3])
for title in sys.argv[3:]:
    mix = decode(src_dir / f'{title} (SPOTISAVER).mp3')
    inst = decode(out_dir / f'{title} - instrumental.m4a')
    mid = mido.MidiFile(str(out_dir / f'{title} - vocal melody.mid'))
    t, on, notes, marks, sigs = 0.0, {}, [], [], []
    for m in mid:  # iterating a MidiFile applies the tempo map; times in seconds
        t += m.time
        if m.type == 'marker':
            marks.append(t)
        elif m.type == 'time_signature':
            sigs.append((round(t, 2), m.numerator))
        elif m.type == 'note_on' and m.velocity:
            on[m.note] = t
        elif m.type in ('note_off', 'note_on') and m.note in on:
            notes.append((on.pop(m.note), t, m.note))
    notes.sort()
    phrases = []
    for i, s in enumerate(marks):
        nxt = marks[i + 1] if i + 1 < len(marks) else 1e9
        ns = [n for n in notes if s - 0.005 <= n[0] < nxt - 0.005]
        if ns:
            phrases.append((s, max(n[1] for n in ns), len(ns)))
    n = min(len(mix), len(inst))
    inst_lag = best_lag(mix[:n], inst[:n], SR) / SR
    # residual (mix - instrumental, least-squares gain) approximates the vocal stem
    g = float(np.dot(mix[:n], inst[:n]) / np.dot(inst[:n], inst[:n]))
    env = rms(mix[:n] - g * inst[:n])
    act = np.zeros_like(env)
    for s, e, _ in notes:
        act[int(s * 100):int(e * 100)] = 1
    note_lag = best_lag(act, np.log(env + 1e-3), 200) / 100
    voiced = env > np.percentile(env, 95) * 0.1
    inside = float(voiced[act[:len(voiced)] > 0].mean())
    covered = float(act[voiced].mean())
    ps = np.array([p for *_, p in notes])
    lens = np.array([e - s for s, e, _ in phrases])
    q = [int(round(x)) for x in np.percentile(ps, [2, 50, 98])]
    print(f"== {title}")
    print(f"dur mix {len(mix)/SR:.2f}s inst {len(inst)/SR:.2f}s | inst lag {inst_lag*1000:+.0f} ms | note-vs-voice lag {note_lag*1000:+.0f} ms")
    print(f"notes in vocal energy {inside:.0%} | vocal energy with a note {covered:.0%} | first note {notes[0][0]:.2f}s last end {max(n[1] for n in notes):.2f}s")
    print(f"notes {len(notes)} phrases {len(phrases)} (markers {len(marks)}) | time sigs {sigs}")
    print(f"range {name(ps.min())}-{name(ps.max())} ({ps.max()-ps.min()} st) | 2-98% {name(q[0])}-{name(q[2])} ({q[2]-q[0]} st) | median {name(q[1])} | notes >7 st outside 2-98%: {int(((ps<q[0]-7)|(ps>q[2]+7)).sum())}")
    jumps = sum(1 for a, b in zip(notes, notes[1:]) if abs(a[2] - b[2]) >= 12 and b[0] - a[1] < 0.15)
    short = sum(1 for s, e, _ in notes if e - s < 0.15)
    print(f"octave+ jumps inside legato {jumps} | notes <150 ms {short} ({short/len(notes):.0%})")
    print(f"phrase len median {np.median(lens):.1f}s max {lens.max():.1f}s | >15s: {[(round(s,1), round(e-s,1)) for s,e,_ in phrases if e-s>15]} | 1-note phrases {sum(1 for p in phrases if p[2]==1)}")
