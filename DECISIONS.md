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
Mechanism: AskUserQuestion. Raw: "Can we automize this project if I import mp3…" → "Import button in the page." Drop an mp3 in Free sing; a localhost-only Python server on the Mac runs extraction + lyrics and the page loads melody, backing and lyrics. Without the server running, the page works as today. Rejected: one command (more manual), watched folder (an always-on background process). Enforced by: `PLAN.md` Phase 1b.

**D-007 · DECIDED (2026-11-28) · Phase 1b builds after extraction finishes.**
Mechanism: AskUserQuestion. Only the spec (T1b.1, docs only) runs before the extraction worker reports; the code waits, so there's one writer on `tools/` and the pipeline builds on the tuned script. Rejected: build the page side now, in parallel. Enforced by: the Phase 1b brief.

**OPEN · Phase 2 choice.** Unblocks when Phase 1 exits. Candidates in `PLAN.md`.
