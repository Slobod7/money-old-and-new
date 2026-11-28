/* The savings and mortgage rates page (data/savings-and-mortgage-rates.html). Jekyll draws the chart as inline SVG and
   the tables as HTML, and they work without this script. It adds:
   - to the chart (_includes/bank-rates-chart.html): a crosshair and the month's figures on hover, tap or drag, and with
     the arrow keys, read from the chart's own table;
   - to the country table: sorting by any column.
   It makes no requests and stores nothing. */
(function () {
  'use strict';

  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  // In the readout's order. col: the column in the chart's table after the month; cls: the line's class, for the four drawn
  var SERIES = [
    { name: 'New mortgages', col: 4, cls: 'mortgage' },
    { name: 'New term deposits', col: 3, cls: 'term' },
    { name: 'ECB deposit rate', col: 0, cls: 'ecb' },
    { name: 'Instant access', col: 1, cls: 'overnight' },
    { name: 'Notice accounts', col: 2 },
    { name: 'Inflation', col: 5 }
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

  function number(text) {
    var v = parseFloat(String(text).replace('−', '-'));
    return isNaN(v) ? null : v;
  }

  // The chart ---------------------------------------------------------------------------------------------------
  function chart(root) {
    var plots = root.querySelector('[data-plots]');
    var panel = root.querySelector('[data-panel]');
    var desc = root.querySelector('p[hidden][id]');
    var n = +root.getAttribute('data-months');
    var scale = root.getAttribute('data-scale').split(' ').map(Number);
    var cycles = root.getAttribute('data-cycles').split(';').map(function (c) {
      var p = c.split(' ');
      return { i0: +p[0], i1: +p[1], label: p[2] };
    });
    var rows = [].slice.call(root.querySelectorAll('tbody tr[data-month]')).reverse().map(function (tr) {
      var text = [].map.call(tr.querySelectorAll('td'), function (td) { return td.textContent; });
      return { key: tr.getAttribute('data-month'), text: text, values: text.map(number) };
    });
    if (!plots || !panel || rows.length !== n) return;

    var cross = el('span', 'ecb-cross', panel);
    var dots = SERIES.map(function (s) { return s.cls ? el('span', 'ecb-dot bank-dot is-' + s.cls, panel) : null; });
    var tip = el('div', 'oil-tip ecb-tip', plots);
    tip.setAttribute('aria-hidden', 'true');
    var active = null;
    hide();

    plots.classList.add('is-live');
    plots.setAttribute('tabindex', '0');
    plots.setAttribute('role', 'slider');
    plots.setAttribute('aria-label', 'Euro area bank rates by month. Use the arrow keys to read each month.');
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

    function cycleAt(i) {
      for (var k = 0; k < cycles.length; k++) if (i >= cycles[k].i0 && i < cycles[k].i1) return cycles[k];
      return null;
    }

    function spoken(i) {
      var r = rows[i], c = cycleAt(i);
      return monthName(r.key) + ': ' + SERIES.map(function (s) { return s.name.toLowerCase().replace('ecb', 'ECB') + ' ' + r.text[s.col]; }).join(', ') +
        (c ? '. Shaded: the ' + c.label + ' rate rises.' : '.');
    }

    function show(i) {
      active = i;
      var r = rows[i], left = (i + 0.5) / n * 100, c = cycleAt(i), top = 100, bottom = 0;
      cross.style.left = left + '%';
      cross.hidden = false;
      SERIES.forEach(function (s, k) {
        if (!dots[k]) return;
        var y = (scale[1] - r.values[s.col]) / (scale[1] - scale[0]) * 100;
        dots[k].style.left = left + '%';
        dots[k].style.top = y + '%';
        dots[k].hidden = false;
        top = Math.min(top, y);
        bottom = Math.max(bottom, y);
      });

      tip.textContent = '';
      el('p', 'oil-tip-date', tip, monthName(r.key));
      SERIES.forEach(function (s) {
        var row = el('p', 'ecb-tip-row' + (s.cls ? '' : ' is-extra'), tip);
        var key = document.createElementNS(SVG, 'svg');
        key.setAttribute('class', 'oil-swatch');
        key.setAttribute('viewBox', '0 0 24 10');
        if (s.cls) {
          var line = document.createElementNS(SVG, 'line');
          line.setAttribute('class', 'bank-line is-' + s.cls);
          [['x1', 1], ['x2', 23], ['y1', 5], ['y2', 5]].forEach(function (a) { line.setAttribute(a[0], a[1]); });
          key.appendChild(line);
        }
        row.appendChild(key);
        el('strong', 'ecb-tip-value', row, r.text[s.col]);
        row.appendChild(document.createTextNode(s.name));
      });
      if (c) el('p', 'oil-tip-event', tip, 'Shaded: the ' + c.label + ' rate rises');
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
        var lineTop = panel.offsetTop + panel.offsetHeight * top / 100;
        var roomAbove = lineTop - panel.offsetTop, roomBelow = panel.offsetHeight * (100 - bottom) / 100;
        tip.style.top = (roomAbove >= th + 12 || roomAbove >= roomBelow ? panel.offsetTop + 4 : panel.offsetTop + panel.offsetHeight - th - 4) + 'px';
      }
      plots.setAttribute('aria-valuenow', String(i));
      plots.setAttribute('aria-valuetext', spoken(i));
    }

    function hide() {
      active = null;
      tip.hidden = true;
      cross.hidden = true;
      dots.forEach(function (d) { if (d) d.hidden = true; });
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

  // The country table ---------------------------------------------------------------------------------------------
  // Sorts by any column: a number column highest first, then lowest first on a second press; blanks always last. The
  // country column goes A to Z with the euro area first, as the page draws it.
  function table(root) {
    var body = root.querySelector('tbody'), heads = [].slice.call(root.querySelectorAll('th[data-sort]'));
    if (!body || !heads.length) return;
    var order = [].slice.call(body.rows), state = { sort: null, dir: 1 };
    heads.forEach(function (th) {
      var b = el('button', 'fuel-sort', null, th.textContent);
      b.type = 'button';
      th.textContent = '';
      th.appendChild(b);
      b.addEventListener('click', function () {
        var key = th.getAttribute('data-sort');
        state = state.sort === key ? { sort: key, dir: -state.dir } : { sort: key, dir: key === 'name' ? 1 : -1 };
        draw();
      });
    });
    var hint = root.querySelector('[data-sort-hint]');
    if (hint) hint.hidden = false;

    function value(tr) {
      if (state.sort === 'name') return order.indexOf(tr);
      var cell = tr.cells[+state.sort - 1];
      return cell && !cell.hasAttribute('data-empty') ? number(cell.textContent) : null;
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
    document.querySelectorAll('[data-bank-chart]').forEach(chart);
    document.querySelectorAll('[data-bank-table]').forEach(table);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
