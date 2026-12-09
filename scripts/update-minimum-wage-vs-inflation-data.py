#!/usr/bin/env python3
"""Update the data behind the minimum-wage-vs-inflation page (data/minimum-wage-vs-inflation.html and its three
includes: pay-vs-prices-ranking.html, pay-vs-prices-country.html and pay-vs-prices-table.html).

Downloads, with no API key:
  - earn_mw_cur   from Eurostat: monthly minimum wages, gross, twice a year (on 1 January, "S1", and on 1 July, "S2"),
                  in national currency (NAC), for the 27 EU countries, from 2015-S1. For euro countries (including
                  Croatia since 2023 and Bulgaria since 2026), Eurostat's NAC series is euro-fixed throughout at the
                  irrevocable changeover rate, so there is no break at changeover and no exchange-rate distortion.
  - prc_hicp_minr from Eurostat: HICP monthly index (unit I25, 2025 = 100), for the 27 EU countries, from 2015-01, in
                  three categories (coicop18): all items (TOTAL), food including alcohol and tobacco (FOOD), and energy
                  (NRG). This is Eurostat's live monthly HICP dataset (prc_hicp_midx stopped at December 2025).

Writes:
  _data/minimum_wage_vs_inflation.json          everything Jekyll draws for the opening view (1 January 2019, all
                                                items): the hero diverging bar chart, the default country's indexed
                                                series, the full 27-country table, summaries, and all half-yearly figures
  assets/data/minimum-wage-vs-inflation.json    the half-yearly wage and HICP series for the page's script
                                                (assets/js/minimum-wage-vs-inflation.js)

Run it from the repository root:   python3 scripts/update-minimum-wage-vs-inflation-data.py
Standard library only. It reuses the download and file helpers of update-oil-data.py, so it follows the same rules:
every download is checked, and if one fails or looks wrong the script stops with an error and leaves both files
exactly as they were. When nothing in the data has changed, it rewrites nothing.

The page makes one calculation on Eurostat's published figures:
  real change = (1 + wage change) / (1 + price change) - 1
where wage change is the ratio of gross monthly minimum wages in national currency and price change is the ratio of
Eurostat's HICP index for the matching months (January for S1, July for S2). Five EU countries have no national minimum
wage (Eurostat flags them "m"), and Cyprus introduced one on 1 January 2023; none of them are given invented figures.
"""

import datetime as dt
import importlib.util
import json
import math
import os
import re
import sys

_spec = importlib.util.spec_from_file_location('update_oil_data', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'update-oil-data.py'))
oil = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(oil)
DataError, check, fetch = oil.DataError, oil.check, oil.fetch

ROOT = oil.ROOT
PAGE_JSON = os.path.join(ROOT, '_data', 'minimum_wage_vs_inflation.json')
SCRIPT_JSON = os.path.join(ROOT, 'assets', 'data', 'minimum-wage-vs-inflation.json')

# The page's code, Eurostat's code and the name, alphabetically by name
COUNTRIES = [
    ('AT', 'AT', 'Austria'), ('BE', 'BE', 'Belgium'), ('BG', 'BG', 'Bulgaria'), ('HR', 'HR', 'Croatia'),
    ('CY', 'CY', 'Cyprus'), ('CZ', 'CZ', 'Czechia'), ('DK', 'DK', 'Denmark'), ('EE', 'EE', 'Estonia'),
    ('FI', 'FI', 'Finland'), ('FR', 'FR', 'France'), ('DE', 'DE', 'Germany'), ('GR', 'EL', 'Greece'),
    ('HU', 'HU', 'Hungary'), ('IE', 'IE', 'Ireland'), ('IT', 'IT', 'Italy'), ('LV', 'LV', 'Latvia'),
    ('LT', 'LT', 'Lithuania'), ('LU', 'LU', 'Luxembourg'), ('MT', 'MT', 'Malta'), ('NL', 'NL', 'Netherlands'),
    ('PL', 'PL', 'Poland'), ('PT', 'PT', 'Portugal'), ('RO', 'RO', 'Romania'), ('SK', 'SK', 'Slovakia'),
    ('SI', 'SI', 'Slovenia'), ('ES', 'ES', 'Spain'), ('SE', 'SE', 'Sweden'),
]

# Countries with no national minimum wage, which Eurostat flags "m". If Eurostat's list changes, the script stops.
NO_NATIONAL = ('AT', 'DK', 'FI', 'IT', 'SE')

# Countries outside the euro: the national currency Eurostat reports in NAC, how the page formats it, and its name.
# Euro-area countries (including Croatia since 2023 and Bulgaria since 2026) are euro-fixed in euros throughout.
CURRENCIES = {
    'CZ': ['CZK', '{} Kč', 'Czech koruny'],
    'DK': ['DKK', '{} kr', 'Danish kroner'],
    'HU': ['HUF', '{} Ft', 'Hungarian forints'],
    'PL': ['PLN', '{} zł', 'Polish złoty'],
    'RO': ['RON', '{} lei', 'Romanian lei'],
    'SE': ['SEK', '{} kr', 'Swedish kronor'],
}

# Start dates offered on the page: key, wage half-year, matching HICP month, label
STARTS = [
    ('2015', '2015-S1', '2015-01', '1 January 2015'),
    ('2019', '2019-S1', '2019-01', '1 January 2019'),
    ('2021', '2021-S1', '2021-01', '1 January 2021'),
]
DEFAULT_START = '2019'

# Price categories: key, Eurostat coicop18 code, tab label, sentence phrase
PRICES = [
    ('all', 'TOTAL', 'All items', 'all-item prices'),
    ('food', 'FOOD', 'Food', 'food prices'),
    ('energy', 'NRG', 'Energy', 'energy prices'),
]
DEFAULT_PRICE = 'all'

WAGES_URL = ('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/earn_mw_cur'
             '?format=JSON&lang=EN&freq=S&currency=NAC&{}&sinceTimePeriod={}')
HICP_URL = ('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_minr'
            '?format=JSON&lang=EN&freq=M&unit=I25&coicop18={}&{}&sinceTimePeriod={}')

FIRST_PERIOD = '2015-S1'
FIRST_MONTH = '2015-01'
STALE_MONTHS = 10               # the matched half-year may be this old (1 July to the next May)
WAGE_BOUNDS = (10, 10000000)    # national-currency gross monthly wage outside this range is a fault
HICP_BOUNDS = (20, 500)         # HICP index (2025 = 100) since 2015 outside this range is a fault
# Maximum believable six-month move in a country's own-currency minimum wage: guards against an unconverted currency
# break at euro changeover (1.96x for Bulgaria, 7.53x for Croatia) while allowing real statutory jumps (e.g. Lithuania
# +38.8% in Jan 2019 and Romania +31.0% in Jan 2018 when social contributions shifted).
WAGE_JUMP = (0.7, 1.6)
MIN_WITH_RATE = 20

WAGE_FLAGS = {'e': 'estimated', 'p': 'provisional', 'b': 'break in series', 'd': 'definition differs', 'm': 'no national minimum wage'}
HICP_FLAGS = {'e': 'estimated', 'p': 'provisional', 'b': 'break in series', 'd': 'definition differs'}

# Gridline steps for the hero diverging bar chart and the country indexed-to-100 line chart
BAR_STEPS = (5, 10, 20, 40, 50, 100)
BAR_MAX_SPANS = 6
INDEX_STEPS = (5, 10, 20, 25, 50, 100)
INDEX_MAX_SPANS = 6

SOURCES = {
    'wages': 'Eurostat, monthly minimum wages, bi-annual data (earn_mw_cur): gross monthly amounts in national currency '
             '(NAC; euro-fixed throughout for euro-area members), on 1 January (S1) and 1 July (S2).',
    'prices': 'Eurostat, harmonised index of consumer prices, monthly index (prc_hicp_minr, unit I25, 2025 = 100): '
              'all items (TOTAL), food including alcohol and tobacco (FOOD) and energy (NRG).',
}


# Reading Eurostat's answers -----------------------------------------------------------------------

def read_wages(text):
    """Eurostat earn_mw_cur JSON-stat as ({geo: {period: value}}, {geo: {period: flags}}, updated, [periods])."""
    data = json.loads(text)
    ids = data.get('id', [])
    check(ids == ['freq', 'currency', 'geo', 'time'], "Eurostat earn_mw_cur layout has changed: {}".format(ids))
    size = dict(zip(ids, data['size']))
    dims = data['dimension']
    for name, want in (('freq', 'S'), ('currency', 'NAC')):
        got = list(dims[name]['category']['index'])
        check(got == [want], 'Eurostat earn_mw_cur returned {} {} instead of {}'.format(name, got, want))
    geos = dims['geo']['category']['index']
    times = dims['time']['category']['index']
    for period in times:
        check(re.match(r'^\d{4}-S[12]$', period), 'Eurostat earn_mw_cur returned period {!r}, not a half-year'.format(period))
    cells = data.get('value')
    check(isinstance(cells, dict) and cells, 'Eurostat earn_mw_cur returned no figures')
    marks = data.get('status') or {}
    values, flags = {}, {}
    for geo, g in geos.items():
        values[geo], flags[geo] = {}, {}
        for period, t in times.items():
            cell = str(g * size['time'] + t)
            mark = str(marks.get(cell, ''))
            unknown = set(mark) - set(WAGE_FLAGS)
            check(not unknown, 'Unexpected wage flag {!r} on {} {}'.format(mark, geo, period))
            value = cells.get(cell)
            if value is not None:
                check('m' not in mark, '{} {} has a wage figure but is flagged "m"'.format(geo, period))
                value = float(value)
                values[geo][period] = int(value) if value.is_integer() else value
            if mark:
                flags[geo][period] = mark
    updated = str(data.get('updated', ''))[:10]
    dt.date.fromisoformat(updated)
    return values, flags, updated, sorted(times, key=times.get)


def read_hicp(text, category):
    """Eurostat prc_hicp_minr (unit=I25) JSON-stat as ({geo: {month: value}}, {geo: {month: flags}}, updated)."""
    data = json.loads(text)
    ids = data.get('id', [])
    check(ids == ['freq', 'unit', 'coicop18', 'geo', 'time'], "Eurostat prc_hicp_minr layout has changed: {}".format(ids))
    size = dict(zip(ids, data['size']))
    dims = data['dimension']
    for name, want in (('freq', 'M'), ('unit', 'I25'), ('coicop18', category)):
        got = list(dims[name]['category']['index'])
        check(got == [want], 'Eurostat prc_hicp_minr returned {} {} instead of {}'.format(name, got, want))
    cells = data.get('value')
    check(isinstance(cells, dict) and cells, 'Eurostat prc_hicp_minr returned no figures for {}'.format(category))
    marks = data.get('status') or {}
    geos = dims['geo']['category']['index']
    times = dims['time']['category']['index']
    values, flags = {}, {}
    for geo, g in geos.items():
        values[geo], flags[geo] = {}, {}
        for month, t in times.items():
            cell = str(g * size['time'] + t)
            if cells.get(cell) is not None:
                check(re.match(r'^\d{4}-\d{2}$', month), 'Eurostat prc_hicp_minr returned {!r}, not a month'.format(month))
                mark = str(marks.get(cell, ''))
                unknown = set(mark) - set(HICP_FLAGS)
                check(not unknown, 'Unexpected HICP flag {!r} on {} {} {}'.format(mark, geo, category, month))
                values[geo][month] = float(cells[cell])
                if mark:
                    flags[geo][month] = mark
    updated = str(data.get('updated', ''))[:10]
    dt.date.fromisoformat(updated)
    return values, flags, updated


# Half-years and dates -----------------------------------------------------------------------------

def period_date(period):
    """2026-S2 is 2026-07-01; 2026-S1 is 2026-01-01."""
    return '{}-{}-01'.format(period[:4], '01' if period.endswith('S1') else '07')


def period_month(period):
    """2026-S2 matches HICP month 2026-07; 2026-S1 matches 2026-01."""
    return '{}-{}'.format(period[:4], '01' if period.endswith('S1') else '07')


def periods(first, last):
    """Every half-year from first to last, in order."""
    y, h = int(first[:4]), int(first[-1])
    while '{}-S{}'.format(y, h) <= last:
        yield '{}-S{}'.format(y, h)
        y, h = (y + 1, 1) if h == 2 else (y, 2)


def short_period(period):
    return ('Jan ' if period.endswith('S1') else 'Jul ') + period[:4]


def long_date(iso):
    d = dt.date.fromisoformat(iso)
    return '{} {}'.format(d.day, d.strftime('%B %Y'))


def month_name(ym):
    d = dt.date.fromisoformat(ym + '-01')
    return d.strftime('%B %Y')


# Exact arithmetic and formatting (mirrored in assets/js/minimum-wage-vs-inflation.js) -------------

def _round_tenths(num, den):
    """Round 1000 * num / den to the nearest integer (half away from zero)."""
    n = 1000 * num
    q = (2 * abs(n) + den) // (2 * den)
    return q if n >= 0 else -q


def pct_tenths(now, start):
    """Percentage change from start to now, in tenths of a percent, exact whole-number rounding."""
    a, b = int(round(now * 100)), int(round(start * 100))
    return _round_tenths(a - b, b)


def real_tenths(w_now, w_start, p_now, p_start):
    """Real change = (1 + wage_change) / (1 + price_change) - 1, in tenths of a percent, exact integer rounding."""
    w1, w0 = int(round(w_now * 100)), int(round(w_start * 100))
    p1, p0 = int(round(p_now * 100)), int(round(p_start * 100))
    return _round_tenths(w1 * p0 - w0 * p1, w0 * p1)


def index_tenths(now, start):
    """Index value with start = 100, in tenths (e.g. 127.4 -> 1274), rounded half up."""
    a, b = int(round(now * 100)), int(round(start * 100))
    return (2000 * a + b) // (2 * b)


def tenths_abs(t):
    t = abs(t)
    return '{}.{}'.format(t // 10, t % 10)


def signed_pct(t):
    """Signed percentage with a real minus sign; 0.0% has no sign."""
    if t == 0:
        return '0.0%'
    return ('+' if t > 0 else '−') + tenths_abs(t) + '%'


def amount(v):
    """2391 as 2,391; a figure with cents keeps two decimals."""
    return '{:,.0f}'.format(v) if v == int(v) else '{:,.2f}'.format(v)


def nac_text(code, v):
    if v is None:
        return '–'
    fmt = CURRENCIES.get(code, ['EUR', '€{}', 'euros'])[1]
    return fmt.format(amount(v))


def place(name):
    return 'the Netherlands' if name == 'Netherlands' else name


def possessive(name):
    p = place(name)
    return p + '’' if p.endswith('s') else p + '’s'


def join(names):
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


# Chart scales -------------------------------------------------------------------------------------

def diverging_scale(tenths_list):
    """Clean domain [lo, hi, step, zero_pct] in whole percent for the diverging bar chart.
    Zero is always inside [lo, hi]; step is chosen from BAR_STEPS so the total number of spans fits BAR_MAX_SPANS."""
    if not tenths_list:
        return [-10, 10, 10, 50.0]
    lo_raw = min(0.0, min(tenths_list) / 10.0)
    hi_raw = max(0.0, max(tenths_list) / 10.0)
    step = BAR_STEPS[-1]
    for candidate in BAR_STEPS:
        lo_c = int(math.floor(lo_raw / candidate) * candidate) if lo_raw < 0 else 0
        hi_c = int(math.ceil(hi_raw / candidate) * candidate) if hi_raw > 0 else 0
        if hi_c == lo_c:
            hi_c = candidate
        if (hi_c - lo_c) // candidate <= BAR_MAX_SPANS:
            step = candidate
            break
    lo = int(math.floor(lo_raw / step) * step) if lo_raw < 0 else 0
    hi = int(math.ceil(hi_raw / step) * step) if hi_raw > 0 else 0
    if hi == lo:
        hi = step
    zero_pct = round(-lo / (hi - lo) * 100.0, 2)
    return [lo, hi, step, zero_pct]


def index_scale(values):
    """Clean domain [lo, hi, step] for the indexed-to-100 country line chart. Always includes 100 as a gridline."""
    if not values:
        return [90, 110, 10]
    lo_raw = min(100.0, min(values))
    hi_raw = max(100.0, max(values))
    step = INDEX_STEPS[-1]
    for candidate in INDEX_STEPS:
        lo_c = int(math.floor(lo_raw / candidate) * candidate)
        hi_c = int(math.ceil(hi_raw / candidate) * candidate)
        if hi_c == lo_c:
            hi_c = lo_c + candidate
        if (hi_c - lo_c) // candidate <= INDEX_MAX_SPANS:
            step = candidate
            break
    lo = int(math.floor(lo_raw / step) * step)
    hi = int(math.ceil(hi_raw / step) * step)
    if hi == lo:
        hi = lo + step
    return [lo, hi, step]


# Sentences ----------------------------------------------------------------------------------------

def ranking_summary(start_date, price_phrase, rows):
    """The plain-English summary sentence above the hero diverging bar chart."""
    if not rows:
        return ''
    ahead = [r for r in rows if r['real_tenths'] > 0]
    behind = [r for r in rows if r['real_tenths'] < 0]
    even = [r for r in rows if r['real_tenths'] == 0]
    n = len(rows)
    since = 'Since ' + long_date(start_date)
    if ahead and behind:
        top = ahead[0]
        if len(behind) <= 3:
            tail = join(['{} ({})'.format(place(r['name']), r['real_text']) for r in behind])
            return ('{}, the minimum wage outpaced {} in {} of {} EU countries, led by {} ({}). '
                    'Prices pulled ahead in {}: {}.'
                    .format(since, price_phrase, len(ahead), n, place(top['name']), top['real_text'], len(behind), tail))
        worst = behind[-1]
        return ('{}, the minimum wage outpaced {} in {} of {} EU countries, led by {} ({}). '
                'Prices pulled ahead in {}, furthest in {} ({}).'
                .format(since, price_phrase, len(ahead), n, place(top['name']), top['real_text'],
                        len(behind), place(worst['name']), worst['real_text']))
    if ahead and not behind:
        top, low = ahead[0], rows[-1]
        extra = ' (and matched prices in {})'.format(len(even)) if even else ''
        return ('{}, the minimum wage outpaced {} in {} of {} EU countries{}, from {} ({}) to {} ({}).'
                .format(since, price_phrase, len(ahead), n, extra, place(top['name']), top['real_text'],
                        place(low['name']), low['real_text']))
    if behind and not ahead:
        worst, best = behind[-1], rows[0]
        return ('{}, {} outpaced the minimum wage in {} of {} EU countries, furthest in {} ({}) and least in {} ({}).'
                .format(since, price_phrase, len(behind), n, place(worst['name']), worst['real_text'],
                        place(best['name']), best['real_text']))
    return '{}, the minimum wage matched {} in all {} EU countries.'.format(since, price_phrase, n)


def row_note(code, start_date):
    """Short note attached to a country's row when a statutory rule distorts a pre-2018 gross comparison."""
    if code == 'RO' and start_date < '2018-01-01':
        return (
            'Includes the 1 Jan 2018 rise from 1,450 to 1,900 lei gross, mostly because social contributions moved to the employee, so take-home pay rose less than this.',
            '1 Jan 2018 contribution shift (1,450 to 1,900 lei)',
        )
    return '', ''


def country_sentence(code, name, start_date, price_phrase, w_tenths, p_tenths, r_tenths, state, first_date=None):
    """The verdict sentence above the country view."""
    if state == 'none':
        return '{} has no national minimum wage, so there is no wage series to set against prices.'.format(
            place(name)[0].upper() + place(name)[1:])
    if state == 'late':
        since_first = long_date(first_date)
        return ('{} introduced its national minimum wage on {}, so it has no figure on {}. '
                'From {} onward, its minimum wage {} {} while {} {} {}: {}.'
                .format(place(name)[0].upper() + place(name)[1:], since_first, long_date(start_date), since_first,
                        _moved_verb(w_tenths), tenths_abs(w_tenths) + '%',
                        price_phrase, _moved_verb(p_tenths), tenths_abs(p_tenths) + '%',
                        _outcome_clause(r_tenths)))
    cur = CURRENCIES.get(code)
    in_cur = ' in ' + cur[2].split()[-1] if cur else ''
    sentence = ('Since {}, {} minimum wage {} {}{} while {} {} {}: {}.'
                .format(long_date(start_date), possessive(name), _moved_verb(w_tenths), tenths_abs(w_tenths) + '%', in_cur,
                        price_phrase, _moved_verb(p_tenths), tenths_abs(p_tenths) + '%', _outcome_clause(r_tenths)))
    if code == 'RO' and start_date < '2018-01-01':
        sentence += ' That gross rise includes the 1 January 2018 jump from 1,450 to 1,900 lei, mostly from shifting social contributions from employer to employee.'
    return sentence


def _moved_verb(t):
    return 'rose' if t > 0 else 'fell' if t < 0 else 'changed by'


def _outcome_clause(r_tenths):
    if r_tenths > 0:
        return 'pay pulled ahead of prices by ' + tenths_abs(r_tenths) + '%'
    if r_tenths < 0:
        return 'prices pulled ahead of pay by ' + tenths_abs(r_tenths) + '%'
    return 'pay matched prices'


# Putting it together ------------------------------------------------------------------------------

def complete_wages(period, w_values, w_flags):
    """Every country either has a NAC wage or is flagged 'm' for this half-year."""
    missing, none = [], []
    for code, geo, _ in COUNTRIES:
        if w_values.get(geo, {}).get(period) is not None:
            continue
        if 'm' in w_flags.get(geo, {}).get(period, ''):
            none.append(code)
        else:
            missing.append(code)
    return not missing, missing, none


def complete_prices(month, rated, at, hicp_values):
    """Every rated country has an HICP index for this month in all three categories."""
    missing = []
    for code in rated:
        geo = at[code]
        if any(hicp_values[p_key].get(geo, {}).get(month) is None for p_key, _, _, _ in PRICES):
            missing.append(code)
    return not missing, missing


def assemble(w_values, w_flags, w_updated, period_list, hicp_values, hicp_flags, hicp_updated, today):
    """Both files' contents from what was downloaded, as (page, script)."""
    names = {code: name for code, _, name in COUNTRIES}
    at = {code: geo for code, geo, _ in COUNTRIES}
    price_phrases = {k: phrase for k, _, _, phrase in PRICES}

    for code, geo, name in COUNTRIES:
        check(bool(w_values.get(geo) or w_flags.get(geo)), 'Eurostat earn_mw_cur has nothing for {}'.format(name))
        for p_key, _, _, _ in PRICES:
            check(bool(hicp_values[p_key].get(geo)), 'Eurostat prc_hicp_minr has no {} index for {}'.format(p_key, name))

    # Latest half-year where BOTH wages (all 27 rated or 'm') AND matching-month HICP indices (all 3 categories) exist
    candidates = [p for p in period_list if p >= FIRST_PERIOD and any(w_values.get(at[c], {}).get(p) is not None for c in at)]
    check(candidates, 'Eurostat returned no minimum wage figures from {}'.format(FIRST_PERIOD))
    period, pending = None, None
    for p in reversed(candidates):
        w_ok, w_miss, none = complete_wages(p, w_values, w_flags)
        rated = [code for code, _, _ in COUNTRIES if code not in none and code not in w_miss]
        m_key = period_month(p)
        p_ok, p_miss = complete_prices(m_key, rated, at, hicp_values)
        if w_ok and p_ok:
            period = p
            break
        if pending is None:
            pending = {
                'period': p,
                'date': period_date(p),
                'month': m_key,
                'missing_wages': [names[c] for c in w_miss],
                'missing_prices': [names[c] for c in p_miss],
            }
    check(period, 'No half-year has complete wages and matching HICP indices for every EU country')

    _, _, none = complete_wages(period, w_values, w_flags)
    check(tuple(sorted(none)) == tuple(sorted(NO_NATIONAL)),
          'Eurostat now flags {} as having no national minimum wage, and this script expects {}. Check, then update NO_NATIONAL.'
          .format(', '.join(sorted(none)) or 'no country', ', '.join(NO_NATIONAL)))

    date = period_date(period)
    month = period_month(period)
    ref = dt.date.fromisoformat(date)
    check((today.year - ref.year) * 12 + today.month - ref.month <= STALE_MONTHS,
          'Matched pay-vs-prices data is stale: latest is {} ({})'.format(period, date))

    rated = [code for code, _, _ in COUNTRIES if code not in none]
    check(len(rated) >= MIN_WITH_RATE, 'Only {} countries have a minimum wage for {}'.format(len(rated), period))

    # Every half-year from FIRST_PERIOD to period, in order, with no skipped half-year
    keys = list(periods(FIRST_PERIOD, period))
    check(keys[0] == FIRST_PERIOD and all(p in period_list for p in keys), 'Eurostat skipped a half-year in earn_mw_cur')
    for _, sp, _, _ in STARTS:
        check(sp in keys, 'Start period {} is not in the wage series'.format(sp))
    month_keys = [period_month(p) for p in keys]

    # Sanity checks on wages (bounds + continuity across changeovers) and HICP (bounds + no gaps in Jan/Jul)
    w_series = {}
    status = {}
    first_rated = {}
    for code, geo, name in COUNTRIES:
        arr = [w_values.get(geo, {}).get(p) for p in keys]
        w_series[code] = arr
        s = ''
        prev = None
        for i, (p, v) in enumerate(zip(keys, arr)):
            if v is not None:
                check(WAGE_BOUNDS[0] < v < WAGE_BOUNDS[1], '{} wage {} in {} is implausible'.format(name, v, p))
                if prev is not None:
                    ratio = v / prev
                    check(WAGE_JUMP[0] <= ratio <= WAGE_JUMP[1],
                          '{} wage jumped from {} to {} in {} (ratio {:.2f}): check for a currency break'.format(name, prev, v, p, ratio))
                prev = v
                s += 'r'
            elif 'm' in w_flags.get(geo, {}).get(p, ''):
                s += 'n'
                prev = None
            else:
                s += '-'
                prev = None
        status[code] = s
        if code in rated:
            first_idx = s.index('r')
            if first_idx > 0:
                first_rated[code] = keys[first_idx]
            # Once a country introduces a national minimum wage in our window, it shouldn't have an interior gap
            for j in range(first_idx, len(keys)):
                check(arr[j] is not None, '{} is missing a wage figure for {}'.format(name, keys[j]))

    hicp_series = {}
    for p_key, _, _, _ in PRICES:
        hicp_series[p_key] = {}
        for code, geo, name in COUNTRIES:
            arr = []
            for m_key in month_keys:
                v = hicp_values[p_key].get(geo, {}).get(m_key)
                if code in rated:
                    check(v is not None, '{} is missing HICP {} index for {}'.format(name, p_key, m_key))
                if v is not None:
                    check(HICP_BOUNDS[0] < v < HICP_BOUNDS[1], '{} HICP {} index {} in {} is implausible'.format(name, p_key, v, m_key))
                arr.append(v)
            hicp_series[p_key][code] = arr

    # Summarize Eurostat flags on our Jan/Jul points for the method disclosure
    wage_marks = {}
    for code, geo, _ in COUNTRIES:
        for p in keys:
            mark = w_flags.get(geo, {}).get(p, '').replace('m', '')
            if mark:
                wage_marks.setdefault(code, {})[p] = mark

    all_estimated = []
    for code, geo, name in COUNTRIES:
        flagged_months = [m_key for m_key in month_keys if 'e' in hicp_flags['all'].get(geo, {}).get(m_key, '')]
        if flagged_months:
            all_estimated.append([code, name, flagged_months[0], flagged_months[-1]])

    group_differs = sorted({m_key for p_key in ('food', 'energy') for _, geo, _ in COUNTRIES
                            for m_key in month_keys if 'd' in hicp_flags[p_key].get(geo, {}).get(m_key, '')})
    group_breaks = sorted({m_key for p_key in ('food', 'energy') for _, geo, _ in COUNTRIES
                           for m_key in month_keys if 'b' in hicp_flags[p_key].get(geo, {}).get(m_key, '')})

    # Precompute the opening view (DEFAULT_START, DEFAULT_PRICE) for Jekyll static HTML
    start_meta = next(s for s in STARTS if s[0] == DEFAULT_START)
    start_i = keys.index(start_meta[1])
    last_i = len(keys) - 1

    def build_view(s_key, p_key):
        s_meta = next(s for s in STARTS if s[0] == s_key)
        si = keys.index(s_meta[1])
        ranked_rows = []
        late_rows = []
        for code in rated:
            w0 = w_series[code][si]
            w1 = w_series[code][last_i]
            p0 = hicp_series[p_key][code][si]
            p1 = hicp_series[p_key][code][last_i]
            if w0 is None:
                fp = first_rated[code]
                late_rows.append({
                    'code': code, 'name': names[code], 'place': place(names[code]),
                    'currency': CURRENCIES.get(code, ['EUR'])[0],
                    'status': 'late', 'first_period': fp, 'first_date': period_date(fp),
                    'wage_now': w1, 'wage_now_text': nac_text(code, w1),
                })
                continue
            wt = pct_tenths(w1, w0)
            pt = pct_tenths(p1, p0)
            rt = real_tenths(w1, w0, p1, p0)
            note, table_note = row_note(code, period_date(s_meta[1]))
            row = {
                'code': code, 'name': names[code], 'place': place(names[code]),
                'currency': CURRENCIES.get(code, ['EUR'])[0],
                'status': 'rate',
                'wage_then': w0, 'wage_then_text': nac_text(code, w0),
                'wage_now': w1, 'wage_now_text': nac_text(code, w1),
                'wage_change_tenths': wt, 'wage_change_text': signed_pct(wt),
                'price_then': p0, 'price_now': p1,
                'price_change_tenths': pt, 'price_change_text': signed_pct(pt),
                'real_tenths': rt, 'real_text': signed_pct(rt),
                'direction': 'ahead' if rt > 0 else 'behind' if rt < 0 else 'even',
            }
            if note:
                row['note'] = note
                row['table_note'] = table_note
            ranked_rows.append(row)
        ranked_rows.sort(key=lambda r: (-r['real_tenths'], r['name']))
        late_rows.sort(key=lambda r: r['name'])
        scale = diverging_scale([r['real_tenths'] for r in ranked_rows])
        lo, hi, step, zero_pct = scale
        span = hi - lo
        for r in ranked_rows:
            v = r['real_tenths'] / 10.0
            width = round(abs(v) / span * 100.0, 2)
            left = round(zero_pct if v >= 0 else zero_pct - abs(v) / span * 100.0, 2)
            r['bar_left'] = left
            r['bar_width'] = width
        ticks = list(range(lo, hi + 1, step))
        none_rows = [{
            'code': code, 'name': names[code], 'place': place(names[code]),
            'currency': CURRENCIES.get(code, ['EUR'])[0], 'status': 'none',
        } for code in sorted(none, key=lambda c: names[c])]
        return {
            'start': s_key,
            'start_period': s_meta[1],
            'start_month': s_meta[2],
            'start_date': period_date(s_meta[1]),
            'start_label': s_meta[3],
            'price': p_key,
            'price_phrase': price_phrases[p_key],
            'count': len(ranked_rows),
            'ahead': sum(1 for r in ranked_rows if r['real_tenths'] > 0),
            'behind': sum(1 for r in ranked_rows if r['real_tenths'] < 0),
            'even': sum(1 for r in ranked_rows if r['real_tenths'] == 0),
            'scale': scale,
            'ticks': [[t, round((t - lo) / span * 100.0, 2)] for t in ticks],
            'summary': ranking_summary(period_date(s_meta[1]), price_phrases[p_key], ranked_rows),
            'rows': ranked_rows,
            'late': late_rows,
            'none': none_rows,
            'table_rows': ranked_rows + late_rows + none_rows,
        }

    default_ranking = build_view(DEFAULT_START, DEFAULT_PRICE)
    default_country = default_ranking['rows'][0]['code']

    def build_country(code, s_key, p_key):
        s_meta = next(s for s in STARTS if s[0] == s_key)
        si = keys.index(s_meta[1])
        s_date = period_date(s_meta[1])
        if code in none:
            return {'code': code, 'name': names[code], 'place': place(names[code]), 'status': 'none',
                    'sentence': country_sentence(code, names[code], s_date, price_phrases[p_key], 0, 0, 0, 'none')}
        eff_i = si
        st = 'rate'
        first_d = None
        if w_series[code][si] is None:
            eff_i = keys.index(first_rated[code])
            st = 'late'
            first_d = period_date(first_rated[code])
        w0 = w_series[code][eff_i]
        p0 = hicp_series[p_key][code][eff_i]
        w1 = w_series[code][last_i]
        p1 = hicp_series[p_key][code][last_i]
        wt = pct_tenths(w1, w0)
        pt = pct_tenths(p1, p0)
        rt = real_tenths(w1, w0, p1, p0)
        pts = []
        vals = []
        for i in range(eff_i, last_i + 1):
            wi = index_tenths(w_series[code][i], w0) / 10.0
            pi = index_tenths(hicp_series[p_key][code][i], p0) / 10.0
            r_i = real_tenths(w_series[code][i], w0, hicp_series[p_key][code][i], p0)
            vals.extend([wi, pi])
            pts.append([keys[i], short_period(keys[i]), wi, pi, nac_text(code, w_series[code][i]),
                        '{:.2f}'.format(hicp_series[p_key][code][i]), signed_pct(r_i)])
        sc = index_scale(vals)
        lo, hi, step = sc
        span = hi - lo
        n = len(pts) - 1
        y_coord = lambda v: round((hi - v) / span * 1000.0, 1)
        x_coord = lambda idx: round(idx / n * 1000.0, 1) if n else 0.0
        wage_poly = ' '.join('{},{}'.format(x_coord(i), y_coord(item[2])) for i, item in enumerate(pts))
        price_poly = ' '.join('{},{}'.format(x_coord(i), y_coord(item[3])) for i, item in enumerate(pts))
        y_ticks = [[t, y_coord(t), round((t - lo) / span * 100.0, 2)] for t in range(lo, hi + 1, step)]
        x_ticks = []
        every = 1 if len(pts) <= 16 else 2
        for i, item in enumerate(pts):
            if item[0].endswith('S1'):
                yr = int(item[0][:4])
                if yr % every == 0:
                    x_ticks.append([str(yr), round(i / n * 100.0, 2) if n else 0.0, yr % (every * 2) != 0])
        return {
            'code': code, 'name': names[code], 'place': place(names[code]), 'status': st,
            'start': s_key, 'start_date': s_date, 'base_period': keys[eff_i], 'base_date': period_date(keys[eff_i]),
            'price': p_key, 'price_phrase': price_phrases[p_key],
            'sentence': country_sentence(code, names[code], s_date, price_phrases[p_key], wt, pt, rt, st, first_d),
            'wage_then_text': nac_text(code, w0), 'wage_now_text': nac_text(code, w1),
            'wage_change_text': signed_pct(wt), 'price_change_text': signed_pct(pt),
            'real_tenths': rt, 'real_text': signed_pct(rt),
            'direction': 'ahead' if rt > 0 else 'behind' if rt < 0 else 'even',
            'scale': sc, 'y_ticks': y_ticks, 'x_ticks': x_ticks,
            'wage_poly': wage_poly, 'price_poly': price_poly,
            'points': pts,
        }

    default_country_view = build_country(default_country, DEFAULT_START, DEFAULT_PRICE)

    shared = {
        'source_updated': {'wages': w_updated, 'prices': hicp_updated},
        'period': period,
        'date': date,
        'month': month,
        'pending': pending,
        'starts': [list(s) for s in STARTS],
        'default_start': DEFAULT_START,
        'prices_list': [[k, label, phrase] for k, _, label, phrase in PRICES],
        'default_price': DEFAULT_PRICE,
        'default_country': default_country,
        'countries_cols': ['code', 'name', 'currency', 'amount in it', 'its name'],
        'countries': [[code, names[code]] + CURRENCIES.get(code, ['EUR', '€{}', 'euros']) for code, _, _ in COUNTRIES],
        'no_national': sorted(none, key=lambda c: names[c]),
        'first_rated': first_rated,
        'periods': keys,
        'months': month_keys,
        'status': status,
        'wages': w_series,
        'hicp': hicp_series,
    }
    page = dict(shared, **{
        'with_rate': len(rated),
        'total': len(COUNTRIES),
        'no_national_names': [names[c] for c in sorted(none, key=lambda c: names[c])],
        'ranking': default_ranking,
        'country': default_country_view,
        'flags': {
            'wages': wage_marks,
            'all_estimated': all_estimated,
            'group_differs': [group_differs[0], group_differs[-1]] if group_differs else [],
            'group_breaks': group_breaks,
        },
        'sources': SOURCES,
    })
    script = dict(shared)
    return page, script


def revisions(old, new):
    """Changes in previously published wage or HICP figures since the last saved file, or None on first run."""
    if not old or 'periods' not in old:
        return None
    out = []
    old_keys = old['periods']
    new_idx = {p: i for i, p in enumerate(new['periods'])}
    for code, now in new['wages'].items():
        was = old.get('wages', {}).get(code)
        if not was:
            continue
        for i, p in enumerate(old_keys):
            if p in new_idx and was[i] != now[new_idx[p]]:
                out.append([p, code, 'wages', was[i], now[new_idx[p]]])
    for p_key in ('all', 'food', 'energy'):
        for code, now in new['hicp'][p_key].items():
            was = old.get('hicp', {}).get(p_key, {}).get(code)
            if not was:
                continue
            for i, p in enumerate(old_keys):
                if p in new_idx and was[i] != now[new_idx[p]]:
                    out.append([p, code, p_key, was[i], now[new_idx[p]]])
    return out


def dumps(obj):
    """oil.dumps, with lists of lists/dicts written one to a line for clean git diffs."""
    lines, items = ['{'], list(obj.items())
    for i, (key, value) in enumerate(items):
        comma = ',' if i < len(items) - 1 else ''
        if isinstance(value, list) and value and isinstance(value[0], (list, dict)):
            rows = [json.dumps(r, separators=(',', ':'), ensure_ascii=False) for r in value]
            lines.append('{}:[\n{}\n]{}'.format(json.dumps(key), ',\n'.join(rows), comma))
        else:
            lines.append('{}:{}{}'.format(json.dumps(key), json.dumps(value, separators=(',', ':'), ensure_ascii=False), comma))
    lines.append('}')
    return '\n'.join(lines) + '\n'


def build(today):
    geo = '&'.join('geo=' + g for _, g, _ in COUNTRIES)
    w_values, w_flags, w_updated, period_list = read_wages(fetch(WAGES_URL.format(geo, FIRST_PERIOD)).decode('utf-8'))
    hicp_values, hicp_flags, hicp_dates = {}, {}, []
    for p_key, cat, _, _ in PRICES:
        vals, marks, updated = read_hicp(fetch(HICP_URL.format(cat, geo, FIRST_MONTH)).decode('utf-8'), cat)
        hicp_values[p_key] = vals
        hicp_flags[p_key] = marks
        hicp_dates.append(updated)
    return assemble(w_values, w_flags, w_updated, period_list, hicp_values, hicp_flags, max(hicp_dates), today)


def main():
    today = dt.datetime.now(dt.timezone.utc).date()
    try:
        page, script = build(today)
    except (DataError, KeyError, ValueError, TypeError, ZeroDivisionError) as e:
        print('Minimum wage vs inflation NOT updated: {}'.format(e), file=sys.stderr)
        print('The existing files are unchanged.', file=sys.stderr)
        return 1

    old_page, old_script = oil.load(PAGE_JSON), oil.load(SCRIPT_JSON)
    strip = lambda d: {k: v for k, v in (d or {}).items() if k not in ('updated', 'revisions')}
    if old_page and old_script and strip(old_page) == page and strip(old_script) == script:
        print('No change: minimum wage vs inflation still at {} ({}).'.format(page['period'], page['month']))
        return 0

    changed = revisions(old_script, script)
    page = dict({'updated': today.isoformat(), 'revisions': changed}, **page)
    script = dict({'updated': today.isoformat()}, **script)
    oil.write_atomically([(PAGE_JSON, dumps(page)), (SCRIPT_JSON, dumps(script))])
    for path in (PAGE_JSON, SCRIPT_JSON):
        print('Wrote {} ({:,} bytes)'.format(os.path.relpath(path, ROOT), os.path.getsize(path)))
    r = page['ranking']
    print('Matched to {} ({}); Eurostat wages {}, HICP {}.'.format(
        page['date'], page['period'], page['source_updated']['wages'], page['source_updated']['prices']))
    print('Since {} ({}): {} ahead, {} behind. Top: {} {}; bottom: {} {}.'.format(
        r['start_label'], r['price'], r['ahead'], r['behind'],
        r['rows'][0]['name'], r['rows'][0]['real_text'], r['rows'][-1]['name'], r['rows'][-1]['real_text']))
    if page['pending']:
        print('Holding at {} while {} is incomplete.'.format(page['period'], page['pending']['period']))
    if changed:
        print('{} earlier figure(s) revised since the last update, first: {}'.format(len(changed), changed[0]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
