// Servidor MCP remoto de Dato País (Cloudflare Worker, transporte «Streamable HTTP» sin estado).
// Lee los mismos archivos públicos de https://datopais.cl/data; no guarda datos de usuarios ni requiere clave.
const BASE = 'https://datopais.cl/data';
const VERSION = '1.0.0';

async function getJSON(path) {
  const r = await fetch(`${BASE}/${path}`, { cf: { cacheTtl: 3600, cacheEverything: true }, headers: { 'User-Agent': 'datopais-mcp-worker/1.0' } });
  if (!r.ok) throw new Error(r.status === 404 ? `no existe ${path}` : `error ${r.status} al leer ${path}`);
  return JSON.parse((await r.text()).replace(/^﻿/, ''));
}
const norm = (s) => String(s ?? '').normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase();
const catalog = async () => (await getJSON('catalog.json')).datasets;

async function buscar_series({ consulta, nivel, limite = 20 }) {
  const words = norm(consulta).split(/\s+/).filter(Boolean);
  const out = [];
  for (const d of await catalog()) {
    if (nivel && d.geo_level !== nivel) continue;
    const hay = norm([d.id, d.title, d.description, d.source, d.topic].join(' '));
    if (!words.length || !words.every((w) => hay.includes(w))) continue;
    const t = norm(d.title);
    out.push([words.reduce((s, w) => s + hay.split(w).length - 1 + (t.includes(w) ? 5 : 0), 0), d]);
  }
  out.sort((a, b) => b[0] - a[0]);
  return out.slice(0, Math.min(+limite || 20, 100)).map(([, d]) => ({ id: d.id, title: d.title, geo_level: d.geo_level, frequency: d.frequency, unit: d.unit, source: d.source, last_observation: d.last_observation, url: `https://datopais.cl/datos/${d.id}/` }));
}
async function describir_serie({ id }) {
  return (await catalog()).find((d) => d.id === id) ?? { error: `no existe la serie ${id}; búscala con buscar_series` };
}
async function obtener_serie({ id, desde, hasta, region, comuna, max_filas = 2000 }) {
  if (!/^[a-z0-9_.-]+$/i.test(id ?? '')) throw new Error('id inválido');
  const s = await getJSON(`series/${id}.json`);
  let rows = s.data;
  if (desde) rows = rows.filter((r) => String(r.date) >= desde);
  if (hasta) rows = rows.filter((r) => String(r.date) <= hasta);
  const has = (v, ...ks) => ks.some((k) => r_eq(v, k));
  const r_eq = (v, k) => norm(v) === norm(k);
  if (region) rows = rows.filter((r) => has(region, r.region_code, r.region));
  if (comuna) rows = rows.filter((r) => has(comuna, r.comuna_code, r.comuna));
  const max = Math.min(+max_filas || 2000, 10000);
  const m = s.meta ?? {};
  const res = { id, title: m.title, unit: m.unit, citation: m.citation, license: m.license, url: `https://datopais.cl/datos/${id}/`, filas: rows.length, data: rows.slice(-max) };
  if (rows.length > max) res.aviso = `se devolvieron las últimas ${max} filas; usa desde/hasta para acotar`;
  return res;
}

const TOOLS = {
  buscar_series: [buscar_series, "Busca series de Dato País por palabras (ej. 'desempleo', 'imacec', 'pobreza comuna'). nivel opcional: pais, region o comuna.",
    { consulta: { type: 'string' }, nivel: { type: 'string', enum: ['pais', 'region', 'comuna'] }, limite: { type: 'integer' } }, ['consulta']],
  describir_serie: [describir_serie, 'Metadatos completos de una serie: fuente, unidad, notas metodológicas, licencia y cita.', { id: { type: 'string' } }, ['id']],
  obtener_serie: [obtener_serie, 'Observaciones de una serie, con filtros opcionales de fecha (desde/hasta en el formato de la serie: AAAA, AAAA-MM, AAAA-Qn o AAAA-MM-DD), región (código 01-16 o nombre) o comuna (código CUT o nombre).',
    { id: { type: 'string' }, desde: { type: 'string' }, hasta: { type: 'string' }, region: { type: 'string' }, comuna: { type: 'string' }, max_filas: { type: 'integer' } }, ['id']],
};

async function handle(msg) {
  const { method: m, id, params = {} } = msg ?? {};
  const ok = (result) => ({ jsonrpc: '2.0', id, result });
  if (m === 'initialize') return ok({ protocolVersion: params.protocolVersion ?? '2025-06-18', capabilities: { tools: {} }, serverInfo: { name: 'datopais', version: VERSION },
    instructions: 'Datos económicos y sociales de Chile desde fuentes oficiales (INE, Banco Central, CASEN, etc.). Busca con buscar_series y luego usa obtener_serie. Cita siempre el campo citation y enlaza url.' });
  if (m === 'tools/list') return ok({ tools: Object.entries(TOOLS).map(([name, t]) => ({ name, description: t[1], inputSchema: { type: 'object', properties: t[2], required: t[3] }, annotations: { readOnlyHint: true, openWorldHint: false } })) });
  if (m === 'tools/call') {
    const t = TOOLS[params.name];
    if (!t) return { jsonrpc: '2.0', id, error: { code: -32602, message: `herramienta desconocida: ${params.name}` } };
    try { return ok({ content: [{ type: 'text', text: JSON.stringify(await t[0](params.arguments ?? {})) }] }); }
    catch (e) { return ok({ content: [{ type: 'text', text: `Error: ${e.message}` }], isError: true }); }
  }
  if (m === 'ping') return ok({});
  if (id === undefined || id === null) return null; // notificación
  return { jsonrpc: '2.0', id, error: { code: -32601, message: `método no soportado: ${m}` } };
}

const CORS = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'POST, GET, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type, Accept, Mcp-Session-Id, Mcp-Protocol-Version', 'Access-Control-Expose-Headers': 'Mcp-Session-Id' };
const json = (body, status = 200) => new Response(body === null ? null : JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json; charset=utf-8', ...CORS } });

export default {
  async fetch(req) {
    const url = new URL(req.url);
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
    if (url.pathname === '/' && req.method === 'GET') return new Response('Servidor MCP de Dato País. Conéctalo en tu asistente de IA con la dirección https://mcp.datopais.cl/mcp — instrucciones en https://datopais.cl/api', { headers: { 'Content-Type': 'text/plain; charset=utf-8', ...CORS } });
    if (url.pathname !== '/mcp') return json({ error: 'no encontrado' }, 404);
    if (req.method === 'GET') return new Response(null, { status: 405, headers: { Allow: 'POST', ...CORS } }); // sin flujo SSE: servidor sin estado
    if (req.method !== 'POST') return json({ error: 'método no permitido' }, 405);
    let body;
    try { body = await req.json(); } catch { return json({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'JSON inválido' } }, 400); }
    if (Array.isArray(body)) {
      const out = (await Promise.all(body.map(handle))).filter(Boolean);
      return out.length ? json(out) : new Response(null, { status: 202, headers: CORS });
    }
    const out = await handle(body);
    return out ? json(out) : new Response(null, { status: 202, headers: CORS });
  },
};
