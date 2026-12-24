"""Finding rule book pages with the book's own index (references/osric/book.json, made by tools/make_rulebook.py)."""
import sys
import unittest
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HOME))
import chat_tab as C  # noqa: E402
import rulebook  # noqa: E402

BOOK = rulebook.book()


@unittest.skipUnless(BOOK, "no book.json")
class LookUp(unittest.TestCase):
    def test_the_book_was_read(self):
        self.assertEqual(len(BOOK.pages), 400)
        self.assertGreater(len(BOOK.index), 1500)
        self.assertIn("129", BOOK.pages[129][:300])          # printed page numbers, not the PDF's

    def test_questions_find_their_pages(self):
        for question, page in [("How much damage does fireball do?", 82),
                               ("What are an ogre's hit dice?", 208),
                               ("How does turning undead work for a level 3 cleric?", 129),
                               ("What is the saving throw table for a cleric?", 12),
                               ("How does surprise work?", 126),
                               ("What happens when you fall 30 feet?", 124),
                               ("How does morale work?", 130)]:
            with self.subTest(question):
                pages, found = BOOK.look_up(question)
                self.assertIn(page, pages)
                self.assertLessEqual(len(pages), rulebook.MOST_PAGES)
                self.assertTrue(found)

    def test_rare_words_beat_common_ones(self):
        self.assertEqual(BOOK.look_up("What are an ogre's hit dice?")[1], "Ogre")

    def test_nothing_in_the_index_falls_back_to_words(self):
        pages, found = BOOK.look_up("zxqv grapple wrestling")
        self.assertEqual(found, "")
        self.assertTrue(pages)
        self.assertEqual(BOOK.look_up("the and of"), ([], ""))

    def test_pages_go_only_with_the_newest_question(self):
        asked = {"role": "user", "content": "How does fireball work?", "book": {"pages": [82], "found": "Fireball"}}
        newest = C.for_ollama(asked, newest=True)["content"]
        self.assertIn("## Page 82", newest)
        self.assertTrue(newest.endswith("How does fireball work?"))
        self.assertEqual(C.for_ollama(asked)["content"], "How does fireball work?")
        ready, _ = C.fit([asked, {"role": "assistant", "content": "Page 82 says..."}, dict(asked)], 32768)
        self.assertNotIn("## Page 82", ready[0]["content"])
        self.assertIn("## Page 82", ready[2]["content"])


if __name__ == "__main__":
    unittest.main()
