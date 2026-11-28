# Piano Lab — state

<!-- One edit-in-place block. History goes to PLAN's change log or ARCHIVE.md. -->

**Updated:** 2026-11-28 · seed

## TL;DR

- **State:** the app is live on GitHub Pages with all modes and karaoke (backing audio + pasted lyrics). Seed docs created. Extraction tested only on a 20 s clip.
- **Next action:** T1.1, set up the extraction venv, then T1.2 on the four songs.
- **Blocked on Francesco:** nothing until T1.4 (listening check per song).

## Assets

| What | Where |
|---|---|
| Repo | `~/Developer/piano-lab` · github.com/francescocompa/piano-lab |
| Live site | https://francescocompa.github.io/piano-lab/ |
| Artifact copy | "Piano Lab" Claude artifact (secondary, don't extend) |
| Outer Wilds MIDIs | `~/Downloads`: Travelers, Main Theme, 14.3 Billion Years, Reprise (+ Travelers PDF) |
| Extraction output | `~/Downloads/karaoke` (not created yet) |

## Karaoke song queue (Phase 1)

| Song (in `~/Downloads`, SPOTISAVER mp3) | Extracted | Checked | Verdict |
|---|---|---|---|
| Animal Sun – can you hear the thunder | — | — | — |
| Barns Courtney – Dopamine | — | — | — |
| David Kushner – Daylight (Cinematic) | — | — | — |
| Keith David, Blake Roman, Andrew Underberg – Loser, Baby | — | — | — |

⚑ Francesco, 2026-11-28: `~/Downloads` also has Avi Kaplan – Change On The Rise, Billie Eilish – What Was I Made For (mp3) and a piano MIDI of Une vie à t'aimer (Expedition 33). Not in the queue. Add them?

## Hard-won gotchas

- The extraction dependencies (`librosa`, `mido`, `audio-separator`) are not installed in the system `python3` (checked 2026-11-28); `ffmpeg` is at `/opt/homebrew/bin/ffmpeg`.
- The page script has failed to load before: run `node --check` on the extracted `<script>` when that happens.
