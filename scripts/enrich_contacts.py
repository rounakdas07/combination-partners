"""Extract published role mailboxes. Configured sources do not affect ranking."""
import datetime as dt
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
out = {}
for item in json.loads((ROOT / 'data/contact-source-config.json').read_text()):
    record = {k: v for k, v in item.items() if k != 'email_prefix'}
    record['checked_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        raw = urllib.request.urlopen(urllib.request.Request(item['url'], headers={'User-Agent':'Mozilla/5.0'}), timeout=30).read()
        text = unescape(raw.decode('utf-8', 'replace'))
        record['sha256'] = hashlib.sha256(raw).hexdigest()
        (ROOT / '.cache' / (item['sponsor_id']+'.html')).write_bytes(raw)
        if item.get('email_prefix'):
            emails = sorted(set(re.findall(r'\b'+re.escape(item['email_prefix'])+r'@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b', text)))
            record['email'] = emails[0] if len(emails) == 1 else None
            record['verification'] = 'exact_role_mailbox_found' if record['email'] else 'mailbox_not_verified'
        else:
            record['verification'] = 'page_retrieved'
    except Exception as exc:
        record['verification'] = 'link_only_automated_fetch_failed'
        record['error_type'] = type(exc).__name__
    out[item['sponsor_id']] = record
(ROOT / 'data/contact-routes.json').write_text(json.dumps(out, indent=2)+'\n')
for key, value in out.items():
    print(key, value['verification'], value.get('email', ''))
