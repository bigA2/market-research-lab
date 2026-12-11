# FansaChat OCR (11 Dec). Our own variant built from the REA study of RapidOCR / OnnxOCR / PaddleOCR / MinerU:
# - one CPU engine (PP-OCR models on ONNX Runtime, Apache-2.0), loaded once, no GPU, no paid API;
# - a cascade like MinerU's: fast pass first, and only when confidence is low a second pass on a cleaned, upscaled image;
# - a router per job type that turns raw lines into what FansaChat needs:
#     screenshot -> the error text + the autofix kind (auth_expired / transient / app_changed / user_data),
#     receipt    -> vendor, date, total, currency,
#     table      -> rows/columns rebuilt from box geometry (the layout step dots.ocr / MinerU do with big models).
# Usage: python fansa_ocr.py <image> [screenshot|receipt|table|auto]
import re, sys, time, json
from PIL import Image, ImageOps
import numpy as np
from rapidocr import RapidOCR

_ENGINE = None
def engine():
    global _ENGINE
    if _ENGINE is None: _ENGINE = RapidOCR(params={'Global.use_cls': False, 'Global.log_level': 'error'})  # text in app screens is upright: skip the angle model
    return _ENGINE

def _run(img):
    r = engine()(np.array(img.convert('RGB')))
    if r is None or r.boxes is None: return []
    return [{'text': t, 'conf': float(s), 'box': b.tolist()} for t, s, b in zip(r.txts, r.scores, r.boxes)]

def read_lines(path, min_conf=0.85):
    """Cascade: fast pass; if mean confidence < min_conf, retry on a grey, auto-contrast, 2x image and keep the better pass."""
    img = Image.open(path); t0 = time.perf_counter(); lines = _run(img); passes = 1
    mean = lambda L: sum(x['conf'] for x in L) / len(L) if L else 0
    if mean(lines) < min_conf:
        g = ImageOps.autocontrast(ImageOps.grayscale(img)); g = g.resize((g.width * 2, g.height * 2), Image.LANCZOS)
        alt = _run(g); passes = 2
        if mean(alt) > mean(lines): lines = alt
    lines.sort(key=lambda x: (round(x['box'][0][1] / 12), x['box'][0][0]))
    return lines, {'ms': round((time.perf_counter() - t0) * 1000), 'passes': passes, 'conf': round(mean(lines), 3)}

# Same words the autofix classifier uses (functions/_lib/runfix.js classifyRun), so a pasted error screenshot gets the same fix path.
KINDS = [('auth_expired', r'\b401\b|token (has )?expired|expired token|invalid_grant|unauthori[sz]ed|reconnect|invalid credentials'),
         ('transient', r'\b(429|500|502|503|504)\b|timed? ?out|rate.?limit|too many requests|service unavailable|bad gateway|econnreset'),
         ('app_changed', r'\b(404|410)\b|unknown field|no longer (supported|available)|deprecated|does not exist'),
         ('user_data', r'\b(400|422)\b|required|missing (field|value)|invalid (email|phone|date)|validation')]
def screenshot(lines):
    text = ' '.join(x['text'] for x in lines); low = text.lower()
    kind = next((k for k, rx in KINDS if re.search(rx, low)), 'unknown')
    err = next((x['text'] for x in lines if re.search(r'error|failed|denied|expired|invalid|timeout', x['text'], re.I)), '')
    return {'error_line': err, 'autofix_kind': kind}

MONEY = r'(\d{1,3}(?:[,\s]\d{3})*(?:\.\d{2})|\d+\.\d{2})'
def receipt(lines):
    texts = [x['text'] for x in lines]; total = None
    for t in reversed(texts):
        if re.search(r'\b(grand )?total\b|amount due|balance', t, re.I):
            m = re.findall(MONEY, t); total = m[-1] if m else None
            if total: break
    date = next((m.group(0) for t in texts for m in [re.search(r'\b\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}\b', t)] if m), None)
    cur = next((c for t in texts for c, rx in (('BDT', r'৳|\bBDT\b|\bTk\b'), ('USD', r'\$|\bUSD\b'), ('EUR', r'€|\bEUR\b')) if re.search(rx, t)), None)
    return {'vendor': texts[0] if texts else None, 'date': date, 'total': total and total.replace(',', '').replace(' ', ''), 'currency': cur}

def table(lines):
    """Rows = boxes whose vertical centres are within half a line height; columns = order by x. No model needed."""
    if not lines: return []
    items = sorted(({'t': x['text'], 'y': sum(p[1] for p in x['box']) / 4, 'x': x['box'][0][0], 'h': abs(x['box'][2][1] - x['box'][0][1]) or 10} for x in lines), key=lambda i: i['y'])
    rows, cur = [], [items[0]]
    for it in items[1:]:
        if abs(it['y'] - cur[-1]['y']) <= max(it['h'], cur[-1]['h']) / 2: cur.append(it)
        else: rows.append(cur); cur = [it]
    rows.append(cur)
    return [[c['t'] for c in sorted(r, key=lambda c: c['x'])] for r in rows]

def guess(lines):
    t = ' '.join(x['text'] for x in lines).lower()
    if re.search(r'total|subtotal|receipt|invoice|vat|tax', t): return 'receipt'
    if re.search(r'error|failed|\b(401|403|404|429|500|502|503)\b|expired', t): return 'screenshot'
    return 'table'

def ocr(path, job='auto'):
    lines, meta = read_lines(path)
    job = guess(lines) if job == 'auto' else job
    out = {'screenshot': screenshot, 'receipt': receipt, 'table': table}[job](lines)
    return {'job': job, 'result': out, 'lines': [x['text'] for x in lines], **meta}

if __name__ == '__main__':
    print(json.dumps(ocr(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'auto'), ensure_ascii=False, indent=1))
