from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import update_activity as activity
import update_competitive as competitive
import update_profile as profile
from versioning import VERSIONED, stamp, stamp_file, version, versioned
from test_profile import pr


class VersioningTests(unittest.TestCase):
    def test_version_is_a_stable_short_content_hash(self):
        self.assertEqual(version('<svg>1</svg>'), version(b'<svg>1</svg>'))
        self.assertNotEqual(version('<svg>1</svg>'), version('<svg>2</svg>'))
        self.assertRegex(version('x'), r'^[0-9a-f]{10}$')
        self.assertEqual(versioned('assets/generated/stat-merged.svg', 'x'),
                         f'{VERSIONED}/stat-merged.{version("x")}.svg')

    def test_profile_links_carry_the_hash_of_their_image(self):
        section, assets = profile.render([pr(1, '2026-10-01'), pr(2)], [pr(3)], 'user', '2026-10-29')
        for path, svg in assets.items():
            self.assertIn(f'src="{VERSIONED}/{Path(path).stem}.{version(svg)}.svg"', section)
            self.assertNotIn(f'src="{path}"', section)
        later, later_assets = profile.render([pr(1, '2026-10-01'), pr(2), pr(4)], [pr(3)], 'user', '2026-10-30')
        merged = 'assets/generated/stat-merged.svg'
        opened = 'assets/generated/stat-open.svg'
        # A new merge changes the merged-count image and so its URL; the open-PR image keeps its URL.
        self.assertNotEqual(versioned(merged, assets[merged]), versioned(merged, later_assets[merged]))
        self.assertIn(versioned(merged, later_assets[merged]), later)
        self.assertNotIn(versioned(merged, assets[merged]), later)
        self.assertEqual(assets[opened], later_assets[opened])
        self.assertIn(versioned(opened, assets[opened]), later)

    def test_stamp_adds_replaces_and_skips(self):
        files = {'stat-merged': b'<svg>69</svg>', 'activity-total': b'<svg>total</svg>',
                 'competitive-leetcode': b'<svg>lc</svg>', 'profile-night-rainbow': b'<svg>3d</svg>'}
        readme = ('<img src="assets/generated/stat-merged.svg" width="204"/>\n'
                  f'<img src="{VERSIONED}/activity-total.0123456789.svg" width="274"/>\n'
                  '<source srcset="assets/generated/competitive-leetcode.svg?v=0123456789">\n'
                  '<img src="profile-3d-contrib/profile-night-rainbow.svg" alt="graph"/>\n'
                  '<img src="assets/header.svg" width="830"/>\n'
                  '<img src="assets/generated/missing.svg"/>\n'
                  '<img data-src="assets/generated/stat-merged.svg"/>\n')
        stamped, copies = stamp(readme, files.get)
        expected = {f'{VERSIONED}/{name}.{version(content)}.svg': content for name, content in files.items()}
        self.assertEqual(copies, expected)
        for path in expected:
            self.assertIn(f'"{path}"', stamped)
        self.assertNotIn('0123456789', stamped)
        self.assertIn('src="assets/header.svg"', stamped)
        self.assertIn('src="assets/generated/missing.svg"', stamped)
        self.assertIn('data-src="assets/generated/stat-merged.svg"', stamped)
        self.assertEqual(stamp(stamped, files.get), (stamped, expected))

    def test_stamp_file_follows_written_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'assets/generated').mkdir(parents=True)
            (root / 'assets/header.svg').write_text('<svg>header</svg>')
            tiles = activity.render(3, [('2026-10-01', 1), ('2026-10-02', 2)], '2026-10-02 10:00 UTC')
            tiles.update(competitive.render({}, '2026-10-02'))
            (root / 'README.md').write_text('<img src="assets/header.svg"/>\n' + ''.join(f'<img src="{path}"/>\n' for path in tiles))
            for path, svg in tiles.items():
                (root / path).write_text(svg)
            self.assertTrue(stamp_file(root))
            first = (root / 'README.md').read_text()
            for path, svg in tiles.items():
                self.assertIn(f'src="{versioned(path, svg)}"', first)
                self.assertEqual((root / versioned(path, svg)).read_text(), svg)
            self.assertIn('src="assets/header.svg"', first)
            self.assertFalse(stamp_file(root))

            streak = 'assets/generated/activity-streak.svg'
            newer = activity.render(4, [('2026-10-01', 1), ('2026-10-02', 2), ('2026-10-03', 1)], '2026-10-03 10:00 UTC')
            (root / streak).write_text(newer[streak])
            self.assertTrue(stamp_file(root))
            second = (root / 'README.md').read_text()
            self.assertIn(f'src="{versioned(streak, newer[streak])}"', second)
            self.assertNotIn(versioned(streak, tiles[streak]), second)
            # The superseded copy is removed; one copy per linked image remains.
            self.assertFalse((root / versioned(streak, tiles[streak])).exists())
            self.assertEqual(len(list((root / VERSIONED).glob('*.svg'))), len(tiles))

    def test_same_name_in_two_source_folders_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ('assets/generated', 'profile-3d-contrib'):
                (root / folder).mkdir(parents=True)
                (root / folder / 'card.svg').write_text('<svg/>')
            (root / 'README.md').write_text('<img src="assets/generated/card.svg"/>')
            with self.assertRaises(ValueError):
                stamp_file(root)


if __name__ == '__main__':
    unittest.main()
