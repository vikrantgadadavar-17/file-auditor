# File Line, Word & Vowel Auditor

A simple tool that reads any text file and counts its lines, words and vowels.
It works correctly on empty files and files with no Enter at the end.

## Features
- Counts lines, words and vowels
- Handles empty files (0 lines, 0 words, 0 vowels)
- Handles files with no trailing newline
- Handles extra spaces and tabs between words
- Vowel breakdown (A, E, I, O, U) with bar charts
- Extra stats: top words, longest word, longest line, reading time
- Audit many files at once
- JSON output for other tools
- Built-in tests
- Works on huge files (reads one line at a time)

## How to run
You only need Python 3. No extra installs.

    python file_auditor.py samples/4_normal.txt

Audit many files:

    python file_auditor.py samples/1_empty.txt samples/2_no_trailing_newline.txt

JSON output:

    python file_auditor.py samples/4_normal.txt --json

Run the tests:

    python file_auditor.py --selftest

## How it solves the tricky part
- Lines: the tool reads the file one line at a time, so an empty file gives 0 and a missing last Enter still counts the last line.
- Words: Python's `split()` treats any group of spaces or tabs as one gap.
- Vowels: each line is lowercased, then a, e, i, o, u are counted.

## Sample output
Paste the output of one of your own runs here.
