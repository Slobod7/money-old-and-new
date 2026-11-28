"""Run: python3 -m unittest tests/test_fuel_crude_updater.py. The crude oil script, on a workbook and a Brent series
made here, then the saved file against the fuel page's own history."""
import datetime as dt
import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m = load('crude', 'scripts/update-fuel-crude-data.py')
xlsx = load('fuel_tests', 'tests/test_fuel_updater.py').xlsx   # the fuel tests' minimal .xlsx maker
fuel = m.fuel

LATEST = dt.date(2026, 11, 23)       # the bulletin's latest Monday
TODAY = dt.date(2026, 11, 28)
WEEKS = 1100                         # back to October 2005
RATE = 1.25                          # dollars to the euro, every day
RISE = dt.date(2025, 6, 2)           # Brent steps from $50 to $100 on this Monday...
FALL = dt.date(2026, 7, 6)           # ...and from $100 to $70 on this one
CODES = ['EU'] + sorted(fuel.COUNTRIES)


def eur(dollars):
    """Dollars a barrel as whole euros per 1,000 litres, at RATE."""
    return m.whole(dollars / RATE / m.BARREL_LITRES * 1000)


def brent(day):
    return 50.0 if day < RISE else 100.0 if day < FALL else 70.0


def daily(last=dt.date(2026, 11, 24), price=brent):
    """EIA-like daily prices: every weekday from 20 May 1987, as update-oil-data.py's check expects."""
    out, d = [], dt.date(1987, 5, 20)
    while d <= last:
        if d.weekday() < 5:
            out.append((d, price(d)))
        d += dt.timedelta(days=1)
    return out


def rates(skip=()):
    out, d = {}, dt.date(1999, 1, 4)
    while d <= dt.date(2026, 11, 27):
        if d.weekday() < 5 and d not in skip:
            out[d.isoformat()] = RATE
        d += dt.timedelta(days=1)
    return out


def pretax(fuel_name, place, back):
    """The made-up price before tax: over the last 300 weeks it rises a tenth of a cent a week for petrol and two
    tenths for diesel; before that it holds."""
    return (900 if fuel_name == 'petrol' else 1000) + 4 * place - (1 if fuel_name == 'petrol' else 2) * min(back, 300)


def workbook(latest=LATEST, weeks=WEEKS, drop_weeks=(), blank=(), override=None):
    """The bulletin's sheet of prices without taxes, newest week first. blank: (code, back) pairs left empty;
    override: {(code, back, fuel): value} to put in instead."""
    head = ['Consumer prices']
    for code in CODES:
        head += [fuel.COLUMNS['without'].format(code, fuel.FUELS['petrol']), fuel.COLUMNS['without'].format(code, fuel.FUELS['diesel'])]
    rows = [head, ['Date'] + ['1000 l'] * (2 * len(CODES))]
    for back in range(weeks):
        if back in drop_weeks:
            continue
        row = [(latest - dt.timedelta(weeks=back) - dt.date(1899, 12, 30)).days]
        for place, code in enumerate(CODES):
            for f in ('petrol', 'diesel'):
                v = None if (code, back) in blank else pretax(f, place, back) + 0.25
                row.append((override or {}).get((code, back, f), v))
        rows.append(row)
    return xlsx({fuel.SHEETS['without']: rows})


def back_of(day):
    return (LATEST - dt.date.fromisoformat(day)).days // 7


class WeeklyCrude(unittest.TestCase):
    MONDAY = '2026-11-23'

    def test_the_seven_days_before_the_monday(self):
        # $100 on the five weekdays before, and prices on the Monday itself and the one before the window that must not count
        days = [(dt.date(2026, 11, 13), 500.0)] + [(dt.date(2026, 11, d), 100.0) for d in range(16, 21)] + [(dt.date(2026, 11, 23), 500.0)]
        got = m.weekly_crude([self.MONDAY], days, rates())
        self.assertAlmostEqual(got[self.MONDAY][0], 100 / RATE / m.BARREL_LITRES * 1000)
        self.assertEqual(got[self.MONDAY][1], 5)

    def test_each_day_at_its_own_rate_or_the_last_before(self):
        days = [(dt.date(2026, 11, 16), 100.0), (dt.date(2026, 11, 17), 100.0), (dt.date(2026, 11, 20), 80.0)]
        r = {'2026-11-16': 1.0, '2026-11-20': 1.6}   # none on the 17th: it takes the 16th's
        got = m.weekly_crude([self.MONDAY], days, r)
        self.assertAlmostEqual(got[self.MONDAY][0], (100 + 100 + 50) / 3 / m.BARREL_LITRES * 1000)

    def test_a_week_waits_until_brent_reaches_its_friday(self):
        days = [(dt.date(2026, 11, d), 100.0) for d in range(16, 20)]   # to Thursday the 19th
        self.assertEqual(m.weekly_crude([self.MONDAY], days, rates()), {})
        self.assertIn(self.MONDAY, m.weekly_crude([self.MONDAY], days + [(dt.date(2026, 11, 20), 100.0)], rates()))

    def test_a_week_with_no_prices_is_left_out(self):
        self.assertEqual(m.weekly_crude([self.MONDAY], [(dt.date(2026, 11, 2), 100.0), (dt.date(2026, 11, 25), 100.0)], rates()), {})

    def test_refuses_a_missing_or_implausible_rate_or_price(self):
        days = [(dt.date(2026, 11, 20), 100.0)]
        with self.assertRaises(m.DataError):
            m.weekly_crude([self.MONDAY], days, {})
        with self.assertRaises(m.DataError):
            m.weekly_crude([self.MONDAY], days, {'2026-11-20': 0.5})
        with self.assertRaises(m.DataError):
            m.weekly_crude([self.MONDAY], [(dt.date(2026, 11, 20), 1.0)], rates())   # a dollar a barrel


class Turns(unittest.TestCase):
    def test_finds_each_turn_of_a_quarter(self):
        # 100 to 130 is a rise of 30%, so 100 is the first extreme and is left out; then 130 is a high (once 97.5 is
        # reached), 80 a low (once 100 is), 110 a high (once 82.5 is), and the move since is a fall
        values = [100, 120, 130, 90, 95, 80, 110, 70]
        self.assertEqual(m.turns(values), ([2, 5, 6], 'fall'))

    def test_smaller_moves_are_not_turns(self):
        self.assertEqual(m.turns([100, 110, 90, 105, 80]), ([], 'fall'))   # 110 to 80 is 27%, but 110 is the first extreme
        self.assertEqual(m.turns([100, 120, 95, 110, 100]), ([], None))

    def test_a_new_extreme_moves_the_turn(self):
        self.assertEqual(m.turns([100, 60, 70, 50, 70, 40]), ([3, 4], 'fall'))


class Share(unittest.TestCase):
    def test_rounds_halves_up(self):
        self.assertEqual(m.share(-196, -181), 108)
        self.assertEqual(m.share(1, 200), 1)
        self.assertEqual(m.share(-3, 200), -1)

    def test_none_when_crude_barely_moved(self):
        self.assertIsNone(m.share(30, 49))
        self.assertIsNone(m.share(30, -49))
        self.assertEqual(m.share(25, 50), 50)


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = m.build(workbook(), daily(), rates(), TODAY)

    def test_runs_to_the_latest_week(self):
        d = self.data
        self.assertEqual((d['week'], d['bulletin_week'], d['brent_to']), ('2026-11-23', '2026-11-23', '2026-11-24'))
        first = LATEST - dt.timedelta(weeks=WEEKS - 1)
        self.assertEqual(d['from'], first.isoformat()[:7])
        self.assertEqual(d['months'], len(d['rows']))
        self.assertEqual(d['rows'][-1][0], '2026-11')
        self.assertEqual(d['month_weeks'], 4)   # 2, 9, 16 and 23 November

    def test_months_are_the_average_of_their_weeks(self):
        rows = {r[0]: r for r in self.data['rows']}
        self.assertEqual(rows['2020-03'][1], fuel.euros(eur(50)))
        self.assertEqual(rows['2026-01'][1], fuel.euros(eur(100)))
        # November 2026: four weeks, back 3 to 0. Petrol 897 to 900 averages 898.5, which rounds up; diesel 994 to 1,000 is 997
        self.assertEqual(rows['2026-11'][1:], [fuel.euros(eur(70)), fuel.euros(899), fuel.euros(997)])
        months = [r[0] for r in self.data['rows']]
        self.assertEqual(months, sorted(set(months)))

    def test_one_open_fall_from_the_first_week_at_100(self):
        legs = self.data['legs']
        self.assertEqual(len(legs), 1)   # the rise from $50 starts at the series' first week, so it isn't a swing
        leg = legs[0]
        self.assertEqual((leg['dir'], leg['from'], leg['to'], leg['open']), ('fall', '2025-06-09', '2026-11-23', True))
        change = eur(70) - eur(100)
        self.assertEqual(leg['crude'], {'start': fuel.euros(eur(100)), 'end': fuel.euros(eur(70)), 'change': fuel.cents(change),
                                        'size': fuel.cents(-change).lstrip('+'), 'way': 'fallen'})
        self.assertEqual(leg['pct'], '−30')
        weeks = back_of('2025-06-09')   # the price before tax rose a cent a week for petrol, two for diesel
        self.assertEqual(leg['petrol']['change'], fuel.cents(weeks))
        self.assertEqual(leg['petrol']['way'], 'risen')
        self.assertEqual(leg['petrol']['share'], m.share(weeks, change))
        self.assertEqual(leg['diesel']['change'], fuel.cents(2 * weeks))

    def test_countries_for_the_last_swing(self):
        d = self.data
        self.assertEqual([r[0] for r in d['countries']][:2], ['EU', 'AT'])   # the EU, then by name: Austria first
        self.assertEqual(len(d['countries']), 28)
        eu = d['countries'][0]
        leg = d['legs'][-1]
        self.assertEqual(eu[2:], [leg['petrol']['change'], leg['petrol']['share'], leg['diesel']['change'], leg['diesel']['share']])

    def test_scale_and_end_labels(self):
        d = self.data
        self.assertEqual(d['top'], 1.0)   # the highest month is the EU's diesel in November, 997, so the scale stops at €1.00
        self.assertEqual(d['ticks'], [['€0.00', 0.0], ['€0.20', 20.0], ['€0.40', 40.0], ['€0.60', 60.0], ['€0.80', 80.0], ['€1.00', 100.0]])
        self.assertEqual(d['ends'][1], ['petrol', '€0.899', 0.899])
        self.assertEqual([e[0] for e in d['ends']], ['diesel', 'petrol', 'crude'])
        heights = [e[2] for e in d['ends']]
        self.assertEqual(heights, sorted(heights, reverse=True))
        self.assertTrue(all(a - b >= d['top'] * m.END_GAP - 1e-9 for a, b in zip(heights, heights[1:])))

    def test_a_country_without_figures_gets_blanks(self):
        data = m.build(workbook(blank={('MT', 0)}), daily(), rates(), TODAY)
        malta = next(r for r in data['countries'] if r[0] == 'MT')
        self.assertEqual(malta[2:], [None, None, None, None])

    def test_brent_a_week_behind_is_fine_two_is_not(self):
        data = m.build(workbook(), daily(last=dt.date(2026, 11, 17)), rates(), TODAY)   # reaches the 13th, not the 20th
        self.assertEqual((data['week'], data['bulletin_week']), ('2026-11-16', '2026-11-23'))
        self.assertEqual(data['legs'][-1]['to'], '2026-11-16')
        with self.assertRaises(m.DataError):
            m.build(workbook(), daily(last=dt.date(2026, 11, 5)), rates(), TODAY)

    def test_refuses_a_stale_bulletin_a_short_one_or_a_missing_month(self):
        with self.assertRaises(m.DataError):
            m.build(workbook(latest=dt.date(2026, 10, 26)), daily(), rates(), TODAY)
        with self.assertRaises(m.DataError):
            m.build(workbook(weeks=900), daily(), rates(), TODAY)
        march = [back_of(d) for d in ('2020-03-02', '2020-03-09', '2020-03-16', '2020-03-23', '2020-03-30')]
        with self.assertRaises(m.DataError):
            m.build(workbook(drop_weeks=march), daily(), rates(), TODAY)

    def test_refuses_an_implausible_price_before_tax(self):
        with self.assertRaises(m.DataError):
            m.build(workbook(override={('EU', 0, 'petrol'): 50.0}), daily(), rates(), TODAY)   # 5 cents a litre
        with self.assertRaises(m.DataError):
            m.build(workbook(override={('DE', 0, 'diesel'): 18000.0}), daily(), rates(), TODAY)


class SavedFile(unittest.TestCase):
    """_data/fuel_crude.json as saved, against itself and against the fuel page's weekly history."""

    @classmethod
    def setUpClass(cls):
        cls.crude = json.loads((ROOT / '_data/fuel_crude.json').read_text())
        cls.fuel = json.loads((ROOT / 'assets/data/fuel.json').read_text())

    def test_months_run_without_a_gap(self):
        months = [r[0] for r in self.crude['rows']]
        self.assertEqual(months[0], self.crude['from'])
        self.assertEqual(len(months), self.crude['months'])
        for a, b in zip(months, months[1:]):
            y, mo = int(a[:4]), int(a[5:])
            self.assertEqual(b, '{:04d}-{:02d}'.format(y + mo // 12, mo % 12 + 1))
        self.assertTrue(all(0 < float(v) <= self.crude['top'] for r in self.crude['rows'] for v in r[1:]))

    def test_swings_alternate_and_the_last_is_open(self):
        legs = self.crude['legs']
        self.assertTrue(all(a['dir'] != b['dir'] and a['to'] == b['from'] for a, b in zip(legs, legs[1:])))
        self.assertEqual([l['open'] for l in legs], [False] * (len(legs) - 1) + [True])
        self.assertEqual(legs[-1]['to'], self.crude['week'])

    def test_the_last_swing_agrees_with_the_fuel_history(self):
        c, f = self.crude, self.fuel
        if c['week'] != f['week']:
            self.skipTest('the crude file trails the fuel history by a week')
        start = c['legs'][-1]['from']
        i0 = (dt.date.fromisoformat(start) - dt.date.fromisoformat(f['first_week'])).days // 7
        if i0 < 0:
            self.skipTest('the last swing starts before the fuel history')
        series = {s['code']: s for s in f['series']}
        for row in c['countries']:
            s = series[row[0]]
            for k, key in ((2, 'p0'), (4, 'd0')):
                a, b = s[key][i0], s[key][-1]
                self.assertEqual(row[k], None if a is None or b is None else fuel.cents(b - a), '{} {}'.format(row[0], key))


if __name__ == '__main__':
    unittest.main()
