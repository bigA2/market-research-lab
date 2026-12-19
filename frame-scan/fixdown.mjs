// Why is a catalog app down, and can it be reached another way? (20 Dec 2026) Per server: slow polite retry (one request per
// host at a time, 4 s apart, one 30 s back-off on 429), the official registry's current address for the same server name,
// and simple address variants (trailing slash, /mcp <-> /sse). Only the MCP handshake (initialize) is sent: no tools run.
import fs from 'fs';
const rows = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const INIT = JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'fansachat-health', version: '1.0' } } });
async function tryUrl(u) {
  for (let k = 0; k < 2; k++) {
    const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), 20000);
    try {
      const r = await fetch(u, { method: 'POST', signal: ctl.signal, headers: { 'content-type': 'application/json', accept: 'application/json, text/event-stream' }, body: INIT });
      const txt = (await r.text()).slice(0, 4000);
      if (r.status === 429 && k === 0) { await sleep(30000); continue; }
      if (r.ok && /"result"/.test(txt) && /protocolVersion|serverInfo|capabilities/.test(txt)) return { ok: true, code: r.status, how: 'http' };
      if (r.status === 405 || r.status === 404) {   // maybe an older SSE server: GET should open an event stream
        const c2 = new AbortController(), t2 = setTimeout(() => c2.abort(), 15000);
        try { const g = await fetch(u, { headers: { accept: 'text/event-stream' }, signal: c2.signal }); const ct = g.headers.get('content-type') || ''; g.body?.cancel().catch(() => {}); if (g.ok && /event-stream/.test(ct)) return { ok: true, code: g.status, how: 'sse' }; } catch (e) { /* not sse */ } finally { clearTimeout(t2); }
      }
      return { ok: false, code: r.status, why: [401, 402, 403].includes(r.status) ? 'needs_key_or_payment' : 'http_' + r.status };
    } catch (e) { return { ok: false, code: 0, why: String((e.cause && e.cause.code) || e.name) }; }
    finally { clearTimeout(t); }
  }
  return { ok: false, code: 429, why: 'rate_limited' };
}
async function registryUrls(name) {
  try { const r = await fetch('https://registry.modelcontextprotocol.io/v0/servers?search=' + encodeURIComponent(name) + '&limit=20'); const j = await r.json();
    return [...new Set((j.servers || []).map((s) => s.server || s).filter((s) => s.name === name).flatMap((s) => (s.remotes || []).map((x) => x.url)).filter(Boolean))]; } catch (e) { return []; }
}
function variants(u) { const v = [u]; v.push(u.endsWith('/') ? u.slice(0, -1) : u + '/'); if (/\/mcp\/?$/.test(u)) v.push(u.replace(/\/mcp\/?$/, '/sse')); if (/\/sse\/?$/.test(u)) v.push(u.replace(/\/sse\/?$/, '/mcp')); return v; }
const byHost = {}; rows.forEach((r) => { let h = 'x'; try { h = new URL(r.url).host; } catch (e) {} (byHost[h] = byHost[h] || []).push(r); });
const out = [], hosts = Object.keys(byHost); let hi = 0;
await Promise.all(Array.from({ length: 16 }, async () => { while (hi < hosts.length) { const list = byHost[hosts[hi++]];
  for (const r of list) {
    const reg = await registryUrls(r.name), cands = [...new Set([...reg, ...variants(r.url)])];
    let res = null, used = null;
    for (const u of cands) { res = await tryUrl(u); used = u; if (res.ok) break; await sleep(4000); }
    out.push({ app: r.app, name: r.name, old_url: r.url, new_url: res.ok && used !== r.url ? used : null, ok: res.ok, how: res.how || null, code: res.code, why: res.ok ? null : res.why, registry_moved: reg.length > 0 && !reg.includes(r.url) });
    await sleep(4000);
  } } }));
fs.writeFileSync(process.argv[3], JSON.stringify(out, null, 0));
const c = {}; out.forEach((o) => { const k = o.ok ? (o.new_url ? 'fixed_new_address' : 'back_up') : o.why; c[k] = (c[k] || 0) + 1; }); console.log(JSON.stringify(c));
