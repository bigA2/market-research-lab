// Which public app websites allow being shown inside another site (iframe)? Reads X-Frame-Options and CSP frame-ancestors.
// node scan.mjs apps.tsv out.tsv   (GET, 8 s timeout, 64 at a time, no cookies, a plain bot user agent)
import fs from 'fs';
const rows = fs.readFileSync(process.argv[2], 'utf8').split('\n').filter(Boolean).map((l) => l.split('\t'));
const out = []; let i = 0;
async function one([dom, name]) {
  const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), 8000);
  try {
    const r = await fetch('https://' + dom, { redirect: 'follow', signal: ctl.signal, headers: { 'user-agent': 'Mozilla/5.0 (compatible; frame-check/1.0)' } });
    const xfo = (r.headers.get('x-frame-options') || '').toLowerCase().trim();
    const csp = r.headers.get('content-security-policy') || '', fa = (/frame-ancestors([^;]*)/i.exec(csp) || [, ''])[1].trim().toLowerCase();
    r.body?.cancel().catch(() => {});
    let v = 'frameable';
    if (/deny|sameorigin/.test(xfo)) v = 'blocked';
    if (fa) v = /(^|\s)\*(\s|$)/.test(fa) ? 'frameable' : /'none'|'self'/.test(fa) && !/https?:|\*\./.test(fa) ? 'blocked' : 'listed-only';
    out.push([dom, name, v, r.status, xfo, fa.slice(0, 80)].join('\t'));
  } catch (e) { out.push([dom, name, 'unreachable', 0, '', String(e.name)].join('\t')); }
  finally { clearTimeout(t); }
}
await Promise.all(Array.from({ length: 64 }, async () => { while (i < rows.length) await one(rows[i++]); }));
fs.writeFileSync(process.argv[3], 'domain\tname\tverdict\tstatus\tx_frame_options\tframe_ancestors\n' + out.sort().join('\n'));
const c = {}; out.forEach((l) => { const v = l.split('\t')[2]; c[v] = (c[v] || 0) + 1; }); console.log(JSON.stringify(c));
