"""The price levels updater, on synthetic figures only: no downloads.
Run from the repository root: python3 -m unittest discover -s tests -p 'test_*.py'"""
import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import pathlib
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('price_levels', pathlib.Path(__file__).parents[1] / 'scripts/update-price-levels-data.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

TODAY = dt.date(2026, 11, 29)
UPDATED = '2026-07-09'
LAST = 2025
AT = {code: e for code, e, _, _ in m.COUNTRIES}
CAT = {k: c for k, c, _, _ in m.MEASURES}
CODES = [code for code, _, _, _ in m.COUNTRIES]


def downloads(last=LAST, values=None, drop=(), flags=None, eu=100.0, skip=()):
    """What read_eurostat() hands to assemble(), flat over time so that a test can say exactly where a country ranks.
    Country i in COUNTRIES order is at 50 + 3i in every measure and every year (Albania 50, the United Kingdom 158).
    values={('all', 'RO', 2025): 61.0} replaces single figures, drop=[('food', 'GB', 2025)] removes them, flags=
    {('all', 'RO', 2025): 'p'} adds Eurostat's flags, eu= the EU's own figure, skip= years missing altogether."""
    years = [y for y in range(m.FIRST_YEAR, last + 1) if y not in skip]
    out, marks = {}, {}
    for key, cat in CAT.items():
        out[cat] = {m.EU_GEO: {y: eu for y in years}}
        marks[cat] = {m.EU_GEO: {}}
        for i, code in enumerate(CODES):
            out[cat][AT[code]] = {y: round(50 + 3 * i, 1) for y in years if (key, code, y) not in drop}
            marks[cat][AT[code]] = {}
    for (key, code, y), v in (values or {}).items():
        out[CAT[key]][AT[code]][y] = v
    for (key, code, y), mark in (flags or {}).items():
        marks[CAT[key]][AT[code]][y] = mark
    return out, marks, UPDATED, years


def assemble(*args, today=TODAY, **kw):
    return m.assemble(*downloads(*args, **kw), today)


def jsonstat(ids=None, freq='A', indic='PLI_EU27_2020', status=None, period='2025'):
    """Eurostat's answer for two places (the EU and Romania), every measure and two years."""
    cats = [c for _, c, _, _ in m.MEASURES]
    geos, times = ['EU27_2020', 'RO'], ['2024', period]
    cells = {}
    for c, _ in enumerate(cats):
        for g, geo in enumerate(geos):
            for t, _ in enumerate(times):
                cells[str((c * 2 + g) * 2 + t)] = 100.0 if geo == 'EU27_2020' else 60.04 + t
    return json.dumps({
        'updated': '2026-07-09T23:00:00+0200',
        'id': ids or ['freq', 'indic_ppp', 'ppp_cat18', 'geo', 'time'],
        'size': [1, 1, len(cats), 2, 2],
        'value': cells,
        'status': status or {},
        'dimension': {
            'freq': {'category': {'index': {freq: 0}}},
            'indic_ppp': {'category': {'index': {indic: 0}}},
            'ppp_cat18': {'category': {'index': {c: i for i, c in enumerate(cats)}}},
            'geo': {'category': {'index': {geo: i for i, geo in enumerate(geos)}}},
            'time': {'category': {'index': {p: i for i, p in enumerate(times)}}},
        },
    })


def row(page, code):
    return next(r for r in page['rows'] if r['code'] == code)


class ReadEurostatTests(unittest.TestCase):
    def test_values_flags_and_dates(self):
        values, flags, updated, years = m.read_eurostat(jsonstat(status={'3': 'p'}))
        self.assertEqual(values['E011']['RO'], {2024: 60.0, 2025: 61.0})   # rounded to one decimal, as published
        self.assertEqual(values['E011']['EU27_2020'][2025], 100.0)
        self.assertEqual(flags['E011']['RO'], {2025: 'p'})
        self.assertEqual(updated, '2026-07-09')
        self.assertEqual(years, [2024, 2025])

    def test_another_layout_frequency_indicator_or_period_is_refused(self):
        with self.assertRaisesRegex(m.DataError, 'layout'):
            m.read_eurostat(jsonstat(ids=['freq', 'unit', 'ppp_cat18', 'geo', 'time']))
        with self.assertRaisesRegex(m.DataError, 'freq'):
            m.read_eurostat(jsonstat(freq='Q'))
        with self.assertRaisesRegex(m.DataError, 'price level indices'):
            m.read_eurostat(jsonstat(indic='PPP_EU27_2020'))
        with self.assertRaisesRegex(m.DataError, 'not a year'):
            m.read_eurostat(jsonstat(period='2025-S1'))

    def test_an_unknown_flag_stops_the_script(self):
        with self.assertRaisesRegex(m.DataError, 'Unexpected flag'):
            m.read_eurostat(jsonstat(status={'3': 'c'}))


class LatestYearTests(unittest.TestCase):
    def test_the_latest_year_every_country_has(self):
        page, script = assemble()
        self.assertEqual((page['year'], page['pending']), (LAST, None))
        self.assertEqual(script['years'][0], m.FIRST_YEAR)
        self.assertEqual(script['years'][-1], LAST)
        self.assertEqual(len(page['rows']), 37)
        self.assertEqual((page['total'], page['eu_total']), (37, 27))

    def test_a_newer_year_some_countries_lack_waits(self):
        out, marks, updated, years = downloads(last=2026, drop=[('all', 'TR', 2026), ('all', 'GB', 2026)])
        page, _ = m.assemble(out, marks, updated, years, TODAY)
        self.assertEqual(page['year'], 2025)
        self.assertEqual(page['pending'], {'year': 2026, 'missing': ['TR', 'GB'], 'missing_names': ['Türkiye', 'United Kingdom']})

    def test_a_part_may_lack_a_country_but_the_whole_may_not(self):
        page, script = assemble(drop=[('food', 'GB', 2025)])
        self.assertNotIn('GB', script['values']['food'])
        self.assertEqual(page['gaps'], {'food': ['United Kingdom']})
        self.assertEqual(row(page, 'GB')['texts']['food'], '')
        with self.assertRaisesRegex(m.DataError, 'No year has a figure for every country'):
            assemble(drop=[('all', 'GB', y) for y in range(m.FIRST_YEAR, LAST + 1)])

    def test_a_part_with_too_few_countries_stops_the_script(self):
        gone = [('tobacco', c, LAST) for c in CODES[:8]]
        with self.assertRaisesRegex(m.DataError, 'Only 29 countries have a figure for Tobacco'):
            assemble(drop=gone)

    def test_stale_figures_stop_the_script(self):
        assemble(today=dt.date(2027, 8, 31))                           # before September, a year two back will do
        with self.assertRaisesRegex(m.DataError, 'stale'):
            assemble(today=dt.date(2027, 9, 1))                         # by September, June's figures should be in

    def test_an_eu_figure_that_isnt_100_stops_the_script(self):
        with self.assertRaisesRegex(m.DataError, 'not 100'):
            assemble(eu=99.9)

    def test_implausible_figures_and_wild_jumps_stop_the_script(self):
        with self.assertRaisesRegex(m.DataError, 'implausible'):
            assemble(values={('food', 'RO', LAST): 600.0})
        with self.assertRaisesRegex(m.DataError, 'moved from'):
            assemble(values={('all', 'RO', LAST): 200.0})               # Romania is at 134 the year before
        assemble(values={('all', 'RO', LAST): 190.0})                   # 1.42 times: allowed

    def test_a_skipped_year_stops_the_script(self):
        with self.assertRaisesRegex(m.DataError, 'skipped a year'):
            assemble(skip=[2010])


class RankTests(unittest.TestCase):
    def test_ranks_count_from_the_cheapest_with_ties(self):
        r = m.ranks({'A': 60.0, 'B': 70.0, 'C': 70.0, 'D': 80.0})
        self.assertEqual(r, {'A': (1, 4, False), 'B': (2, 2, True), 'C': (2, 2, True), 'D': (4, 1, False)})

    def test_rank_words_name_the_nearer_end(self):
        self.assertEqual(m.rank_words((1, 37, False), 37), 'Cheapest of 37')
        self.assertEqual(m.rank_words((5, 33, False), 37), '5th cheapest of 37')
        self.assertEqual(m.rank_words((19, 19, False), 37), '19th cheapest of 37')
        self.assertEqual(m.rank_words((36, 2, False), 37), '2nd most expensive of 37')
        self.assertEqual(m.rank_words((37, 1, False), 37), 'Most expensive of 37')
        self.assertEqual(m.rank_words((1, 35, True), 36), '1st= cheapest of 36')
        self.assertEqual(m.rank_words((35, 1, True), 36), '1st= most expensive of 36')

    def test_the_table_is_cheapest_first_with_eu_ranks_for_members(self):
        page, _ = assemble(values={('all', 'DE', LAST): 50.0, ('all', 'DE', LAST - 1): 50.0})   # Germany ties with Albania
        first = page['rows'][:2]
        self.assertEqual([r['code'] for r in first], ['AL', 'DE'])      # equal figures by name
        self.assertEqual([r['all_rank_text'] for r in first], ['1=', '1='])
        self.assertEqual(row(page, 'DE')['all_eu_rank_text'], '1')
        self.assertNotIn('all_eu_rank_text', row(page, 'AL'))
        self.assertEqual(page['rows'][2]['all_rank_text'], '3')


class NumberTests(unittest.TestCase):
    def test_shades(self):
        self.assertEqual([m.band_class(v) for v in (54.8, 69.9, 70.0, 89.9, 90.0, 109.9, 110.0, 129.9, 130.0, 300.0)],
                         [0, 0, 1, 1, 2, 2, 3, 3, 4, 4])

    def test_against_the_eu_and_one_country_against_another(self):
        self.assertEqual(m.against_eu(65.1), '34.9% below')
        self.assertEqual(m.against_eu(136.2), '36.2% above')
        self.assertEqual(m.against_eu(100.0), 'the same as')
        self.assertEqual(m.difference(65.1, 108.3), '39.9% lower')
        self.assertEqual(m.difference(97.3, 85.9), '13.3% higher')
        self.assertEqual(m.difference(91.6, 91.6), 'the same')
        self.assertEqual(m.euros_for(65.1, 108.3), 60)
        self.assertEqual(m.euros_for(97.3, 85.9), 113)
        self.assertEqual(m.tenths_text(m.ratio_tenths(173.5, 54.8)), '3.2')

    def test_rounding_is_half_away_from_zero(self):
        self.assertEqual(m.pct_tenths(100.5, 100.0), 5)       # exactly 0.5%
        self.assertEqual(m.pct_tenths(100.0, 100.5), -5)      # 0.4975%: rounds to 0.5% lower
        self.assertEqual(m.euros_for(50.5, 101.0), 50)        # exactly 50


class SentenceTests(unittest.TestCase):
    NAMES = {'A': 'Albania', 'B': 'Belgium', 'N': 'Netherlands', 'U': 'United Kingdom'}
    EU = {'A': False, 'B': True, 'N': True, 'U': False}

    def test_the_summary_adds_the_eu_only_where_it_differs(self):
        both = m.summary('all', {'A': 50.0, 'B': 90.0, 'N': 120.0, 'U': 150.0}, self.NAMES, self.EU)
        self.assertEqual(both, 'For everything households buy, prices are lowest in Albania, at 50.0, and highest in the United Kingdom, '
                               'at 150.0: 3.0 times as high. In the EU, they are lowest in Belgium, at 90.0, and highest in the Netherlands, at 120.0.')
        low = m.summary('food', {'A': 50.0, 'B': 90.0, 'N': 160.0, 'U': 150.0}, self.NAMES, self.EU)
        self.assertTrue(low.endswith('In the EU, they are lowest in Belgium, at 90.0.'))
        high = m.summary('food', {'A': 95.0, 'B': 90.0, 'N': 120.0, 'U': 150.0}, self.NAMES, self.EU)
        self.assertTrue(high.endswith('In the EU, they are highest in the Netherlands, at 120.0.'))
        neither = m.summary('food', {'A': 95.0, 'B': 90.0, 'N': 160.0, 'U': 150.0}, self.NAMES, self.EU)
        self.assertTrue(neither.endswith('times as high.'))

    def test_equal_extremes_are_named_together(self):
        s = m.summary('all', {'A': 50.0, 'B': 50.0, 'N': 120.0, 'U': 150.0}, self.NAMES, self.EU)
        self.assertTrue(s.startswith('For everything households buy, prices are lowest in Albania and Belgium, at 50.0'))

    def test_the_verdict(self):
        latest = {'all': {'A': 65.1, 'B': 108.3, 'N': 65.1}, 'food': {'A': 80.0}}
        self.assertEqual(m.verdict('all', 'A', 'B', latest, self.NAMES),
                         'Prices for everything households buy are 39.9% lower in Albania than in Belgium: what costs €100 in Belgium costs about €60 in Albania.')
        self.assertEqual(m.verdict('all', 'A', 'N', latest, self.NAMES), 'Prices for everything households buy are the same in Albania as in the Netherlands.')
        self.assertEqual(m.verdict('food', 'A', 'U', latest, self.NAMES), 'Eurostat publishes no figure for the United Kingdom for food and soft drinks.')
        self.assertEqual(m.verdict('food', 'B', 'U', latest, self.NAMES), 'Eurostat publishes no figure for Belgium and the United Kingdom for food and soft drinks.')


class PageTests(unittest.TestCase):
    def test_the_card_comparison_and_faq_figures(self):
        page, _ = assemble()
        card = page['europe_card']
        self.assertEqual(card['value'], '50.0 to 158.0')
        self.assertEqual(card['rows'][0], ['Cheapest', '50.0', 'Albania'])
        self.assertEqual(card['rows'][1], ['Most expensive', '158.0', 'The United Kingdom'])
        self.assertEqual(card['rows'][2], ['Cheapest in the EU', '53.0', 'Austria'])
        self.assertEqual(page['compare']['a'], 'RO')
        self.assertEqual(len(page['compare']['rows']), len(m.MEASURES))
        self.assertEqual(page['compare']['history'][0][0], str(LAST))
        self.assertEqual(page['compare']['history'][-1][0], str(m.FIRST_YEAR))
        self.assertEqual(page['faq']['pl_cheapest'], 'Albania')
        self.assertEqual(page['faq']['pl_dearest'], 'The United Kingdom')
        self.assertEqual(page['faq']['pl_cheapest_vs'], '50.0% below')
        self.assertEqual(page['faq']['pl_published'], '9 July 2026')

    def test_flags_are_kept_for_the_latest_year_and_the_history(self):
        page, script = assemble(flags={('all', 'RO', LAST): 'p', ('food', 'RO', LAST): 'e', ('all', 'RO', 2000): 'b'})
        self.assertEqual(row(page, 'RO')['all_flag'], 'p')
        self.assertEqual(script['flags'], {'all': {'RO': 'p'}, 'food': {'RO': 'e'}})
        self.assertEqual(script['history_flags'], {'RO': {'2000': 'b', str(LAST): 'p'}})
        self.assertIn(['Food and soft drinks', 'Romania', 'estimated'], page['other_flags'])


class RevisionTests(unittest.TestCase):
    def test_revisions_in_the_history_and_the_parts(self):
        _, old = assemble()
        _, new = assemble(values={('all', 'RO', 2010): 70.0, ('food', 'DE', LAST): 99.0})
        changes = m.revisions(old, new)
        self.assertIn([2010, 'RO', 'all', 134.0, 70.0], changes)
        self.assertIn([LAST, 'DE', 'food', 86.0, 99.0], changes)
        self.assertEqual(len(changes), 2)
        self.assertEqual(m.revisions(old, old), [])
        self.assertIsNone(m.revisions(None, new))


class FileTests(unittest.TestCase):
    def run_main(self, build):
        with tempfile.TemporaryDirectory() as tmp:
            page_path, script_path = os.path.join(tmp, 'page.json'), os.path.join(tmp, 'script.json')
            saved = (m.PAGE_JSON, m.SCRIPT_JSON, m.build)
            m.PAGE_JSON, m.SCRIPT_JSON, m.build = page_path, script_path, build
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    first = m.main()
                    before = [open(p, 'rb').read() for p in (page_path, script_path)]
                    second = m.main()
                    after = [open(p, 'rb').read() for p in (page_path, script_path)]
            finally:
                m.PAGE_JSON, m.SCRIPT_JSON, m.build = saved
        return first, second, before, after

    def test_an_unchanged_run_rewrites_nothing(self):
        first, second, before, after = self.run_main(lambda today: m.assemble(*downloads(), TODAY))
        self.assertEqual((first, second), (0, 0))
        self.assertEqual(before, after)
        page = json.loads(before[0])
        self.assertIsNone(page['revisions'])
        self.assertEqual(page['year'], LAST)

    def test_a_failed_run_leaves_the_files_as_they_were(self):
        calls = []

        def build(today):
            calls.append(today)
            if len(calls) > 1:
                raise m.DataError('broken')
            return m.assemble(*downloads(), TODAY)
        first, second, before, after = self.run_main(build)
        self.assertEqual((first, second), (0, 1))
        self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main()
