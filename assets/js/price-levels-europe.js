/* The price levels page (_includes/price-levels-map.html, price-levels-compare.html and price-levels-table.html).
   Jekyll draws the map for everything households buy, the card for Europe, Romania against Germany and the table, and
   they read the same without this script. With it: the choice of what to compare (map, legend, card, summary and table
   change together), a readout on hover and focus, a card for the country you pick, any two countries compared, and a
   table that sorts.
   It reads assets/data/price-levels-europe.json from this site: no outside requests, cookies or storage. The address
   takes the choice as a fragment (#country=RO&with=DE&prices=food), so a view can be shared.
   Every figure is Eurostat's as published. The script ranks them and sets one against another; it never makes an
   average or an index of its own. The sums and sentences are exported for tests/price-levels-europe.cjs. */
(function (root) {
  'use strict';

  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

  // The data ------------------------------------------------------------------------------------------

  function prepare(raw) {
    var d = { raw: raw, names: {}, eu: {}, euro: {}, currency: {}, codes: [], keys: [], label: {}, phrase: {} };
    raw.countries.forEach(function (c) {
      d.names[c[0]] = c[1]; d.eu[c[0]] = c[2]; d.euro[c[0]] = c[3]; d.currency[c[0]] = c[4];
      d.codes.push(c[0]);
    });
    raw.measures.forEach(function (m) { d.keys.push(m[0]); d.label[m[0]] = m[1]; d.phrase[m[0]] = m[2]; });
    d.year = raw.year;
    return d;
  }

  function value(d, key, code) {
    var v = d.raw.values[key] && d.raw.values[key][code];
    return typeof v === 'number' ? v : null;
  }
  function flag(d, key, code) { return (d.raw.flags[key] && d.raw.flags[key][code]) || ''; }
  function has(d, key, code) { return value(d, key, code) != null; }
  function withFigure(d, key, euOnly) { return d.codes.filter(function (c) { return has(d, key, c) && (!euOnly || d.eu[c]); }); }
  function missing(d, key) { return d.codes.filter(function (c) { return !has(d, key, c); }); }
  function byName(d, a, b) { return d.names[a] < d.names[b] ? -1 : d.names[a] > d.names[b] ? 1 : 0; }

  // Competition ranks, from the cheapest and from the dearest: equal figures share a rank and the next one skips
  function ranks(d, key, euOnly) {
    var codes = withFigure(d, key, euOnly), out = {};
    codes.forEach(function (code) {
      var v = value(d, key, code), below = 0, above = 0, equal = 0;
      codes.forEach(function (other) { var w = value(d, key, other); if (w < v) below++; else if (w > v) above++; else equal++; });
      out[code] = { low: below + 1, high: above + 1, tied: equal > 1 };
    });
    return out;
  }
  function tiedWith(d, key, code, euOnly) {
    var v = value(d, key, code);
    return withFigure(d, key, euOnly).filter(function (o) { return o !== code && value(d, key, o) === v; }).sort(function (a, b) { return byName(d, a, b); });
  }
  // One year of the whole's history, or null
  function past(d, code, year) {
    var i = d.raw.years.indexOf(year), row = d.raw.history[code];
    return i < 0 || !row || typeof row[i] !== 'number' ? null : row[i];
  }

  // The map's shades: the same rule as scripts/update-price-levels-data.py (band_class) -------------------

  function bandClass(v, breaks) {
    var n = 0;
    breaks.forEach(function (b) { if (v >= b) n++; });
    return n;
  }

  // Numbers and words -----------------------------------------------------------------------------------

  function index(v) { return v == null ? '–' : v.toFixed(1); }
  function tenthsOf(v) { return Math.round(v * 10); }
  function tenths(t) { t = Math.abs(t); return Math.floor(t / 10) + '.' + (t % 10); }
  // How far a is above b, in tenths of a percent, rounded half away from zero in whole numbers: pct_tenths in the script
  function pctTenths(a, b) {
    a = tenthsOf(a); b = tenthsOf(b);
    var n = 1000 * (a - b), q = Math.floor((2 * Math.abs(n) + b) / (2 * b));
    return n >= 0 ? q : -q;
  }
  // a as a multiple of b, in tenths: ratio_tenths in the script
  function ratioTenths(a, b) { a = tenthsOf(a); b = tenthsOf(b); return Math.floor((20 * a + b) / (2 * b)); }
  // What costs €100 at b costs this many whole euros at a: euros_for in the script
  function eurosFor(a, b) { a = tenthsOf(a); b = tenthsOf(b); return Math.floor((200 * a + b) / (2 * b)); }
  function againstEu(v) { var t = tenthsOf(v) - 1000; return t === 0 ? 'the same as' : tenths(t) + '% ' + (t > 0 ? 'above' : 'below'); }
  function difference(a, b) {
    if (a == null || b == null) return '';
    var t = pctTenths(a, b);
    return t === 0 ? 'the same' : tenths(t) + '% ' + (t > 0 ? 'higher' : 'lower');
  }

  function ordinal(n) {
    var tens = n % 100, unit = n % 10;
    return n + (tens >= 10 && tens <= 20 ? 'th' : unit === 1 ? 'st' : unit === 2 ? 'nd' : unit === 3 ? 'rd' : 'th');
  }
  // Cheapest of 37, 5th cheapest of 37, Most expensive of 37, 2nd most expensive of 37: rank_words in the script
  function rankWords(r, of) {
    var mark = r.tied ? '=' : '', words;
    if (r.low <= r.high) words = r.low === 1 && !r.tied ? 'Cheapest' : ordinal(r.low) + mark + ' cheapest';
    else words = r.high === 1 && !r.tied ? 'Most expensive' : ordinal(r.high) + mark + ' most expensive';
    return words + ' of ' + of;
  }
  function place(name) { return name === 'Netherlands' || name === 'United Kingdom' ? 'the ' + name : name; }
  function possessive(name) { var p = place(name); return p + (/s$/.test(p) ? '’' : '’s'); }
  function capital(text) { return text.charAt(0).toUpperCase() + text.slice(1); }
  function join(names) { return names.length === 1 ? names[0] : names.slice(0, -1).join(', ') + ' and ' + names[names.length - 1]; }
  function longDate(iso) { return +iso.slice(8, 10) + ' ' + MONTHS[+iso.slice(5, 7) - 1] + ' ' + iso.slice(0, 4); }

  // The sentences -----------------------------------------------------------------------------------------

  // The lowest and highest, in Europe and in the EU: extremes in the script
  function extremes(d, key) {
    var pick = function (codes, fn) {
      var v = fn.apply(null, codes.map(function (c) { return value(d, key, c); }));
      var hit = codes.filter(function (c) { return value(d, key, c) === v; }).sort(function (a, b) { return byName(d, a, b); });
      return { codes: hit, names: join(hit.map(function (c) { return place(d.names[c]); })), value: v, text: index(v) };
    };
    var every = withFigure(d, key), members = withFigure(d, key, true);
    return { low: pick(every, Math.min), high: pick(every, Math.max), eu_low: pick(members, Math.min), eu_high: pick(members, Math.max) };
  }
  function same(a, b) { return a.join(' ') === b.join(' '); }

  // The sentence above the map: the same as the script's summary
  function summary(d, key) {
    var e = extremes(d, key);
    var out = 'For ' + d.phrase[key] + ', prices are lowest in ' + e.low.names + ', at ' + e.low.text + ', and highest in ' + e.high.names +
      ', at ' + e.high.text + ': ' + tenths(ratioTenths(e.high.value, e.low.value)) + ' times as high.';
    var lowDiffers = !same(e.eu_low.codes, e.low.codes), highDiffers = !same(e.eu_high.codes, e.high.codes);
    if (lowDiffers && highDiffers) out += ' In the EU, they are lowest in ' + e.eu_low.names + ', at ' + e.eu_low.text + ', and highest in ' + e.eu_high.names + ', at ' + e.eu_high.text + '.';
    else if (lowDiffers) out += ' In the EU, they are lowest in ' + e.eu_low.names + ', at ' + e.eu_low.text + '.';
    else if (highDiffers) out += ' In the EU, they are highest in ' + e.eu_high.names + ', at ' + e.eu_high.text + '.';
    return out;
  }

  // The sentence above the comparison: the same as the script's verdict
  function verdict(d, key, a, b) {
    var va = value(d, key, a), vb = value(d, key, b), na = place(d.names[a]), nb = place(d.names[b]);
    if (va == null || vb == null) {
      var gone = [];
      if (va == null) gone.push(na);
      if (vb == null) gone.push(nb);
      return 'Eurostat publishes no figure for ' + join(gone) + ' for ' + d.phrase[key] + '.';
    }
    var t = pctTenths(va, vb);
    if (t === 0) return 'Prices for ' + d.phrase[key] + ' are the same in ' + na + ' as in ' + nb + '.';
    return 'Prices for ' + d.phrase[key] + ' are ' + tenths(t) + '% ' + (t > 0 ? 'higher' : 'lower') + ' in ' + na + ' than in ' + nb +
      ': what costs €100 in ' + nb + ' costs about €' + eurosFor(va, vb) + ' in ' + na + '.';
  }

  // The note under the table, and under the card for Europe, when some countries have no figure
  function gapNote(d, key) {
    var gone = missing(d, key).map(function (c) { return place(d.names[c]); });
    return gone.length ? 'Eurostat publishes no figure for ' + join(gone) + ' for ' + d.phrase[key] + '.' : '';
  }

  // The card beside the map: a name, one big figure, what it is, rows of [label, figure, note], and a note under them
  function card(d, code, key) {
    var n = withFigure(d, key).length, nEu = withFigure(d, key, true).length, unit = 'for ' + d.phrase[key] + ' in ' + d.year + ', where the EU average is 100';
    if (!code) {
      var e = extremes(d, key), gap = gapNote(d, key), members = d.codes.filter(function (c) { return d.eu[c]; }).length;
      return {
        name: 'Europe', value: e.low.text + ' to ' + e.high.text, unit: unit, empty: false,
        rows: [['Cheapest', e.low.text, e.low.names], ['Most expensive', e.high.text, e.high.names],
          ['Cheapest in the EU', e.eu_low.text, e.eu_low.names], ['Most expensive in the EU', e.eu_high.text, e.eu_high.names]].map(function (r) { r[2] = capital(r[2]); return r; }),
        note: d.codes.length + ' countries: the ' + members + ' in the EU and ' + (d.codes.length - members) + ' more that Eurostat compares. The EU average is 100 by definition.' + (gap ? ' ' + gap : '')
      };
    }
    var name = d.names[code], v = value(d, key, code);
    if (v == null) {
      return { name: name, value: 'No figure', unit: '', empty: true, rows: [],
        note: 'Eurostat publishes no figure for ' + place(name) + ' for ' + d.phrase[key] + '.' + (key !== 'all' && has(d, 'all', code) ? ' For everything households buy, its price level is ' + index(value(d, 'all', code)) + '.' : '') };
    }
    var shared = function (euOnly) {
      var t = tiedWith(d, key, code, euOnly).map(function (c) { return place(d.names[c]); });
      return t.length ? 'shared with ' + join(t) : '';
    };
    var rows = [['Against the EU average', againstEu(v), ''], ['Rank in Europe', rankWords(ranks(d, key)[code], n), shared(false)]];
    if (d.eu[code]) rows.push(['Rank in the EU', rankWords(ranks(d, key, true)[code], nEu), shared(true)]);
    if (key !== 'all') {
      rows.push(['Everything households buy', index(value(d, 'all', code)), againstEu(value(d, 'all', code)) + ' the EU average']);
    } else {
      var then = past(d, code, d.year - d.raw.twenty);
      if (then != null) rows.push(['In ' + (d.year - d.raw.twenty), index(then), againstEu(then) + ' the EU average then']);
    }
    var parts = d.raw.parts.filter(function (k) { return has(d, k, code); });
    if (parts.length) {
      var lo = parts[0], hi = parts[0];
      parts.forEach(function (k) { if (value(d, k, code) < value(d, lo, code)) lo = k; if (value(d, k, code) > value(d, hi, code)) hi = k; });
      rows.push(['Cheapest for', d.label[lo], index(value(d, lo, code))]);
      rows.push(['Dearest for', d.label[hi], index(value(d, hi, code))]);
    }
    var cur = d.currency[code];
    return {
      name: name, value: index(v) + (flag(d, key, code) ? ' (' + flag(d, key, code) + ')' : ''), unit: unit, empty: false, rows: rows,
      note: d.euro[code] ? '' : 'Prices are turned into euros at the year’s exchange rate, so a weaker ' + cur + ' makes ' + place(name) + ' look cheaper in euros.'
    };
  }

  // The comparison's table: rows of [label, A, B, A against B, key]
  function compareRows(d, a, b) {
    return d.keys.map(function (key) {
      var va = value(d, key, a), vb = value(d, key, b);
      return [d.label[key], va == null ? 'No figure' : index(va), vb == null ? 'No figure' : index(vb), difference(va, vb), key];
    });
  }

  // Every year from the first that either country has a figure for, newest first: [year, A, B]
  function historyRows(d, a, b) {
    var years = d.raw.years, out = [], first = null;
    for (var i = 0; i < years.length; i++) if (first == null && (past(d, a, years[i]) != null || past(d, b, years[i]) != null)) first = i;
    if (first == null) return out;
    for (var j = years.length - 1; j >= first; j--) out.push([String(years[j]), index(past(d, a, years[j])), index(past(d, b, years[j]))]);
    return out;
  }

  // One row of the table for a measure: what each cell says
  function tableCells(d, key, code) {
    var v = value(d, key, code);
    if (v == null) return { value: 'No figure', flag: '', vs: '–', rank: '–', euRank: '–' };
    var r = ranks(d, key)[code], re = d.eu[code] ? ranks(d, key, true)[code] : null;
    return { value: index(v), flag: flag(d, key, code), vs: againstEu(v), rank: r.low + (r.tied ? '=' : ''), euRank: re ? re.low + (re.tied ? '=' : '') : '–' };
  }

  // The order of the table's rows: countries with a figure sorted by the column, ties by name, then the rest by name
  function tableOrder(d, key, sort, dir) {
    if (sort === 'name') return d.codes.slice().sort(function (a, b) { return byName(d, a, b) * dir; });
    var rest = missing(d, key).sort(function (a, b) { return byName(d, a, b); });
    return withFigure(d, key).sort(function (a, b) { return (value(d, key, a) - value(d, key, b)) * dir || byName(d, a, b); }).concat(rest);
  }

  // The address -------------------------------------------------------------------------------------------

  // A fragment such as #country=RO&with=DE&prices=food, as the choices it names. Every value is checked against the
  // data, and one bad value refuses the whole fragment. Null when it names none of them.
  function parseHash(hash, d) {
    var out = {}, found = false, ok = true;
    String(hash || '').replace(/^#/, '').split('&').forEach(function (part) {
      var at = part.indexOf('='), key = at < 0 ? part : part.slice(0, at), v = at < 0 ? '' : part.slice(at + 1);
      if (key === 'country') { found = true; if (d.codes.indexOf(v) < 0) ok = false; else out.country = v; }
      else if (key === 'with') { found = true; if (d.codes.indexOf(v) < 0) ok = false; else out.other = v; }
      else if (key === 'prices') { found = true; if (d.keys.indexOf(v) < 0) ok = false; else out.key = v; }
    });
    if (out.country && out.other === out.country) ok = false;   // a country against itself says nothing
    return found && ok ? out : null;
  }
  // The fragment that names a view: only what differs from the view the page opens on (home)
  function hashFor(state, home) {
    var parts = [];
    if (state.sel || state.a !== home.a) parts.push('country=' + state.a);
    if (state.b !== home.b) parts.push('with=' + state.b);
    if (state.key !== 'all') parts.push('prices=' + state.key);
    return parts.length ? '#' + parts.join('&') : '';
  }

  var api = { prepare: prepare, value: value, flag: flag, has: has, withFigure: withFigure, missing: missing, ranks: ranks, tiedWith: tiedWith,
    past: past, bandClass: bandClass, index: index, pctTenths: pctTenths, ratioTenths: ratioTenths, eurosFor: eurosFor, tenths: tenths,
    againstEu: againstEu, difference: difference, ordinal: ordinal, rankWords: rankWords, place: place, possessive: possessive, join: join,
    longDate: longDate, extremes: extremes, summary: summary, verdict: verdict, gapNote: gapNote, card: card, compareRows: compareRows,
    historyRows: historyRows, tableCells: tableCells, tableOrder: tableOrder, parseHash: parseHash, hashFor: hashFor };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }
  root.PriceLevelsEurope = api;

  // The page ----------------------------------------------------------------------------------------------

  var document = root.document;

  function el(tag, cls, parent, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function all(sel, from) { return [].slice.call((from || document).querySelectorAll(sel)); }
  function reveal(part) { all('[data-controls]', part).forEach(function (c) { c.hidden = false; }); }
  function measureSelect(part, ctx) {
    var sel = part.querySelector('select[data-measure]');
    if (sel) sel.addEventListener('change', function () { ctx.measure(sel.value); });
    return sel;
  }

  // The map and its card ------------------------------------------------------------------------------
  function mapPart(fig, ctx) {
    var d = ctx.d, state = ctx.state, breaks = d.raw.breaks;
    var map = fig.querySelector('[data-map]'), cardBox = fig.querySelector('[data-card]'), drawing = fig.querySelector('.fuel-svg');
    var links = all('a[data-code]', fig), ring = fig.querySelector('[data-ring]'), legend = fig.querySelector('[data-legend]');
    var pick = cardBox.querySelector('[data-country]'), box = drawing.viewBox.baseVal, sel = measureSelect(fig, ctx);
    var labels = all('li', legend).map(function (li) { return li.textContent; });
    var tip = el('div', 'oil-tip fuel-tip', map);
    tip.setAttribute('aria-hidden', 'true');
    tip.hidden = true;

    function reading(code) {
      var key = state.key, v = value(d, key, code);
      if (v == null) return { value: 'No figure', sub: '' };
      return { value: index(v) + ', ' + againstEu(v) + ' the EU average', sub: rankWords(ranks(d, key)[code], withFigure(d, key).length) };
    }
    function showTip(a, x, y) {
      var code = a.getAttribute('data-code'), r = reading(code);
      tip.textContent = '';
      el('p', 'oil-tip-date', tip, d.names[code]);
      el('p', 'oil-tip-value', tip, r.value);
      if (r.sub) el('p', 'oil-tip-sub', tip, r.sub);
      tip.hidden = false;
      var w = tip.offsetWidth, h = tip.offsetHeight, room = 14;
      tip.style.left = Math.max(0, Math.min(map.clientWidth - w, x + room + w > map.clientWidth ? x - room - w : x + room)) + 'px';
      tip.style.top = Math.max(0, y - h - room < 0 ? y + room : y - h - room) + 'px';
    }
    links.forEach(function (a) {
      var title = a.querySelector('title');
      if (title) a.removeChild(title);   // the readout replaces the browser's own tooltip
      a.setAttribute('role', 'button');
      a.addEventListener('click', function (e) {
        e.preventDefault();
        ctx.select(a.getAttribute('data-code'));
        if (cardBox.getBoundingClientRect().top > root.innerHeight - 80) cardBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      });
      a.addEventListener('pointermove', function (e) {
        if (e.pointerType !== 'mouse') return;
        var outer = map.getBoundingClientRect();
        showTip(a, e.clientX - outer.left, e.clientY - outer.top);
      });
      a.addEventListener('pointerleave', function () { tip.hidden = true; });
      a.addEventListener('focus', function () {
        var inner = drawing.getBoundingClientRect(), outer = map.getBoundingClientRect();
        showTip(a, inner.left - outer.left + (+a.getAttribute('data-x')) / box.width * inner.width, inner.top - outer.top + (+a.getAttribute('data-y')) / box.height * inner.height);
      });
      a.addEventListener('blur', function () { tip.hidden = true; });
    });
    cardBox.querySelector('[data-pick]').hidden = false;
    pick.addEventListener('change', function () { ctx.select(pick.value); });
    reveal(fig);

    function drawMap() {
      var key = state.key;
      links.forEach(function (a) {
        var code = a.getAttribute('data-code'), v = value(d, key, code);
        var cls = v == null ? 'fuel-none' : 'fuel-d' + bandClass(v, breaks);
        all('.fuel-shape, .fuel-dot', a).forEach(function (p) { p.setAttribute('class', (p.classList.contains('fuel-dot') ? 'fuel-dot ' : 'fuel-shape ') + cls); });
        var r = reading(code);
        a.setAttribute('aria-label', d.names[code] + ': ' + r.value + (r.sub ? ', ' + r.sub : ''));
        a.setAttribute('aria-pressed', String(code === state.sel));
        a.classList.toggle('is-selected', code === state.sel);
        if (code === state.sel) ring.setAttribute('d', a.querySelector('.fuel-shape').getAttribute('d'));
      });
      if (!state.sel) ring.setAttribute('d', '');
      drawing.setAttribute('aria-label', 'Map of ' + d.codes.length + ' European countries, shaded by the price level for ' + d.phrase[key] + ' in ' + d.year +
        ', where the EU average is 100. Every figure is in the table of all countries.');
      legend.textContent = '';
      labels.forEach(function (label, i) {
        var li = el('li', '', legend);
        el('span', 'fuel-key fuel-d' + i, li);
        li.appendChild(document.createTextNode(label));
      });
      if (missing(d, key).length) {
        var gap = el('li', '', legend);
        el('span', 'fuel-key fuel-none', gap);
        gap.appendChild(document.createTextNode('No figure'));
      }
    }

    function drawCard() {
      var c = card(d, state.sel, state.key), list = cardBox.querySelector('[data-figures]');
      cardBox.querySelector('[data-name]').textContent = c.name;
      cardBox.querySelector('[data-value]').textContent = c.value;
      cardBox.querySelector('[data-unit]').textContent = c.unit;
      cardBox.classList.toggle('is-empty', c.empty);
      list.textContent = '';
      c.rows.forEach(function (row) {
        var div = el('div', '', list), dd;
        el('dt', '', div, row[0]);
        dd = el('dd', '', div, row[1]);
        if (row[2]) el('small', '', dd, row[2]);
      });
      cardBox.querySelector('[data-note]').textContent = c.note;
      pick.value = state.sel || '';
    }

    return function () {
      if (sel) sel.value = state.key;
      drawMap();
      fig.querySelector('[data-summary]').textContent = summary(d, state.key);
      drawCard();
    };
  }

  // The comparison ------------------------------------------------------------------------------------
  function comparePart(fig, ctx) {
    var d = ctx.d, state = ctx.state;
    var selA = fig.querySelector('[data-a]'), selB = fig.querySelector('[data-b]'), rows = fig.querySelector('[data-compare-rows]');
    var years = fig.querySelector('[data-history]');
    if (!selA || !selB || !rows) return null;
    var say = function (name, text) { all('[data-out="' + name + '"]', fig).forEach(function (e) { e.textContent = text; }); };

    function draw() {
      var a = state.a, b = state.b;
      selA.value = a; selB.value = b;
      say('verdict', verdict(d, state.key, a, b));
      say('head-a', d.names[a]); say('head-b', d.names[b]);
      rows.textContent = '';
      compareRows(d, a, b).forEach(function (row) {
        var tr = el('tr', row[4] === state.key ? 'is-marked' : '', rows);
        el('th', '', tr, row[0]).setAttribute('scope', 'row');
        el('td', 'num', tr, row[1]); el('td', 'num', tr, row[2]); el('td', 'num', tr, row[3]);
      });
      if (years && years.getAttribute('data-for') !== a + '|' + b) {
        var list = document.createDocumentFragment();
        historyRows(d, a, b).forEach(function (row) {
          var tr = el('tr', '', list);
          el('th', '', tr, row[0]).setAttribute('scope', 'row');
          el('td', 'num', tr, row[1]); el('td', 'num', tr, row[2]);
        });
        years.textContent = '';
        years.appendChild(list);
        years.setAttribute('data-for', a + '|' + b);
      }
    }

    selA.addEventListener('change', function () { ctx.select(selA.value); });
    selB.addEventListener('change', function () {
      if (selB.value === state.a) { selB.value = state.b; return; }   // a country against itself says nothing
      ctx.set({ b: selB.value });
    });
    reveal(fig);
    var fallback = fig.querySelector('[data-nojs]');
    if (fallback) fallback.hidden = true;
    return draw;
  }

  // The table of all countries --------------------------------------------------------------------------
  function tablePart(list, ctx) {
    var d = ctx.d, state = ctx.state, body = list.querySelector('tbody'), target = ctx.parts.map, sel = measureSelect(list, ctx);
    all('th[data-sort]', list).forEach(function (th) {
      var b = el('button', 'fuel-sort', null, th.textContent);
      b.type = 'button';
      th.textContent = '';
      th.appendChild(b);
      b.addEventListener('click', function () {
        var key = th.getAttribute('data-sort');
        ctx.set(state.sort === key ? { dir: -state.dir } : { sort: key, dir: 1 });
      });
    });
    if (target) {
      all('[data-country-name]', list).forEach(function (span) {
        var code = span.closest('tr').getAttribute('data-code');
        var b = el('button', 'link-button fuel-row-pick', null, span.textContent);
        b.type = 'button';
        span.textContent = '';
        span.appendChild(b);
        b.addEventListener('click', function () {
          ctx.select(code);
          target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
      });
    }
    reveal(list);
    var say = function (name, text) { all('[data-out="' + name + '"]', list).forEach(function (e) { e.textContent = text; }); };

    return function () {
      var key = state.key;
      if (sel) sel.value = key;
      say('phrase', d.phrase[key]);
      var byCode = {};
      all('tr[data-code]', body).forEach(function (tr) { byCode[tr.getAttribute('data-code')] = tr; });
      tableOrder(d, key, state.sort, state.dir).forEach(function (code) {
        var tr = byCode[code];
        if (!tr) return;
        var c = tableCells(d, key, code), cell = function (name) { return tr.querySelector('[data-cell="' + name + '"]'); };
        var v = cell('value');
        v.textContent = c.value;
        if (c.flag) el('sup', 'mw-flag', v, c.flag);
        cell('vs').textContent = c.vs;
        cell('rank').textContent = c.rank;
        cell('eu-rank').textContent = c.euRank;
        tr.classList.toggle('is-none', !has(d, key, code));
        tr.classList.toggle('is-selected', code === state.sel);
        body.appendChild(tr);
      });
      all('th[data-sort]', list).forEach(function (th) {
        if (th.getAttribute('data-sort') === state.sort) th.setAttribute('aria-sort', state.dir > 0 ? 'ascending' : 'descending');
        else th.removeAttribute('aria-sort');
      });
      all('[data-order]', list).forEach(function (order) {
        order.textContent = state.sort === 'name' ? (state.dir > 0 ? ', by name' : ', by name from Z') : state.dir > 0 ? ', cheapest first' : ', most expensive first';
      });
      all('[data-gap]', list).forEach(function (gap) { var g = gapNote(d, key); gap.textContent = g ? ' ' + g : ''; });
    };
  }

  // One state for the three parts: either select of what to compare changes the map, the card, the comparison's
  // sentence and the table, and a country chosen anywhere is the first in the comparison
  function controller(d, parts) {
    var home = { a: d.raw.default_pair[0], b: d.raw.default_pair[1] };
    var state = { key: 'all', sel: null, a: home.a, b: home.b, sort: 'value', dir: 1 };
    var draws = [];

    function render(write) {
      draws.forEach(function (draw) { draw(); });
      if (!write || !root.history || !root.history.replaceState) return;
      try { root.history.replaceState(null, '', hashFor(state, home) || root.location.pathname + root.location.search); } catch (e) { /* a sandboxed frame: the view still changes */ }
    }
    function pickCountry(code) {
      state.sel = code || null;
      if (!code || code === state.a) return;
      if (code === state.b) state.b = state.a;   // the two swap places rather than compare a country with itself
      state.a = code;
    }
    var ctx = {
      d: d, state: state, parts: parts,
      set: function (changes) { Object.keys(changes).forEach(function (k) { state[k] = changes[k]; }); render(true); },
      measure: function (key) { state.key = key; state.sort = 'value'; state.dir = 1; render(true); },
      select: function (code) { pickCountry(code); render(true); }
    };
    if (parts.map) draws.push(mapPart(parts.map, ctx));
    if (parts.compare) draws.push(comparePart(parts.compare, ctx));
    if (parts.table) draws.push(tablePart(parts.table, ctx));
    draws = draws.filter(Boolean);
    return {
      render: render,
      choose: function (choice) {
        if (choice.key) { state.key = choice.key; state.sort = 'value'; state.dir = 1; }
        if (choice.country) pickCountry(choice.country);
        if (choice.other && choice.other !== state.a) state.b = choice.other;
        render(false);
      }
    };
  }

  function start() {
    var map = document.querySelector('[data-pl-map]'), compare = document.querySelector('[data-pl-compare]'), table = document.querySelector('[data-pl-table]');
    var first = map || compare || table;
    if (!first || !root.fetch) return;
    fetch(first.getAttribute('data-src'), { credentials: 'same-origin' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(prepare).then(function (d) {
      // A page built from one year and data from another would disagree with itself: keep the page as built
      return String(d.raw.year) === first.getAttribute('data-year') ? d : null;
    }, function () { return null; /* the data didn't load: the page keeps what Jekyll drew */ }).then(function (d) {
      if (!d) return;
      var main = controller(d, { map: map, compare: compare, table: table });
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
