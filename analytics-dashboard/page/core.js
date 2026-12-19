/* Shared pieces: limits, the PostHog loader, formats, and the generic drawings every tab uses. */
(() => {
  const FF = (window.FF = {});

  // Fixed limits. LCP, INP, CLS and FCP are Google's Core Web Vitals bands. The friction limits are this page's own.
  const L = (FF.LIMITS = {
    lcp_good: 2.5, lcp_poor: 4, inp_good: 200, inp_poor: 500, cls_good: 0.1, cls_poor: 0.25, fcp_good: 1.8, fcp_poor: 3,
    low_sample: 30, min_clicks: 10, rage_watch: 2, rage_poor: 5, dead_watch: 10, dead_poor: 25,
    pre_dead_watch: 10, pre_dead_poor: 20, pre_low_sample: 20, gate_low: 40, identified_low: 50, history_short: 7,
    long_view_minutes: 30, time_min: 5,
  });
  FF.band = (metric, v) => (v == null ? null : v <= L[metric + '_good'] ? 'good' : v <= L[metric + '_poor'] ? 'watch' : 'poor');
  const WORD = {good: 'Good', watch: 'Watch', poor: 'Poor', low: 'Low sample'};

  FF.POSTHOG = ['surface_kpis', 'app_active', 'app_daily', 'app_weekly', 'app_retention', 'app_modules', 'app_module_weekly',
    'app_time', 'journey', 'web_conv', 'web_daily', 'web_channels', 'web_pages', 'web_scroll', 'vitals', 'vitals_all',
    'vitals_device', 'errors', 'geo', 'tech', 'event_catalog'];

  // PostHog answers with a table as text: a header line, then one line per row, cells split by "|".
  function posthogRows({answer}) {
    let a = answer;
    if (typeof a === 'string') { try { a = JSON.parse(a); } catch (e) { a = {results: a}; } }
    if (a && a.error) throw new Error(typeof a.error === 'string' ? a.error : a.error.message || 'PostHog could not run this query');
    const text = a && typeof a === 'object' ? a.results : null;
    if (Array.isArray(text) && Array.isArray(a.columns)) {
      return {columns: a.columns, rows: text.map((r) => Object.fromEntries(a.columns.map((c, i) => [c, r[i]])))};
    }
    if (typeof text !== 'string') throw new Error('PostHog returned no table for this query');
    const lines = text.split('\n').filter((l) => l.length);
    if (!lines.length) return {columns: [], rows: []};
    const columns = lines[0].split('|');
    const cells = [];
    let skipped = false;
    for (const line of lines.slice(1)) {
      const parts = line.split('|');
      if (parts.length !== columns.length) { skipped = true; continue; }
      cells.push(parts.map((c) => (c === '(null)' || c === '' ? null : c)));
    }
    // A column is a number only when every filled cell in it is one, so a page called "404" stays text.
    const numeric = columns.map((_, i) => cells.some((r) => r[i] !== null) && cells.every((r) => r[i] === null || /^-?\d+(\.\d+)?$/.test(r[i])));
    const rows = cells.map((r) => Object.fromEntries(columns.map((c, i) => [c, r[i] !== null && numeric[i] ? Number(r[i]) : r[i]])));
    return {columns, rows, truncated: skipped};
  }
  for (const id of FF.POSTHOG) {
    dash.loader(id, {description: 'Reads the table PostHog returns as text into rows, and turns number columns into numbers.', fn: posthogRows});
  }

  // ---------- formats ----------
  const int = d3.format(',');
  const day = d3.utcFormat('%-d %b');
  const parseDay = d3.utcParse('%Y-%m-%d');
  FF.parseDay = (s) => parseDay(String(s).slice(0, 10));
  FF.fmt = (v, kind) => {
    if (v === null || v === undefined || v === '') return '—';
    switch (kind) {
      case 'int': return int(Math.round(v));
      case 'pct': return v + '%';
      case 's': return v + ' s';
      case 'ms': return int(Math.round(v)) + ' ms';
      case 'min': return v + ' min';
      case 'signed': return (v > 0 ? '+' : '') + int(v);
      case 'signedpct': return (v > 0 ? '+' : '') + v + '%';
      case 'day': { const d = FF.parseDay(v); return d ? day(d) : String(v); }
      case 'datetime': { const d = new Date(v); return isNaN(d) ? String(v) : d.toLocaleString(undefined, {day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit'}); }
      default: return typeof v === 'number' ? int(v) : String(v);
    }
  };

  // ---------- reading marked values ----------
  const parseWhere = (text) => (text ? text.split('&').map((p) => p.split('=').map(decodeURIComponent)) : []);
  FF.filter = (rows, text) => {
    const tests = parseWhere(text);
    return tests.length ? rows.filter((r) => tests.every(([k, v]) => String(r[k]) === v)) : rows;
  };
  FF.read = (id) => { const r = dash.data(id); return {status: r.status, rows: Array.isArray(r.data) ? r.data : []}; };
  FF.cell = (el) => {
    const r = FF.read(el.dataset.source);
    if (r.status !== 'ok') return {status: r.status, value: null, row: null};
    const row = el.dataset.where ? FF.filter(r.rows, el.dataset.where)[0] : r.rows[Number(el.dataset.row || 0)];
    return {status: 'ok', row: row || null, value: row ? row[el.dataset.field] : null};
  };
  const waiting = (el, status) => el.classList.toggle('dash-skeleton', status === 'loading');
  const make = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
  const tag = (kind) => (WORD[kind] ? make('span', 'ff-tag ff-tag-' + kind, WORD[kind]) : '—');
  // The band of a page-speed value. A row that carries its own band (worked out before rounding) wins.
  const bandOf = (row, metric, v) => { const own = row ? row[metric + '_band'] : undefined; return own !== undefined ? (WORD[own] ? own : null) : FF.band(metric, v); };
  const message = (el, status) => {
    el.replaceChildren();
    if (status === 'loading') return;
    el.append(make('p', 'ff-chart-msg', status === 'error' ? 'This part did not load. Use Sources to see why.' : status === 'empty' ? (el.dataset.empty || 'Nothing in this period.') : '—'));
  };

  // ---------- small drawings ----------
  dash.draw('num', (el) => {
    const c = FF.cell(el);
    waiting(el, c.status);
    el.textContent = c.status === 'ok' ? FF.fmt(c.value, el.dataset.fmt) : '—';
  });

  // A change on the period before. data-good says which direction is good news.
  dash.draw('delta', (el) => {
    const c = FF.cell(el);
    waiting(el, c.status);
    const v = c.value;
    el.classList.remove('ff-good', 'ff-bad', 'ff-flat', 'ff-up', 'ff-down');
    if (c.status !== 'ok' || v === null || v === undefined) { el.textContent = '—'; return; }
    el.textContent = FF.fmt(v, el.dataset.fmt || 'signedpct');
    if (v === 0) { el.classList.add('ff-flat'); return; }
    el.classList.add(v > 0 ? 'ff-up' : 'ff-down');
    const good = el.dataset.good;
    if (good) el.classList.add((v > 0) === (good === 'up') ? 'ff-good' : 'ff-bad');
  });

  // The word for a page-speed value: Good, Needs work or Poor.
  dash.draw('band', (el) => {
    const c = FF.cell(el);
    waiting(el, c.status);
    const b = c.status === 'ok' ? bandOf(c.row, el.dataset.metric, c.value) : null;
    el.className = 'ff-tag ff-tag-' + (b || 'low');
    el.textContent = b ? WORD[b] : '—';
  });

  // The health word of a module or page: Good, Watch, Poor or Low sample.
  dash.draw('health', (el) => {
    const c = FF.cell(el);
    waiting(el, c.status);
    el.className = 'ff-tag ff-tag-' + (WORD[c.value] ? c.value : 'low');
    el.textContent = WORD[c.value] || '—';
  });

  // A fixed limit, printed from the one place it is set.
  dash.draw('ref', (el) => { el.textContent = FF.fmt(L[el.dataset.ref], el.dataset.fmt); });
  dash.draw('period', (el) => { el.textContent = (dash.params().days || 30) + ' days'; });

  // ---------- tables ----------
  function spark(values) {
    const w = 84, h = 22, max = Math.max(1, ...values);
    const svg = d3.create('svg').attr('class', 'ff-spark').attr('width', w).attr('height', h).attr('viewBox', `0 0 ${w} ${h}`).attr('aria-hidden', 'true');
    const x = (i) => 2 + (i * (w - 4)) / Math.max(1, values.length - 1);
    const y = (v) => h - 3 - (v / max) * (h - 6);
    svg.append('path').attr('fill', 'none').attr('stroke-width', 1.5).style('stroke', 'var(--ff-line)').attr('d', d3.line().x((_, i) => x(i)).y(y)(values));
    svg.append('circle').attr('r', 2.2).attr('cx', x(values.length - 1)).attr('cy', y(values[values.length - 1])).style('fill', 'var(--ff-line)');
    return svg.node();
  }

  dash.draw('rows', (tb) => {
    const table = tb.closest('table');
    if (!table) return;
    const ths = [...table.querySelectorAll('thead th')];
    const note = (text, cls) => { const tr = make('tr'); const td = make('td', cls, text); td.colSpan = Math.max(1, ths.length); tr.append(td); tb.replaceChildren(tr); };
    const r = FF.read(table.dataset.source);
    if (r.status === 'loading') return note('', 'ff-loading dash-skeleton');
    if (r.status === 'error') return note('This table did not load. Use Sources to see why.', 'ff-empty');
    if (r.status !== 'ok') return note('—', 'ff-empty');
    let rows = FF.filter(r.rows, table.dataset.filter);
    const sort = table.dataset.sort;
    if (sort) { const k = sort.replace(/^-/, ''); rows = d3.sort(rows, (a, b) => (sort[0] === '-' ? d3.descending : d3.ascending)(a[k] ?? -Infinity, b[k] ?? -Infinity)); }
    if (table.dataset.limit) rows = rows.slice(0, Number(table.dataset.limit));
    if (!rows.length) return note(table.dataset.empty || 'Nothing in this period.', 'ff-empty');
    const keys = (table.dataset.rowKey || '').split(',').filter(Boolean);
    const max = ths.map((th) => (th.dataset.cell === 'bar' ? d3.max(rows, (row) => Number(row[th.dataset.field]) || 0) || 1 : 1));
    tb.replaceChildren(...rows.map((row) => {
      const tr = make('tr');
      if (keys.length) tr.dataset.key = keys.map((k) => encodeURIComponent(String(row[k]))).join(',');
      ths.forEach((th, i) => {
        const v = row[th.dataset.field];
        const td = make('td', th.className);
        const text = FF.fmt(v, th.dataset.fmt);
        switch (th.dataset.cell) {
          case 'bar':
            td.textContent = text;
            if (v != null) td.append(Object.assign(make('span', 'ff-cellbar'), {style: `width:${Math.round((44 * Number(v)) / max[i])}px`}));
            break;
          case 'band': {
            td.textContent = text;
            const b = bandOf(row, th.dataset.metric, v);
            if (b && b !== 'good') { td.append(' ', tag(b)); }
            break;
          }
          case 'tag': td.append(v ? tag(v) : '—'); break;
          case 'samples':
            td.textContent = text;
            if (v != null && v < L.low_sample) td.append(' ', tag('low'));
            break;
          case 'delta':
            td.textContent = text;
            if (v) td.classList.add(v > 0 ? 'ff-up' : 'ff-down', (v > 0) === (th.dataset.good !== 'down') ? 'ff-good' : 'ff-bad');
            break;
          case 'heat':
            td.textContent = text;
            td.classList.add('ff-heat');
            if (v != null) td.style.background = `color-mix(in srgb, var(--ff-lime) ${Math.min(80, Math.round(v * 0.8))}%, transparent)`;
            break;
          case 'spark': if (Array.isArray(v) && v.length > 1) td.append(spark(v)); else td.textContent = '—'; break;
          default: td.textContent = text;
        }
        tr.append(td);
      });
      return tr;
    }));
  });

  // ---------- bar lists ----------
  dash.draw('barlist', (el) => {
    const r = FF.read(el.dataset.source.split(' ')[0]);
    waiting(el, r.status);
    if (r.status !== 'ok') return message(el, r.status);
    let rows = FF.filter(r.rows, el.dataset.filter);
    const value = el.dataset.value, label = el.dataset.label;
    rows = d3.sort(rows, (a) => -a[value]).slice(0, Number(el.dataset.limit || 8));
    if (!rows.length) return message(el, 'empty');
    const max = d3.max(rows, (a) => Number(a[value]) || 0) || 1;
    el.replaceChildren(...rows.map((row) => {
      const line = make('div', 'ff-bar-row');
      const track = make('span', 'ff-track');
      track.append(Object.assign(make('span', 'ff-meter'), {style: `width:${Math.max(2, (100 * row[value]) / max)}%`}));
      line.append(make('span', 'ff-bar-label', String(row[label])), track, make('span', 'ff-bar-value', FF.fmt(row[value], el.dataset.fmt || 'int')));
      line.title = String(row[label]);
      return line;
    }));
  });

  // ---------- charts ----------
  const COLORS = ['var(--ff-line)', 'var(--cds-chart-muted)', 'var(--ff-olive)'];
  function tooltip(el, svg, pick) {
    const tip = make('div', 'ff-tip');
    tip.hidden = true;
    el.append(tip);
    const hide = () => { tip.hidden = true; };
    svg.on('pointermove pointerdown', (ev) => {
      const [px, py] = d3.pointer(ev, el);
      const found = pick(d3.pointer(ev, svg.node())[0]);
      if (!found) return hide();
      tip.replaceChildren(make('div', 'ff-tip-head', found.head), ...found.lines.map((t) => make('div', '', t)));
      tip.hidden = false;
      tip.style.left = Math.max(0, Math.min(px + 12, el.clientWidth - tip.offsetWidth)) + 'px';
      tip.style.top = Math.max(0, py - tip.offsetHeight - 10) + 'px';
    }).on('pointerleave', hide);
  }

  dash.draw('chart', (el) => {
    const r = FF.read(el.dataset.source.split(' ')[0]);
    waiting(el, r.status);
    if (r.status !== 'ok') return message(el, r.status);
    const xk = el.dataset.x, yk = el.dataset.y.split(',');
    const names = [...(el.parentElement ? el.parentElement.querySelectorAll('.ff-keys > *') : [])].map((n) => n.textContent.trim());
    let rows = FF.filter(r.rows, el.dataset.filter).map((row) => ({...row, _x: FF.parseDay(row[xk])})).filter((row) => row._x);
    rows = d3.sort(rows, (a) => a._x);
    if (!rows.length) return message(el, 'empty');
    const step = el.dataset.step === 'week' ? 7 : 1;
    if (el.dataset.fill === 'zero') {
      // A day with no visits is missing from the answer. Draw it as zero, not as a straight line across the gap.
      // The range runs up to today in India time, so empty days at either end show as zero too.
      const have = new Map(rows.map((row) => [+row._x, row]));
      const filled = [];
      const today = Math.floor((Date.now() + 5.5 * 36e5) / 864e5) * 864e5;
      const from = Math.min(+rows[0]._x, today - ((dash.params().days || 30) - 1) * 864e5);
      for (let t = from; t <= Math.max(+rows[rows.length - 1]._x, today); t += step * 864e5) {
        filled.push(have.get(t) || Object.fromEntries([['_x', new Date(t)], ...yk.map((k) => [k, 0])]));
      }
      rows = filled;
    }
    const W = Math.max(240, el.clientWidth), H = Number(el.dataset.height || 220), m = {t: 10, r: 14, b: 26, l: 40};
    const top = d3.max(rows, (row) => (el.dataset.kind === 'stack' ? d3.sum(yk, (k) => Number(row[k]) || 0) : d3.max(yk, (k) => Number(row[k]) || 0))) || 1;
    const y = d3.scaleLinear().domain([0, top]).nice(4).range([H - m.b, m.t]);
    const svg = d3.create('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', el.dataset.label || 'Chart');
    svg.append('g').attr('class', 'ff-axis').attr('transform', `translate(${m.l},0)`)
      .call(d3.axisLeft(y).ticks(4).tickSize(-(W - m.l - m.r)).tickFormat(d3.format('~s')))
      .call((g) => g.select('.domain').remove()).call((g) => g.selectAll('.tick line').attr('class', 'ff-gridline'));
    const ticks = Math.max(2, Math.min(rows.length, Math.floor((W - m.l - m.r) / 78)));
    const lines = (row) => yk.map((k, i) => `${names[i] || k}: ${FF.fmt(Number(row[k]) || 0, 'int')}`);
    let pick;
    if (el.dataset.kind === 'stack') {
      const x = d3.scaleBand().domain(rows.map((row) => +row._x)).range([m.l, W - m.r]).padding(0.25);
      const every = Math.ceil(rows.length / ticks);
      svg.append('g').attr('class', 'ff-axis').attr('transform', `translate(0,${H - m.b})`)
        .call(d3.axisBottom(x).tickValues(x.domain().filter((_, i) => i % every === 0)).tickFormat((t) => day(new Date(t))).tickSizeOuter(0));
      rows.forEach((row) => {
        let base = 0;
        yk.forEach((k, i) => {
          const v = Number(row[k]) || 0;
          svg.append('rect').attr('x', x(+row._x)).attr('width', x.bandwidth()).attr('y', y(base + v)).attr('height', Math.max(0, y(base) - y(base + v) - (v ? 1 : 0))).attr('rx', 2).style('fill', COLORS[i === 0 ? 0 : 2]);
          base += v;
        });
      });
      pick = (px) => { const row = d3.least(rows, (a) => Math.abs(x(+a._x) + x.bandwidth() / 2 - px)); return row && {head: 'Week of ' + day(row._x), lines: lines(row)}; };
    } else {
      const span = rows.length > 1 ? [rows[0]._x, rows[rows.length - 1]._x] : [new Date(+rows[0]._x - 864e5), new Date(+rows[0]._x + 864e5)];
      const x = d3.scaleUtc().domain(span).range([m.l, W - m.r]);
      svg.append('g').attr('class', 'ff-axis').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(ticks).tickFormat(day).tickSizeOuter(0));
      yk.forEach((k, i) => {
        svg.append('path').attr('fill', 'none').attr('stroke-width', i ? 1.5 : 2.25).attr('stroke-dasharray', i ? '5 4' : null).style('stroke', COLORS[i])
          .attr('d', d3.line().x((row) => x(row._x)).y((row) => y(Number(row[k]) || 0))(rows));
        if (rows.length <= 14) svg.append('g').selectAll('circle').data(rows).join('circle').attr('r', 3).attr('cx', (row) => x(row._x)).attr('cy', (row) => y(Number(row[k]) || 0)).style('fill', COLORS[i]);
      });
      const rule = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-axis)').attr('visibility', 'hidden');
      pick = (px) => {
        const row = d3.least(rows, (a) => Math.abs(x(a._x) - px));
        if (row) rule.attr('x1', x(row._x)).attr('x2', x(row._x)).attr('visibility', 'visible');
        return row && {head: day(row._x), lines: lines(row)};
      };
      svg.on('pointerleave.rule', () => rule.attr('visibility', 'hidden'));
    }
    el.replaceChildren(svg.node());
    tooltip(el, svg, pick);
  });
})();
