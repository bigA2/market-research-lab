// Which public app websites allow being shown inside another site (iframe)? Reads X-Frame-Options and CSP frame-ancestors.
// node scan.mjs in.tsv out.tsv   env: TMO (ms, default 8000), PAR (parallel, default 64), RETRY=1 (also try www. and http://)
import fs from 'fs';
const rows = fs.readFileSync(process.argv[2], 'utf8').split('\n').filter(Boolean).map((l) => l.split('\t'));
const TMO = +(process.env.TMO || 8000), PAR = +(process.env.PAR || 64);
const URLS = (d) => process.env.RETRY ? ['https://' + d, 'https://www.' + d, 'http://' + d] : ['https://' + d];
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36';
const out = []; let i = 0;
async function get(u) { const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), TMO); try { return await fetch(u, { redirect: 'follow', signal: ctl.signal, headers: { 'user-agent': UA } }); } finally { clearTimeout(t); } }
function judge(dom, name, r) {
  const xfo = (r.headers.get('x-frame-options') || '').toLowerCase().trim();
  const csp = r.headers.get('content-security-policy') || '', fa = (/frame-ancestors([^;]*)/i.exec(csp) || [, ''])[1].trim().toLowerCase();
  r.body?.cancel().catch(() => {});
  let v = 'frameable';
  if (/deny|sameorigin/.test(xfo)) v = 'blocked';
  if (fa) v = /(^|\s)\*(\s|$)/.test(fa) ? 'frameable' : /'none'|'self'/.test(fa) && !/https?:|\*\./.test(fa) ? 'blocked' : 'listed-only';
  out.push([dom, name, v, r.status, xfo, fa.slice(0, 80)].join('\t'));
}
async function one([dom, name]) {
  let last = null;
  for (const u of URLS(dom)) { try { return judge(dom, name, await get(u)); } catch (e) { last = e; } }
  out.push([dom, name, 'unreachable', 0, '', String(last && ((last.cause && last.cause.code) || last.name))].join('\t'));
}
await Promise.all(Array.from({ length: PAR }, async () => { while (i < rows.length) await one(rows[i++]); }));
fs.writeFileSync(process.argv[3], 'domain\tname\tverdict\tstatus\tx_frame_options\tframe_ancestors\n' + out.sort().join('\n'));
const c = {}; out.forEach((l) => { const v = l.split('\t')[2]; c[v] = (c[v] || 0) + 1; }); console.log(JSON.stringify(c));
