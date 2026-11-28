import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / 'data/brief.json').read_text())
template = (ROOT / 'template.html').read_text()
values = {'__SPONSORS__': str(data['meta']['sponsors']), '__PULLED__': f"{data['meta']['pulled']:,}", '__KEPT__': str(data['meta']['kept']), '__RECENT__': str(data['meta']['recent_sponsors']), '__DATA__': json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026'), '__SCRIPT__': (ROOT / 'app.js').read_text()}
for key, value in values.items():
    template = template.replace(key, value)
download_name = 'Big_Picture_Bio_Combination_Partner_Brief.html'
for filename in ('index.html', download_name):
    (ROOT / filename).write_text(template)
print(f"Built {download_name}: {len(template.encode()):,} bytes; {data['meta']['sponsors']} sponsor groups")
