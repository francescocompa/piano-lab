# Piano Lab

Francesco's beginner music-practice tool: note finding, ear training with the mic, song practice from MIDI files, and karaoke-style singing checks. It's built around Outer Wilds tracks (Travelers, Main Theme, 14.3 Billion Years, Reprise) and, more recently, songs he sings along to.

- Live: https://francescocompa.github.io/piano-lab/ (GitHub Pages, `main` branch, repository root; redeploys about a minute after a push).
- There's also a copy published as a Claude artifact ("Piano Lab"). Its mic is blocked by the artifact sandbox, so GitHub Pages is the version he uses. Treat the artifact as secondary: **don't extend it**. Republish it only when Francesco asks.
- Repo: `~/Developer/piano-lab` (github.com/francescocompa/piano-lab). It moved out of `~/Documents/GitHub` on 2026-11-28 so Drive's computer backup doesn't sync `.git` (D-001).

▶️ **A fresh session MUST read `STATE.md` first.** Then `PLAN.md` for the current phase and `DECISIONS.md` (Binding + Live) before touching a live surface.

**Cold read:** `CLAUDE.md` `STATE.md` `PLAN.md` `DECISIONS.md`

Budget: under ~120k chars (~30k tokens), measured in chars with `~/.claude/skills/clean/cold-read.sh`. `/handoff` trims to it every close.

**Doc rules:** one owner per fact (STATE owns status, PLAN owns tasks and backlog, DECISIONS owns rules and their reasons, this file owns architecture and conventions; everywhere else cites). Anything that moves goes to `ARCHIVE.md` and leaves a one-line stub.

**Wall:** standalone personal tool (D-002). Nothing crosses in from Minstrel (also music + Spotify), Archetiles, D&D, SoloBio or WeLudo: no code, design language, copy patterns or memory. Outer Wilds and the songs are source material only.

**Autonomy (D-004):** Claude commits and pushes to `main` once the relevant tests pass. UI or UX changes go through `/ui-review` before their commit. New features, learning content and anything that changes how practice works are Francesco's call. Model defaults: Sonnet@medium for builds inside an agreed task, Opus@high for UX and plan calls, `sweep` for menial runs.

## The learner

- A complete beginner: no theory, no ear training, can't read music yet. Goals: read sheet music, play by ear, understand basic theory.
- About 15 minutes a day. No instrument yet: he plays on the Mac keyboard. A used 61-key MIDI keyboard is planned around month 3 (Web MIDI input already works).
- Uses **Italian fixed-do names everywhere (Do Re Mi Fa Sol La Si)**. Letter names only come in later, for chord symbols.
- Collaboration style: wants the reasoning, honest tradeoffs and pushback. For interview-style questions, use selectable options (AskUserQuestion), not open prose.

## Architecture

The whole app is `index.html`, with inline CSS and JS and no build step. The script is one `{ … }` block, in this order:

1. **Progress:** `P` in localStorage (`pl.progress`): daily seconds, find/sing/song counts, learned bars per song, free-sing take summaries. It also syncs to the artifact `db` capability when that exists (only inside the Claude artifact).
2. **Sound:** `voice()` with timbres in `SND` (piano / organ / pluck, saved in `pl.sound`). `tone()` plays a note for a fixed length; `hold()` sustains until `.stop()`.
3. **Keyboard:** `drawKb()`. Mac keys use **physical codes** in the two-row layout `WC`: Z–M with S D G H J for the lower octave, Q–P with 2 3 5 6 7 9 0 above it, `REACH=28` semitones.
   - **The bindings must never shift during a song.** He asked for this explicitly. `songRange()` picks one home `base` per song and hand (the octave window covering the most notes). `kp()` folds notes outside that window onto the same-named key inside it. Find the note and Sing it always use `base=48`, so Z is Do.
   - No arrow-key octave shifting: it was removed on purpose.
4. **Modes:** Find the note, Sing it (mic pitch with autocorrelation `detect()`), Song practice.
5. **MIDI parser:** `parseMidi()` handles the tempo map, time signature changes, bar starts (`song.bars`, `song.barOf`), phrase markers (`FF 06` into `song.marks`) and skips channel 10 (drums).
6. **Song practice:**
   - *Wait for me* accepts the note in any octave.
   - *Falling keys* has wait and tempo modes and wants the exact key (the folded key counts when the note is out of reach).
   - *Sing it* follows the top note of each step.
   - *Free sing* records a take, with live chart, per-note pitch and timing analysis (`fsAnalyze`), take playback, beat (groove or clicks), backing and count-in.
   - *Listen* plays the selection.
7. **Auto melody:** `buildMelody()` adds a virtual track (`virtual:true`). Over a 4-bar window it picks the track whose top line has the most distinct pitches, with hysteresis so it doesn't flip back and forth. It's the default selection. Listen and backing skip notes it duplicates.
8. **Karaoke:**
   - Backing audio is stored per song in IndexedDB (`pianolab`/`audio`). It plays via `<audio id=bkAudio>` with `playbackRate` = speed and `preservesPitch`, and `bkSync()` corrects drift.
   - Lyrics are pasted by the user and saved in localStorage `pl.lyr`. Each line maps to a phrase marker; lines with `[mm:ss]` times use those times.
9. **Hold-to-sustain:** keys and the "Hear it again" / "Hear this note" buttons keep sounding while held.

Style: Instrument Sans; felt red `--felt` marks targets, cobalt `--cob` marks correct; light and dark themes. Copy is in English, sentence case.

## Copyright rules (important)

- **Never commit** audio, MIDI arrangements, sheet-music PDFs or lyrics. `.gitignore` covers them; the synthetic files in `tests/fixtures/` are the only exception, and they're original.
- Don't write out note-by-note melodies of copyrighted songs, and don't type, transcribe or fetch lyrics. The user pastes lyrics into the tool, and the tool matches them to phrase markers. Arrangements and audio load locally in the browser.
- The MP3s in `~/Downloads` with "(SPOTISAVER)" in the name are rips from Spotify streams. Francesco knows; they're for his private practice only.

## Karaoke extraction: `tools/extract_melody.py`

Takes an audio file and outputs `<title> - vocal melody.mid` (beat-aligned bars, a phrase marker per sung phrase; MIDI time 0 equals audio time 0) and `<title> - instrumental.m4a`.

```
pip install "audio-separator[cpu]" audioread librosa mido numpy   # plus ffmpeg
python3 tools/extract_melody.py "~/Downloads/Song (SPOTISAVER).mp3" --out ~/Downloads/karaoke
```

It separates vocals, tracks pitch with pYIN, splits the result into notes, and builds a beat grid with librosa. `--model` picks the separation (downloaded from GitHub on first use; the backing is restored to the mix's level and encoded as 256k AAC): `fast` (default, used by the helper: UVR `Kim_Vocal_2.onnx`, about 3–4 min a song on the M1), `blend` (Kim_Vocal_2 + `UVR-MDX-NET-Inst_HQ_4` averaged, about 6–7 min, slightly better), `best` (BS-Roformer 1297, about 35 min a song, batch runs only).

Tunable parameters: pYIN probability `0.05` (voiced frames louder than `0.2×p95` count below it too, unless over 9 semitones from the sure frames within 1 s), RMS floor `1.0×p10`, `max_gap 0.15s`, `change_frames 5`. Phrases (`split_phrases`): a rest over `0.5s` starts one; a phrase under `2s` or of one note joins its nearer neighbour across at most `1.5s`; one over `15s` is cut at its longest rest. Known weakness: the first detected beat is assumed to be a downbeat.

Re-check after a run (numbers only): `.venv/bin/python tools/check_extraction.py ~/Downloads ~/Downloads/karaoke "<title>" …`, where `<title>` is the mp3 name without ` (SPOTISAVER).mp3`.

Status and the song queue: `STATE.md`. The work: `PLAN.md` Phase 1.

## Tests

Browser tests use Playwright against a local server:

```
python3 -m http.server 8765            # from the repo root
pip install playwright && playwright install chromium
PIANOLAB_MIDI_DIR=~/Downloads python3 tests/test_run.py
```

Environment variables: `PIANOLAB_URL` (default `http://localhost:8765/index.html`), `PIANOLAB_MIDI_DIR` (where the Outer Wilds MIDIs are; default `~/Downloads`), `PIANOLAB_CHROME` (optional Chrome path). Screenshots go to `shots/` (gitignored).

| Test | Covers |
|---|---|
| test_run | Wait for me end to end, listen, phone width |
| test_sing | song Sing it with simulated pitches |
| test_free | Free sing live run + `fsAnalyze` on a synthetic take with known errors |
| test_cas | Falling keys, both modes |
| test_hold / test_holdbtn | hold-to-sustain on keys and replay buttons |
| test_labels | every key labelled, two-row mapping |
| test_mel / test_mel2 | auto melody sections, fixed bindings during play, sound switch |
| test_kara | backing audio sync, lyric lines per phrase, persistence after reload (synthetic fixtures only) |
| test_helper | lyrics step (fake LRCLIB, Whisper stub) and the localhost helper server; no browser, no network. Run with `.venv/bin/python tests/test_helper.py` |

Run the relevant tests before pushing. Check the page script with `node --check` on the extracted `<script>` if it fails to load (that has happened).

## Known limitations and ideas

Moved to `PLAN.md` → Backlog (limitations) and Non-goals (Spotify sync) on 2026-11-28.

## Commits

Commit to `main`; Pages deploys from it. Keep commits small and descriptive. What may ship without asking: D-004.
