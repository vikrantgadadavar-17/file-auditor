#!/usr/bin/env python3
"""
File Line, Word & Vowel Auditor
--------------------------------
Counts lines, words and vowels in any text file (or stdin).

Edge cases handled correctly:
  * empty file                      -> 0 lines, 0 words, 0 vowels
  * no trailing newline             -> last line still counted
  * trailing newline                -> NOT counted as an extra line
  * consecutive spaces / tabs       -> never create phantom words
  * Windows (\\r\\n) and old Mac (\\r) -> one line break each
  * huge files                      -> streamed line by line (constant memory)
  * bad bytes / binary junk         -> decoded with replacement, no crash

Usage:
  python file_auditor.py notes.txt
  python file_auditor.py a.txt b.txt --top 10
  cat notes.txt | python file_auditor.py -
  python file_auditor.py notes.txt --json
  python file_auditor.py --selftest
"""
import argparse
import io
import json
import string
import sys
from collections import Counter

VOWELS = "aeiou"
STRIP = string.punctuation + "“”‘’—–…"


def audit(stream, top_n=5):
    """Audit any iterable of text lines. Returns a dict of statistics."""
    lines = words = chars = 0
    vowels = Counter({v: 0 for v in VOWELS})
    freq = Counter()
    longest_line = {"length": 0, "line_no": 0}
    longest_word = ""

    # Iterating a file yields one item per line, including a final line that
    # has no trailing "\n", and yields nothing at all for an empty file.
    # That is exactly the behaviour the twist asks for.
    for line_no, line in enumerate(stream, start=1):
        lines += 1
        text = line.rstrip("\r\n")
        chars += len(text)
        if len(text) > longest_line["length"]:
            longest_line = {"length": len(text), "line_no": line_no}

        tokens = line.split()  # splits on ANY run of spaces/tabs/etc.
        words += len(tokens)

        lowered = line.lower()
        for v in VOWELS:
            vowels[v] += lowered.count(v)

        for tok in tokens:
            clean = tok.strip(STRIP).lower()
            if clean:
                freq[clean] += 1
                if len(clean) > len(longest_word):
                    longest_word = clean

    total_vowels = sum(vowels.values())
    return {
        "lines": lines,
        "words": words,
        "vowels": total_vowels,
        "characters": chars,
        "vowel_breakdown": dict(vowels),
        "avg_word_length": round(
            sum(len(w) * c for w, c in freq.items()) / max(sum(freq.values()), 1), 2
        ),
        "avg_words_per_line": round(words / lines, 2) if lines else 0,
        "longest_line": longest_line,
        "longest_word": longest_word,
        "unique_words": len(freq),
        "top_words": freq.most_common(top_n),
        "reading_time_min": round(words / 200, 2),  # ~200 wpm
    }


def open_source(path):
    if path == "-":
        return sys.stdin
    # newline="" keeps \r\n / \r intact so Python splits lines itself;
    # errors="replace" means a stray bad byte never crashes the run.
    return open(path, "r", encoding="utf-8", errors="replace", newline="")


def bar(value, maximum, width=24):
    filled = int(round(width * value / maximum)) if maximum else 0
    return "█" * filled + "░" * (width - filled)


def render(name, r):
    out = []
    out.append(f"\n┌─ AUDIT: {name}")
    out.append(f"│  Lines : {r['lines']}")
    out.append(f"│  Words : {r['words']}")
    out.append(f"│  Vowels: {r['vowels']}")
    out.append(f"│  Chars : {r['characters']}  (excluding line breaks)")
    if r["lines"] == 0:
        out.append("│  (file is empty)")
        out.append("└" + "─" * 40)
        return "\n".join(out)

    out.append("│")
    out.append("│  Vowel breakdown")
    mx = max(r["vowel_breakdown"].values()) or 1
    for v, c in r["vowel_breakdown"].items():
        pct = (c / r["vowels"] * 100) if r["vowels"] else 0
        out.append(f"│   {v.upper()} {bar(c, mx)} {c:>6} ({pct:4.1f}%)")

    out.append("│")
    out.append(f"│  Avg word length   : {r['avg_word_length']}")
    out.append(f"│  Avg words / line  : {r['avg_words_per_line']}")
    out.append(f"│  Unique words      : {r['unique_words']}")
    out.append(f"│  Longest word      : {r['longest_word']}")
    ll = r["longest_line"]
    out.append(f"│  Longest line      : {ll['length']} chars (line {ll['line_no']})")
    out.append(f"│  Est. reading time : {r['reading_time_min']} min")
    if r["top_words"]:
        out.append("│")
        out.append("│  Top words")
        mx = r["top_words"][0][1]
        for w, c in r["top_words"]:
            out.append(f"│   {w:<14}{bar(c, mx, 16)} {c}")
    out.append("└" + "─" * 40)
    return "\n".join(out)


def selftest():
    cases = [
        ("empty file", "", (0, 0, 0)),
        ("no trailing newline", "hello world", (1, 2, 3)),
        ("with trailing newline", "hello world\n", (1, 2, 3)),
        ("only a newline", "\n", (1, 0, 0)),
        ("blank lines count", "a\n\n\nb", (4, 2, 1)),
        ("spaces and tabs", "  a \t\t b   c  \n", (1, 3, 1)),
        ("uppercase vowels", "AEIOU aeiou", (1, 2, 10)),
        ("windows line ends", "one\r\ntwo\r\n", (2, 2, 3)),
        ("no vowels", "rhythm myth", (1, 2, 0)),
        ("whitespace only", "   \t  \n   ", (2, 0, 0)),
    ]
    failed = 0
    for name, text, (el, ew, ev) in cases:
        r = audit(io.StringIO(text, newline=""))
        got = (r["lines"], r["words"], r["vowels"])
        ok = got == (el, ew, ev)
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name:<24} expected={(el, ew, ev)} got={got}")
    print("\nAll tests passed." if not failed else f"\n{failed} test(s) failed.")
    return 1 if failed else 0


def main():
    p = argparse.ArgumentParser(description="File Line, Word & Vowel Auditor")
    p.add_argument("files", nargs="*", help="file(s) to audit, or - for stdin")
    p.add_argument("--top", type=int, default=5, help="how many top words to show")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--selftest", action="store_true", help="run built-in edge-case tests")
    args = p.parse_args()

    if args.selftest:
        sys.exit(selftest())
    if not args.files:
        p.print_help()
        sys.exit(2)

    results, code = {}, 0
    for path in args.files:
        try:
            with open_source(path) as f:
                results[path] = audit(f, args.top)
        except FileNotFoundError:
            print(f"error: '{path}' not found", file=sys.stderr)
            code = 1
        except IsADirectoryError:
            print(f"error: '{path}' is a directory", file=sys.stderr)
            code = 1
        except PermissionError:
            print(f"error: no permission to read '{path}'", file=sys.stderr)
            code = 1

    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for name, r in results.items():
            print(render(name, r))
        if len(results) > 1:
            t = lambda k: sum(r[k] for r in results.values())
            print(f"\nTOTAL across {len(results)} files: "
                  f"{t('lines')} lines, {t('words')} words, {t('vowels')} vowels")
    sys.exit(code)


if __name__ == "__main__":
    main()
