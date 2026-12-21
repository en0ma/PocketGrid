import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runtime"))
sys.path.insert(0,str(ROOT/"conformance"))
from foundation import grapheme_clusters,count_graphemes,utf8_count,utf16_count
from foundation import swift_equal,ns_equal,nfc
import compare_foundation

CAPTURE=ROOT/"conformance/reference/captures/50641221348/foundation.json"

class FoundationBehavior(unittest.TestCase):
    def test_capture_rows_exact(self):
        rows=json.loads(CAPTURE.read_text())
        self.assertEqual(compare_foundation.compare(rows),6)

    def test_empty_string(self):
        self.assertEqual(grapheme_clusters(""),[])
        self.assertEqual(count_graphemes(""),0)
        self.assertEqual(utf8_count(""),0)
        self.assertEqual(utf16_count(""),0)
        self.assertTrue(swift_equal("",""))
        self.assertTrue(ns_equal("",""))
        self.assertFalse(swift_equal("","a"))
        self.assertFalse(ns_equal("","a"))

    def test_lone_surrogates_unsupported(self):
        # Native capture has no lone-surrogate observation; handling is
        # documented unsupported (unverified, not passing).
        for fn in (count_graphemes,utf8_count,utf16_count,nfc,swift_equal,ns_equal):
            with self.assertRaises(ValueError) as cm:
                fn("\ud800") if fn is not swift_equal and fn is not ns_equal else fn("\ud800","a")
            self.assertIn("lone surrogate",str(cm.exception))
        with self.assertRaises(ValueError):
            swift_equal("a","\udfff")
        with self.assertRaises(ValueError):
            ns_equal("\ud83d","x")

    def test_combining_cluster(self):
        self.assertEqual(grapheme_clusters("e\u0301"),["e\u0301"])
        self.assertEqual(count_graphemes("e\u0301"),1)

    def test_zwj_family_single_cluster(self):
        fam="\U0001F468\u200d\U0001F469\u200d\U0001F467\u200d\U0001F466"
        self.assertEqual(grapheme_clusters(fam),[fam])
        self.assertEqual(count_graphemes(fam),1)

    def test_regional_indicator_pairing(self):
        # Inferred approximation (UAX #29 GB12/GB13), unobserved in capture.
        self.assertEqual(count_graphemes("\U0001F1FA\U0001F1F8"),1)
        self.assertEqual(count_graphemes("\U0001F1FA\U0001F1F8\U0001F1EB\U0001F1F7"),2)

    def test_crlf_single_cluster(self):
        self.assertEqual(grapheme_clusters("\r\n"),["\r\n"])
        self.assertEqual(count_graphemes("\r\r"),2)

    def test_control_breaks(self):
        self.assertEqual(count_graphemes("\x01a"),2)

    def test_zwnj_attaches_left(self):
        self.assertEqual(grapheme_clusters("a\u200cb"),["a\u200c","b"])

    def test_prepend_no_break(self):
        self.assertEqual(count_graphemes("\u06001"),1)

    def test_spacingmark_attaches(self):
        self.assertEqual(count_graphemes("\u0915\u093e"),1)

    def test_hangul_canonical_equality(self):
        self.assertTrue(swift_equal("\u1100\u1161","\uac00"))
        self.assertFalse(ns_equal("\u1100\u1161","\uac00"))

    def test_compatibility_not_canonical(self):
        self.assertFalse(swift_equal("\ufb01","fi"))
        self.assertFalse(ns_equal("\ufb01","fi"))

    def test_ns_literal_same(self):
        self.assertTrue(ns_equal("\u00e9","\u00e9"))
        self.assertTrue(ns_equal("\U0001F600","\U0001F600"))

    def test_utf_units(self):
        self.assertEqual(utf8_count("\U0001F600"),4)
        self.assertEqual(utf16_count("\U0001F600"),2)
        self.assertEqual(utf16_count("\u00e9"),1)
        self.assertEqual(utf8_count("\u00e9"),2)