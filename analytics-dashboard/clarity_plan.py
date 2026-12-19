"""Compare a new Clarity run with what the dashboard already holds.
Usage: python3 clarity_plan.py <YYYY-MM-DD> days=<file> pages=<file> paths=<file> breakdowns=<file> sync=<file>
Each file is JSON lines (id, data, version) as the dashboard's list tool saves them. Writes writes.json and deletes.json."""
import json, sys, datetime
date, have = sys.argv[1], {}
for arg in sys.argv[2:]:
    coll, f = arg.split("=", 1)
    for line in open(f):
        if line.strip():
            d = json.loads(line)
            have[f"data/clarity/{coll}/{d['id']}"] = d.get("version")
writes = json.load(open("out/manifest.json"))
new = {w["path"] for w in writes}
for w in writes:
    if have.get(w["path"]): w["ifVersion"] = have[w["path"]]
cutoff = (datetime.date.fromisoformat(date) - datetime.timedelta(days=60)).isoformat()
deletes = []
for path, version in have.items():
    coll, doc = path.split("/")[2:4]
    if coll != "sync" and ((doc[:10] == date and path not in new) or doc[:10] < cutoff):
        deletes.append({"op": "delete", "path": path, "ifVersion": version})
json.dump(writes, open("writes.json", "w"))
json.dump(deletes, open("deletes.json", "w"))
print(len(writes), "writes,", len(deletes), "deletes")
