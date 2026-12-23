#!/usr/bin/env python3
"""Tests for reapack_changelog.py. Run: python3 scripts/test_reapack_changelog.py"""

import unittest

from reapack_changelog import ChangelogError, changelog_items, fill_changelog


CHANGELOG = """\
Changelog
=========

[1.2.0] (2027-01-01)
--------------------

### Added

- New thing
  that wraps
* Starred item

### Upgrading

Some prose that stays out of ReaPack.

[1.1.0] (2026-11-25)
--------------------

- Older item
"""

HEADER = """\
-- @version 1.2.0
-- @changelog
--   @REASPEECH_CHANGELOG@

-- body
"""


class ChangelogItemsTest(unittest.TestCase):
    def test_takes_only_the_requested_section(self):
        self.assertEqual(changelog_items(CHANGELOG, "1.1.0"), ["Older item"])

    def test_joins_wrapped_items_and_skips_headings_and_prose(self):
        self.assertEqual(
            changelog_items(CHANGELOG, "1.2.0"),
            ["New thing that wraps", "Starred item"],
        )

    def test_missing_section_fails(self):
        with self.assertRaisesRegex(ChangelogError, r"no \[1\.3\.0\] section"):
            changelog_items(CHANGELOG, "1.3.0")

    def test_version_must_match_exactly(self):
        with self.assertRaises(ChangelogError):
            changelog_items(CHANGELOG, "1.2")

    def test_section_without_items_fails(self):
        with self.assertRaisesRegex(ChangelogError, "no list items"):
            changelog_items("[2.0.0] (2027-01-01)\n\nJust prose.\n", "2.0.0")


class FillChangelogTest(unittest.TestCase):
    def test_replaces_placeholder_keeping_indent_and_following_lines(self):
        self.assertEqual(
            fill_changelog(HEADER, ["One", "Two"]),
            "-- @version 1.2.0\n-- @changelog\n--   One\n--   Two\n\n-- body\n",
        )

    def test_missing_placeholder_fails(self):
        with self.assertRaisesRegex(ChangelogError, "found 0"):
            fill_changelog("-- @changelog\n--   Stale text\n", ["One"])

    def test_duplicate_placeholder_fails(self):
        with self.assertRaisesRegex(ChangelogError, "found 2"):
            fill_changelog(HEADER + HEADER, ["One"])


if __name__ == "__main__":
    unittest.main()
