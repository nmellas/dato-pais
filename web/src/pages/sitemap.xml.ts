import { articulos, ARTICULOS_ACTIVOS } from '../lib/articulos';
import { loadCatalog } from '../lib/catalog';
import { comunaProfiles, regionProfiles } from '../lib/profiles';

export function GET({ site }: { site?: URL }) {
  const root = (site?.href ?? 'https://datopais.cl/').replace(/\/$/, '') + import.meta.env.BASE_URL.replace(/\/$/, '');
  const { datasets } = loadCatalog();
  const pages = ['/', '/regiones', '/comunas', '/comuna/', ...(ARTICULOS_ACTIVOS ? ['/articulos'] : []), '/datos', '/api', '/descargar', '/calendario', '/comparar', '/dispersion', '/acerca', '/en/', '/en/data', '/en/api'].map((p) => ({ loc: root + p, lastmod: '' }));
  const urls = [...pages, ...datasets.map((d) => ({ loc: `${root}/datos/${d.id}/`, lastmod: d.updated })), ...datasets.map((d) => ({ loc: `${root}/en/data/${d.id}/`, lastmod: d.updated })), ...[...regionProfiles().keys()].map((c) => ({ loc: `${root}/region/${c}/`, lastmod: '' })), ...(ARTICULOS_ACTIVOS ? articulos() : []).map((a) => ({ loc: `${root}/articulos/${a.slug}/`, lastmod: '' })), ...[...comunaProfiles().keys()].map((c) => ({ loc: `${root}/comuna/${c}/`, lastmod: '' }))];
  const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls
    .map((u) => `<url><loc>${u.loc}</loc>${u.lastmod ? `<lastmod>${u.lastmod}</lastmod>` : ''}</url>`).join('\n')}\n</urlset>\n`;
  return new Response(xml, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
}
