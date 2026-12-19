/* Every number the queries do not give directly: shares, changes, per-100 rates and the tables that join two sources. */
(() => {
  const L = window.FF.LIMITS;
  const pct = (a, b, digits = 0) => (b > 0 ? +((100 * a) / b).toFixed(digits) : null);
  const change = (now, before) => (before > 0 ? Math.round((100 * (now - before)) / before) : null);
  const sum = (rows, key) => d3.sum(rows, (r) => Number(r[key]) || 0);
  // Saved Pre-app days inside the chosen range.
  const inRange = (rows) => {
    const since = new Date(Date.now() - (dash.params().days || 30) * 864e5).toISOString().slice(0, 10);
    return rows.filter((r) => String(r.date) > since);
  };
  // Health of a module or page. Too few views, or too few bad clicks, is not enough to judge.
  const friction = (views, dead, rage) => {
    const dead100 = pct(dead, views, 1), rage100 = pct(rage, views, 1);
    if (views < L.low_sample) return 'low';
    if (dead + rage < L.min_clicks) return 'good';
    return dead100 >= L.dead_poor || rage100 >= L.rage_poor ? 'poor' : dead100 >= L.dead_watch || rage100 >= L.rage_watch ? 'watch' : 'good';
  };
  // Worst first: Poor above Watch above Good, then by score. Rows too small to judge go to the end.
  const SEVERITY = {poor: 3000, watch: 2000, good: 1000};
  const rank = (health, score) => (SEVERITY[health] ? SEVERITY[health] + Math.min(999, score || 0) : -1);
  // A share of a total. Under 1% keeps one decimal, so a small share does not read as "0%".
  const share = (a, b) => pct(a, b, b > 0 && a > 0 && a / b < 0.01 ? 1 : 0);
  // A week that started less than 7 days ago is still running.
  const weekDone = (week) => Date.parse(week) + 7 * 864e5 <= Date.now();

  dash.calc('journey_steps', {
    title: 'Journey stages',
    description: 'People at each stage, and each stage as a share of the one before it.',
    inputs: ['journey'],
    fn: (journey) => {
      const j = journey[0];
      if (!j) return [];
      return [
        {step: 'web_visitors', people: j.web_visitors, pct_prev: null, width: 100},
        {step: 'web_engaged', people: j.web_engaged, pct_prev: pct(j.web_engaged, j.web_visitors, 1), width: pct(j.web_engaged, j.web_visitors)},
        {step: 'web_reached_app', people: j.web_reached_app, pct_prev: pct(j.web_reached_app, j.web_visitors, 1), width: pct(j.web_reached_app, j.web_visitors)},
        {step: 'web_got_in', people: j.web_got_in, pct_prev: pct(j.web_got_in, j.web_reached_app), width: pct(j.web_got_in, j.web_visitors)},
        {step: 'app_reached', people: j.app_reached, pct_prev: null, width: 100},
        {step: 'app_got_in', people: j.app_got_in, pct_prev: pct(j.app_got_in, j.app_reached), width: pct(j.app_got_in, j.app_reached)},
        {step: 'app_used_core', people: j.app_used_core, pct_prev: pct(j.app_used_core, j.app_got_in), width: pct(j.app_used_core, j.app_reached)},
        {step: 'app_returned', people: j.app_returned, pct_prev: pct(j.app_returned, j.app_got_in), width: pct(j.app_returned, j.app_reached)},
      ];
    },
  });

  dash.calc('app_summary', {
    title: 'App headline numbers',
    description: 'App counts with their change on the period before, and the shares worked out from them.',
    inputs: ['surface_kpis', 'app_active'],
    fn: (surface_kpis, app_active) => {
      const k = surface_kpis.find((r) => r.surface === 'app');
      if (!k) return [];
      const a = app_active[0] || {};
      return [{
        users: k.users, users_change_pct: change(k.users, k.users_prev),
        sessions: k.sessions, sessions_change_pct: change(k.sessions, k.sessions_prev), views: k.views,
        in_app_users: k.in_app_users, in_app_change_pct: change(k.in_app_users, k.in_app_users_prev),
        gate_pass_pct: pct(k.in_app_users, k.users),
        identified_users: k.identified_users, identified_pct: pct(k.identified_users, k.in_app_users),
        dead_session_pct: pct(k.dead_sessions, k.sessions, 1), rage_session_pct: pct(k.rage_sessions, k.sessions, 1),
        dead_change_pct: change(k.dead_sessions, k.dead_sessions_prev), rage_change_pct: change(k.rage_sessions, k.rage_sessions_prev),
        error_sessions: k.error_sessions, error_change: k.error_sessions - k.error_sessions_prev,
        dau: a.dau, wau: a.wau, mau: a.mau, avg_dau: a.avg_dau, stickiness_pct: a.stickiness_pct,
      }];
    },
  });

  dash.calc('web_summary', {
    title: 'Website headline numbers',
    description: 'Website counts with their change on the period before, bounce rate and average visit length from the channel rows, and conversion shares.',
    inputs: ['surface_kpis', 'web_conv', 'web_channels'],
    fn: (surface_kpis, web_conv, web_channels) => {
      const k = surface_kpis.find((r) => r.surface === 'web');
      const c = web_conv[0];
      if (!k || !c) return [];
      const sessions = sum(web_channels, 'sessions');
      return [{
        users: k.users, users_change_pct: change(k.users, k.users_prev),
        sessions: k.sessions, sessions_change_pct: change(k.sessions, k.sessions_prev), views: k.views,
        bounce_pct: pct(sum(web_channels, 'bounces'), sessions),
        avg_visit_min: sessions > 0 ? +(sum(web_channels, 'duration_sum') / sessions / 60).toFixed(1) : null,
        cta_users: c.cta_users, cta_change_pct: change(c.cta_users, c.cta_users_prev), cta_rate_pct: pct(c.cta_users, k.users, 1),
        checkout_users: c.checkout_users, checkout_change_pct: change(c.checkout_users, c.checkout_users_prev), checkout_rate_pct: pct(c.checkout_users, k.users, 1),
        demos: c.demos, demos_change: c.demos - c.demos_prev, contacts: c.contacts, contacts_change: c.contacts - c.contacts_prev,
        dead_session_pct: pct(k.dead_sessions, k.sessions, 1), rage_session_pct: pct(k.rage_sessions, k.sessions, 1),
        dead_change_pct: change(k.dead_sessions, k.dead_sessions_prev), rage_change_pct: change(k.rage_sessions, k.rage_sessions_prev),
        error_sessions: k.error_sessions, error_change: k.error_sessions - k.error_sessions_prev,
      }];
    },
  });

  dash.calc('app_module_table', {
    title: 'App modules: usage and friction',
    description: 'One row per module: people, share of visits, time on page (only when enough views were timed), people per finished week, dead and rage clicks per 100 views, and the same module in Pre-app.',
    inputs: ['app_modules', 'app_time', 'app_module_weekly', 'clarity_pages'],
    fn: (app_modules, app_time, app_module_weekly, clarity_pages) => {
      const time = new Map(app_time.map((r) => [r.module, r]));
      const weeks = [...new Set(app_module_weekly.map((r) => r.week))].sort().filter(weekDone);
      const byWeek = d3.rollup(app_module_weekly, (v) => v[0].users, (r) => r.module, (r) => r.week);
      const pre = d3.rollup(inRange(clarity_pages), (v) => ({visits: sum(v, 'visits'), dead: sum(v, 'dead_sessions'), rage: sum(v, 'rage_sessions')}), (r) => r.module);
      const preVisits = d3.sum(pre.values(), (p) => p.visits);
      const visits = sum(app_modules, 'sessions');
      return app_modules.filter((r) => r.views > 0).map((r) => {
        const t = time.get(r.module), p = pre.get(r.module);
        const dead100 = pct(r.dead, r.views, 1), rage100 = pct(r.rage, r.views, 1);
        return {
          module: r.module, users: r.users, users_change: r.users - r.users_prev, views: r.views, sessions: r.sessions,
          share_pct: share(r.sessions, visits), median_seconds: t && t.n >= L.time_min ? Math.round(t.median_seconds) : null, time_n: t ? t.n : 0,
          trend: weeks.map((w) => (byWeek.get(r.module) || new Map()).get(w) || 0),
          clicks: r.clicks, dead: r.dead, rage: r.rage, dead_swipe: r.dead_swipe, errors: r.errors,
          dead_per_100: dead100, rage_per_100: rage100,
          dead_session_pct: pct(r.dead_sessions, r.all_sessions), rage_session_pct: pct(r.rage_sessions, r.all_sessions),
          health: friction(r.views, r.dead, r.rage), rank: rank(friction(r.views, r.dead, r.rage), dead100 + rage100),
          pre_visits: p ? p.visits : null, pre_share_pct: p ? share(p.visits, preVisits) : null,
          pre_dead_pct: p ? pct(p.dead, p.visits) : null, pre_rage_pct: p ? pct(p.rage, p.visits) : null,
        };
      });
    },
  });

  dash.calc('app_callouts', {
    title: 'App: most used and most frustrating module',
    description: 'The module past login with the most people, and the one where people get stuck most: worst health first, then the most dead plus rage clicks per 100 views, among modules with enough views to judge.',
    inputs: ['app_module_table'],
    fn: (app_module_table) => {
      const inside = app_module_table.filter((r) => r.module !== 'Gate' && r.module !== 'Other');
      const top = d3.greatest(inside, (r) => r.users);
      const worst = d3.greatest(inside.filter((r) => r.health === 'poor' || r.health === 'watch'), (r) => r.rank);
      if (!top) return [];
      return [{top_module: top.module, top_users: top.users, worst_module: worst ? worst.module : null, worst_health: worst ? worst.health : null,
        worst_rage: worst ? worst.rage_per_100 : null, worst_dead: worst ? worst.dead_per_100 : null}];
    },
  });

  dash.calc('retention_grid', {
    title: 'App weekly retention',
    description: 'For each week people were first active past login: how many they were, and the share active again in each later week. A week that has not finished yet is left empty.',
    inputs: ['app_retention'],
    fn: (app_retention) => {
      const today = Date.now();
      return d3.groups(app_retention, (r) => r.cohort).map(([cohort, rows]) => {
        const size = (rows.find((r) => r.week_n === 0) || {}).users || 0;
        const out = {cohort, size};
        for (let n = 1; n <= 6; n++) {
          const hit = rows.find((r) => r.week_n === n);
          // Week n runs from day 7n to day 7n+7 after the cohort week began. Show it only once it has ended.
          out['w' + n] = Date.parse(cohort) + 7 * (n + 1) * 864e5 > today ? null : pct(hit ? hit.users : 0, size);
        }
        return out;
      });
    },
  });

  dash.calc('web_page_table', {
    title: 'Website pages: traffic, conversion and friction',
    description: 'One row per page: visitors, checkout starts as a share of visitors, scroll depth, and dead and rage clicks per 100 views.',
    inputs: ['web_pages', 'web_scroll'],
    fn: (web_pages, web_scroll) => {
      const scroll = new Map(web_scroll.map((r) => [r.page, r]));
      return web_pages.map((r) => {
        const s = scroll.get(r.page);
        const dead100 = pct(r.dead, r.views, 1), rage100 = pct(r.rage, r.views, 1);
        return {
          page: r.page, visitors: r.visitors, views: r.views, cta_users: r.cta_users, checkout_users: r.checkout_users,
          checkout_rate_pct: pct(r.checkout_users, r.visitors, 1), scroll_pct: s ? s.avg_scroll_pct : null, scroll_n: s ? s.n : 0,
          dead: r.dead, rage: r.rage, dead_swipe: r.dead_swipe, errors: r.errors,
          dead_per_100: dead100, rage_per_100: rage100, health: friction(r.views, r.dead, r.rage), rank: rank(friction(r.views, r.dead, r.rage), dead100 + rage100),
        };
      });
    },
  });

  dash.calc('web_callouts', {
    title: 'Website: page that converts most and page with most friction',
    description: 'The page with the most checkout starts, and the page where visitors get stuck most: worst health first, then the most dead plus rage clicks per 100 views, among pages with enough views to judge.',
    inputs: ['web_page_table'],
    fn: (web_page_table) => {
      const best = d3.greatest(web_page_table, (r) => r.checkout_users);
      const worst = d3.greatest(web_page_table.filter((r) => r.health === 'poor' || r.health === 'watch'), (r) => r.rank);
      if (!best) return [];
      return [{best_page: best.page, best_checkouts: best.checkout_users, best_rate_pct: best.checkout_rate_pct,
        worst_page: worst ? worst.page : null, worst_health: worst ? worst.health : null, worst_dead: worst ? worst.dead_per_100 : null, worst_rage: worst ? worst.rage_per_100 : null}];
    },
  });

  dash.calc('web_channel_table', {
    title: 'Website channels',
    description: 'Per channel: share of visits, bounce rate, average visit length and the share of visits that started checkout.',
    inputs: ['web_channels'],
    fn: (web_channels) => {
      const total = sum(web_channels, 'sessions');
      return web_channels.map((r) => ({
        channel: r.channel, sessions: r.sessions, share_pct: share(r.sessions, total), visitors: r.visitors,
        bounce_pct: pct(r.bounces, r.sessions), avg_visit_min: r.sessions > 0 ? +(r.duration_sum / r.sessions / 60).toFixed(1) : null,
        checkout_sessions: r.checkout_sessions, checkout_rate_pct: pct(r.checkout_sessions, r.sessions, 1),
      }));
    },
  });

  dash.calc('vitals_table', {
    title: 'Page speed, in seconds',
    description: '75th-percentile page speed for each surface as a whole, each module or page, and each device. LCP and FCP are turned from milliseconds into seconds. The Good, Watch or Poor band of each is worked out before rounding.',
    inputs: ['vitals_all', 'vitals', 'vitals_device'],
    fn: (vitals_all, vitals, vitals_device) => {
      // Round for display, but keep more decimals when rounding would carry the number across a band limit,
      // so "4.04 s Poor" never reads as "4 s Poor" beside "over 4 s counts as poor".
      const shown = (metric, raw, digits) => {
        if (raw == null) return null;
        for (let d = digits; d <= digits + 2; d++) if (window.FF.band(metric, +raw.toFixed(d)) === window.FF.band(metric, raw)) return +raw.toFixed(d);
        return raw;
      };
      const row = (r, scope, grp) => ({
        surface: r.surface, scope, grp, n: r.n,
        lcp_s: shown('lcp', r.lcp == null ? null : r.lcp / 1000, 1), inp_ms: shown('inp', r.inp == null ? null : Number(r.inp), 0),
        cls: shown('cls', r.cls == null ? null : Number(r.cls), 2), fcp_s: shown('fcp', r.fcp == null ? null : r.fcp / 1000, 1),
        lcp_band: window.FF.band('lcp', r.lcp == null ? null : r.lcp / 1000), inp_band: window.FF.band('inp', r.inp),
        cls_band: window.FF.band('cls', r.cls == null ? null : Number(r.cls)), fcp_band: window.FF.band('fcp', r.fcp == null ? null : r.fcp / 1000),
      });
      return [...vitals_all.map((r) => row(r, 'all', 'All')), ...vitals.map((r) => row(r, 'part', r.grp)), ...vitals_device.map((r) => row(r, 'device', r.device))];
    },
  });

  // ---------- Pre-app (Microsoft Clarity, saved once a day) ----------
  dash.calc('pre_daily', {
    title: 'Pre-app days in range',
    description: 'The saved Pre-app days inside the chosen range, oldest first, with the share of sessions that hit a dead click.',
    inputs: ['clarity_days'],
    fn: (clarity_days) => d3.sort(inRange(clarity_days), (r) => r.date).map((r) => ({
      date: r.date, sessions: r.sessions, users: r.users, dead_pct: pct(r.dead_sessions, r.sessions, 1), rage_pct: pct(r.rage_sessions, r.sessions, 1),
    })),
  });

  dash.calc('pre_summary', {
    title: 'Pre-app headline numbers',
    description: 'Totals and averages over the saved Pre-app days in range. Users are an average per day, because Clarity only gives a daily count that cannot be added up.',
    inputs: ['clarity_days'],
    fn: (clarity_days) => {
      const days = d3.sort(inRange(clarity_days), (r) => r.date);
      if (!days.length) return [];
      const sessions = sum(days, 'sessions');
      const share = (key) => pct(sum(days, key), sessions, 1);
      const dead = share('dead_sessions');
      return [{
        dead_health: dead >= L.pre_dead_poor ? 'poor' : dead >= L.pre_dead_watch ? 'watch' : 'good',
        days_saved: days.length, first_date: days[0].date, latest_date: days[days.length - 1].date,
        sessions, bot_sessions: sum(days, 'bot_sessions'), avg_users: Math.round(d3.mean(days, (r) => r.users)),
        pages_per_session: +d3.mean(days, (r) => r.pages_per_session).toFixed(1), active_seconds: Math.round(d3.mean(days, (r) => r.active_time)),
        scroll_depth: Math.round(d3.mean(days, (r) => r.scroll_depth)),
        dead_pct: share('dead_sessions'), rage_pct: share('rage_sessions'), quickback_pct: share('quickback_sessions'),
        scroll_pct: share('scroll_sessions'), errclick_pct: share('errclick_sessions'), jserr_pct: share('jserr_sessions'),
        dead_count: sum(days, 'dead_count'), rage_count: sum(days, 'rage_count'),
      }];
    },
  });

  dash.calc('pre_module_table', {
    title: 'Pre-app modules: usage and friction',
    description: 'One row per module over the saved days in range: screen visits, share of screen visits, and the share of visits with each kind of friction. A visit is one session on one screen, so a session that opens three screens counts three times.',
    inputs: ['clarity_pages'],
    fn: (clarity_pages) => {
      const rows = inRange(clarity_pages);
      const total = sum(rows, 'visits');
      return d3.sort(d3.rollups(rows, (v) => {
        const visits = sum(v, 'visits');
        const dead = pct(sum(v, 'dead_sessions'), visits);
        return {
          visits, share_pct: share(visits, total), screens: d3.max(v, (r) => r.screens), active_seconds: Math.round(d3.mean(v, (r) => r.active_avg)),
          dead_pct: dead, rage_pct: pct(sum(v, 'rage_sessions'), visits), quickback_pct: pct(sum(v, 'quickback_sessions'), visits),
          errclick_pct: pct(sum(v, 'errclick_sessions'), visits), jserr_pct: pct(sum(v, 'jserr_sessions'), visits), dead_count: sum(v, 'dead_count'),
          health: visits < L.pre_low_sample ? 'low' : dead >= L.pre_dead_poor ? 'poor' : dead >= L.pre_dead_watch ? 'watch' : 'good',
          rank: rank(visits < L.pre_low_sample ? 'low' : dead >= L.pre_dead_poor ? 'poor' : dead >= L.pre_dead_watch ? 'watch' : 'good', dead),
        };
      }, (r) => r.module).map(([module, v]) => ({module, ...v})), (r) => -r.visits);
    },
  });

  dash.calc('pre_callouts', {
    title: 'Pre-app: most used and most frustrating module',
    description: 'The module with the most visits, and the one with the highest share of visits hitting a dead click among modules with enough visits to judge.',
    inputs: ['pre_module_table'],
    fn: (pre_module_table) => {
      const top = d3.greatest(pre_module_table, (r) => r.visits);
      const worst = d3.greatest(pre_module_table.filter((r) => r.health === 'poor' || r.health === 'watch'), (r) => r.dead_pct);
      if (!top) return [];
      return [{top_module: top.module, top_share_pct: top.share_pct, worst_module: worst ? worst.module : null, worst_health: worst ? worst.health : null, worst_dead_pct: worst ? worst.dead_pct : null}];
    },
  });

  dash.calc('pre_path_table', {
    title: 'Pre-app busiest screens',
    description: 'The busiest screens over the saved days in range, from each day’s top 12, with the share of visits that hit a dead click, a rage click or a quick back.',
    inputs: ['clarity_paths'],
    fn: (clarity_paths) => d3.sort(d3.rollups(inRange(clarity_paths), (v) => {
      const visits = sum(v, 'visits');
      return {module: v[0].module, visits, dead_pct: pct(sum(v, 'dead_sessions'), visits), rage_pct: pct(sum(v, 'rage_sessions'), visits), quickback_pct: pct(sum(v, 'quickback_sessions'), visits)};
    }, (r) => r.path).map(([path, v]) => ({path, ...v})), (r) => -r.visits).slice(0, 12),
  });

  dash.calc('pre_breakdown', {
    title: 'Pre-app sessions by browser, system, country and referrer',
    description: 'Sessions over the saved days in range, from each day’s top six of each kind.',
    inputs: ['clarity_breakdowns'],
    fn: (clarity_breakdowns) => d3.rollups(inRange(clarity_breakdowns), (v) => sum(v, 'sessions'), (r) => r.kind, (r) => r.name)
      .flatMap(([kind, names]) => names.map(([name, sessions]) => ({kind, name, sessions}))),
  });
})();
