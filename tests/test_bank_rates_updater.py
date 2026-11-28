"""The savings and mortgage rates updater, on synthetic figures only: no downloads.
Run from the repository root: python3 -m unittest tests/test_bank_rates_updater.py"""
import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import pathlib
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('bankrates', pathlib.Path(__file__).parents[1] / 'scripts/update-bank-rates-data.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

TODAY = dt.date(2026, 11, 28)
FIRST, LAST = '2026-01', '2026-09'
MONTHS = list(m.months(FIRST, LAST))
# The ECB's deposit rate on each date a change took effect: 2.00% from June 2025, then up a quarter point in June and
# September 2026, like the real thing
DFR = {'2025-06-11': 2.0, '2026-06-17': 2.25, '2026-09-16': 2.5}
# Euro area rates: flat until May, then each rises by its own step in each month to September
EA_START = {'overnight': 0.27, 'notice': 1.17, 'term': 1.92, 'mortgage': 3.45}
EA_STEP = {'overnight': 0.0075, 'notice': 0.0225, 'term': 0.1025, 'mortgage': 0.0425}
COUNTRY = {   # September's rates for two members; Belgium publishes no notice rate
    'AT': {'overnight': 0.46, 'notice': 2.05, 'term': 2.18, 'mortgage': 3.64},
    'BE': {'overnight': 0.07, 'notice': None, 'term': 2.48, 'mortgage': 3.76},
}


def ea_rate(item, month):
    rises = max(0, MONTHS.index(month) - MONTHS.index('2026-05'))
    return round(EA_START[item] + EA_STEP[item] * rises, 2)


def series(status=None, drop=()):
    """{item: {area: {month: (value, status)}}}, every area for every month."""
    out = {}
    for item in m.ITEMS:
        out[item] = {'U2': {k: (ea_rate(item, k), (status or {}).get(('U2', item, k), 'A')) for k in MONTHS if ('U2', item, k) not in drop}}
        for code, rates in COUNTRY.items():
            v = rates[item]
            out[item][code] = {k: (v, (status or {}).get((code, item, k), 'A') if v is not None else 'M') for k in MONTHS if (code, item, k) not in drop}
            if v is None:
                out[item][code] = {k: (None, 'M') for k in MONTHS}
    return out


def inflation(last=LAST):
    return {'cols': ['month', 'EA', 'AT', 'BE'], 'names': {'EA': 'Euro area', 'AT': 'Austria', 'BE': 'Belgium'},
            'headline': [[k, 3.8, 3.6, 4.5] for k in m.months('2025-01', last)]}


class Base(unittest.TestCase):
    def setUp(self):
        self.saved = m.FIRST_MONTH, m.MIN_COUNTRIES
        m.FIRST_MONTH, m.MIN_COUNTRIES = FIRST, 2

    def tearDown(self):
        m.FIRST_MONTH, m.MIN_COUNTRIES = self.saved


class Helpers(unittest.TestCase):
    def test_pct_never_shows_minus_zero(self):
        self.assertEqual(m.pct(-0.001), '0.00')
        self.assertEqual(m.pct(-0.01, 1), '0.0')
        self.assertEqual(m.pct(-0.5), '-0.50')
        self.assertEqual(m.pct(10), '10.00')

    def test_signed(self):
        self.assertEqual([m.signed(v) for v in (0.39, -0.1, 0.001, -0.004)], ['+0.39', '-0.10', '0.00', '0.00'])

    def test_dodge(self):
        self.assertEqual(m.dodge({'a': 3.0, 'b': 1.0}, 0.5, 0, 4), {'a': 3.0, 'b': 1.0})
        self.assertEqual(m.dodge({'a': 2.5, 'b': 2.3}, 0.4, 0, 4), {'a': 2.6, 'b': 2.2})
        # Three in a bunch spread out from the middle one; at the floor they are lifted clear of it
        self.assertEqual(m.dodge({'a': 2.1, 'b': 2.0, 'c': 1.9}, 0.4, 0, 4), {'a': 2.4, 'b': 2.0, 'c': 1.6})
        self.assertEqual(m.dodge({'a': 0.1, 'b': 0.0}, 0.4, 0, 4), {'a': 0.4, 'b': 0.0})

    def test_month_end_rate_is_the_rate_in_force_on_the_last_day(self):
        out = m.month_end_rates({'2026-05-31': 1.0, '2026-06-30': 1.5, '2026-07-01': 2.0}, '2026-05', '2026-07')
        self.assertEqual(out, {'2026-05': 1.0, '2026-06': 1.5, '2026-07': 2.0})
        with self.assertRaises(m.DataError):
            m.month_end_rates({'2026-06-01': 1.0}, '2026-05', '2026-06')

    def test_hiking_cycles(self):
        rates = dict(zip(m.months('2026-01', '2026-10'), [1.0, 1.0, 1.25, 1.5, 1.5, 1.25, 1.0, 1.0, 1.25, 1.25]))
        # From the month before the first rise to the month before the first cut; the last one still open
        self.assertEqual(m.hiking_cycles(rates, '2026-10'), [['2026-02', '2026-05', False], ['2026-08', '2026-10', True]])
        self.assertEqual(m.hiking_cycles(dict(zip(MONTHS[:3], [2.0, 1.5, 1.5])), '2026-03'), [])

    def test_parse_mir(self):
        text = ('KEY,FREQ,REF_AREA,TIME_PERIOD,OBS_VALUE,OBS_STATUS\n'
                'MIR.M.U2.B.L21.A.R.A.2250.EUR.N,M,U2,2026-09,0.30,P\n'
                'MIR.M.ES.B.L21.A.R.A.2250.EUR.N,M,ES,2026-09,0.16,A\n'
                'MIR.M.GR.B.L21.A.R.A.2250.EUR.N,M,GR,2026-09,,M\n')
        self.assertEqual(m.parse_mir(text, 'overnight'),
                         {'U2': {'2026-09': (0.30, 'P')}, 'ES': {'2026-09': (0.16, 'A')}, 'GR': {'2026-09': (None, 'M')}})
        with self.assertRaises(m.DataError):    # the ECB sent another series
            m.parse_mir(text, 'term')
        with self.assertRaises(m.DataError):    # no euro area figure
            m.parse_mir(text.replace('U2', 'IE'), 'overnight')


class Build(Base):
    def test_figures(self):
        out = m.build(series(), DFR, inflation(), TODAY)
        self.assertEqual((out['month'], out['from'], out['months'], out['deposit']), ('2026-09', FIRST, 9, '2.50'))
        self.assertEqual(out['cols'], ['month', 'ecb', 'overnight', 'notice', 'term', 'mortgage', 'inflation'])
        self.assertEqual(out['rows'][0], ['2026-01', '2.00', '0.27', '1.17', '1.92', '3.45', '3.8'])
        self.assertEqual(out['rows'][5][1], '2.25')     # June's rate is the one in force on 30 June
        self.assertEqual(out['rows'][-1], ['2026-09', '2.50', '0.30', '1.26', '2.33', '3.62', '3.8'])
        self.assertEqual(out['euro_area'], ['U2', 'Euro area', '0.30', '1.26', '2.33', '3.62', '3.8', '-1.5', False])
        self.assertEqual(out['countries'], [['AT', 'Austria', '0.46', '2.05', '2.18', '3.64', '3.6', '-1.4', False],
                                            ['BE', 'Belgium', '0.07', None, '2.48', '3.76', '4.5', '-2.0', False]])
        self.assertEqual(out['extremes']['term'], {'lowest': ['Austria', '2.18'], 'highest': ['Belgium', '2.48']})
        self.assertEqual(out['scale'], [0, 4])
        self.assertEqual(out['euro_area_real'], {'overnight': '-3.5', 'notice': '-2.5', 'term': '-1.5', 'mortgage': '-0.2'})
        # The chart's end labels: the ECB's 2.50% and term deposits' 2.33% are pushed apart, the others stay put
        self.assertEqual(out['ends'], [['mortgage', '3.62', 3.62], ['term', '2.33', 2.21], ['ecb', '2.50', 2.62], ['overnight', '0.30', 0.3]])

    def test_the_cycle_and_what_banks_passed_on(self):
        cycle, = m.build(series(), DFR, inflation(), TODAY)['cycles']
        self.assertEqual((cycle['from'], cycle['to'], cycle['open']), ('2026-05', '2026-09', True))
        self.assertEqual((cycle['label'], cycle['first_rise'], cycle['i0'], cycle['i1']), ('2026', '2026-06', 5, 9))
        self.assertEqual(cycle['ecb'], {'start': '2.00', 'peak': '2.50', 'peak_month': '2026-09', 'change': '+0.50', 'share': 100})
        self.assertEqual(cycle['overnight'], {'start': '0.27', 'peak': '0.30', 'peak_month': '2026-09', 'change': '+0.03', 'share': 6})
        self.assertEqual(cycle['term']['change'], '+0.41')
        self.assertEqual(cycle['term']['share'], 82)

    def test_latest_month_is_the_last_with_every_euro_area_rate(self):
        out = m.build(series(drop={('U2', 'mortgage', '2026-09')}), DFR, inflation(), TODAY)
        self.assertEqual(out['month'], '2026-08')
        out = m.build(series(status={('U2', 'term', '2026-09'): 'E'}), DFR, inflation(), TODAY)
        self.assertEqual(out['month'], '2026-08')

    def test_provisional_figures_are_flagged(self):
        out = m.build(series(status={('U2', 'overnight', '2026-09'): 'P', ('BE', 'term', '2026-09'): 'P'}), DFR, inflation(), TODAY)
        self.assertTrue(out['euro_area'][-1])
        self.assertEqual([r[-1] for r in out['countries']], [False, True])

    def test_refuses_bad_data(self):
        cases = {
            'stale': (series(), DFR, inflation(), dt.date(2027, 3, 1)),
            'no inflation for the month': (series(), DFR, inflation('2026-08'), TODAY),
            'a gap in the euro area history': (series(drop={('U2', 'notice', '2026-03')}), DFR, inflation(), TODAY),
            'no ECB rate before the start': (series(), {'2026-02-04': 2.0}, inflation(), TODAY),
            'too few countries': (series(), DFR, inflation(), TODAY, 3),
            'a country without a term rate': (series(status={('AT', 'term', '2026-09'): 'Q'}), DFR, inflation(), TODAY),
        }
        for name, args in cases.items():
            with self.subTest(name):
                if len(args) == 5:
                    m.MIN_COUNTRIES = args[4]
                    args = args[:4]
                with self.assertRaises(m.DataError):
                    m.build(*args)
                m.MIN_COUNTRIES = 2

    def test_refuses_an_implausible_rate(self):
        data = series()
        data['mortgage']['AT']['2026-09'] = (36.4, 'A')    # a misplaced decimal point
        with self.assertRaises(m.DataError):
            m.build(data, DFR, inflation(), TODAY)


class Main(Base):
    """main() writes the file, rewrites nothing when nothing changed, and leaves the file alone when a download fails."""
    def setUp(self):
        super().setUp()
        self.dir = tempfile.TemporaryDirectory()
        self.saved_paths = m.OUT_JSON, m.INFLATION_JSON, m.fetch, m.oil.ecb_series
        m.OUT_JSON = os.path.join(self.dir.name, 'bank_rates.json')
        m.INFLATION_JSON = os.path.join(self.dir.name, 'inflation_by_country.json')
        with open(m.INFLATION_JSON, 'w') as f:
            json.dump(inflation(), f)
        data = series()

        def fetch(url):
            item = next(i for i, (key, _) in m.ITEMS.items() if '.B.{}.R.'.format(key) in url)
            lines = ['KEY,REF_AREA,TIME_PERIOD,OBS_VALUE,OBS_STATUS']
            for area, values in data[item].items():
                for k, (v, st) in values.items():
                    lines.append('MIR.M.{}.B.{}.R.A.2250.EUR.N,{},{},{},{}'.format(area, m.ITEMS[item][0], area, k, '' if v is None else v, st))
            return ('\n'.join(lines) + '\n').encode()
        m.fetch = fetch
        m.oil.ecb_series = lambda key: dict(DFR, **{'20{:02d}-01-01'.format(y): 1.0 for y in range(1, 23)})

    def tearDown(self):
        m.OUT_JSON, m.INFLATION_JSON, m.fetch, m.oil.ecb_series = self.saved_paths
        self.dir.cleanup()
        super().tearDown()

    def run_main(self, today=TODAY):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = m.main(today)
        return code, out.getvalue() + err.getvalue()

    def test_writes_then_leaves_alone(self):
        code, text = self.run_main()
        self.assertEqual(code, 0, text)
        first = pathlib.Path(m.OUT_JSON).read_text()
        self.assertEqual(json.loads(first)['updated'], '2026-11-28')
        code, text = self.run_main(dt.date(2026, 11, 30))
        self.assertEqual(code, 0)
        self.assertIn('No change', text)
        self.assertEqual(pathlib.Path(m.OUT_JSON).read_text(), first)

    def test_a_failed_download_changes_nothing(self):
        self.run_main()
        first = pathlib.Path(m.OUT_JSON).read_text()

        def broken(url):
            raise OSError('timed out')
        m.fetch = broken
        code, text = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn('NOT updated', text)
        self.assertEqual(pathlib.Path(m.OUT_JSON).read_text(), first)


if __name__ == '__main__':
    unittest.main()
