"""Find the rule book pages that answer a question, using the book's own index (made by tools/make_rulebook.py).

No AI and no tkinter: the chat sends the AI only the few pages found here, with the question.
"""
import json
import math
import re
from collections import Counter
from pathlib import Path

HOME = Path(__file__).resolve().parent
BOOK = HOME / "references" / "osric" / "book.json"
MOST_PAGES = 4
MOST_CHARACTERS = 24_000                 # all pages together, so they fit in the AI's memory with the chat
COMMON = set("""a an the of and or to for in on at by with from as is are was be been do does did done how what which who whom
why when where can could would should will shall may might must i me my we our you your it its this that these those there
their they them he she his her if then than so not no yes about into out up down over under any some all each every more most
much many get gets got make makes use used using work works rule rules table tables page pages book osric game say says tell
please explain mean means like just also only one""".split())


def stem(word):
    word = word.lower().replace("’", "'")
    word = re.sub(r"'s$", "", word)
    for end in ("ing", "ies", "es", "ed", "s"):
        if len(word) > len(end) + 3 and word.endswith(end):
            return word[:-len(end)] + ("y" if end == "ies" else "")
    return word


def words(text):
    """The words that matter in a text, stemmed: "Turning the Undead" -> {"turn", "undead"}."""
    return {stem(w) for w in re.findall(r"[A-Za-zÀ-ÿ']+", text) if w.lower() not in COMMON and len(w) > 1}


class Book:
    def __init__(self, path=BOOK):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.title, self.pdf, self.offset = data["title"], data.get("pdf", ""), data.get("offset", 0)
        self.pages = {int(n): text for n, text in data["pages"].items()}
        self.index = [(words(e["term"]), words(e.get("under", "")), e["term"], e.get("under", ""), e["pages"])
                      for e in data["index"]]
        self.index = [e for e in self.index if e[0] and e[4]]
        self.page_words = {p: Counter(map(stem, re.findall(r"[A-Za-z']+", text))) for p, text in self.pages.items()}
        seen = Counter(w for counted in self.page_words.values() for w in counted)
        self.rarity = {w: math.log(len(self.pages) / n) for w, n in seen.items()}

    def rare(self, found):
        return sum(self.rarity.get(w, 3.0) for w in found)

    def entries(self, question):
        """Index entries the question asks about, best first: [(score, entry)]. An entry counts when all its own
        words are in the question (or most of them, for long ones). Rare words count for more than common ones
        ("ogre" more than "hit"), and words of its heading make it score higher."""
        asked = words(question)
        found = []
        for own, under, term, heading, pages in self.index:
            hit = own & asked
            if len(hit) == len(own) or (len(own) >= 3 and len(hit) >= len(own) * 2 / 3):
                found.append((self.rare(hit) + self.rare(under & asked), (term, heading, pages)))
        found.sort(key=lambda f: -f[0])
        best = found[0][0] if found else 0
        return [f for f in found if f[0] >= best * 0.6][:12]

    def word_scores(self, question):
        """How well each page matches the question's words, by how often they appear there and how rare they are."""
        asked = words(question)
        return {page: sum(self.rarity.get(w, 0) * (1 + math.log(counted[w])) for w in asked if counted[w])
                for page, counted in self.page_words.items()}

    def look_up(self, question):
        """The pages to read for this question: (page numbers, what was found in the index, or "" for a word search)."""
        found, plain = self.entries(question), self.word_scores(question)
        most = max(plain.values(), default=0) or 1
        score = Counter()
        for points, (_, _, pages) in found:              # the index says where; the words say which of those pages first
            for page in pages:
                if page in self.pages:
                    score[page] += points / math.sqrt(len(pages)) * (1 + 2 * plain[page] / most)
        reason = ", ".join(dict.fromkeys(f"{h + ': ' if h else ''}{t}" for _, (t, h, _) in found[:4]))
        order = [p for p, points in score.most_common() if points > 0][:MOST_PAGES - 1 if found else 0]
        order += [p for p, points in sorted(plain.items(), key=lambda x: -x[1]) if points > 0 and p not in order]
        chosen, size = [], 0                             # one page (or all, with nothing in the index) from the words alone
        for page in order:
            if len(chosen) == MOST_PAGES:
                break
            if size + len(self.pages[page]) > MOST_CHARACTERS and chosen:
                continue
            chosen.append(page)
            size += len(self.pages[page])
        return sorted(chosen), reason

    def text_for(self, pages):
        return "\n\n".join(f"## Page {p}\n\n{self.pages[p]}" for p in pages)


_book = {}


def book(path=BOOK):
    """The book, read once; None when there is no book file."""
    path = Path(path)
    if path not in _book:
        _book[path] = Book(path) if path.exists() else None
    return _book[path]
