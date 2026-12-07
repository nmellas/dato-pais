// Prueba local: node test.mjs (usa los datos publicados en datopais.cl)
import w from './src/index.js';
const call = async (body) => (await w.fetch(new Request('https://x/mcp', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }))).json();
console.log((await call({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2025-06-18' } })).result.serverInfo);
console.log((await call({ jsonrpc: '2.0', id: 2, method: 'tools/list' })).result.tools.map((t) => t.name));
const b = await call({ jsonrpc: '2.0', id: 3, method: 'tools/call', params: { name: 'buscar_series', arguments: { consulta: 'desocupacion', nivel: 'region', limite: 3 } } });
console.log(JSON.parse(b.result.content[0].text).map((x) => x.id));
const o = await call({ jsonrpc: '2.0', id: 4, method: 'tools/call', params: { name: 'obtener_serie', arguments: { id: 'ene-desocupacion-regional', region: 'Ñuble', desde: '2026-01' } } });
const r = JSON.parse(o.result.content[0].text); console.log(r.filas, r.data.at(-1));
