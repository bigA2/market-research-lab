import urllib.request, gzip, re
UA = 'Mozilla/5.0 (compatible; open-research-bot/1.0; +https://github.com/bigA2/market-research-lab)'
r = urllib.request.urlopen(urllib.request.Request('https://n8n.io/sitemap-workflows.xml', headers={'User-Agent': UA, 'Accept-Encoding': 'gzip'}), timeout=25); b = r.read()
t = (gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b).decode('utf-8', 'replace')
print('LEN', len(t), 'LOCS', len(re.findall(r'<loc>', t))); print('HEAD', t[:700].replace('\n', ' '))
