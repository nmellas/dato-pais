// Fichas territoriales: para cada comuna, el último valor de cada serie comunal y su posición entre las comunas.
import { loadCatalog, loadSeries, type Dataset } from './catalog';

export interface Entry { d: Dataset; date: string; value: number; rank: number; n: number; median: number }
export interface Profile { cut: string; name: string; region: string; regionCode: string; entries: Entry[] }

let cache: Map<string, Profile> | null = null;

export function comunaProfiles(): Map<string, Profile> {
  if (cache) return cache;
  cache = new Map();
  const all = loadCatalog().datasets;
  // Nombres de región por código, desde una serie regional
  const regName = new Map<string, string>();
  const rd = all.find((d) => d.id === 'ine-poblacion-proyectada-region-base2024') ?? all.find((d) => d.geo_level === 'region');
  if (rd) for (const r of loadSeries(rd)) if (r.region_code && r.region) regName.set(r.region_code, r.region);
  const sets = all.filter((d) => d.geo_level === 'comuna');
  for (const d of sets) {
    const rows = loadSeries(d).filter((r) => r.value != null && r.comuna_code);
    // Último período por comuna y ranking dentro de ese período
    const last = new Map<string, (typeof rows)[number]>();
    for (const r of rows) { const p = last.get(r.comuna_code!); if (!p || r.date > p.date) last.set(r.comuna_code!, r); }
    const byDate = new Map<string, number[]>();
    for (const r of rows) (byDate.get(r.date) ?? byDate.set(r.date, []).get(r.date)!).push(r.value!);
    for (const v of byDate.values()) v.sort((a, b) => b - a);
    for (const [cut, r] of last) {
      const vals = byDate.get(r.date)!;
      const rc = r.region_code ?? cut.slice(0, 2);
      const prof = cache.get(cut) ?? { cut, name: r.comuna ?? cut, region: regName.get(rc) ?? r.region ?? '', regionCode: rc, entries: [] };
      prof.entries.push({ d, date: r.date, value: r.value!, rank: vals.indexOf(r.value!) + 1, n: vals.length, median: vals[Math.floor(vals.length / 2)] });
      cache.set(cut, prof);
    }
  }
  return cache;
}
