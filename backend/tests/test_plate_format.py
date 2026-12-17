"""Run from backend/:  python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lpr"))

from plate_format import format_display, normalize_plate  # noqa: E402


class IndianPlates(unittest.TestCase):
    def test_standard_bangalore_plate(self):
        self.assertEqual(normalize_plate("KA01AB1234"), ("KA01AB1234", "IN"))

    def test_spaces_and_punctuation_removed(self):
        self.assertEqual(normalize_plate("ka 05 mn-4321."), ("KA05MN4321", "IN"))

    def test_single_letter_series(self):
        self.assertEqual(normalize_plate("KA05M1234"), ("KA05M1234", "IN"))

    def test_three_letter_series(self):
        self.assertEqual(normalize_plate("DL3CAB1234"), ("DL3CAB1234", "IN"))

    def test_no_series(self):
        self.assertEqual(normalize_plate("KA011234"), ("KA011234", "IN"))

    def test_ocr_digit_letter_mixups_corrected(self):
        # 0->O in letters, O->0 / B->8 / S->5 in digits
        self.assertEqual(normalize_plate("K4O1AB12B4"), ("KA01AB1284", "IN"))
        self.assertEqual(normalize_plate("KA51MBS678"), ("KA51MB5678", "IN"))

    def test_unknown_state_code_rejected(self):
        self.assertEqual(normalize_plate("ZZ01AB1234"), (None, None))

    def test_bh_series(self):
        self.assertEqual(normalize_plate("22BH1234AB"), ("22BH1234AB", "IN-BH"))
        self.assertEqual(normalize_plate("228H1234A"), ("22BH1234A", "IN-BH"))


class UkPlates(unittest.TestCase):
    def test_uk_plate_still_supported(self):
        self.assertEqual(normalize_plate("NA13NRU"), ("NA13NRU", "UK"))

    def test_uk_plate_with_indian_looking_prefix_stays_uk(self):
        # Fewest corrections wins: reading this as Indian would need U->0
        self.assertEqual(normalize_plate("KA13NRU"), ("KA13NRU", "UK"))


class Junk(unittest.TestCase):
    def test_rejects_noise(self):
        for text in ("", "ABC", "HELLOWORLD", "12345678", "F44CQ"):
            self.assertEqual(normalize_plate(text), (None, None), text)


class Display(unittest.TestCase):
    def test_spacing(self):
        self.assertEqual(format_display("KA01AB1234", "IN"), "KA 01 AB 1234")
        self.assertEqual(format_display("KA011234", "IN"), "KA 01 1234")
        self.assertEqual(format_display("22BH1234AB", "IN-BH"), "22 BH 1234 AB")
        self.assertEqual(format_display("NA13NRU", "UK"), "NA13 NRU")


if __name__ == "__main__":
    unittest.main()
