# TMUA computer-based practice

Practice papers shown the way the real computer-based TMUA looks: question and circle options on the screen,
no letters on the options, Flag for Review, Navigator, End Exam, timed (75 min) or untimed. Working is done on
paper or a whiteboard, not on the screen.

**Content: Tyler Tutoring Mock Series 1, Sets C, D, E (Paper 1 and 2 each).** Third-party questions, original and unchanged; they remain the property of their author. Made public on 15 Dec 2026 at Rio's request.

## Use
Open `index.html` in a browser (works offline from the folder), or serve it: `python3 -m http.server 8765`.
Results are kept in the browser only.

## Rebuild the data
`/usr/bin/python3 tools/build_data.py` cuts every question out of
`Outside_Material/TMUA/Tyler_Tutoring/Inbox/Merged/TMUA Mock Papers Questions.pdf` into `img/`, reads the correct
answers from the solutions PDF (circled letter for Sets C and D, "Answer:" line for Set E) and writes
`data/sets.js`. `tools/extract_report.json` lists the answer keys. `tools/sheet.py` makes a contact sheet for checking.
