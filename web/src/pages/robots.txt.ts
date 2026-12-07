export function GET({ site }: { site?: URL }) {
  const root = (site?.href ?? 'https://datopais.cl/').replace(/\/$/, '') + import.meta.env.BASE_URL.replace(/\/$/, '');
  return new Response(`User-agent: *\nAllow: /\n\nSitemap: ${root}/sitemap.xml\n`, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
}
