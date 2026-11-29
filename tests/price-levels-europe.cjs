// Run: node tests/price-levels-europe.cjs. The price levels page's sums and sentences (assets/js/price-levels-europe.js),
// checked against the two files scripts/update-price-levels-data.py wrote: what the script worked out for Jekyll
// (ranks, shades, the sentences, the card for Europe, the comparison's rows and years) must be what the page's
// JavaScript works out from the figures, so the page reads the same before and after its script runs. Then the card
// for a country in the whole and in a part, a country with no figure, the table's orders and the address fragment.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const P = require('../assets/js/price-levels-europe.js');   // with no document, it only exports its functions
const read = file => JSON.parse(fs.readFileSync(path.join(__dirname, '..', file), 'utf8'));
const page = read('_data/price_levels_europe.json'), raw = read('assets/data/price-levels-europe.json');
const d = P.prepare(raw);
let checks = 0;
const same = (a, b, what) => { assert.deepEqual(a, b, what); checks++; };
const altered = change => { const copy = JSON.parse(JSON.stringify(raw)); change(copy); return P.prepare(copy); };

// The two files describe the same year and countries
same(raw.year, page.year); same(raw.years, page.years); same(raw.breaks, page.breaks);
same(d.codes.length, page.total); same(page.rows.length, page.total);
same(d.codes.filter(c => d.eu[c]).length, page.eu_total);
same(raw.measures, page.measures);
same(raw.history, page.history);

// Every country: what the table, the map and the matrix print
const order = P.ranks(d, 'all'), euOrder = P.ranks(d, 'all', true);
for (const row of page.rows) {
  const code = row.code, v = P.value(d, 'all', code);
  same(P.index(v), row.all_text, code + ' figure');
  same(P.flag(d, 'all', code), row.all_flag, code + ' flag');
  same(order[code].low, row.all_rank, code + ' rank');
  same(order[code].low + (order[code].tied ? '=' : ''), row.all_rank_text, code + ' rank as printed');
  same(P.bandClass(v, page.breaks), row.all_class, code + ' shade');
  same(P.againstEu(v), row.all_vs, code + ' against the EU');
  same(d.eu[code], row.eu, code + ' in the EU');
  if (row.eu) same(euOrder[code].low + (euOrder[code].tied ? '=' : ''), row.all_eu_rank_text, code + ' EU rank');
  for (const key of d.keys) same(P.has(d, key, code) ? P.index(P.value(d, key, code)) : '', row.texts[key], `${code} ${key} in the matrix`);
  same(P.tableCells(d, 'all', code).rank, row.all_rank_text, code + ' table cell');
}
same(page.rows.map(r => r.code), P.tableOrder(d, 'all', 'value', 1), 'the table opens cheapest first');

// Every measure: the sentence above the map, the extremes and the gaps
for (const key of d.keys) {
  same(P.summary(d, key), page.summary[key], key + ' summary');
  const e = P.extremes(d, key), pe = page.extremes[key];
  for (const end of ['low', 'high', 'eu_low', 'eu_high']) same([e[end].codes, e[end].names, e[end].text], [pe[end].codes, pe[end].names, pe[end].text], `${key} ${end}`);
  const gone = P.missing(d, key).map(c => d.names[c]);
  same(gone, page.gaps[key] || [], key + ' gaps');
}

// The card for Europe and the comparison, as Jekyll drew them
const europe = P.card(d, null, 'all');
same({ name: europe.name, value: europe.value, unit: europe.unit, rows: europe.rows, note: europe.note }, page.europe_card, 'the card for Europe');
const [A, B] = page.default_pair;
same([A, B], [page.compare.a, page.compare.b]);
same([d.names[A], d.names[B]], [page.compare.a_name, page.compare.b_name]);
same(P.verdict(d, 'all', A, B), page.compare.sentence, 'the comparison sentence');
same(P.compareRows(d, A, B).map(r => r.slice(0, 4)), page.compare.rows, 'the comparison table');
same(P.historyRows(d, A, B), page.compare.history, 'the comparison years');

// A country's card, in the whole and in a part
{
  const ro = P.card(d, 'RO', 'all'), parts = raw.parts.filter(k => P.has(d, k, 'RO'));
  const lo = parts.reduce((a, k) => (P.value(d, k, 'RO') < P.value(d, a, 'RO') ? k : a));
  const hi = parts.reduce((a, k) => (P.value(d, k, 'RO') > P.value(d, a, 'RO') ? k : a));
  same(ro.value, P.index(P.value(d, 'all', 'RO')));
  same(ro.unit, 'for everything households buy in ' + raw.year + ', where the EU average is 100');
  same(ro.rows[0], ['Against the EU average', P.againstEu(P.value(d, 'all', 'RO')), '']);
  same(ro.rows[1][0], 'Rank in Europe');
  same(ro.rows[2][0], 'Rank in the EU');
  same(ro.rows[3][0], 'In ' + (raw.year - raw.twenty));
  same(ro.rows[4], ['Cheapest for', d.label[lo], P.index(P.value(d, lo, 'RO'))]);
  same(ro.rows[5], ['Dearest for', d.label[hi], P.index(P.value(d, hi, 'RO'))]);
  for (const k of parts) {
    assert.ok(P.value(d, k, 'RO') >= P.value(d, lo, 'RO') && P.value(d, k, 'RO') <= P.value(d, hi, 'RO'), k + ' lies between the cheapest and dearest part');
    checks++;
  }
  same(/a weaker leu makes Romania look cheaper/.test(ro.note), true, 'Romania’s note names its currency');
  same(P.card(d, 'DE', 'all').note, '', 'a euro country needs no note on exchange rates');
  const food = P.card(d, 'RO', 'food');
  same(food.value, P.index(P.value(d, 'food', 'RO')));
  same(food.rows[3], ['Everything households buy', P.index(P.value(d, 'all', 'RO')), P.againstEu(P.value(d, 'all', 'RO')) + ' the EU average']);
  const ch = P.card(d, 'CH', 'all');
  same(ch.rows.some(r => r[0] === 'Rank in the EU'), false, 'no EU rank outside the EU');
}

// A country with no figure for a part: the United Kingdom has only the whole
{
  same(P.has(d, 'all', 'GB'), true);
  const gb = P.card(d, 'GB', 'food');
  same([gb.value, gb.empty, gb.rows], ['No figure', true, []]);
  same(gb.note, 'Eurostat publishes no figure for the United Kingdom for food and soft drinks. For everything households buy, its price level is ' + P.index(P.value(d, 'all', 'GB')) + '.');
  same(P.tableCells(d, 'food', 'GB'), { value: 'No figure', flag: '', vs: '–', rank: '–', euRank: '–' });
  same(P.tableOrder(d, 'food', 'value', 1).slice(-1), ['GB'], 'no figure sorts last');
  same(P.tableOrder(d, 'food', 'value', -1).slice(-1), ['GB'], 'last either way');
  same(P.verdict(d, 'food', 'GB', 'ES'), 'Eurostat publishes no figure for the United Kingdom for food and soft drinks.');
  same(P.compareRows(d, 'GB', 'ES')[3].slice(1, 4), ['No figure', P.index(P.value(d, 'food', 'ES')), '']);
  same(P.card(d, null, 'food').note.endsWith('Eurostat publishes no figure for the United Kingdom for food and soft drinks.'), true);
}

// Ties share a rank, and the next skips
{
  const t = altered(c => { c.values.all.DE = c.values.all.FR; });
  const r = P.ranks(t, 'all');
  same(r.DE.low, r.FR.low); same([r.DE.tied, r.FR.tied], [true, true]);
  same(P.tiedWith(t, 'all', 'DE'), ['FR']);
  same(/shared with France/.test(P.card(t, 'DE', 'all').rows[1][2]), true);
}

// Words and numbers
same(P.rankWords({ low: 1, high: 37, tied: false }, 37), 'Cheapest of 37');
same(P.rankWords({ low: 36, high: 2, tied: false }, 37), '2nd most expensive of 37');
same(P.rankWords({ low: 5, high: 30, tied: true }, 37), '5th= cheapest of 37');
same(P.difference(65.1, 108.3), '39.9% lower'); same(P.eurosFor(65.1, 108.3), 60);
same(P.pctTenths(100, 100.5), -5); same(P.eurosFor(50.5, 101), 50);
same(P.againstEu(100), 'the same as');

// The table's orders
same(P.tableOrder(d, 'all', 'name', 1)[0], 'AL');
same(P.tableOrder(d, 'all', 'value', -1)[0], page.extremes.all.high.codes[0]);

// The address fragment
same(P.parseHash('#country=RO&with=DE&prices=food', d), { country: 'RO', other: 'DE', key: 'food' });
same(P.parseHash('#prices=nonsense', d), null);
same(P.parseHash('#country=RO&with=RO', d), null);
same(P.parseHash('#top', d), null);
const home = { a: A, b: B };
same(P.hashFor({ sel: null, a: A, b: B, key: 'all' }, home), '');
same(P.hashFor({ sel: 'RO', a: 'RO', b: B, key: 'eating' }, home), '#country=RO&prices=eating');
same(P.hashFor({ sel: null, a: 'IE', b: 'ES', key: 'all' }, home), '#country=IE&with=ES');

console.log('price-levels-europe: ' + checks + ' checks passed');
