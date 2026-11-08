"""Tests for the claim sweep, the collector, and the re-find gate."""
import unittest

from reportlab.platypus import Paragraph, Table

from onepager import guard, spec as spec_mod

STYLES = spec_mod.styles()
LONG = ("A sentence of ordinary copy that carries no banned claim at all and exists "
        "only so the text floor is cleared. ") * 12


class CollectorTests(unittest.TestCase):
    def test_descends_into_table_cells(self):
        """Table._cellvalues is a flat list, not a matrix. A collector that walks it
        as rows returns nothing, and the sweep then passes on text it never saw."""
        table = Table([[Paragraph("CELL-MARKER-9f", STYLES["cell"])]])
        self.assertEqual(guard.authored_text([table]), "CELL-MARKER-9f")

    def test_collects_top_level_paragraphs(self):
        self.assertEqual(guard.authored_text([Paragraph("plain", STYLES["body"])]), "plain")

    def test_empty_story_collects_nothing(self):
        self.assertEqual(guard.authored_text([]), "")

    def test_multi_cell_table_is_fully_collected(self):
        table = Table([[Paragraph("left", STYLES["cell"]), Paragraph("right", STYLES["cell"])]])
        collected = guard.authored_text([table])
        self.assertIn("left", collected)
        self.assertIn("right", collected)


class SweepTests(unittest.TestCase):
    BANNED = [(r"guaranteed\s+delivery", "nothing supports a guarantee")]

    def test_catches_a_banned_claim(self):
        with self.assertRaises(guard.BannedClaim) as ctx:
            guard.sweep(LONG + " guaranteed delivery ", self.BANNED)
        self.assertIn("nothing supports a guarantee", str(ctx.exception))

    def test_clean_copy_passes(self):
        guard.sweep(LONG, self.BANNED)  # must not raise

    def test_vacuous_check_refuses_to_judge_nothing(self):
        """An empty string contains no banned words, so a sweep over nothing would
        report a clean bill it has not earned."""
        with self.assertRaises(guard.VacuousCheckError):
            guard.sweep("", self.BANNED)
        with self.assertRaises(guard.VacuousCheckError):
            guard.sweep("too short", self.BANNED)

    def test_tags_are_stripped_before_matching(self):
        with self.assertRaises(guard.BannedClaim):
            guard.sweep(LONG + " <b>guaranteed</b> delivery", self.BANNED)

    def test_case_is_ignored(self):
        with self.assertRaises(guard.BannedClaim):
            guard.sweep(LONG + " GUARANTEED DELIVERY", self.BANNED)

    def test_empty_rule_set_passes(self):
        guard.sweep(LONG, [])


class RequireTests(unittest.TestCase):
    def test_missing_figure_raises_with_the_list(self):
        with self.assertRaises(guard.MissingFigure) as ctx:
            guard.require(LONG, ["six weeks", "rate limits"])
        self.assertEqual(ctx.exception.missing, ["six weeks", "rate limits"])

    def test_present_figures_pass(self):
        guard.require(LONG + " six weeks and rate limits", ["six weeks", "rate limits"])

    def test_presence_cannot_be_asserted_over_nothing(self):
        with self.assertRaises(guard.VacuousCheckError):
            guard.require("", ["anything"])

    def test_matching_is_case_insensitive(self):
        guard.require(LONG + " Six Weeks", ["six weeks"])


class AgreementTests(unittest.TestCase):
    SOURCE = " ".join(f"segment number {i} says something distinctive about topic {i}"
                      for i in range(20))
    SEGMENTS = [{"text": f"segment number {i} says something distinctive about topic {i}"}
                for i in range(20)]

    def test_matching_record_scores_high(self):
        self.assertGreaterEqual(guard.agreement(self.SOURCE, self.SEGMENTS), 0.9)

    def test_unrelated_record_raises(self):
        unrelated = [{"text": "an entirely different sentence about a different session"}
                     for _ in range(20)]
        with self.assertRaises(guard.AgreementFailure):
            guard.agreement(self.SOURCE, unrelated)

    def test_too_few_comparable_segments_raises(self):
        with self.assertRaises(guard.VacuousCheckError):
            guard.agreement(self.SOURCE, [{"text": "x"}])

    def test_plain_strings_are_accepted(self):
        self.assertGreaterEqual(guard.agreement(self.SOURCE, self.SEGMENTS[:10]), 0.9)


if __name__ == "__main__":
    unittest.main()
