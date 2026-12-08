// Artículos de divulgación: rankings con contexto, calculados al compilar desde las series del sitio.
// Las cifras se recalculan solas cuando se actualizan los datos; los textos usan esas mismas cifras.
// Fotos: Wikimedia Commons (licencia libre), enlazadas con autor y licencia.
// SECCIÓN DESACTIVADA (2026-12-07): para reactivarla, poner ARTICULOS_ACTIVOS = true y renombrar
// src/pages/_articulos → src/pages/articulos (Astro no publica carpetas que empiezan con «_»).
export const ARTICULOS_ACTIVOS = false;

import { loadCatalog, loadSeries, type Dataset } from './catalog';

export interface Foto { src: string; page: string; author: string; lic: string; place: string; alt: string }
export type Block =
  | { t: 'p'; html: string }
  | { t: 'h2'; text: string }
  | { t: 'stats'; items: { v: string; label: string }[] }
  | { t: 'bars'; title: string; unit: string; rows: { label: string; value: number; href?: string; hl?: boolean; note?: string }[]; series: string[]; ref?: { label: string; value: number } }
  | { t: 'fotos'; items: Foto[] };
export interface Articulo { slug: string; title: string; kicker: string; summary: string; hero: Foto; series: string[]; blocks: Block[]; updated: string }

const W = (file: string, w = 960) => `https://upload.wikimedia.org/wikipedia/commons/thumb/${file}/${w}px-${file.split('/').pop()}`;
const F = {
  saavedra: { src: W('8/80/Puerto_Saavedra_2012.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Puerto_Saavedra_2012.jpg', author: 'Noel Bua', lic: 'CC BY 2.0', place: 'Puerto Saavedra, comuna de Saavedra', alt: 'Costa de Puerto Saavedra, en La Araucanía' },
  colchane: { src: W('5/53/Isluga_church_bell_tower.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Isluga_church_bell_tower.jpg', author: 'Emilio', lic: 'CC BY-SA 2.0', place: 'Iglesia de Isluga, Colchane', alt: 'Campanario de la iglesia de Isluga en el altiplano de Colchane' },
  camina: { src: W('f/f2/IGLESIA_DE_CAMIÑA.JPG'), page: 'https://commons.wikimedia.org/wiki/File:IGLESIA_DE_CAMI%C3%91A.JPG', author: 'IQUIQUEÑA', lic: 'CC BY-SA 3.0', place: 'Iglesia de Camiña', alt: 'Iglesia del pueblo de Camiña, en la Región de Tarapacá' },
  altobiobio: { src: W('0/0b/Museo_ralco.JPG'), page: 'https://commons.wikimedia.org/wiki/File:Museo_ralco.JPG', author: 'Nellorolleri', lic: 'CC BY 2.5', place: 'Museo de Ralco, Alto Biobío', alt: 'Museo de Ralco en la comuna de Alto Biobío' },
  rancagua: { src: W('4/4d/Plaza_de_los_Héroes,_Rancagua_20241013_04.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Plaza_de_los_H%C3%A9roes,_Rancagua_20241013_04.jpg', author: 'Carlos Figueroa Rojas', lic: 'CC BY-SA 4.0', place: 'Plaza de los Héroes, Rancagua', alt: 'Plaza de los Héroes en Rancagua' },
  chillan: { src: W('9/97/Catedral_de_Chillán_sin_antenas.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Catedral_de_Chill%C3%A1n_sin_antenas.jpg', author: 'Cuidro', lic: 'CC BY-SA 4.0', place: 'Catedral de Chillán, Ñuble', alt: 'Catedral de Chillán' },
  copiapo: { src: W('b/b9/Paseo_dia_Plaza_de_Armas_de_Copiapó.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Paseo_dia_Plaza_de_Armas_de_Copiap%C3%B3.jpg', author: 'Layon Art', lic: 'CC BY-SA 3.0', place: 'Plaza de Armas de Copiapó, Atacama', alt: 'Plaza de Armas de Copiapó' },
  antofagasta: { src: 'https://upload.wikimedia.org/wikipedia/commons/2/29/Montaje_de_Antofagasta.jpg', page: 'https://commons.wikimedia.org/wiki/File:Montaje_de_Antofagasta.jpg', author: 'Açipni-Lovrij (montaje)', lic: 'CC BY-SA 4.0', place: 'Antofagasta', alt: 'Montaje de vistas de Antofagasta' },
  iquique: { src: 'https://upload.wikimedia.org/wikipedia/commons/9/97/Iquiquechile.jpg', page: 'https://commons.wikimedia.org/wiki/File:Iquiquechile.jpg', author: 'Pietroluciano', lic: 'CC BY-SA 4.0', place: 'Iquique, Tarapacá', alt: 'Vista de Iquique' },
  vitacura: { src: W('3/36/Parque_Bicentenario,_Vitacura,_Santiago_20200314_07.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Parque_Bicentenario,_Vitacura,_Santiago_20200314_07.jpg', author: 'Carlos Figueroa Rojas', lic: 'CC BY-SA 4.0', place: 'Parque Bicentenario, Vitacura', alt: 'Parque Bicentenario en Vitacura' },
  independencia: { src: 'https://upload.wikimedia.org/wikipedia/commons/9/9c/Avenida_Independencia%2C_Independencia%2C_Santiago_20230521.jpg', page: 'https://commons.wikimedia.org/wiki/File:Avenida_Independencia,_Independencia,_Santiago_20230521.jpg', author: 'Carlos Figueroa Rojas', lic: 'CC BY-SA 4.0', place: 'Avenida Independencia, Independencia', alt: 'Avenida Independencia en la comuna de Independencia' },
  puentealto: { src: 'https://upload.wikimedia.org/wikipedia/commons/9/93/12._Plaza_de_Puente_Alto.jpg', page: 'https://commons.wikimedia.org/wiki/File:12._Plaza_de_Puente_Alto.jpg', author: 'Autor desconocido', lic: 'Dominio público', place: 'Plaza de Puente Alto', alt: 'Plaza de armas de Puente Alto' },
  eltabo: { src: W('f/fd/Playa_en_El_Tabo_-_panoramio.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Playa_en_El_Tabo_-_panoramio.jpg', author: 'perezcotapos', lic: 'CC BY-SA 3.0', place: 'Playa de El Tabo, Valparaíso', alt: 'Playa en El Tabo' },
  rioverde: { src: W('9/9e/Chile_(3),_Patagonia,_Road_Y-50_towards_Rio_Verde.JPG'), page: 'https://commons.wikimedia.org/wiki/File:Chile_(3),_Patagonia,_Road_Y-50_towards_Rio_Verde.JPG', author: 'Vincent van Zeijst', lic: 'CC BY-SA 3.0', place: 'Camino a Río Verde, Magallanes', alt: 'Camino rural hacia Río Verde en la Patagonia' },
  curepto: { src: W('5/5b/Plaza_de_Armas_de_Curepto.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Plaza_de_Armas_de_Curepto.jpg', author: 'TomasVial', lic: 'CC BY-SA 4.0', place: 'Plaza de Armas de Curepto, Maule', alt: 'Plaza de Armas de Curepto' },
  altohospicio: { src: W('8/85/Desde_el_aire,_Alto_Hospicio._Iquique._I_región..jpg'), page: 'https://commons.wikimedia.org/wiki/File:Desde_el_aire,_Alto_Hospicio._Iquique._I_regi%C3%B3n..jpg', author: 'Paodurang', lic: 'CC BY-SA 3.0', place: 'Alto Hospicio desde el aire', alt: 'Vista aérea de Alto Hospicio' },
  concon: { src: W('6/6b/Concón_desde_Ritoque.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Conc%C3%B3n_desde_Ritoque.jpg', author: 'Tomaso2702', lic: 'CC BY-SA 4.0', place: 'Concón desde Ritoque, Valparaíso', alt: 'Vista de Concón y su costa desde Ritoque' },
  rengo: { src: W('b/b6/Plaza_de_Armas_de_Rengo_2.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Plaza_de_Armas_de_Rengo_2.jpg', author: 'Benjaminpvera', lic: 'CC BY-SA 4.0', place: 'Plaza de Armas de Rengo, O’Higgins', alt: 'Plaza de Armas de Rengo' },
  providencia: { src: W('8/8f/Dos_Providencias,_Providencia,_Santiago_20230930.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Dos_Providencias,_Providencia,_Santiago_20230930.jpg', author: 'Carlos Figueroa Rojas', lic: 'CC BY-SA 4.0', place: 'Providencia, Santiago', alt: 'Calle de Providencia con edificios y árboles' },
  concepcion: { src: W('4/40/Plaza_de_la_Independencia_de_Concepción.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Plaza_de_la_Independencia_de_Concepci%C3%B3n.jpg', author: 'TomasVial', lic: 'CC BY-SA 4.0', place: 'Plaza de la Independencia, Concepción', alt: 'Plaza de la Independencia en Concepción' },
  cerronavia: { src: W('5/53/Parque_La_Hondonada_Cerro_Navia.jpg'), page: 'https://commons.wikimedia.org/wiki/File:Parque_La_Hondonada_Cerro_Navia.jpg', author: 'Cris.tbl', lic: 'CC BY 4.0', place: 'Parque La Hondonada, Cerro Navia', alt: 'Parque La Hondonada en Cerro Navia' },
} satisfies Record<string, Foto>;

// ---------- utilidades ----------
const cat = () => loadCatalog().datasets;
const ds = (id: string) => cat().find((d) => d.id === id) as Dataset;
type Snap = { date: string; rows: { code: string; name: string; value: number }[]; map: Map<string, number>; name: Map<string, string> };
function snap(id: string, date?: string): Snap {
  const d = ds(id), key = d.geo_level === 'comuna' ? 'comuna_code' : 'region_code', nk = d.geo_level === 'comuna' ? 'comuna' : 'region';
  const all = loadSeries(d).filter((r: any) => r.value != null && r[key]);
  const mx = date ?? all.reduce((m, r) => (r.date > m ? r.date : m), '');
  const rows = all.filter((r) => r.date === mx).map((r: any) => ({ code: r[key], name: r[nk] ?? r[key], value: r.value as number }));
  return { date: mx, rows, map: new Map(rows.map((r) => [r.code, r.value])), name: new Map(rows.map((r) => [r.code, r.name])) };
}
const sortDesc = (s: Snap) => [...s.rows].sort((a, b) => b.value - a.value);
const median = (v: number[]) => { const s = [...v].sort((a, b) => a - b); return s.length % 2 ? s[(s.length - 1) / 2] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2; };
const mean = (v: number[]) => v.reduce((a, b) => a + b, 0) / v.length;
const n = (v: number, d = 1) => v.toLocaleString('es-CL', { maximumFractionDigits: d, minimumFractionDigits: d });
const n0 = (v: number) => Math.round(v).toLocaleString('es-CL');
const B = import.meta.env.BASE_URL.replace(/\/$/, '');
const com = (c: string) => `${B}/comuna/${c}/`, reg = (c: string) => `${B}/region/${c}/`, ser = (id: string) => `${B}/datos/${id}/`;
const short = (s: string) => s.replace('Metropolitana de Santiago', 'Metropolitana').replace("Libertador General Bernardo O'Higgins", "O'Higgins").replace(/^Aysén.*/, 'Aysén').replace(/^Magallanes.*/, 'Magallanes');
const a = (id: string, txt: string) => `<a href="${ser(id)}">${txt}</a>`;

// ---------- 1. Pobreza comunal ----------
function pobreza(): Articulo {
  const P = snap('casen-pobreza-ingresos-comunal'), M = snap('casen-pobreza-multidimensional-comunal', P.date);
  const top = sortDesc(P).slice(0, 10), low = sortDesc(P).slice(-3).reverse();
  const tc = top.map((r) => r.code);
  const esc = snap('censo2024-escolaridad-18mas-comuna'), pue = snap('censo2024-pct-pueblos-originarios-comuna'), fcm = snap('sinim-dependencia-fcm'), pop = snap('censo2024-poblacion-comuna');
  const avg = (s: Snap) => mean(tc.map((c) => s.map.get(c)).filter((v): v is number => v != null));
  const med = (s: Snap) => median([...s.map.values()]);
  const popTop = tc.reduce((t, c) => t + (pop.map.get(c) ?? 0), 0);
  const mTop = sortDesc(M).slice(0, 10);
  const urbanos = mTop.filter((r) => r.code.startsWith('13')).map((r) => r.name);
  return {
    slug: 'comunas-con-mas-pobreza', updated: P.date,
    kicker: 'Pobreza', title: `Las 10 comunas con más pobreza de Chile`,
    summary: `En ${top[0].name} y ${top[1].name}, la mitad de la población vive con ingresos bajo la línea de pobreza. Qué tienen en común las comunas más pobres del país.`,
    hero: F.saavedra, series: ['casen-pobreza-ingresos-comunal', 'casen-pobreza-multidimensional-comunal', 'censo2024-escolaridad-18mas-comuna', 'censo2024-pct-pueblos-originarios-comuna', 'sinim-dependencia-fcm', 'censo2024-poblacion-comuna'],
    blocks: [
      { t: 'p', html: `La pobreza en Chile no se reparte de forma pareja. Según las estimaciones comunales de la CASEN ${P.date}, en <b>${top[0].name}</b> el ${n(top[0].value)}% de las personas vive con ingresos bajo la línea de pobreza, y en <b>${top[1].name}</b> el ${n(top[1].value)}%. En el otro extremo, en ${low.map((r) => `${r.name} (${n(r.value)}%)`).join(', ')} la pobreza por ingresos casi no existe.` },
      { t: 'stats', items: [{ v: `${n(top[0].value)}%`, label: `pobreza en ${top[0].name}, la más alta` }, { v: `${n(med(P))}%`, label: 'mediana de las comunas' }, { v: n0(popTop), label: 'personas viven en estas 10 comunas' }] },
      { t: 'bars', title: `Tasa de pobreza por ingresos, ${P.date}`, unit: '% de personas', series: ['casen-pobreza-ingresos-comunal'], ref: { label: 'Mediana comunal', value: med(P) }, rows: top.map((r) => ({ label: r.name, value: r.value, href: com(r.code) })) },
      { t: 'h2', text: 'Rurales, pequeñas e indígenas' },
      { t: 'p', html: `Las diez comunas del ranking son rurales y pequeñas: entre todas suman ${n0(popTop)} habitantes. Se concentran en dos zonas: el <b>altiplano de Tarapacá y Arica</b> (${top.filter((r) => /^(01|15)/.test(r.code)).map((r) => r.name).join(', ')}) y la <b>Araucanía y el Alto Biobío</b> (${top.filter((r) => /^(08|09)/.test(r.code)).map((r) => r.name).join(', ')}).` },
      { t: 'p', html: `Los datos del Censo 2024 muestran un patrón común. En promedio, el ${n(avg(pue))}% de sus habitantes pertenece a un pueblo originario (la mediana de las comunas es ${n(med(pue))}%), y los adultos tienen ${n(avg(esc))} años de escolaridad, frente a ${n(med(esc))} en la comuna mediana. Menos años de estudio significan, en general, empleos de menor productividad y menores ingresos: ${a('censo2024-escolaridad-18mas-comuna', 'escolaridad de adultos')} y ${a('censo2024-pct-pueblos-originarios-comuna', 'pueblos originarios')}.` },
      { t: 'p', html: `La pobreza también se nota en las arcas municipales. Estos municipios dependen en promedio en un ${n(avg(fcm))}% del ${a('sinim-dependencia-fcm', 'Fondo Común Municipal')} para financiarse, frente a una mediana de ${n(med(fcm))}%: tienen pocos ingresos propios porque hay pocas empresas y viviendas de alto avalúo que paguen patentes y contribuciones.` },
      { t: 'fotos', items: [F.colchane, F.camina, F.altobiobio] },
      { t: 'h2', text: 'Otra forma de medir: la pobreza multidimensional' },
      { t: 'p', html: `La pobreza por ingresos solo mira cuánto dinero entra al hogar. La ${a('casen-pobreza-multidimensional-comunal', 'pobreza multidimensional')} considera además educación, salud, trabajo, vivienda y redes. Con esta medida el ranking cambia: aparecen comunas urbanas de Santiago como ${urbanos.join(', ') || 'algunas del Gran Santiago'}, donde pesan el hacinamiento, la inseguridad y la falta de redes, aunque los ingresos superen la línea de pobreza.` },
      { t: 'bars', title: `Pobreza multidimensional, ${M.date}`, unit: '% de personas', series: ['casen-pobreza-multidimensional-comunal'], ref: { label: 'Mediana comunal', value: med(M) }, rows: mTop.map((r) => ({ label: r.name, value: r.value, href: com(r.code), hl: r.code.startsWith('13') })) },
      { t: 'p', html: `<small>Las cifras comunales son estimaciones para áreas pequeñas (SAE) del Ministerio de Desarrollo Social, basadas en la encuesta CASEN. En comunas muy pequeñas tienen un margen de error mayor.</small>` },
    ],
  };
}

// ---------- 2. Desempleo regional ----------
function desempleo(): Articulo {
  const D = snap('ene-desocupacion-regional');
  const ds_ = [...new Set(loadSeries(ds('ene-desocupacion-regional')).map((r) => r.date))].sort();
  const prevDate = ds_[ds_.indexOf(D.date) - 12];
  const P = snap('ene-desocupacion-regional', prevDate);
  const nat = loadSeries(ds('ene-desocupacion-nacional')).filter((r) => r.value != null);
  const natNow = nat.find((r) => r.date === D.date)?.value ?? nat.at(-1)!.value!, natPrev = nat.find((r) => r.date === prevDate)?.value;
  const rank = sortDesc(D), top3 = rank.slice(0, 3), bot = rank.at(-1)!;
  const inf = snap('ene-informalidad-regional'), par = snap('ene-participacion-regional'), agro = snap('vab-participacion-a-region');
  const subieron = rank.filter((r) => P.map.has(r.code) && r.value - P.map.get(r.code)! > 1).length;
  const agroTop = [...agro.rows].sort((x, y) => y.value - x.value).filter((r) => r.code !== '11').slice(0, 3);
  const [y, m] = D.date.split('-');
  const MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  const tri = `${MES[(+m + 9) % 12]}-${MES[+m - 1]} ${y}`;
  return {
    slug: 'regiones-con-mas-desempleo', updated: D.date,
    kicker: 'Empleo', title: 'Las regiones con más desempleo',
    summary: `${short(top3[0].name)}, ${short(top3[1].name)} y ${short(top3[2].name)} encabezan la desocupación del país. Por qué el desempleo pega más fuerte en las regiones agrícolas del centro-sur.`,
    hero: F.rancagua, series: ['ene-desocupacion-regional', 'ene-desocupacion-nacional', 'ene-informalidad-regional', 'ene-participacion-regional', 'vab-participacion-a-region'],
    blocks: [
      { t: 'p', html: `En el trimestre ${tri}, la tasa de desocupación de Chile fue de ${n(natNow)}%${natPrev != null ? `, ${natNow > natPrev ? 'por sobre' : 'por debajo de'} el ${n(natPrev)}% de un año antes` : ''}. Pero el promedio esconde diferencias grandes: en <b>${short(top3[0].name)}</b> llegó a ${n(top3[0].value)}%, mientras que en <b>${short(bot.name)}</b> fue de apenas ${n(bot.value)}%.` },
      { t: 'stats', items: [{ v: `${n(top3[0].value)}%`, label: `desocupación en ${short(top3[0].name)}` }, { v: `${n(natNow)}%`, label: 'promedio nacional' }, { v: `${subieron}`, label: 'regiones subieron más de 1 punto en un año' }] },
      { t: 'bars', title: `Tasa de desocupación por región, trimestre ${tri}`, unit: '% de la fuerza de trabajo', series: ['ene-desocupacion-regional'], ref: { label: 'Chile', value: natNow }, rows: rank.map((r) => ({ label: short(r.name), value: r.value, href: reg(r.code), note: P.map.has(r.code) ? `${r.value - P.map.get(r.code)! >= 0 ? '+' : '−'}${n(Math.abs(r.value - P.map.get(r.code)!))} pp en 12 meses` : undefined })) },
      { t: 'h2', text: 'El calendario agrícola' },
      { t: 'p', html: `Varias de las regiones con más desempleo tienen una economía muy ligada al campo. La agricultura, silvicultura y pesca aporta el ${agroTop.map((r) => `${n(r.value)}% del valor agregado en ${short(r.name)}`).join(', ')} (${a('vab-participacion-a-region', 'participación por sector')}). El trabajo agrícola es estacional: se contrata mucho en la cosecha de verano y poco en invierno y primavera, por lo que el desempleo de estas regiones sube y baja con las estaciones más que en el resto del país.` },
      { t: 'p', html: `Además, en estas regiones el empleo es más precario. La ${a('ene-informalidad-regional', 'tasa de informalidad')} llega a ${n(inf.map.get(top3[0].code) ?? 0)}% en ${short(top3[0].name)}, frente a ${n(inf.map.get('13') ?? 0)}% en la Metropolitana, y la ${a('ene-participacion-regional', 'participación laboral')} es más baja: menos personas trabajan o buscan trabajo.` },
      { t: 'fotos', items: [F.chillan, F.rancagua] },
      { t: 'h2', text: 'Donde menos desempleo hay' },
      { t: 'p', html: `En el otro extremo están las regiones del extremo sur y del norte minero. ${short(bot.name)} tiene la desocupación más baja del país (${n(bot.value)}%), con una participación laboral de ${n(par.map.get(bot.code) ?? 0)}%. Son regiones con poca población y una alta participación laboral, donde pesan el empleo público, la minería, la acuicultura y los servicios.` },
      { t: 'p', html: `<small>La desocupación de la Encuesta Nacional de Empleo (INE) se mide en trimestres móviles. Las cifras regionales tienen un margen de error mayor que la nacional, sobre todo en regiones pequeñas.</small>` },
    ],
  };
}

// ---------- 3. Riqueza regional ----------
function riqueza(): Articulo {
  const G = snap('bcch-pib-regional-per-capita-usd'), I = snap('sp-ingreso-imponible-regional'), M = snap('vab-participacion-bte-region');
  const g = sortDesc(G), i = sortDesc(I);
  const nat = mean(g.map((r) => r.value));
  const first = g[0], last = g.at(-1)!;
  const posI = (c: string) => i.findIndex((r) => r.code === c) + 1;
  return {
    slug: 'regiones-mas-ricas', updated: G.date,
    kicker: 'Economía regional', title: 'Las regiones más ricas de Chile (y por qué no siempre se nota)',
    summary: `${short(first.name)} produce ${n(first.value / last.value)} veces más por habitante que ${short(last.name)}. Pero el sueldo de sus trabajadores no es tan distinto: la diferencia entre producir riqueza y recibirla.`,
    hero: F.copiapo, series: ['bcch-pib-regional-per-capita-usd', 'sp-ingreso-imponible-regional', 'vab-participacion-bte-region'],
    blocks: [
      { t: 'p', html: `El ${a('bcch-pib-regional-per-capita-usd', 'PIB regional por habitante')} del Banco Central mide cuánto se produce en cada región, dividido por su población. En ${G.date}, <b>${short(first.name)}</b> encabezó la lista con US$ ${n0(first.value)} por persona, ${n(first.value / g[1].value)} veces más que ${short(g[1].name)}, la segunda. En el último lugar quedó <b>${short(last.name)}</b>, con US$ ${n0(last.value)}.` },
      { t: 'stats', items: [{ v: `US$ ${n0(first.value)}`, label: `PIB por habitante en ${short(first.name)}` }, { v: `US$ ${n0(last.value)}`, label: `en ${short(last.name)}` }, { v: `${n(first.value / last.value)}×`, label: 'diferencia entre el primero y el último' }] },
      { t: 'bars', title: `PIB regional per cápita, ${G.date}`, unit: 'US$ corrientes por habitante', series: ['bcch-pib-regional-per-capita-usd'], ref: { label: 'Promedio regional', value: nat }, rows: g.map((r) => ({ label: short(r.name), value: r.value, href: reg(r.code) })) },
      { t: 'h2', text: 'La minería explica el podio' },
      { t: 'p', html: `Las tres primeras son regiones mineras del norte. La industria, que en el norte es sobre todo minería del cobre, representa el ${[...M.rows].sort((x, y) => y.value - x.value).slice(0, 3).map((r) => `${n(r.value)}% de la economía de ${short(r.name)}`).join(', ')} (${a('vab-participacion-bte-region', 'participación por sector')}). Una mina produce un valor enorme con relativamente pocos trabajadores, lo que dispara la producción por habitante.` },
      { t: 'fotos', items: [F.antofagasta, F.iquique] },
      { t: 'h2', text: 'Producir no es lo mismo que ganar' },
      { t: 'p', html: `El PIB incluye las utilidades de las empresas, que muchas veces se van a sus dueños en Santiago o en el extranjero. Por eso conviene mirarlo junto al ${a('sp-ingreso-imponible-regional', 'sueldo imponible promedio')} de quienes cotizan en las AFP, que refleja lo que reciben los trabajadores. Con esta medida las distancias se acortan mucho: ${short(i[0].name)} sigue primera con $${n0(i[0].value)} al mes, pero ${short(i.at(-1)!.name)}, la última, recibe $${n0(i.at(-1)!.value)}, apenas ${n((i[0].value / i.at(-1)!.value - 1) * 100, 0)}% menos.` },
      { t: 'bars', title: `Sueldo imponible promedio de los cotizantes, diciembre ${I.date}`, unit: 'pesos por mes', series: ['sp-ingreso-imponible-regional'], rows: i.map((r) => ({ label: short(r.name), value: r.value, href: reg(r.code), note: `${posI(r.code)}° en sueldo · ${g.findIndex((x) => x.code === r.code) + 1}° en PIB` })) },
      { t: 'p', html: `La Metropolitana es un buen ejemplo del contraste: es ${g.findIndex((r) => r.code === '13') + 1}° en PIB por habitante pero ${posI('13')}° en sueldo, porque concentra empleos de servicios, finanzas y administración pública bien pagados.` },
      { t: 'p', html: `<small>El PIB regional per cápita está en dólares corrientes. El sueldo imponible tiene un tope legal, por lo que subestima los sueldos más altos, y no incluye a trabajadores informales ni independientes que no cotizan.</small>` },
    ],
  };
}

// ---------- 4. Brecha municipal ----------
function municipal(): Articulo {
  const I = snap('sinim-ingresos-municipales-per-capita'), pop = snap('censo2024-poblacion-comuna'), ipp = snap('sinim-ingresos-propios-permanentes-per-capita'), fcm = snap('sinim-dependencia-fcm');
  const pov = snap('casen-pobreza-ingresos-comunal');
  const big = sortDesc(I).filter((r) => (pop.map.get(r.code) ?? 0) >= 50000);
  const top = big.slice(0, 5), bot = big.slice(-5).reverse();
  const r = top[0].value / bot[0].value;
  const rows = [...top, ...bot.slice().reverse()];
  return {
    slug: 'brecha-municipal', updated: I.date,
    kicker: 'Municipios', title: 'La brecha municipal: cuánto puede gastar tu comuna por vecino',
    summary: `${top[0].name} tiene ${n(r)} veces más presupuesto por habitante que ${bot[0].name}. Por qué los servicios municipales son tan distintos de una comuna a otra.`,
    hero: F.vitacura, series: ['sinim-ingresos-municipales-per-capita', 'sinim-ingresos-propios-permanentes-per-capita', 'sinim-dependencia-fcm', 'censo2024-poblacion-comuna', 'casen-pobreza-ingresos-comunal'],
    blocks: [
      { t: 'p', html: `Las plazas, la recolección de basura, los consultorios y buena parte de los colegios públicos dependen del municipio. Y lo que cada municipio puede hacer depende de cuánto dinero tiene. Según el SINIM, en ${I.date} el municipio de <b>${top[0].name}</b> dispuso de $${n0(top[0].value * 1000)} por habitante, mientras que el de <b>${bot[0].name}</b> tuvo $${n0(bot[0].value * 1000)}: ${n(r)} veces menos.` },
      { t: 'stats', items: [{ v: `$${n0(top[0].value * 1000)}`, label: `por habitante en ${top[0].name}` }, { v: `$${n0(bot[0].value * 1000)}`, label: `en ${bot[0].name}` }, { v: `${n(r)}×`, label: 'diferencia' }] },
      { t: 'bars', title: `Ingresos municipales por habitante, ${I.date} (comunas de 50.000 habitantes o más)`, unit: 'miles de pesos por habitante', series: ['sinim-ingresos-municipales-per-capita', 'censo2024-poblacion-comuna'], rows: rows.map((x) => ({ label: x.name, value: x.value, href: com(x.code), hl: top.includes(x) })) },
      { t: 'p', html: `Comparamos solo comunas de 50.000 habitantes o más (${big.length} en total). Las comunas muy pequeñas o extensas, como las de Magallanes o el altiplano, encabezan el ranking general porque reparten su presupuesto entre muy pocos habitantes, y eso no es comparable.` },
      { t: 'h2', text: 'Contribuciones y patentes: el origen de la brecha' },
      { t: 'p', html: `La diferencia nace en los ${a('sinim-ingresos-propios-permanentes-per-capita', 'ingresos propios')}: las contribuciones de bienes raíces, las patentes comerciales y los permisos de circulación. ${top.slice(0, 3).map((x) => `${x.name} recauda $${n0((ipp.map.get(x.code) ?? 0) * 1000)}`).join(', ')} por habitante por estas vías, porque concentra viviendas de alto avalúo y oficinas de grandes empresas. ${bot.slice(0, 2).map((x) => `${x.name}, $${n0((ipp.map.get(x.code) ?? 0) * 1000)}`).join('; ')}.` },
      { t: 'fotos', items: [F.independencia, F.puentealto] },
      { t: 'h2', text: 'El Fondo Común Municipal compensa, pero no alcanza' },
      { t: 'p', html: `Para reducir la brecha existe el Fondo Común Municipal, al que las comunas más ricas aportan y del que reciben las demás. Mientras ${top[0].name} depende en un ${n(fcm.map.get(top[0].code) ?? 0)}% de este fondo, ${bot.map((x) => `${x.name} en un ${n(fcm.map.get(x.code) ?? 0)}%`).slice(0, 2).join(' y ')} (${a('sinim-dependencia-fcm', 'dependencia del FCM')}). Aun así, el fondo no logra igualar los recursos: la comuna con más presupuesto por vecino es también una de las con menos pobreza (${n(pov.map.get(top[0].code) ?? 0)}%), y las que tienen menos recursos deben atender a más población vulnerable.` },
      { t: 'p', html: `<small>Ingresos municipales totales (disponibilidad presupuestaria) por habitante, en pesos nominales del año, según el Sistema Nacional de Información Municipal (SINIM).</small>` },
    ],
  };
}

// ---------- 5. Envejecimiento ----------
function envejecimiento(): Articulo {
  const E = snap('censo2024-indice-envejecimiento-comuna'), p65 = snap('censo2024-pct-65mas-comuna'), pop = snap('censo2024-poblacion-comuna');
  const a65 = snap('censo2024-poblacion-65mas-comuna'), a14 = snap('censo2024-poblacion-0-14-comuna');
  const natIdx = ([...a65.map.values()].reduce((s, v) => s + v, 0) / [...a14.map.values()].reduce((s, v) => s + v, 0)) * 100;
  const rank = sortDesc(E), top = rank.slice(0, 10), young = rank.slice(-5).reverse();
  const over100 = rank.filter((r) => r.value > 100).length;
  const costa = top.filter((r) => ['05605', '05602', '05604', '05603', '05601'].includes(r.code)).map((r) => r.name);
  return {
    slug: 'comunas-mas-envejecidas', updated: E.date,
    kicker: 'Demografía', title: 'Las comunas más envejecidas de Chile',
    summary: `En ${top[0].name} hay ${n0(top[0].value)} personas mayores por cada 100 niños. El Censo 2024 muestra que en ${over100} comunas ya hay más adultos mayores que menores de 15 años.`,
    hero: F.eltabo, series: ['censo2024-indice-envejecimiento-comuna', 'censo2024-pct-65mas-comuna', 'censo2024-poblacion-65mas-comuna', 'censo2024-poblacion-0-14-comuna', 'censo2024-poblacion-comuna'],
    blocks: [
      { t: 'p', html: `El ${a('censo2024-indice-envejecimiento-comuna', 'índice de envejecimiento')} compara cuántas personas de 65 años o más hay por cada 100 menores de 15. En todo Chile, según el Censo 2024, el índice es ${n(natIdx)}: todavía hay más niños que adultos mayores, pero la distancia se acorta rápido. En <b>${over100} de las ${rank.length} comunas</b> el índice ya supera 100.` },
      { t: 'stats', items: [{ v: n0(top[0].value), label: `mayores por cada 100 niños en ${top[0].name}` }, { v: n(natIdx), label: 'promedio de Chile' }, { v: `${over100}`, label: 'comunas con más mayores que niños' }] },
      { t: 'bars', title: 'Índice de envejecimiento, Censo 2024', unit: 'personas de 65+ por cada 100 menores de 15', series: ['censo2024-indice-envejecimiento-comuna'], ref: { label: 'Chile', value: natIdx }, rows: top.map((r) => ({ label: r.name, value: r.value, href: com(r.code), note: `${n(p65.map.get(r.code) ?? 0)}% tiene 65+ · ${n0(pop.map.get(r.code) ?? 0)} hab.` })) },
      { t: 'h2', text: 'Dos tipos de comunas envejecidas' },
      { t: 'p', html: `El ranking mezcla dos realidades. Por un lado, <b>comunas rurales del interior</b> como ${top.filter((r) => !costa.includes(r.name)).slice(0, 4).map((r) => r.name).join(', ')}: los jóvenes se van a estudiar y trabajar a las ciudades y no vuelven, y los que se quedan son mayores. Por otro, <b>balnearios del litoral central</b> como ${costa.join(', ') || 'los de la costa de Valparaíso'}, que atraen a personas jubiladas que se mudan a vivir junto al mar.` },
      { t: 'fotos', items: [F.rioverde, F.curepto, F.eltabo] },
      { t: 'h2', text: 'Y las más jóvenes' },
      { t: 'p', html: `En el otro extremo está <b>${young[0].name}</b>, con solo ${n(young[0].value)} mayores por cada 100 niños. Le siguen ${young.slice(1, 4).map((r) => `${r.name} (${n(r.value)})`).join(', ')}. Son comunas que crecieron rápido con viviendas nuevas, familias jóvenes, migrantes o trabajadores de faenas mineras y portuarias.` },
      { t: 'fotos', items: [F.altohospicio] },
      { t: 'p', html: `El envejecimiento importa porque cambia lo que una comuna necesita: menos salas cuna y más atención de salud, transporte accesible y cuidados. También presiona las ${a('sp-pension-promedio-regional', 'pensiones')}, porque hay menos personas en edad de trabajar por cada jubilado.` },
    ],
  };
}

// ---------- 6. Calidad de vida urbana (ICVU) ----------
function calidadVida(): Articulo {
  const N = snap('icvu-nivel-comunal'), N0 = snap('icvu-nivel-comunal', '2015'), P = snap('icvu-puntaje-comunal');
  const LV = ['', 'bajo', 'medio bajo', 'medio alto', 'alto'];
  const byName = (x: { name: string }, y: { name: string }) => x.name.localeCompare(y.name, 'es');
  const lvl = (k: number) => N.rows.filter((r) => r.value === k).sort(byName);
  const altos = lvl(4), bajos = lvl(1);
  const link = (r: { code: string; name: string }) => `<a href="${com(r.code)}">${r.name}</a>`;
  const list = (rs: { code: string; name: string }[]) => rs.map(link).join(', ');
  const delta = N.rows.filter((r) => N0.map.has(r.code)).map((r) => ({ ...r, d: r.value - N0.map.get(r.code)! }));
  const up = delta.filter((r) => r.d > 0).sort((x, y) => y.d - x.d || byName(x, y)), down = delta.filter((r) => r.d < 0).sort((x, y) => x.d - y.d || byName(x, y));
  const chg = (r: { code: string; value: number }) => `${LV[N0.map.get(r.code)!]} → ${LV[r.value]}`;
  const top = sortDesc(P).slice(0, 10), bot = sortDesc(P).slice(-5).reverse();
  const pob = snap('casen-pobreza-ingresos-comunal'), esc = snap('censo2024-escolaridad-18mas-comuna'), hac = snap('censo2024-pct-hacinamiento-comuna');
  const avg = (s: Snap, g: { code: string }[]) => mean(g.map((r) => s.map.get(r.code)).filter((v): v is number => v != null));
  const rm = (g: { code: string }[]) => g.filter((r) => r.code.startsWith('13')).length;
  return {
    slug: 'calidad-de-vida-urbana', updated: N.date,
    kicker: 'Calidad de vida', title: 'Dónde se vive mejor en Chile: el ranking de calidad de vida urbana',
    summary: `${altos.length} comunas alcanzan el nivel alto del Índice de Calidad de Vida Urbana ${N.date} y ${bajos.length} quedan en el bajo. Quiénes son, qué las separa y cuáles subieron en una década.`,
    hero: F.concon, series: ['icvu-nivel-comunal', 'icvu-puntaje-comunal', 'casen-pobreza-ingresos-comunal', 'censo2024-escolaridad-18mas-comuna', 'censo2024-pct-hacinamiento-comuna'],
    blocks: [
      { t: 'p', html: `Cada año, el Instituto de Estudios Urbanos de la Universidad Católica y la Cámara Chilena de la Construcción publican el ${a('icvu-nivel-comunal', 'Índice de Calidad de Vida Urbana (ICVU)')}. Evalúa las ${N.rows.length} comunas de las ciudades de más de 50 mil habitantes en seis dimensiones: condiciones laborales, ambiente de negocios, condiciones socioculturales, conectividad y movilidad, salud y medio ambiente, y vivienda y entorno. Desde 2022 clasifica a cada comuna en cuatro niveles: alto, medio alto, medio bajo y bajo.` },
      { t: 'stats', items: [{ v: `${altos.length}`, label: `comunas en nivel alto (${N.date})` }, { v: `${bajos.length}`, label: 'comunas en nivel bajo' }, { v: `${up.length}`, label: `comunas subieron de nivel desde ${N0.date}` }] },
      { t: 'h2', text: `Las comunas de nivel alto en ${N.date}` },
      { t: 'p', html: `En la edición ${N.date} llegan al nivel alto ${list(altos)}. ${rm(altos)} están en la Región Metropolitana, la mayoría en el oriente y el centro de Santiago, y ${altos.length - rm(altos)} en regiones: ${list(altos.filter((r) => !r.code.startsWith('13')))}.` },
      { t: 'fotos', items: [F.providencia, F.concepcion] },
      { t: 'p', html: `Los informes ya no publican el puntaje exacto, pero sí lo hicieron hasta 2021. Ese año, el ranking por ${a('icvu-puntaje-comunal', 'puntaje')} lo encabezaba ${top[0].name}, con ${n(top[0].value)} puntos de 100. En el extremo opuesto estaban ${bot.map((r) => `${r.name} (${n(r.value)})`).join(', ')}.` },
      { t: 'bars', title: `ICVU ${P.date}: las 10 comunas con mayor puntaje`, unit: 'puntaje de 0 a 100 · en otro color, comunas fuera de la Región Metropolitana', series: ['icvu-puntaje-comunal'], ref: { label: 'Mediana', value: median([...P.map.values()]) }, rows: top.map((r) => ({ label: r.name, value: r.value, href: com(r.code), hl: !r.code.startsWith('13') })) },
      { t: 'h2', text: 'Qué separa a las comunas de nivel alto y bajo' },
      { t: 'p', html: `Las ${bajos.length} comunas de nivel bajo incluyen ${list(bajos.slice(0, 12))}${bajos.length > 12 ? ' y otras' : ''}. ${rm(bajos)} de ellas son comunas periféricas del Gran Santiago; las demás, ciudades intermedias y comunas de áreas metropolitanas de regiones.` },
      { t: 'p', html: `Otros datos del sitio muestran la misma brecha. En las comunas de nivel alto, la ${a('casen-pobreza-ingresos-comunal', 'pobreza por ingresos')} promedia ${n(avg(pob, altos))}%, frente a ${n(avg(pob, bajos))}% en las de nivel bajo. Sus adultos tienen ${n(avg(esc, altos))} años de ${a('censo2024-escolaridad-18mas-comuna', 'escolaridad')}, contra ${n(avg(esc, bajos))}, y el ${a('censo2024-pct-hacinamiento-comuna', 'hacinamiento')} es de ${n(avg(hac, altos))}% frente a ${n(avg(hac, bajos))}%. Ingresos, educación y vivienda se refuerzan entre sí, y el índice los captura juntos.` },
      { t: 'stats', items: [{ v: `${n(avg(pob, bajos))}%`, label: `pobreza promedio, nivel bajo (alto: ${n(avg(pob, altos))}%)` }, { v: n(avg(esc, bajos)), label: `años de escolaridad, nivel bajo (alto: ${n(avg(esc, altos))})` }, { v: `${n(avg(hac, bajos))}%`, label: `hacinamiento, nivel bajo (alto: ${n(avg(hac, altos))}%)` }] },
      { t: 'h2', text: 'Quién subió y quién bajó en diez años' },
      { t: 'p', html: `El informe ${N.date} compara cada comuna con su nivel de ${N0.date}. ${up.length} comunas mejoraron, entre ellas ${up.slice(0, 6).map((r) => `${link(r)} (${chg(r)})`).join(', ')}. ${down.length} empeoraron, como ${down.slice(0, 5).map((r) => `${link(r)} (${chg(r)})`).join(', ')}. El resto mantuvo su nivel.` },
      { t: 'fotos', items: [F.rengo, F.cerronavia] },
      { t: 'p', html: `<small>El ICVU se publica en informes PDF; Dato País transcribió sus tablas a dos series: ${a('icvu-puntaje-comunal', 'puntaje')} (2018, 2019 y 2021) y ${a('icvu-nivel-comunal', 'nivel')} (2015 y 2021 a 2025). Las variables cambian entre ediciones, así que los puntajes de años distintos no son estrictamente comparables. El índice no mide la satisfacción de las personas sino condiciones objetivas de cada comuna.</small>` },
    ],
  };
}

let cache: Articulo[] | null = null;
export function articulos(): Articulo[] {
  return (cache ??= [calidadVida(), pobreza(), desempleo(), riqueza(), municipal(), envejecimiento()]);
}
export const sourceTitle = (id: string) => ds(id)?.title ?? id;
export const sourceInst = (id: string) => ds(id)?.source_short ?? ds(id)?.source ?? '';
