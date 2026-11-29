#!/usr/bin/env python3
"""Update the data behind the price levels page (data/cheapest-countries-in-europe.html and its three includes:
price-levels-map.html, price-levels-compare.html and price-levels-table.html).

Downloads, with no API key:
  - prc_ppp_ind_1   from Eurostat: price level indices (EU27_2020 = 100), once a year, for household spending as a
                    whole and for twelve parts of it, in the 27 EU countries and the ten other European countries
                    Eurostat compares (COICOP 2018 classification). The whole goes back to 1995; the parts to 2022.

Writes:
  _data/price_levels_europe.json         everything Jekyll draws: the latest year's figures for each country, cheapest
                                         first, with ranks and map shades, the sentences, the card, the comparison
                                         the page opens on, the figures its common questions quote, and every year of
                                         the whole for every country
  assets/data/price-levels-europe.json   the same figures, for the page's script (assets/js/price-levels-europe.js)

Run it from the repository root:   python3 scripts/update-price-levels-data.py
Standard library only. It reuses the download and file helpers of update-oil-data.py, so it follows the same rules:
every download is checked, and if one fails or looks wrong the script stops with an error and leaves both files
exactly as they were. When nothing in the data has changed, it rewrites nothing.

A price level index says what the same basket of goods and services costs in a country, at market exchange rates,
against the EU average, which Eurostat sets at 100. The page uses Eurostat's published indices as they are: it ranks
them, and sets one country's against another's, but it never works one out itself or makes an average. The files
show the latest year every country has a figure for household spending as a whole. A part can lack a figure for a
country (Eurostat publishes none of the parts for the United Kingdom), and the page says so instead of showing one.
"""

import datetime as dt
import importlib.util
import json
import os
import sys

_spec = importlib.util.spec_from_file_location('update_oil_data', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'update-oil-data.py'))
oil = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(oil)
DataError, check, fetch = oil.DataError, oil.check, oil.fetch

ROOT = oil.ROOT
PAGE_JSON = os.path.join(ROOT, '_data', 'price_levels_europe.json')
SCRIPT_JSON = os.path.join(ROOT, 'assets', 'data', 'price-levels-europe.json')

# The page's code (the map's, from _data/europe_map.json), Eurostat's code, the name, and whether it is in the EU,
# alphabetically by name
COUNTRIES = [
    ('AL', 'AL', 'Albania', False), ('AT', 'AT', 'Austria', True), ('BE', 'BE', 'Belgium', True),
    ('BA', 'BA', 'Bosnia and Herzegovina', False), ('BG', 'BG', 'Bulgaria', True), ('HR', 'HR', 'Croatia', True),
    ('CY', 'CY', 'Cyprus', True), ('CZ', 'CZ', 'Czechia', True), ('DK', 'DK', 'Denmark', True),
    ('EE', 'EE', 'Estonia', True), ('FI', 'FI', 'Finland', True), ('FR', 'FR', 'France', True),
    ('DE', 'DE', 'Germany', True), ('GR', 'EL', 'Greece', True), ('HU', 'HU', 'Hungary', True),
    ('IS', 'IS', 'Iceland', False), ('IE', 'IE', 'Ireland', True), ('IT', 'IT', 'Italy', True),
    ('LV', 'LV', 'Latvia', True), ('LT', 'LT', 'Lithuania', True), ('LU', 'LU', 'Luxembourg', True),
    ('MT', 'MT', 'Malta', True), ('ME', 'ME', 'Montenegro', False), ('NL', 'NL', 'Netherlands', True),
    ('MK', 'MK', 'North Macedonia', False), ('NO', 'NO', 'Norway', False), ('PL', 'PL', 'Poland', True),
    ('PT', 'PT', 'Portugal', True), ('RO', 'RO', 'Romania', True), ('RS', 'RS', 'Serbia', False),
    ('SK', 'SK', 'Slovakia', True), ('SI', 'SI', 'Slovenia', True), ('ES', 'ES', 'Spain', True),
    ('SE', 'SE', 'Sweden', True), ('CH', 'CH', 'Switzerland', False), ('TR', 'TR', 'Türkiye', False),
    ('GB', 'UK', 'United Kingdom', False),
]
EU_GEO = 'EU27_2020'   # 100 by definition: the script checks it is

# What the page compares: its key, Eurostat's category, the name on the page, and how a sentence says it. "all" is
# household final consumption expenditure, the measure Eurostat's own comparisons of consumer prices use. Goods and
# services split the same spending in two; the other ten are parts of it. PARTS are the ones the card names a
# country's cheapest and dearest from.
MEASURES = [
    ('all', 'E011', 'Everything', 'everything households buy'),
    ('goods', 'P0101', 'Goods', 'goods'),
    ('services', 'P0201', 'Services', 'services'),
    ('food', 'A0101', 'Food and soft drinks', 'food and soft drinks'),
    ('alcohol', 'A010201', 'Alcoholic drinks', 'alcoholic drinks'),
    ('tobacco', 'A010203', 'Tobacco', 'tobacco'),
    ('clothes', 'A0103', 'Clothes and shoes', 'clothes and shoes'),
    ('housing', 'A0104', 'Housing and energy', 'housing, water and household energy'),
    ('energy', 'A010405', 'Household energy', 'electricity, gas and other household fuels'),
    ('transport', 'A0107', 'Transport', 'transport'),
    ('comms', 'A0108', 'Phones and internet', 'phones, computers and the internet'),
    ('recreation', 'A0109', 'Recreation and culture', 'recreation, sport and culture'),
    ('eating', 'A0111', 'Restaurants and hotels', 'restaurants and hotels'),
]
KEYS = [k for k, _, _, _ in MEASURES]
PARTS = [k for k in KEYS if k not in ('all', 'goods', 'services')]

# The euro, for the card's note on exchange rates: the year each country's prices were first in euros (Montenegro
# uses the euro without being a member). Outside it, a price level also moves with the exchange rate. A country not
# listed has its own currency, named for the note.
EURO_SINCE = {
    'AT': 1999, 'BE': 1999, 'DE': 1999, 'ES': 1999, 'FI': 1999, 'FR': 1999, 'IE': 1999, 'IT': 1999, 'LU': 1999,
    'NL': 1999, 'PT': 1999, 'GR': 2001, 'ME': 2002, 'SI': 2007, 'CY': 2008, 'MT': 2008, 'SK': 2009, 'EE': 2011,
    'LV': 2014, 'LT': 2015, 'HR': 2023, 'BG': 2026,
}
CURRENCY_NAMES = {
    'AL': 'lek', 'BA': 'convertible mark', 'BG': 'lev', 'CZ': 'koruna', 'DK': 'krone', 'HU': 'forint', 'IS': 'króna',
    'MK': 'denar', 'NO': 'krone', 'PL': 'złoty', 'RO': 'leu', 'RS': 'dinar', 'SE': 'krona', 'CH': 'franc',
    'TR': 'lira', 'GB': 'pound',
}

# The comparison the page opens on: Romania, among the cheapest in the EU, against Germany, its biggest economy
DEFAULT_PAIR = ('RO', 'DE')

EUROSTAT_URL = ('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_ppp_ind_1'
                '?format=JSON&lang=EN&freq=A&indic_ppp=PLI_EU27_2020&{}&{}')
FIRST_YEAR = 1995
LOWEST, HIGHEST = 10, 500       # an index outside this range is taken as a fault
JUMP = (0.7, 1.45)              # nor may a country's index move further than this in a year, in any measure
MIN_COUNTRIES = 30              # a part with fewer countries than this in the latest year means a broken answer
TWENTY = 20                     # the card sets a country's level against the one this many years before

# Eurostat's flags. A letter not listed stops the script, so that it gets looked at.
FLAGS = {'e': 'estimated', 'p': 'provisional', 'b': 'break in series', 'd': 'definition differs', 'r': 'revised',
         'u': 'low reliability', 's': 'Eurostat estimate'}

# The map's five shades, the same for every measure so that the parts can be set against each other: two below the
# EU average, one around it (within 10 points either way), two above. A figure on a break joins the band above.
BREAKS = [70, 90, 110, 130]
LEGEND = ['Under 70', '70 to 90', '90 to 110', '110 to 130', '130 or more']

SOURCES = {
    'prices': 'Eurostat, purchasing power parities, price level indices and real expenditures for ESA 2010 '
              'aggregates (prc_ppp_ind_1), price level indices, EU27_2020 = 100.',
}


# Reading Eurostat's answer ------------------------------------------------------------------------

def read_eurostat(text):
    """Eurostat's JSON-stat answer as ({category: {Eurostat geo: {year: value}}}, {category: {geo: {year: flags}}},
    the date updated, [years]). Checked to be yearly price level indices against the EU27."""
    data = json.loads(text)
    ids = data.get('id', [])
    check(ids == ['freq', 'indic_ppp', 'ppp_cat18', 'geo', 'time'], "Eurostat's layout has changed: {}".format(ids))
    size = dict(zip(ids, data['size']))
    dims = data['dimension']
    freq = list(dims['freq']['category']['index'])
    check(freq == ['A'], 'Eurostat returned freq {} instead of A'.format(freq))
    indic = list(dims['indic_ppp']['category']['index'])
    check(indic == ['PLI_EU27_2020'], 'Eurostat returned {} instead of price level indices'.format(indic))
    cats = dims['ppp_cat18']['category']['index']
    wanted = [c for _, c, _, _ in MEASURES]
    check(set(wanted) <= set(cats), 'Eurostat left out categories: {}'.format(sorted(set(wanted) - set(cats))))
    geos = dims['geo']['category']['index']
    times = dims['time']['category']['index']
    for year in times:
        check(len(year) == 4 and year.isdigit(), 'Eurostat returned the period {!r}, not a year'.format(year))
    cells = data.get('value')
    check(isinstance(cells, dict) and cells, 'Eurostat returned no figures')
    marks = data.get('status') or {}
    values, flags = {}, {}
    for cat, c in cats.items():
        values[cat], flags[cat] = {}, {}
        for geo, g in geos.items():
            values[cat][geo], flags[cat][geo] = {}, {}
            for year, t in times.items():
                cell = str((c * size['geo'] + g) * size['time'] + t)
                mark = str(marks.get(cell, ''))
                unknown = set(mark) - set(FLAGS)
                check(not unknown, 'Unexpected flag {!r} on {} {} {}'.format(mark, geo, cat, year))
                value = cells.get(cell)
                if value is not None:
                    values[cat][geo][int(year)] = round(float(value), 1)
                if mark:
                    flags[cat][geo][int(year)] = mark
    updated = str(data.get('updated', ''))[:10]
    dt.date.fromisoformat(updated)
    return values, flags, updated, sorted(int(y) for y in times)


# Numbers and words as the page prints them --------------------------------------------------------

def tenths_of(v):
    """An index as a whole number of tenths: 65.1 is 651."""
    return int(round(v * 10))


def index_text(v):
    return '{:.1f}'.format(v)


def tenths_text(t):
    """A number of tenths as 2.0, 18.9."""
    return '{}.{}'.format(abs(t) // 10, abs(t) % 10)


def pct_tenths(a, b):
    """How far a is above (or below) b, in tenths of a percent, rounded half away from zero in whole-number arithmetic
    so that the page's JavaScript (pctTenths) gets the same answer to the last digit."""
    a, b = tenths_of(a), tenths_of(b)
    n = 1000 * (a - b)
    q = (2 * abs(n) + b) // (2 * b)
    return q if n >= 0 else -q


def ratio_tenths(a, b):
    """a as a multiple of b, in tenths (3.2 times is 32), rounded half up in whole-number arithmetic (ratioTenths)."""
    a, b = tenths_of(a), tenths_of(b)
    return (20 * a + b) // (2 * b)


def euros_for(a, b):
    """What costs €100 in the country at b costs this many whole euros in the one at a, rounded half up (eurosFor)."""
    a, b = tenths_of(a), tenths_of(b)
    return (200 * a + b) // (2 * b)


def against_eu(v):
    """An index against the EU's 100, as the page says it: 34.9% below, 36.2% above, the same as."""
    t = tenths_of(v) - 1000
    return 'the same as' if t == 0 else '{}% {}'.format(tenths_text(t), 'above' if t > 0 else 'below')


def difference(a, b):
    """One country's index against another's, as the comparison's table says it: 39.9% lower, 25.7% higher, the same."""
    t = pct_tenths(a, b)
    return 'the same' if t == 0 else '{}% {}'.format(tenths_text(t), 'higher' if t > 0 else 'lower')


def long_date(iso):
    d = dt.date.fromisoformat(iso)
    return '{} {}'.format(d.day, d.strftime('%B %Y'))


def ordinal(n):
    return '{}{}'.format(n, 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))


def place(name):
    """A name as it reads in a sentence: the Netherlands, the United Kingdom."""
    return 'the ' + name if name in ('Netherlands', 'United Kingdom') else name


def possessive(name):
    p = place(name)
    return p + '’' if p.endswith('s') else p + '’s'


def capital(text):
    return text[:1].upper() + text[1:]


def join(names):
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


def ranks(values):
    """Competition ranks, cheapest first, and from the dearest: equal figures share a rank and the next rank skips the
    shared places (1, 2, 2, 4). values is {code: value}; returns {code: (from the cheapest, from the dearest, tied)}."""
    out = {}
    for code, v in values.items():
        low = 1 + sum(1 for w in values.values() if w < v)
        high = 1 + sum(1 for w in values.values() if w > v)
        tied = sum(1 for w in values.values() if w == v) > 1
        out[code] = (low, high, tied)
    return out


def rank_words(rank, of):
    """A rank as the card says it: Cheapest of 37, 5th cheapest of 37, Most expensive of 37, 2nd most expensive of 37.
    rank is (from the cheapest, from the dearest, tied); the nearer end names it, the cheap end on a draw."""
    low, high, tied = rank
    mark = '=' if tied else ''
    if low <= high:
        words = 'Cheapest' if low == 1 and not tied else '{}{} cheapest'.format(ordinal(low), mark)
    else:
        words = 'Most expensive' if high == 1 and not tied else '{}{} most expensive'.format(ordinal(high), mark)
    return '{} of {}'.format(words, of)


def band_class(value):
    """Which shade a figure takes: 0 (cheapest) to 4 (dearest). A figure on a break joins the band above."""
    return sum(1 for b in BREAKS if value >= b)


# The sentences ------------------------------------------------------------------------------------

def extremes(values, names, eu):
    """The lowest and highest in Europe and in the EU: {low, high, eu_low, eu_high}, each {codes, names, value, text}."""
    def pick(codes, fn):
        v = fn(values[c] for c in codes)
        hit = sorted((c for c in codes if values[c] == v), key=lambda c: names[c])
        return {'codes': hit, 'names': join([place(names[c]) for c in hit]), 'value': v, 'text': index_text(v)}
    every = list(values)
    members = [c for c in every if eu[c]]
    return {'low': pick(every, min), 'high': pick(every, max), 'eu_low': pick(members, min), 'eu_high': pick(members, max)}


def summary(key, values, names, eu):
    """The sentence above the map, for one measure. assets/js/price-levels-europe.js writes the same (summary)."""
    phrase = dict((k, p) for k, _, _, p in MEASURES)[key]
    e = extremes(values, names, eu)
    times = tenths_text(ratio_tenths(e['high']['value'], e['low']['value']))
    out = ('For {}, prices are lowest in {}, at {}, and highest in {}, at {}: {} times as high.'
           .format(phrase, e['low']['names'], e['low']['text'], e['high']['names'], e['high']['text'], times))
    low_differs = e['eu_low']['codes'] != e['low']['codes']
    high_differs = e['eu_high']['codes'] != e['high']['codes']
    if low_differs and high_differs:
        out += ' In the EU, they are lowest in {}, at {}, and highest in {}, at {}.'.format(
            e['eu_low']['names'], e['eu_low']['text'], e['eu_high']['names'], e['eu_high']['text'])
    elif low_differs:
        out += ' In the EU, they are lowest in {}, at {}.'.format(e['eu_low']['names'], e['eu_low']['text'])
    elif high_differs:
        out += ' In the EU, they are highest in {}, at {}.'.format(e['eu_high']['names'], e['eu_high']['text'])
    return out


def verdict(key, a, b, latest, names):
    """The sentence above the comparison, for one measure. assets/js/price-levels-europe.js writes the same (verdict)."""
    phrase = dict((k, p) for k, _, _, p in MEASURES)[key]
    va, vb = latest[key].get(a), latest[key].get(b)
    na, nb = place(names[a]), place(names[b])
    if va is None or vb is None:
        gone = [n for n, v in ((na, va), (nb, vb)) if v is None]
        return 'Eurostat publishes no figure for {} for {}.'.format(join(gone), phrase)
    t = pct_tenths(va, vb)
    if t == 0:
        return 'Prices for {} are the same in {} as in {}.'.format(phrase, na, nb)
    return 'Prices for {} are {}% {} in {} than in {}: what costs €100 in {} costs about €{} in {}.'.format(
        phrase, tenths_text(t), 'higher' if t > 0 else 'lower', na, nb, nb, euros_for(va, vb), na)


# Putting it together ------------------------------------------------------------------------------

def assemble(values, flags, source_updated, year_list, today):
    """Both files' contents from what was downloaded, as (page, script)."""
    names = {code: name for code, _, name, _ in COUNTRIES}
    eu = {code: member for code, _, _, member in COUNTRIES}
    at = {code: e for code, e, _, _ in COUNTRIES}
    codes = [code for code, _, _, _ in COUNTRIES]
    cat = {k: c for k, c, _, _ in MEASURES}
    labels = {k: label for k, _, label, _ in MEASURES}
    get = lambda key, code, year: values[cat[key]].get(at[code], {}).get(year)

    # The latest year every country has the whole for, and any newer one still waiting for some
    candidates = [y for y in year_list if any(get('all', c, y) is not None for c in codes)]
    check(candidates, 'Eurostat returned no figures for any country')
    year, pending = None, None
    for y in reversed(candidates):
        missing = [c for c in codes if get('all', c, y) is None]
        if not missing:
            year = y
            break
        if pending is None:
            pending = {'year': y, 'missing': missing, 'missing_names': [names[c] for c in missing]}
    check(year, 'No year has a figure for every country')
    oldest = today.year - (1 if today.month >= 9 else 2)
    check(year >= oldest, 'Price levels are stale: latest is {}, and by {} it should be {} or later'.format(year, today.isoformat(), oldest))

    # Each measure's figures for that year, checked
    latest = {}
    for key in KEYS:
        eu_value = values[cat[key]].get(EU_GEO, {}).get(year)
        check(eu_value == 100.0, 'The EU figure for {} in {} is {}, not 100'.format(labels[key], year, eu_value))
        latest[key] = {c: get(key, c, year) for c in codes if get(key, c, year) is not None}
        check(len(latest[key]) >= MIN_COUNTRIES, 'Only {} countries have a figure for {} in {}'.format(len(latest[key]), labels[key], year))
        for c, v in latest[key].items():
            check(LOWEST < v < HIGHEST, '{} {} {} is implausible: {}'.format(names[c], labels[key], year, v))
            was = get(key, c, year - 1)
            if was:
                check(JUMP[0] <= v / was <= JUMP[1], '{} {} moved from {} to {} in a year'.format(names[c], labels[key], was, v))
    check(len(latest['all']) == len(codes), 'Not every country has the whole for {}'.format(year))

    # Every year of the whole from the first, for every country: the figure, or None
    years = list(range(FIRST_YEAR, year + 1))
    check(all(y in year_list for y in years), 'Eurostat skipped a year')
    history = {c: [get('all', c, y) for y in years] for c in codes}
    check(all(any(v is not None for v in history[c]) for c in codes), 'A country has no history')

    # The flags on the latest year's figures, and on the whole's history
    marks = {}
    for key in KEYS:
        for c in codes:
            mark = flags[cat[key]].get(at[c], {}).get(year, '')
            if mark and c in latest[key]:
                marks.setdefault(key, {})[c] = mark
    history_marks = {}
    for c in codes:
        for y, mark in flags[cat['all']].get(at[c], {}).items():
            if y in years and history[c][years.index(y)] is not None:
                history_marks.setdefault(c, {})[str(y)] = mark

    order = {key: ranks(latest[key]) for key in KEYS}
    eu_order = {key: ranks({c: v for c, v in latest[key].items() if eu[c]}) for key in KEYS}
    n_eu = sum(1 for c in codes if eu[c])

    def flag_text(key, code):
        return marks.get(key, {}).get(code, '')

    def row(code):
        v = latest['all'][code]
        out = {'code': code, 'name': names[code], 'eu': eu[code],
               'all': v, 'all_text': index_text(v), 'all_flag': flag_text('all', code), 'all_class': band_class(v),
               'all_rank': order['all'][code][0], 'all_rank_text': '{}{}'.format(order['all'][code][0], '=' if order['all'][code][2] else ''),
               'all_vs': against_eu(v),
               'texts': {k: (index_text(latest[k][code]) if code in latest[k] else '') for k in KEYS}}
        if eu[code]:
            r = eu_order['all'][code]
            out['all_eu_rank_text'] = '{}{}'.format(r[0], '=' if r[2] else '')
        return out

    # Cheapest first; equal figures by name
    ranked = sorted(codes, key=lambda c: (latest['all'][c], names[c]))
    rows = [row(c) for c in ranked]

    # The card for Europe as a whole, as assets/js/price-levels-europe.js draws it with no country chosen (card)
    e = extremes(latest['all'], names, eu)
    europe_card = {
        'name': 'Europe', 'value': '{} to {}'.format(e['low']['text'], e['high']['text']),
        'unit': 'for everything households buy in {}, where the EU average is 100'.format(year),
        'rows': [['Cheapest', e['low']['text'], capital(e['low']['names'])], ['Most expensive', e['high']['text'], capital(e['high']['names'])],
                 ['Cheapest in the EU', e['eu_low']['text'], capital(e['eu_low']['names'])],
                 ['Most expensive in the EU', e['eu_high']['text'], capital(e['eu_high']['names'])]],
        'note': '{} countries: the 27 in the EU and {} more that Eurostat compares. The EU average is 100 by definition.'.format(len(codes), len(codes) - n_eu),
    }

    a, b = DEFAULT_PAIR

    def cell(key, code):
        return index_text(latest[key][code]) if code in latest[key] else 'No figure'

    compare_rows = [[labels[k], cell(k, a), cell(k, b), difference(latest[k][a], latest[k][b]) if a in latest[k] and b in latest[k] else '']
                    for k in KEYS]
    first = next(i for i in range(len(years)) if history[a][i] is not None or history[b][i] is not None)
    hist_cell = lambda c, i: index_text(history[c][i]) if history[c][i] is not None else '–'
    history_rows = [[str(years[i]), hist_cell(a, i), hist_cell(b, i)] for i in range(len(years) - 1, first - 1, -1)]

    # The figures the page's common questions quote: _includes/faq-fill.html swaps each [name] for its value
    lo, hi, elo, ehi = e['low'], e['high'], e['eu_low'], e['eu_high']
    faq = {
        'pl_year': str(year),
        'pl_cheapest': capital(lo['names']), 'pl_cheapest_value': lo['text'], 'pl_cheapest_vs': against_eu(lo['value']),
        'pl_dearest': capital(hi['names']), 'pl_dearest_value': hi['text'], 'pl_dearest_vs': against_eu(hi['value']),
        'pl_eu_cheapest': capital(elo['names']), 'pl_eu_cheapest_value': elo['text'],
        'pl_eu_dearest': capital(ehi['names']), 'pl_eu_dearest_value': ehi['text'],
        'pl_times': tenths_text(ratio_tenths(hi['value'], lo['value'])),
        'pl_published': long_date(source_updated),
    }

    other_flags = sorted({(labels[k], names[c], FLAGS[letter]) for k in KEYS for c, mark in marks.get(k, {}).items() for letter in mark})
    gaps = {k: [names[c] for c in codes if c not in latest[k]] for k in KEYS if len(latest[k]) < len(codes)}

    shared = {
        'source_updated': source_updated,
        'year': year,
        'first_year': FIRST_YEAR,
        'pending': pending,
        'measures': [[k, label, phrase] for k, _, label, phrase in MEASURES],
        'parts': PARTS,
        'countries_cols': ['code', 'name', 'in the EU', 'in euros that year', 'currency'],
        'countries': [[c, names[c], eu[c], EURO_SINCE.get(c, 9999) <= year, CURRENCY_NAMES.get(c, 'euro')] for c in codes],
        'breaks': BREAKS,
        'default_pair': [a, b],
        'twenty': TWENTY,
    }
    script = dict(shared, **{
        'values': latest,
        'flags': marks,
        'years': years,
        'history': history,
        'history_flags': history_marks,
    })
    page = dict(shared, **{
        'total': len(codes),
        'eu_total': n_eu,
        'legend': LEGEND,
        'rows': rows,
        'summary': {k: summary(k, latest[k], names, eu) for k in KEYS},
        'extremes': {k: extremes(latest[k], names, eu) for k in KEYS},
        'europe_card': europe_card,
        'compare': {'a': a, 'b': b, 'a_name': names[a], 'b_name': names[b], 'sentence': verdict('all', a, b, latest, names), 'rows': compare_rows, 'history': history_rows},
        'faq': faq,
        'gaps': gaps,
        'other_flags': [list(f) for f in other_flags],
        'years': years,
        'history': history,
        'sources': SOURCES,
    })
    return page, script


def revisions(old, new):
    """Figures Eurostat changed or withdrew since the last saved file: [year, code, measure, was, now], from the whole's
    history and from the latest year's parts. A year the old file didn't have is new, not revised. None when there is
    no old file to compare with."""
    if not old or 'history' not in old:
        return None
    out = []
    for code, now in new['history'].items():
        was = old['history'].get(code)
        if not was:
            continue
        for i, y in enumerate(old['years']):
            if y in new['years']:
                v = now[new['years'].index(y)]
                if was[i] != v:
                    out.append([y, code, 'all', was[i], v])
    if old.get('year') == new['year']:
        for key, figures in new['values'].items():
            if key == 'all':
                continue
            for code in sorted(set(figures) | set(old.get('values', {}).get(key, {}))):
                was, now = old.get('values', {}).get(key, {}).get(code), figures.get(code)
                if was != now:
                    out.append([new['year'], code, key, was, now])
    return out


def dumps(obj):
    """oil.dumps, with a list of objects written one to a line, so that a data update reads as a short diff."""
    lines, items = ['{'], list(obj.items())
    for i, (key, value) in enumerate(items):
        comma = ',' if i < len(items) - 1 else ''
        if isinstance(value, list) and value and isinstance(value[0], (list, dict)):
            rows = [json.dumps(r, separators=(',', ':'), ensure_ascii=False) for r in value]
            lines.append('{}:[\n{}\n]{}'.format(json.dumps(key), ',\n'.join(rows), comma))
        elif isinstance(value, dict) and value and key in ('history', 'values', 'extremes', 'summary'):
            rows = ['{}:{}'.format(json.dumps(k), json.dumps(v, separators=(',', ':'), ensure_ascii=False)) for k, v in value.items()]
            lines.append('{}:{{\n{}\n}}{}'.format(json.dumps(key), ',\n'.join(rows), comma))
        else:
            lines.append('{}:{}{}'.format(json.dumps(key), json.dumps(value, separators=(',', ':'), ensure_ascii=False), comma))
    lines.append('}')
    return '\n'.join(lines) + '\n'


def build(today):
    geo = '&'.join('geo=' + e for e in [EU_GEO] + [e for _, e, _, _ in COUNTRIES])
    cats = '&'.join('ppp_cat18=' + c for _, c, _, _ in MEASURES)
    values, flags, updated, year_list = read_eurostat(fetch(EUROSTAT_URL.format(cats, geo)).decode('utf-8'))
    return assemble(values, flags, updated, year_list, today)


def main():
    today = dt.datetime.now(dt.timezone.utc).date()
    try:
        page, script = build(today)
    except (DataError, KeyError, ValueError, TypeError, ZeroDivisionError, StopIteration) as e:
        print('Price levels NOT updated: {}'.format(e), file=sys.stderr)
        print('The existing files are unchanged.', file=sys.stderr)
        return 1

    old_page, old_script = oil.load(PAGE_JSON), oil.load(SCRIPT_JSON)
    strip = lambda d: {k: v for k, v in (d or {}).items() if k not in ('updated', 'revisions')}
    if old_page and old_script and strip(old_page) == page and strip(old_script) == script:
        print('No change: price levels still at {}.'.format(page['year']))
        return 0

    # 'updated' is the day this script last found new data, so an unchanged run leaves the files byte for byte alone.
    # 'revisions' lists what Eurostat changed in figures the previous file already had.
    changed = revisions(old_script, script)
    page = dict({'updated': today.isoformat(), 'revisions': changed}, **page)
    script = dict({'updated': today.isoformat()}, **script)
    oil.write_atomically([(PAGE_JSON, dumps(page)), (SCRIPT_JSON, dumps(script))])
    for path in (PAGE_JSON, SCRIPT_JSON):
        print('Wrote {} ({:,} bytes)'.format(os.path.relpath(path, ROOT), os.path.getsize(path)))
    e = page['extremes']['all']
    print('Price levels for {} ({} countries); Eurostat last updated {}.'.format(page['year'], page['total'], page['source_updated']))
    print('Cheapest: {} {}; most expensive: {} {}. In the EU: {} {} to {} {}.'.format(
        e['low']['names'], e['low']['text'], e['high']['names'], e['high']['text'],
        e['eu_low']['names'], e['eu_low']['text'], e['eu_high']['names'], e['eu_high']['text']))
    if page['pending']:
        print('Eurostat has {} for some countries but not yet for {}: the page stays at {}.'.format(page['pending']['year'], ', '.join(page['pending']['missing_names']), page['year']))
    if changed:
        print('{} figure(s) revised since the last update, first: {}'.format(len(changed), changed[0]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
