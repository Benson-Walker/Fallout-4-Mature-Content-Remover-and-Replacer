# Text scanner

Finds mature content in the game's text and plans the voice mutes (decision 10).
Runs on any machine with Python 3.8+ (here: the helper server), so the text never has to be read on the gaming PC.

1. On the PC, FO4Edit: `scripts/fo4edit/TeenPatch_ExportText.pas` → `TeenText_export_before.tsv`
   (mature material: it goes to `spoilers/scans/` unopened).
2. Here: `python3 -I scripts/textscan/textscan.py spoilers/scans/TeenText_export_before.tsv`
3. Results in `spoilers/scans/`:
   - `summary.txt`: **counts only, spoiler-free** (the only one meant for you)
   - `hits.csv`: every match with its line
   - `mute_plan.csv`: per voiced line, where to mute (fractions of the line), or the whole line
   - `subtitle_edits.tsv`: those lines' subtitles with the muted words as `--`
   - `text_edits.tsv`: every other text field (terminals, notes, books, messages, names, prompts) the same way

Word lists: `spoilers/wordlists/*.txt` (**offensive words**: not for you to open). **They aren't published in this repository**: put your own lists there (one category per file, format below) before running the scanner or its tests. One
pattern per line, matched as whole words; `~` = broad, reported for review, never auto-muted.
Muted automatically: strong and mild language, blasphemy, slurs, sexual (sure matches;
mild language since decision 19). `--keep-mild` leaves mild language alone.

Tests: `python3 -I scripts/textscan/test_textscan.py` (15 tests, passing 2026-11-29).
Test words are ROT13-scrambled, so this folder holds no offensive words in plain text.

What a word scan can't find: meaning without keywords (innuendo, dark themes told in clean
words). Those come from reading `hits.csv`'s neighbours and the review pass. See the audit checklist.
