"""The History and Paste tabs on a phone, read from the page's files: the explanation folds so the map, filters and
text box come first; the History list is cards with a sort menu; a paste is still said to stay in the browser."""
import pathlib
import re
import unittest

SRC = pathlib.Path(__file__).resolve().parents[1] / "site_src"
HTML = (SRC / "index.html").read_text(encoding="utf-8")
JS = (SRC / "history.js").read_text(encoding="utf-8")
CSS = (SRC / "style.css").read_text(encoding="utf-8")


def section(start, end):
    return HTML[HTML.index(start):HTML.index(end, HTML.index(start))]


class History(unittest.TestCase):
    def test_the_explanation_is_folded_before_the_map(self):
        head = section('<div class="h-head">', 'class="h-actions"')
        self.assertIn('<details class="about small" id="h-how">', head)
        self.assertIn("<summary>What is this list?</summary>", head)
        self.assertIn('id="h-about"', head)
        self.assertEqual(head.count("<details"), head.count("</details>"))
        self.assertLess(HTML.index('id="h-how"'), HTML.index('id="hmap"'))

    def test_a_sort_menu_stands_in_for_the_headings(self):
        self.assertLess(HTML.index('id="h-sort"'), HTML.index('id="h-list"'))
        self.assertIn('id="h-dir"', HTML)
        self.assertIn("function sortBar()", JS)
        self.assertIn("COLS.forEach((c) => s.add(new Option(c.label, c.k)))", JS)
        self.assertIn("sortBar();", JS)

    def test_each_value_carries_its_column_name(self):
        self.assertIn("row.children[i].dataset.label = c.label", JS)

    def test_the_list_is_cards_under_600_px(self):
        block = CSS[CSS.index(".h-sortbar { display: none;"):]
        self.assertIn("@media (max-width: 599px)", block)
        for rule in (".h-table thead { display: none; }", "content: attr(data-label)", ".h-listwrap { max-height: none;"):
            self.assertIn(rule, block)
        self.assertRegex(block, r"\.h-sortbar \{ display: flex;")


class Paste(unittest.TestCase):
    def test_the_privacy_line_stays_open_and_the_rest_folds(self):
        card = section('<h2 id="paste-h">', 'id="paste-text"')
        before = card[:card.index('id="paste-how"')]
        self.assertIn("nothing you paste leaves this page", re.sub(r"\s+", " ", before))
        self.assertIn("<summary>How pasting works</summary>", card)
        self.assertIn("listed, not guessed", re.sub(r"\s+", " ", card[card.index('id="paste-how"'):]))

    def test_the_layer_controls_fold_away_on_a_phone_and_the_key_stays(self):
        block = CSS[CSS.rindex("@media (max-width: 599px)"):]
        self.assertIn('body[data-tab="paste"] #layers', block)
        self.assertNotIn(".map-key", block)


if __name__ == "__main__":
    unittest.main()

