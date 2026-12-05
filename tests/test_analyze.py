import unittest
from datetime import date

from trending_digest.analyze import activity_level, classify_license, grade


class TestClassifyLicense(unittest.TestCase):
    def test_permissive(self):
        self.assertEqual(classify_license("MIT")[0], "permissive")
        self.assertEqual(classify_license("Apache-2.0")[0], "permissive")
        self.assertEqual(classify_license("BSD-3-Clause")[0], "permissive")

    def test_copyleft_family(self):
        self.assertEqual(classify_license("GPL-3.0")[0], "copyleft")
        self.assertEqual(classify_license("GPL-3.0-only")[0], "copyleft")
        self.assertEqual(classify_license("AGPL-3.0")[0], "strong")
        self.assertEqual(classify_license("LGPL-2.1")[0], "weak")
        self.assertEqual(classify_license("MPL-2.0")[0], "weak")

    def test_red_lines(self):
        self.assertEqual(classify_license("CC-BY-NC-4.0")[0], "noncommercial")
        self.assertEqual(classify_license(None)[0], "none")
        self.assertEqual(classify_license("NOASSERTION")[0], "unknown")


class TestActivity(unittest.TestCase):
    def test_levels(self):
        today = date(2026, 10, 23)
        self.assertEqual(activity_level("2026-10-20", today)[0], 3)
        self.assertIn("活跃", activity_level("2026-10-20", today)[1])
        self.assertGreater(activity_level("2024-01-01", today)[0], 365)


class TestGrade(unittest.TestCase):
    def test_archived_is_d(self):
        ev = grade({"full_name": "a/b", "description": ""},
                   {"archived": True, "license_spdx": "MIT"})
        self.assertEqual(ev["grade"], "D")

    def test_healthy_repo_scores_high(self):
        ev = grade(
            {"full_name": "a/b", "description": "deploy with docker, live demo"},
            {
                "archived": False,
                "license_spdx": "MIT",
                "pushed_at": "2026-10-22",
                "topics": ["docker"],
                "homepage": "https://example.com",
            },
        )
        self.assertIn(ev["grade"], ("A", "B"))
        self.assertEqual(ev["license_code"], "permissive")

    def test_noncommercial_flagged(self):
        ev = grade(
            {"full_name": "a/b", "description": ""},
            {"archived": False, "license_spdx": "CC-BY-NC-4.0",
             "pushed_at": "2026-10-22", "topics": [], "homepage": ""},
        )
        self.assertEqual(ev["license_code"], "noncommercial")
        self.assertTrue(any("红线" in r for r in ev["reasons"]))


if __name__ == "__main__":
    unittest.main()
