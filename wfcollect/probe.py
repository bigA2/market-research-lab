import urllib.request, gzip, re
UA = 'Mozilla/5.0 (compatible; open-research-bot/1.0; +https://github.com/bigA2/market-research-lab)'
def g(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA, 'Accept-Encoding': 'gzip'}), timeout=25); b = r.read()
        return r.status, (gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b).decode('utf-8', 'replace')
    except Exception as e: return str(e)[:80], ''
for u in ['https://n8n.io/sitemap_index.xml', 'https://n8n.io/sitemap.xml', 'https://n8n.io/workflows/', 'https://n8n.io/workflows/1-test/', 'https://www.reddit.com/robots.txt']:
    s, t = g(u); print('URL', u, s, len(t), re.findall(r'<loc>([^<]+)</loc>', t)[:8], t[:200].replace('\n', ' ') if 'reddit' in u else '')
