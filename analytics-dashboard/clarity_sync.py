"""Turn one day of Microsoft Clarity export JSON into the rows the dashboard's Pre-app tab reads.

Usage: python3 clarity_sync.py <totals.json> <urls.json> <YYYY-MM-DD> <out_dir>
Writes one JSON file per row plus manifest.json, a list of {op, path, file_path} for the dashboard's store.
The module map is the same one the PostHog queries use, so App and Pre-app modules line up.
"""
import hashlib, json, os, re, sys, datetime
from urllib.parse import urlsplit

MODULES = {
    "Gate": ["login", "register", "google-auth", "payment-status", "onboarding", "finish-profile", "auth-token", "signup",
             "resgister", "forgotPassword", "resetPassword", "redirect", "oauth", "ad-library-authenticate"],
    "Home": [""], "Dashboard": ["dashboard"], "Reports": ["reports"], "Industry Insights": ["industry-insights", "discover"],
    "Launch": ["launch"], "Automation": ["automations", "automation"], "Genie": ["genie-new", "genie", "iq"],
    "Catalogue": ["catalogue"], "Creative Library": ["creatives", "creative-library"],
    "Settings": ["settings", "users-and-permissions"], "Integrations": ["integrations", "slack", "telegram"],
    "MCP": ["mcp"], "Shared links": ["share"],
}
SEG = {s: m for m, segs in MODULES.items() for s in segs}
# Clarity metric name -> short name used in the rows
FRICTION = {"DeadClickCount": "dead", "RageClickCount": "rage", "QuickbackClick": "quickback",
            "ExcessiveScroll": "scroll", "ErrorClickCount": "errclick", "ScriptErrorCount": "jserr"}
BREAKDOWNS = {"Browser": "browser", "Device": "device", "OS": "os", "Country": "country", "ReferrerUrl": "referrer"}

def num(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:60] or "none"

def metrics(doc):
    return {m["metricName"]: m.get("information") or [] for m in doc}

def main(totals_file, urls_file, date, out):
    datetime.date.fromisoformat(date)
    tot, urls = metrics(json.load(open(totals_file))), metrics(json.load(open(urls_file)))
    os.makedirs(out, exist_ok=True)
    docs = {}

    t = (tot.get("Traffic") or [{}])[0]
    e = (tot.get("EngagementTime") or [{}])[0]
    day = {"date": date, "sessions": int(num(t.get("totalSessionCount"))), "bot_sessions": int(num(t.get("totalBotSessionCount"))),
           "users": int(num(t.get("distinctUserCount"))), "pages_per_session": round(num(t.get("pagesPerSessionPercentage")), 2),
           "scroll_depth": round(num((tot.get("ScrollDepth") or [{}])[0].get("averageScrollDepth")), 1),
           "total_time": int(num(e.get("totalTime"))), "active_time": int(num(e.get("activeTime")))}
    for name, short in FRICTION.items():
        r = (tot.get(name) or [{}])[0]
        day[short + "_sessions"] = round(num(r.get("sessionsCount")) * num(r.get("sessionsWithMetricPercentage")) / 100)
        day[short + "_count"] = int(num(r.get("subTotal")))
    docs["data/clarity/days/" + date] = day

    for name, kind in BREAKDOWNS.items():
        rows = sorted(tot.get(name) or [], key=lambda r: -num(r.get("sessionsCount")))[:6]
        for r in rows:
            label = str(r.get("name") or "Unknown")[:80]
            # The short hash keeps two labels apart when they slug to the same text (long referrers, non-Latin names).
            docs[f"data/clarity/breakdowns/{date}__{kind}__{slug(label)[:40]}-{hashlib.md5(label.encode()).hexdigest()[:6]}"] = {
                "date": date, "kind": kind, "name": label, "sessions": int(num(r.get("sessionsCount")))}

    # Per URL -> per path (query string dropped) -> per module
    paths = {}
    def row(url):
        p = urlsplit(str(url)).path or "/"
        return paths.setdefault(p, {"path": p[:160], "module": SEG.get(p.split("/")[1] if "/" in p else "", "Other"),
                                    "visits": 0, "urls": 0, "active_sum": 0.0, **{s + "_sessions": 0.0 for s in FRICTION.values()},
                                    **{s + "_count": 0 for s in FRICTION.values()}})
    for r in urls.get("Traffic") or []:
        row(r.get("Url"))["visits"] += int(num(r.get("totalSessionCount")))
    for r in urls.get("EngagementTime") or []:
        p = row(r.get("Url"))
        p["active_sum"] += num(r.get("activeTime"))
        p["urls"] += 1
    for name, short in FRICTION.items():
        for r in urls.get(name) or []:
            p = row(r.get("Url"))
            p[short + "_sessions"] += num(r.get("sessionsCount")) * num(r.get("sessionsWithMetricPercentage")) / 100
            p[short + "_count"] += int(num(r.get("subTotal")))

    mods = {}
    for p in paths.values():
        m = mods.setdefault(p["module"], {"date": date, "module": p["module"], "visits": 0, "screens": 0, "urls": 0, "active_sum": 0.0,
                                          **{s + "_sessions": 0.0 for s in FRICTION.values()}, **{s + "_count": 0 for s in FRICTION.values()}})
        m["screens"] += 1
        for k in p:
            if k not in ("path", "module"): m[k] += p[k]
    for m in mods.values():
        for s in FRICTION.values(): m[s + "_sessions"] = round(m[s + "_sessions"])
        m["active_avg"] = round(m.pop("active_sum") / m["urls"]) if m["urls"] else 0
        del m["urls"]
        docs[f"data/clarity/pages/{date}__{slug(m['module'])}"] = m

    top = sorted(paths.values(), key=lambda p: -p["visits"])[:12]
    for i, p in enumerate(top, 1):
        docs[f"data/clarity/paths/{date}__{i:02d}"] = {
            "date": date, "rank": i, "path": p["path"], "module": p["module"], "visits": p["visits"],
            **{s + "_sessions": round(p[s + "_sessions"]) for s in ("dead", "rage", "quickback")}}

    docs["data/clarity/sync/status"] = {"ok": True, "date": date, "message": "Synced",
                                        "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    manifest = []
    for i, (path, doc) in enumerate(docs.items()):
        f = os.path.join(out, f"{i:03d}.json")
        json.dump(doc, open(f, "w"))
        manifest.append({"op": "set", "path": path, "file_path": os.path.abspath(f)})
    json.dump(manifest, open(os.path.join(out, "manifest.json"), "w"), indent=1)
    print(len(manifest), "documents for", date, "- sessions", day["sessions"], "- modules", len(mods))

if __name__ == "__main__":
    main(*sys.argv[1:5])
