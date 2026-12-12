"""
Web app for the File Line, Word & Vowel Auditor.
Run:  streamlit run app.py
It reuses audit() from file_auditor.py, so the counting logic lives in one place.
"""
import io
import json

import pandas as pd
import streamlit as st

from file_auditor import audit

st.set_page_config(page_title="File Auditor", page_icon="📝", layout="wide")

st.title("📝 File Line, Word & Vowel Auditor")
st.caption("Counts lines, words and vowels. Handles empty files, missing trailing "
           "newlines, and messy spaces and tabs.")

EDGE_CASES = {
    "Empty file": "",
    "No Enter at the end": "This line has no newline at the end",
    "Enter at the end": "This line ends with a newline\n",
    "Only a newline": "\n",
    "Messy spaces and tabs": "  lots   of \t\t spaces   and\ttabs  \n",
    "Blank lines in between": "first\n\n\nlast",
    "Windows line endings": "one\r\ntwo\r\nthree\r\n",
    "Only whitespace": "   \t  \n   ",
}

with st.sidebar:
    st.header("Settings")
    mode = st.radio("Input", ["Upload a file", "Paste text", "Edge-case demo"])
    top_n = st.slider("Top words to show", 3, 20, 5)

text, name = None, None

if mode == "Upload a file":
    up = st.file_uploader("Drop a text file here",
                          type=["txt", "md", "csv", "log", "py", "json", "html"])
    if up is not None:
        text = up.getvalue().decode("utf-8", errors="replace")
        name = up.name
elif mode == "Paste text":
    pasted = st.text_area("Paste your text", height=200)
    if pasted:
        text, name = pasted, "pasted text"
else:
    choice = st.selectbox("Pick a tricky case", list(EDGE_CASES))
    text, name = EDGE_CASES[choice], choice
    st.code(repr(text), language="python")
    st.caption("The raw text above shows exactly what is being audited.")

# An empty upload is valid input, so check for None, not for falsy text.
if text is not None:
    # newline="" keeps \r\n intact so lines are split exactly as in the CLI.
    r = audit(io.StringIO(text, newline=""), top_n)

    st.subheader(f"Results for: {name}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Lines", r["lines"])
    c2.metric("Words", r["words"])
    c3.metric("Vowels", r["vowels"])
    c4.metric("Characters", r["characters"])

    if r["lines"] == 0:
        st.info("The file is empty, so every count is 0.")
    else:
        left, right = st.columns(2)
        with left:
            st.markdown("**Vowel breakdown**")
            vdf = pd.DataFrame({"vowel": [v.upper() for v in r["vowel_breakdown"]],
                                "count": list(r["vowel_breakdown"].values())})
            st.bar_chart(vdf, x="vowel", y="count")
        with right:
            st.markdown("**Top words**")
            if r["top_words"]:
                wdf = pd.DataFrame(r["top_words"], columns=["word", "count"])
                st.bar_chart(wdf, x="word", y="count")
            else:
                st.write("No words found.")

        st.markdown("**More stats**")
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Unique words", r["unique_words"])
        s2.metric("Avg word length", r["avg_word_length"])
        s3.metric("Longest word", r["longest_word"] or "-")
        s4.metric("Reading time (min)", r["reading_time_min"])
        st.caption(f"Longest line: {r['longest_line']['length']} characters "
                   f"(line {r['longest_line']['line_no']}) · "
                   f"Average words per line: {r['avg_words_per_line']}")

    st.download_button("⬇ Download JSON report",
                       json.dumps(r, indent=2, ensure_ascii=False),
                       file_name="audit_report.json", mime="application/json")
else:
    st.info("Upload a file, paste some text, or try the edge-case demo in the sidebar.")
