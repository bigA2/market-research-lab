"""Free study job (16 Dec 2026): transcripts only (no video download, no AI here).
1. the SEO course the founder shared; 2. top-viewed recent videos per topic (yt-dlp search, top 3 by views, 2025+).
-> out/index.json + out/<id>.txt (plain transcript text)."""
import glob, json, os, re, subprocess
os.makedirs('out', exist_ok=True)
SEED = ['F8Ab89H5IC4']
TOPICS = {
  'aeo': 'answer engine optimization AEO tutorial',
  'geo': 'generative engine optimization GEO rank in ChatGPT',
  'aio': 'AI overviews SEO how to get cited AI search',
  'sxo': 'search experience optimization SXO',
  'new_site_fast': 'rank new website fast google search console 2026',
}
def meta(q, n=12):
    r = subprocess.run(['yt-dlp', '--flat-playlist', '-J', f'ytsearch{n}:{q}'], capture_output=True, text=True)
    try: return json.loads(r.stdout).get('entries') or []
    except Exception: print('search failed', q, r.stderr[-200:]); return []
def detail(vid):
    r = subprocess.run(['yt-dlp', '-J', '--skip-download', f'https://www.youtube.com/watch?v={vid}'], capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except Exception: print('detail failed', vid, r.stderr[-200:]); return None
def subs(vid):
    subprocess.run(['yt-dlp', '--skip-download', '--write-auto-subs', '--write-subs', '--sub-langs', 'en.*,en', '--sub-format', 'vtt',
                    '-o', f'out/{vid}.%(ext)s', f'https://www.youtube.com/watch?v={vid}'], capture_output=True, text=True)
    f = sorted(glob.glob(f'out/{vid}*.vtt'))
    if not f: return 0
    lines, last = [], None
    for l in open(f[0], encoding='utf8', errors='ignore'):
        l = re.sub(r'<[^>]+>', '', l).strip()
        if not l or '-->' in l or l.startswith(('WEBVTT', 'Kind:', 'Language:')) or l == last: continue
        lines.append(l); last = l
    for x in f: os.remove(x)
    open(f'out/{vid}.txt', 'w', encoding='utf8').write(' '.join(lines)); return len(lines)
index = []
for vid in SEED:
    d = detail(vid) or {}
    index.append({'topic': 'seed_course', 'id': vid, 'title': d.get('title'), 'views': d.get('view_count'), 'date': d.get('upload_date'), 'lines': subs(vid)})
for topic, q in TOPICS.items():
    cands = []
    for e in meta(q):
        d = detail(e['id'])
        if d and (d.get('upload_date') or '0') >= '20250101' and (d.get('duration') or 0) >= 240: cands.append(d)
    for d in sorted(cands, key=lambda d: -(d.get('view_count') or 0))[:3]:
        index.append({'topic': topic, 'id': d['id'], 'title': d.get('title'), 'channel': d.get('channel'), 'views': d.get('view_count'),
                      'date': d.get('upload_date'), 'minutes': round((d.get('duration') or 0) / 60), 'lines': subs(d['id'])})
json.dump(index, open('out/index.json', 'w'), indent=1); print(json.dumps(index, indent=1))
