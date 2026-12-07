import { loadCatalog, TOPICS, GEO, FREQ } from '../lib/catalog';

// Índice para modelos de lenguaje (convención llms.txt): qué hay y cómo leerlo, en texto plano.
export function GET({ site }: { site?: URL }) {
  const { datasets, generated } = loadCatalog() as any;
  const root = (site?.href ?? 'https://datopais.cl/').replace(/\/$/, '') + import.meta.env.BASE_URL.replace(/\/$/, '');
  const byTopic = new Map<string, any[]>();
  for (const d of datasets) byTopic.set(d.topic, [...(byTopic.get(d.topic) ?? []), d]);
  const lines = [
    '# Dato País',
    '',
    `> Datos económicos y sociales de Chile (${datasets.length} series) reunidos desde fuentes oficiales: Banco Central, INE, CMF, Banco Mundial, FMI, OCDE, CEPAL y otras. Archivos estáticos JSON/CSV, sin clave ni límite. Actualizado: ${generated ?? ''}.`,
    '',
    '## Cómo leer los datos',
    '',
    `- Catálogo completo con metadatos: ${root}/data/catalog.json (campo datasets: id, title, description, topic, geo_level [pais|region|comuna], frequency [D|M|Q|A], unit, source, source_url, license, citation, last_observation, files)`,
    `- Una serie en JSON: ${root}/data/series/{id}.json → {"meta": {...}, "data": [{"date", "value", "region_code"?, "region"?, "comuna_code"?, "comuna"?}]}`,
    `- Una serie en CSV: ${root}/data/series/{id}.csv (3 líneas de comentario "#" con fuente, cita y licencia; luego encabezado)`,
    '- Fechas: D=AAAA-MM-DD, M=AAAA-MM, Q=AAAA-Qn, A=AAAA. Regiones: código 01-16. Comunas: código CUT de 5 dígitos (texto).',
    '- Cita siempre la fuente original (campo citation) y respeta su licencia (campo license).',
    `- Documentación para personas: ${root}/api`,
    '- English version for researchers: https://datopais.cl/en/ (catalog with English titles: https://datopais.cl/en/data)',
    '- Base completa (ZIP con todos los CSV, mensual) en Zenodo: https://doi.org/10.5281/zenodo.24929455',
    '- Servidor MCP remoto (sin clave): https://mcp.datopais.cl/mcp — herramientas buscar_series, describir_serie y obtener_serie',
    '',
  ];
  for (const [t, ds] of [...byTopic.entries()].sort()) {
    lines.push(`## ${TOPICS[t] ?? t}`, '');
    for (const d of ds) lines.push(`- [${d.title}](${root}/data/series/${d.id}.json): ${GEO[d.geo_level] ?? d.geo_level}, ${(FREQ[d.frequency] ?? d.frequency).toLowerCase()}, ${d.unit}; ${d.source_short ?? d.source}, último dato ${d.last_observation ?? '—'}. id=${d.id}`);
    lines.push('');
  }
  return new Response(lines.join('\n'), { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
}
