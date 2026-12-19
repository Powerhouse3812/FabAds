"""Writes every store document of the dashboard to out/docs/, plus out/docs/manifest.json for the upload."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from queries import Q
from cmd import command

OUT = os.path.join(HERE, 'out', 'docs')
os.makedirs(OUT, exist_ok=True)
docs = {
    'dash/meta': {'title': 'FabFunnel product analytics', 'lang': 'en'},
    'dash/settings': {'updates': 'hour'},
    'dash/params': {'days': 30},
}
for name, q in Q.items():
    source = {'kind': 'call', 'connector': 'PostHog', 'tool': 'exec',
              'args': {'command': command(q['sql']), 'context': 'dashboard tile', 'project_id': 385810}}
    if q.get('days'):
        source['rules'] = {'days': {'enum': [7, 30, 90]}}
    else:
        assert '{{days}}' not in source['args']['command'], name
    docs['datasets/' + name] = {'title': q['title'], 'description': q['description'], 'source': source}

CLARITY = {
    'clarity_days': ('Pre-app: one row per saved day', 'Sessions, people and friction for Pre-app, saved once a night from Microsoft Clarity.', 'data/clarity/days'),
    'clarity_pages': ('Pre-app: modules per saved day', 'Visits and friction per module for each saved Pre-app day, from Microsoft Clarity.', 'data/clarity/pages'),
    'clarity_paths': ('Pre-app: busiest screens per saved day', 'The 12 busiest Pre-app screens of each saved day, from Microsoft Clarity.', 'data/clarity/paths'),
    'clarity_breakdowns': ('Pre-app: browsers, systems and countries per saved day', 'Sessions by browser, device, system, country and referrer for each saved Pre-app day, from Microsoft Clarity.', 'data/clarity/breakdowns'),
    'clarity_sync': ('Pre-app: last nightly save', 'When the nightly save from Microsoft Clarity last ran and whether it worked.', 'data/clarity/sync'),
}
for name, (title, desc, path) in CLARITY.items():
    docs['datasets/' + name] = {'title': title, 'description': desc, 'source': {'kind': 'store', 'path': path}}

for f in ('index.html', 'style.css', 'core.js', 'calcs.js', 'page.js'):
    docs['files/' + f] = {'text': open(os.path.join(HERE, 'page', f)).read()}

manifest = []
for path, doc in docs.items():
    fp = os.path.join(OUT, path.replace('/', '__') + '.json')
    json.dump(doc, open(fp, 'w'), ensure_ascii=False)
    manifest.append({'op': 'set', 'path': path, 'file_path': fp})
json.dump(manifest, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
print(len(manifest), 'documents,', sum(os.path.getsize(m['file_path']) for m in manifest), 'bytes')
print(json.dumps(manifest, separators=(',', ':')))
