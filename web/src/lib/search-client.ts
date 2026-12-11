// Motor de búsqueda del lado del cliente: sinónimos (vía etiquetas del índice), prefijos y tolerancia a errores de tipeo.
export interface Entry {
  k: 'serie' | 'region' | 'comuna' | 'pagina'; t: string; u: string; ic: string; g: string; sub?: string;
  id?: string; p?: string; pl?: string; geo?: string; s?: string; f?: string; un?: string; lo?: string; v?: number | null; sp?: number[]; n?: number; map?: string | null;
  _tt?: string[]; _tn?: string; _gt?: string[];
}
export interface Hit { e: Entry; score: number; hl: string[] }

const STOP = new Set(['de', 'la', 'el', 'los', 'las', 'por', 'en', 'y', 'del', 'a', 'con', 'para', 'al', 'un', 'una', 'e', 'o', 'que']);
export const norm = (s: string) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase();
const toks = (s: string) => norm(s).split(/[^a-z0-9ñ]+/).filter((w) => w && !STOP.has(w));

const OFFICIAL = new Set(['INE', 'BCCh', 'DIPRES', 'Hacienda', 'CMF', 'SII', 'SINIM', 'MDSF', 'SP', 'Banco Central de Chile', 'SERNAPESCA', 'Mineduc', 'Ministerio de Minería', 'CNE']);
let cache: Promise<Entry[]> | null = null;
export function loadIndex(base: string) {
  cache ??= fetch(`${base}/search-index.json`).then((r) => r.json()).then((list: Entry[]) => {
    for (const e of list) { e._tn = norm(e.t); e._tt = toks(e.t); e._gt = [...new Set(toks(e.g))]; }
    return list;
  });
  return cache;
}

function lev(a: string, b: string, max: number) {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let prev = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i]; let best = i;
    for (let j = 1; j <= b.length; j++) {
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      best = Math.min(best, cur[j]);
    }
    if (best > max) return max + 1;
    prev = cur;
  }
  return prev[b.length];
}
function tokScore(q: string, words: string[], w: number, strict = false): [number, string | null] {
  let best = 0, hit: string | null = null;
  const maxEd = q.length >= 7 ? 2 : q.length >= (strict ? 6 : 4) ? 1 : 0;
  for (const x of words) {
    let s = 0;
    if (x === q) s = 10; else if (x.startsWith(q)) s = q.length >= 3 ? 7 : 4; else if (q.length >= 4 && x.includes(q)) s = 4;
    else if (maxEd && lev(q, x, maxEd) <= maxEd) s = 3;
    if (s > best) { best = s; hit = x; }
    if (best === 10) break;
  }
  return [best * w, hit];
}

// Serie principal para las consultas más comunes (si no, ganan subseries con títulos parecidos)
const PREF: Record<string, string> = {
  inflacion: 'ipc-general-variacion-12m', ipc: 'ipc-general-variacion-12m', 'deuda publica': 'dipres-deuda-bruta-gc-pib', 'deuda fiscal': 'dipres-deuda-bruta-gc-pib',
  desempleo: 'ene-desocupacion-nacional', desocupacion: 'ene-desocupacion-nacional', 'salarios reales': 'ir-real-variacion-12m', sueldos: 'ir-real-variacion-12m',
  pib: 'bcch-pib-real-desest', imacec: 'bcch-imacec', dolar: 'dolar-observado', uf: 'bcch-uf', tpm: 'bcch-tpm', cobre: 'bcch-precio-cobre', pobreza: 'casen-pobreza-ingresos-comunal',
  homicidios: 'homicidios-consumados-tasa-nacional', homicidio: 'homicidios-consumados-tasa-nacional', 'tasa homicidios': 'homicidios-consumados-tasa-nacional', crimen: 'homicidios-consumados-tasa-nacional', criminalidad: 'homicidios-consumados-tasa-nacional', delincuencia: 'homicidios-consumados-tasa-nacional', asesinatos: 'homicidios-consumados-tasa-nacional',
};
// Palabras que solo indican el nivel territorial («por región», «comunal»): no cuentan como tema
const LEVEL = new Set(['region', 'regiones', 'regional', 'comuna', 'comunas', 'comunal', 'municipio', 'municipal']);
const near = (q: string, w: string) => q === w || (w.length >= 5 && q.length >= 5 && lev(q, w, 1) <= 1);

// «pobreza en La Pintana», «desempleo Biobío»: separa el lugar del tema y devuelve la serie en ese lugar
function placeHits(list: Entry[], qt: string[]): Hit[] {
  let best: { e: Entry; used: Set<number> }[] = [], bestN = 0;
  for (const e of list) {
    if (e.k !== 'comuna' && e.k !== 'region') continue;
    const name = e._tt!.filter((w) => w !== 'region');
    if (!name.length) continue;
    const used = new Set<number>();
    const ok = name.every((w) => { const i = qt.findIndex((q, j) => !used.has(j) && near(q, w)); if (i < 0) return false; used.add(i); return true; });
    if (!ok || used.size === qt.length) continue;
    const exact = name.filter((w) => qt.includes(w)).length;
    const n = used.size * 10 + exact; // a igual largo, gana la coincidencia exacta (Temuco antes que Pemuco)
    if (n > bestN) { best = [{ e, used }]; bestN = n; } else if (n === bestN) best.push({ e, used });
  }
  if (!best.length) return [];
  const wantsReg = qt.some((q) => q.startsWith('region')), wantsCom = qt.some((q) => q.startsWith('comun') || q.startsWith('municip'));
  best.sort((a, b) => (a.e.k === 'region' ? (wantsReg ? -1 : 1) : (wantsCom ? -1 : 0)) - (b.e.k === 'region' ? (wantsReg ? -1 : 1) : (wantsCom ? -1 : 0)));
  const out: Hit[] = [];
  for (const { e: place, used } of best.slice(0, 2)) {
    const rest = qt.filter((_, i) => !used.has(i) && !LEVEL.has(qt[i]));
    if (!rest.length) continue;
    const lvl = place.k === 'region' ? 'region' : 'comuna';
    const cut = (place.u.match(/(?:comuna|region)=(\w+)/) ?? [])[1];
    const all = search(list, rest.join(' '), (x) => x.k === 'serie' && x.geo === lvl, 6, true);
    const series = all.filter((h) => h.score >= all[0].score * 0.6); // solo las cercanas a la mejor
    series.forEach((h, i) => {
      const url = `${place.u.split('?')[0]}?serie=${h.e.id}&${lvl}=${cut}`;
      out.push({ e: { ...h.e, t: `${h.e.t} · ${place.t}`, u: url, map: url, v: null, sp: [] }, score: 200 + h.score - i, hl: [...h.hl, ...place._tt!] });
    });
    out.push({ e: place, score: 150, hl: place._tt! });
  }
  return out;
}

export function search(list: Entry[], query: string, filter?: (e: Entry) => boolean, limit = 60, noPlace = false): Hit[] {
  const qt = toks(query);
  const qn = norm(query).trim();
  const out: Hit[] = [];
  for (const e of list) {
    if (filter && !filter(e)) continue;
    if (!qt.length) { out.push({ e, score: 0, hl: [] }); continue; }
    let total = 0, missed = 0; const hl: string[] = [];
    for (const q of qt) {
      const [a, ha] = tokScore(q, e._tt!, 1.4);
      const [b] = a >= 9 ? [0] : tokScore(q, e._gt!, 0.8, true);
      const s = Math.max(a, b);
      if (s === 0) missed++; else total += s;
      if (ha) hl.push(ha);
    }
    if (missed > (qt.length >= 3 ? 1 : 0)) continue;
    total -= missed * 6;
    if (qn.length > 2 && e._tn!.includes(qn)) total += 8;
    if (qn.length > 2 && e._tn!.startsWith(qn)) total += 6;
    if ((e.k === 'comuna' || e.k === 'region') && e._tn === qn) total += 25;
    if (e.k === 'pagina') total += 1;
    if (e.k === 'serie') {
      if (e.geo === 'pais') total += 0.5;
      if (OFFICIAL.has(e.s ?? '')) total += 2.5;           // fuentes oficiales chilenas primero
      if (OFFICIAL.has(e.s ?? '') && qn.length > 3 && (e as any).kw?.split(' | ').includes(qn)) total += 20; // sinónimo exacto en serie oficial ("desempleo" → desocupación INE)
      total -= Math.max(0, e.t.length - 32) * 0.04;        // títulos generales antes que subgrupos
    }
    const pref = PREF[qt.filter((q) => !LEVEL.has(q)).join(' ')];
    if (e.k === 'serie' && pref) {
      const wantsReg = qt.some((q) => q.startsWith('region'));
      const target = wantsReg ? pref.replace(/-nacional$/, '-regional') : pref;
      if (e.id === target) total += 30;
    }
    out.push({ e, score: total, hl });
  }
  if (!noPlace && qt.length > 1) {
    const ph = placeHits(list, qt);
    if (ph.length) { const seen = new Set(ph.map((h) => h.e.u)); out.push(...ph); for (let i = out.length - 1; i >= 0; i--) if (out[i].score < 150 && seen.has(out[i].e.u)) out.splice(i, 1); }
  }
  out.sort((a, b) => b.score - a.score || a.e.t.localeCompare(b.e.t));
  return out.slice(0, limit);
}

export function highlight(text: string, words: string[]) {
  if (!words.length) return esc(text);
  const n = norm(text); let res = '', i = 0;
  const ranges: [number, number][] = [];
  for (const w of words) { let k = n.indexOf(w); while (k >= 0) { ranges.push([k, k + w.length]); k = n.indexOf(w, k + 1); } }
  ranges.sort((a, b) => a[0] - b[0]);
  for (const [a, b] of ranges) { if (a < i) continue; res += esc(text.slice(i, a)) + '<mark>' + esc(text.slice(a, b)) + '</mark>'; i = b; }
  return res + esc(text.slice(i));
}
export const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
export function sparkPath(v: number[], w = 120, h = 32) {
  if (!v || v.length < 2) return '';
  const mn = Math.min(...v), mx = Math.max(...v), sp = mx - mn || 1;
  return 'M' + v.map((y, i) => `${((i / (v.length - 1)) * (w - 2) + 1).toFixed(1)},${(h - 2 - ((y - mn) / sp) * (h - 4)).toFixed(1)}`).join('L');
}
export const fmtNum = (v: number | null | undefined) => v == null ? '—' : v.toLocaleString('es-CL', { maximumFractionDigits: Math.abs(v) >= 1000 ? 0 : Math.abs(v) >= 100 ? 1 : 2 });
