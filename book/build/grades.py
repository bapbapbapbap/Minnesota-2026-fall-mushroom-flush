"""Refresh grades.json: asks iNaturalist which of the book's visits are research grade today.
Run before rebuilding the book:  python grades.py
Needs internet; no installs (standard library only)."""
import json, os, re, urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
s_js = open(os.path.join(HERE, 'S.js'), encoding='utf-8').read()
s_js = s_js[s_js.index('['):s_js.rindex(']') + 1]
s_js = re.sub(r'([{,]\s*)(\w+):', r'\1"\2":', s_js)
ids = [o for s in json.loads(s_js) for o in s['o']]

url = ('https://api.inaturalist.org/v1/observations?per_page=200&id=' + ','.join(map(str, ids)))
req = urllib.request.Request(url, headers={'User-Agent': 'Minnesota-2026-fall-mushroom-flush book build'})
res = json.load(urllib.request.urlopen(req, timeout=60))['results']
rg = sorted(o['id'] for o in res if o['quality_grade'] == 'research')
missing = set(ids) - {o['id'] for o in res}
if missing:
    raise SystemExit(f'iNaturalist did not return {sorted(missing)}; grades.json left unchanged')

path = os.path.join(HERE, 'grades.json')
old = json.load(open(path, encoding='utf-8'))
old['as_of'] = date.today().isoformat()
old['research'] = rg
json.dump(old, open(path, 'w', encoding='utf-8'), indent=1)
print(f'{len(rg)} of {len(ids)} visits research grade as of {old["as_of"]}')
for o in sorted(res, key=lambda o: o['id']):
    t = o.get('taxon') or {}
    print(f"  {o['id']}  {o['quality_grade']:<9} {t.get('name', '?')}")
