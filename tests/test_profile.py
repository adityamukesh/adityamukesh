import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import update_profile as profile
import update_competitive as competitive


def pr(number, date='2026-10-28T12:00:00Z'):
    return {'number': number, 'title': 'Fix <types> & A | B [test]',
            'html_url': f'https://github.com/org/repo/pull/{number}',
            'repository_url': 'https://api.github.com/repos/org/repo',
            'updated_at': date, 'pull_request': {'merged_at': date}}


class ProfileTests(unittest.TestCase):
    def test_counts_order_escape_and_preservation(self):
        section, assets = profile.render([pr(1, '2026-10-01'), pr(2)], [pr(3)], 'user', '2026-10-29')
        for alt in ('2 merged PRs', '1 repositories', '1 open PRs', '0 Linux Foundation/CNCF merges'):
            self.assertIn(f'alt="{alt}"', section)
        self.assertIn('assets/generated/stat-merged.svg', assets)
        self.assertIn('#2', assets['assets/generated/merge-1.svg'])
        self.assertIn('&#124;', section)
        for svg in assets.values():
            ElementTree.fromstring(svg)
        original = 'intro\n' + profile.START + 'old' + profile.END + '\nfooter'
        self.assertEqual(profile.replace_section(original, section), 'intro\n' + section + '\nfooter')

    def test_foundation_highlights_only_verified_owners(self):
        known = pr(4)
        known['repository_url'] = 'https://api.github.com/repos/kubernetes-sigs/inference-perf'
        section, assets = profile.render([pr(5), known], [], 'user', '2026-10-29')
        self.assertIn('Kubernetes · CNCF', assets['assets/generated/merge-1.svg'])
        self.assertIn('1 merged PRs</b> across Kubernetes', section)
        self.assertIsNone(profile.foundation(pr(5)))
        self.assertIn('No open pull requests', section)

    def test_meshery_is_featured_and_listed(self):
        mesh = pr(6)
        mesh['repository_url'] = 'https://api.github.com/repos/meshery/meshsync'
        kube = pr(7)
        kube['repository_url'] = 'https://api.github.com/repos/kubernetes-sigs/kueue'
        section, assets = profile.render([mesh, kube], [], 'user', '2026-11-30')
        self.assertEqual(profile.foundation(mesh), 'Meshery · CNCF')
        ext = pr(8)
        ext['repository_url'] = 'https://api.github.com/repos/meshery-extensions/meshery-istio'
        self.assertEqual(profile.foundation(ext), 'Meshery · CNCF')
        self.assertIn('>MESHERY<', profile.card(ext))
        self.assertNotIn('OPEN SOURCE', profile.card(ext))
        self.assertIn('2 merged PRs</b> across Kubernetes and Meshery', section)
        self.assertTrue(any('MESHERY' in svg for svg in assets.values()))
        for svg in assets.values():
            ElementTree.fromstring(svg)

    def test_kubevirt_and_hiero_are_foundations(self):
        virt = pr(8)
        virt['repository_url'] = 'https://api.github.com/repos/kubevirt/ipam-extensions'
        hiero = pr(9)
        hiero['repository_url'] = 'https://api.github.com/repos/hiero-ledger/hiero-sdk-tck'
        section, assets = profile.render([virt, hiero], [], 'user', '2026-12-04')
        self.assertEqual(profile.foundation(virt), 'KubeVirt · CNCF')
        self.assertEqual(profile.foundation(hiero), 'Hiero · LF Decentralized Trust')
        self.assertIn('2 merged PRs</b> across Hiero and KubeVirt', section)
        self.assertTrue(any('KUBEVIRT' in svg for svg in assets.values()))
        self.assertTrue(any('HIERO' in svg for svg in assets.values()))
        for svg in assets.values():
            ElementTree.fromstring(svg)

    def test_cards_show_one_merge_per_project_first(self):
        def at(owner, repo, number, date):
            item = pr(number, date)
            item['repository_url'] = f'https://api.github.com/repos/{owner}/{repo}'
            item['html_url'] = f'https://github.com/{owner}/{repo}/pull/{number}'
            return item
        merged = [at('meshery', 'meshsync', 1, '2026-12-01T00:00:00Z'),
                  at('meshery', 'meshkit', 2, '2026-11-30T00:00:00Z'),
                  at('meshery', 'schemas', 3, '2026-11-29T00:00:00Z'),
                  at('kubernetes-sigs', 'kueue', 4, '2026-11-01T00:00:00Z'),
                  at('valkey-io', 'valkey', 5, '2026-10-01T00:00:00Z')]
        section, assets = profile.render(merged, [], 'user', '2026-12-02')
        cards = ' '.join(assets[f'assets/generated/merge-{i}.svg'] for i in range(1, 5))
        for label in ('MESHERY', 'KUBERNETES', 'VALKEY'):
            self.assertIn(label, cards)
        self.assertIn('#2', assets['assets/generated/merge-4.svg'])

    def test_missing_markers_fail(self):
        with self.assertRaises(ValueError):
            profile.replace_section('manual profile', 'new')

    @patch('update_profile.subprocess.run')
    def test_pagination_and_incomplete_search(self, run):
        run.side_effect = [SimpleNamespace(stdout=json.dumps({'incomplete_results': False, 'total_count': 2, 'items': [pr(1)]})),
                           SimpleNamespace(stdout=json.dumps({'incomplete_results': False, 'total_count': 2, 'items': [pr(2)]}))]
        self.assertEqual(len(profile.search('user', 'merged')), 2)
        run.side_effect = None
        run.return_value = SimpleNamespace(stdout=json.dumps({'incomplete_results': True, 'total_count': 1, 'items': [pr(1)]}))
        with self.assertRaises(RuntimeError):
            profile.search('user', 'merged')

    def test_codechef_missing_and_valid_data(self):
        sample = '<div class="rating-number"> 1152 </div> Highest Rating 1182 Total Problems Solved: 34 No. of Contests Participated: <b>13</b>'
        self.assertEqual(competitive.parse_codechef(sample), ('1152', '1182 peak · 34 solved · 13 contests'))
        with self.assertRaises(ValueError):
            competitive.parse_codechef('<html>Access denied</html>')

    def test_stale_and_missing_scores_are_labelled(self):
        tiles = competitive.render({'Codeforces': {'value': '808', 'detail': 'A & B', 'updated': '2026-10-28'}}, '2026-10-29')
        self.assertEqual(len(tiles), 3)
        for tile in tiles.values():
            ElementTree.fromstring(tile)
        svg = ''.join(tiles.values())
        self.assertIn('A &amp; B', svg)
        self.assertIn('Last verified 2026-10-28', svg)
        self.assertIn('refresh unavailable', svg)
        self.assertIn('Unavailable', svg)

    @patch('update_competitive.cf_api')
    def test_codeforces_counts_unique_accepted_problems(self, api):
        api.side_effect = [[{'rating': 808, 'maxRating': 892}], [1, 2],
                           [{'verdict': v, 'problem': {'contestId': c, 'index': 'A'}}
                            for v, c in [('OK', 1), ('OK', 1), ('WRONG_ANSWER', 2), ('OK', 3)]]]
        self.assertEqual(competitive.codeforces(), ('808', '892 peak · 2 solved · 2 contests'))


if __name__ == '__main__':
    unittest.main()
