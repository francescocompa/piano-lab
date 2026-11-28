# Piano Lab

A beginner's music practice page, with Do Re Mi note names throughout:

- **Find the note**: find notes by name or by ear.
- **Sing it**: sing a note back while the microphone checks your pitch.
- **Song practice** from your own MIDI files:
  - *Wait for me*: waits until you play the right note.
  - *Falling keys*: notes fall onto the key to press, labelled with the Mac letter.
  - *Sing it*: sing the melody note by note.
  - *Free sing*: a full take with charts showing pitch and timing for every note.
  - *Listen*: plays the passage back.
- **Karaoke**: backing audio and pasted lyrics in Free sing.

Open it at https://francescocompa.github.io/piano-lab/

MIDI files, audio and lyrics are loaded from your computer and stay in your browser. None of them are stored in this repo.

`tools/extract_melody.py` turns a song you own into a vocal-melody MIDI and an instrumental backing track for karaoke practice.
