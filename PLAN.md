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

Goal: the four queued songs (list in `STATE.md`) each give a vocal-melody MIDI and an instrumental that line up in Free sing.

| ID | Task | Model@effort | Size | Done when |
|---|---|---|---|---|
| T1.1 | Set up the extraction environment: a venv in the repo (gitignored), `pip install` per `CLAUDE.md`, first run downloads `Kim_Vocal_2.onnx` | Sonnet@medium | S | `python3 tools/extract_melody.py --help` runs from the venv and the 20 s clip test still gives 38 notes / 7 phrases |
| T1.2 | Run the script on the four songs into `~/Downloads/karaoke` | Sonnet@medium | S (long run, background) | Each song has a `.mid` and an `.m4a`; note count, phrase count and run time logged in `STATE.md` |
| T1.3 | Mechanical check per song: MIDI time 0 = audio time 0, phrase count plausible, note range inside a singable span, no phrase longer than ~15 s | Sonnet@medium | S | A per-song table in `STATE.md`, outliers flagged |
| T1.4 🎲 | Francesco listens to each in Free sing with *Listen* + backing | — (Francesco) | 4 × 5 min | A verdict per song: good / off where / unusable |
| T1.5 | Tune the parameters for the songs that failed T1.4, re-run, re-check | Sonnet@high | M | Every song passes T1.4, or the failure is logged with its cause |
| T1.6 🔶 | If the downbeat assumption breaks bar numbers on a song: pick a fix (manual offset in Free sing / beat-phase guess in the script / leave it) | Opus@high | — | Decision logged |

Exit: four songs usable in Free sing, or the ones that can't be are logged with the reason. Then 🔶 pick Phase 2.

## Phase 2 — not chosen yet 🔶

Candidates (Francesco picks after Phase 1):
- **Learning path:** structure the 15 min/day toward reading notation, basic theory and playing by ear.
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
- **Fetching or typing lyrics, writing out copyrighted melodies.** Copyright rule; the user pastes lyrics.
- **Extending the artifact copy.** GitHub Pages is the real one.

## Change log

| Date | Change |
|---|---|
| 2026-11-28 | Plan created at seed. Phase 1 = karaoke extraction (D-003). Limitations moved here from `CLAUDE.md`. |
