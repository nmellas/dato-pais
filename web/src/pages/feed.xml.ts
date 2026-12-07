import { loadCatalog } from '../lib/catalog';

// RSS con las 60 series de dato más reciente: sirve como alerta de nuevas publicaciones.
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
export function GET({ site }: { site?: URL }) {
  const root = (site?.href ?? 'https://datopais.cl/').replace(/\/$/, '') + import.meta.env.BASE_URL.replace(/\/$/, '');
  const { datasets, generated } = loadCatalog() as any;
  // Orden por inicio del período del último dato (AAAA-MM-DD) y luego por fecha de extracción
  const key = (d: any) => {
    const s = String(d.last_observation ?? '');
    const q = s.match(/^(\d{4})-Q(\d)$/);
    return (q ? `${q[1]}-${String(+q[2] * 3 - 2).padStart(2, '0')}-01` : s.length === 4 ? `${s}-01-01` : s.length === 7 ? `${s}-01` : s) + d.updated;
  };
  const items = datasets.filter((d: any) => !d.projection_from).sort((a, b) => key(b).localeCompare(key(a))).slice(0, 60);
  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>Dato País: datos actualizados</title><link>${root}/</link>
<description>Series económicas de Chile con su último dato publicado.</description><language>es-cl</language>
<lastBuildDate>${new Date(generated ?? Date.now()).toUTCString()}</lastBuildDate>
${items.map((d: any) => `<item><title>${esc(d.title)}: dato ${esc(String(d.last_observation ?? ''))}</title><link>${root}/datos/${d.id}/</link><guid isPermaLink="false">${d.id}@${esc(String(d.last_observation ?? ''))}</guid><description>${esc(`${d.source}. Último dato: ${d.last_observation}. Unidad: ${d.unit}.`)}</description><pubDate>${new Date(d.updated + 'T12:00:00Z').toUTCString()}</pubDate></item>`).join('\n')}
</channel></rss>
`;
  return new Response(xml, { headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' } });
}
