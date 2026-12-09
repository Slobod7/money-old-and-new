"""The minimum-wage-vs-inflation updater, on synthetic figures only: no downloads.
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

spec = importlib.util.spec_from_file_location(
    'pay_vs_prices', pathlib.Path(__file__).parents[1] / 'scripts/update-minimum-wage-vs-inflation-data.py'
)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

TODAY = dt.date(2026, 12, 9)
W_UPDATED = '2026-07-31'
P_UPDATED = '2026-12-01'
AT = {code: geo for code, geo, _ in m.COUNTRIES}
RATED = [code for code, _, _ in m.COUNTRIES if code not in m.NO_NATIONAL]
LAST = '2026-S2'


def downloads(last=LAST, wages=None, hicp=None, w_flags=None, p_flags=None, drop_w=(), drop_p=(),
              none=m.NO_NATIONAL, late=('CY', '2023-S1'), skip=()):
    """Synthetic Eurostat wage and HICP answers handed to assemble().
    By default each rated country starts at wage 1000 in 2015-S1 and rises steadily, while HICP rises 2% per half-year,
    so tests can override individual countries cleanly."""
    keys = [p for p in m.periods(m.FIRST_PERIOD, last) if p not in skip]
    month_keys = [m.period_month(p) for p in keys]
    w_values, w_marks = {}, {}
    rated = [code for code, _, _ in m.COUNTRIES if code not in none]
    late_code, late_from = late if late else (None, None)
    for idx, code in enumerate(rated):
        geo = AT[code]
        w_values[geo], w_marks[geo] = {}, {}
        for t, p in enumerate(keys):
            if code == late_code and p < late_from:
                w_marks[geo][p] = 'm'
                continue
            if (code, p) in drop_w:
                continue
            # Distinct gentle growth by country index so order is deterministic
            w_values[geo][p] = round(1000 + (idx + 5) * t * 10, 2)
    for code in none:
        geo = AT[code]
        w_values[geo] = {}
        w_marks[geo] = {p: 'm' for p in keys}
    for code, overrides in (wages or {}).items():
        w_values[AT[code]].update(overrides)
    for (code, p), mark in (w_flags or {}).items():
        w_marks[AT[code]][p] = mark

    p_values = {k: {} for k, _, _, _ in m.PRICES}
    p_marks = {k: {} for k, _, _, _ in m.PRICES}
    for p_key, _, _, _ in m.PRICES:
        for code, geo, _ in m.COUNTRIES:
            p_values[p_key][geo] = {
                mk: round(70.0 + t * 1.5, 2) for t, mk in enumerate(month_keys) if (p_key, code, mk) not in drop_p
            }
            p_marks[p_key][geo] = {}
    for (p_key, code), overrides in (hicp or {}).items():
        p_values[p_key][AT[code]].update(overrides)
    for (p_key, code, mk), mark in (p_flags or {}).items():
        p_marks[p_key][AT[code]][mk] = mark
    return w_values, w_marks, W_UPDATED, keys, p_values, p_marks, P_UPDATED


def assemble(*args, today=TODAY, **kw):
    return m.assemble(*downloads(*args, **kw), today)


def wages_jsonstat(ids=None, freq='S', currency='NAC', period='2026-S2', status=None, value=None):
    geos, times = ['AT', 'RO'], ['2026-S1', period]
    cells, marks = {'2': 4050.0, '3': 4325.0}, {'0': 'm', '1': 'm'}
    cells.update(value or {})
    marks.update(status or {})
    return json.dumps({
        'updated': '2026-07-31T11:00:00+0200',
        'id': ids or ['freq', 'currency', 'geo', 'time'],
        'size': [1, 1, 2, 2],
        'value': cells,
        'status': marks,
        'dimension': {
            'freq': {'category': {'index': {freq: 0}}},
            'currency': {'category': {'index': {currency: 0}}},
            'geo': {'category': {'index': {g: i for i, g in enumerate(geos)}}},
            'time': {'category': {'index': {p: i for i, p in enumerate(times)}}},
        },
    })


def hicp_jsonstat(category='TOTAL', unit='I25', ids=None, status=None, month='2026-07'):
    geos, times = ['DE', 'RO'], ['2019-01', month]
    cells = {'0': 78.4, '1': 103.2, '2': 66.21, '3': 108.08}
    marks = dict(status or {})
    return json.dumps({
        'updated': '2026-12-01T11:00:00+0100',
        'id': ids or ['freq', 'unit', 'coicop18', 'geo', 'time'],
        'size': [1, 1, 1, 2, 2],
        'value': cells,
        'status': marks,
        'dimension': {
            'freq': {'category': {'index': {'M': 0}}},
            'unit': {'category': {'index': {unit: 0}}},
            'coicop18': {'category': {'index': {category: 0}}},
            'geo': {'category': {'index': {g: i for i, g in enumerate(geos)}}},
            'time': {'category': {'index': {t: i for i, t in enumerate(times)}}},
        },
    })


class ReadEurostatTests(unittest.TestCase):
    def test_reads_wages_and_rejects_bad_layout_or_flags(self):
        vals, flags, updated, periods = m.read_wages(wages_jsonstat())
        self.assertEqual(vals, {'AT': {}, 'RO': {'2026-S1': 4050, '2026-S2': 4325}})
        self.assertIsInstance(vals['RO']['2026-S1'], int)
        self.assertEqual(flags['AT'], {'2026-S1': 'm', '2026-S2': 'm'})
        self.assertEqual((updated, periods), ('2026-07-31', ['2026-S1', '2026-S2']))
        with self.assertRaisesRegex(m.DataError, 'layout'):
            m.read_wages(wages_jsonstat(ids=['freq', 'unit', 'geo', 'time']))
        with self.assertRaisesRegex(m.DataError, 'currency'):
            m.read_wages(wages_jsonstat(currency='EUR'))
        with self.assertRaisesRegex(m.DataError, 'Unexpected wage flag'):
            m.read_wages(wages_jsonstat(status={'3': 'u'}))
        with self.assertRaisesRegex(m.DataError, 'flagged "m"'):
            m.read_wages(wages_jsonstat(value={'0': 1000}))

    def test_reads_hicp_and_rejects_bad_unit_or_flags(self):
        vals, flags, updated = m.read_hicp(hicp_jsonstat(status={'0': 'e'}), 'TOTAL')
        self.assertEqual(vals['RO'], {'2019-01': 66.21, '2026-07': 108.08})
        self.assertEqual(flags['DE'], {'2019-01': 'e'})
        self.assertEqual(updated, '2026-12-01')
        with self.assertRaisesRegex(m.DataError, 'unit'):
            m.read_hicp(hicp_jsonstat(unit='RCH_A'), 'TOTAL')
        with self.assertRaisesRegex(m.DataError, 'coicop18'):
            m.read_hicp(hicp_jsonstat(category='FOOD'), 'TOTAL')
        with self.assertRaisesRegex(m.DataError, 'Unexpected HICP flag'):
            m.read_hicp(hicp_jsonstat(status={'2': 'z'}), 'TOTAL')


class ArithmeticAndScaleTests(unittest.TestCase):
    def test_exact_real_change_formula_and_rounding(self):
        # Wage doubles (+100%), prices rise 50%: (2.0 / 1.5) - 1 = +33.333% -> +33.3%
        self.assertEqual(m.pct_tenths(2000, 1000), 1000)
        self.assertEqual(m.pct_tenths(150, 100), 500)
        self.assertEqual(m.real_tenths(2000, 1000, 150, 100), 333)
        self.assertEqual(m.signed_pct(333), '+33.3%')
        # Real spot checks from Eurostat 2019-S1 to 2026-S2
        self.assertEqual(m.real_tenths(4325, 2080, 108.08, 66.21), 274)      # Romania +27.4%
        self.assertEqual(m.real_tenths(2343, 1561, 103.20, 78.40), 140)      # Germany +14.0%
        self.assertEqual(m.real_tenths(620, 286, 105.08, 72.59), 498)        # Bulgaria +49.8%
        self.assertEqual(m.real_tenths(994, 762, 105.38, 79.89), -11)        # Malta -1.1%
        self.assertEqual(m.signed_pct(-11), '−1.1%')
        self.assertEqual(m.signed_pct(0), '0.0%')
        # Index rebasing
        self.assertEqual(m.index_tenths(4325, 2080), 2079)
        self.assertEqual(m.index_tenths(108.08, 66.21), 1632)

    def test_diverging_and_index_scales(self):
        self.assertEqual(m.diverging_scale([-11, 498]), [-10, 50, 10, 16.67])
        self.assertEqual(m.diverging_scale([50, 320]), [0, 40, 10, 0.0])
        self.assertEqual(m.diverging_scale([-215, 355]), [-40, 40, 20, 50.0])
        self.assertEqual(m.diverging_scale([-14, 1576]), [-40, 160, 40, 20.0])
        self.assertEqual(m.index_scale([100.0, 216.8]), [100, 220, 20])
        self.assertEqual(m.index_scale([98.0, 124.0]), [95, 125, 5])
        self.assertEqual(m.index_scale([100.0, 443.6]), [100, 500, 100])

    def test_romania_pre_2018_tax_shift_note(self):
        self.assertIn('1,450 to 1,900 lei', m.row_note('RO', '2015-01-01')[0])
        self.assertIn('1,450 to 1,900 lei', m.row_note('RO', '2015-01-01')[1])
        self.assertEqual(m.row_note('RO', '2019-01-01'), ('', ''))
        self.assertEqual(m.row_note('DE', '2015-01-01'), ('', ''))
        s15 = m.country_sentence('RO', 'Romania', '2015-01-01', 'all-item prices', 3436, 722, 1576, 'rate')
        s19 = m.country_sentence('RO', 'Romania', '2019-01-01', 'all-item prices', 1079, 632, 274, 'rate')
        self.assertIn('1,450 to 1,900 lei', s15)
        self.assertNotIn('1,450 to 1,900 lei', s19)


class AssembleAndGuardTests(unittest.TestCase):
    def test_cyprus_late_entrant_and_five_no_national_countries(self):
        page, script = assemble()
        r = page['ranking']
        self.assertEqual((page['period'], page['date'], page['month']), (LAST, '2026-07-01', '2026-07'))
        self.assertEqual((page['with_rate'], page['total']), (22, 27))
        self.assertEqual(r['count'], 21)
        self.assertEqual([x['code'] for x in r['late']], ['CY'])
        self.assertEqual(r['late'][0]['first_period'], '2023-S1')
        self.assertEqual([x['code'] for x in r['none']], ['AT', 'DK', 'FI', 'IT', 'SE'])
        self.assertEqual(len(r['table_rows']), 27)
        self.assertEqual(script['first_rated'], {'CY': '2023-S1'})

    def test_holds_back_when_newer_wage_lacks_matching_hicp(self):
        # 2027-S1 wages exist, but 2027-01 HICP for RO is missing yet: hold at 2026-S2 and record pending
        page, script = assemble(last='2027-S1', drop_p=[('all', 'RO', '2027-01')], today=dt.date(2027, 2, 1))
        self.assertEqual(page['period'], LAST)
        self.assertEqual(page['pending']['period'], '2027-S1')
        self.assertEqual(page['pending']['missing_prices'], ['Romania'])
        self.assertEqual(script['periods'][-1], LAST)

    def test_euro_changeover_discontinuity_stops_the_script(self):
        # An unconverted lev/euro changeover drop (~0.51x) or jump (~1.96x) triggers the continuity guard
        with self.assertRaisesRegex(m.DataError, 'currency break'):
            assemble(wages={'BG': {'2026-S1': 1100, '2026-S2': 1100}})   # ~0.49x of 2260
        with self.assertRaisesRegex(m.DataError, 'currency break'):
            assemble(wages={'BG': {'2026-S1': 4500, '2026-S2': 4500}})   # ~1.99x of 2260

    def test_missing_no_national_change_and_staleness_stop_the_script(self):
        with self.assertRaisesRegex(m.DataError, 'NO_NATIONAL'):
            assemble(none=('AT', 'DK', 'FI', 'SE'))
        with self.assertRaisesRegex(m.DataError, 'stale'):
            assemble(today=dt.date(2027, 6, 1))
        with self.assertRaisesRegex(m.DataError, 'missing HICP food'):
            assemble(drop_p=[('food', 'DE', '2020-01')])


class MainTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.saved = (m.build, m.PAGE_JSON, m.SCRIPT_JSON)
        self.addCleanup(lambda: setattr(m, 'build', self.saved[0]) or setattr(m, 'PAGE_JSON', self.saved[1]) or setattr(m, 'SCRIPT_JSON', self.saved[2]))
        m.PAGE_JSON = os.path.join(self.folder.name, '_data', 'minimum_wage_vs_inflation.json')
        m.SCRIPT_JSON = os.path.join(self.folder.name, 'assets', 'data', 'minimum-wage-vs-inflation.json')

    def run_main(self, build):
        m.build = build
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = m.main()
        return code, out.getvalue() + err.getvalue()

    def test_writes_once_idempotent_and_preserves_files_on_failure(self):
        good = lambda today: assemble()
        code, said = self.run_main(good)
        self.assertEqual(code, 0)
        self.assertIn('Wrote', said)
        before = [pathlib.Path(p).read_bytes() for p in (m.PAGE_JSON, m.SCRIPT_JSON)]
        code, said = self.run_main(good)
        self.assertEqual(code, 0)
        self.assertIn('No change', said)
        self.assertEqual([pathlib.Path(p).read_bytes() for p in (m.PAGE_JSON, m.SCRIPT_JSON)], before)

        def fail(today):
            raise m.DataError('Eurostat unreachable')
        code, said = self.run_main(fail)
        self.assertEqual(code, 1)
        self.assertIn('NOT updated', said)
        self.assertEqual([pathlib.Path(p).read_bytes() for p in (m.PAGE_JSON, m.SCRIPT_JSON)], before)


class StoredFileTests(unittest.TestCase):
    def test_stored_files_agree_and_cover_all_27_countries(self):
        root = pathlib.Path(__file__).parents[1]
        page = json.loads((root / '_data/minimum_wage_vs_inflation.json').read_text(encoding='utf-8'))
        script = json.loads((root / 'assets/data/minimum-wage-vs-inflation.json').read_text(encoding='utf-8'))
        for key in ('updated', 'source_updated', 'period', 'date', 'month', 'starts', 'default_start',
                    'prices_list', 'default_price', 'default_country', 'countries', 'no_national',
                    'first_rated', 'periods', 'months', 'status', 'wages', 'hicp'):
            self.assertEqual(page[key], script[key], key)
        self.assertEqual(len(page['ranking']['table_rows']), 27)
        self.assertEqual(sorted(r['code'] for r in page['ranking']['table_rows']), sorted(AT))
        self.assertEqual(page['periods'][-1], page['period'])


if __name__ == '__main__':
    unittest.main()
