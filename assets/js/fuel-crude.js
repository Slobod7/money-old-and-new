/* The crude oil chart and the country table on the fuel prices page (_includes/fuel-crude-chart.html,
   data/europe-fuel-prices.html). Jekyll draws both, and they work without this script. It adds:
   - to the chart: a crosshair and the month's figures on hover, tap or drag, and with the arrow keys, read from the
     chart's own table, with each fuel's gap to crude;
   - to the country table: sorting by any column.
   It makes no requests and stores nothing. */
(function () {
  'use strict';

  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  // In the readout's order, top line first. col: the column in the chart's table after the month
  var SERIES = [
    { name: 'Diesel before tax', col: 2, cls: 'diesel' },
    { name: 'Petrol before tax', col: 1, cls: 'petrol' },
    { name: 'Brent crude', col: 0, cls: 'crude' }
  ];
  var SVG = 'http://www.w3.org/2000/svg';

  function monthName(key) {
    return MONTHS[+key.slice(5, 7) - 1] + ' ' + key.slice(0, 4);
  }

  function el(tag, cls, parent, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }

  // '€0.534' -> 0.534, '−19.6' -> -19.6; anything else -> null
  function number(text) {
    var v = parseFloat(String(text).replace('€', '').replace('−', '-'));
    return isNaN(v) ? null : v;
  }

  // A gap in euros a litre as cents: 0.4031 -> '40.3c'
  function cents(v) {
    return (Math.round(v * 1000) / 10).toFixed(1).replace('-', '−') + 'c';
  }

  // The chart --------------------------------------------------------------------------------------------------
  function chart(root) {
    var plots = root.querySelector('[data-plots]');
    var panel = root.querySelector('[data-panel]');
    var desc = root.querySelector('p[hidden][id]');
    var n = +root.getAttribute('data-months');
    var top = +root.getAttribute('data-top');
    var rows = [].slice.call(root.querySelectorAll('tbody tr[data-month]')).reverse().map(function (tr) {
      var text = [].map.call(tr.querySelectorAll('td'), function (td) { return td.textContent; });
      return { key: tr.getAttribute('data-month'), text: text, values: text.map(number) };
    });
    if (!plots || !panel || !top || rows.length !== n) return;

    var cross = el('span', 'ecb-cross', panel);
    var dots = SERIES.map(function (s) { return el('span', 'ecb-dot crude-dot is-' + s.cls, panel); });
    var tip = el('div', 'oil-tip ecb-tip', plots);
    tip.setAttribute('aria-hidden', 'true');
    var active = null;
    hide();

    plots.classList.add('is-live');
    plots.setAttribute('tabindex', '0');
    plots.setAttribute('role', 'slider');
    plots.setAttribute('aria-label', 'Brent crude and the EU’s petrol and diesel prices before tax, by month. Use the arrow keys to read each month.');
    if (desc) plots.setAttribute('aria-describedby', desc.id);
    plots.setAttribute('aria-valuemin', '0');
    plots.setAttribute('aria-valuemax', String(n - 1));
    plots.setAttribute('aria-valuenow', String(n - 1));
    plots.setAttribute('aria-valuetext', spoken(n - 1));

    plots.addEventListener('keydown', onKey);
    plots.addEventListener('focus', function () { if (active == null) show(n - 1); });
    plots.addEventListener('blur', hide);
    plots.addEventListener('pointerdown', onPointer);
    plots.addEventListener('pointermove', onPointer);
    plots.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse' && document.activeElement !== plots) hide(); });
    plots.addEventListener('pointercancel', hide);  // the browser took the gesture for scrolling
    document.addEventListener('pointerdown', function (e) { if (!plots.contains(e.target) && document.activeElement !== plots) hide(); });

    function gaps(r) {
      var crude = r.values[0];
      return 'Gap to crude: petrol ' + cents(r.values[1] - crude) + ', diesel ' + cents(r.values[2] - crude);
    }

    function spoken(i) {
      var r = rows[i];
      return monthName(r.key) + ': ' + SERIES.map(function (s) { return (s.cls === 'crude' ? s.name : s.name.toLowerCase()) + ' ' + r.text[s.col]; }).join(', ') + '. ' + gaps(r) + '.';
    }

    function show(i) {
      active = i;
      var r = rows[i], left = (i + 0.5) / n * 100, high = 100, low = 0;
      cross.style.left = left + '%';
      cross.hidden = false;
      SERIES.forEach(function (s, k) {
        var y = (top - r.values[s.col]) / top * 100;
        dots[k].style.left = left + '%';
        dots[k].style.top = y + '%';
        dots[k].hidden = false;
        high = Math.min(high, y);
        low = Math.max(low, y);
      });

      tip.textContent = '';
      el('p', 'oil-tip-date', tip, monthName(r.key));
      SERIES.forEach(function (s) {
        var row = el('p', 'ecb-tip-row', tip);
        var key = document.createElementNS(SVG, 'svg');
        key.setAttribute('class', 'oil-swatch');
        key.setAttribute('viewBox', '0 0 24 10');
        var line = document.createElementNS(SVG, 'line');
        line.setAttribute('class', 'crude-line is-' + s.cls);
        [['x1', 1], ['x2', 23], ['y1', 5], ['y2', 5]].forEach(function (a) { line.setAttribute(a[0], a[1]); });
        key.appendChild(line);
        row.appendChild(key);
        el('strong', 'ecb-tip-value', row, r.text[s.col]);
        row.appendChild(document.createTextNode(s.name));
      });
      el('p', 'oil-tip-event', tip, gaps(r));
      tip.hidden = false;

      // On phones the readout sits just below the chart, full width, so it never hides the lines being read
      var narrow = plots.clientWidth < 520;
      tip.classList.toggle('is-below', narrow);
      if (narrow) {
        tip.style.left = '0px';
        tip.style.top = (plots.offsetHeight + 4) + 'px';
      } else {
        var px = panel.offsetLeft + panel.offsetWidth * left / 100, tw = tip.offsetWidth, th = tip.offsetHeight, gap = 14;
        var right = panel.offsetLeft + panel.offsetWidth;   // not over the end labels, which sit outside the plot
        var tx = px + gap + tw > right ? px - gap - tw : px + gap;
        tip.style.left = Math.max(0, tx) + 'px';
        // Beside the crosshair, at the top of the plot if the lines are lower down, otherwise at its foot
        var lineTop = panel.offsetTop + panel.offsetHeight * high / 100;
        var roomAbove = lineTop - panel.offsetTop, roomBelow = panel.offsetHeight * (100 - low) / 100;
        tip.style.top = (roomAbove >= th + 12 || roomAbove >= roomBelow ? panel.offsetTop + 4 : panel.offsetTop + panel.offsetHeight - th - 4) + 'px';
      }
      plots.setAttribute('aria-valuenow', String(i));
      plots.setAttribute('aria-valuetext', spoken(i));
    }

    function hide() {
      active = null;
      tip.hidden = true;
      cross.hidden = true;
      dots.forEach(function (d) { d.hidden = true; });
    }

    function onKey(e) {
      var last = n - 1, i = active == null ? last : active;
      var keys = { ArrowRight: i + 1, ArrowUp: i + 1, ArrowLeft: i - 1, ArrowDown: i - 1, PageUp: i + 12, PageDown: i - 12, Home: 0, End: last };
      if (e.key === 'Escape') { hide(); return; }
      if (!(e.key in keys)) return;
      e.preventDefault();
      show(Math.max(0, Math.min(last, keys[e.key])));
    }

    // Hover, tap and drag. The chart only claims sideways drags (touch-action: pan-y), so vertical swipes still scroll the page.
    function onPointer(e) {
      if (e.type === 'pointermove' && e.pointerType !== 'mouse' && e.buttons === 0) return;
      var rect = panel.getBoundingClientRect();
      var i = Math.floor((e.clientX - rect.left) / rect.width * n);
      show(Math.max(0, Math.min(n - 1, i)));
    }
  }

  // The country table -------------------------------------------------------------------------------------------
  // Sorts by any column. A number column first goes the way of crude's move (biggest fall first after a fall in
  // crude, biggest rise first after a rise), then the other way on a second press; blanks always last. The country
  // column goes A to Z with the EU average first, as the page draws it.
  function table(root) {
    var body = root.querySelector('tbody'), heads = [].slice.call(root.querySelectorAll('th[data-sort]'));
    if (!body || !heads.length) return;
    var first = root.getAttribute('data-first') === 'rise' ? -1 : 1;
    var order = [].slice.call(body.rows), state = { sort: null, dir: 1 };
    heads.forEach(function (th) {
      var b = el('button', 'fuel-sort', null, th.textContent);
      b.type = 'button';
      th.textContent = '';
      th.appendChild(b);
      b.addEventListener('click', function () {
        var key = th.getAttribute('data-sort');
        state = state.sort === key ? { sort: key, dir: -state.dir } : { sort: key, dir: key === 'name' ? 1 : first };
        draw();
      });
    });
    var hint = root.querySelector('[data-sort-hint]');
    if (hint) hint.hidden = false;

    function value(tr) {
      if (state.sort === 'name') return order.indexOf(tr);
      var cell = tr.cells[+state.sort];
      return cell && !cell.hasAttribute('data-empty') ? number(cell.getAttribute('data-value')) : null;
    }

    function draw() {
      order.slice().sort(function (a, b) {
        var va = value(a), vb = value(b);
        if (va == null || vb == null) return va == null ? (vb == null ? order.indexOf(a) - order.indexOf(b) : 1) : -1;
        return (va - vb) * state.dir || order.indexOf(a) - order.indexOf(b);
      }).forEach(function (tr) { body.appendChild(tr); });
      heads.forEach(function (th) {
        if (th.getAttribute('data-sort') === state.sort) th.setAttribute('aria-sort', state.dir > 0 ? 'ascending' : 'descending');
        else th.removeAttribute('aria-sort');
      });
    }
  }

  function start() {
    document.querySelectorAll('[data-crude-chart]').forEach(chart);
    document.querySelectorAll('[data-crude-table]').forEach(table);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
