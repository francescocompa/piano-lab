# Research for the UI restructure (T1c.1)

Four `scout` agents ran in parallel on 2026-11-28, each with one narrow brief: beginner piano and singing apps; ear-training and notation tools; the science of practice for adult beginners; theory in context and staff rendering. This file keeps their conclusions and sources, and what each one means for Piano Lab. The design calls built on it are in `docs/ui-spec.md` (D-030 to D-040).

**How strong is this?** Mostly moderate to weak. App findings come from the makers' help pages (V), reviews (R) or marketing (C). The learning-science findings come from meta-analyses that are strong for verbal learning and thinner for music. The scouts read search snippets and abstracts, not full papers, so treat effect sizes as "to be checked". Where nothing was found, this file says so.

## 1. How beginner apps are built

| Finding | Source | Strength |
|---|---|---|
| Two models: path apps tell you what to do next (Simply Piano, Yousician, Skoove, Playground Sessions); library apps let you pick (Flowkey, Melodics, Piano Marvel). | hackernoon.com/best-piano-learning-apps-in-2026-…, americansongwriter.com reviews | R |
| Playground Sessions has four top-level tabs: Dashboard, Bootcamp, Songs, Courses. Finishing a unit unlocks a song that uses it; 80% accuracy to advance. | musicradar.com/reviews/playground-sessions-review | R |
| Skoove splits a passage into two steps: learn the keys, then play in time. Feedback can be switched off while learning. Loop and slow-down to 30%. | americansongwriter.com/skoove-review, pianodreamers.com/skoove-review | R |
| Singing Carrots: a daily goal counted in notes with a progress bar; four modes per level (guided → once → no sound), each unlocked after the easier one; green for in tune, yellow for slightly off. | singingcarrots.com/docs/singing-carrots-pitch-training | V |
| Simply Piano's streak is weekly: one session a week keeps it, with freezes. | piano-help.hellosimply.com/en/articles/15496066 | V |
| Yousician's daily streak is called "guilt-inducing, similar to Duolingo"; its pitch check is less forgiving and not adjustable. | americansongwriter.com/yousician-singing-review | R |
| Melodics replays your take to show what you missed; stars at 50 / 75 / 90%. | support.melodics.com/en/articles/15092017-lesson-scoring | V |
| Piano Marvel's sight-reading test gives a level you can re-take. | pianomarvel.com/feature/sasr | C |
| Common adult complaints: falling notes that never teach reading, the same beginner songs over and over, shallow mic feedback, streak guilt. | musicradar.com/reviews/simply-piano-review, americansongwriter.com/simply-piano-review | R |

**Not found:** session length or how a returning user gets back in, for any app beyond Playground's dashboard and Singing Carrots' daily bar.

**What it means for Piano Lab**
- He is a beginner who doesn't yet know what to practise, so the landing view tells him (path model). Free choice stays one click away for any drill or song (library model). → D-030, D-031.
- Each song keeps a learning order: listen, learn the keys (Wait for me), then play in time (Falling keys), then sing. → D-038.
- Count the daily goal in what he did, not only minutes on the clock, and show it as a bar. → D-032.
- A weekly rhythm, not a fragile daily streak. → D-032.
- Pitch feedback in three colours (in tune / close / off) with an adjustable tolerance. → D-039.
- Falling keys never alone: the staff runs next to them. → D-035.

## 2. Ear training and reading notation

| Finding | Source | Strength |
|---|---|---|
| EarMaster's beginner course order: what pitch is → match one note → intro to intervals → more intervals → interval names → match two notes. | earmaster.com support (quoted in search; page 404 on fetch) | C |
| Functional ear training (Benbassat) sets a key first, then asks for scale degrees; a guide suggests starting with degrees 1, 3, 5. | apps.apple.com/app/id1088761926, libraries.io/rubygems/fet | C |
| Reference-song interval tricks only cover the degrees in each song; novices hear melodies as intervals, experienced listeners as scale degrees. | en.wikipedia.org/wiki/Ear_training; Lake, J. Music Theory Pedagogy, journals.ou.edu/jmtp/article/download/778/1619/1609 | weak (descriptive, no trial) |
| Poor-pitch singing is mostly a vocal-motor problem, not a hearing problem; about 10–15% of untrained adults are poor-pitch singers, about 58% sing within ±50 cents. | Pfordresher & Brown 2007, acsu.buffalo.edu/~pqp/pdfs/Pfordresher&Brown_2007_MP.pdf; Demorest & Pfordresher 2015 | moderate |
| A short training study in adults helped only with visual pitch feedback. | Pfordresher & Demorest 2021, JRME (ubwp.buffalo.edu/apal-pfordresher/…/PfordresherDemorest_2021_JRME.pdf) | moderate |
| Research scores pitch matching at ±50 cents (strict) or ±100 cents (loose). | same Pfordresher papers | moderate |
| Tenuto drills a chosen clef and range, lines only, spaces only, or both. Name That Note adds timers later (3 s, then 2 s). School progressions: lines and spaces → ledger lines → both clefs; advance at 90% over 50 answers. | musictheory.net/products/tenuto/features; apps.apple.com/gb/app/name-that-note/id556292142; jefferson.apsva.us/band/note-reading-exercises | C |
| Landmark notes (middle Do, treble Sol, bass Fa) plus steps and skips is the common method; one thesis (children 7–11) found the middle-C position method better for naming single notes. | ruor.uottawa.ca (Ottawa thesis); Faber catalogue | weak |
| Recognising notes on the staff develops faster than the motor skill of playing them, so drill reading separately from playing too. Eye-hand span is about one second. | PMC8612695 (review on sight-reading) | moderate |
| Fixed-do (note names, as in Italy) should help clef reading; no Italian or French studies found. | myweb.fsu.edu/nrogers/Handouts/Pitch_Solmization_Handout.pdf | weak |

**Not found:** a side-by-side staff and falling-keys view in Simply Piano, flowkey or Piano Marvel (Synthesia and Oktav offer one or the other). Evidence on timed reading drills for beginners.

**What it means for Piano Lab**
- Ear drills in this order: higher or lower (big gaps, then small) → play back one note → play back two → find the degree after hearing Do Mi Sol Do (Do Mi Sol first, then the rest). Interval names wait. → D-036.
- Singing: start the pitch check at ±50 cents, show the live needle, let him tighten it later. → D-039.
- Reading drills start from middle Do, then the treble Sol line, then the bass Fa line, one clef at a time before the grand staff; ledger notes and sharps or flats last. Untimed. Step up at 90%. → D-035, D-034.
- His Mac keyboard already matches this: Z is Do3 (bass staff), Q is middle Do. A reading level fits inside the 28 keys he can reach without shifting (B-2).
- Fixed-do names on the staff are consistent with his Italian names (B-1).

## 3. Practice science for adult beginners

| Finding | Source | Strength |
|---|---|---|
| Spacing beats massing (317 experiments, verbal recall). Piano evidence is mixed. | Cepeda et al. 2006, pubmed.ncbi.nlm.nih.gov/16719566; pmc.ncbi.nlm.nih.gov/articles/PMC5553926 | strong (verbal), weak (music) |
| One missed day doesn't hurt habit forming; inconsistency does. Median 66 days to automatic. | Lally et al. 2010, ucl.ac.uk/news/2009/aug/how-long-does-it-take-form-habit | moderate |
| Interleaving helps, g = 0.42, more when items look alike (for example notes next to each other on the staff). | Brunmair & Richter 2019, pubmed.ncbi.nlm.nih.gov/31556629 | moderate |
| Musicians: interleaved practice of pieces was rated higher. | Carter & Grahn 2016, pmc.ncbi.nlm.nih.gov/articles/PMC4989027 | weak (n = 10) |
| For complete beginners, a short blocked start before mixing helps (challenge-point framework). | Guadagnoli & Lee 2004 (from memory, not verified this run) | weak |
| Testing beats re-studying, g ≈ 0.50; recall beats recognition. | Rowland 2014, pubmed.ncbi.nlm.nih.gov/25150680 | strong |
| Practice testing and spacing rank first and second of ten study techniques. | Donoghue & Hattie 2021, doi.org/10.3389/feduc.2021.581216 | strong |
| Deliberate practice explains about 21% of the variance in music performance (r = .44 in a music-only re-analysis). | Macnamara et al. 2014, pubmed.ncbi.nlm.nih.gov/24986855; Platz et al. 2014, PMC4073287 | strong |
| The best piano practicers fixed errors at once (stop, slow down, repeat until right); they didn't make fewer errors. | Duke, Simmons & Cash 2009, JRME 56(4); cml.music.utexas.edu/online-resources/intelligent-music-practice | moderate |
| Frequent feedback helps during practice but may hurt retention (guidance hypothesis); evidence is mixed. Real-time pitch feedback helps the least accurate singers most and adds load. | Salmoni et al. 1984; Wulf & Shea 2004 (PMC3153799); Frontiers in Psychology 2021, 10.3389/fpsyg.2021.684693 | moderate to weak |
| Choice raises intrinsic motivation (41 studies). | Patall, Cooper & Robinson 2008 | moderate |
| People value a streak over the activity; a broken streak raises dropout; repair options lower motivation. | Silverman et al. 2023 (via thedecisionlab.com/insights/consumer-insights/streak-creep-…) | weak to moderate |

**Not found:** an optimal session length or number of segments for adult beginners; faded or bandwidth feedback in music; adult music dropout data.

**What it means for Piano Lab**
- One short session a day, in a few parts, with the plan built for him. → D-031.
- Each session opens with an easy retrieval drill (recall, not re-showing the answer). → D-031, D-035.
- New items come in a short block of 3, then mix with older ones. → D-034.
- Interleave across the session: reading, ear, voice, song. → D-031.
- Live feedback stays on in early levels, then thins out; every run ends with the one or two worst spots and a button to fix them now. → D-039.
- Let him swap or skip a part; the plan is a suggestion. → D-031.
- Count practice days per week, forgive missed days, no streak repair. → D-032.

## 4. Theory in context and the staff

| Finding | Source | Strength |
|---|---|---|
| Mayer's segmenting (learner-paced chunks), signalling (highlight what matters) and coherence (cut the rest) principles hold in most experiments; pre-training names the parts first. | Mayer review, unh.edu/…/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf | strong |
| Expertise reversal: guidance that helps novices gets in the way later, so tips should fade. | Kalyuga 2003 (wikis.utexas.edu/x/YLzcB) | moderate |
| Hooktheory labels notes by scale degree and chords by Roman numeral, on songs the learner knows. | hooktheory.com/blog/free-hooktheory-resources, hooktheory.com/hookpad-3-user-guide | C |
| Key from MIDI: Krumhansl–Schmuckler (duration-weighted pitch classes against 24 key profiles). Pitfalls: modulation, relative major or minor confusion. Temperley's profiles do better in minor. | essentia.upf.edu/reference/std_Key.html; Temperley 1999, music.informatics.indiana.edu/courses/I546/pdf/temperley.pdf | moderate |
| Staff libraries are heavy for a single static page: abcjs 6.4.4 483 KB (MIT), VexFlow 4.2.5 754 KB (MIT), OSMD 1.8.9 1.17 MB, Verovio 4.3.1 7.4 MB (LGPL). None gives a scrolling, MIDI-fed staff with a cursor without extra work. | data.jsdelivr.com/v1/packages/npm/… for each | V |

**Not found:** a study giving the ideal length of a tip, or whether a tip should interrupt. The scout's inference from segmenting and load: before or after a run, never during.

**What it means for Piano Lab**
- Theory comes as short cards (one to three sentences, often with a "Hear it" button), at a pause, dismissable, and each comes back later as a one-question check. → D-037.
- A smallest theory path: the keyboard pattern → steps and half steps → octave → the staff → major scale → key and key signature → triads → chords in this song. → D-037.
- Show the song's key and the chord of each bar as "probably", in Italian names with Roman numerals. → D-037.
- Draw the staff with inline SVG (about 200 lines), spelled from the detected key. No library. → D-035, satisfies B-4.
