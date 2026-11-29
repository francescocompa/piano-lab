# Piano Lab — state

<!-- One edit-in-place block. History goes to PLAN's change log or ARCHIVE.md. -->

**Updated:** 2026-11-28 · overseer, after Phase 1b backend (eb495fa)

## TL;DR

- **State:** the app is live on GitHub Pages with all modes and karaoke (backing audio + pasted lyrics). Phase 1: six mp3s extracted into `~/Downloads/karaoke` and mechanically checked (T1.1–T1.3; re-check with `tools/check_extraction.py`); none listened to yet. Phase 1b: spec done (T1b.1, `docs/import-spec.md`, D-008–D-011); T1b.2–T1b.3 done (eb495fa): `tools/lyrics.py` (LRCLIB → mlx-whisper turbo), `tools/server.py` on 127.0.0.1:47811, started by `tools/Piano Lab helper.command`; tested on real songs in a scratch copy (LRCLIB hit: What Was I Made For, 35 timed lines; Whisper: Loser, Baby, 67 lines; separation 156 s + Whisper 26 s on the M1, plus a one-off 11 min model download). T1b.4–T1b.5 wait for Phase 1c; hand-over: `phase1b-helper-handover.md` in the same notes folder as below. Phase 1c: research and spec done (T1c.1–T1c.2, `docs/research-ui.md`, `docs/ui-spec.md`, D-030–D-040); import slot is `#importSlot` in the Songs library box (D-040); nothing built in `index.html` yet.
- **Next action:** T1c.3 build in a fresh session (the spec session hit the size limit). Builder hand-over note: `~/Library/Application Support/Claude/side-session-notes/local_ea79d66b-d943-4018-a1d3-956cb14cf79a/phase1c-handover.md`.
- **Spawned:** `pl-extract` paused until T1.5 · `pl-import` done with T1b.2–T1b.3; Francesco chose to keep it for T1b.4–T1b.5: overseer sends it "release" when Phase 1c lands · Phase 1c builder (T1c.3–T1c.4) → on approval, overseer releases T1b.4–T1b.5 to `pl-import`.
- **Playtest 1 (live site):** T1.5 done (6474629): phrases merged/split (all six: median 2.5–4.9 s, max ≤ 14.8 s, ≤ 7 one-note phrases), backing at original level, 256k; the six use the `blend` preset, import default stays `fast` (Kim), `best` (BS-Roformer, ~35 min/song) is opt-in and not run. v1 outputs in `~/Downloads/karaoke/_v1/`. Follow-up 7d9fc6d: Dopamine notes 281→430, voice covered 54→73%, gaps > 1.5 s 16→8; all six re-run; octave jumps up a little (3–16 per song). ⚑ Francesco: listen to Change On The Rise 0–10 s. The stem has voice-level energy there (likely wordless singing), so the intro notes were kept. ⚑ `tests/test_helper.py` times out when mlx_whisper imports cold (9 s > 5 s timeout): raise the timeout. Daylight is still the weakest (voice covered 33%). Phrase counts are not yet checked against sung lines. Page sync measured fine (3–5 ms). Karaoke flow, audio glitch fix and Find the note levels are in the uncommitted Phase 1c build; review round 2 not yet run (hand-over `phase1c-review-r3-handover.md`).
- **Blocked on Francesco:** T1.4 (listen to each song in Free sing); T1c.4 `/ui-review` when the build is ready.

## Assets

| What | Where |
|---|---|
| Repo | `~/Developer/piano-lab` · github.com/francescocompa/piano-lab |
| Live site | https://francescocompa.github.io/piano-lab/ |
| Artifact copy | "Piano Lab" Claude artifact (secondary, don't extend) |
| Outer Wilds MIDIs | `~/Downloads`: Travelers, Main Theme, 14.3 Billion Years, Reprise (+ Travelers PDF) |
| Extraction output | `~/Downloads/karaoke`: `<title> - vocal melody.mid` + `<title> - instrumental.m4a` per song |
| Extraction environment | `.venv/` in the repo (gitignored); run as `.venv/bin/python tools/extract_melody.py …` |

## Karaoke song queue (Phase 1)

Run on the M1 Mac, 2026-11-28, script unchanged, default parameters. All six runs exited cleanly. "Core range" drops the lowest and highest 2% of notes.

| Song (in `~/Downloads`, SPOTISAVER mp3) | Notes / phrases | Run time | Full range · core range | Longest phrase | Checked (T1.3) | Verdict (T1.4) |
|---|---|---|---|---|---|---|
| Animal Sun – can you hear the thunder | 274 / 57 | 188 s | Re2–Si5 · Si2–Do#5 | 9.6 s | ⚑ range | — |
| Barns Courtney – Dopamine | 287 / 66 | 194 s | Do2–Si4 · Sol#2–Fa#4 | 12.3 s | ⚑ fragmented | — |
| David Kushner – Daylight (Cinematic) | 292 / 75 | 198 s | Re#2–Sol5 · Fa2–La#4 | 3.6 s | ⚑ range, fragmented, gaps (weakest) | — |
| Keith David, Blake Roman, Andrew Underberg – Loser, Baby | 353 / 35 | 128 s | Re2–Do#5 · La2–Sol#4 | 16.1 s | ⚑ one long phrase | — |
| Avi Kaplan – Change On The Rise | 487 / 58 | 202 s | Do2–La#4 · Sol2–Re#4 | 23.7 s | ⚑ two long phrases | — |
| Billie Eilish – What Was I Made For | 320 / 47 | 212 s | Mi3–Mi5 · La3–Re5 | 11.8 s | pass (⚑ pickup bar) | — |
| Une vie à t'aimer (Expedition 33) | — | — | — | — | MIDI only: ready for Song practice, no karaoke until an mp3 exists | — |

### T1.3 detail

| Song | Backing offset | Notes vs voice offset | Notes on voice · voice with a note | Notes < 150 ms | One-note phrases | First bar |
|---|---|---|---|---|---|---|
| Animal Sun | 0 ms | −10 ms | 97% · 54% | 21% | 18 | 4/4 |
| Dopamine | 0 ms | −40 ms | 99% · 49% | 34% | 24 | 1/4 pickup |
| Daylight | 0 ms | −50 ms | 82% · 32% | 47% | 23 | 7/4 pickup |
| Loser, Baby | 0 ms | −20 ms | 96% · 73% | 25% | 5 | 4/4 |
| Change On The Rise | 0 ms | −60 ms | 96% · 58% | 34% | 11 | 4/4 |
| What Was I Made For | 0 ms | 0 ms | 84% · 88% | 26% | 3 | 21/4 pickup |

- **Time alignment passes on all six.** Backing and source have the same length (within 20 ms) and no offset; note timing is within 60 ms of the voice. "Voice" here is the source minus the backing, thresholded on loudness, so the two percentages are rough indicators.
- ⚑ **Range:** Animal Sun spans 45 semitones (5 notes far outside the core, 9 octave-or-larger jumps between touching notes). Daylight's core alone spans 29. Likely octave errors or backing voices. Do2 in Dopamine and Change On The Rise sits at the pitch tracker's floor (65 Hz).
- ⚑ **Fragmented:** Dopamine and Daylight have a median phrase of 0.6–0.7 s and many very short notes; Animal Sun has 1.5 s. Phrase counts look too high for sung lines, which would break untimed pasted lyrics (one line per marker). Candidates for T1.5: `phrase_gap`, RMS floor, `change_frames`.
- ⚑ **Long phrases (> 15 s):** Loser, Baby at 51 s (16.1 s); Change On The Rise at 28 s (23.7 s) and 106 s (16.5 s).
- ⚑ **Bar numbers (T1.6):** pickup bars of 1, 7 and 21 beats; whether later downbeats are right needs T1.4.

## Hard-won gotchas

- The helper leaves `~/Downloads/karaoke` as is until the first import, then moves each flat `.mid` + `.m4a` pair into a `<title>/` folder.

- The extraction dependencies live in `.venv/` only, not the system `python3`; `ffmpeg` is at `/opt/homebrew/bin/ffmpeg`.
- Rebuild the venv with uv's Python: `uv venv --seed --python 3.12 --python-preference only-managed .venv`, then `uv pip install --python .venv/bin/python "audio-separator[cpu]" audioread librosa mido numpy`. Homebrew's `python3.12 -m venv` fails at `ensurepip` on this Mac.
- The 20 s clip behind T1.1's "38 notes / 7 phrases" has no recorded song or offset, so that figure was not reproduced. A different clip (Loser, Baby, from 40 s) ran cleanly: 53 notes / 4 phrases.
- The page script has failed to load before: run `node --check` on the extracted `<script>` when that happens.
