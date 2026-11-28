# Piano Lab — decisions

Tags: **DECIDED (date)** / **OPEN** / **SUPERSEDED → id**. Strike in place, never delete. Entry format: id · date · mechanism · raw note · rejected options · supersedes · enforced by.

## Binding

Rules that bind any change to a live surface. The B-entries were carried over from the pre-seed handoff in `CLAUDE.md` (built and pushed 2026-11-28).

**B-1 · DECIDED (2026-11-28) · Italian fixed-do names everywhere.**
Mechanism: carried from handoff. Do Re Mi Fa Sol La Si in every label and message; letter names come in later, only for chord symbols. Enforced by: `test_labels`.

**B-2 · DECIDED (2026-11-28) · Key bindings never shift during a song.**
Mechanism: carried from handoff; Francesco asked for it explicitly. `songRange()` picks one home `base` per song and hand; `kp()` folds out-of-range notes onto the same-named key. Find the note and Sing it use `base=48` (Z = Do). Rejected: arrow-key octave shifting (removed on purpose), auto-shifting during play. Enforced by: `test_mel` / `test_mel2`.

**B-3 · DECIDED (2026-11-28) · No copyrighted material in the repo or in Claude's output.**
Mechanism: carried from handoff. No audio, MIDI arrangements, score PDFs or lyrics committed; no note-by-note melodies of copyrighted songs; ~~never type, transcribe or fetch lyrics. The user pastes lyrics~~ (narrowed by D-005, 2026-11-28: Claude never reads, types or commits lyrics; the tool may fetch or transcribe them at runtime on the Mac). Arrangements and audio load locally. Only `tests/fixtures/` (synthetic, original) is allowed. Enforced by: `.gitignore`.

**B-4 · DECIDED (2026-11-28) · One static `index.html`, no build step, GitHub Pages primary.**
Mechanism: carried from handoff. Inline CSS and JS; the artifact copy is secondary (its mic is sandbox-blocked) and is not extended. Rejected: a build pipeline (no need yet). Enforced by: none (convention).

**D-004 · DECIDED (2026-11-28) · What Claude may ship alone.**
Mechanism: seed interview. Raw: "Commit + push once tests pass." Logic and fixes are committed and pushed to `main` once the relevant Playwright tests pass. UI or UX changes go through `/ui-review` before their commit. New features, learning content and changes to how practice works are Francesco's call. Rejected: commit locally and he pushes (slower, live site lags); ask before every commit (too slow). Enforced by: convention, `CLAUDE.md` → Autonomy.

**D-002 · DECIDED (2026-11-28) · Standalone personal tool.**
Mechanism: seed interview. Its own project with its own wall. Nothing shared with Minstrel (also music + Spotify), nor any other project. Rejected: a sub-context of Minstrel (different goal, learning vs. listening; different stack). Enforced by: `CLAUDE.md` → Wall.

## Live

Decisions for the phase being built.

**D-001 · DECIDED (2026-11-28) · Repo lives at `~/Developer/piano-lab`.**
Mechanism: seed interview. Moved from `~/Documents/GitHub`, which Drive's computer backup syncs (the reason code moved to `~/Developer` on 2026-11-01). Rejected: keep it in `~/Documents/GitHub` (Drive would sync `.git`). Enforced by: the move (done 2026-11-28).

**D-003 · DECIDED (2026-11-28) · Phase 1 = finish karaoke extraction.**
Mechanism: seed interview. Run `tools/extract_melody.py` on the four queued songs, check by ear, tune. Rejected for now: learning path first; polish first. Both stay Phase 2 candidates. Enforced by: `PLAN.md` Phase 1.

**D-005 · DECIDED (2026-11-28) · Lyrics: fetch from LRCLIB, Whisper fallback.**
Mechanism: AskUserQuestion. Raw: "Can we source the lyrics and karaoke matching from somewhere instead?" → "Fetch, Whisper fallback." The pipeline looks the song up in LRCLIB (timed lines; artist, title, duration; CORS open, checked 2026-11-28). On a miss, it transcribes the separated vocal stem locally with Whisper (word timestamps → timed lines). Lyrics stay in `~/Downloads/karaoke` and the browser. Claude never reads them into context, types them or commits them; checks are counts and timestamps only. LRCLIB is crowdsourced and unlicensed: a known grey area, accepted for private practice. Rejected: fetch only (misses stay manual); Whisper only (mishears sung words); Musixmatch (licensed, but its free tier returns only 30% of a lyric). Supersedes: part of B-3. Enforced by: `.gitignore` (`*.lrc`, `lyrics/`, `karaoke/`).

**D-006 · DECIDED (2026-11-28) · Import is a button in the page, backed by a local server.**
Mechanism: AskUserQuestion. Raw: "Can we automize this project if I import mp3…" → "Import button in the page." Drop an mp3 ~~in Free sing~~ (placement narrowed by D-008: beside "Load a MIDI file"); a localhost-only Python server on the Mac runs extraction + lyrics and the page loads melody, backing and lyrics. Without the server running, the page works as today. Rejected: one command (more manual), watched folder (an always-on background process). Enforced by: `PLAN.md` Phase 1b.

**D-007 · DECIDED (2026-11-28) · Phase 1b builds after extraction finishes.**
Mechanism: AskUserQuestion. Only the spec (T1b.1, docs only) runs before the extraction worker reports; the code waits, so there's one writer on `tools/` and the pipeline builds on the tuned script. Rejected: build the page side now, in parallel. Enforced by: the Phase 1b brief.

**D-008 · DECIDED (2026-11-28) · Import sits beside "Load a MIDI file".**
Mechanism: AskUserQuestion (T1b.1 spec). Raw: "Next to Load a MIDI (Recommended)". An "Import a song (mp3)" button next to "Load a MIDI file", and the same drop zone takes an mp3. When the import finishes, the song loads and Free sing opens with backing audio and lyrics on. Rejected: inside Free sing's karaoke panel (only reachable after a song is already loaded). Supersedes: the "in Free sing" part of D-006. Enforced by: `docs/import-spec.md` §6, `/ui-review` at T1b.4.

**D-009 · DECIDED (2026-11-28) · Helper off: the import controls are hidden.**
Mechanism: AskUserQuestion (T1b.1 spec). Raw: "Hidden until found (Recommended)". The page looks exactly like today until the helper answers. Chrome (142+) can't check for it without a one-time "apps on this device" prompt, so the page probes only when that permission is already granted, or when the launcher opens it with `?helper`. Rejected: always show Import and explain on click (an extra control on days with no import). Enforced by: `docs/import-spec.md` §4, `tests/test_import.py` (T1b.5).

**D-010 · DECIDED (2026-11-28) · The helper starts from a double-click file.**
Mechanism: AskUserQuestion (T1b.1 spec). Raw: "Double-click a file (Recommended)". `tools/Piano Lab helper.command` opens Terminal, starts the server on 127.0.0.1, opens the page; closing the window stops it. Rejected: typing a command (more manual); always on at login (a background process, close to the watched folder turned down in D-006). Enforced by: `docs/import-spec.md` §7.

**D-011 · DECIDED (2026-11-28) · "Songs on this Mac" list with the helper on.**
Mechanism: AskUserQuestion (T1b.1 spec). Raw: "Yes, one-click list (Recommended)". With the helper on, the page lists the bundles already in `~/Downloads/karaoke` (the Phase 1 songs included); one click loads melody, backing and lyrics. Importing an already-extracted song reuses its melody and backing and only adds lyrics. Rejected: pick the mp3 only (reuse would still happen, but each song needs its mp3 picked again). Enforced by: `docs/import-spec.md` §2 (reuse) and §6.

**D-012 · DECIDED (2026-11-28) · Claude restructures the UI and builds learning support on its own, grounded in research.**
Mechanism: AskUserQuestion, answered with his own option. Raw: "work on the UI to restructure the current tool around the new features and including more support options for learning" → "Build it on your own, use agents to research and ground your decision in key inspiration and data." Scope: all four supports (guided daily session, reading notation, ear training drills, theory in context) plus a structure that holds the karaoke and import features. Claude makes the design and learning-content calls, each backed by the research, and records them in the Phase 1c spec. Francesco's gate is `/ui-review` before the commit. This widens D-004 for Phase 1c only. Order: the restructure builds now. Phase 1b's backend (T1b.2–T1b.3) builds in parallel, and its UI (T1b.4–T1b.5) goes into the new layout afterward. Rejected: a jam with a board he marks (he asked for autonomy); import UI first (redone later). Supersedes: the "learning path" Phase 2 candidate. Enforced by: `PLAN.md` Phase 1c.

**D-030 · DECIDED (2026-11-28) · Three places, one flat nav row, Today is the landing view.**
Mechanism: Claude's call under D-012 (T1c.2), from `docs/research-ui.md` §1. Today (the plan) · Drills: Find the note, Read the staff, Ear, Sing it · Songs. One grouped row so any mode is one click away; the keyboard stays at the bottom of every view. Rejected: a two-level nav (Drills hides its modes a click deeper and hides `#t-find`/`#t-sing` from the tests); a path-only app with no free choice (he'd lose the library). Enforced by: `docs/ui-spec.md` §1, `/ui-review`.

**D-031 · DECIDED (2026-11-28) · The daily session: five parts in 15 minutes.**
Mechanism: Claude's call under D-012, research §1 and §3. Read 3 · Ear 3 · Voice 2 · Song 6 · Recap 1. Opens with easy retrieval, interleaves skills, ends with a one-question theory check and the one or two spots to work on. Soft clock (active time only), any part skippable, the Song part offers Play or Sing, progress resumes per day. Rejected: equal time on each tab (today's line; no retrieval or ordering); a fixed path he can't skip (choice supports motivation). Enforced by: spec §2.1, `test_today.py`.

**D-032 · DECIDED (2026-11-28) · A week of dots replaces the daily streak.**
Mechanism: Claude's call under D-012, research §1 (Simply Piano's weekly streak, Yousician guilt) and §3 (Silverman 2023, Lally 2010). Seven dots, a day counts at 5 minutes, target 5 days a week, a quiet "weeks on target" count; no repair, no guilt copy. Rejected: keep "days in a row" (one missed day resets it). Enforced by: spec §2.2.

**D-033 · DECIDED (2026-11-28) · Today shows four goal bars.**
Mechanism: Claude's call under D-012. Read sheet music (reading level), play by ear (ear level), understand theory (cards learned), songs (bars learned), each with its next step. These are his own goals from the seed. Rejected: one combined score (hides what to work on). Enforced by: spec §2.3.

**D-034 · DECIDED (2026-11-28) · Levels step up at 90% of the last 20, new notes first.**
Mechanism: Claude's call under D-012, research §2 (90% gates) and §3 (blocked start, then interleave). First 3 prompts of a level are its new notes, then all notes so far, new ones half the time. Step back offered under 60% of the last 10, never forced; he can pick any reached level. Rejected: 50 answers per gate (too slow at 15 min a day); fixed sets (today's Notes select, no progression). Enforced by: spec §3, `test_read.py`, `test_ear.py`.

**D-035 · DECIDED (2026-11-28) · Reading: landmark levels, and a staff strip beside falling keys, drawn in inline SVG.**
Mechanism: Claude's call under D-012, research §1, §2 and §4. Eight levels from middle Do → treble Sol → bass Fa → grand staff → sharps → flats, all inside the 28 fixed keys (B-2). Exact key counts. In Songs, a grand-staff strip follows the cursor, spelled from the detected key. Hand-drawn SVG, no rhythm engraving. Rejected: VexFlow / abcjs / OSMD / Verovio (0.48–7.4 MB for features he doesn't need yet; abcjs stays the fallback if rhythm is wanted); mnemonics-first reading; timed drills at the start. Enforced by: spec §4.1, B-4.

**D-036 · DECIDED (2026-11-28) · Ear: higher or lower → play it back → find the degree.**
Mechanism: Claude's call under D-012, research §2 (EarMaster order, functional ear training). Eight levels; degrees after hearing Do Mi Sol Do. ↑/↓ answer higher or lower and never shift the keyboard. Rejected: interval names now (later phase); reference-song tricks (narrow, and would need copyrighted melodies, B-3). Enforced by: spec §4.2, `test_ear.py`.

**D-037 · DECIDED (2026-11-28) · Theory as short cards at a pause, plus key and chords in Songs.**
Mechanism: Claude's call under D-012, research §4 (Mayer segmenting and signalling, expertise reversal, Hooktheory). Twelve original cards on a smallest path, each one to three sentences, shown on a trigger but never during a run, gone once "Got it", then asked back in the Recap. Songs shows "probably" key, time signature and the bar's chord in Italian names with Roman numerals (Krumhansl–Schmuckler with Temperley profiles; triad templates per bar). Rejected: a separate theory course tab (out of context); letter chord symbols now (B-1). Enforced by: spec §4.4, `test_theory.py`.

**D-038 · DECIDED (2026-11-28) · Songs: practice order and "Fix it now".**
Mechanism: Claude's call under D-012, research §1 (Skoove) and §3 (Duke et al. 2009). Buttons in order Listen → Wait for me → Falling keys → Sing it → Free sing, the finished step ticked per bar range; after a run with slips, one button loops the worst bar 10% slower. Rejected: today's unordered buttons. Enforced by: spec §5.1.

**D-039 · DECIDED (2026-11-28) · Feedback: adjustable pitch tolerance, two worst spots.**
Mechanism: Claude's call under D-012, research §2 (Pfordresher; ±50 cents) and §3 (summary feedback). Pitch check Relaxed ±50 (default) / Normal ±35 / Strict ±20, shared by Sing it and song Sing it, needle zone drawn to match. Free sing's "Work on these" shows two notes, not three. Rejected: fixed 35/40 cents (not adjustable, a Yousician complaint). Enforced by: spec §4.3 and §5.2.

**D-040 · DECIDED (2026-11-28) · Import slot reserved in the Songs library box.**
Mechanism: Claude's call under D-012, within D-008–D-011. `#importSlot` (hidden) right after the Load / drop row, holding `#importProgress` and `#macSongs`; T1b.4 fills it. Rejected: a separate Import place in the nav (D-008 put it beside Load a MIDI file). Enforced by: spec §6, `test_songs2.py`.

**D-013 · DECIDED (2026-11-28) · Karaoke scores singing live.**
Mechanism: AskUserQuestion after his first playtest. Raw: "the sing along karaoke should check to match the sung notes" → "Yes, live scoring." While the song plays, each melody note is colored as he sings it (on pitch, sharp, flat, missed); the end-of-take per-note report stays. Rejected: the end-of-take report alone. Same playtest: the backing sounds bad and pasted lyrics drift (→ T1.5); the karaoke flow is obscure (MIDI first, then mp3) and uploaded mp3s glitch in the page (→ T1c.4 review). Enforced by: `PLAN.md` T1d.1.

**OPEN · Phase 2 choice.** Unblocks when Phases 1, 1b and 1c exit. Candidates in `PLAN.md`.
