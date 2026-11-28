# Import an mp3: spec (T1b.1)

Phase 1b, per D-005 (lyrics: LRCLIB, Whisper fallback), D-006 (button in the page, local server), D-007 (code waits for extraction) and D-008–D-011 (the calls below). Written 2026-11-28. No code yet: T1b.2–T1b.5 build it.

**The goal in one line:** with the helper running on the Mac, Francesco picks an mp3 in the page (or a song already on the Mac), and Free sing opens with the vocal melody, the backing audio and timed lyrics loaded. With the helper off, the page is exactly what it is today.

## 1. Pieces

| Piece | File | Owner task |
|---|---|---|
| Pipeline: separation, melody, backing (exists) | `tools/extract_melody.py` | Phase 1 (pl-extract), small additions in T1b.2 |
| Lyrics step: LRCLIB, then Whisper | `tools/lyrics.py` (new) | T1b.2 |
| Local server ("the helper") | `tools/server.py` (new) | T1b.3 |
| Launcher | `tools/Piano Lab helper.command` (new, executable) | T1b.3 |
| Page: Import, Songs on this Mac, progress, auto-load | `index.html` | T1b.4 |
| Stub server + synthetic fixtures + test | `tests/stub_server.py`, `tests/fixtures/`, `tests/test_import.py` | T1b.5 |

Everything runs on the Mac (M1, 16 GB, checked 2026-11-28). The workstation is not involved.

## 2. Song bundle

One folder per song in `~/Downloads/karaoke/<title>/` (outside the repo; `karaoke/` and the file types are gitignored anyway). `<title>` is the mp3 stem without ` (SPOTISAVER)`, as `extract_melody.py` already does it, with `/` and `:` replaced by `-`.

| File | What | Made by |
|---|---|---|
| `<title> - vocal melody.mid` | single track "Vocal melody", beat-aligned bars, `FF 06` "phrase" marker per sung phrase; MIDI time 0 = audio time 0 | `extract_melody.py` (unchanged format) |
| `<title> - instrumental.m4a` | AAC 192k, vocals removed | `extract_melody.py` |
| `<title> - vocals.flac` | the separated vocal stem, kept for Whisper and for re-runs | `extract_melody.py --keep-vocals` (new flag, T1b.2) |
| `<title>.lrc` | timed lyric lines only (format below); absent when there are no lyrics | `lyrics.py` |
| `meta.json` | what the page and the server need to know about the bundle | `server.py` |

**`.lrc` format.** Only lines of the form `[mm:ss.xx] text`, sorted by time. No ID tags (`[ar:…]`, `[ti:…]`): the page's parser (`lyricLines()`) would show them as lyric text. An empty text after the time (`[01:02.50]`) is allowed and clears the line during an instrumental break. All lines are timed, so `lyricLines()` takes its existing "timed" branch (it needs at least half the lines timed) and the phrase-marker mapping is not used. Times are seconds from audio time 0, which is MIDI time 0, so no conversion is needed in the page.

**`meta.json`** (version 1):

```json
{
  "v": 1,
  "id": "<title>",
  "title": "Daylight (Cinematic)", "artist": "David Kushner", "album": null,
  "source": {"file": "<original filename>", "sha256": "…", "duration_s": 213.4},
  "melody": {"notes": 412, "phrases": 38, "range": "Sol2–Re4", "bpm": 72},
  "lyrics": {"source": "lrclib" | "whisper" | "none", "lines": 41,
             "lrclib_id": 123, "lrclib_duration_s": 213, "whisper_model": null,
             "offset_hint_s": 0.1},
  "stages_s": {"separate": 190, "melody": 25, "backing": 4, "lyrics": 1},
  "created": "2026-11-28T18:00:00Z"
}
```

`meta.json` never holds lyric text. `offset_hint_s` is the median gap between each lyric line and the nearest phrase marker; it is logged for tuning and the page does not use it in v1.

**Legacy flat layout.** Phase 1 writes `<title> - vocal melody.mid` and `<title> - instrumental.m4a` straight into `~/Downloads/karaoke/`. The server treats each such pair as a bundle with no `meta.json` and no lyrics. The first time one is imported or opened with lyrics missing, the server moves the pair into `<title>/` and writes `meta.json`. It never deletes anything.

**Reuse.** A bundle is matched by `sha256` of the source mp3 first, then by `<title>`. If melody and backing exist, the import skips separation and melody and only runs the lyrics step (and separation again only when Whisper needs a vocal stem the bundle lacks).

## 3. Server API

`tools/server.py`, Python standard library (`http.server.ThreadingHTTPServer`), importing the pipeline functions. Binds **127.0.0.1:47811 only** (no `0.0.0.0`, no `::`). The page calls `http://127.0.0.1:47811`, not `localhost`, so an IPv6 `::1` lookup can't miss the IPv4-only socket.

| Method + path | Body / reply |
|---|---|
| `GET /api/health` | `{"app":"piano-lab-helper","v":1,"busy":false,"whisper":"mlx"\|"faster"\|null}` |
| `GET /api/bundles` | `[{"id","title","artist","lyrics":"lrclib"\|"whisper"\|"none","ready":true,"created"}]`, newest first. No lyric text |
| `GET /api/bundles/{id}/melody.mid` · `/backing.m4a` · `/lyrics.lrc` · `/meta.json` | the files; `404` when one is absent (e.g. no lyrics) |
| `POST /api/import?name=<original filename>` | raw audio bytes, `Content-Type: audio/mpeg` (or any `audio/*`), max 60 MB. Reply `202 {"job","id"}`. A reused bundle with nothing left to do replies `200 {"job","id","state":"done"}`. An unreadable file replies `400 {"error":{"code":"decode",…}}`. Options for tools and tests, not the page: `&fresh=1` (ignore reuse, extract again), `&lyrics=lrclib\|whisper\|redo` (force or redo the lyrics step) |
| `GET /api/jobs/{job}` | progress (below) |
| `POST /api/jobs/{job}/cancel` | stops after the current stage; the partial bundle folder is kept |

One job runs at a time. A second import while busy gets `409 {"busy":true,"job":"<current>"}` and the page shows the running job's progress instead. The server reads the whole upload before answering 409, so the browser gets the reply rather than a broken connection.

**Progress.** The page polls `GET /api/jobs/{job}` once a second (plain `fetch`, no EventSource: Chrome's Local Network Access docs don't say whether EventSource is covered, and polling is fine at this rate).

```json
{"state": "queued" | "running" | "done" | "error" | "cancelled",
 "stage": "separate",
 "stages": [
   {"id": "prepare",   "label": "Reading the mp3",              "state": "done",    "s": 2},
   {"id": "separate",  "label": "Separating the voice",          "state": "running", "pct": 40},
   {"id": "melody",    "label": "Finding the sung melody",       "state": "waiting"},
   {"id": "backing",   "label": "Making the backing track",      "state": "waiting"},
   {"id": "lyrics",    "label": "Looking up the lyrics",         "state": "waiting"},
   {"id": "transcribe","label": "Listening for the words",       "state": "waiting"}
 ],
 "eta_s": 150, "id": "<title>",
 "error": null | {"code": "decode" | "separate" | "network" | "disk" | "internal", "message": "plain words"}}
```

Stages that are skipped (reuse, LRCLIB hit, instrumental) report `"state":"skipped"`. The separator and pYIN have no progress callback, so `pct` and `eta_s` are time estimates from the song's duration and the per-stage speed of earlier runs (kept in `~/.cache/piano-lab-models/timings.json`; first-run defaults from Phase 1's logged run times in `STATE.md`). A failed lyrics stage is not a failed job: the job finishes `done` with `lyrics.source:"none"`.

**Logging.** The server logs stage names, timings and counts. It never logs lyric text, LRCLIB response bodies or Whisper output.

**Safety, beyond the 127.0.0.1 bind:**
- `Host` must be `127.0.0.1:47811` or `localhost:47811`, else `421`. This blocks DNS rebinding.
- `Origin` must be in an allowlist: `https://francescocompa.github.io`, `http://localhost:8765`, `http://127.0.0.1:8765` (the test server). Anything else gets `403` before any work, including on `OPTIONS`. A request with no `Origin` at all (curl, the launcher) is allowed: browsers always send `Origin` on cross-origin requests, so only local tools omit it, and those can reach the files anyway.
- CORS: echo the allowed `Origin` in `Access-Control-Allow-Origin`, `Vary: Origin`, `Access-Control-Allow-Methods: GET, POST, OPTIONS`, `Access-Control-Allow-Headers: Content-Type`. The `POST` with `audio/mpeg` is not a "simple" request, so the browser preflights it with `OPTIONS`; the server answers `204`.
- No Private Network Access headers (`Access-Control-Allow-Private-Network`): Chrome dropped that scheme for Local Network Access (below).
- The client never supplies a path. `name` only feeds the title, which is sanitised; bundle ids are looked up in the server's own listing.
- Uploads land in a temp folder and are deleted after the job.

## 4. How the page (https) reaches the helper (http, loopback)

**What I checked (2026-11-28):** the Chrome for Developers Local Network Access guide (`developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access`) and its launch post (`developer.chrome.com/blog/local-network-access`). This Mac has Chrome 158; Arc isn't installed here, so the Arc behaviour below assumes Arc is on a Chromium of 142 or later. T1b.4 confirms it in Arc on Francesco's machine.

What Chrome does since **Chrome 142**:
- A request from a public origin (`https://francescocompa.github.io`) to the loopback space (`127.0.0.0/8`, `::1`, `localhost`) needs the **`loopback-network`** permission. Chrome asks once per site ("apps and services on this device"); the answer sticks until changed in site settings.
- The request must say where it is going: `fetch(url, {mode: 'cors', targetAddressSpace: 'loopback'})`. With that, the `http://` URL is not blocked as mixed content on the https page. Browsers that don't know the option ignore it.
- Plain CORS still applies (section 3). The old PNA preflight headers are not needed.
- Denied or no server: `fetch` rejects with a `TypeError`. The page can't tell "denied" from "helper off" from that alone, so it reads the permission state.
- Permission state: `navigator.permissions.query({name: 'loopback-network'})` gives `granted` / `prompt` / `denied`. Don't query the legacy `local-network-access` name (it crashes older renderers). If the query throws (Safari, older Chrome), treat it as `prompt`.
- Chrome wants the first request to come from a user gesture or a deliberate page state, not a background probe on every load.

**Page logic (D-009, D-010):**
1. On load, query `loopback-network`.
   - `granted`: probe `GET /api/health` with a 1.5 s timeout. Answer → show Import and Songs on this Mac. No answer → show nothing new.
   - `prompt`, `denied` or unsupported: don't probe. Show nothing new. The page is exactly today's page.
2. The launcher opens `https://francescocompa.github.io/piano-lab/?helper=47811`. With `?helper` in the URL the page probes `/api/health` on load even in `prompt` state, which triggers Chrome's one-time prompt at a moment Francesco expects it (he just started the helper). After the probe, the page removes `?helper` from the address bar (`history.replaceState`) so a reload doesn't prompt again.
3. If the state is `denied` and the URL has `?helper`, show one line in the song box: "Chrome is blocking the helper. Allow 'apps on this device' for this site in its settings, then reload." Nowhere else.
4. While the helper section is shown, re-probe `/api/health` every 10 s. Two misses in a row → hide the section again (the helper was closed), without an error.

No console noise when the helper is off: in `prompt`/`denied` state nothing is fetched, and in `granted` state one failed probe per load is acceptable.

## 5. Lyrics step (T1b.2)

Runs after melody and backing, on the server, writing `<title>.lrc` directly from the response or the transcription. Claude never reads, prints or commits lyric text (B-3, D-005). Checks are by line count, a timestamp-regex count and the first/last timestamp.

### 5.1 Artist, title, duration

- `ffprobe -show_format -of json` gives the ID3 `artist`, `title`, `album` tags and the duration. ffprobe ships with ffmpeg (already at `/opt/homebrew/bin`), so no new dependency.
- No tags → the filename: strip ` (SPOTISAVER)` and the extension, split on the first ` - `, ` – ` or ` — ` into artist and title.
- Several artists (`Keith David, Blake Roman, Andrew Underberg`): the full string for `/api/get`, the first name for `/api/search`.

### 5.2 LRCLIB

Base `https://lrclib.net`, no key, read from its own docs (`lrclib.net/docs.txt`) on 2026-11-28.

1. `GET /api/get?track_name=&artist_name=&album_name=&duration=` (duration in whole seconds; `album_name` only if tagged). LRCLIB only returns a record within **±2 s** of that duration. `200` with `syncedLyrics` non-null → use it. `200` with `instrumental: true` → `lyrics.source:"none"`, no Whisper. `404` (JSON `TrackNotFound`) → step 2.
2. `GET /api/search?track_name=&artist_name=` (first artist). Keep records with `syncedLyrics` non-null and `|duration − ours| ≤ 2 s`; take the closest. None → retry once with `q="<artist> <title>"` and the title cleaned of bracketed suffixes (`(Cinematic)`, `(feat. …)`, `- Remastered`), same duration filter. The filter is what stops a different version (a radio edit, the non-cinematic cut) from slipping in with the wrong timing.
3. Still nothing → Whisper (5.3).

Write the chosen `syncedLyrics` to `.lrc` after normalising: drop ID-tag lines, keep `[mm:ss.xx]` lines, split multi-timestamp lines (`[00:10.00][00:40.00] text`) into one line each, sort. `plainLyrics` alone (no timing) is not used: Whisper gives timing, and the page's untimed mapping onto phrase markers stays available for pasted text.

Etiquette: requests one at a time, 300 ms apart, 10 s timeout, `User-Agent: piano-lab-helper/0.1` (generic on purpose: no name, repo link or email is sent; LRCLIB suggests adding a link, Francesco's call if limits ever bite). Honour `429` `Retry-After`. Any network error or `5xx` counts as a miss, so the import works offline via Whisper.

### 5.3 Whisper fallback

- **Implementation: `mlx-whisper`** (Apple's MLX, runs on the M1 GPU; supports `word_timestamps=True`). Benchmarks I found put it at about 2× whisper.cpp on Apple Silicon and well ahead of `faster-whisper`, which runs CPU-only on a Mac. Fallback when `mlx-whisper` isn't installed: `faster-whisper` on CPU, `int8`, model `small`. `/api/health` reports which one is present.
- **Model: `mlx-community/whisper-large-v3-turbo`** (about 1.6 GB, downloaded to the Hugging Face cache on first use; the first run says so in its progress label). Turbo over `small` because sung words are hard and the separation stage already costs minutes, so the extra seconds buy accuracy cheaply.
- **Time on this M1, measured 2026-11-28 (T1b.2):** 26 s for Loser, Baby (175 s of audio) with turbo, about 0.15× real time. The first use also downloads the model (about 11 min on this connection). For comparison, the same full import spent 156 s separating, 8 s on the melody and 2 s on the backing. `faster-whisper small` on CPU is not measured (estimate: about real time).
- **Input:** the kept vocal stem `<title> - vocals.flac`, not the mix. If the bundle has no stem (a Phase 1 song), separation runs again first.
- **Settings:** `language` auto-detected; `condition_on_previous_text=False` (cuts repetition loops); drop segments with `no_speech_prob > 0.6` or `avg_logprob < -1.0`.
- **Hallucination guard using the melody:** keep a word only if its start falls within 0.5 s of a melody note. Whisper invents text over silence; the melody MIDI already says where singing is.

**Words → lines on phrase markers.** Phrase starts come from the melody MIDI's markers, converted to seconds with its tempo map (MIDI 0 = audio 0).
1. Each kept word goes to the phrase whose span `[start − 0.25 s, next start − 0.25 s)` contains the word's start.
2. One line per phrase that has words; the line time is its first word's start. Phrases with no words get no line.
3. A line over 12 words splits at the largest gap between words.
4. After the last word of a line, if the next line starts more than 4 s later, add an empty timed line at the last word's end + 0.5 s, so the display clears during the break.

Whisper text will have mistakes. Francesco can correct it in the existing lyrics box, which already saves per song.

## 6. Page (T1b.4, through `/ui-review`)

**Where (D-008):** in the song box, beside "Load a MIDI file": an **Import a song (mp3)** button, and the drop zone also takes an mp3. Under it, **Songs on this Mac** (D-011): one button per bundle from `/api/bundles`, like the existing Recent row, with a small "no lyrics" tag when `lyrics:"none"`. All of it is hidden unless the helper answered (section 4).

**Import flow:**
1. Pick or drop an mp3 → `POST /api/import` → the song box shows a progress block: the stage list with its plain labels, the running stage's estimated percent, "about N min left", and a Cancel button. The rest of the page stays usable.
2. `done` → the page fetches `melody.mid`, `backing.m4a` and `lyrics.lrc` (if any), then loads them in this order, so nothing races `loadSong()`'s own async `IDB.get()`:
   - work out `songName` the way `loadSong()` does it (`<title> - vocal melody`);
   - `await IDB.put(songName, {name: "<title> - instrumental.m4a", blob})`;
   - write the `.lrc` text into `pl.lyr[songName]` (and `pl.lyrStart[songName] = 1`);
   - `loadSong(midiArrayBuffer, "<title> - vocal melody.mid")` — this also stores the MIDI in Recent, picks the auto melody, calls `lyrLoad()` and restores the backing from IndexedDB;
   - open Free sing (as the Free sing button does), open the Karaoke panel, Backing = Backing audio, Beat = None (what `setBacking()` already sets).
3. The song now lives in the browser like any other: it comes back from Recent with backing and lyrics even when the helper is off.
4. Errors show in the progress block in plain words, with Try again. A lyrics miss is not an error: the message after loading says "No lyrics found. Paste them in Karaoke if you have them."

**Songs on this Mac:** one click runs step 2 directly (no import).

**Helper off: the page is today's page.** No new controls, no messages, no fetches beyond the rules in section 4. Existing Playwright tests must pass unchanged with no helper running.

The exact layout, labels and progress look are `/ui-review` items, not fixed here.

## 7. Launcher (D-010)

`tools/Piano Lab helper.command`, executable, double-clicked in Finder (Francesco can drag it to the Dock). It:
1. `cd`s to the repo, activates `.venv` (Phase 1's T1.1 venv), checks `ffmpeg`;
2. starts `python3 tools/server.py`;
3. once `/api/health` answers, runs `open "https://francescocompa.github.io/piano-lab/?helper=47811"` (default browser; Arc if that's his default);
4. prints one line: "Piano Lab helper is running. Close this window to stop it."

Closing the Terminal window stops the helper. If port 47811 is taken (a helper already running), it just opens the page. No login item, no background service.

## 8. Tests (T1b.5)

- `tests/stub_server.py`: same API and CORS rules on 127.0.0.1:47811, serving `tests/fixtures/test_melody.mid`, `test_backing.wav` (served as the backing) and a new **synthetic** `tests/fixtures/test_lyrics.lrc` (original placeholder lines, timed to the fixture's phrases). Its import job walks the stages in about 3 s.
- `tests/test_import.py` against `http://localhost:8765` (served from localhost, so Chrome applies no Local Network Access check): helper off → no Import controls and no new requests; stub on with `?helper` → Import and Songs on this Mac appear; import a fixture file → progress → Free sing open with backing set and the lyric lines count matching the fixture; reload with the helper off → the song comes back from Recent with backing and lyrics.
- Server unit checks in the same run: `Origin` not on the list → 403; wrong `Host` → 421; `.lrc` normaliser on a synthetic input with ID tags and multi-timestamp lines.
- All existing tests stay green with no helper running.
- Real songs: T1b.2's check is line count + timestamp count + first/last time only.

## 9. Claude defaults (not asked; change any of them)

Port 47811 · polling at 1 s, not EventSource · one job at a time · `mlx-whisper` turbo, `faster-whisper small` as fallback · LRCLIB duration filter ±2 s also on search results · bundles in `~/Downloads/karaoke/<title>/` with the flat Phase 1 pairs adopted in place · the vocal stem kept as FLAC (about 20–30 MB a song) · a generic User-Agent with no link.
