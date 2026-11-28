"""Download the complete public query; cache raw pages for reproducibility."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
API = 'https://clinicaltrials.gov/api/v2/studies'

def get(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'CombinationPartnerBrief/1.0 (public research)'})
            return urllib.request.urlopen(req, timeout=90).read()
        except urllib.error.HTTPError as exc:
            if exc.code < 500 and exc.code != 429:
                raise RuntimeError(f'API {exc.code}: {exc.read().decode()[:500]}') from exc
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)

def main():
    params = json.loads((ROOT / 'data/query.json').read_text())
    params.update(pageSize=1000, countTotal='true', sort='StudyFirstPostDate:desc')
    manifest = {'source': API, 'query': params.copy(), 'started_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'pages': []}
    rows, seen_tokens = [], set()
    index = 0
    while True:
        url = API + '?' + urllib.parse.urlencode(params)
        raw = get(url)
        page = json.loads(raw)
        path = ROOT / '.cache' / f'page-{index:03d}.json'
        path.write_bytes(raw)
        manifest['pages'].append({'index': index, 'url': url, 'records': len(page.get('studies', [])), 'sha256': hashlib.sha256(raw).hexdigest()})
        if index == 0:
            manifest['reported_total'] = page.get('totalCount')
        rows.extend(page.get('studies', []))
        print(f'Page {index + 1}: {len(rows)} / {manifest["reported_total"]}', flush=True)
        token = page.get('nextPageToken')
        if not token:
            break
        if token in seen_tokens:
            raise RuntimeError('Repeated pagination token: refusing incomplete dataset')
        seen_tokens.add(token)
        params['pageToken'] = token
        params.pop('countTotal', None)
        index += 1
    manifest.update(retrieved_records=len(rows), finished_utc=dt.datetime.now(dt.timezone.utc).isoformat(), complete=len(rows) == manifest['reported_total'])
    if not manifest['complete']:
        raise RuntimeError('Count mismatch; rerun against a stable registry snapshot')
    (ROOT / '.cache/studies.json').write_text(json.dumps(rows, ensure_ascii=False))
    (ROOT / 'data/retrieval.json').write_text(json.dumps(manifest, indent=2) + '\n')

if __name__ == '__main__':
    main()
