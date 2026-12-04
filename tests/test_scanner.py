import unittest
from datetime import date

from jambooker import state
from jambooker.config import Wanted
from jambooker.models import Slot
from jambooker.notifiers import format_lines
from jambooker.notifiers.whatsapp_cloud import WhatsAppCloudNotifier
from jambooker.sources import groove, meteor

W = Wanted()
TODAY = date(2026, 12, 1)  # Tuesday


def gslots(spec):
    """spec like '21:00+ 21:30+ 22:00- 00:00+n' -> plugin slot dicts."""
    out = []
    for tok in spec.split():
        nd = tok.endswith("n")
        tok = tok.rstrip("n")
        out.append({"time": tok[:-1], "available": tok[-1] == "+", "is_next_day": nd})
    return {"success": True, "data": {"slots": out}}


class MeteorTests(unittest.TestCase):
    def test_21_block_counts_18_does_not(self):
        payload = {"data": {"slots": {
            "2025-12-02": {"21:00": [[1, 1]]},  # stale server date, must be ignored
            "2026-12-01": {"18:00": [[1, 1]], "21:00": [[1, 1]]},
            "2026-12-04": {"21:00": [[1, 1]]},  # Friday, not a weekday for us
            "2026-12-10": {"18:00": [[1, 1]]},
        }}}
        got = meteor.parse(payload, W, TODAY)
        self.assertEqual([(s.day, s.start, s.end) for s in got], [(date(2026, 12, 1), "21:00", "00:00")])


class GrooveTests(unittest.TestCase):
    def test_window_needs_all_half_hours(self):
        p = gslots("20:30+ 21:00+ 21:30+ 22:00+ 22:30+ 23:00- 23:30+ 00:00+n")
        got = groove.parse_day(p, "A", TODAY, W)
        self.assertEqual([s.start for s in got], ["21:00"])

    def test_22_window(self):
        p = gslots("21:00- 21:30+ 22:00+ 22:30+ 23:00+ 23:30+ 00:00+n")
        got = groove.parse_day(p, "C", TODAY, W)
        self.assertEqual([(s.start, s.end) for s in got], [("22:00", "00:00")])

    def test_nonce_extract(self):
        html = '<script>var srbData = {"ajax_url":"x","nonce":"ab12cd34ef"};</script>'
        self.assertEqual(groove.extract_nonce(html), "ab12cd34ef")


class StateTests(unittest.TestCase):
    a = Slot(date(2026, 12, 2), "21:00", "23:00", "Groove", "A")
    b = Slot(date(2026, 12, 3), "22:00", "00:00", "Meteor", "main")

    def test_first_run_is_baseline(self):
        new, keys = state.diff(None, [self.a])
        self.assertEqual(new, [])
        self.assertEqual(keys, {self.a.key})

    def test_only_new_ones_alert(self):
        new, _ = state.diff({"open": [self.a.key]}, [self.a, self.b])
        self.assertEqual(new, [self.b])

    def test_reopened_alerts_again(self):
        _, keys = state.diff({"open": [self.a.key]}, [])
        new, _ = state.diff({"open": sorted(keys)}, [self.a])
        self.assertEqual(new, [self.a])

    def test_failed_venue_keeps_memory(self):
        _, keys = state.diff({"open": [self.b.key]}, [], failed_venues=["Meteor"])
        self.assertIn(self.b.key, keys)


class NotifierTests(unittest.TestCase):
    def test_hebrew_line(self):
        s = Slot(date(2026, 12, 2), "21:00", "23:00", "Groove", "A")
        self.assertEqual(format_lines([s]), ["גרוב חדר A: יום רביעי 02.12 21:00-23:00"])

    def test_whatsapp_disabled_by_default(self):
        self.assertIsNone(WhatsAppCloudNotifier.from_env({"WA_TOKEN": "x"}))

    def test_whatsapp_payload_has_no_newlines(self):
        n = WhatsAppCloudNotifier("t", "1", ["972500000000"])
        s1 = Slot(date(2026, 12, 2), "21:00", "23:00", "Groove", "A")
        s2 = Slot(date(2026, 12, 3), "21:00", "00:00", "Meteor", "main")
        text = n.build_payload("972500000000", [s1, s2])["template"]["components"][0]["parameters"][0]["text"]
        self.assertNotIn("\n", text)
        self.assertIn(" | ", text)


if __name__ == "__main__":
    unittest.main()
