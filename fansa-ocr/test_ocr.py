# Fictional test images only (demo-data rule). Run: python test_ocr.py
import os, time, json
from PIL import Image, ImageDraw, ImageFont
import fansa_ocr as F
D = os.path.join(os.path.dirname(__file__), 'samples'); os.makedirs(D, exist_ok=True)
def font(n):
    for f in ('C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/segoeui.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f, n)
    return ImageFont.load_default()
def make(name, rows, size=(760, 300), fg=(20, 20, 20), bg=(255, 255, 255), cols=None):
    im = Image.new('RGB', size, bg); d = ImageDraw.Draw(im); f = font(26)
    for i, r in enumerate(rows):
        if cols: [d.text((30 + j * 230, 25 + i * 50), c, font=f, fill=fg) for j, c in enumerate(r)]
        else: d.text((30, 25 + i * 50), r, font=f, fill=fg)
    p = os.path.join(D, name); im.save(p); return p
cases = [
 (make('err_slack.png', ['Workflow "New leads" failed', 'Slack step: Error 401', 'token expired, please reconnect']), 'auto',
  lambda r: r['job'] == 'screenshot' and r['result']['autofix_kind'] == 'auth_expired'),
 (make('err_sheets.png', ['Run failed at step 3', 'Google Sheets: 503 Service Unavailable']), 'auto',
  lambda r: r['result']['autofix_kind'] == 'transient'),
 (make('receipt.png', ['Bluebird Cafe Example', 'Date 2026-12-11', 'Latte        4.50', 'Bagel        3.25', 'TOTAL  $7.75'], size=(600, 300)), 'auto',
  lambda r: r['job'] == 'receipt' and r['result']['total'] == '7.75' and r['result']['date'] == '2026-12-11' and r['result']['currency'] == 'USD'),
 (make('table.png', [['Name', 'Plan', 'Seats'], ['Acme Example', 'Pro', '5'], ['Demo Shop', 'Team', '12']], cols=True), 'table',
  lambda r: len(r['result']) == 3 and r['result'][1] == ['Acme Example', 'Pro', '5'] and r['result'][2][2] == '12'),
 (make('faint.png', ['Notion step failed', 'Error 404 unknown field Status'], fg=(185, 185, 185), bg=(235, 235, 235)), 'screenshot',
  lambda r: r['result']['autofix_kind'] == 'app_changed'),
]
F.engine(); ok = 0; ms = []
for p, job, chk in cases:
    r = F.ocr(p, job); good = chk(r); ok += good; ms.append(r['ms'])
    print('ok  ' if good else 'FAIL', os.path.basename(p), r['job'], json.dumps(r['result'], ensure_ascii=False)[:110], f"{r['ms']} ms passes={r['passes']} conf={r['conf']}")
ms.sort(); print(f'OCR SCORE {ok}/{len(cases)}  median {ms[len(ms)//2]} ms  max {ms[-1]} ms (Pentium N4200, no AVX, CPU only)')
raise SystemExit(0 if ok == len(cases) else 1)
