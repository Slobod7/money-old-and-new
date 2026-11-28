#!/usr/bin/env python3
"""Update the data behind the savings and mortgage rates page (data/savings-and-mortgage-rates.html).

Downloads from the ECB Data Portal, with no API key:
  - MIR.M.{area}.B.L21.A.R.A.2250.EUR.N   households' overnight deposits (current accounts and instant-access savings),
                                          the rate on all balances held ("outstanding amounts")
  - MIR.M.{area}.B.L23.D.R.A.2250.EUR.N   households' deposits redeemable at up to three months' notice (savings books,
                                          France's Livret A and the like), outstanding amounts
  - MIR.M.{area}.B.L22.F.R.A.2250.EUR.N   households' new deposits with an agreed maturity of up to one year
                                          ("new business": term deposits opened that month)
  - MIR.M.{area}.B.A2C.A.R.A.2250.EUR.N   new loans to households for house purchase, all fixation periods
  for the euro area (U2) and each member, monthly, from the ECB's MFI interest rate statistics (MIR);
  - FM.B.U2.EUR.4F.KR.DFR.LEV             the ECB's deposit facility rate, on each date a change took effect.
It also reads _data/inflation_by_country.json (scripts/update-inflation-data.py, Eurostat's HICP), so the inflation
figures are the same as on the inflation by country page.

Writes:
  _data/bank_rates.json   monthly euro area rows since January 2003 for the chart and its table, every member's rates
                          for the latest month, and the ECB's hiking cycles with what banks passed on in each

Run it from the repository root, after update-inflation-data.py:   python3 scripts/update-bank-rates-data.py
Standard library only, with the download and file helpers of update-oil-data.py: if anything fails or looks wrong,
it stops with an error and leaves the file as it was. When nothing in the data has changed, it rewrites nothing.
"""

import csv
import datetime as dt
import importlib.util
import io
import math
import os
import sys

_spec = importlib.util.spec_from_file_location('update_oil_data', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'update-oil-data.py'))
oil = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(oil)
DataError, check, fetch, months = oil.DataError, oil.check, oil.fetch, oil.months

ROOT = oil.ROOT
OUT_JSON = os.path.join(ROOT, '_data', 'bank_rates.json')
INFLATION_JSON = os.path.join(ROOT, '_data', 'inflation_by_country.json')

# This site's name for each rate: (the MIR key's BS_ITEM.MATURITY part, what the ECB calls it)
ITEMS = {
    'overnight': ('L21.A', 'overnight deposits from households (outstanding amounts)'),
    'notice': ('L23.D', 'deposits from households redeemable at notice of up to three months (outstanding amounts)'),
    'term': ('L22.F', 'deposits from households with an agreed maturity of up to one year (new business)'),
    'mortgage': ('A2C.A', 'loans to households for house purchase (new business)'),
}
MIR_KEY = 'MIR/M..B.{}.R.A.2250.EUR.N'
DFR_KEY = 'FM/B.U2.EUR.4F.KR.DFR.LEV'
FIRST_MONTH = '2003-01'     # the harmonised statistics start here; the ECB marks earlier months as estimates
EURO_AREA = 'U2'
MIN_COUNTRIES = 20          # 21 members in 2026; fewer than 20 means the download is incomplete
MAX_LAG_MONTHS = 4          # MIR comes out about five weeks after the month ends
RATE_RANGE = (-2.0, 15.0)
CHARTED = ['mortgage', 'term', 'ecb', 'overnight']   # the chart's lines, top to bottom in recent years
LABEL_GAP = 0.42            # percentage points between the chart's end labels
UNUSABLE = {'E', 'M', 'L', 'Q', 'N'}   # estimated, missing, not collected, not published, not significant

SOURCES = {
    'rates': 'European Central Bank, MFI interest rate statistics (MIR): annualised agreed rates on euro deposits from and loans to households, by euro area member',
    'ecb': 'European Central Bank, deposit facility rate (FM.B.U2.EUR.4F.KR.DFR.LEV), the rate in force at the end of each month',
    'inflation': 'Eurostat, HICP, annual rate of change, all items, the same figures as the inflation by country page',
}


def parse_mir(text, item):
    """{area: {month: (value, status)}} from one MIR download covering every area."""
    want = 'MIR.M.{{}}.B.{}.R.A.2250.EUR.N'.format(ITEMS[item][0])
    out = {}
    for row in csv.DictReader(io.StringIO(text)):
        area = row.get('REF_AREA', '')
        check(row.get('KEY') == want.format(area), 'ECB returned {} for {}'.format(row.get('KEY'), item))
        value = row.get('OBS_VALUE', '')
        out.setdefault(area, {})[row['TIME_PERIOD']] = (float(value) if value else None, row.get('OBS_STATUS', ''))
    check(EURO_AREA in out, 'No euro area figures for {}'.format(item))
    return out


def usable(cell):
    return cell is not None and cell[0] is not None and cell[1] not in UNUSABLE


def month_end_rates(changes, first, last):
    """{month: the rate in force on the month's last day}, from {iso date: rate} on each date a change took effect."""
    days = sorted(changes)
    out = {}
    for m in months(first, last):
        y, mo = map(int, m.split('-'))
        end = dt.date(y + (mo == 12), mo % 12 + 1, 1) - dt.timedelta(days=1)
        before = [d for d in days if d <= end.isoformat()]
        check(before, 'No ECB deposit rate before {}'.format(m))
        out[m] = changes[before[-1]]
    return out


def hiking_cycles(dfr, last):
    """Each run of ECB rate rises: from the month-end before the first hike to the month-end before the first cut (or to
    the latest month while there hasn't been one). [first month, last month, whether it's still open]."""
    keys = sorted(dfr)
    cycles, start, direction = [], None, 0
    for a, b in zip(keys, keys[1:]):
        step = dfr[b] - dfr[a]
        if abs(step) < 1e-9:
            continue
        if step > 0 and direction <= 0:
            start, direction = a, 1
        elif step < 0 and direction > 0:
            cycles.append([start, a, False])
            direction = -1
        elif step < 0:
            direction = -1
    if direction > 0:
        cycles.append([start, last, True])
    return cycles


def pct(v, places=2):
    s = '{:.{}f}'.format(v, places)
    return '0.' + '0' * places if s.strip('-0.') == '' else s


def signed(v):
    """'+0.39', '-0.10' or '0.00': a change in percentage points."""
    s = pct(v)
    return s if s == '0.00' or s.startswith('-') else '+' + s


def dodge(values, gap, lo, hi):
    """Label heights for values on one axis, at least gap apart and inside [lo, hi], each as near its value as it can be.
    values: {name: value}. Returns {name: height}, rounded to 0.01."""
    order = sorted(values, key=lambda k: -values[k])
    ys = [values[k] for k in order]
    for _ in range(100):
        moved = False
        for i in range(len(ys) - 1):
            if ys[i] - ys[i + 1] < gap - 1e-9:     # too close: push the pair apart about its middle
                mid = (ys[i] + ys[i + 1]) / 2
                ys[i], ys[i + 1] = mid + gap / 2, mid - gap / 2
                moved = True
        if ys[0] > hi:
            ys = [y - (ys[0] - hi) for y in ys]
            moved = True
        if ys[-1] < lo:
            ys = [y + (lo - ys[-1]) for y in ys]
            moved = True
        if not moved:
            break
    return {k: round(y, 2) for k, y in zip(order, ys)}


def scale(values):
    lo, hi = math.floor(min(values)), math.ceil(max(values))
    return [min(lo, 0), hi + (hi % 2)]


def build(series, dfr_changes, inflation, today):
    """The page's data. series: {item: {area: {month: (value, status)}}}; dfr_changes: {iso date: rate};
    inflation: the parsed _data/inflation_by_country.json."""
    ea = {item: series[item][EURO_AREA] for item in ITEMS}
    latest = max(m for m in ea['overnight'] if all(usable(ea[i].get(m)) for i in ITEMS))
    y, mo = map(int, latest.split('-'))
    check((today.year - y) * 12 + today.month - mo <= MAX_LAG_MONTHS, 'The bank rates are stale: the latest month is {}'.format(latest))

    cols = inflation['cols']
    headline = {r[0]: r for r in inflation['headline']}
    check(latest in headline, 'The inflation file has no figures for {}: run update-inflation-data.py first'.format(latest))
    def hicp(code, m):
        code = 'EA' if code == EURO_AREA else code
        v = headline[m][cols.index(code)] if code in cols and m in headline else None
        return v

    dfr = month_end_rates(dfr_changes, FIRST_MONTH, latest)
    rows = []
    for m in months(FIRST_MONTH, latest):
        row = [m, pct(dfr[m])]
        for item in ITEMS:
            cell = ea[item].get(m)
            check(usable(cell), 'The euro area {} rate is missing for {}'.format(item, m))
            check(RATE_RANGE[0] < cell[0] < RATE_RANGE[1], 'Implausible euro area {} rate for {}: {}'.format(item, m, cell[0]))
            row.append(pct(cell[0]))
        inf = hicp(EURO_AREA, m)
        check(inf is not None, 'No euro area inflation for {}'.format(m))
        row.append(pct(inf, 1))
        rows.append(row)

    # Every member, for the latest month. A rate the ECB doesn't publish for a country stays empty, never estimated.
    names = inflation['names']
    areas = sorted(a for a in series['overnight'] if a != EURO_AREA)
    check(len(areas) >= MIN_COUNTRIES, 'Only {} countries in the overnight deposit rates'.format(len(areas)))
    def line(code):
        vals = {}
        for item in ITEMS:
            cell = series[item].get(code, {}).get(latest)
            if usable(cell):
                check(RATE_RANGE[0] < cell[0] < RATE_RANGE[1], 'Implausible {} rate for {} in {}: {}'.format(item, code, latest, cell[0]))
                vals[item] = cell[0]
        check('overnight' in vals and 'term' in vals and 'mortgage' in vals, 'Missing rates for {} in {}'.format(code, latest))
        inf = hicp(code, latest)
        provisional = any((series[item].get(code, {}).get(latest) or (None, ''))[1] == 'P' for item in ITEMS)
        return [code, names.get('EA' if code == EURO_AREA else code, code)] + \
            [pct(vals[i]) if i in vals else None for i in ITEMS] + \
            [pct(inf, 1) if inf is not None else None,
             pct(vals['term'] - inf, 1) if inf is not None else None,
             provisional]
    countries = sorted((line(a) for a in areas), key=lambda r: r[1])
    check(all(r[1] != r[0] for r in countries), 'A country has no name in the inflation file')
    euro_area = line(EURO_AREA)

    def extremes(item):
        have = [r for r in countries if r[2 + list(ITEMS).index(item)] is not None]
        key = lambda r: (float(r[2 + list(ITEMS).index(item)]), r[1])
        low, high = min(have, key=key), max(have, key=key)
        k = 2 + list(ITEMS).index(item)
        return {'lowest': [low[1], low[k]], 'highest': [high[1], high[k]]}

    # What banks passed on in each hiking cycle, euro area: each rate from the month before the ECB's first rise to its
    # highest in the cycle (the first month it got there), and that rise as a share of the ECB's
    cycles = []
    for first, last, open_ in hiking_cycles(dfr, latest):
        if first < FIRST_MONTH:
            continue
        span = [r for r in rows if first <= r[0] <= last]
        rise = float(span[-1][1]) - float(span[0][1])
        check(rise > 0, 'An ECB hiking cycle from {} with no rise'.format(first))
        start = span[1][0] if len(span) > 1 else last    # the month of the first rise
        label = start[:4] if start[:4] == last[:4] else '{}–{}'.format(start[:4], last[2:4])
        cycle = {'from': first, 'to': last, 'open': open_, 'label': label, 'first_rise': start,
                 'i0': [r[0] for r in rows].index(start), 'i1': [r[0] for r in rows].index(last) + 1}
        for k, name in enumerate(['ecb'] + list(ITEMS), start=1):
            top = max(span, key=lambda r: float(r[k]))    # max() keeps the first of equal values: the earliest month
            change = float(top[k]) - float(span[0][k])
            cycle[name] = {'start': span[0][k], 'peak': top[k], 'peak_month': top[0], 'change': signed(change),
                           'share': math.floor(100 * change / rise + 0.5)}
        cycles.append(cycle)
    check(cycles, 'No ECB hiking cycle found since {}'.format(FIRST_MONTH))

    all_values = [float(v) for r in rows for v in r[1:6]]
    lo, hi = scale(all_values)
    last_row = dict(zip(['month', 'ecb'] + list(ITEMS), rows[-1]))
    ends = dodge({k: float(last_row[k]) for k in CHARTED}, LABEL_GAP, lo + LABEL_GAP / 2, hi - LABEL_GAP / 2)
    inf = float(euro_area[6])
    return {
        'month': latest,
        'from': FIRST_MONTH,
        'months': len(rows),
        'deposit': rows[-1][1],
        'scale': [lo, hi],
        'ends': [[k, last_row[k], ends[k]] for k in CHARTED],
        'provisional': euro_area[-1],
        'extremes': {item: extremes(item) for item in ('overnight', 'term', 'mortgage')},
        'countries_cols': ['code', 'name'] + list(ITEMS) + ['inflation', 'term_real', 'provisional'],
        'euro_area': euro_area,
        'euro_area_real': {item: pct(float(euro_area[2 + i]) - inf, 1) for i, item in enumerate(ITEMS)},
        'countries': countries,
        'cycles': cycles,
        'definitions': {item: ITEMS[item][1] for item in ITEMS},
        'sources': SOURCES,
        'cols': ['month', 'ecb'] + list(ITEMS) + ['inflation'],
        'rows': rows,
    }


def main(today=None):
    today = today or dt.datetime.now(dt.timezone.utc).date()
    try:
        inflation = oil.load(INFLATION_JSON)
        check(inflation and inflation.get('headline'), 'Could not read {}'.format(os.path.relpath(INFLATION_JSON, ROOT)))
        series = {}
        for item, (key, _) in ITEMS.items():
            text = fetch(oil.ECB_CSV.format(MIR_KEY.format(key) + '?startPeriod=' + FIRST_MONTH).replace('?format', '&format')).decode('utf-8')
            series[item] = parse_mir(text, item)
        dfr = oil.ecb_series(DFR_KEY)
        check(len(dfr) > 20, 'Too few ECB deposit rate changes: {}'.format(len(dfr)))
        data = build(series, dfr, inflation, today)
    except (DataError, OSError, UnicodeDecodeError, KeyError, ValueError) as e:
        print('Bank rates NOT updated: {}'.format(e), file=sys.stderr)
        print('The existing file is unchanged.', file=sys.stderr)
        return 1

    old = oil.load(OUT_JSON)
    if old and {k: v for k, v in old.items() if k != 'updated'} == data:
        print('No change: bank rates are still for {}.'.format(data['month']))
        return 0
    data = dict({'updated': today.isoformat()}, **data)
    oil.write_atomically([(OUT_JSON, oil.dumps(data))])
    ea = data['euro_area']
    print('Wrote {} ({:,} bytes)'.format(os.path.relpath(OUT_JSON, ROOT), os.path.getsize(OUT_JSON)))
    print('{}: ECB {}%, current accounts {}%, notice {}%, new term deposits {}%, new mortgages {}%, inflation {}%; {} countries.'.format(
        data['month'], data['deposit'], ea[2], ea[3], ea[4], ea[5], ea[6], len(data['countries'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
