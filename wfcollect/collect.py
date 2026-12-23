"""Public workflow-tool data collector (FansaChat research, 23 Dec 2026). Public sources only, no keys, robots.txt respected.
Usage: python collect.py <source> <shard> <shards>   -> out/<source>_<shard>.jsonl
Sources: n8n_templates, n8n_nodes, pipedream, activepieces, zapier, make, hn, gh_workflows"""
import sys, os, json, time, re, subprocess, urllib.request, urllib.parse, urllib.robotparser, gzip, io
from xml.etree import ElementTree as ET
UA = 'Mozilla/5.0 (compatible; open-research-bot/1.0; +https://github.com/bigA2/market-research-lab)'
src, shard, shards = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
os.makedirs('out', exist_ok=True); OUT = open(f'out/{src}_{shard}.jsonl', 'w', encoding='utf-8')
def put(o): OUT.write(json.dumps(o, ensure_ascii=False) + '\n')
_rp = {}
def allowed(u):
    h = urllib.parse.urlsplit(u); base = f'{h.scheme}://{h.netloc}'
    if base not in _rp:
        rp = urllib.robotparser.RobotFileParser(); rp.set_url(base + '/robots.txt')
        try:   # read robots.txt with OUR user agent (the default Python agent gets 403 -> robotparser wrongly blocks everything)
            r = urllib.request.urlopen(urllib.request.Request(base + '/robots.txt', headers={'User-Agent': UA}), timeout=20)
            rp.parse(r.read().decode('utf-8', 'replace').splitlines())
        except urllib.error.HTTPError as e:
            rp = None if e.code >= 400 and e.code != 401 and e.code != 403 else rp
            if rp is not None: rp.disallow_all = True
        except Exception: rp = None
        _rp[base] = rp
    return _rp[base] is None or _rp[base].can_fetch(UA, u)
def get(u, js=False, tries=3):
    if not allowed(u): return None
    for i in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA, 'Accept-Encoding': 'gzip'}), timeout=30); b = r.read()
            if r.headers.get('Content-Encoding') == 'gzip': b = gzip.decompress(b)
            t = b.decode('utf-8', 'replace'); return json.loads(t) if js else t
        except Exception as e:
            if '429' in str(e): time.sleep(20 * (i + 1))
            else: time.sleep(2 * (i + 1))
    return None
def mine(i): return i % shards == shard
def sitemap_urls(u, pat, depth=0):
    x = get(u); out = []
    if not x or depth > 3: return out
    try: root = ET.fromstring(x.encode())
    except Exception: return out
    locs = [e.text.strip() for e in root.iter() if e.tag.endswith('loc') and e.text]
    for l in locs:
        if l.endswith('.xml') or 'sitemap' in l.split('/')[-1]: out += sitemap_urls(l, pat, depth + 1)
        elif re.search(pat, l): out.append(l)
    return out
def text_of(html):
    html = re.sub(r'(?is)<(script|style|svg|noscript).*?</\1>', ' ', html); t = re.sub(r'(?s)<[^>]+>', ' ', html)
    return re.sub(r'\s+', ' ', t).strip()
def meta(html, k):
    m = re.search(r'<meta[^>]+(?:name|property)=["\']%s["\'][^>]+content=["\']([^"\']*)' % re.escape(k), html, re.I); return m.group(1) if m else ''
def clone(repo, paths):
    d = repo.split('/')[-1]
    if not os.path.isdir(d):
        subprocess.run(['git', 'clone', '--depth', '1', '--filter=blob:none', '--sparse', f'https://github.com/{repo}.git', d], check=True)
        subprocess.run(['git', '-C', d, 'sparse-checkout', 'set'] + paths, check=True)
    return d
t0 = time.time(); LIMIT = 48 * 60   # every shard stops after 48 min, whatever it has
def late(): return time.time() - t0 > LIMIT

if src == 'n8n_templates':   # public template API: name, description, nodes, views (= real usage signal)
    p = 1 + shard
    while not late():
        j = get(f'https://api.n8n.io/api/templates/search?page={p}&rows=100', js=True)
        ws = (j or {}).get('workflows') or []
        if not ws: break
        for w in ws:
            put({'tool': 'n8n', 'kind': 'template', 'id': w.get('id'), 'name': w.get('name'), 'views': w.get('totalViews'), 'recent_views': w.get('recentViews'),
                 'created': w.get('createdAt'), 'apps': [n.get('displayName') for n in (w.get('nodes') or [])], 'desc': (w.get('description') or '')[:1500],
                 'author_verified': (w.get('user') or {}).get('verified')})
        p += shards; time.sleep(0.5)
elif src == 'n8n_nodes':
    d = clone('n8n-io/n8n', ['packages/nodes-base/nodes', 'packages/@n8n/nodes-langchain/nodes'])
    files = [os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs if f.endswith('.node.json')]
    for i, f in enumerate(sorted(files)):
        if not mine(i): continue
        try: j = json.load(open(f, encoding='utf-8'))
        except Exception: continue
        put({'tool': 'n8n', 'kind': 'node', 'node': j.get('node'), 'categories': j.get('categories'), 'subcategories': j.get('subcategories'), 'docs': j.get('resources', {}), 'path': f})
elif src == 'pipedream':   # open-source components: every action/source with its description
    d = clone('PipedreamHQ/pipedream', ['components'])
    files = [os.path.join(r, f) for r, _, fs in os.walk(os.path.join(d, 'components')) for f in fs if f.endswith(('.mjs', '.ts')) and ('/actions/' in r.replace('\\', '/') or '/sources/' in r.replace('\\', '/'))]
    for i, f in enumerate(sorted(files)):
        if not mine(i): continue
        s = open(f, encoding='utf-8', errors='replace').read()
        g = lambda k: (re.search(k + r'\s*:\s*["\'`]([^"\'`]{1,600})', s) or [None, None])[1]
        parts = f.replace('\\', '/').split('/components/')[1].split('/')
        put({'tool': 'pipedream', 'kind': 'source' if '/sources/' in f.replace('\\', '/') else 'action', 'app': parts[0], 'key': g('key'), 'name': g('name'), 'desc': g('description'), 'type': g('type')})
elif src == 'activepieces':
    d = clone('activepieces/activepieces', ['packages/pieces/community'])
    files = [os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs if f.endswith('.ts') and ('actions' in r or 'triggers' in r)]
    for i, f in enumerate(sorted(files)):
        if not mine(i): continue
        s = open(f, encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'create(Action|Trigger)\(\s*\{(.{0,1500}?)\}', s, re.S):
            b = m.group(2); g = lambda k: (re.search(k + r'\s*:\s*[\'"`]([^\'"`]{1,500})', b) or [None, None])[1]
            put({'tool': 'activepieces', 'kind': m.group(1).lower(), 'app': f.replace('\\', '/').split('/community/')[1].split('/')[0], 'name': g('name'), 'title': g('displayName'), 'desc': g('description')})
elif src == 'zapier':   # Zapier's public app directory API (robots allows it): every app, its description, categories, popularity
    off = shard * 100
    while not late():
        j = get(f'https://zapier.com/api/v4/apps/?limit=100&offset={off}', js=True)
        rs = (j or {}).get('results') or []
        if not rs: break
        for a in rs:
            put({'tool': 'zapier', 'kind': 'app', 'slug': a.get('slug'), 'name': a.get('title') or a.get('name'), 'desc': a.get('description'),
                 'categories': [c.get('title') for c in a.get('categories') or []], 'age_days': a.get('age_in_days'), 'zap_usage': a.get('zap_usage_count'),
                 'popularity': a.get('popularity'), 'premium': a.get('is_premium'), 'raw_keys': sorted(a.keys())[:60] if off == shard * 100 else None})
        off += shards * 100; time.sleep(0.6)
elif src in ('make_old',):   # public app directory pages (robots.txt respected, polite)
    sm = {'zapier': ('https://zapier.com/sitemap.xml', r'zapier\.com/apps/[^/]+/integrations/?$'),
          'make': ('https://www.make.com/sitemap.xml', r'make\.com/en/integrations/[^/]+/?$')}[src]
    urls = sorted(set(sitemap_urls(*sm)))
    put({'tool': src, 'kind': 'sitemap_count', 'n': len(urls)})
    for i, u in enumerate(urls):
        if late(): break
        if not mine(i): continue
        h = get(u, tries=2)
        if not h: continue
        t = text_of(h)
        put({'tool': src, 'kind': 'app_page', 'url': u, 'title': meta(h, 'og:title') or (re.search(r'<title>(.*?)</title>', h, re.S) or [None, ''])[1].strip(),
             'desc': meta(h, 'description'), 'text': t[:6000]})
        time.sleep(1.2)
elif src == 'make':   # Make blocks bots on app pages (403): only the public sitemap list of its integrations
    if shard == 0:
        for u in sorted(set(sitemap_urls('https://www.make.com/sitemap.xml', r'/integrations/[^/]+/?$'))): put({'tool': 'make', 'kind': 'app_url', 'url': u})
elif src == 'n8n_site':   # api.n8n.io disallows bots in robots.txt -> only n8n.io's public sitemap (template names + integration list)
    for u in sorted(set(sitemap_urls('https://n8n.io/sitemap_index.xml', r'n8n\.io/(workflows/\d+[^/]*|integrations/[^/]+)/?$'))):
        m = re.search(r'/workflows/(\d+)-?([^/]*)', u)
        put({'tool': 'n8n', 'kind': 'template_url' if m else 'integration_url', 'url': u, 'id': m.group(1) if m else None, 'name': (m.group(2) if m else u.rstrip('/').split('/')[-1]).replace('-', ' ')})
elif src == 'n8n_pages':   # n8n.io public template pages (robots.txt allows n8n.io; api.n8n.io is the part that says no)
    x = get('https://n8n.io/sitemap-workflows.xml') or ''
    urls = sorted(set(re.findall(r'<loc>([^<]+/workflows/\d+[^<]*)</loc>', x)))
    if shard == 0: put({'tool': 'n8n', 'kind': 'template_count', 'n': len(urls)})
    for i, u in enumerate(urls):
        if late(): break
        if not mine(i): continue
        h = get(u, tries=2)
        if not h: continue
        nd = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S); data = {}
        if nd:
            try: data = json.loads(nd.group(1))
            except Exception: data = {}
        js = json.dumps(data)[:200000]
        nodes = sorted(set(re.findall(r'"displayName":\s*"([^"]{2,60})"', js)))[:40]
        views = re.findall(r'"totalViews":\s*(\d+)', js)
        put({'tool': 'n8n', 'kind': 'template', 'url': u, 'title': meta(h, 'og:title'), 'desc': meta(h, 'description') or meta(h, 'og:description'),
             'apps': nodes, 'views': int(views[0]) if views else None, 'text': text_of(h)[:3000]})
        time.sleep(1.4)
elif src == 'hn':   # public talk about how people use workflow tools (HN Algolia API)
    qs = ['zapier', 'n8n', 'make.com automation', 'pipedream', 'workflow automation', 'automate my business', 'no-code automation', 'ai agent workflow', 'zapier alternative', 'integromat']
    for i, q in enumerate(qs):
        if not mine(i): continue
        for tag in ('story', 'comment'):
            for p in range(0, 20):
                if late(): break
                j = get('https://hn.algolia.com/api/v1/search?' + urllib.parse.urlencode({'query': q, 'tags': tag, 'page': p, 'hitsPerPage': 100}), js=True)
                hs = (j or {}).get('hits') or []
                if not hs: break
                for x in hs:
                    put({'tool': 'hn', 'q': q, 'kind': tag, 'id': x.get('objectID'), 'title': x.get('title'), 'text': re.sub(r'<[^>]+>', ' ', x.get('comment_text') or x.get('story_text') or '')[:3000], 'points': x.get('points'), 'created': x.get('created_at')})
                time.sleep(0.3)
elif src == 'gh_workflows':   # public n8n workflow collections on GitHub (real workflows people built)
    repos = ['Zie619/n8n-workflows', 'enescingoz/awesome-n8n-templates']
    r = repos[shard % len(repos)] if shard < len(repos) else None
    if r:
        d = r.split('/')[-1]
        if not os.path.isdir(d): subprocess.run(['git', 'clone', '--depth', '1', f'https://github.com/{r}.git', d], check=True)
        for root, _, fs in os.walk(d):
            for f in fs:
                if not f.endswith('.json') or late(): continue
                try: j = json.load(open(os.path.join(root, f), encoding='utf-8', errors='replace'))
                except Exception: continue
                ns = j.get('nodes') if isinstance(j, dict) else None
                if not ns: continue
                put({'tool': 'n8n', 'kind': 'gh_workflow', 'repo': r, 'file': f, 'name': j.get('name'), 'apps': [n.get('type') for n in ns if isinstance(n, dict)], 'n_nodes': len(ns)})
OUT.close(); print(src, shard, 'done', round(time.time() - t0), 's')
