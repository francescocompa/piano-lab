# Piano Lab — plan

Changes to this plan go through the change log at the bottom. No silent drift.

## Ground rules

- Status lives in `STATE.md`, rules in `DECISIONS.md`. This file owns tasks, backlog and non-goals.
- Every task has an ID, model@effort, a size and a `Done when`.
- Symbols: 🔶 decide (blocking AskUserQuestion) · 🔍 review · 🎲 real-world gate · ⚑ open flag (owner + date) · ⚠ danger.
- Copyright rules in `CLAUDE.md` bind every task: no audio, MIDI, scores or lyrics in the repo.

## Phase 0 — Seed (done 2026-11-28)

Goal: repo in `~/Developer`, seed docs in place, project in the global table.
Exit: four seed docs committed. Done.

## Phase 1 — Karaoke extraction on real songs

Goal: the six queued songs (list in `STATE.md`) each give a vocal-melody MIDI and an instrumental that line up in Free sing.

| ID | Task | Model@effort | Size | Done when |
|---|---|---|---|---|
| T1.1 | Set up the extraction environment: a venv in the repo (gitignored), `pip install` per `CLAUDE.md`, first run downloads `Kim_Vocal_2.onnx` | Sonnet@medium | S | `python3 tools/extract_melody.py --help` runs from the venv and the 20 s clip test still gives 38 notes / 7 phrases |
| T1.2 | Run the script on the queued songs (six, see `STATE.md`) into `~/Downloads/karaoke` | Sonnet@medium | S (long run, background) | Each song has a `.mid` and an `.m4a`; note count, phrase count and run time logged in `STATE.md` |
| T1.3 | Mechanical check per song: MIDI time 0 = audio time 0, phrase count plausible, note range inside a singable span, no phrase longer than ~15 s | Sonnet@medium | S | A per-song table in `STATE.md`, outliers flagged |
| T1.4 🎲 | Francesco listens to each in Free sing with *Listen* + backing | — (Francesco) | 4 × 5 min | A verdict per song: good / off where / unusable |
| T1.5 | Tune the parameters for the songs that failed T1.4, re-run, re-check | Sonnet@high | M | Every song passes T1.4, or the failure is logged with its cause |
| T1.6 🔶 | If the downbeat assumption breaks bar numbers on a song: pick a fix (manual offset in Free sing / beat-phase guess in the script / leave it) | Opus@high | — | Decision logged |

Exit: the six queued songs usable in Free sing, or the ones that can't be are logged with the reason. Successor: Phase 1b's build (T1b.2 on), released by the overseer when the extraction worker reports.

## Phase 1b — Import an mp3, get melody, backing and lyrics (D-005, D-006, D-007)

Goal: drop an mp3 in Free sing; with the local server running, the page loads melody, backing and timed lyrics without leaving it.

| ID | Task | Model@effort | Size | Done when |
|---|---|---|---|---|
| T1b.1 🔶 | Spec: song bundle format, server API and progress, how the page finds the server (Pages https → `http://localhost`), LRCLIB lookup (tags or filename, duration tolerance), Whisper fallback (which model, CPU time), what the page shows when the server is off | Opus@high | M | Spec file in the repo, Francesco's calls asked and logged; no code |
| T1b.2 | Lyrics step in the pipeline: LRCLIB, then Whisper on the vocal stem → `.lrc` aligned to phrase markers | Sonnet@medium | M | A `.lrc` for a real song; verified by line count and timestamps only, never by reading the text |
| T1b.3 | Local server `tools/server.py`: localhost only, runs the pipeline, reports progress, serves the bundle | Sonnet@medium | M | Import → bundle end to end from `curl` |
| T1b.4 🔍 | Import button and progress in Free sing; auto-load the bundle | Opus@high | M | `/ui-review` approved |
| T1b.5 | Playwright test with synthetic fixtures and a stub server (no real lyrics) | Sonnet@medium | S | Test passes; existing tests still pass |

Order (D-012): T1b.2–T1b.3 build now, in parallel with Phase 1c. T1b.4–T1b.5 wait until Phase 1c lands and go into the new layout.

Exit: one of the queued songs imported from the page end to end. Then 🔶 pick Phase 2.

## Phase 1c — UI restructure and learning support (D-012)

Goal: one structure that holds every mode, karaoke and the coming import, plus four learning supports: a guided daily session, reading notation, ear training drills and theory in context. Every design and learning call is grounded in research on learning apps and music pedagogy.

| ID | Task | Model@effort | Size | Done when |
|---|---|---|---|---|
| T1c.1 | Research with `scout` agents: beginner piano and singing apps, ear-training and notation-reading tools, the evidence on practice (spacing, interleaving, retrieval, deliberate practice) | Opus@high (agents on Sonnet) | M | `docs/research-ui.md`: findings with source URLs, and what each means for Piano Lab |
| T1c.2 | Spec: information architecture, navigation, the four supports, what changes in each mode, where import slots in (respecting D-008–D-011) | Opus@high | M | `docs/ui-spec.md`, each call cited to T1c.1 and logged as a decision |
| T1c.3 | Build the restructure and the supports in `index.html` | Opus@high | L | Existing tests pass, new tests for the supports, phone width works |
| T1c.4 🔍 | `/ui-review` with Francesco | Opus@high | M | All items approved, then commit and push |

Exit: the new structure is live. Then T1b.4–T1b.5 are released.

## Phase 1d — Live scoring in karaoke (D-013)

| ID | Task | Model@effort | Size | Done when |
|---|---|---|---|---|
| T1d.1 | Live note coloring during a Free sing take (on pitch / sharp / flat / missed), reusing `detect()` and `fsAnalyze` thresholds, with latency kept in mind | Opus@high | M | Playwright test with a synthetic take; `/ui-review` approved |

Order: after T1b.4–T1b.5 (one writer on `index.html`).

## Phase 2 — not chosen yet 🔶

Candidates (Francesco picks after Phases 1, 1b and 1c):
- ~~**Learning path**~~ (moved into Phase 1c by D-012).
- **Polish:** the backlog below.
- **MIDI keyboard prep** for the 61-key keyboard around month 3 (Web MIDI already works).

## Backlog (known limitations)

- Bar numbers count repeats played out, so they drift from printed scores after a repeat sign.
- Auto melody is a heuristic; intros that are all accompaniment show the accompaniment.
- Timing analysis doesn't calibrate per-device audio latency yet.
- Progress isn't shared between the GitHub Pages copy and the artifact copy. A "Copy my progress" button was suggested.
- The Reprise MIDI is a full band score in Si major (five sharps): poor learning material.

## Gates

- Every push: the relevant Playwright tests pass (`CLAUDE.md` → Tests).
- Every UI or UX change: `/ui-review` before its commit.
- Phase exit: fresh-eyes review on Opus before moving on.

## Risk register

| Risk | Level | Mitigation | Kill criterion |
|---|---|---|---|
| Vocal separation leaves backing vocals or reverb in the melody | Medium | Tune RMS floor and pYIN probability; mark bad phrases | A song still unusable after two tuning rounds: drop it from the queue |
| Beat grid off by a beat on songs with a pickup | Medium | T1.6 | — |
| Copyrighted material committed by accident | High ⚠ | `.gitignore` covers audio, MIDI, PDF, lyrics; check `git status` before every commit | Any leak: remove from history at once |
| Single 75k-char `index.html` gets hard to edit safely | Low | `node --check` on the extracted script; tests before push | Splitting needs a decision first |

## Non-goals (don't resurrect these quietly)

- **Spotify sync.** Francesco has Premium and the Web Playback SDK could play tracks in time, but Spotify exposes no audio or lyrics to apps, so the reference melody still has to come from extraction or a MIDI. Not worth the auth work for no melody data.
- **Arrow-key octave shifting.** Removed on purpose; bindings stay fixed per song (DECISIONS B-2).
- **Claude reading, typing or committing lyrics, or writing out copyrighted melodies.** Copyright rule (B-3, D-005). The tool may fetch or transcribe lyrics at runtime on the Mac.
- **Extending the artifact copy.** GitHub Pages is the real one.

## Change log

| Date | Change |
|---|---|
| 2026-11-28 | Plan created at seed. Phase 1 = karaoke extraction (D-003). Limitations moved here from `CLAUDE.md`. |
| 2026-11-28 | Queue grows to six songs (+ Avi Kaplan, Billie Eilish; Une vie à t'aimer is MIDI only). Phase 1b added: in-page mp3 import with LRCLIB lyrics + Whisper fallback (D-005–D-007). |
| 2026-11-28 | Phase 1c added: UI restructure and four learning supports, built by Claude from research (D-012). Phase 1b UI waits for it. |
| 2026-11-28 | T1b.1 done: `docs/import-spec.md`. Import sits beside "Load a MIDI file", hidden while the helper is off, started from a double-click file, with a "Songs on this Mac" list (D-008–D-011). T1b.2 gains `--keep-vocals` in `extract_melody.py`. |
| 2026-11-28 | T1c.1–T1c.2 done: `docs/research-ui.md` (four scouts) and `docs/ui-spec.md`, D-030–D-040. The worker stopped at the spec for session size; T1c.3–T1c.4 go to a fresh session that builds from the spec. |
| 2026-11-28 | First playtest: T1.5 released to pl-extract (phrases, backing quality); karaoke flow and in-page audio glitches added to the T1c.4 review; Phase 1d live scoring added (D-013). |
