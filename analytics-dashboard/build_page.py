"""Writes page/index.html. The page's fixed words live here once; the scripts only fill the marked blanks."""
import html, os

def esc(s): return html.escape(s, quote=True)
def mark(src, field, where=None):
    return f'data-source="{src}" data-field="{field}" ' + (f'data-where="{esc(where)}"' if where else 'data-row="0"')
def num(src, field, fmt='int', where=None):
    return f'<span class="dash-skeleton" data-draw="num" data-fmt="{fmt}" {mark(src, field, where)}>—</span>'
def delta(src, field, good='up', fmt='signedpct', where=None):
    g = f' data-good="{good}"' if good else ''
    return f'<span class="dash-skeleton" data-draw="delta" data-fmt="{fmt}"{g} {mark(src, field, where)}>—</span>'
def band(metric, src, field, where):
    return f'<span class="ff-tag ff-tag-low" data-draw="band" data-metric="{metric}" {mark(src, field, where)}>—</span>'
def ref(name, fmt=''):
    return f'<span data-draw="ref" data-ref="{name}" data-fmt="{fmt}">—</span>'
PERIOD = '<span data-draw="period">—</span>'

def kpi(id, label, value, sub=''):
    return (f'<div class="ff-card ff-kpi" id="{id}" data-embeddable><span class="ff-kpi-label">{label}</span>'
            f'<span class="ff-kpi-num">{value}</span><span class="ff-kpi-sub">{sub}</span></div>')
def vs(src, field, good='up', fmt='signedpct'):
    return f'{delta(src, field, good, fmt)} on the {PERIOD} before'

def table(id, source, key, cols, filt=None, sort=None, limit=None, empty='Nothing in this period.', cmp=False, prio=None):
    a = [f'class="ff-table{" ff-has-cmp" if cmp else ""}"', f'id="{id}"', f'data-source="{source}"', f'data-row-key="{key}"', f'data-empty="{esc(empty)}"']
    if filt: a.append(f'data-filter="{esc(filt)}"')
    if sort: a.append(f'data-sort="{sort}"')
    if limit: a.append(f'data-limit="{limit}"')
    if prio: a.append(f'data-fetchpriority="{prio}"')
    ths = []
    for label, field, o in cols:
        t = []
        if field: t.append(f'data-field="{field}"')
        if o.get('cls'): t.append(f'class="{o["cls"]}"')
        for k in ('fmt', 'cell', 'metric', 'good'):
            if o.get(k): t.append(f'data-{k}="{o[k]}"')
        ths.append(f'<th {" ".join(t)}>{label}</th>')
    return f'<div class="ff-scroll"><table {" ".join(a)}><thead><tr>{"".join(ths)}</tr></thead><tbody data-draw="rows"></tbody></table></div>'
N = {'cls': 'ff-num'}
def col(label, field, **o): return (label, field, o)
def numc(label, field, **o): return (label, field, {'cls': 'ff-num', **o})
def cmpc(label, field, **o): return (label, field, {'cls': 'ff-num ff-cmp', **o})

def chart(id, title, note, keys, source, x, y, label, kind='line', filt=None, step=None, empty='Nothing in this period.', keybox=False, fill=False):
    k = ''.join(f'<span class="{"ff-key-box" if keybox else "ff-key-line"}{" ff-key-2" if i else ""}">{t}</span>' for i, t in enumerate(keys))
    a = f'data-source="{source}" data-x="{x}" data-y="{y}" data-kind="{kind}" data-label="{esc(label)}" data-empty="{esc(empty)}"'
    if filt: a += f' data-filter="{esc(filt)}"'
    if step: a += f' data-step="{step}"'
    if fill: a += ' data-fill="zero"'
    return (f'<div class="ff-card" id="{id}" data-embeddable><h3 class="ff-h3">{title}</h3><p class="ff-note">{note}</p>'
            f'<div class="ff-keys">{k}</div><div class="ff-chart" data-draw="chart" {a}></div></div>')
def bars(id, title, source, label, value, filt=None, limit=6, empty='Nothing in this period.'):
    a = f'data-source="{source}" data-label="{label}" data-value="{value}" data-limit="{limit}" data-empty="{esc(empty)}"'
    if filt: a += f' data-filter="{esc(filt)}"'
    return f'<div class="ff-card" id="{id}"><h3 class="ff-h3">{title}</h3><div class="ff-bars" data-draw="barlist" {a}></div></div>'
def attn(when, body, level='poor', health=None, field='worst_health', speed=None):
    word = {'poor': 'Poor', 'watch': 'Watch'}[level]
    if speed: tag = band(speed[0], 'vitals_table', speed[1], f'surface={speed[2]}&scope=all')
    elif health: tag = f'<span class="ff-tag ff-tag-low" data-draw="health" {mark(health, field)}>—</span>'
    else: tag = f'<span class="ff-tag ff-tag-{level}">{word}</span>'
    return f'<li class="ff-attn-item" data-when="{when}" hidden>{tag}<span>{body}</span></li>'
def sec(id, title, note, body):
    return f'<div class="ff-sec" id="{id}"><div class="ff-sec-head"><h2 class="ff-h2">{title}</h2></div><p class="ff-note">{note}</p>{body}</div>'
def step(lane, label, stepid, sub, goto):
    return (f'<button type="button" class="ff-step" data-goto="{goto}"><span class="ff-step-lane">{lane}</span><span class="ff-step-label">{label}</span>'
            f'<span class="ff-step-num">{num("journey_steps", "people", where="step=" + stepid)}</span>'
            f'<span class="ff-track"><span class="ff-meter" data-step="{stepid}"></span></span><span class="ff-step-sub">{sub}</span></button>')
def share(stepid, of): return f'{num("journey_steps", "pct_prev", "pct", "step=" + stepid)} of {of}'

A, W, P = 'app_summary', 'web_summary', 'pre_summary'
def speed_block(surface, part_word, prefix):
    w = f'surface={surface}&scope=all'
    cards = ''.join([
        kpi(f'{prefix}-lcp', 'Main content shows in (LCP)', num('vitals_table', 'lcp_s', 's', w), f'{band("lcp", "vitals_table", "lcp_s", w)} Good is {ref("lcp_good", "s")} or less'),
        kpi(f'{prefix}-inp', 'A click responds in (INP)', num('vitals_table', 'inp_ms', 'ms', w), f'{band("inp", "vitals_table", "inp_ms", w)} Good is {ref("inp_good", "ms")} or less'),
        kpi(f'{prefix}-cls', 'Layout jumps while loading (CLS)', num('vitals_table', 'cls', '', w), f'{band("cls", "vitals_table", "cls", w)} Good is {ref("cls_good")} or less'),
        kpi(f'{prefix}-fcp', 'First thing shows in (FCP)', num('vitals_table', 'fcp_s', 's', w), f'{band("fcp", "vitals_table", "fcp_s", w)} Good is {ref("fcp_good", "s")} or less'),
        kpi(f'{prefix}-errors', 'Visits with a real error', num(A if surface == 'app' else W, 'error_sessions'), vs(A if surface == 'app' else W, 'error_change', 'down', 'signed')),
    ])
    vcols = lambda first: [col(first, 'grp', cls='ff-first'), numc('Page loads measured', 'n', cell='samples'), numc('LCP', 'lcp_s', fmt='s', cell='band', metric='lcp'),
                           numc('INP', 'inp_ms', fmt='ms', cell='band', metric='inp'), numc('CLS', 'cls', cell='band', metric='cls'), numc('FCP', 'fcp_s', fmt='s', cell='band', metric='fcp')]
    return (f'<div class="ff-grid">{cards}</div>'
            f'<div class="ff-card" id="{prefix}-speed-parts"><h3 class="ff-h3">Page speed per {part_word}</h3><p class="ff-note">Three out of four page loads are at least this fast. A row marked Low sample has fewer than {ref("low_sample")} measured loads, so read it as a direction only.</p>'
            + table(f'{prefix}-speed-table', 'vitals_table', 'surface,scope,grp', vcols(part_word.capitalize()), filt=f'surface={surface}&scope=part', limit=20, empty='No page loads were measured in this period.') + '</div>'
            f'<div class="ff-card" id="{prefix}-speed-device"><h3 class="ff-h3">Page speed per device</h3>'
            + table(f'{prefix}-device-table', 'vitals_table', 'surface,scope,grp', vcols('Device'), filt=f'surface={surface}&scope=device', empty='No page loads were measured in this period.') + '</div>'
            f'<div class="ff-card" id="{prefix}-error-list"><h3 class="ff-h3">Errors people ran into</h3><p class="ff-note">The analytics tool’s own timeouts and cancelled requests are left out, because nobody using the product sees them.</p>'
            + table(f'{prefix}-errors-table', 'errors', 'surface,type,message', [col('Kind', 'type', cls='ff-first'), col('Message', 'message', cls='ff-wrap'), col('Where', 'place'),
                    numc('Times', 'occurrences'), numc('People', 'users'), numc('Last seen', 'last_seen', fmt='day')], filt=f'surface={surface}', empty='No real errors in this period.') + '</div>')

# ---------------- App ----------------
app = f'''
<section class="ff-surface" id="app" role="tabpanel" aria-labelledby="tab-app" data-fetchpriority="high">
<p class="ff-say">In the last {PERIOD}, {num(A, "users")} people reached the app and {num(A, "in_app_users")} of them got past login ({num(A, "gate_pass_pct", "pct")}). The most used module was <b data-draw="num" data-fmt="" {mark("app_callouts", "top_module")}>—</b> with {num("app_callouts", "top_users")} people. <span data-when="app_worst" hidden><b data-draw="num" data-fmt="" {mark("app_callouts", "worst_module")}>—</b> is where people got stuck most (per 100 views, dead clicks: {num("app_callouts", "worst_dead")}, rage clicks: {num("app_callouts", "worst_rage")}).</span></p>
<div class="ff-sub" id="app-attention"><h3 class="ff-h3">What needs attention</h3>
<ul class="ff-attn">
{attn("app_lcp", f'Pages are slow to show. One in four loads takes {num("vitals_table", "lcp_s", "s", "surface=app&scope=all")} or longer to show the main content. Good is {ref("lcp_good", "s")} or less, and over {ref("lcp_poor", "s")} counts as poor.', speed=("lcp", "lcp_s", "app"))}
{attn("app_cls", f'The layout jumps while pages load. The score is {num("vitals_table", "cls", "", "surface=app&scope=all")}. Good is {ref("cls_good")} or less, and over {ref("cls_poor")} counts as poor.', speed=("cls", "cls", "app"))}
{attn("app_inp", f'Clicks are slow to respond: one in four takes {num("vitals_table", "inp_ms", "ms", "surface=app&scope=all")} or longer. Good is {ref("inp_good", "ms")} or less, and over {ref("inp_poor", "ms")} counts as poor.', speed=("inp", "inp_ms", "app"))}
{attn("app_worst", f'<b data-draw="num" data-fmt="" {mark("app_callouts", "worst_module")}>—</b> is where people get stuck most. Per 100 views, dead clicks: {num("app_callouts", "worst_dead")}, rage clicks: {num("app_callouts", "worst_rage")}.', health="app_callouts")}
{attn("app_gate", f'Only {num(A, "gate_pass_pct", "pct")} of the people who reach the app get past login or sign-up.', 'watch')}
{attn("app_identified", f'Only {num(A, "identified_users")} of {num(A, "in_app_users")} people past login are known by email, so the numbers per person are shaky. Retention is the first to suffer.', 'watch')}
<li class="ff-attn-item" data-when="none" hidden><span class="ff-tag ff-tag-good">Good</span><span>Nothing is past its limit in this period.</span></li>
</ul></div>
''' + sec('app-usage', 'Usage and retention', 'A person is counted once however many times they come. “Past login” leaves out people who only saw the login, sign-up or payment pages.', f'''
<div class="ff-grid">
{kpi("app-kpi-users", "Reached the app", num(A, "users"), vs(A, "users_change_pct"))}
{kpi("app-kpi-in", "Got past login", num(A, "in_app_users"), vs(A, "in_app_change_pct"))}
{kpi("app-kpi-sessions", "Visits", num(A, "sessions"), vs(A, "sessions_change_pct"))}
{kpi("app-kpi-active", "Active past login, last 30 days", num(A, "mau"), f'{num(A, "wau")} in the last 7 days, {num(A, "dau")} in the last day. Always 30 days, whatever the range')}
{kpi("app-kpi-sticky", "Come back day after day", num(A, "stickiness_pct", "pct"), f'An average day has {num(A, "avg_dau", "")} of those 30-day people. Always 30 days')}
{kpi("app-kpi-known", "Known by email", num(A, "identified_pct", "pct"), f'{num(A, "identified_users")} of {num(A, "in_app_users")} people past login')}
</div>
<div class="ff-two">
{chart("app-daily", "People per day", "A day with nobody shows as zero.", ["Got past login", "Reached the app, login pages included"], "app_daily", "day", "active_users,all_users", "People in the app per day", fill=True)}
{chart("app-weekly", "New and returning people per week", "Past login only, last 12 weeks. Returning means seen in an earlier week in the last 180 days. The last bar is the week still running, so it is not final.", ["Returning", "New that week"], "app_weekly", "week", "returning,new_users", "New and returning people in the app per week", kind="stack", keybox=True)}
</div>
<div class="ff-card" id="app-retention" data-embeddable><h3 class="ff-h3">Do people come back?</h3><p class="ff-note">Each row is the people who were first active in that week. Each cell is the share of them active again that many weeks later. An empty cell is a week that has not finished yet.</p>
{table("app-retention-table", "retention_grid", "cohort", [col("First active in the week of", "cohort", fmt="day", cls="ff-first"), numc("People", "size")] + [(f"+{n} wk", f"w{n}", {"cls": "ff-heat", "fmt": "pct", "cell": "heat"}) for n in range(1, 7)], empty="Nobody was active past login in the last 8 weeks.")}
</div>
<div class="ff-two">
{bars("app-devices", "People by device", "tech", "device", "users", "surface=app")}
{bars("app-countries", "People by country", "geo", "country", "users", "surface=app", 8)}
</div>''') + sec('app-modules', 'Module-wise usage', 'A module is the first part of the address, so /genie/… is Genie. The app sends no events for actions yet, so this is where people went, not what they did there.', f'''
<div class="ff-bar"><p class="ff-note">Gate is the login, sign-up, payment and onboarding pages together.</p><button type="button" class="ff-btn ff-compare" aria-pressed="false">Compare with Pre-app</button></div>
<div class="ff-card" id="app-module-usage">
{table("app-modules-table", "app_module_table", "module", [col("Module", "module", cls="ff-first"), numc("People", "users", cell="bar"), numc("Change", "users_change", fmt="signed", cell="delta"), numc("Views", "views"),
   numc("Share of visits", "share_pct", fmt="pct"), numc("Time on a page", "median_seconds", fmt="s"), numc("Views timed", "time_n"), col("People per week, finished weeks", "trend", cell="spark"),
   cmpc("Pre-app share of screen visits", "pre_share_pct", fmt="pct"), cmpc("Pre-app screen visits", "pre_visits")], cmp=True, empty="No module was opened in this period.")}
<p class="ff-note">Time on a page is the middle value. It shows only when at least {ref("time_min")} views were timed, and pages left open for more than {ref("long_view_minutes")} minutes are not counted. Change is people against the {PERIOD} before. Pre-app columns cover the saved Pre-app days in the same range. Pre-app counts a session once for every screen it opens, so its share is not like-for-like with the app’s share of visits.</p>
</div>''') + sec('app-ux', 'UX health per module', f'A dead click is a click that does nothing. A rage click is the same spot clicked again and again. Health is Poor from {ref("dead_poor")} dead clicks or {ref("rage_poor")} rage clicks per 100 views, and Watch from {ref("dead_watch")} or {ref("rage_watch")}. A module or page with fewer than {ref("min_clicks")} such clicks is left as Good. These limits are this page’s own, not a standard.', f'''
<div class="ff-grid">
{kpi("app-kpi-dead", "Visits with a dead click", num(A, "dead_session_pct", "pct"), f'Such visits: {vs(A, "dead_change_pct", "down")}')}
{kpi("app-kpi-rage", "Visits with a rage click", num(A, "rage_session_pct", "pct"), f'Such visits: {vs(A, "rage_change_pct", "down")}')}
</div>
<div class="ff-bar"><p class="ff-note">Worst first. Rows too small to judge are at the end.</p><button type="button" class="ff-btn ff-compare" aria-pressed="false">Compare with Pre-app</button></div>
<div class="ff-card" id="app-module-ux">
{table("app-ux-table", "app_module_table", "module", [col("Module", "module", cls="ff-first"), col("Health", "health", cell="tag"), numc("Views", "views"), numc("Dead clicks per 100 views", "dead_per_100", cell="bar"),
   numc("Rage clicks per 100 views", "rage_per_100", cell="bar"), numc("Visits with a dead click", "dead_session_pct", fmt="pct"), numc("Visits with a rage click", "rage_session_pct", fmt="pct"),
   numc("Dead swipes", "dead_swipe"), numc("Errors", "errors"), cmpc("Pre-app screen visits with a dead click", "pre_dead_pct", fmt="pct"), cmpc("Pre-app screen visits with a rage click", "pre_rage_pct", fmt="pct")],
   sort="-rank", cmp=True, empty="No module was opened in this period.")}
</div>''') + sec('app-speed', 'Errors and page speed', 'Speed is measured in the browsers of real visitors. Each number is the 75th percentile: three out of four page loads are at least this fast. The bands are Google’s Core Web Vitals.', speed_block('app', 'module', 'app')) + '</section>'

# ---------------- Website ----------------
web = f'''
<section class="ff-surface" id="website" role="tabpanel" aria-labelledby="tab-website" hidden>
<p class="ff-say">In the last {PERIOD}, {num(W, "users")} people visited the website. {num(W, "checkout_users")} of them started checkout ({num(W, "checkout_rate_pct", "pct")} of visitors) and {num(W, "demos")} demos were booked. <span data-when="web_best" hidden><b data-draw="num" data-fmt="" {mark("web_callouts", "best_page")}>—</b> started the most checkouts: {num("web_callouts", "best_checkouts")}.</span></p>
<div class="ff-sub" id="website-attention"><h3 class="ff-h3">What needs attention</h3>
<ul class="ff-attn">
{attn("web_checkout_drop", f'Checkout starts are {delta(W, "checkout_change_pct", "up")} on the {PERIOD} before.')}
{attn("web_worst", f'<b data-draw="num" data-fmt="" {mark("web_callouts", "worst_page")}>—</b> is where visitors get stuck most. Per 100 views, dead clicks: {num("web_callouts", "worst_dead")}, rage clicks: {num("web_callouts", "worst_rage")}.', health="web_callouts")}
{attn("web_lcp", f'Pages are slow to show. One in four loads takes {num("vitals_table", "lcp_s", "s", "surface=web&scope=all")} or longer to show the main content. Good is {ref("lcp_good", "s")} or less, and over {ref("lcp_poor", "s")} counts as poor.', speed=("lcp", "lcp_s", "web"))}
{attn("web_inp", f'Clicks are slow to respond: one in four takes {num("vitals_table", "inp_ms", "ms", "surface=web&scope=all")} or longer. Good is {ref("inp_good", "ms")} or less, and over {ref("inp_poor", "ms")} counts as poor.', speed=("inp", "inp_ms", "web"))}
{attn("web_cls", f'The layout jumps while pages load. The score is {num("vitals_table", "cls", "", "surface=web&scope=all")}. Good is {ref("cls_good")} or less, and over {ref("cls_poor")} counts as poor.', speed=("cls", "cls", "web"))}
<li class="ff-attn-item" data-when="none" hidden><span class="ff-tag ff-tag-good">Good</span><span>Nothing is past its limit in this period.</span></li>
</ul></div>
''' + sec('website-usage', 'Traffic and conversion', 'The website has no login, so usage here means who came, from where, and whether they took a step towards buying.', f'''
<div class="ff-grid">
{kpi("web-kpi-users", "Visitors", num(W, "users"), vs(W, "users_change_pct"))}
{kpi("web-kpi-sessions", "Visits", num(W, "sessions"), vs(W, "sessions_change_pct"))}
{kpi("web-kpi-bounce", "Left after one page", num(W, "bounce_pct", "pct"), "Bounce rate, all channels")}
{kpi("web-kpi-time", "Average visit", num(W, "avg_visit_min", "min"), "All channels")}
{kpi("web-kpi-cta", "Clicked a call to action", num(W, "cta_users"), vs(W, "cta_change_pct"))}
{kpi("web-kpi-checkout", "Started checkout", num(W, "checkout_users"), vs(W, "checkout_change_pct"))}
{kpi("web-kpi-demos", "Demos booked", num(W, "demos"), vs(W, "demos_change", "up", "signed"))}
{kpi("web-kpi-contact", "Contact forms sent", num(W, "contacts"), vs(W, "contacts_change", "up", "signed"))}
</div>
{chart("web-daily", "Visitors per day", "A day with nobody shows as zero.", ["Visitors", "Visits"], "web_daily", "day", "visitors,sessions", "Website visitors and visits per day", fill=True)}
<div class="ff-card" id="web-channels"><h3 class="ff-h3">Where visits come from</h3><p class="ff-note">Checkout rate is the share of a channel’s visits that started checkout.</p>
{table("web-channels-table", "web_channel_table", "channel", [col("Channel", "channel", cls="ff-first"), numc("Visits", "sessions", cell="bar"), numc("Share", "share_pct", fmt="pct"), numc("Left after one page", "bounce_pct", fmt="pct"),
   numc("Average visit", "avg_visit_min", fmt="min"), numc("Checkout starts", "checkout_sessions"), numc("Checkout rate", "checkout_rate_pct", fmt="pct")], empty="No visits in this period.")}
</div>
<div class="ff-two">
{bars("web-devices", "Visitors by device", "tech", "device", "users", "surface=web")}
{bars("web-countries", "Visitors by country", "geo", "country", "users", "surface=web", 8)}
</div>''') + sec('website-modules', 'Page-wise usage', 'A page is the first part of the address, so every post under /blog/… counts as blog. The 30 busiest are listed.', f'''
<div class="ff-card" id="web-page-usage">
{table("web-pages-table", "web_page_table", "page", [col("Page", "page", cls="ff-first"), numc("Visitors", "visitors", cell="bar"), numc("Views", "views"), numc("Clicked a call to action", "cta_users"),
   numc("Started checkout", "checkout_users"), numc("Checkout rate", "checkout_rate_pct", fmt="pct"), numc("Scrolled down", "scroll_pct", fmt="pct")], empty="No pages were viewed in this period.")}
<p class="ff-note">Scrolled down is how far down the page people got on average before leaving. Call-to-action clicks are only tracked on some pages, so a zero can mean not tracked.</p>
</div>''') + sec('website-ux', 'UX health per page', f'A dead click is a click that does nothing. A rage click is the same spot clicked again and again. Health is Poor from {ref("dead_poor")} dead clicks or {ref("rage_poor")} rage clicks per 100 views, and Watch from {ref("dead_watch")} or {ref("rage_watch")}. A module or page with fewer than {ref("min_clicks")} such clicks is left as Good. These limits are this page’s own, not a standard.', f'''
<div class="ff-grid">
{kpi("web-kpi-dead", "Visits with a dead click", num(W, "dead_session_pct", "pct"), f'Such visits: {vs(W, "dead_change_pct", "down")}')}
{kpi("web-kpi-rage", "Visits with a rage click", num(W, "rage_session_pct", "pct"), f'Such visits: {vs(W, "rage_change_pct", "down")}')}
</div>
<div class="ff-card" id="web-page-ux"><p class="ff-note">Worst first. Rows too small to judge are at the end.</p>
{table("web-ux-table", "web_page_table", "page", [col("Page", "page", cls="ff-first"), col("Health", "health", cell="tag"), numc("Views", "views"), numc("Dead clicks per 100 views", "dead_per_100", cell="bar"),
   numc("Rage clicks per 100 views", "rage_per_100", cell="bar"), numc("Dead swipes", "dead_swipe"), numc("Errors", "errors")], sort="-rank", empty="No pages were viewed in this period.")}
</div>''') + sec('website-speed', 'Errors and page speed', 'Speed is measured in the browsers of real visitors. Each number is the 75th percentile: three out of four page loads are at least this fast. The bands are Google’s Core Web Vitals.', speed_block('web', 'page', 'web')) + '</section>'

# ---------------- Pre-app ----------------
def pshare(field): return num(P, field, 'pct')
pre = f'''
<section class="ff-surface" id="preapp" role="tabpanel" aria-labelledby="tab-preapp" hidden>
<p class="ff-say">Pre-app is the same product on its own environment, with its own users. It is tracked in Microsoft Clarity, not PostHog, and Clarity only hands over the last day, so this page saves one day every night and the history grows from the first save.</p>
<div class="ff-banner" id="preapp-empty" data-when="pre_empty" hidden><h3 class="ff-h3">No Pre-app day has been saved yet</h3><p class="ff-note">The nightly save runs at 23:41 India time. The first numbers show here after it has run once.</p></div>
<div class="ff-banner" id="preapp-error" data-when="pre_error" hidden><h3 class="ff-h3">The saved Pre-app days did not load</h3><p class="ff-note">Use Sources to see why, then load the page again.</p></div>
<div class="ff-banner" id="preapp-range-empty" data-when="pre_range_empty" hidden><h3 class="ff-h3">No saved Pre-app day falls in this range</h3><p class="ff-note">Pick a longer range above to see the days that are saved.</p></div>
<div class="ff-surface-body" id="preapp-body" data-when="pre_some" hidden>
<p class="ff-say">On the days saved in the last {PERIOD} (days saved: {num(P, "days_saved")}), Pre-app had {num(P, "sessions")} sessions from about {num(P, "avg_users")} people a day. {pshare("dead_pct")} of sessions hit a dead click. <b data-draw="num" data-fmt="" {mark("pre_callouts", "top_module")}>—</b> takes {num("pre_callouts", "top_share_pct", "pct")} of all visits.</p>
<p class="ff-sync">Saved days run from {num(P, "first_date", "day")} to {num(P, "latest_date", "day")}. Last save: <span data-draw="num" data-fmt="datetime" {mark("clarity_sync", "at")}>—</span>, <span data-draw="num" data-fmt="" {mark("clarity_sync", "message")}>—</span>.</p>
<div class="ff-sub" id="preapp-attention"><h3 class="ff-h3">What needs attention</h3>
<ul class="ff-attn">
{attn("pre_dead", f'{pshare("dead_pct")} of sessions hit a click that did nothing. Watch starts at {ref("pre_dead_watch")}% and Poor at {ref("pre_dead_poor")}%.', health=P, field="dead_health")}
{attn("pre_worst", f'<b data-draw="num" data-fmt="" {mark("pre_callouts", "worst_module")}>—</b> is the worst module: {num("pre_callouts", "worst_dead_pct", "pct")} of its visits hit a dead click.', health="pre_callouts")}
{attn("pre_quickback", f'{pshare("quickback_pct")} of sessions opened a screen and went straight back, which usually means it was not what they expected.', 'watch')}
{attn("pre_rage", f'{pshare("rage_pct")} of sessions had a rage click.', 'watch')}
{attn("pre_short", f'Days saved so far: {num(P, "days_saved")}. One unusual day moves every number here, so read this tab as a direction until {ref("history_short")} days are saved.', 'watch')}
<li class="ff-attn-item" data-when="none" hidden><span class="ff-tag ff-tag-good">Good</span><span>Nothing is past its limit in this period.</span></li>
</ul></div>
''' + sec('preapp-usage', 'Usage and retention', 'Clarity counts people per day and those counts cannot be added up across days, so people are shown as an average per day. It gives no retention numbers at all.', f'''
<div class="ff-grid">
{kpi("pre-kpi-sessions", "Sessions", num(P, "sessions"), f'Days saved: {num(P, "days_saved")}')}
{kpi("pre-kpi-users", "People per day", num(P, "avg_users"), "Average of the saved days")}
{kpi("pre-kpi-pages", "Screens per session", num(P, "pages_per_session", ""), "Average of the saved days")}
{kpi("pre-kpi-active", "Active time per session", num(P, "active_seconds", "s"), "Time spent clicking, typing or scrolling")}
{kpi("pre-kpi-bots", "Bot sessions left out", num(P, "bot_sessions"), "Clarity removes these itself")}
</div>
{chart("pre-daily", "Sessions and people per day", "One point for each saved day.", ["Sessions", "People"], "pre_daily", "date", "sessions,users", "Pre-app sessions and people per saved day", empty="No saved day in this range.")}
<div class="ff-two">
{bars("pre-os", "Sessions by system", "pre_breakdown", "name", "sessions", "kind=os")}
{bars("pre-browser", "Sessions by browser", "pre_breakdown", "name", "sessions", "kind=browser")}
{bars("pre-country", "Sessions by country", "pre_breakdown", "name", "sessions", "kind=country")}
</div>''') + sec('preapp-modules', 'Module-wise usage', 'The same module names as the App tab, read from the first part of the address. A visit is one session on one screen, so a session that opens three screens counts three times.', f'''
<div class="ff-card" id="pre-module-usage">
{table("pre-modules-table", "pre_module_table", "module", [col("Module", "module", cls="ff-first"), numc("Screen visits", "visits", cell="bar"), numc("Share of screen visits", "share_pct", fmt="pct"), numc("Screens used", "screens"),
   numc("Active time on a screen", "active_seconds", fmt="s")], empty="No saved day in this range.")}
</div>
<div class="ff-card" id="pre-screens"><h3 class="ff-h3">Busiest screens</h3>
{table("pre-paths-table", "pre_path_table", "path", [col("Screen", "path", cls="ff-wrap"), col("Module", "module"), numc("Visits", "visits", cell="bar"), numc("With a dead click", "dead_pct", fmt="pct"),
   numc("With a rage click", "rage_pct", fmt="pct"), numc("With a quick back", "quickback_pct", fmt="pct")], empty="No saved day in this range.")}
</div>''') + sec('preapp-ux', 'UX health per module', f'Shares are of sessions, not of clicks. A quick back is opening a screen and leaving it straight away. Health is Poor when {ref("pre_dead_poor")}% or more of a module’s visits hit a dead click, and Watch from {ref("pre_dead_watch")}%. These limits are this page’s own.', f'''
<div class="ff-grid">
{kpi("pre-kpi-dead", "Sessions with a dead click", pshare("dead_pct"), f'{num(P, "dead_count")} dead clicks in all')}
{kpi("pre-kpi-rage", "Sessions with a rage click", pshare("rage_pct"), f'{num(P, "rage_count")} rage clicks in all')}
{kpi("pre-kpi-back", "Sessions with a quick back", pshare("quickback_pct"), "Opened a screen and left at once")}
{kpi("pre-kpi-scroll", "Sessions with heavy scrolling", pshare("scroll_pct"), "Scrolled far more than the screen needs")}
</div>
<div class="ff-card" id="pre-module-ux"><p class="ff-note">Worst first. Rows too small to judge are at the end.</p>
{table("pre-ux-table", "pre_module_table", "module", [col("Module", "module", cls="ff-first"), col("Health", "health", cell="tag"), numc("Visits", "visits"), numc("With a dead click", "dead_pct", fmt="pct", cell="bar"),
   numc("With a rage click", "rage_pct", fmt="pct"), numc("With a quick back", "quickback_pct", fmt="pct"), numc("With a click on an error", "errclick_pct", fmt="pct"), numc("Dead clicks", "dead_count")],
   sort="-rank", empty="No saved day in this range.")}
</div>''') + sec('preapp-speed', 'Errors and page speed', 'Clarity’s export has no page-speed numbers, so this tab cannot show LCP, INP or CLS. Putting PostHog on Pre-app would fill this in.', f'''
<div class="ff-grid">
{kpi("pre-kpi-jserr", "Sessions with a script error", pshare("jserr_pct"), "An error in the page’s code")}
{kpi("pre-kpi-errclick", "Sessions with a click on an error", pshare("errclick_pct"), "A click that set off an error")}
</div>''') + '</div></section>'

head = f'''<meta name="dash-one-writer">
<meta name="dash-form" content="dashboard">
<link rel="stylesheet" href="style.css">
<div class="ff">
<header class="ff-head">
<h1 class="ff-title" id="title">FabFunnel product analytics</h1>
<p class="ff-lede">In the last {PERIOD}, <b>{num("journey_steps", "people", where="step=web_visitors")}</b> people visited the website, <b>{num("journey_steps", "people", where="step=app_reached")}</b> reached the app, <b>{num("journey_steps", "people", where="step=app_got_in")}</b> got past login and <b>{num("journey_steps", "people", where="step=app_returned")}</b> came back a week or more later. Internal and test traffic, staging sites and scanner hits are left out.</p>
</header>
<div class="ff-journey" id="journey" data-embeddable data-fetchpriority="high">
<div class="ff-journey-head"><h2 class="ff-h3">The journey, website to returning user</h2><p class="ff-note">Pick a stage to open its tab.</p></div>
<div class="ff-steps">
{step("Website", "Visited the website", "web_visitors", "Everyone who opened a page", "website")}
{step("Website", "Clicked a call to action or started checkout", "web_engaged", share("web_engaged", "visitors"), "website")}
{step("App", "Reached the app", "app_reached", "Login and sign-up pages included", "app")}
{step("App", "Got past login", "app_got_in", share("app_got_in", "those who reached it"), "app")}
{step("App", "Used a core module", "app_used_core", share("app_used_core", "those past login"), "app")}
{step("App", "Came back a week or more later", "app_returned", share("app_returned", "those past login"), "app")}
<button type="button" class="ff-step" data-goto="preapp"><span class="ff-step-lane">Pre-app, a separate environment</span><span class="ff-step-label">Sessions on the saved days</span><span class="ff-step-num">{num(P, "sessions")}</span><span class="ff-step-sub"><span data-when="pre_some" hidden>About {num(P, "avg_users")} people a day. Days saved: {num(P, "days_saved")}</span><span data-when="pre_none" hidden>No saved day in this range yet</span></span></button>
</div>
<p class="ff-note">{num("journey_steps", "people", where="step=web_reached_app")} of the website visitors also reached the app in this period, and {num("journey_steps", "people", where="step=web_got_in")} of them got past login. The app stages count everyone in the app, whether or not they came through the website. A core module is Dashboard, Reports, Industry Insights, Launch, Automation, Genie, Catalogue or Creative Library. Came back means active past login in this period and also at least 7 days earlier, looking back up to 28 days before the period.</p>
</div>
<div class="ff-bar">
<div class="ff-tabs" role="tablist" aria-label="Surface">
<button type="button" class="ff-tab" role="tab" id="tab-app" data-tab="app" aria-controls="app" aria-selected="true">App</button>
<button type="button" class="ff-tab" role="tab" id="tab-website" data-tab="website" aria-controls="website" aria-selected="false" tabindex="-1">Website</button>
<button type="button" class="ff-tab" role="tab" id="tab-preapp" data-tab="preapp" aria-controls="preapp" aria-selected="false" tabindex="-1">Pre-app</button>
</div>
<label class="ff-range">Range <select class="dash-select ff-select ff-range-select" aria-label="Date range"><option value="7">Last 7 days</option><option value="30" selected>Last 30 days</option><option value="90">Last 90 days</option></select></label>
</div>
'''

foot = f'''
<details class="ff-more" id="differently"><summary>What I would do differently</summary>
<div class="ff-prose">
<p>These come from reading the data above as a product and UX designer. None of them is set up yet.</p>
<ol>
<li><b>Track what people do, not only where they go.</b> The app sends page views and clicks, and nothing else. About fifteen named events would turn “opened Genie” into “made an ad”: a generation started and finished, a launch published, an automation created, an ad saved from Industry Insights, a catalogue item added, sign-up completed, payment succeeded.</li>
<li><b>Tell PostHog who is logged in.</b> Most people past login are anonymous to it, so one person on two devices counts as two and retention reads lower than it is. Identify on login, reset on logout, and group people by workspace so an agency shows as one account.</li>
<li><b>Put PostHog on Pre-app as well.</b> Clarity hands over one day at a time, ten requests a day, with no page speed and no retention. With PostHog on both, this tab becomes a like-for-like copy of the App tab and Clarity stays for heatmaps and recordings.</li>
<li><b>Decide what “activated” means.</b> For example a first generation or a first launch within seven days of sign-up. Then one number says whether a change helped: weekly active workspaces that did a core action.</li>
<li><b>Fix in this order:</b> app page speed and layout jumps, dead and rage clicks in Industry Insights, the share of people who never get past login, then the load failure after a new release.</li>
<li><b>Fill in PostHog’s own customer analytics</b> once sign-up and payment events exist. Today its sign-up and payment settings are empty.</li>
</ol>
</div></details>
<details class="ff-more" id="automations"><summary>Automations worth setting up in PostHog</summary>
<div class="ff-prose">
<p>None of these exists yet. Each one is a few minutes of setup once you say go.</p>
<ul>
<li><b>Error alert.</b> A new error, or one that suddenly spikes, posts to Slack.</li>
<li><b>Speed alert.</b> App main-content time over {ref("lcp_poor", "s")} for a day posts to Slack.</li>
<li><b>Frustration alert.</b> Rage clicks in any module over a set number in a day posts to Slack with a link to the recordings.</li>
<li><b>Conversion alert.</b> Website checkout starts down by more than 30% week on week.</li>
<li><b>Weekly digest.</b> The headline numbers of this page, sent on Monday morning.</li>
<li><b>Stuck-user workflow.</b> A rage click in Industry Insights sends the recording to be read automatically, and a short “where did they get stuck” note goes to Slack.</li>
<li><b>Later, once people are identified:</b> a welcome sequence after sign-up, and a nudge after seven quiet days.</li>
</ul>
</div></details>
<details class="ff-more" id="definitions"><summary>How the numbers are counted, and what is left out</summary>
<div class="ff-prose">
<ul>
<li><b>App</b> is app.fabfunnel.com and <b>Website</b> is fabfunnel.com, both from PostHog. <b>Pre-app</b> is preapp.fabfunnel.com from Microsoft Clarity. The three never share people: a Pre-app user is not counted in App.</li>
<li><b>Left out everywhere:</b> internal and test accounts (PostHog’s own test-account filter for this project), staging and local sites, and automated scanners that probe for sitemap, config and script-injection addresses.</li>
<li><b>Left out of errors:</b> the analytics tool’s own timeouts and cancelled requests.</li>
<li><b>A person</b> in PostHog is a browser until they are identified, so the same human on a phone and a laptop can count twice.</li>
<li><b>A module</b> is the first part of the address. Gate is login, sign-up, payment and onboarding. Home is the bare address.</li>
<li><b>Page speed bands</b> are Google’s: main content good up to {ref("lcp_good", "s")} and poor over {ref("lcp_poor", "s")}; click response good up to {ref("inp_good", "ms")} and poor over {ref("inp_poor", "ms")}; layout jumps good up to {ref("cls_good")} and poor over {ref("cls_poor")}; first paint good up to {ref("fcp_good", "s")} and poor over {ref("fcp_poor", "s")}.</li>
<li><b>Friction limits</b> are this page’s own and can be changed: Poor from {ref("dead_poor")} dead or {ref("rage_poor")} rage clicks per 100 views, Watch from {ref("dead_watch")} or {ref("rage_watch")}, Low sample under {ref("low_sample")} views, and nothing is flagged under {ref("min_clicks")} such clicks.</li>
<li><b>Demos booked</b> are counted once, from the booking tool’s own message, not from the thank-you page.</li>
<li><b>Changing the range</b> runs the PostHog queries again. Pre-app only has the days saved since the nightly save began.</li>
</ul>
</div></details>
<details class="ff-more" id="catalogue"><summary>Everything PostHog collects, last 30 days</summary>
<div class="ff-lazy" hidden>
<p class="ff-note">Every kind of event PostHog received in the last 30 days, from the app, the website or a server. Names starting with $ are PostHog’s own; the rest were added by the team.</p>
<div class="ff-card" id="event-catalogue">
{table("events-table", "event_catalog", "event,surface", [col("Event", "event", cls="ff-first"), col("From", "surface"), numc("Times", "occurrences", cell="bar"), numc("People", "people")], prio="low", empty="No events in the last 30 days.")}
</div></div></details>
</div>
<script src="core.js"></script>
<script src="calcs.js"></script>
<script src="page.js"></script>
'''
out = head + app + web + pre + foot
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'page', 'index.html'), 'w').write(out)
print('index.html', len(out), 'bytes;', out.count('data-draw='), 'drawings')
