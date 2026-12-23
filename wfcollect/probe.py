import urllib.request, gzip
UA = 'Mozilla/5.0 (compatible; open-research-bot/1.0; +https://github.com/bigA2/market-research-lab)'
for u in ['https://api.n8n.io/api/templates/search?page=1&rows=5', 'https://api.n8n.io/templates/search?page=1&rows=5', 'https://n8n.io/robots.txt',
          'https://zapier.com/robots.txt', 'https://zapier.com/sitemap.xml', 'https://zapier.com/apps', 'https://zapier.com/api/v4/apps/?limit=5',
          'https://www.make.com/robots.txt', 'https://www.make.com/sitemap.xml', 'https://www.make.com/en/integrations']:
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA, 'Accept-Encoding': 'gzip'}), timeout=25); b = r.read()
        if r.headers.get('Content-Encoding') == 'gzip': b = gzip.decompress(b)
        print('OK', r.status, u, len(b), b[:300].decode('utf-8', 'replace').replace('\n', ' '))
    except Exception as e: print('ERR', u, str(e)[:120])
