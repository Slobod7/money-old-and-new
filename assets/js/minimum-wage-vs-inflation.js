/* The minimum-wage-vs-inflation page (_includes/pay-vs-prices-ranking.html, pay-vs-prices-country.html and
   pay-vs-prices-table.html).
   Jekyll draws the opening view (1 January 2019, all items), the top country's indexed line chart and the 27-country
   table, so the page reads cleanly without this script. With it: switching start date (2015, 2019, 2021) or prices
   (all items, food, energy) updates all three sections together; selecting any country in the ranking or table opens
   its indexed two-line chart; hover, tap and arrow keys read every half-year on the chart; and the table sorts by
   any column.
   Reads assets/data/minimum-wage-vs-inflation.json from this site: no outside requests, cookies or storage. The URL
   fragment (#start=2015&prices=food&country=RO) makes any view shareable. Pure calculations are exported for
   tests/minimum-wage-vs-inflation.cjs. */
(function (root) {
  'use strict';

  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var MINUS = '−';
  var BAR_STEPS = [5, 10, 20, 40, 50, 100];
  var BAR_MAX_SPANS = 6;
  var INDEX_STEPS = [5, 10, 20, 25, 50, 100];
  var INDEX_MAX_SPANS = 6;
  var SVG = 'http://www.w3.org/2000/svg';

  // Data preparation ----------------------------------------------------------------------------------

  function prepare(raw) {
    var d = {
      raw: raw,
      names: {},
      currency: {},
      codes: [],
      none: {},
      starts: {},
      startList: raw.starts,
      prices: {},
      priceList: raw.prices_list,
      keys: raw.periods,
      months: raw.months,
      last: raw.periods.length - 1
    };
    raw.countries.forEach(function (c) {
      d.names[c[0]] = c[1];
      d.currency[c[0]] = { iso: c[2], format: c[3], label: c[4] };
      d.codes.push(c[0]);
    });
    raw.no_national.forEach(function (code) { d.none[code] = true; });
    raw.starts.forEach(function (s) {
      d.starts[s[0]] = { key: s[0], period: s[1], month: s[2], label: s[3], index: raw.periods.indexOf(s[1]) };
    });
    raw.prices_list.forEach(function (p) {
      d.prices[p[0]] = { key: p[0], label: p[1], phrase: p[2] };
    });
    return d;
  }

  function byName(d, a, b) {
    return d.names[a] < d.names[b] ? -1 : d.names[a] > d.names[b] ? 1 : 0;
  }

  // Exact integer arithmetic (matches scripts/update-minimum-wage-vs-inflation-data.py) ---------------

  function roundTenthsBig(num, den) {
    var n = 1000n * num;
    var absN = n < 0n ? -n : n;
    var q = (2n * absN + den) / (2n * den);
    return Number(n >= 0n ? q : -q);
  }

  function pctTenths(now, start) {
    var a = BigInt(Math.round(now * 100));
    var b = BigInt(Math.round(start * 100));
    return roundTenthsBig(a - b, b);
  }

  function realTenths(wNow, wStart, pNow, pStart) {
    var w1 = BigInt(Math.round(wNow * 100));
    var w0 = BigInt(Math.round(wStart * 100));
    var p1 = BigInt(Math.round(pNow * 100));
    var p0 = BigInt(Math.round(pStart * 100));
    return roundTenthsBig(w1 * p0 - w0 * p1, w0 * p1);
  }

  function indexTenths(now, start) {
    var a = BigInt(Math.round(now * 100));
    var b = BigInt(Math.round(start * 100));
    return Number((2000n * a + b) / (2n * b));
  }

  // Formatting & grammar ------------------------------------------------------------------------------

  function tenthsAbs(t) {
    var a = Math.abs(t);
    return Math.floor(a / 10) + '.' + (a % 10);
  }

  function signedPct(t) {
    if (t === 0) return '0.0%';
    return (t > 0 ? '+' : MINUS) + tenthsAbs(t) + '%';
  }

  function amount(v) {
    var whole = v === Math.floor(v);
    var text = whole ? String(v) : v.toFixed(2);
    var parts = text.split('.');
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return parts.join('.');
  }

  function national(d, code, v) {
    return v == null ? '–' : d.currency[code].format.replace('{}', amount(v));
  }

  function place(name) {
    return name === 'Netherlands' ? 'the Netherlands' : name;
  }

  function possessive(name) {
    var p = place(name);
    return p + (/s$/.test(p) ? '’' : '’s');
  }

  function capital(text) {
    return text.charAt(0).toUpperCase() + text.slice(1);
  }

  function join(names) {
    return names.length === 1 ? names[0] : names.slice(0, -1).join(', ') + ' and ' + names[names.length - 1];
  }

  function periodDate(key) {
    return key.slice(0, 4) + (key.slice(-1) === '1' ? '-01-01' : '-07-01');
  }

  function shortPeriod(key) {
    return (key.slice(-1) === '1' ? 'Jan ' : 'Jul ') + key.slice(0, 4);
  }

  function longDate(iso) {
    return +iso.slice(8, 10) + ' ' + MONTHS[+iso.slice(5, 7) - 1] + ' ' + iso.slice(0, 4);
  }

  function monthName(ym) {
    return MONTHS[+ym.slice(5, 7) - 1] + ' ' + ym.slice(0, 4);
  }

  // Chart scales --------------------------------------------------------------------------------------

  function round2(v) {
    return Math.round(v * 100) / 100;
  }

  function round1(v) {
    return Math.round(v * 10) / 10;
  }

  function divergingScale(tenthsList) {
    if (!tenthsList.length) return [-10, 10, 10, 50];
    var loRaw = Math.min(0, Math.min.apply(null, tenthsList) / 10);
    var hiRaw = Math.max(0, Math.max.apply(null, tenthsList) / 10);
    var step = BAR_STEPS[BAR_STEPS.length - 1];
    for (var i = 0; i < BAR_STEPS.length; i++) {
      var cand = BAR_STEPS[i];
      var loC = loRaw < 0 ? Math.floor(loRaw / cand) * cand : 0;
      var hiC = hiRaw > 0 ? Math.ceil(hiRaw / cand) * cand : 0;
      if (hiC === loC) hiC = cand;
      if ((hiC - loC) / cand <= BAR_MAX_SPANS) { step = cand; break; }
    }
    var lo = loRaw < 0 ? Math.floor(loRaw / step) * step : 0;
    var hi = hiRaw > 0 ? Math.ceil(hiRaw / step) * step : 0;
    if (hi === lo) hi = step;
    var zeroPct = round2((-lo / (hi - lo)) * 100);
    return [lo, hi, step, zeroPct];
  }

  function indexScale(values) {
    if (!values.length) return [90, 110, 10];
    var loRaw = Math.min(100, Math.min.apply(null, values));
    var hiRaw = Math.max(100, Math.max.apply(null, values));
    var step = INDEX_STEPS[INDEX_STEPS.length - 1];
    for (var i = 0; i < INDEX_STEPS.length; i++) {
      var cand = INDEX_STEPS[i];
      var loC = Math.floor(loRaw / cand) * cand;
      var hiC = Math.ceil(hiRaw / cand) * cand;
      if (hiC === loC) hiC = loC + cand;
      if ((hiC - loC) / cand <= INDEX_MAX_SPANS) { step = cand; break; }
    }
    var lo = Math.floor(loRaw / step) * step;
    var hi = Math.ceil(hiRaw / step) * step;
    if (hi === lo) hi = lo + step;
    return [lo, hi, step];
  }

  // Sentences -----------------------------------------------------------------------------------------

  function movedVerb(t) {
    return t > 0 ? 'rose' : t < 0 ? 'fell' : 'changed by';
  }

  function outcomeClause(rTenths) {
    if (rTenths > 0) return 'pay pulled ahead of prices by ' + tenthsAbs(rTenths) + '%';
    if (rTenths < 0) return 'prices pulled ahead of pay by ' + tenthsAbs(rTenths) + '%';
    return 'pay matched prices';
  }

  function rankingSummary(startDate, pricePhrase, rows) {
    if (!rows.length) return '';
    var ahead = rows.filter(function (r) { return r.real_tenths > 0; });
    var behind = rows.filter(function (r) { return r.real_tenths < 0; });
    var even = rows.filter(function (r) { return r.real_tenths === 0; });
    var n = rows.length;
    var since = 'Since ' + longDate(startDate);
    if (ahead.length && behind.length) {
      var top = ahead[0];
      if (behind.length <= 3) {
        var tail = join(behind.map(function (r) { return place(r.name) + ' (' + r.real_text + ')'; }));
        return since + ', the minimum wage outpaced ' + pricePhrase + ' in ' + ahead.length + ' of ' + n +
          ' EU countries, led by ' + place(top.name) + ' (' + top.real_text + '). Prices pulled ahead in ' +
          behind.length + ': ' + tail + '.';
      }
      var worst = behind[behind.length - 1];
      return since + ', the minimum wage outpaced ' + pricePhrase + ' in ' + ahead.length + ' of ' + n +
        ' EU countries, led by ' + place(top.name) + ' (' + top.real_text + '). Prices pulled ahead in ' +
        behind.length + ', furthest in ' + place(worst.name) + ' (' + worst.real_text + ').';
    }
    if (ahead.length && !behind.length) {
      var low = rows[rows.length - 1];
      var extra = even.length ? ' (and matched prices in ' + even.length + ')' : '';
      return since + ', the minimum wage outpaced ' + pricePhrase + ' in ' + ahead.length + ' of ' + n +
        ' EU countries' + extra + ', from ' + place(ahead[0].name) + ' (' + ahead[0].real_text + ') to ' +
        place(low.name) + ' (' + low.real_text + ').';
    }
    if (behind.length && !ahead.length) {
      var worstAll = behind[behind.length - 1], bestAll = rows[0];
      return since + ', ' + pricePhrase + ' outpaced the minimum wage in ' + behind.length + ' of ' + n +
        ' EU countries, furthest in ' + place(worstAll.name) + ' (' + worstAll.real_text + ') and least in ' +
        place(bestAll.name) + ' (' + bestAll.real_text + ').';
    }
    return since + ', the minimum wage matched ' + pricePhrase + ' in all ' + n + ' EU countries.';
  }

  function rowNote(code, startDate) {
    if (code === 'RO' && startDate < '2018-01-01') {
      return [
        'Includes the 1 Jan 2018 rise from 1,450 to 1,900 lei gross, mostly because social contributions moved to the employee, so take-home pay rose less than this.',
        '1 Jan 2018 contribution shift (1,450 to 1,900 lei)'
      ];
    }
    return ['', ''];
  }

  function countrySentence(d, code, startDate, pricePhrase, wTenths, pTenths, rTenths, state, firstDate) {
    var name = d.names[code];
    if (state === 'none') {
      return capital(place(name)) + ' has no national minimum wage, so there is no wage series to set against prices.';
    }
    if (state === 'late') {
      var sinceFirst = longDate(firstDate);
      return capital(place(name)) + ' introduced its national minimum wage on ' + sinceFirst + ', so it has no figure on ' +
        longDate(startDate) + '. From ' + sinceFirst + ' onward, its minimum wage ' + movedVerb(wTenths) + ' ' +
        tenthsAbs(wTenths) + '% while ' + pricePhrase + ' ' + movedVerb(pTenths) + ' ' + tenthsAbs(pTenths) + '%: ' +
        outcomeClause(rTenths) + '.';
    }
    var cur = d.currency[code];
    var inCur = cur.iso !== 'EUR' ? ' in ' + cur.label.split(' ').pop() : '';
    var sentence = 'Since ' + longDate(startDate) + ', ' + possessive(name) + ' minimum wage ' + movedVerb(wTenths) + ' ' +
      tenthsAbs(wTenths) + '%' + inCur + ' while ' + pricePhrase + ' ' + movedVerb(pTenths) + ' ' +
      tenthsAbs(pTenths) + '%: ' + outcomeClause(rTenths) + '.';
    if (code === 'RO' && startDate < '2018-01-01') {
      sentence += ' That gross rise includes the 1 January 2018 jump from 1,450 to 1,900 lei, mostly from shifting social contributions from employer to employee.';
    }
    return sentence;
  }

  // View builders -------------------------------------------------------------------------------------

  function buildRanking(d, startKey, priceKey) {
    var sMeta = d.starts[startKey];
    var pMeta = d.prices[priceKey];
    var si = sMeta.index;
    var li = d.last;
    var startDate = periodDate(sMeta.period);
    var ratedRows = [], lateRows = [], noneRows = [];

    d.codes.forEach(function (code) {
      if (d.none[code]) {
        noneRows.push({ code: code, name: d.names[code], place: place(d.names[code]), currency: d.currency[code].iso, status: 'none' });
        return;
      }
      var w0 = d.raw.wages[code][si];
      var w1 = d.raw.wages[code][li];
      var p0 = d.raw.hicp[priceKey][code][si];
      var p1 = d.raw.hicp[priceKey][code][li];
      if (w0 == null) {
        var fp = d.raw.first_rated[code];
        lateRows.push({
          code: code, name: d.names[code], place: place(d.names[code]), currency: d.currency[code].iso,
          status: 'late', first_period: fp, first_date: periodDate(fp),
          wage_now: w1, wage_now_text: national(d, code, w1)
        });
        return;
      }
      var wt = pctTenths(w1, w0);
      var pt = pctTenths(p1, p0);
      var rt = realTenths(w1, w0, p1, p0);
      var notes = rowNote(code, startDate);
      var row = {
        code: code, name: d.names[code], place: place(d.names[code]), currency: d.currency[code].iso,
        status: 'rate',
        wage_then: w0, wage_then_text: national(d, code, w0),
        wage_now: w1, wage_now_text: national(d, code, w1),
        wage_change_tenths: wt, wage_change_text: signedPct(wt),
        price_then: p0, price_now: p1,
        price_change_tenths: pt, price_change_text: signedPct(pt),
        real_tenths: rt, real_text: signedPct(rt),
        direction: rt > 0 ? 'ahead' : rt < 0 ? 'behind' : 'even'
      };
      if (notes[0]) { row.note = notes[0]; row.table_note = notes[1]; }
      ratedRows.push(row);
    });

    ratedRows.sort(function (a, b) { return (b.real_tenths - a.real_tenths) || byName(d, a.code, b.code); });
    lateRows.sort(function (a, b) { return byName(d, a.code, b.code); });
    noneRows.sort(function (a, b) { return byName(d, a.code, b.code); });

    var scale = divergingScale(ratedRows.map(function (r) { return r.real_tenths; }));
    var lo = scale[0], hi = scale[1], step = scale[2], zeroPct = scale[3];
    var span = hi - lo;
    ratedRows.forEach(function (r) {
      var v = r.real_tenths / 10;
      r.bar_width = round2((Math.abs(v) / span) * 100);
      r.bar_left = round2(v >= 0 ? zeroPct : zeroPct - (Math.abs(v) / span) * 100);
    });
    var ticks = [];
    for (var t = lo; t <= hi; t += step) ticks.push([t, round2(((t - lo) / span) * 100)]);

    return {
      start: startKey,
      start_period: sMeta.period,
      start_month: sMeta.month,
      start_date: startDate,
      start_label: sMeta.label,
      price: priceKey,
      price_phrase: pMeta.phrase,
      count: ratedRows.length,
      ahead: ratedRows.filter(function (r) { return r.real_tenths > 0; }).length,
      behind: ratedRows.filter(function (r) { return r.real_tenths < 0; }).length,
      even: ratedRows.filter(function (r) { return r.real_tenths === 0; }).length,
      scale: scale,
      ticks: ticks,
      summary: rankingSummary(startDate, pMeta.phrase, ratedRows),
      rows: ratedRows,
      late: lateRows,
      none: noneRows,
      table_rows: ratedRows.concat(lateRows, noneRows)
    };
  }

  function buildCountry(d, code, startKey, priceKey) {
    var sMeta = d.starts[startKey];
    var pMeta = d.prices[priceKey];
    var startDate = periodDate(sMeta.period);
    if (d.none[code]) {
      return {
        code: code, name: d.names[code], place: place(d.names[code]), status: 'none',
        sentence: countrySentence(d, code, startDate, pMeta.phrase, 0, 0, 0, 'none')
      };
    }
    var si = sMeta.index;
    var li = d.last;
    var effI = si;
    var st = 'rate';
    var firstD = null;
    if (d.raw.wages[code][si] == null) {
      var fp = d.raw.first_rated[code];
      effI = d.keys.indexOf(fp);
      st = 'late';
      firstD = periodDate(fp);
    }
    var w0 = d.raw.wages[code][effI];
    var p0 = d.raw.hicp[priceKey][code][effI];
    var w1 = d.raw.wages[code][li];
    var p1 = d.raw.hicp[priceKey][code][li];
    var wt = pctTenths(w1, w0);
    var pt = pctTenths(p1, p0);
    var rt = realTenths(w1, w0, p1, p0);
    var pts = [], vals = [];
    for (var i = effI; i <= li; i++) {
      var wi = indexTenths(d.raw.wages[code][i], w0) / 10;
      var pi = indexTenths(d.raw.hicp[priceKey][code][i], p0) / 10;
      var ri = realTenths(d.raw.wages[code][i], w0, d.raw.hicp[priceKey][code][i], p0);
      vals.push(wi, pi);
      pts.push([d.keys[i], shortPeriod(d.keys[i]), wi, pi, national(d, code, d.raw.wages[code][i]),
        d.raw.hicp[priceKey][code][i].toFixed(2), signedPct(ri)]);
    }
    var sc = indexScale(vals);
    var lo = sc[0], hi = sc[1], step = sc[2], span = hi - lo, n = pts.length - 1;
    var yCoord = function (v) { return round1(((hi - v) / span) * 1000); };
    var xCoord = function (idx) { return n ? round1((idx / n) * 1000) : 0; };
    var wagePoly = pts.map(function (item, idx) { return xCoord(idx).toFixed(1) + ',' + yCoord(item[2]).toFixed(1); }).join(' ');
    var pricePoly = pts.map(function (item, idx) { return xCoord(idx).toFixed(1) + ',' + yCoord(item[3]).toFixed(1); }).join(' ');
    var yTicks = [];
    for (var t = lo; t <= hi; t += step) yTicks.push([t, yCoord(t), round2(((t - lo) / span) * 100)]);
    var xTicks = [];
    var every = pts.length <= 16 ? 1 : 2;
    pts.forEach(function (item, idx) {
      if (item[0].slice(-2) === 'S1') {
        var yr = +item[0].slice(0, 4);
        if (yr % every === 0) xTicks.push([String(yr), n ? round2((idx / n) * 100) : 0, yr % (every * 2) !== 0]);
      }
    });
    return {
      code: code, name: d.names[code], place: place(d.names[code]), status: st,
      start: startKey, start_date: startDate, base_period: d.keys[effI], base_date: periodDate(d.keys[effI]),
      price: priceKey, price_phrase: pMeta.phrase,
      sentence: countrySentence(d, code, startDate, pMeta.phrase, wt, pt, rt, st, firstD),
      wage_then_text: national(d, code, w0), wage_now_text: national(d, code, w1),
      wage_change_text: signedPct(wt), price_change_text: signedPct(pt),
      real_tenths: rt, real_text: signedPct(rt),
      direction: rt > 0 ? 'ahead' : rt < 0 ? 'behind' : 'even',
      scale: sc, y_ticks: yTicks, x_ticks: xTicks,
      wage_poly: wagePoly, price_poly: pricePoly,
      points: pts
    };
  }

  function tableOrder(d, view, sort, dir) {
    if (sort === 'name') {
      return view.table_rows.slice().sort(function (a, b) { return byName(d, a.code, b.code) * dir; });
    }
    var rated = view.rows.slice();
    var key = function (r) { return sort === 'wage' ? r.wage_change_tenths : sort === 'price' ? r.price_change_tenths : r.real_tenths; };
    rated.sort(function (a, b) { return (key(a) - key(b)) * dir || byName(d, a.code, b.code); });
    return rated.concat(view.late, view.none);
  }

  // URL fragment --------------------------------------------------------------------------------------

  function parseHash(hash, d) {
    var out = {}, found = false, ok = true;
    String(hash || '').replace(/^#/, '').split('&').forEach(function (part) {
      var at = part.indexOf('='), key = at < 0 ? part : part.slice(0, at), v = at < 0 ? '' : part.slice(at + 1);
      if (key === 'start') { found = true; if (!d.starts.hasOwnProperty(v)) ok = false; else out.start = v; }
      else if (key === 'prices') { found = true; if (!d.prices.hasOwnProperty(v)) ok = false; else out.price = v; }
      else if (key === 'country') { found = true; if (d.codes.indexOf(v) < 0) ok = false; else out.country = v; }
    });
    return found && ok ? out : null;
  }

  function hashFor(state, home) {
    var parts = [];
    if (state.start !== home.start) parts.push('start=' + state.start);
    if (state.price !== home.price) parts.push('prices=' + state.price);
    if (state.sel || state.country !== home.country) parts.push('country=' + state.country);
    return parts.length ? '#' + parts.join('&') : '';
  }

  var api = {
    prepare: prepare, pctTenths: pctTenths, realTenths: realTenths, indexTenths: indexTenths,
    tenthsAbs: tenthsAbs, signedPct: signedPct, amount: amount, national: national, place: place,
    possessive: possessive, join: join, periodDate: periodDate, shortPeriod: shortPeriod,
    longDate: longDate, monthName: monthName, divergingScale: divergingScale, indexScale: indexScale,
    rankingSummary: rankingSummary, rowNote: rowNote, countrySentence: countrySentence, buildRanking: buildRanking,
    buildCountry: buildCountry, tableOrder: tableOrder, parseHash: parseHash, hashFor: hashFor
  };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }
  root.MinimumWageVsInflation = api;

  // Browser UI ----------------------------------------------------------------------------------------

  var document = root.document;

  function el(tag, cls, parent, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function svg(tag, attrs, parent) {
    var e = document.createElementNS(SVG, tag);
    Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(e);
    return e;
  }
  function all(sel, from) { return [].slice.call((from || document).querySelectorAll(sel)); }
  function press(part, attr, val) {
    all('button[' + attr + ']', part).forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute(attr) === val)); });
  }
  function wireSwitches(part, ctx) {
    all('button[data-start]', part).forEach(function (b) {
      b.addEventListener('click', function () { ctx.set({ start: b.getAttribute('data-start') }); });
    });
    all('button[data-price]', part).forEach(function (b) {
      b.addEventListener('click', function () { ctx.set({ price: b.getAttribute('data-price') }); });
    });
    all('[data-controls]', part).forEach(function (c) { c.hidden = false; });
    all('[data-nojs]', part).forEach(function (n) { n.hidden = true; });
  }
  function swatch(cls) {
    var key = svg('svg', { 'class': 'oil-swatch', viewBox: '0 0 24 10', 'aria-hidden': 'true' });
    svg('line', { 'class': 'ecb-line ' + cls, x1: 1, x2: 23, y1: 5, y2: 5 }, key);
    return key;
  }

  // 1. Hero diverging bar chart -----------------------------------------------------------------------
  function rankingPart(fig, ctx) {
    var d = ctx.d, state = ctx.state;
    var chart = fig.querySelector('[data-chart]');
    var axis = fig.querySelector('[data-axis]');
    var bars = fig.querySelector('[data-bars]');
    var summaryEl = fig.querySelector('[data-summary]');
    var noteEl = fig.querySelector('[data-ranking-note]');
    var hintEl = fig.querySelector('[data-pick-hint]');
    if (!chart || !axis || !bars) return null;

    var tip = el('div', 'oil-tip pvp-tip', chart);
    tip.setAttribute('aria-hidden', 'true');
    tip.hidden = true;

    wireSwitches(fig, ctx);
    if (hintEl && ctx.parts.country) hintEl.hidden = false;

    function showTip(row, anchor) {
      tip.textContent = '';
      el('p', 'oil-tip-date', tip, row.name);
      el('p', 'oil-tip-value', tip, row.real_text + ' real change');
      el('p', 'oil-tip-sub', tip, 'Wage: ' + row.wage_then_text + ' to ' + row.wage_now_text + ' (' + row.wage_change_text + ')');
      el('p', 'oil-tip-sub', tip, capital(d.prices[state.price].phrase) + ': ' + row.price_change_text);
      tip.hidden = false;
      var cRect = chart.getBoundingClientRect();
      var aRect = anchor.getBoundingClientRect();
      var w = tip.offsetWidth, h = tip.offsetHeight;
      var left = Math.max(0, Math.min(chart.clientWidth - w, aRect.left - cRect.left + aRect.width * 0.5 - w * 0.5));
      var top = aRect.top - cRect.top - h - 8;
      if (top < 0) top = aRect.bottom - cRect.top + 8;
      tip.style.left = left + 'px';
      tip.style.top = top + 'px';
    }

    return function (view) {
      press(fig, 'data-start', state.start);
      press(fig, 'data-price', state.price);
      summaryEl.textContent = view.summary;
      chart.style.setProperty('--pvp-zero', view.scale[3] + '%');

      axis.textContent = '';
      view.ticks.forEach(function (t) {
        var val = t[0], pctPos = t[1];
        var label = val > 0 ? '+' + val + '%' : val < 0 ? MINUS + Math.abs(val) + '%' : '0%';
        var sp = el('span', 'pvp-tick' + (val === 0 ? ' is-zero' : ''), axis, label);
        sp.style.left = pctPos + '%';
      });

      bars.setAttribute('aria-label', 'Real change in gross monthly minimum wage against ' + view.price_phrase + ', ' + view.start_label + ' to ' + longDate(d.raw.date));
      bars.textContent = '';
      tip.hidden = true;
      var frag = document.createDocumentFragment();
      view.rows.forEach(function (row) {
        var li = el('li', 'pvp-row is-' + row.direction + (row.code === state.sel ? ' is-selected' : ''), frag);
        li.setAttribute('data-code', row.code);
        var btn = el('button', 'pvp-pick', li);
        btn.type = 'button';
        btn.setAttribute('data-code', row.code);
        btn.setAttribute('aria-pressed', String(row.code === state.sel));
        btn.setAttribute('aria-label', row.name + ': ' + row.real_text + ' real change (wage ' + row.wage_change_text + ', ' + view.price_phrase + ' ' + row.price_change_text + ')' + (row.note ? '. ' + row.note : ''));
        el('span', 'pvp-name', btn, row.name);
        var track = el('span', 'pvp-track', btn);
        track.setAttribute('aria-hidden', 'true');
        el('span', 'pvp-zero', track).style.left = view.scale[3] + '%';
        var bar = el('span', 'pvp-bar is-' + row.direction, track);
        bar.style.left = row.bar_left + '%';
        bar.style.width = row.bar_width + '%';
        el('span', 'pvp-val is-' + row.direction, btn, row.real_text);
        if (row.note) el('p', 'pvp-row-note', li, row.note);

        btn.addEventListener('click', function () {
          ctx.select(row.code);
          if (ctx.parts.country) ctx.parts.country.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
        btn.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') showTip(row, track); });
        btn.addEventListener('pointerleave', function () { tip.hidden = true; });
        btn.addEventListener('focus', function () { if (chart.clientWidth >= 520) showTip(row, track); });
        btn.addEventListener('blur', function () { tip.hidden = true; });
      });
      bars.appendChild(frag);

      if (noteEl) {
        var lateText = view.late.length ? ' ' + join(view.late.map(function (l) {
          return l.name + ' introduced its national minimum wage on ' + longDate(l.first_date);
        })) + '.' : '';
        var noneNames = d.raw.no_national.map(function (c) { return d.names[c]; }).join(', ');
        noteEl.textContent = 'Real change in each country’s gross monthly minimum wage in its own currency against Eurostat’s HICP index (' +
          view.price_phrase + '), from ' + view.start_label + ' to ' + longDate(d.raw.date) + '. Shows the ' + view.count +
          ' EU countries with a national minimum wage on both dates.' + lateText + ' ' + noneNames + ' have no national minimum wage.';
      }
    };
  }

  // 2. Country two-line chart -------------------------------------------------------------------------
  function countryPart(fig, ctx) {
    var d = ctx.d, state = ctx.state;
    var selectEl = fig.querySelector('[data-country-select]');
    var bodyWrap = fig.querySelector('[data-country-body]');
    var plot = fig.querySelector('[data-plot]');
    var panel = fig.querySelector('[data-panel]');
    var histBody = fig.querySelector('[data-history]');
    var noteEl = fig.querySelector('[data-country-note]');
    if (!selectEl || !bodyWrap || !plot || !panel) return null;

    var out = {};
    ['verdict', 'wage-change', 'wage-span', 'price-label', 'price-change', 'price-span', 'real-change', 'real-label',
      'base-short', 'price-key', 'desc', 'hist-price-head'].forEach(function (k) {
      out[k] = fig.querySelector('[data-out="' + k + '"]');
    });
    var say = function (k, text) { if (out[k]) out[k].textContent = text; };

    wireSwitches(fig, ctx);
    selectEl.addEventListener('change', function () { ctx.select(selectEl.value); });

    var tip = el('div', 'oil-tip ecb-tip', plot);
    tip.setAttribute('aria-hidden', 'true');
    tip.hidden = true;

    var curView = null, active = null, cross = null, dots = null;

    function spoken(i) {
      var pt = curView.points[i];
      return pt[1] + ': minimum wage index ' + pt[2].toFixed(1) + ' (' + pt[4] + '), ' + curView.price_phrase +
        ' index ' + pt[3].toFixed(1) + ', real change ' + pt[6] + '.';
    }

    function show(i) {
      if (!curView || !curView.points.length) return;
      active = i;
      var pts = curView.points, n = pts.length - 1, pt = pts[i];
      var left = n ? (i / n) * 100 : 0;
      var lo = curView.scale[0], hi = curView.scale[1], span = hi - lo;
      cross.style.left = left + '%';
      cross.hidden = false;
      var vals = [pt[2], pt[3]], topPct = 100;
      vals.forEach(function (v, k) {
        var y = ((hi - v) / span) * 100;
        dots[k].style.left = left + '%';
        dots[k].style.top = y + '%';
        dots[k].hidden = false;
        topPct = Math.min(topPct, y);
      });
      tip.textContent = '';
      el('p', 'oil-tip-date', tip, pt[1]);
      var rowW = el('p', 'ecb-tip-row', tip);
      rowW.appendChild(swatch('is-strong'));
      el('strong', 'ecb-tip-value', rowW, pt[2].toFixed(1));
      rowW.appendChild(document.createTextNode('Minimum wage (' + pt[4] + ')'));
      var rowP = el('p', 'ecb-tip-row', tip);
      rowP.appendChild(swatch('is-soft pvp-price-line'));
      el('strong', 'ecb-tip-value', rowP, pt[3].toFixed(1));
      rowP.appendChild(document.createTextNode(capital(curView.price_phrase)));
      el('p', 'oil-tip-event', tip, 'Real change since ' + shortPeriod(curView.base_period) + ': ' + pt[6]);
      tip.hidden = false;

      var narrow = plot.clientWidth < 520;
      tip.classList.toggle('is-below', narrow);
      if (narrow) {
        tip.style.left = '0px';
        tip.style.top = (plot.offsetHeight + 4) + 'px';
      } else {
        var px = panel.offsetLeft + panel.offsetWidth * left / 100, w = tip.offsetWidth, room = 14;
        tip.style.left = Math.max(0, px + room + w > plot.clientWidth ? px - room - w : px + room) + 'px';
        var lineTop = panel.offsetTop + panel.offsetHeight * topPct / 100;
        tip.style.top = (lineTop < panel.offsetTop + tip.offsetHeight + 16 ? panel.offsetTop + panel.offsetHeight - tip.offsetHeight - 8 : panel.offsetTop + 4) + 'px';
      }
      plot.setAttribute('aria-valuenow', String(i));
      plot.setAttribute('aria-valuetext', spoken(i));
    }

    function hide() {
      active = null;
      tip.hidden = true;
      if (cross) cross.hidden = true;
      if (dots) dots.forEach(function (dot) { dot.hidden = true; });
    }

    function onKey(e) {
      if (!curView || !curView.points.length) return;
      var last = curView.points.length - 1, i = active == null ? last : active;
      var keys = { ArrowRight: i + 1, ArrowUp: i + 1, ArrowLeft: i - 1, ArrowDown: i - 1, Home: 0, End: last };
      if (e.key === 'Escape') { hide(); return; }
      if (!(e.key in keys)) return;
      e.preventDefault();
      show(Math.max(0, Math.min(last, keys[e.key])));
    }

    function onPointer(e) {
      if (!curView || !curView.points.length) return;
      if (e.type === 'pointermove' && e.pointerType !== 'mouse' && e.buttons === 0) return;
      var rect = panel.getBoundingClientRect(), last = curView.points.length - 1;
      show(Math.max(0, Math.min(last, Math.round(((e.clientX - rect.left) / rect.width) * last))));
    }

    panel.removeAttribute('role');
    panel.removeAttribute('aria-label');
    plot.classList.add('is-live');
    plot.setAttribute('tabindex', '0');
    plot.setAttribute('role', 'slider');
    plot.setAttribute('aria-valuemin', '0');
    if (out.desc) plot.setAttribute('aria-describedby', out.desc.id);
    plot.addEventListener('keydown', onKey);
    plot.addEventListener('focus', function () { if (curView && curView.points.length && active == null) show(curView.points.length - 1); });
    plot.addEventListener('blur', hide);
    plot.addEventListener('pointerdown', onPointer);
    plot.addEventListener('pointermove', onPointer);
    plot.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse' && document.activeElement !== plot) hide(); });
    plot.addEventListener('pointercancel', hide);
    document.addEventListener('pointerdown', function (e) { if (!plot.contains(e.target) && document.activeElement !== plot) hide(); });

    return function () {
      press(fig, 'data-start', state.start);
      press(fig, 'data-price', state.price);
      selectEl.value = state.country;
      var c = buildCountry(d, state.country, state.start, state.price);
      say('verdict', c.sentence);
      if (c.status === 'none') {
        curView = null;
        hide();
        bodyWrap.hidden = true;
        return;
      }
      bodyWrap.hidden = false;
      curView = c;
      var baseShort = shortPeriod(c.base_period);
      var baseMonth = monthName(c.base_date.slice(0, 7));
      var endMonth = monthName(d.raw.month);
      say('wage-change', c.wage_change_text);
      say('wage-span', c.wage_then_text + ' to ' + c.wage_now_text);
      say('price-label', capital(c.price_phrase));
      say('price-change', c.price_change_text);
      say('price-span', baseMonth + ' to ' + endMonth);
      if (out['real-change']) {
        out['real-change'].textContent = c.real_text;
        out['real-change'].className = 'pvp-val is-' + c.direction;
      }
      say('real-label', c.direction === 'ahead' ? 'Pay pulled ahead' : c.direction === 'behind' ? 'Prices pulled ahead' : 'Pay matched prices');
      say('base-short', baseShort);
      say('price-key', capital(c.price_phrase) + ' (' + baseShort + ' = 100)');
      say('hist-price-head', capital(c.price_phrase) + ' (start = 100)');
      say('desc', 'Line chart of ' + possessive(c.name) + ' gross monthly minimum wage and ' + c.price_phrase +
        ', both set to 100 in ' + baseMonth + ', every half-year to ' + endMonth + '. ' + c.sentence + ' Every half-year is in the table below.');
      if (noteEl) {
        noteEl.textContent = 'Both lines start at 100 in ' + baseMonth + '. Each point matches Eurostat’s minimum wage on 1 January or 1 July (in national currency) with the HICP index for January or July. Nothing is interpolated between half-years.';
      }

      panel.textContent = '';
      var chartSvg = svg('svg', { viewBox: '0 0 1000 1000', preserveAspectRatio: 'none', 'aria-hidden': 'true', focusable: 'false' }, panel);
      c.y_ticks.forEach(function (t) {
        svg('line', { 'class': t[0] === 100 ? 'oil-axis' : 'oil-grid', x1: 0, x2: 1000, y1: t[1], y2: t[1] }, chartSvg);
        el('span', 'oil-static-y' + (t[0] === 100 ? ' is-base' : ''), panel, String(t[0])).style.bottom = t[2] + '%';
      });
      svg('polyline', { 'class': 'ecb-line is-soft pvp-price-line', points: c.price_poly }, chartSvg);
      svg('polyline', { 'class': 'ecb-line is-strong', points: c.wage_poly }, chartSvg);
      c.x_ticks.forEach(function (x) {
        el('span', 'oil-static-x' + (x[2] ? ' is-minor' : ''), panel, x[0]).style.left = x[1] + '%';
      });
      cross = el('span', 'ecb-cross', panel);
      dots = [el('span', 'ecb-dot is-strong', panel), el('span', 'ecb-dot is-soft', panel)];
      hide();

      var lastIdx = c.points.length - 1;
      plot.setAttribute('aria-label', c.name + ' minimum wage and ' + c.price_phrase + ' since ' + baseMonth + '. Use the arrow keys to read each half-year.');
      plot.setAttribute('aria-valuemax', String(lastIdx));
      plot.setAttribute('aria-valuenow', String(lastIdx));
      plot.setAttribute('aria-valuetext', spoken(lastIdx));

      var histKey = c.code + '|' + c.start + '|' + c.price;
      if (histBody && histBody.getAttribute('data-for') !== histKey) {
        var frag = document.createDocumentFragment();
        for (var j = c.points.length - 1; j >= 0; j--) {
          var pt = c.points[j];
          var tr = el('tr', '', frag);
          el('th', '', tr, pt[1]).setAttribute('scope', 'row');
          el('td', 'num', tr, pt[4]);
          el('td', 'num', tr, pt[2].toFixed(1));
          el('td', 'num', tr, pt[3].toFixed(1));
          el('td', 'num', tr, pt[6]);
        }
        histBody.textContent = '';
        histBody.appendChild(frag);
        histBody.setAttribute('data-for', histKey);
      }
    };
  }

  // 3. Full 27-country table --------------------------------------------------------------------------
  function tablePart(fig, ctx) {
    var d = ctx.d, state = ctx.state;
    var tbody = fig.querySelector('[data-table-rows]');
    var headThen = fig.querySelector('[data-head="then"]');
    var headPrice = fig.querySelector('[data-head="price"]');
    var noteEl = fig.querySelector('[data-table-note]');
    if (!tbody) return null;

    all('th[data-sort]', fig).forEach(function (th) {
      var btn = el('button', 'fuel-sort', null, th.textContent);
      btn.type = 'button';
      th.textContent = '';
      th.appendChild(btn);
      btn.addEventListener('click', function () {
        var key = th.getAttribute('data-sort');
        ctx.set(state.sort === key ? { dir: -state.dir } : { sort: key, dir: key === 'name' ? 1 : -1 });
      });
    });
    wireSwitches(fig, ctx);

    return function (view) {
      press(fig, 'data-start', state.start);
      press(fig, 'data-price', state.price);
      if (headThen) headThen.textContent = 'Wage, Jan ' + view.start;
      if (headPrice) {
        var btn = headPrice.querySelector('button');
        (btn || headPrice).textContent = capital(view.price_phrase);
      }

      var ordered = tableOrder(d, view, state.sort, state.dir);
      var frag = document.createDocumentFragment();
      ordered.forEach(function (row) {
        var tr = el('tr', (row.status !== 'rate' ? 'is-' + row.status : '') + (row.code === state.sel ? ' is-selected' : ''), frag);
        tr.id = 'pay-vs-prices-table-' + row.code;
        tr.setAttribute('data-code', row.code);
        var th = el('th', '', tr);
        th.setAttribute('scope', 'row');
        if (ctx.parts.country) {
          var b = el('button', 'link-button fuel-row-pick', th, row.name);
          b.type = 'button';
          b.addEventListener('click', function () {
            ctx.select(row.code);
            ctx.parts.country.scrollIntoView({ behavior: 'smooth', block: 'start' });
          });
        } else {
          th.textContent = row.name;
        }
        if (row.table_note) el('small', 'pvp-table-note', th, row.table_note);
        if (row.status === 'rate') {
          el('td', 'num', tr, row.wage_then_text);
          var tdNow = el('td', 'num', tr, row.wage_now_text);
          el('small', 'pvp-sub', tdNow, row.wage_change_text);
          el('td', 'num', tr, row.price_change_text);
          el('td', 'num pvp-real-cell is-' + row.direction, tr, row.real_text);
        } else if (row.status === 'late') {
          el('td', 'num', tr, '–');
          el('td', 'num', tr, row.wage_now_text);
          var tdLate = el('td', 'mw-none-cell', tr, 'Introduced ' + longDate(row.first_date));
          tdLate.colSpan = 2;
        } else {
          var tdNone = el('td', 'mw-none-cell', tr, 'No national minimum wage');
          tdNone.colSpan = 4;
        }
      });
      tbody.textContent = '';
      tbody.appendChild(frag);

      all('th[data-sort]', fig).forEach(function (th) {
        if (th.getAttribute('data-sort') === state.sort) th.setAttribute('aria-sort', state.dir > 0 ? 'ascending' : 'descending');
        else th.removeAttribute('aria-sort');
      });
      if (noteEl) {
        var orderText = state.sort === 'name' ? ', by name'
          : state.sort === 'wage' ? (state.dir < 0 ? ', biggest nominal wage rise first' : ', smallest nominal wage rise first')
          : state.sort === 'price' ? (state.dir < 0 ? ', biggest price rise first' : ', smallest price rise first')
          : (state.dir < 0 ? ', biggest real gain first' : ', smallest real change first');
        noteEl.textContent = 'From ' + view.start_label + ' to ' + longDate(d.raw.date) + orderText +
          '. Wages are gross monthly amounts in national currency (euro-fixed for countries in the euro, including Croatia and Bulgaria); the percentage under the latest wage is the nominal rise. Real change is (1 + wage change) ÷ (1 + price change) − 1. Countries without a national minimum wage set pay floors in collective agreements, sector by sector.';
      }
    };
  }

  // Controller ----------------------------------------------------------------------------------------

  function controller(d, parts) {
    var home = { start: d.raw.default_start, price: d.raw.default_price, country: d.raw.default_country };
    var state = { start: home.start, price: home.price, country: home.country, sel: null, sort: 'real', dir: -1 };
    var draws = [];

    function render(write) {
      var view = buildRanking(d, state.start, state.price);
      draws.forEach(function (draw) { draw(view); });
      if (!write || !root.history || !root.history.replaceState) return;
      try {
        root.history.replaceState(null, '', hashFor(state, home) || root.location.pathname + root.location.search);
      } catch (e) { /* sandboxed frame */ }
    }

    var ctx = {
      d: d, state: state, parts: parts,
      set: function (changes) {
        Object.keys(changes).forEach(function (k) { state[k] = changes[k]; });
        render(true);
      },
      select: function (code) {
        state.sel = code || null;
        if (code) state.country = code;
        render(true);
      }
    };
    if (parts.ranking) draws.push(rankingPart(parts.ranking, ctx));
    if (parts.country) draws.push(countryPart(parts.country, ctx));
    if (parts.table) draws.push(tablePart(parts.table, ctx));
    draws = draws.filter(Boolean);

    return {
      render: render,
      choose: function (choice) {
        if (choice.start) state.start = choice.start;
        if (choice.price) state.price = choice.price;
        if (choice.country) { state.country = choice.country; state.sel = choice.country; }
        render(false);
      }
    };
  }

  function start() {
    var ranking = document.querySelector('[data-pvp-ranking]');
    var country = document.querySelector('[data-pvp-country]');
    var table = document.querySelector('[data-pvp-table]');
    var first = ranking || country || table;
    if (!first || !root.fetch) return;
    fetch(first.getAttribute('data-src'), { credentials: 'same-origin' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(prepare).then(function (d) {
      return d.last >= 0 && d.raw.period === first.getAttribute('data-period') ? d : null;
    }, function () { return null; }).then(function (d) {
      if (!d) return;
      var main = controller(d, { ranking: ranking, country: country, table: table });
      var asked = parseHash(root.location.hash, d);
      if (asked) main.choose(asked); else main.render(false);
      root.addEventListener('hashchange', function () {
        var choice = parseHash(root.location.hash, d);
        if (choice) main.choose(choice);
      });
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})(typeof window !== 'undefined' ? window : globalThis);
