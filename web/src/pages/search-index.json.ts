import fs from 'node:fs';
import path from 'node:path';
import { loadCatalog, loadSeries, TOPICS, GEO, FREQ } from '../lib/catalog';
import { TOPIC_TAGS, SOURCE_TAGS, RULES, REGION_TAGS, GRAN_SANTIAGO } from '../lib/tags';

const norm = (s: string) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase();

export function GET() {
  const { datasets } = loadCatalog();
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  const out: any[] = [];

  // Páginas del sitio
  const pages = [
    ['Inicio', '/', 'home', 'Portada con el buscador y los últimos datos', 'inicio portada principal home'],
    ['Mapa regional', '/regiones', 'map', '16 regiones, ranking y evolución', 'mapa regiones regional territorio comparar regiones coropletico'],
    ['Gran Santiago, comuna por comuna', '/comunas', 'map', 'Mapa comunal (Gran Santiago y resto de Chile)', 'mapa comunas comunal santiago gran santiago municipios barrios'],
    ['Ficha de tu comuna', '/comuna/', 'map', 'Todos los indicadores de cada comuna y su posición en el país', 'ficha comunal mi comuna fichas comunas indicadores comunales perfil comunal'],
    ['Artículos: Chile en datos', '/articulos', 'book', 'Rankings con contexto: pobreza, desempleo, regiones, municipios, envejecimiento', 'articulos chile en datos rankings top comunas mas pobres desempleo regiones ricas envejecidas municipios brecha'],
    ['Catálogo de datos', '/datos', 'list', 'Todas las series con filtros', 'catalogo lista todas las series descargar datasets bases de datos'],
    ['Acerca de', '/acerca', 'book', 'Qué es Dato País, origen de los datos, licencias y método', 'acerca de quienes somos contacto fuentes metodologia licencias citar como citar origen'],
  ];
  for (const [t, u, ic, sub, tags] of pages) out.push({ k: 'pagina', t, u: base + u, ic, sub, g: norm(tags) });

  // Series
  for (const d of datasets) {
    const hay = `${d.id} ${d.title}`.toLowerCase();
    const tags = new Set<string>([...(TOPIC_TAGS[d.topic] ?? []), ...(SOURCE_TAGS[d.source_short ?? ''] ?? []), d.source, d.unit, GEO[d.geo_level], FREQ[d.frequency] ?? '']);
    const kw = new Set<string>();
    for (const [re, ts] of RULES) if (re.test(hay)) ts.forEach((x) => { tags.add(x); kw.add(x); });
    if (d.geo_level === 'region') ['por región', 'regional', 'regiones', 'mapa'].forEach((x) => tags.add(x));
    if (d.geo_level === 'comuna') ['por comuna', 'comunal', 'comunas', 'municipal', 'mapa', 'Santiago'].forEach((x) => tags.add(x));
    const rows = loadSeries(d).filter((r) => r.value != null);
    let spark: number[] = [], last: number | null = null;
    if (d.geo_level === 'pais') {
      const hist = d.projection_from ? rows.filter((r) => r.date < d.projection_from!) : rows;
      const tail = hist.slice(-40);
      const step = Math.max(1, Math.floor(tail.length / 24));
      spark = tail.filter((_, i) => i % step === 0).map((r) => +(+r.value!).toPrecision(4));
      last = hist.at(-1)?.value ?? null;
    }
    out.push({
      k: 'serie', id: d.id, t: d.title, u: `${base}/datos/${d.id}`, ic: d.topic, p: d.topic, pl: TOPICS[d.topic] ?? d.topic,
      geo: d.geo_level, s: d.source_short ?? d.source, f: d.frequency, un: d.unit, lo: d.last_observation ?? rows.at(-1)?.date,
      v: last, sp: spark, n: rows.length,
      map: d.geo_level === 'region' ? `${base}/regiones?serie=${d.id}` : d.geo_level === 'comuna' ? `${base}/comunas?serie=${d.id}` : null,
      g: norm([...tags].join(' ') + ' ' + (d.description ?? '')),
      kw: norm([...kw].join(' | ')),
    });
  }

  // Regiones y comunas desde la geografía
  const geoDir = path.resolve('public/data/geo');
  try {
    const reg = JSON.parse(fs.readFileSync(path.join(geoDir, 'regiones.topo.json'), 'utf8'));
    for (const g of reg.objects.regiones.geometries) {
      const { cut, nombre } = g.properties;
      out.push({ k: 'region', t: `Región de ${nombre}`, u: `${base}/regiones?region=${cut}`, ic: 'region', sub: `Región ${cut} · ver en el mapa regional`, g: norm(`${nombre} region ${(REGION_TAGS[cut] ?? []).join(' ')}`) });
    }
    const com = JSON.parse(fs.readFileSync(path.join(geoDir, 'comunas.topo.json'), 'utf8'));
    const regName = Object.fromEntries(reg.objects.regiones.geometries.map((g: any) => [g.properties.cut, g.properties.nombre]));
    for (const g of com.objects.comunas.geometries) {
      const { cut, nombre, region } = g.properties;
      const gs = GRAN_SANTIAGO.has(cut);
      out.push({ k: 'comuna', t: nombre, u: `${base}/comunas?comuna=${cut}`, ic: 'comuna', sub: `Comuna · ${gs ? 'Gran Santiago' : regName[region] ?? ''}`, g: norm(`${nombre} comuna municipio ${regName[region] ?? ''} ${gs ? 'gran santiago santiago' : ''}`) });
    }
  } catch { /* geografía opcional */ }

  return new Response(JSON.stringify(out), { headers: { 'Content-Type': 'application/json' } });
}
