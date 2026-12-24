"""Make references/osric/book.json from the OSRIC PDF: the text of each page, and a lookup list read from the book's
own index, index of tables and contents lists (every spell, monster and magic item with its page).

    python3 tools/make_rulebook.py

Needs pdftotext (poppler-utils). Run it only when the PDF changes; the chat reads book.json and never the PDF.
Page numbers are the book's printed numbers (the PDF has 12 more pages in front).
"""
import json
import re
from collections import Counter
import subprocess
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
FOLDER = HOME / "references" / "osric"
PDF = FOLDER / "osric_core_rules.pdf"
OUT = FOLDER / "book.json"
OFFSET = 12                     # PDF page = printed page + OFFSET
CONTENTS = range(5, 11)         # PDF pages with the contents and the lists of spells, monsters and magic items
INDEX = range(405, 413)         # PDF pages with the index and the index of tables
PAGES = re.compile(r"\s((?:[ivx]+|\d+(?:\s*-\s*\d+)?)(?:\s*,\s*(?:[ivx]+|\d+(?:\s*-\s*\d+)?))*)\s*,?\s*$")


def text(first, last=None, layout=False):
    return subprocess.run(["pdftotext", *(["-layout"] if layout else []), "-f", str(first), "-l", str(last or first), str(PDF), "-"],
                          capture_output=True, text=True, check=True).stdout


def is_row(line):
    """A table row as printed: four or more cells apart, mostly short, some of them numbers."""
    cells = [c for c in re.split(r"\s{2,}", line.strip()) if c]
    short = sum(len(c) <= 12 for c in cells)
    numbers = sum(bool(re.fullmatch(r"[-–+\d/.%×x:]+|[TD]|\d+\s*-\s*\d+", c)) for c in cells)
    return len(cells) >= 4 and short >= len(cells) * 0.6 and numbers >= 2


def cells(line):
    return [c for c in re.split(r"\s{2,}", line.strip()) if c]


def labelled(block):
    """One table as text an AI can't misread: each row names its columns ("Example: Skeleton; 3: 4; 4: T"), using the
    first line whose cells match the rows' as the column names. Rows that don't match are kept with | between cells."""
    split = [cells(l) for l in block]
    counts = Counter(len(c) for c in split if len(c) >= 4)
    width = counts.most_common(1)[0][0] if counts else 0
    head = next((i for i, c in enumerate(split) if len(c) == width), None)
    out = []
    for i, (line, c) in enumerate(zip(block, split)):
        if head is not None and i > head and len(c) == width:
            out.append("; ".join(f"{name}: {value}" for name, value in zip(split[head], c)))
        else:
            out.append(" | ".join(c))
    return out


def tables(layout_text):
    """The page's tables row by row, each with the line or two printed above it (the column names)."""
    lines, blocks, last = layout_text.splitlines(), [], -10
    for i, line in enumerate(lines):
        if is_row(line):
            if i > last + 1:
                blocks.append([l for l in lines[max(0, i - 2):i] if l.strip()])
            blocks[-1].append(line)
            last = i
    return "\n\n".join("\n".join(labelled(b)) for b in blocks).strip()


def page_text(pdf_page):
    """The page in reading order (columns one after the other). Tables come out of that one column at a time, which
    can't be read, so each run of such short lines is replaced by a note, and the tables are added row by row."""
    words = re.sub(r"\n{3,}", "\n\n", text(pdf_page).replace("\ufeff", "").replace("\f", "")).strip()
    rows = tables(text(pdf_page, layout=True).replace("\ufeff", "").replace("\f", ""))
    if not rows:
        return words
    kept, run = [], []
    for line in words.splitlines() + [None]:
        if line is not None and (len(line.strip()) <= 12 or not line.strip()):
            run.append(line)
            continue
        if sum(bool(l.strip()) for l in run) >= 6:
            kept.append("[a table: see \"Tables on this page\" below]")
        else:
            kept += run
        run = []
        if line is not None:
            kept.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip() + "\n\n### Tables on this page, row by row\n\n" + rows


def numbers(found):
    """'iii, 3-8, 28' as printed page numbers [3, 4, 5, 6, 7, 8, 28]. Roman numbers (the contents) are left out."""
    pages = []
    for part in found.split(","):
        part = part.strip()
        if re.fullmatch(r"\d+\s*-\s*\d+", part):
            a, b = (int(x) for x in part.split("-"))
            pages += list(range(a, min(b, a + 15) + 1))
        elif part.isdigit():
            pages.append(int(part))
    return [p for p in pages if 1 <= p <= 400]


def clean(line):
    return re.sub(r"[\ufeff\t]", " ", line).strip()


def read_contents():
    entries = []
    for page in CONTENTS:
        for line in text(page).splitlines():
            m = re.match(r"^(.+?)\s*(?:\.\s*){2,}\s*(\d+)\s*$", clean(line))
            if m:
                entries.append({"term": m.group(1).strip(" .*"), "pages": [int(m.group(2))]})
    return entries


def read_index():
    """The index and the index of tables. In the index of tables a line without page numbers is a heading for the
    lines under it (Cleric, then Saving Throw 12, 377)."""
    entries, headings, waiting, tables = [], [], "", False
    for page in INDEX:
        for line in text(page).splitlines():
            line = clean(line)
            if not line or line.isdigit() or line.startswith("See also") or re.fullmatch(r"[A-Z]", line):
                continue
            if line == "INDEX OF TABLES":
                tables, headings = True, []
                continue
            if line == "INDEX":
                continue
            if re.match(r"^[\divx]+(\s*-\s*\d+)?\s*(,|$)", line) and entries:        # more pages of the entry above
                entries[-1]["pages"] += numbers(line)
                continue
            m = PAGES.search(" " + line)
            if not m or not re.search(r"\d|\b[ivx]+\b", m.group(1)) or m.start() == 0:
                if tables:
                    headings = [line]
                else:
                    waiting = (waiting + " " + line).strip()
                continue
            term = (waiting + " " + line[:m.start() - 1]).strip(" ,")
            waiting = ""
            entries.append({"term": term, "pages": numbers(m.group(1)), **({"under": " ".join(headings)} if tables and headings else {})})
    return [e for e in entries if e["pages"]]


def main():
    if not PDF.exists():
        sys.exit(f"No {PDF}")
    pages = {}
    total = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(PDF)], capture_output=True, text=True).stdout).group(1))
    for pdf_page in range(OFFSET + 1, total + 1):
        pages[str(pdf_page - OFFSET)] = page_text(pdf_page)
    index = read_index() + read_contents()
    OUT.write_text(json.dumps({"title": "OSRIC", "pdf": PDF.name, "offset": OFFSET, "index": index, "pages": pages},
                              ensure_ascii=False))
    print(f"{OUT}: {len(pages)} pages, {len(index)} index entries, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
