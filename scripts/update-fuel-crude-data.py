#!/usr/bin/env python3
"""Update the crude oil chart and tables on the fuel prices page (data/europe-fuel-prices.html).

Sets the price of petrol and diesel before tax against the price of crude oil, week by week since January 2005. Each
week of the European Commission's Weekly Oil Bulletin is matched with Brent's average over the seven days before the
bulletin's Monday, turned into euros a litre at the ECB's rate on each day. Downloads, with no API key:
  - The bulletin's "Price developments 2005 onwards" workbook, the same file update-fuel-data.py reads: national
    average prices without taxes, euros per 1,000 litres, for each EU country and the Commission's EU average.
  - Europe Brent spot price FOB, US dollars a barrel: EIA series RBRTE, daily, as update-oil-data.py downloads it.
  - US dollars per euro: the ECB's daily reference rate, EXR D.USD.EUR.SP00.A.

Writes:
  _data/fuel_crude.json   for the chart (_includes/fuel-crude-chart.html) and the two tables on the page, which Jekyll
                          draws, so they read the same without JavaScript

What it works out:
  - Month by month, the EU average: Brent in euros a litre, and petrol and diesel before tax. Each month is the
    average of its bulletin weeks. (Brent's dollar price isn't kept: matched a week early, a month's figure would differ
    from the calendar month's on the Brent page.)
  - Every swing in crude of SWING (a quarter) or more, from a weekly high to a weekly low or back, found in the weekly
    figures: a high counts once crude has fallen a quarter below it, a low once crude has risen a quarter above it.
    For each swing, how far the EU's petrol and diesel prices before tax moved between the same two weeks. The last
    swing runs from the last turn to the latest week, and is still going.
  - For that last swing, the same for each country.
Nothing here is typed in by hand: change the data and every figure, date and sentence on the page follows.

Run it from the repository root, after update-fuel-data.py:   python3 scripts/update-fuel-crude-data.py
To read a workbook already on disk instead of downloading it:   python3 scripts/update-fuel-crude-data.py path/to/file.xlsx
(Brent and the exchange rate are downloaded either way.) Standard library only, with the helpers of update-oil-data.py
and update-fuel-data.py: if a download fails or looks wrong, the script stops with an error and leaves the file as it
was. When nothing in the data has changed, it rewrites nothing.
"""

import bisect
import datetime as dt
import importlib.util
import json
import math
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('update_fuel_data', os.path.join(_here, 'update-fuel-data.py'))
fuel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fuel)
oil = fuel.oil
DataError, check = oil.DataError, oil.check

ROOT = oil.ROOT
CRUDE_JSON = os.path.join(ROOT, '_data', 'fuel_crude.json')

BARREL_LITRES = 158.987294928   # 42 US gallons of 3.785411784 litres
SWING = 0.25                    # a move in crude this big, from a high or a low, counts as a swing
SHARE_FROM = 50                 # euros per 1,000 litres (5 cents a litre): a smaller move in crude gets no share
WINDOW_DAYS = 7                 # Brent's days before each bulletin Monday
MAX_CRUDE_LAG_DAYS = 14         # the last week with Brent may trail the bulletin's latest week by this much
MIN_WEEKS = 1000                # weeks matched since 2005, or something is wrong
CRUDE_RANGE = (20, 2500)        # a plausible week of Brent, euros per 1,000 litres (April 2020 was 83)
RATE_RANGE = (0.7, 1.8)         # a plausible number of dollars to the euro
SCALE_STEP = 200                # gridlines every 20 cents a litre
END_GAP = 0.07                  # labels at the lines' ends stay this share of the scale apart

LINES = ('crude', 'petrol', 'diesel')   # the chart's lines; the rows hold them in this order after the month

SOURCES = {
    'prices': fuel.SOURCES['prices'],
    'brent': oil.SOURCES['brent'] + ', US dollars a barrel, daily',
    'eurusd': oil.SOURCES['eurusd'] + ' (EXR D.USD.EUR.SP00.A)',
}


# Brent, week by week -------------------------------------------------------------------------------

def weekly_crude(mondays, daily, rates):
    """{monday: (euros per 1,000 litres, days of prices)}: Brent's average over the WINDOW_DAYS before each Monday.

    Each day's dollar price is turned into euros at the ECB's rate that day, or the last one before it. A week is left
    out until EIA's figures reach the Friday before its Monday, so a half-finished week is never shown.
    """
    days = [d for d, _ in daily]
    last = days[-1] if days else None
    out = {}
    for monday in mondays:
        m = dt.date.fromisoformat(monday)
        if last is None or last < m - dt.timedelta(days=3):
            continue
        lo = bisect.bisect_left(days, m - dt.timedelta(days=WINDOW_DAYS))
        hi = bisect.bisect_left(days, m)
        window = daily[lo:hi]
        if not window:
            continue   # EIA has gaps in its early years
        euros = []
        for day, price in window:
            rate = oil.rate_on_or_before(rates, day)
            check(rate is not None, 'No ECB dollar rate on or just before {}'.format(day))
            check(RATE_RANGE[0] < rate < RATE_RANGE[1], 'The ECB dollar rate on {} looks wrong: {}'.format(day, rate))
            euros.append(price / rate / BARREL_LITRES * 1000)
        e = sum(euros) / len(euros)
        check(CRUDE_RANGE[0] < e < CRUDE_RANGE[1], 'Brent in the week before {} looks wrong: €{:.0f} per 1,000 litres'.format(monday, e))
        out[monday] = (e, len(window))
    return out


# Swings -------------------------------------------------------------------------------------------

def turns(values, swing=SWING):
    """The indices of crude's turns: each a high followed by a fall of `swing` or more, or a low followed by a rise.

    The series' first extreme is left out, since nothing says how the price got there. Returns (turns, direction of the
    move since the last turn: 'fall' or 'rise').
    """
    points, mode, ext, hi, lo = [], None, 0, 0, 0
    for i in range(1, len(values)):
        v = values[i]
        if mode is None:
            hi = i if v > values[hi] else hi
            lo = i if v < values[lo] else lo
            if v <= values[hi] * (1 - swing):
                points, mode, ext = [hi], 'fall', i
            elif v >= values[lo] * (1 + swing):
                points, mode, ext = [lo], 'rise', i
        elif mode == 'fall':
            if v < values[ext]:
                ext = i
            elif v >= values[ext] * (1 + swing):
                points.append(ext)
                mode, ext = 'rise', i
        else:
            if v > values[ext]:
                ext = i
            elif v <= values[ext] * (1 - swing):
                points.append(ext)
                mode, ext = 'fall', i
    return points[1:], mode


def whole(v):
    """v rounded to a whole number, halves up, as the fuel page's figures are (Python's round() takes halves to even)."""
    return math.floor(v + 0.5)


def share(move, crude):
    """A move before tax as a share of crude's move, in whole per cent (halves up), or None when crude barely moved."""
    if abs(crude) < SHARE_FROM:
        return None
    return math.floor(move * 100 / crude + 0.5)


def way(v):
    """How a change reads in a sentence."""
    return 'fallen' if v < 0 else 'risen' if v > 0 else 'not moved'


def part(start, end, crude_change=None):
    """One line's move between two weeks, ready to print."""
    change = end - start
    out = {'start': fuel.euros(start), 'end': fuel.euros(end), 'change': fuel.cents(change),
           'size': fuel.cents(abs(change)).lstrip('+'), 'way': way(change)}
    if crude_change is not None:
        out['share'] = share(change, crude_change)
    return out


# The whole file -----------------------------------------------------------------------------------

def ends(row, top):
    """Labels for the three lines' last values: [line, label, height in euros], nudged apart so none overlap."""
    items = sorted(([name, float(row[1 + k])] for k, name in enumerate(LINES)), key=lambda e: e[1])
    gap = top / 1000 * END_GAP
    for a, b in zip(items, items[1:]):
        b[1] = max(b[1], a[1] + gap)
    over = items[-1][1] - top / 1000
    if over > 0:   # pushed off the top: slide them all down
        for e in items:
            e[1] -= over
    return [[name, '€' + row[1 + LINES.index(name)], round(h, 3)] for name, h in reversed(items)]


def build(workbook, daily, rates, today):
    sheet = fuel.SHEETS['without']
    prices = fuel.weekly_prices(fuel.read_xlsx(workbook, [sheet])[sheet], 'without')
    weeks = sorted(prices)
    check(weeks, 'The bulletin has no weeks')
    bulletin_week = weeks[-1]
    age = (today - dt.date.fromisoformat(bulletin_week)).days
    check(-1 <= age <= fuel.MAX_AGE_DAYS, 'The bulletin is stale or misdated: its latest week is {}'.format(bulletin_week))

    oil.check_daily(daily, today)
    crude = weekly_crude(weeks, daily, rates)

    def pretax(day, code, fuel_name):
        v = prices[day].get(code, {}).get(fuel_name)
        if v is not None:
            check(100 < v < 4000, '{} {} before tax on {} looks wrong: {}'.format(code, fuel_name, day, v))
        return v

    # Matched weeks: Brent and the EU's two prices all there
    matched = [d for d in weeks if d in crude and pretax(d, fuel.EU, 'petrol') and pretax(d, fuel.EU, 'diesel')]
    check(len(matched) >= MIN_WEEKS, 'Only {} weeks have Brent and the EU average'.format(len(matched)))
    week = matched[-1]
    lag = (dt.date.fromisoformat(bulletin_week) - dt.date.fromisoformat(week)).days
    check(lag <= MAX_CRUDE_LAG_DAYS, 'Brent stops at the week of {}, behind the bulletin’s {}'.format(week, bulletin_week))

    # Month by month, the EU average
    first_month, last_month = matched[0][:7], week[:7]
    by_month = {}
    for d in matched:
        by_month.setdefault(d[:7], []).append(d)
    rows, top = [], 0
    mean = lambda vals: sum(vals) / len(vals)
    y, m = int(first_month[:4]), int(first_month[5:7])
    while '{:04d}-{:02d}'.format(y, m) <= last_month:
        key = '{:04d}-{:02d}'.format(y, m)
        ds = by_month.get(key)
        check(ds, 'No bulletin week with Brent in {}'.format(key))
        e = whole(mean([crude[d][0] for d in ds]))
        p = whole(mean([pretax(d, fuel.EU, 'petrol') for d in ds]))
        dsl = whole(mean([pretax(d, fuel.EU, 'diesel') for d in ds]))
        rows.append([key, fuel.euros(e), fuel.euros(p), fuel.euros(dsl)])
        top = max(top, e, p, dsl)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    top = int(math.ceil(top / SCALE_STEP) * SCALE_STEP)
    ticks = [['€{:.2f}'.format(t / 1000), round(t * 100 / top, 2)] for t in range(0, top + 1, SCALE_STEP)]

    # Swings in crude, and what the EU's prices before tax did between the same weeks
    values = [crude[d][0] for d in matched]
    points, mode = turns(values)
    check(points, 'Crude never swung by {:.0%} in the data, which is not believable'.format(SWING))
    stops = points + [len(matched) - 1]
    # The swings alternate, and the last one runs the way crude has gone since the last turn
    dirs = [mode if (len(stops) - 2 - k) % 2 == 0 else ('rise' if mode == 'fall' else 'fall') for k in range(len(stops) - 1)]
    legs = []
    for (i0, i1), direction in zip(zip(stops, stops[1:]), dirs):
        a, b = matched[i0], matched[i1]
        c0, c1 = whole(crude[a][0]), whole(crude[b][0])
        leg = {'dir': direction, 'from': a, 'to': b, 'open': i1 == len(matched) - 1,
               'pct': '{:+d}'.format(whole((c1 - c0) * 100 / c0)).replace('-', '−'),
               'crude': part(c0, c1)}
        for f in fuel.FUELS:
            leg[f] = part(pretax(a, fuel.EU, f), pretax(b, fuel.EU, f), c1 - c0)
        legs.append(leg)
    for leg in legs[:-1]:   # a finished swing always moved the way it is named, by a quarter or more
        check((leg['crude']['way'] == 'fallen') == (leg['dir'] == 'fall'), 'The swing from {} doesn’t move the way it should'.format(leg['from']))

    # The last swing, country by country: the EU first, then by name
    current = legs[-1]
    a, b = current['from'], current['to']
    crude_change = whole(crude[b][0]) - whole(crude[a][0])
    countries = []
    for code in [fuel.EU] + sorted(fuel.COUNTRIES, key=fuel.COUNTRIES.get):
        row = [code, 'EU average' if code == fuel.EU else fuel.COUNTRIES[code]]
        for f in fuel.FUELS:
            s0, s1 = pretax(a, code, f), pretax(b, code, f)
            row += [None, None] if s0 is None or s1 is None else [fuel.cents(s1 - s0), share(s1 - s0, crude_change)]
        countries.append(row)

    return {
        'week': week,
        'bulletin_week': bulletin_week,
        'brent_to': daily[-1][0].isoformat(),
        'from': first_month,
        'months': len(rows),
        'month_weeks': len(by_month[last_month]),
        'top': top / 1000,
        'ticks': ticks,
        'ends': ends(rows[-1], top),
        'swing': int(SWING * 100),
        'share_from': '{:g}'.format(SHARE_FROM / 10),   # in cents: '5'
        'barrel_litres': BARREL_LITRES,
        'legs': legs,
        'countries_cols': ['code', 'name', 'petrol_change', 'petrol_share', 'diesel_change', 'diesel_share'],
        'countries': countries,
        'sources': SOURCES,
        'cols': ['month', 'crude', 'petrol', 'diesel'],
        'rows': rows,
    }


def dumps(obj):
    """JSON with each row, swing and country on a line of its own, so a weekly update reads as a short diff."""
    lines = ['{']
    items = list(obj.items())
    for i, (key, value) in enumerate(items):
        comma = ',' if i < len(items) - 1 else ''
        if isinstance(value, list) and len(value) > 3 and isinstance(value[0], (list, dict)):
            rows = [json.dumps(r, separators=(',', ':'), ensure_ascii=False) for r in value]
            lines.append('{}:[\n{}\n]{}'.format(json.dumps(key), ',\n'.join(rows), comma))
        else:
            lines.append('{}:{}{}'.format(json.dumps(key), json.dumps(value, separators=(',', ':'), ensure_ascii=False), comma))
    lines.append('}')
    return '\n'.join(lines) + '\n'


def main(argv):
    today = dt.datetime.now(dt.timezone.utc).date()
    try:
        if len(argv) > 1:
            with open(argv[1], 'rb') as f:
                workbook = f.read()
        else:
            workbook = oil.fetch(fuel.WORKBOOK_URL)
        daily, _ = oil.eia_series('d')
        rates = oil.ecb_series(oil.EXR_KEY)
        data = build(workbook, daily, rates, today)
    except (DataError, OSError) as e:
        print('Crude oil data NOT updated: {}'.format(e), file=sys.stderr)
        print('The existing file is unchanged.', file=sys.stderr)
        return 1

    old = oil.load(CRUDE_JSON)
    if old and {k: v for k, v in old.items() if k != 'updated'} == data:
        print('No change: crude and pump prices still run to the week of {}.'.format(data['week']))
        return 0
    data = dict({'updated': today.isoformat()}, **data)
    oil.write_atomically([(CRUDE_JSON, dumps(data))])
    print('Wrote {} ({:,} bytes)'.format(os.path.relpath(CRUDE_JSON, ROOT), os.path.getsize(CRUDE_JSON)))
    c = data['legs'][-1]
    print('Week of {}: since its {} in the week of {}, crude has {} {}c a litre; before tax, petrol {}c and diesel {}c.'.format(
        data['week'], 'high' if c['dir'] == 'fall' else 'low', c['from'], c['crude']['way'], c['crude']['size'],
        c['petrol']['change'], c['diesel']['change']))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
