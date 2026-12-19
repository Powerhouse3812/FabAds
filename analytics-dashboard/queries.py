"""SQL for every PostHog-backed dataset of the FabFunnel product analytics dashboard.
The shared fragments live here once, so every tile uses the same hosts, module map and noise rules."""

APP = "properties.$host = 'app.fabfunnel.com'"
WEB = "properties.$host IN ('fabfunnel.com', 'www.fabfunnel.com')"
BOTH = f"({APP} OR {WEB})"
CUR = "timestamp > now() - INTERVAL {{days}} DAY"
RANGE2 = "timestamp > now() - INTERVAL {{days}} DAY - INTERVAL {{days}} DAY"
SURFACE = f"if({APP}, 'app', 'web')"
WK = "toStartOfWeek(timestamp, 1)"

# First part of the URL -> product module. The Pre-app sync uses the same table (see MODULES).
MODULES = [
    ("Gate", ["login", "register", "google-auth", "payment-status", "onboarding", "finish-profile", "auth-token",
              "signup", "resgister", "forgotPassword", "resetPassword", "redirect", "oauth", "ad-library-authenticate"]),
    ("Home", [""]),
    ("Dashboard", ["dashboard"]),
    ("Reports", ["reports"]),
    ("Industry Insights", ["industry-insights", "discover"]),
    ("Launch", ["launch"]),
    ("Automation", ["automations", "automation"]),
    ("Genie", ["genie-new", "genie", "iq"]),
    ("Catalogue", ["catalogue"]),
    ("Creative Library", ["creatives", "creative-library"]),
    ("Settings", ["settings", "users-and-permissions"]),
    ("Integrations", ["integrations", "slack", "telegram"]),
    ("MCP", ["mcp"]),
    ("Shared links", ["share"]),
]
CORE_MODULES = ["Dashboard", "Reports", "Industry Insights", "Launch", "Automation", "Genie", "Catalogue", "Creative Library"]

def seg(prop="properties.$pathname"):
    return f"arrayElement(splitByChar('/', coalesce({prop}, '')), 2)"

def mod(prop="properties.$pathname"):
    froms = ", ".join(f"'{s}'" for _, segs in MODULES for s in segs)
    tos = ", ".join(f"'{m}'" for m, segs in MODULES for _ in segs)
    return f"transform({seg(prop)}, [{froms}], [{tos}], 'Other')"

def page(prop="properties.$pathname"):
    return f"if({seg(prop)} = '', 'Home', {seg(prop)})"

MOD, PAGE = mod(), page()
CORE = "(" + ", ".join(f"'{m}'" for m in CORE_MODULES) + ")"
MSG = "ifNull(toString(properties.$exception_values[1]), '')"
ETYPE = "ifNull(toString(properties.$exception_types[1]), '')"
# A real error is anything except the analytics SDK timing out or a bare aborted request.
REAL = f"NOT ({MSG} ILIKE '%PostHog request timed out%' OR {MSG} ILIKE '%signal is aborted%' OR {ETYPE} = 'AbortError')"
CTA_EVENTS = "('cta_clicked', 'lp_cta_click')"
# Vulnerability scanners probe sitemap, config and script-injection paths. They are not people using the product.
PATH = "coalesce(properties.$pathname, '')"
NOSCAN = f"NOT ({PATH} ILIKE '%sitemap%' OR {PATH} ILIKE '%.json' OR {PATH} ILIKE '%.php%' OR {PATH} ILIKE '%.txt' OR position({PATH}, '%3C') > 0 OR position({PATH}, '/.') > 0 OR position({PATH}, '__') > 0)"

ACTIVE_WEEKS = f"""SELECT person_id, min({WK}) AS first_wk, arrayJoin(groupUniqArray({WK})) AS wk
 FROM events
 WHERE {{filters}} AND {APP} AND event = '$pageview' AND {MOD} != 'Gate' AND timestamp > now() - INTERVAL 180 DAY
 GROUP BY person_id"""

def vitals_cols(v="v"):
    def q(name, digits=None):
        r = f"quantile(0.75)(toFloat({name}))"
        return f"round({r}, {digits})" if digits else f"round({r})"
    return f"countIf(lcp_v IS NOT NULL) AS n, {q('lcp_v')} AS lcp, {q('inp_v')} AS inp, {q('cls_v', 3)} AS cls, {q('fcp_v')} AS fcp"

VITALS_INNER = f"""SELECT {SURFACE} AS surface, if({APP}, {MOD}, {PAGE}) AS grp,
  ifNull(toString(properties.$device_type), 'Unknown') AS device,
  properties.$web_vitals_LCP_value AS lcp_v, properties.$web_vitals_INP_value AS inp_v,
  properties.$web_vitals_CLS_value AS cls_v, properties.$web_vitals_FCP_value AS fcp_v
 FROM events
 WHERE {{filters}} AND event = '$web_vitals' AND {CUR} AND {BOTH}"""

Q = {}

Q["surface_kpis"] = dict(
    title="Headline numbers per surface",
    description="Users, sessions, and sessions with a real error, a rage click or a dead click, for the app and the website, this period and the one before.",
    days=True,
    sql=f"""SELECT surface,
 uniqIf(pid, pv AND cur) AS users,
 uniqIf(pid, pv AND NOT cur) AS users_prev,
 uniqIf(sid, pv AND cur) AS sessions,
 uniqIf(sid, pv AND NOT cur) AS sessions_prev,
 countIf(pv AND cur) AS views,
 uniqIf(pid, pv AND cur AND past_gate) AS in_app_users,
 uniqIf(pid, pv AND NOT cur AND past_gate) AS in_app_users_prev,
 uniqIf(pid, pv AND cur AND past_gate AND known) AS identified_users,
 uniqIf(sid, err AND cur) AS error_sessions,
 uniqIf(sid, err AND NOT cur) AS error_sessions_prev,
 uniqIf(sid, rage AND cur) AS rage_sessions,
 uniqIf(sid, rage AND NOT cur) AS rage_sessions_prev,
 uniqIf(sid, dead AND cur) AS dead_sessions,
 uniqIf(sid, dead AND NOT cur) AS dead_sessions_prev
FROM (
 SELECT {SURFACE} AS surface, person_id AS pid, $session_id AS sid, {CUR} AS cur,
  event = '$pageview' AS pv, {APP} AND {MOD} != 'Gate' AS past_gate,
  notEmpty(ifNull(toString(person.properties.email), '')) AS known,
  event = '$exception' AND {REAL} AS err, event = '$rageclick' AS rage, event = '$dead_click' AS dead
 FROM events
 WHERE {{filters}} AND {RANGE2} AND {BOTH} AND event IN ('$pageview', '$exception', '$rageclick', '$dead_click')
)
GROUP BY surface ORDER BY surface""",
)

Q["app_active"] = dict(
    title="App daily, weekly and monthly actives",
    description="People who got past the login gate: last day, last 7 days and last 30 days, and the average day as a share of the month.",
    sql=f"""SELECT uniqIf(person_id, timestamp > now() - INTERVAL 1 DAY) AS dau,
 uniqIf(person_id, timestamp > now() - INTERVAL 7 DAY) AS wau,
 uniq(person_id) AS mau,
 round(uniq(person_id, toDate(timestamp)) / 30, 1) AS avg_dau,
 round(100 * (uniq(person_id, toDate(timestamp)) / 30) / uniq(person_id), 1) AS stickiness_pct
FROM events
WHERE {{filters}} AND {APP} AND event = '$pageview' AND {MOD} != 'Gate' AND timestamp > now() - INTERVAL 30 DAY""",
)

Q["app_daily"] = dict(
    title="App users per day",
    description="People past the login gate, everyone who reached the app, and page views, per day.",
    days=True,
    sql=f"""SELECT toDate(timestamp) AS day,
 uniqIf(person_id, {MOD} != 'Gate') AS active_users,
 uniq(person_id) AS all_users,
 count() AS views
FROM events
WHERE {{filters}} AND {APP} AND event = '$pageview' AND {CUR}
GROUP BY day ORDER BY day LIMIT 200""",
)

Q["app_weekly"] = dict(
    title="App new and returning users per week",
    description="Weekly actives past the gate, split into first seen that week and seen before (180-day lookback).",
    sql=f"""SELECT wk AS week, count() AS active, countIf(wk = first_wk) AS new_users, countIf(wk > first_wk) AS returning
FROM (
 {ACTIVE_WEEKS}
)
WHERE wk >= toStartOfWeek(now() - INTERVAL 11 WEEK, 1)
GROUP BY week ORDER BY week""",
)

Q["app_retention"] = dict(
    title="App weekly retention cohorts",
    description="People grouped by the week they were first active past the gate, and how many were active again in each later week.",
    sql=f"""SELECT first_wk AS cohort, dateDiff('week', first_wk, wk) AS week_n, count() AS users
FROM (
 {ACTIVE_WEEKS}
)
WHERE first_wk >= toStartOfWeek(now() - INTERVAL 8 WEEK, 1)
GROUP BY cohort, week_n ORDER BY cohort, week_n LIMIT 200""",
)

Q["app_modules"] = dict(
    title="App usage and friction per module",
    description="Per module: users, views, sessions, clicks, dead clicks, rage clicks, dead swipes, real errors, and how many sessions had a dead click or a rage click. A module is the first part of the URL.",
    days=True,
    sql=f"""SELECT module,
 uniqIf(pid, event = '$pageview' AND cur) AS users,
 uniqIf(pid, event = '$pageview' AND NOT cur) AS users_prev,
 countIf(event = '$pageview' AND cur) AS views,
 uniqIf(sid, event = '$pageview' AND cur) AS sessions,
 countIf(event = '$autocapture' AND cur) AS clicks,
 countIf(event = '$dead_click' AND cur) AS dead,
 countIf(event = '$rageclick' AND cur) AS rage,
 countIf(event = '$dead_swipe' AND cur) AS dead_swipe,
 countIf(err AND cur) AS errors,
 uniqIf(sid, event = '$dead_click' AND cur) AS dead_sessions,
 uniqIf(sid, event = '$rageclick' AND cur) AS rage_sessions,
 uniqIf(sid, cur) AS all_sessions
FROM (
 SELECT {MOD} AS module, person_id AS pid, $session_id AS sid, event, {CUR} AS cur, event = '$exception' AND {REAL} AS err
 FROM events
 WHERE {{filters}} AND {APP} AND {RANGE2} AND event IN ('$pageview', '$autocapture', '$dead_click', '$rageclick', '$dead_swipe', '$exception')
)
GROUP BY module ORDER BY users DESC""",
)

Q["app_module_weekly"] = dict(
    title="App module users per week",
    description="Weekly users of each module for the last 12 weeks.",
    sql=f"""SELECT {MOD} AS module, {WK} AS week, uniq(person_id) AS users
FROM events
WHERE {{filters}} AND {APP} AND event = '$pageview' AND timestamp >= toStartOfWeek(now() - INTERVAL 11 WEEK, 1)
GROUP BY module, week ORDER BY module, week LIMIT 400""",
)

Q["app_time"] = dict(
    title="App time on page per module",
    description="Median seconds a page stayed open before the person moved on, per module. Pages left open for more than 30 minutes are not counted.",
    days=True,
    sql=f"""SELECT {mod('properties.$prev_pageview_pathname')} AS module,
 round(quantile(0.5)(toFloat(properties.$prev_pageview_duration)), 1) AS median_seconds,
 count() AS n
FROM events
WHERE {{filters}} AND {APP} AND event IN ('$pageview', '$pageleave') AND {CUR} AND toFloat(properties.$prev_pageview_duration) > 0 AND toFloat(properties.$prev_pageview_duration) <= 1800
GROUP BY module ORDER BY n DESC""",
)

Q["journey"] = dict(
    title="Journey from website to returning app user",
    description="How many people reached each stage in the period. Website stages follow the same person into the app; app stages count everyone in the app. Came back means active past login in the period and also at least 7 days earlier, looking back up to 28 days before the period.",
    days=True,
    sql=f"""SELECT countIf(web) AS web_visitors,
 countIf(web AND cta) AS web_engaged,
 countIf(web AND (gate OR inapp)) AS web_reached_app,
 countIf(web AND inapp) AS web_got_in,
 countIf(gate OR inapp) AS app_reached,
 countIf(inapp) AS app_got_in,
 countIf(core) AS app_used_core,
 countIf(inapp AND dateDiff('hour', first_in, last_in) >= 168) AS app_returned
FROM (
 SELECT pid, max(cur AND is_web AND pv) AS web, max(cur AND is_web AND NOT pv) AS cta,
  max(cur AND NOT is_web AND pv AND module = 'Gate') AS gate,
  max(cur AND NOT is_web AND pv AND module != 'Gate') AS inapp,
  max(cur AND NOT is_web AND pv AND module IN {CORE}) AS core,
  minIf(ts, NOT is_web AND pv AND module != 'Gate') AS first_in,
  maxIf(ts, NOT is_web AND pv AND module != 'Gate') AS last_in
 FROM (
  SELECT person_id AS pid, {WEB} AS is_web, event = '$pageview' AS pv, {MOD} AS module, timestamp AS ts, {CUR} AS cur
  FROM events
  WHERE {{filters}} AND timestamp > now() - INTERVAL {{{{days}}}} DAY - INTERVAL 28 DAY AND {BOTH} AND event IN ('$pageview', 'begin_checkout', 'cta_clicked', 'lp_cta_click')
 )
 GROUP BY pid
)""",
)

Q["web_conv"] = dict(
    title="Website conversions",
    description="People who clicked a call to action or started checkout, plus demo bookings (counted once, from the booking webhook) and contact forms, this period and the one before.",
    days=True,
    sql=f"""SELECT uniqIf(person_id, event IN {CTA_EVENTS} AND cur) AS cta_users,
 uniqIf(person_id, event IN {CTA_EVENTS} AND NOT cur) AS cta_users_prev,
 uniqIf(person_id, event = 'begin_checkout' AND cur) AS checkout_users,
 uniqIf(person_id, event = 'begin_checkout' AND NOT cur) AS checkout_users_prev,
 countIf(event = 'demo_booked' AND no_host AND cur) AS demos,
 countIf(event = 'demo_booked' AND no_host AND NOT cur) AS demos_prev,
 countIf(event = 'contact_form_submitted' AND cur) AS contacts,
 countIf(event = 'contact_form_submitted' AND NOT cur) AS contacts_prev
FROM (
 SELECT person_id, event, {CUR} AS cur, properties.$host IS NULL AS no_host
 FROM events
 WHERE {{filters}} AND {RANGE2} AND event IN ('cta_clicked', 'lp_cta_click', 'begin_checkout', 'demo_booked', 'contact_form_submitted') AND ({WEB} OR properties.$host IS NULL)
)""",
)

Q["web_daily"] = dict(
    title="Website visitors per day",
    description="Visitors, sessions and people who started checkout, per day.",
    days=True,
    sql=f"""SELECT toDate(timestamp) AS day,
 uniqIf(person_id, event = '$pageview') AS visitors,
 uniqIf($session_id, event = '$pageview') AS sessions,
 uniqIf(person_id, event = 'begin_checkout') AS checkout_users
FROM events
WHERE {{filters}} AND {WEB} AND {CUR} AND event IN ('$pageview', 'begin_checkout')
GROUP BY day ORDER BY day LIMIT 200""",
)

Q["web_channels"] = dict(
    title="Website sessions by channel",
    description="Sessions, bounces, total time and checkout sessions by the channel the session arrived from.",
    days=True,
    sql=f"""SELECT ifNull(ch, 'Unknown') AS channel, count() AS sessions, sum(b) AS bounces, round(sum(d)) AS duration_sum, uniq(pid) AS visitors, sum(co) AS checkout_sessions
FROM (
 SELECT $session_id AS sid, any(session.$channel_type) AS ch, toInt(any(session.$is_bounce)) AS b, any(session.$session_duration) AS d, any(person_id) AS pid, max(event = 'begin_checkout') AS co
 FROM events
 WHERE {{filters}} AND {WEB} AND {CUR} AND event IN ('$pageview', 'begin_checkout')
 GROUP BY sid
)
GROUP BY channel ORDER BY sessions DESC""",
)

Q["web_pages"] = dict(
    title="Website pages",
    description="Per page (first part of the URL): visitors, views, people who clicked a call to action or started checkout, friction signals and real errors.",
    days=True,
    sql=f"""SELECT page,
 uniqIf(person_id, event = '$pageview') AS visitors,
 countIf(event = '$pageview') AS views,
 uniqIf(person_id, event IN {CTA_EVENTS}) AS cta_users,
 uniqIf(person_id, event = 'begin_checkout') AS checkout_users,
 countIf(event = '$dead_click') AS dead,
 countIf(event = '$rageclick') AS rage,
 countIf(event = '$dead_swipe') AS dead_swipe,
 countIf(err) AS errors
FROM (
 SELECT {PAGE} AS page, person_id, event, event = '$exception' AND {REAL} AS err
 FROM events
 WHERE {{filters}} AND {WEB} AND {CUR} AND event IN ('$pageview', 'cta_clicked', 'lp_cta_click', 'begin_checkout', '$dead_click', '$rageclick', '$dead_swipe', '$exception')
)
GROUP BY page ORDER BY views DESC LIMIT 30""",
)

Q["web_scroll"] = dict(
    title="Website scroll depth per page",
    description="Average share of the page people scrolled before leaving, per page.",
    days=True,
    sql=f"""SELECT {page('properties.$prev_pageview_pathname')} AS page,
 round(100 * avg(toFloat(properties.$prev_pageview_max_scroll_percentage))) AS avg_scroll_pct,
 count() AS n
FROM events
WHERE {{filters}} AND {WEB} AND {CUR} AND event IN ('$pageview', '$pageleave') AND properties.$prev_pageview_max_scroll_percentage IS NOT NULL
GROUP BY page ORDER BY n DESC LIMIT 40""",
)

Q["vitals"] = dict(
    title="Page speed per module and page",
    description="75th-percentile LCP, INP, CLS and FCP with the number of samples, for each app module and website page with at least 5 samples.",
    days=True,
    sql=f"""SELECT surface, grp, {vitals_cols()}
FROM (
 {VITALS_INNER}
)
GROUP BY surface, grp HAVING n >= 5 ORDER BY surface, n DESC LIMIT 80""",
)

Q["vitals_all"] = dict(
    title="Page speed per surface",
    description="75th-percentile LCP, INP, CLS and FCP for the whole app and the whole website.",
    days=True,
    sql=f"""SELECT surface, {vitals_cols()}
FROM (
 {VITALS_INNER}
)
GROUP BY surface ORDER BY surface""",
)

Q["vitals_device"] = dict(
    title="Page speed per device",
    description="75th-percentile LCP, INP, CLS and FCP per surface and device type.",
    days=True,
    sql=f"""SELECT surface, device, {vitals_cols()}
FROM (
 {VITALS_INNER}
)
GROUP BY surface, device ORDER BY surface, n DESC""",
)

Q["errors"] = dict(
    title="Top real errors",
    description="Exceptions grouped by type and message, without the analytics SDK's own timeouts and aborted requests. Up to 15 per surface.",
    days=True,
    sql=f"""SELECT surface, type, message, argMax(place, timestamp) AS place, count() AS occurrences, uniq(person_id) AS users, toDate(max(timestamp)) AS last_seen
FROM (
 SELECT {SURFACE} AS surface, if({ETYPE} = '', 'Error', {ETYPE}) AS type,
  substring(replaceRegexpAll({MSG}, '[|[:cntrl:]]+', ' '), 1, 110) AS message,
  if({APP}, {MOD}, {PAGE}) AS place, timestamp, person_id
 FROM events
 WHERE {{filters}} AND event = '$exception' AND {CUR} AND {BOTH} AND {REAL}
)
GROUP BY surface, type, message ORDER BY occurrences DESC LIMIT 15 BY surface""",
)

Q["geo"] = dict(
    title="Users by country",
    description="Top 8 countries per surface by users.",
    days=True,
    sql=f"""SELECT {SURFACE} AS surface, ifNull(toString(properties.$geoip_country_name), 'Unknown') AS country, uniq(person_id) AS users
FROM events
WHERE {{filters}} AND event = '$pageview' AND {CUR} AND {BOTH}
GROUP BY surface, country ORDER BY users DESC LIMIT 8 BY surface""",
)

Q["tech"] = dict(
    title="Users by device",
    description="Users and sessions per surface and device type.",
    days=True,
    sql=f"""SELECT {SURFACE} AS surface, ifNull(toString(properties.$device_type), 'Unknown') AS device, uniq(person_id) AS users, uniq($session_id) AS sessions
FROM events
WHERE {{filters}} AND event = '$pageview' AND {CUR} AND {BOTH}
GROUP BY surface, device ORDER BY surface, users DESC""",
)

Q["event_catalog"] = dict(
    title="Every event collected, last 30 days",
    description="Each event PostHog received from the app, the website or the server, with how often and from how many people.",
    sql=f"""SELECT event, multiIf({APP}, 'App', {WEB}, 'Website', 'Server') AS surface, count() AS occurrences, uniq(person_id) AS people
FROM events
WHERE {{filters}} AND timestamp > now() - INTERVAL 30 DAY AND ({BOTH} OR properties.$host IS NULL)
GROUP BY event, surface ORDER BY occurrences DESC LIMIT 150""",
)


for _q in Q.values():
    assert _q["sql"].count("{filters} AND") >= 1, _q["title"]
    _q["sql"] = _q["sql"].replace("{filters} AND", "{filters} AND " + NOSCAN + " AND")
ACTIVE_WEEKS_NOTE = "Scanner paths are removed from every query."
