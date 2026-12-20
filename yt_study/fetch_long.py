"""Long-video study (20 Dec 2026): the 3 most-viewed 1h+ courses on AEO / GEO / AI Overviews / SXO not studied before.
Transcripts only (no video, no AI, no keys). -> out/index.json + out/<id>.txt"""
import glob, json, os, re, subprocess
os.makedirs('out', exist_ok=True)
DONE = {'F8Ab89H5IC4','uza9GX0E2mw','58MR03s0ev8','PmKPtCUZlCE','bhTo8fDmr5I','TrAVBTFiDQ0','FC-6ePHxrwY','42O28p5Yvb4','rtrLA42XRog',
        'ioCnMSTvFGY','MMfKOCMfwnk','V1Se0Czz6EI','7DRO4rEIHDk','RyM81wyJS7c','S9J9yJbZu4I'}
Q = ['AEO full course 2026', 'generative engine optimization full course', 'GEO course rank in ChatGPT Perplexity full',
     'AI overviews SEO full course 2026', 'AI SEO full course 2026 LLM visibility', 'search experience optimization SXO full course',
     'answer engine optimization masterclass', 'AI search optimization workshop 2026']
def search(q, n=25):
    r = subprocess.run(['yt-dlp', '--flat-playlist', '-J', f'ytsearch{n}:{q}'], capture_output=True, text=True)
    try: return json.loads(r.stdout).get('entries') or []
    except Exception: print('search failed', q, r.stderr[-300:]); return []
cand = {}
for q in Q:
    for e in search(q):
        d, v = e.get('duration') or 0, e.get('view_count') or 0
        if e.get('id') and e['id'] not in DONE and d >= 3600: cand[e['id']] = {'id': e['id'], 'title': e.get('title'), 'views': v, 'dur_min': round(d / 60), 'q': q}
    print('searched', q, len(cand), flush=True)
top = sorted(cand.values(), key=lambda x: -x['views'])
json.dump(top[:20], open('out/candidates.json', 'w'), indent=1)
got = []
for c in top:
    if len(got) == 3: break
    subprocess.run(['yt-dlp', '--skip-download', '--write-auto-subs', '--write-subs', '--sub-langs', 'en.*,en', '--sub-format', 'vtt',
                    '-o', f"out/{c['id']}.%(ext)s", f"https://www.youtube.com/watch?v={c['id']}"], capture_output=True, text=True)
    f = sorted(glob.glob(f"out/{c['id']}*.vtt"))
    if not f: print('no subs', c['id']); continue
    lines, last = [], None
    for l in open(f[0], encoding='utf8', errors='ignore'):
        l = re.sub(r'<[^>]+>', '', l).strip()
        if not l or '-->' in l or l.startswith(('WEBVTT', 'Kind:', 'Language:')) or l == last: continue
        lines.append(l); last = l
    open(f"out/{c['id']}.txt", 'w', encoding='utf8').write(' '.join(lines)); [os.remove(x) for x in f]
    c['chars'] = sum(len(x) for x in lines); got.append(c); print('got', c, flush=True)
json.dump(got, open('out/index.json', 'w'), indent=1); print('DONE', len(got))
