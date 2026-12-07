// Fichas territoriales: para cada comuna o región, el último valor de cada serie y su posición entre sus pares.
import { loadCatalog, loadSeries, type Dataset } from './catalog';

export interface Entry { d: Dataset; date: string; value: number; rank: number; n: number; median: number }
export interface Profile { cut: string; name: string; region: string; regionCode: string; entries: Entry[] }

const cache: Record<string, Map<string, Profile>> = {};

function build(level: 'comuna' | 'region'): Map<string, Profile> {
  if (cache[level]) return cache[level];
  const out = new Map<string, Profile>();
  const all = loadCatalog().datasets;
  const regName = new Map<string, string>();
  const rd = all.find((d) => d.id === 'ine-poblacion-proyectada-region-base2024') ?? all.find((d) => d.geo_level === 'region');
  if (rd) for (const r of loadSeries(rd)) if (r.region_code && r.region) regName.set(r.region_code, r.region);
  const key = level === 'comuna' ? 'comuna_code' : 'region_code';
  for (const d of all.filter((x) => x.geo_level === level)) {
    const yr = String(new Date().getFullYear());
    // En series con proyecciones se usa el año en curso, no el último año proyectado
    const rows = loadSeries(d).filter((r) => r.value != null && r[key] && (!d.projection_from || String(r.date).slice(0, 4) <= yr));
    const last = new Map<string, (typeof rows)[number]>();
    for (const r of rows) { const p = last.get(r[key]!); if (!p || r.date > p.date) last.set(r[key]!, r); }
    const byDate = new Map<string, number[]>();
    for (const r of rows) (byDate.get(r.date) ?? byDate.set(r.date, []).get(r.date)!).push(r.value!);
    for (const v of byDate.values()) v.sort((a, b) => b - a);
    for (const [code, r] of last) {
      const vals = byDate.get(r.date)!;
      const rc = r.region_code ?? code.slice(0, 2);
      const name = level === 'comuna' ? (r.comuna ?? code) : (regName.get(code) ?? r.region ?? code);
      const prof = out.get(code) ?? { cut: code, name, region: regName.get(rc) ?? r.region ?? '', regionCode: rc, entries: [] };
      prof.entries.push({ d, date: r.date, value: r.value!, rank: vals.indexOf(r.value!) + 1, n: vals.length, median: vals[Math.floor(vals.length / 2)] });
      out.set(code, prof);
    }
  }
  return (cache[level] = out);
}

export const comunaProfiles = () => build('comuna');
export const regionProfiles = () => build('region');
