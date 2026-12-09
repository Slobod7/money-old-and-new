// Run: node tests/minimum-wage-vs-inflation.cjs. Checks that assets/js/minimum-wage-vs-inflation.js produces the exact
// same calculations, scales, bar positions, country series, sentences and table order from
// assets/data/minimum-wage-vs-inflation.json as scripts/update-minimum-wage-vs-inflation-data.py wrote into
// _data/minimum_wage_vs_inflation.json, plus edge cases (Cyprus, countries without a national minimum wage, sorting
// and URL fragments).
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const P = require('../assets/js/minimum-wage-vs-inflation.js');
const read = file => JSON.parse(fs.readFileSync(path.join(__dirname, '..', file), 'utf8'));
const page = read('_data/minimum_wage_vs_inflation.json');
const raw = read('assets/data/minimum-wage-vs-inflation.json');
const d = P.prepare(raw);
let checks = 0;
const same = (a, b, what) => { assert.deepEqual(a, b, what); checks++; };

// The two files agree on the structure and matched endpoint
same(d.keys, page.periods, 'periods');
same(d.months, page.months, 'months');
same(d.keys[d.last], page.period, 'latest period');
same(d.codes.length, 27, '27 EU countries');
same(Object.keys(d.none).sort(), ['AT', 'DK', 'FI', 'IT', 'SE'], 'five countries with no national rate');

// Opening view (default_start, default_price) matches Jekyll's precomputed ranking byte for byte
const rankDefault = P.buildRanking(d, page.default_start, page.default_price);
same(rankDefault, page.ranking, 'opening ranking matches Python output');

// Opening country view matches Jekyll's precomputed country object byte for byte
const countryDefault = P.buildCountry(d, page.default_country, page.default_start, page.default_price);
same(countryDefault, page.country, 'opening country view matches Python output');

// All 9 combinations of start date x price type produce 21 ranked countries, Cyprus as late, and 5 as none
for (const start of ['2015', '2019', '2021']) {
  for (const price of ['all', 'food', 'energy']) {
    const view = P.buildRanking(d, start, price);
    same(view.count, 21, `${start} ${price} ranked count`);
    same(view.late.map(r => r.code), ['CY'], `${start} ${price} Cyprus late`);
    same(view.none.map(r => r.code), ['AT', 'DK', 'FI', 'IT', 'SE'], `${start} ${price} none`);
    same(view.table_rows.length, 27, `${start} ${price} table has all 27`);
    same(view.ahead + view.behind + view.even, 21, `${start} ${price} tallies sum to 21`);
    // Uniform even axis steps (at most 7 ticks = 6 spans, step is even on 2015)
    assert.ok(view.ticks.length <= 7, `${start} ${price} at most 7 ticks`);
    if (start === '2015') same(view.scale[2] % 2, 0, `${start} ${price} even step`);
    // Romania carries the 2018 tax-shift note only when start is before 2018
    const roRow = view.rows.find(r => r.code === 'RO');
    if (start === '2015') assert.ok(roRow.note && roRow.note.includes('1,450 to 1,900 lei'), `RO ${price} 2015 note`);
    else same(roRow.note, undefined, `RO ${price} ${start} has no 2018 note`);
    const roCountry = P.buildCountry(d, 'RO', start, price);
    if (start === '2015') assert.ok(roCountry.sentence.includes('1,450 to 1,900 lei'), `RO ${price} 2015 sentence`);
    else assert.ok(!roCountry.sentence.includes('1,450 to 1,900 lei'), `RO ${price} ${start} no 2018 note`);
    // Descending sort by real_tenths
    for (let i = 1; i < view.rows.length; i++) {
      assert.ok(view.rows[i - 1].real_tenths >= view.rows[i].real_tenths, `${start} ${price} sorted`);
    }
    checks++;
    // Diverging bar geometry stays strictly inside [0, 100] and meets the zero line cleanly
    const zero = view.scale[3];
    for (const r of view.rows) {
      assert.ok(r.bar_left >= -0.02 && r.bar_left + r.bar_width <= 100.02, `${start} ${price} ${r.code} bounds`);
      if (r.real_tenths >= 0) assert.ok(Math.abs(r.bar_left - zero) < 0.02, `${r.code} positive bar starts at zero`);
      else assert.ok(Math.abs((r.bar_left + r.bar_width) - zero) < 0.02, `${r.code} negative bar ends at zero`);
    }
    checks++;
  }
}

// Hand-verifiable formula checks (Romania, Germany, Bulgaria for 2019 all items)
{
  const v = P.buildRanking(d, '2019', 'all');
  const byCode = Object.fromEntries(v.rows.map(r => [r.code, r]));
  for (const code of ['RO', 'DE', 'BG']) {
    const r = byCode[code];
    const expected = ((r.wage_now / r.wage_then) / (r.price_now / r.price_then) - 1) * 100;
    assert.ok(Math.abs(r.real_tenths / 10 - expected) <= 0.05001, `${code} formula check`);
    checks++;
  }
  // Exact arithmetic edge cases
  same(P.pctTenths(2000, 1000), 1000);
  same(P.realTenths(2000, 1000, 150, 100), 333);
  same(P.signedPct(333), '+33.3%');
  same(P.signedPct(-11), '−1.1%');
  same(P.signedPct(0), '0.0%');
  same(P.indexTenths(2000, 1000), 2000);
}

// Cyprus in country view: starts cleanly at 2023-S1 (= 100) with honest sentence
{
  const cy = P.buildCountry(d, 'CY', '2019', 'all');
  same(cy.status, 'late', 'Cyprus status');
  same(cy.base_period, '2023-S1', 'Cyprus base period');
  same(cy.points[0][2], 100, 'Cyprus wage starts at 100');
  same(cy.points[0][3], 100, 'Cyprus price starts at 100');
  assert.ok(cy.sentence.includes('1 January 2023'), 'Cyprus sentence mentions introduction date');
  checks++;
}

// Countries with no national minimum wage: no chart, honest sentence
for (const code of ['AT', 'DK', 'FI', 'IT', 'SE']) {
  const c = P.buildCountry(d, code, '2019', 'all');
  same(c.status, 'none', code + ' status');
  assert.ok(c.sentence.includes('has no national minimum wage'), code + ' sentence');
  checks++;
}

// Table sorting keeps late and none at the bottom except when sorting by name
{
  const view = P.buildRanking(d, '2019', 'all');
  const byRealAsc = P.tableOrder(d, view, 'real', 1);
  same(byRealAsc[0].code, view.rows[view.rows.length - 1].code, 'lowest real change first');
  same(byRealAsc.slice(-6).map(r => r.code), ['CY', 'AT', 'DK', 'FI', 'IT', 'SE'], 'late and none stay last');
  const byPriceDesc = P.tableOrder(d, view, 'price', -1);
  assert.ok(byPriceDesc[0].price_change_tenths >= byPriceDesc[1].price_change_tenths, 'price descending');
  checks++;
  const byNameAsc = P.tableOrder(d, view, 'name', 1);
  same(byNameAsc[0].code, 'AT', 'Austria first alphabetically');
  same(byNameAsc[26].code, 'SE', 'Sweden last alphabetically');
}

// URL hash parsing and round-trip
{
  const home = { start: page.default_start, price: page.default_price, country: page.default_country };
  const base = { start: home.start, price: home.price, country: home.country, sel: null };
  same(P.hashFor(base, home), '', 'opening view writes no hash');
  same(P.hashFor({ ...base, start: '2015' }, home), '#start=2015');
  same(P.hashFor({ ...base, price: 'energy', country: 'DE', sel: 'DE' }, home), '#prices=energy&country=DE');
  same(P.parseHash('#start=2021&prices=food&country=RO', d), { start: '2021', price: 'food', country: 'RO' });
  same(P.parseHash('#country=GR', d), { country: 'GR' });
  for (const bad of ['', '#', '#foo=bar', '#start=2018', '#prices=core', '#country=EL', '#country=XX', '#start=2019&prices=<script>']) {
    same(P.parseHash(bad, d), null, 'refused: ' + bad);
  }
}

console.log(`minimum-wage-vs-inflation: ${checks} checks passed`);
