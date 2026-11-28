# UI restructure and learning support: spec (T1c.2)

Phase 1c, D-012. Claude made these calls on its own, each grounded in `docs/research-ui.md` (cited as R§1–R§4). They are logged in `DECISIONS.md` as D-030 to D-040. Francesco's gate is `/ui-review` (T1c.4); every label, layout and default below is a review item, not a fixed rule.

Binding rules that apply throughout: Italian fixed-do names (B-1), bindings never shift during a song (B-2), no copyrighted material (B-3, D-005): every drill and example is original, and song-derived labels (key, chords) are computed at runtime from his own MIDI file, single static `index.html` (B-4), the project's own style (Instrument Sans, `--felt` target, `--cob` correct, light and dark, sentence-case English).

## 1. Information architecture (D-030)

Three places, one keyboard:

| Place | What it holds | Model (R§1) |
|---|---|---|
| **Today** (landing view) | The 15-minute plan for today, the week, progress toward his four goals, theory cards learned | Path: tells a beginner what to do next |
| **Drills**: Find the note · Read the staff · Ear · Sing it | Each drill on its own, at his level, any time | Library: free choice, one click |
| **Songs** | Song library (load MIDI, Recent, the import slot), then practice in order: Listen → Wait for me → Falling keys → Sing it → Free sing (with karaoke) | Playground's Songs tab; Skoove's learn-the-keys → play-in-time |

The keyboard band stays at the bottom of every view, as today. It is the instrument, not a mode.

**Navigation:** one row, grouped, everything one click away:

```
[Today]   Drills  [Find the note] [Read the staff] [Ear] [Sing it]   [Songs]
```

- One flat row (not two levels) so a returning user reaches any mode in one click, and so the existing tab IDs (`#t-find`, `#t-sing`, `#t-song`) stay visible from every view. New: `#t-today`, `#t-read`, `#t-ear`. The group label "Drills" is a small muted label, not a button.
- Phone width: the row scrolls sideways (no wrap into three lines); the active tab scrolls into view.
- `#t-song` is relabelled "Songs".
- Landing view: Today. Test change this forces: `test_hold.py` reads `#fPrompt` at load, so it gets one `click('#t-find')` after `goto`. No other existing test depends on the landing mode.

## 2. Today: the guided daily session (D-031, D-032, D-033)

### 2.1 The plan

Five parts, 15 minutes, built fresh each day from his levels. Order and reasons:

| # | Part | Minutes | Mode it runs | Why here |
|---|---|---|---|---|
| 1 | Read | 3 | Read the staff at his level | Opens with easy retrieval: recall, untimed, at a level he's mostly mastered (R§3 Rowland 2014; R§2 reading drilled apart from playing) |
| 2 | Ear | 3 | Ear at his level | Interleaves a different skill (R§3 Brunmair & Richter) |
| 3 | Voice | 2 | Sing it, relaxed tolerance | Warms the voice before the song; visual feedback is what helps adult pitch matching (R§2 Pfordresher & Demorest 2021) |
| 4 | Song | 6 | Songs: the current song and bars, in the next step of its order (§5.1) | The biggest block applies the skills to music he chose (R§1 Playground unit → song) |
| 5 | Recap | 1 | Today | One theory check (retrieval) and the one or two things to work on (R§3 summary feedback) |

- **Running a part** switches to its mode with the settings preset, and shows a session bar at the top of the stand: `Today · 2 of 5 · Ear · 1:42 left` with **Next part** and **End session**. The clock counts active time only (the existing `act()` rule).
- **Time is soft.** At zero the bar says "Time's up for this part" and Next part turns primary. Nothing is cut off mid-run.
- **Choice (R§3 Patall 2008):** on the plan he can skip any part, and the Song part offers "Play" (Wait for me / Falling keys) or "Sing" (Free sing). Without a song loaded, the Song part says "Pick a song in Songs" with a button, or he swaps it for Find the note.
- **Resume:** the plan and each part's status are kept per day (`P.session`), so closing the tab and coming back continues where he was. Start reads "Continue" then.
- **Done:** after the Recap the plan marks today done; he can keep practising anything.

### 2.2 The week, not a streak (D-032)

- Replace "days in a row" with **this week**: seven dots, Monday to Sunday, filled for days with at least 5 minutes, plus "3 of 5 days this week". Target: 5 days a week (15 min a day was his own goal; two days off are normal).
- No daily streak, no repair, no guilt copy (R§1 Yousician criticism; R§3 Silverman 2023; Simply Piano's weekly streak). A week that reached 5 days gets a quiet tick in a "weeks on target" count.
- Keep the minutes meter (`#mins`, `#minsBar`) as today's bar. `#streak` now shows days this week.

### 2.3 Goals (D-033)

Four bars, for the goals in `CLAUDE.md` → The learner plus songs:

| Goal | Measure |
|---|---|
| Read sheet music | Read the staff level (1–8) |
| Play by ear | Ear level (1–8) |
| Understand theory | Theory cards learned, of the total |
| Songs | Bars learned across his songs (existing `P.songs[*].cleared`) |

Each bar has one line under it: what the next step is ("Next: the bass Fa line").

## 3. Levels (D-034)

Shared rule for Read the staff and Ear:

- **Step up** when the last 20 answers are at least 90% right first try (R§2 school progressions: 90%; 20 rather than 50 because sessions are short). The drill says so in one line: "Level 4: the bass Fa line. New: Fa Sol La Si."
- **New items first:** the first 3 prompts of a new level are the new notes only (short blocked start, R§3), then the pool mixes all notes of the level and the ones below, with new notes drawn half the time (interleaving).
- **Step back** is offered, never forced, when the last 10 are under 60%.
- A level picker in the drill lets him choose any level he's reached (autonomy).
- History: `P.lv = {read, ear}`, `P.hist = {read:[…], ear:[…]}` (booleans, last 20).

## 4. The four supports

### 4.1 Read the staff (D-035)

**The drill** (`#m-read`, tab `#t-read`): a staff in the prompt area with one note; he presses its key. Untimed. Exact key counts (the register is the point of reading); the right name in another octave says "Right name, one octave too high" and doesn't count as first try. After a wrong answer the note's name appears under it and its key lights up (feedback after retrieval, never before).

| Level | Staff | Notes (MIDI) | Landmark taught |
|---|---|---|---|
| 1 | treble | Do4 Re4 Mi4 (60 62 64) | Middle Do, on its own ledger line |
| 2 | treble | Do4–Sol4 whites | Middle-Do position, five fingers |
| 3 | treble | Do4–Do5 whites | Sol4: the line the treble clef curls around |
| 4 | bass | Fa3–Do4 whites (53–60) | Fa3: the line between the bass clef's dots |
| 5 | bass | Do3–Do4 whites (48–60) | Do3 = Z on his keyboard |
| 6 | grand | Do3–Do5 whites | Both staves, middle Do between them |
| 7 | grand | Do3–Do5 with sharps | ♯ raises a note to the black key on its right |
| 8 | grand | Do3–Do5 with flats | ♭ lowers it; same key, two names |

All levels sit inside 48–76, the keys he reaches with `base=48` (Z = Do3, Q = middle Do). Bindings never shift (B-2).

**Staff next to falling keys** (`#gStaff`, in Songs): an SVG strip above the lane with the selected bars as noteheads on a grand staff, a cursor on the current step, target notes in `--felt`, played notes in `--cob`. It follows `si` (Wait for me, Sing it, Listen) and `cas.ci` (Falling keys). A **Show** select picks "Names and staff" (default), "Staff only" or "Names only". The lane chips are the names. R§1: falling notes alone don't teach reading.

**Drawing (B-4, R§4):** hand-written inline SVG, no library.
- Diatonic step `d = octave*7 + letter` with Do4 = 28. Grand staff: treble lines at d 30–38 (Mi4–Fa5), bass lines at d 18–26 (Sol2–La3); `y = top + (38 − d) * h`, `h` = half a line gap (6 px). Middle Do sits on one ledger line between the staves.
- Ledger lines: treble at even d ≤ 28 and ≥ 40; bass at even d ≥ 28 and ≤ 16.
- Grand staff split: MIDI ≥ 60 on the treble staff, below 60 on the bass.
- Clefs and accidentals are text glyphs (𝄞 𝄢 ♯ ♭ ♮), falling back to the system music font. Filled noteheads, no stems, no rhythm: x is proportional to time, with bar lines. Rhythm notation is a non-goal for now; if it's ever wanted, abcjs 6.4.4 (483 KB, MIT) is the only library worth a look (R§4).
- Spelling comes from the song's key (§4.4): sharp keys spell black keys as sharps, flat keys as flats; key signature drawn after the clef (sharps Fa Do Sol Re La Mi Si, flats Si Mi La Re Sol Do Fa); an accidental is drawn only when a note differs from the signature (♮ when needed). No bar-level carry: each note stands alone. The keyboard keeps its sharp names (B-1, `test_labels`); a theory card explains two names for one key.

### 4.2 Ear (D-036)

`#m-ear`, tab `#t-ear`. One drill, eight levels, in the order R§2 supports (higher/lower → match → degrees):

| Level | Exercise | Answer with |
|---|---|---|
| 1 | Higher or lower: two notes 7–12 semitones apart | **Lower** / **Higher** buttons, or ↓ / ↑ |
| 2 | Higher or lower, 3–6 apart | same |
| 3 | Higher or lower, 1–2 apart | same |
| 4 | Play it back: one note, around middle Do | its key, any octave |
| 5 | Play it back: two notes, a step or a skip apart | the two keys in order, any octave |
| 6 | Find the degree: hear Do Mi Sol Do, then Do, Mi or Sol | its key, any octave |
| 7 | Find the degree: Do Re Mi Fa Sol | same |
| 8 | Find the degree: all white keys | same |

- **Hear it again** (hold to sustain, like the existing replay buttons) on every level.
- The ↑ / ↓ answer keys are answers, not octave shifts; the Mac piano keys never move (B-2).
- Interval names (third, fifth) wait for a later phase; reference-song tricks are left out (R§2: they cover only the degrees in each song, and would need copyrighted melodies).
- Find the note keeps its "By ear" exercise as is.

### 4.3 Sing it, tolerance (part of D-039)

- New **Pitch check** select: Relaxed (±50 cents, default), Normal (±35), Strict (±20). The blue zone on the needle is drawn to match. Saved in `pl.tol`. Song practice's Sing it uses the same value (it uses 40 today).
- R§2: ±50 cents is the research's strict threshold and a fair start for an untrained adult; he tightens it himself.

### 4.4 Theory in context (D-037)

**Cards:** an aside in the stand's right column (`#tip`): a title, one to three original sentences, an optional **Hear it** button that plays the example, and **Got it**. A card shows when its trigger fires and he hasn't marked it; during a run (Wait for me, Falling keys, Free sing take, a drill answer in flight) it waits until the run stops (R§4: never during play). Once got, a card stops appearing (expertise reversal, R§4) and joins the Recap's question pool.

The path, smallest useful sequence (R§4), with triggers:

| Card | Trigger | Check question (Recap) |
|---|---|---|
| The keyboard pattern: black keys in twos and threes; Do is left of the two | first Find the note | Which white key sits just left of the two black keys? |
| Steps and half steps: neighbour keys are a half step; skip one key for a whole step | Find the note set 4, or Ear level 3 | Do to Re is a…? |
| Octave: the same name 12 half steps up, sounds "the same, higher" | Ear level 4 | How many half steps in an octave? |
| The staff: five lines, notes on lines and in spaces, each one step apart | first Read the staff | Line, space, line: how far apart are they? |
| Middle Do: one short line between the two staves | Read level 1 | Where is middle Do on the keyboard? (Q) |
| Treble clef curls around Sol; bass clef's dots sit around Fa | Read levels 3 and 4 | Which note does the treble clef mark? |
| Sharps and flats: ♯ up a half step, ♭ down; one key can have two names | Read level 7, or a song with black keys | Fa♯ and Sol♭: same key? |
| Major scale: whole whole half, whole whole whole half (Do to Do on white keys) | Ear level 7, or first song in a major key | Where are the half steps in Do major? |
| Key and key signature: the song's home note; the sharps or flats after the clef apply all the way through | a song loads with a detected key | A ♯ on the Fa line at the start means…? |
| Bars and time signature: the top number is beats per bar | a song loads | 3/4: how many beats in a bar? |
| Triads: a chord is three notes, skipping one each time (Do Mi Sol) | first chord label seen | Which three notes make Do major? |
| Chords in this song: the roman numeral says which step of the scale the chord stands on | a song with at least three chords | In Do major, which chord is V? |

Every card's text and every example is written by Claude for this tool; none quotes a book or a song.

**In Songs (`#gTheory`, one line above the staff):** "Key: probably Sol major (1 ♯) · 3/4 · Bar 5: Do (IV)". The current bar's chord follows the cursor. Clicking the chord plays it.

**Detection (R§4):**
- Key: Krumhansl–Schmuckler on the duration-weighted pitch classes of all tracks, with the Temperley profiles; tie-break toward the tonic of the last bar's lowest note. Always shown as "probably".
- Chord per bar: duration-weighted pitch classes in the bar, all tracks, matched to major and minor triads (score = in-chord weight − ½ out-of-chord weight + a bass-note bonus); no label below a confidence floor ("—"). Names in Italian ("Do", "La minore" shortened to "La m"), plus the Roman numeral in the detected key (I, ii, iii, IV, V, vi, vii°). Letters stay out (B-1; `CLAUDE.md` says letters come later, for chord symbols).

## 5. What changes in the existing modes (D-038, D-039)

### 5.1 Songs

- **Library box** (right column): Load a MIDI file and the drop zone (as now), Recent, then the **import slot** (§6).
- **Practice order:** the buttons reorder to Listen → Wait for me → Falling keys → Sing it → Free sing, with a small step label "1 Listen 2 Learn the keys 3 Play in time 4 Sing 5 Free sing". Per song and bar range, the step he last finished gets a tick, and the Today Song part starts the next one (R§1 Skoove two steps).
- **Fix it now** (R§3 Duke et al. 2009): when a Wait for me or Falling keys run ends with slips, a `#gFix` button "Loop bar N, 10% slower" sets From = To = the bar with the most slips, lowers speed by 10 (not below 40%), and starts the same mode again.
- Staff strip and theory line as in §4.1 and §4.4.
- IDs kept: every existing `g*` control, `#lane`, `#gFile`, `#drop`, `#recent`.

### 5.2 Free sing and karaoke

- Stays inside Songs as the fifth step, the same band (`#fsBand`), same controls and IDs.
- "Work on these" shows the worst **two** notes, not three (R§3: one or two worst spots), and gets the same Fix it now button for the bar of the worst one.
- The karaoke panel is unchanged; the import controls (§6) will open it after an import, per the import spec.

### 5.3 Find the note

Unchanged as a drill. Its first-run tip moves into the keyboard-pattern theory card.

### 5.4 Header

Title, today's minutes bar, the week dots, the nav row. The old `#today` line ("about 5 minutes on each tab") becomes the plan's one-line summary.

## 6. The import slot (D-040)

Reserved in the Songs library box, right after the Load / drop row, empty and hidden. T1b.4 fills it; nothing here builds import (D-008–D-011, `docs/import-spec.md` §6).

```html
<div id="importSlot" hidden>          <!-- T1b.4: "Import a song (mp3)" button, beside Load a MIDI file -->
  <div id="importProgress" hidden></div>
  <div id="macSongs" hidden></div>   <!-- D-011: Songs on this Mac -->
</div>
```

- The drop zone keeps its handler; T1b.4 adds the mp3 branch.
- Helper off: the slot stays hidden and the page makes no requests (D-009).
- After an import, the flow in the import spec §6 step 2 is unchanged, and it lands in Songs → Free sing, which is still `#gFree` → `#fsBand`.

## 7. State (all in `P`, localStorage `pl.progress`)

| Key | Shape |
|---|---|
| `P.days[day]` | adds `read:[firstTry,total]`, `ear:[firstTry,total]` (create on first use; old days lack them) |
| `P.lv` | `{read:1, ear:1}` |
| `P.hist` | `{read:[bool…20], ear:[bool…20]}` |
| `P.cards` | `{id: {got:day, asked:n, right:n}}` |
| `P.session` | `{d:day, parts:[{k, status:'todo'|'doing'|'done'|'skipped', sec}], song:{name, step}}` |
| `P.steps` | `{song: {"from-to": step}}`: last finished practice step per bar range |
| `pl.tol` | 50 / 35 / 20 |
| `pl.show` | `both` / `staff` / `names` |

`save()` keeps working as is, including the artifact `db` sync.

## 8. Tests (T1c.3)

New Playwright tests, same style as the existing ones:

| Test | Covers |
|---|---|
| `test_today.py` | landing is Today; plan has 5 parts; Start runs part 1 in Read the staff with the session bar; Next part moves to Ear; state survives reload; week dots count |
| `test_read.py` | level 1 prompt is Do4/Re4/Mi4 on the treble staff; right key scores; wrong octave message; 20 right steps up to level 2 with new-notes-first; staff spelling in a flat key (unit call on the renderer) |
| `test_ear.py` | higher/lower via buttons and ↑/↓; level step-up; play-back two notes; degree level accepts any octave |
| `test_theory.py` | card shows on trigger, waits during a run, "Got it" persists; key detection on `tests/fixtures/test_melody.mid` and on a synthetic Sol major scale; chord label per bar |
| `test_songs2.py` | staff strip follows the cursor in Wait for me and Falling keys; Fix it now sets the bar and speed; import slot exists and is hidden |

All existing tests stay green; only `test_hold.py` gets the `#t-find` click (§1). Phone width (400 px): no horizontal page scroll, nav row scrolls, keyboard sticky as now.

**Running them on this Mac (found 2026-11-28):** system `python3` has no Playwright; a throwaway venv works (`uv venv --python 3.12 --python-preference only-managed <dir>`, then `uv pip install --python <dir>/bin/python playwright`, then `<dir>/bin/playwright install chromium`). Port 8765 may already be taken by another session's server: serve on another port and set `PIANOLAB_URL`. macOS has no `timeout` command. The tests print results rather than assert, so compare output before and after a change.

## 9. `/ui-review` items (T1c.4)

At least: the nav row and landing on Today; the plan and session bar; the week dots replacing the streak; goals; Read the staff drill and levels; Ear drill; pitch tolerance; theory card look and timing; staff strip and Show select; theory line (key, chords); practice-order labels; Fix it now; Work on these trimmed to two; the import slot position (empty, so reviewed as a marked area).
