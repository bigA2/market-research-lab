import sys, re, json
sys.argv = ['x', 'n8n_templates', '0', '1']
import urllib.robotparser
rp = urllib.robotparser.RobotFileParser(); rp.set_url('https://api.n8n.io/robots.txt'); rp.read()
print('n8n robots can_fetch', rp.can_fetch('Mozilla/5.0 (compatible; open-research-bot/1.0)', 'https://api.n8n.io/api/templates/search?page=1&rows=100'))
import urllib.request, gzip
def g(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (compatible; open-research-bot/1.0)', 'Accept-Encoding': 'gzip'}), timeout=25); b = r.read()
    return (gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b).decode('utf-8', 'replace')
j = json.loads(g('https://api.n8n.io/api/templates/search?page=2&rows=100')); print('n8n page2', len(j.get('workflows') or []), list(j.keys()))
x = g('https://www.make.com/sitemap.xml'); locs = re.findall(r'<loc>([^<]+)</loc>', x); print('make locs', len(locs), locs[:5], [l for l in locs if 'integr' in l][:5])
