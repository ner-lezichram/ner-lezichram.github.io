import random
import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote

from scripts.lib import check_count, extract_soldiers, merge_stable, read_list, write_list


def sid(n):
    return f"{n:032x}"


def loc(path):
    return f"<url><loc>https://www.izkor.gov.il/{path}</loc></url>"


class ListTests(unittest.TestCase):
    def test_keeps_only_hebrew_soldier_pages_once_each(self):
        xml = "".join([
            loc(f"דילן וולט/en_{sid(1)}"),
            loc(f"{quote('ניר בן ארי')}/en_{sid(2)}"),
            loc(f"דילן וולט/en_{sid(1)}"),
            loc(f"en/fallen/Aviv Izak/en_{sid(3)}"),
            loc(f"cemetery/en_{sid(4)}"),
            loc(f"monument/en_{sid(5)}"),
            loc("anniversary"),
            f"<url><loc>https://example.com/שם/en_{sid(6)}</loc></url>",
        ])
        self.assertEqual(extract_soldiers(xml), {sid(1): "דילן וולט", sid(2): "ניר בן ארי"})

    def test_cleans_names(self):
        xml = loc(f"ד@ר חיים/en_{sid(1)}") + loc(f"ז&apos;ק  שפט/en_{sid(2)}")
        self.assertEqual(extract_soldiers(xml), {sid(1): "ד״ר חיים", sid(2): "ז'ק שפט"})

    def test_strips_markup_and_invisible_characters_from_names(self):
        xml = loc(f"דוד%3Cimg%3E %E2%80%AEלוי%00/en_{sid(1)}")
        self.assertEqual(extract_soldiers(xml), {sid(1): "דודimg לוי"})

    def test_writes_names_as_readable_hebrew(self):
        with tempfile.TemporaryDirectory() as root:
            write_list(Path(root) / "v1", [[sid(1), "דילן וולט"]], "2026-01-01")
            self.assertIn("דילן וולט", (Path(root) / "v1" / "0.json").read_text(encoding="utf-8"))

    def test_merge_keeps_positions_fills_gaps_and_appends(self):
        a, b, c, d, e = map(sid, range(1, 6))
        self.assertEqual(merge_stable([a, b, c], [c, b, a]), [a, b, c])
        self.assertEqual(merge_stable([a, b, c], [a, b, c, e, d]), [a, b, c, d, e])
        self.assertEqual(merge_stable([a, b, c], [a, c, d]), [a, d, c])
        self.assertEqual(merge_stable([a, b, c, d], [a, c, d]), [a, d, c])
        self.assertEqual(merge_stable([a, b, c, d, e], [e]), [e])
        self.assertEqual(merge_stable([a, b], []), [])

    def test_merge_matches_the_new_set_for_random_changes(self):
        rng = random.Random(1)
        for _ in range(500):
            before = [sid(n) for n in range(30) if rng.random() < 0.5]
            after = [sid(n) for n in range(30) if rng.random() < 0.5]
            self.assertEqual(sorted(merge_stable(before, after)), sorted(after))

    def test_refuses_a_list_that_is_too_small_or_shrank_sharply(self):
        with self.assertRaisesRegex(ValueError, "minimum"):
            check_count(0, 0)
        with self.assertRaisesRegex(ValueError, "dropped"):
            check_count(25_100, 25_800)
        check_count(25_700, 25_800)
        check_count(25_785, 0)

    def test_writes_chunks_that_read_back_and_removes_stale_ones(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root) / "data"
            big = [sid(n) for n in range(1201)]
            write_list(directory, big, "2026-01-01")
            self.assertEqual(read_list(directory), big)
            write_list(directory, big[:400], "2026-01-08")
            self.assertEqual(sorted(p.name for p in directory.iterdir()), ["0.json", "manifest.json"])


if __name__ == "__main__":
    unittest.main()
