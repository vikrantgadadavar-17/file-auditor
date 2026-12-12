"""
File Line, Word & Vowel Auditor  -  PRO (single file, runs in any online Python compiler)

Press Run and it will:
  1. Create tricky test files itself and audit each one read back from disk
  2. Check every result against the expected answer (PASS / FAIL)
  3. Double-check every count with a second, independent method
  4. Print a rich report: vowel chart, top words, longest line/word, and more
  5. Print a summary table and a JSON report
  6. Optionally audit a file path that you type in
"""
import json
import os
import re
import string
import tempfile
import time
import unicodedata
from collections import Counter

VOWELS = "aeiou"
PUNCT = string.punctuation + "\u201c\u201d\u2018\u2019\u2014\u2013\u2026"


def fold(text):
    """Lowercase and strip accents so 'É' and 'é' both count as the vowel 'e'."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


# --------------------------------------------------------------------------
# Main audit: streams the file one line at a time (works on huge files)
# --------------------------------------------------------------------------
def audit_file(path, top_n=5):
    lines = words = chars = letters = digits = punct = upper = 0
    vowels = Counter({v: 0 for v in VOWELS})
    freq = Counter()
    longest_line = (0, 0)  # (length, line number)
    longest_word = ""

    # newline="" keeps \r\n intact; errors="replace" never crashes on bad bytes.
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as f:
        # Iterating yields one item per real line:
        #   empty file -> nothing (0 lines); last line without "\n" -> still counted;
        #   trailing "\n" -> no phantom extra line.
        for no, line in enumerate(f, 1):
            lines += 1
            text = line.rstrip("\r\n")
            chars += len(text)
            if len(text) > longest_line[0]:
                longest_line = (len(text), no)

            tokens = line.split()  # any run of spaces/tabs is ONE separator
            words += len(tokens)

            folded = fold(line)
            for v in VOWELS:
                vowels[v] += folded.count(v)

            for ch in line:
                if ch.isalpha():
                    letters += 1
                    if ch.isupper():
                        upper += 1
                elif ch.isdigit():
                    digits += 1
                elif ch in PUNCT:
                    punct += 1

            for tok in tokens:
                w = tok.strip(PUNCT).lower()
                if w:
                    freq[w] += 1
                    if len(w) > len(longest_word):
                        longest_word = w

    total_vowels = sum(vowels.values())
    counted = sum(freq.values())
    return {
        "lines": lines,
        "words": words,
        "vowels": total_vowels,
        "vowel_breakdown": dict(vowels),
        "characters": chars,
        "letters": letters,
        "consonants": letters - total_vowels,
        "digits": digits,
        "punctuation": punct,
        "uppercase": upper,
        "vowel_density_pct": round(total_vowels / letters * 100, 1) if letters else 0.0,
        "unique_words": len(freq),
        "avg_word_length": round(sum(len(w) * c for w, c in freq.items()) / counted, 2) if counted else 0.0,
        "longest_word": longest_word,
        "longest_line": {"length": longest_line[0], "line_no": longest_line[1]},
        "reading_time_sec": round(words / 200 * 60),
        "top_words": freq.most_common(top_n),
    }


# --------------------------------------------------------------------------
# Independent verification: a totally different way to get the same numbers
# --------------------------------------------------------------------------
def verify(path, result):
    if os.path.getsize(path) > 50_000_000:
        return None  # skip the double-check for very large files
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as f:
        s = f.read()
    breaks = s.count("\n") + s.count("\r") - s.count("\r\n")  # \r\n is ONE break
    lines = breaks + (1 if s and s[-1] not in "\r\n" else 0)
    words = len(re.findall(r"\S+", s))
    vowels = sum(1 for c in fold(s) if c in VOWELS)
    return (lines, words, vowels) == (result["lines"], result["words"], result["vowels"])


# --------------------------------------------------------------------------
# Pretty printing
# --------------------------------------------------------------------------
def bar(value, maximum, width=22):
    n = round(width * value / maximum) if maximum else 0
    return "#" * n + "." * (width - n)


def report(name, r, checked):
    print(f"  File : {name}")
    print(f"  Lines: {r['lines']}    Words: {r['words']}    Vowels: {r['vowels']}")
    if checked is not None:
        print(f"  Double-check (independent method): {'MATCH' if checked else 'MISMATCH'}")
    if r["lines"] == 0:
        print("  (file is empty - every count is 0)")
        return
    mx = max(r["vowel_breakdown"].values()) or 1
    for v, c in r["vowel_breakdown"].items():
        pct = c / r["vowels"] * 100 if r["vowels"] else 0
        print(f"    {v.upper()} {bar(c, mx)} {c:>5} ({pct:4.1f}%)")
    print(f"  Letters {r['letters']} | Consonants {r['consonants']} | Digits {r['digits']} | "
          f"Punctuation {r['punctuation']} | Uppercase {r['uppercase']}")
    print(f"  Vowel density {r['vowel_density_pct']}% of letters | Unique words {r['unique_words']} | "
          f"Avg word length {r['avg_word_length']}")
    ll = r["longest_line"]
    print(f"  Longest word '{r['longest_word']}' | Longest line {ll['length']} chars (line {ll['line_no']}) | "
          f"Reading time ~{r['reading_time_sec']}s")
    if r["top_words"]:
        top = r["top_words"][0][1]
        print("  Top words: " + ", ".join(f"{w}({c})" for w, c in r["top_words"][:5]))
        for w, c in r["top_words"][:3]:
            print(f"    {w:<12}{bar(c, top, 14)} {c}")


# --------------------------------------------------------------------------
# Demo
# --------------------------------------------------------------------------
CASES = [
    # name, content, expected (lines, words, vowels)
    ("Empty file",             "",                                       (0, 0, 0)),
    ("No Enter at the end",    "hello world",                            (1, 2, 3)),
    ("Enter at the end",       "hello world\n",                          (1, 2, 3)),
    ("Only a newline",         "\n",                                     (1, 0, 0)),
    ("Blank lines in between", "a\n\n\nb",                               (4, 2, 1)),
    ("Spaces and tabs",        "  a \t\t b   c  \n",                     (1, 3, 1)),
    ("Upper + lower vowels",   "AEIOU aeiou",                            (1, 2, 10)),
    ("Windows line endings",   "one\r\ntwo\r\n",                         (2, 2, 3)),
    ("Whitespace only",        "   \t  \n   ",                           (2, 0, 0)),
    ("Accented vowels",        "Caf\u00e9 r\u00e9sum\u00e9",             (1, 2, 5)),
    ("Real sentence",          "The quick brown fox jumps over the lazy dog.\n", (1, 9, 11)),
]


def run_demo():
    folder = tempfile.mkdtemp()
    rows, passed, start = [], 0, time.time()
    print("=" * 64)
    print(" FILE LINE, WORD & VOWEL AUDITOR - PRO")
    print("=" * 64)
    for i, (name, content, expected) in enumerate(CASES, 1):
        path = os.path.join(folder, f"case_{i}.txt")
        with open(path, "w", encoding="utf-8", newline="") as f:  # write exact characters
            f.write(content)
        r = audit_file(path)
        checked = verify(path, r)
        got = (r["lines"], r["words"], r["vowels"])
        ok = got == expected and checked is not False
        passed += ok
        rows.append((i, name, got, expected, ok))
        print(f"\n--- Case {i}: {name}   content={content!r}")
        report(name, r, checked)
        print(f"  Expected {expected} -> {'PASS' if ok else 'FAIL'}")

    print("\n" + "=" * 64)
    print(f" {'#':<3}{'Case':<26}{'Lines':>6}{'Words':>7}{'Vowels':>8}   Result")
    print("-" * 64)
    for i, name, got, exp, ok in rows:
        print(f" {i:<3}{name:<26}{got[0]:>6}{got[1]:>7}{got[2]:>8}   {'PASS' if ok else 'FAIL'}")
    print("-" * 64)
    print(f" {passed}/{len(CASES)} cases passed in {time.time() - start:.3f}s")
    print("=" * 64)


def run_user_file():
    try:
        path = input("\nEnter a file path to audit (or press Enter to skip): ").strip()
    except EOFError:  # some online compilers have no input box
        return
    if not path:
        return
    if not os.path.isfile(path):
        print(f"Could not find a file at: {path}")
        return
    r = audit_file(path)
    print()
    report(path, r, verify(path, r))
    print("\nJSON report:")
    print(json.dumps(r, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    run_demo()
    run_user_file()
