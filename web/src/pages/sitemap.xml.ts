import { loadCatalog } from '../lib/catalog';

export function GET({ site }: { site?: URL }) {
  const root = (site?.href ?? 'https://datopais.cl/').replace(/\/$/, '') + import.meta.env.BASE_URL.replace(/\/$/, '');
  const { datasets } = loadCatalog();
  const pages = ['/', '/regiones', '/comunas', '/datos', '/api', '/descargar', '/calendario', '/fuentes', '/acerca'].map((p) => ({ loc: root + p, lastmod: '' }));
  const urls = [...pages, ...datasets.map((d) => ({ loc: `${root}/datos/${d.id}/`, lastmod: d.updated }))];
  const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls
    .map((u) => `<url><loc>${u.loc}</loc>${u.lastmod ? `<lastmod>${u.lastmod}</lastmod>` : ''}</url>`).join('\n')}\n</urlset>\n`;
  return new Response(xml, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
}
