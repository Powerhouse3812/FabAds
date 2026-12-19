/* Tabs, the date range, the compare switch, and which sentences and warnings show. Nothing here writes text. */
(() => {
  const FF = window.FF, L = FF.LIMITS;
  const TABS = ['app', 'website', 'preapp'];
  const all = (sel, root = document) => [...root.querySelectorAll(sel)];
  let active = TABS.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'app';

  // First row of a source once it has loaded; null while it has not.
  const one = (id) => { const r = FF.read(id); return r.status === 'ok' ? r.rows[0] || {} : null; };
  const speed = (surface) => { const r = FF.read('vitals_table'); return r.status === 'ok' ? r.rows.find((x) => x.surface === surface && x.scope === 'all') || {} : null; };
  const over = (v, limit) => v != null && v > limit;
  const slow = (surface, metric) => { const v = speed(surface); return v && (v[metric + '_band'] === 'watch' || v[metric + '_band'] === 'poor'); };
  const preRows = () => FF.read('clarity_days');

  // When each warning or optional sentence shows. A rule answers null while its data is still loading.
  const RULES = {
    app_lcp: () => slow('app', 'lcp'),
    app_cls: () => slow('app', 'cls'),
    app_inp: () => slow('app', 'inp'),
    app_gate: () => { const s = one('app_summary'); return s && s.gate_pass_pct != null && s.gate_pass_pct < L.gate_low; },
    app_identified: () => { const s = one('app_summary'); return s && s.identified_pct != null && s.identified_pct < L.identified_low; },
    app_worst: () => { const c = one('app_callouts'); return c && !!c.worst_module; },
    web_lcp: () => slow('web', 'lcp'),
    web_cls: () => slow('web', 'cls'),
    web_inp: () => slow('web', 'inp'),
    web_checkout_drop: () => { const s = one('web_summary'); return s && s.checkout_change_pct != null && s.checkout_change_pct <= -30; },
    web_worst: () => { const c = one('web_callouts'); return c && !!c.worst_page; },
    web_best: () => { const c = one('web_callouts'); return c && c.best_checkouts > 0; },
    pre_empty: () => { const r = preRows(); return r.status === 'loading' ? null : r.status === 'ok' && r.rows.length === 0; },
    // Also when the saved days loaded but the summary worked out from them did not.
    pre_error: () => { const r = preRows(); const s = FF.read('pre_summary').status; return r.status === 'loading' ? null : r.status !== 'ok' || (s !== 'ok' && s !== 'loading'); },
    pre_some: () => { const r = preRows(); const s = one('pre_summary'); return r.status === 'loading' || !s ? null : s.days_saved > 0; },
    pre_none: () => { const r = preRows(); const s = one('pre_summary'); return r.status === 'loading' ? null : r.status === 'ok' && !!s && !s.days_saved; },
    pre_range_empty: () => { const r = preRows(); const s = one('pre_summary'); return r.status === 'ok' && r.rows.length > 0 && s && !s.days_saved; },
    pre_short: () => { const s = one('pre_summary'); return s && s.days_saved > 0 && s.days_saved < L.history_short; },
    pre_dead: () => { const s = one('pre_summary'); return s && (s.dead_health === 'poor' || s.dead_health === 'watch'); },
    pre_quickback: () => { const s = one('pre_summary'); return s && over(s.quickback_pct, 10); },
    pre_rage: () => { const s = one('pre_summary'); return s && over(s.rage_pct, 3); },
    pre_worst: () => { const c = one('pre_callouts'); return c && !!c.worst_module; },
  };

  function check() {
    const scope = document.getElementById(active);
    if (scope) {
      for (const list of [scope, ...all('.ff-attn', scope), document.getElementById('journey')].filter(Boolean)) {
        let shown = 0, waiting = false;
        const mine = all('[data-when]', list).filter((el) => list === scope ? !el.closest('.ff-attn') : true);
        for (const el of mine) {
          if (el.dataset.when === 'none') continue;
          const rule = RULES[el.dataset.when];
          const on = rule ? rule() : false;
          if (on === null) waiting = true;
          el.hidden = !on;
          if (on) shown++;
        }
        for (const el of mine) if (el.dataset.when === 'none') el.hidden = waiting || shown > 0;
      }
    }
    // Journey bars: each stage as a share of the first stage of its lane.
    const steps = FF.read('journey_steps');
    for (const bar of all('.ff-meter[data-step]')) {
      const row = steps.rows.find((r) => r.step === bar.dataset.step);
      bar.style.width = (row && row.width != null ? Math.max(2, row.width) : 0) + '%';
    }
    for (const sel of all('.ff-range-select')) if (document.activeElement !== sel) sel.value = String(dash.params().days || 30);
  }

  function show(id, link, quiet) {
    active = id;
    for (const s of all('.ff-surface')) s.hidden = s.id !== id;
    for (const b of all('.ff-tab')) {
      const on = b.dataset.tab === id;
      b.setAttribute('aria-selected', String(on));
      b.tabIndex = on ? 0 : -1;
    }
    if (link) dash.setLink(id);
    if (!quiet) check();
  }

  for (const b of all('.ff-tab')) {
    b.addEventListener('click', () => show(b.dataset.tab, true));
    b.addEventListener('keydown', (ev) => {
      if (!['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(ev.key)) return;
      const tabs = all('.ff-tab');
      const next = ev.key === 'Home' ? tabs[0] : ev.key === 'End' ? tabs[tabs.length - 1] : tabs[(tabs.indexOf(b) + (ev.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
      if (next) { ev.preventDefault(); show(next.dataset.tab, true); next.focus(); }
    });
  }
  for (const b of all('[data-goto]')) {
    b.addEventListener('click', () => {
      show(b.dataset.goto, true);
      const target = document.getElementById(b.dataset.goto);
      if (target) target.scrollIntoView({block: 'start', behavior: matchMedia('(prefers-reduced-motion: no-preference)').matches ? 'smooth' : 'auto'});
    });
  }
  for (const sel of all('.ff-range-select')) sel.addEventListener('change', () => dash.setParams({days: Number(sel.value)}));
  for (const b of all('.ff-compare')) {
    b.addEventListener('click', () => {
      const on = b.getAttribute('aria-pressed') !== 'true';
      for (const x of all('.ff-compare')) x.setAttribute('aria-pressed', String(on));
      for (const t of all('.ff-has-cmp')) t.classList.toggle('ff-cmp-on', on);
    });
  }
  // The long reference tables load only when their section is opened.
  for (const d of all('details.ff-more')) d.addEventListener('toggle', () => { for (const x of all('.ff-lazy', d)) x.hidden = !d.open; });

  // Print every tab, each on its own page.
  window.addEventListener('beforeprint', () => { for (const s of all('.ff-surface')) s.hidden = false; });
  window.addEventListener('afterprint', () => show(active, false));

  // Set the tab now, but read no data yet: the page's sources are still being listed while this script runs.
  // The first check runs when the first data arrives, with a late fallback in case nothing on screen loads any.
  show(active, false, true);
  let started = false;
  dash.onData(() => { if (started) check(); });
  started = true;
  setTimeout(check, 1500);
})();
