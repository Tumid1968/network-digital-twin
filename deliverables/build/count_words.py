"""Word count of the report's MAIN TEXT, from deliverables/build/report_source.md.

Convention (stated in the report handover and in deliverables/README.md):
  counted     : body paragraphs and bullet items of sections 1 to 7;
  not counted : title page, abstract, section headings, equations, tables, figure and table
                captions, references and appendix.
A word is a whitespace-separated token containing at least one letter or digit, after the
inline markup (**bold**, *italic*) is removed. "M/G/1" or "0.82" count as one word each.

Usage: python deliverables/build/count_words.py
"""

import re
from pathlib import Path

SRC = Path(__file__).resolve().parent / "report_source.md"


def main_text_blocks(text):
    blocks, in_main = [], False
    for line in text.splitlines():
        if line.startswith("# 1."):
            in_main = True
        if line.startswith("::refs") or line.startswith("::appendix"):
            in_main = False
        if not in_main or not line.strip():
            continue
        if line.startswith("#") or line.startswith("::") or line.startswith("|"):
            continue                         # headings, equations, figures, tables, captions
        blocks.append(line[2:] if line.startswith("- ") else line)
    return blocks


def count(lines):
    words = 0
    for line in lines:
        line = line.replace("**", "").replace("*", " ")
        words += sum(1 for tok in line.split() if re.search(r"[A-Za-z0-9]", tok))
    return words


if __name__ == "__main__":
    text = SRC.read_text(encoding="utf-8")
    total = count(main_text_blocks(text))
    per_section, current = {}, None
    for line in text.splitlines():
        if line.startswith("# "):
            current = line[2:]
            per_section[current] = []
        elif line.startswith("::refs"):
            current = None
        elif current and line.strip() and not line.startswith(("#", "::", "|")):
            per_section[current].append(line[2:] if line.startswith("- ") else line)
    for name, lines in per_section.items():
        print(f"{count(lines):5d}  {name}")
    abstract = next(l for l in text.splitlines()[1:3] if l.strip())
    print(f"main text (sections 1-7): {total} words; abstract (not counted): {count([abstract])} words")
