"""The IndexNow sender, with a made-up sitemap and a fake IndexNow: nothing is downloaded or sent.
Run from the repository root: python3 -m unittest tests/test_indexnow.py"""
import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location('indexnow', ROOT / 'scripts/submit-indexnow.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

KEY = '0123456789abcdef0123456789abcdef'
NOW = dt.datetime(2026, 11, 28, 12, 17, tzinfo=dt.timezone.utc)
S = m.SITE
PAGES = {   # like the real sitemap: posts and data pages have a lastmod, the section and other pages don't
    S + '/': '',
    S + '/about/': '',
    S + '/articles/': '',
    S + '/articles/gold-price-crash/': '2026-11-23T10:40:00+00:00',
    S + '/articles/romania-inflation/': '2026-11-27T12:00:00+00:00',
    S + '/data/': '',
    S + '/data/europe-fuel-prices/': '2026-11-28T00:00:00+00:00',
    S + '/data/ecb-interest-rates/': '2026-11-28T00:00:00+00:00',
    S + '/data/inflation-by-country/': '2026-11-27T00:00:00+00:00',
    S + '/privacy/': '',
    S + '/subscribe/': '',
}


def sitemap(pages):
    rows = []
    for loc, lastmod in pages.items():
        rows.append('<url>\n<loc>{}</loc>{}\n</url>'.format(loc, '\n<lastmod>{}</lastmod>'.format(lastmod) if lastmod else ''))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + '\n'.join(rows) + '\n</urlset>\n').encode('utf-8')


class Fake:
    """The live site and IndexNow: get() serves the sitemap and key file, post() records each send."""

    def __init__(self, pages=PAGES, live_key=KEY, status=200, down=()):
        self.pages, self.live_key, self.status, self.down = dict(pages), live_key, status, down
        self.sent = []

    def get(self, url):
        if url in self.down:
            raise m.oil.DataError('Download failed: {} (HTTP Error 404)'.format(url))
        if url == m.SITEMAP_URL:
            return sitemap(self.pages)
        if url == m.key_location(KEY):
            return self.live_key.encode('utf-8')
        raise AssertionError('unexpected download: ' + url)

    def post(self, url, body):
        if self.status == 'offline':
            raise m.Retry('Couldn\'t reach {}: no connection'.format(url))
        self.sent.append((url, body))
        return self.status, ''


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = self.dir.name
        with open(os.path.join(self.root, KEY + '.txt'), 'w') as f:
            f.write(KEY)
        self.state = os.path.join(self.root, 'state.json')

    def tearDown(self):
        self.dir.cleanup()

    def run_it(self, fake, now=NOW, dry_run=False):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            saved = m.run(self.state, dry_run=dry_run, now=now, get=fake.get, post=fake.post, root=self.root)
        return saved, out.getvalue()

    def saved_state(self):
        with open(self.state) as f:
            return json.load(f)

    def write_state(self, pages, failing_since=None):
        with open(self.state, 'w') as f:
            json.dump({'pages': pages, 'sent': '2026-11-27T09:17:00Z', 'failing_since': failing_since}, f)


class TheKey(Case):
    def test_reads_the_one_key_file(self):
        self.assertEqual(m.read_key(self.root), KEY)

    def test_the_sites_own_key_file_is_valid(self):
        key = m.read_key(ROOT)
        self.assertEqual(len(key), 32)

    def test_a_file_that_doesnt_hold_its_name_stops(self):
        with open(os.path.join(self.root, KEY + '.txt'), 'w') as f:
            f.write('something else')
        with self.assertRaises(m.Stop):
            m.read_key(self.root)

    def test_no_key_file_or_two_stops(self):
        os.remove(os.path.join(self.root, KEY + '.txt'))
        with self.assertRaises(m.Stop):
            m.read_key(self.root)
        for k in (KEY, 'f' * 32):
            with open(os.path.join(self.root, k + '.txt'), 'w') as f:
                f.write(k)
        with self.assertRaises(m.Stop):
            m.read_key(self.root)


class TheSitemap(unittest.TestCase):
    def test_reads_addresses_and_dates(self):
        pages = m.parse_sitemap(sitemap(PAGES))
        self.assertEqual(pages, PAGES)

    def test_an_address_on_another_site_stops(self):
        with self.assertRaises(m.Stop):
            m.parse_sitemap(sitemap(dict(PAGES, **{'https://example.com/x/': ''})))

    def test_a_short_or_broken_sitemap_stops(self):
        with self.assertRaises(m.Stop):
            m.parse_sitemap(sitemap({S + '/': '', S + '/about/': ''}))
        with self.assertRaises(m.Stop):
            m.parse_sitemap(sitemap({k: v for k, v in PAGES.items() if k != S + '/'}))
        with self.assertRaises(m.Stop):
            m.parse_sitemap(b'<urlset><url>')

    def test_section(self):
        self.assertEqual(m.section(S + '/articles/gold-price-crash/'), S + '/articles/')
        self.assertEqual(m.section(S + '/data/europe-fuel-prices/'), S + '/data/')
        self.assertIsNone(m.section(S + '/about/'))
        self.assertIsNone(m.section(S + '/'))


class WhatToSend(unittest.TestCase):
    def test_first_run_sends_every_page(self):
        self.assertEqual(m.to_send(None, PAGES), sorted(PAGES))

    def test_nothing_changed_sends_nothing(self):
        self.assertEqual(m.to_send(PAGES, dict(PAGES)), [])

    def test_a_data_update_sends_only_that_page(self):
        new = dict(PAGES, **{S + '/data/europe-fuel-prices/': '2026-12-01T00:00:00+00:00'})
        self.assertEqual(m.to_send(PAGES, new), [S + '/data/europe-fuel-prices/'])

    def test_a_new_article_sends_it_with_the_home_and_articles_pages(self):
        new = dict(PAGES, **{S + '/articles/ecb-hold/': '2026-12-13T07:00:00+00:00'})
        self.assertEqual(m.to_send(PAGES, new), [S + '/', S + '/articles/', S + '/articles/ecb-hold/'])

    def test_a_removed_page_is_sent_too(self):
        new = {k: v for k, v in PAGES.items() if k != S + '/data/inflation-by-country/'}
        self.assertEqual(m.to_send(PAGES, new), [S + '/', S + '/data/', S + '/data/inflation-by-country/'])

    def test_half_the_site_missing_stops(self):
        new = {k: v for k, v in PAGES.items() if not k.startswith(S + '/data/') and not k.startswith(S + '/articles/')}
        with self.assertRaises(m.Stop):
            m.to_send(PAGES, new)


class TheRun(Case):
    def test_first_run_sends_everything_and_saves_the_list(self):
        fake = Fake()
        saved, _ = self.run_it(fake)
        self.assertTrue(saved)
        url, body = fake.sent[0]
        self.assertEqual(url, 'https://api.indexnow.org/indexnow')
        self.assertEqual(body, {'host': 'moneyoldandnew.com', 'key': KEY,
                                'keyLocation': 'https://moneyoldandnew.com/{}.txt'.format(KEY), 'urlList': sorted(PAGES)})
        state = self.saved_state()
        self.assertEqual(state['pages'], PAGES)
        self.assertEqual(state['sent'], '2026-11-28T12:17:00Z')
        self.assertIsNone(state['failing_since'])

    def test_202_counts_as_sent(self):
        saved, _ = self.run_it(Fake(status=202))
        self.assertTrue(saved)
        self.assertEqual(self.saved_state()['pages'], PAGES)

    def test_nothing_changed_sends_and_saves_nothing(self):
        self.write_state(PAGES)
        fake = Fake()
        saved, out = self.run_it(fake)
        self.assertFalse(saved)
        self.assertEqual(fake.sent, [])
        self.assertIn('Nothing is new', out)

    def test_only_the_change_is_sent(self):
        self.write_state(PAGES)
        fake = Fake(pages=dict(PAGES, **{S + '/data/ecb-interest-rates/': '2026-12-02T00:00:00+00:00'}))
        self.run_it(fake)
        self.assertEqual(fake.sent[0][1]['urlList'], [S + '/data/ecb-interest-rates/'])
        self.assertEqual(self.saved_state()['pages'][S + '/data/ecb-interest-rates/'], '2026-12-02T00:00:00+00:00')

    def test_a_dry_run_sends_and_saves_nothing(self):
        fake = Fake()
        saved, out = self.run_it(fake, dry_run=True)
        self.assertFalse(saved)
        self.assertEqual(fake.sent, [])
        self.assertFalse(os.path.exists(self.state))
        self.assertIn('Would send 11 pages', out)
        self.assertIn('key file is live', out)

    def test_a_dry_run_reports_a_key_file_that_isnt_live(self):
        saved, out = self.run_it(Fake(down=(m.key_location(KEY),)), dry_run=True)
        self.assertFalse(saved)
        self.assertIn('Not sent. Note:', out)

    def test_refused_sends_stop_and_keep_the_old_list(self):
        for status in (400, 403, 422):
            self.write_state(PAGES)
            fake = Fake(pages=dict(PAGES, **{S + '/data/ecb-interest-rates/': '2026-12-02T00:00:00+00:00'}), status=status)
            with self.assertRaises(m.Stop):
                self.run_it(fake)
            self.assertEqual(self.saved_state()['pages'], PAGES)

    def test_a_live_key_that_doesnt_match_stops_before_sending(self):
        fake = Fake(live_key='f' * 32)
        with self.assertRaises(m.Stop):
            self.run_it(fake)
        self.assertEqual(fake.sent, [])

    def test_a_busy_indexnow_is_retried_then_fails_after_a_day(self):
        self.write_state(PAGES)
        changed = dict(PAGES, **{S + '/data/europe-fuel-prices/': '2026-12-01T00:00:00+00:00'})
        # First failure: a warning, the time it started is saved, the list isn't
        saved, out = self.run_it(Fake(pages=changed, status=429))
        self.assertTrue(saved)
        self.assertIn('::warning::', out)
        state = self.saved_state()
        self.assertEqual(state['failing_since'], '2026-11-28T12:17:00Z')
        self.assertEqual(state['pages'], PAGES)
        # Three hours on, still failing: nothing new to save
        saved, _ = self.run_it(Fake(pages=changed, status=503), now=NOW + dt.timedelta(hours=3))
        self.assertFalse(saved)
        # After a day, the run fails
        with self.assertRaises(m.Stop):
            self.run_it(Fake(pages=changed, status='offline'), now=NOW + dt.timedelta(hours=25))
        # Once it works again, the change goes out and the failure is cleared
        fake = Fake(pages=changed)
        self.run_it(fake, now=NOW + dt.timedelta(hours=27))
        self.assertEqual(fake.sent[0][1]['urlList'], [S + '/data/europe-fuel-prices/'])
        state = self.saved_state()
        self.assertIsNone(state['failing_since'])
        self.assertEqual(state['pages'], changed)

    def test_an_unreachable_sitemap_or_key_file_is_retried(self):
        for down in ((m.SITEMAP_URL,), (m.key_location(KEY),)):
            if os.path.exists(self.state):
                os.remove(self.state)
            saved, out = self.run_it(Fake(down=down))
            self.assertTrue(saved)
            self.assertIn('::warning::', out)
            self.assertIsNone(self.saved_state()['pages'])

    def test_a_recovered_failure_with_nothing_to_send_clears_it(self):
        self.write_state(PAGES, failing_since='2026-11-28T09:17:00Z')
        saved, _ = self.run_it(Fake())
        self.assertTrue(saved)
        self.assertIsNone(self.saved_state()['failing_since'])

    def test_an_unreadable_list_sends_everything_again(self):
        with open(self.state, 'w') as f:
            f.write('{not json')
        fake = Fake()
        _, out = self.run_it(fake)
        self.assertIn('can\'t be read', out)
        self.assertEqual(fake.sent[0][1]['urlList'], sorted(PAGES))


class TheWorkflowOutput(Case):
    def test_main_tells_the_workflow_whether_to_save(self):
        out_file = os.path.join(self.root, 'github_output')
        fake = Fake()
        old = os.environ.get('GITHUB_OUTPUT')
        os.environ['GITHUB_OUTPUT'] = out_file
        real_run = m.run
        try:
            m.run = lambda state, dry_run=False: real_run(state, dry_run, NOW, fake.get, fake.post, self.root)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(m.main(['--state', self.state]), 0)
                self.assertEqual(m.main(['--state', self.state]), 0)   # nothing new the second time
            fake.live_key = 'f' * 32
            fake.pages[S + '/data/ecb-interest-rates/'] = '2026-12-02T00:00:00+00:00'
            with contextlib.redirect_stdout(io.StringIO()) as printed:
                self.assertEqual(m.main(['--state', self.state]), 1)
            self.assertIn('::error::', printed.getvalue())
        finally:
            m.run = real_run
            if old is None:
                del os.environ['GITHUB_OUTPUT']
            else:
                os.environ['GITHUB_OUTPUT'] = old
        with open(out_file) as f:
            self.assertEqual(f.read(), 'save=true\nsave=false\nsave=false\n')


if __name__ == '__main__':
    unittest.main()
