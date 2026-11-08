"""Tests for the calibrated page counter and the fit measurement."""
import unittest

from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, Spacer

from onepager import pages

STYLE = ParagraphStyle("t", fontName="Helvetica", fontSize=9, leading=11)
WORDS = ("This sentence is deliberately long so that a modest number of them "
         "exceed a page together while each fits the frame alone. ")


class CountTests(unittest.TestCase):
    def test_count_is_exact_on_forced_break_fixtures(self):
        """The counter is calibrated, not assumed: 1, 2, 3 and 9 pages."""
        self.assertTrue(pages.calibrate(), "calibration fixtures did not come back exact")

    def test_slash_count_is_not_consulted(self):
        """/Count appears in font Widths arrays; a /Count 35 once read as 35 pages."""
        self.assertEqual(pages.count_pages(b"/Type /Pages<</Count 35>>\n"
                                           b"2 0 obj <</Type /Page>>"), 1)

    def test_pages_tree_node_is_excluded(self):
        self.assertEqual(pages.count_pages(b"1 0 obj <</Type /Pages /Kids []>>"), 0)

    def test_lookahead_does_not_swallow_longer_names(self):
        self.assertEqual(pages.count_pages(b"/Type /PageMode"), 0)

    def test_string_input_is_accepted(self):
        self.assertEqual(pages.count_pages("%PDF-1.4 /Type /Page /Type /Page"), 2)

    def test_empty_bytes_count_zero(self):
        self.assertEqual(pages.count_pages(b""), 0)


class OverflowTests(unittest.TestCase):
    def test_short_story_fits(self):
        story = [Paragraph("one short line", STYLE)]
        over, used, avail, width = pages.overflow(story)
        self.assertLess(over, 0)
        self.assertLess(used, avail)
        # 7.06in of margins, minus the frame's own 6pt padding either side
        self.assertAlmostEqual(width / 72.0, 6.89, places=2)

    def test_long_story_overflows_and_each_paragraph_still_fits_alone(self):
        """The fixture must overflow by SUM, not by one paragraph being too tall:
        a single oversized flowable raises LayoutError and tests the wrong path."""
        story = [Paragraph(WORDS, STYLE) for _ in range(120)]
        over, used, avail, _ = pages.overflow(story)
        self.assertGreater(over, 0)
        for flowable in story:
            self.assertLessEqual(flowable.wrap(avail, avail)[1], avail)

    def test_spacers_are_skipped_not_crashed_on(self):
        story = [Paragraph("text", STYLE), Spacer(1, 12), PageBreak()]
        over, used, avail, _ = pages.overflow(story)
        self.assertGreater(avail, 0)
        self.assertIsInstance(over, float)


if __name__ == "__main__":
    unittest.main()
