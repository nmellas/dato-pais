import fs from 'node:fs';
import path from 'node:path';

export interface Dataset {
  id: string; title: string; description?: string; topic: string;
  geo_level: 'pais' | 'region' | 'comuna'; frequency: string; unit: string;
  source: string; source_short?: string; source_url: string; api_url?: string;
  license?: string; citation: string; last_observation?: string; updated: string;
  projection_from?: string; notes?: string;
  files: { json: string; csv: string };
}
export interface Row { date: string; value: number | null; region_code?: string; region?: string; comuna_code?: string; comuna?: string }

const DATA = path.resolve('public/data');

// Temas que se fusionan en la interfaz (los datos originales no cambian)
const TOPIC_MERGE: Record<string, string> = { desigualdad: 'social' };
export function loadCatalog(): { generated?: string; datasets: Dataset[] } {
  try {
    const c = JSON.parse(fs.readFileSync(path.join(DATA, 'catalog.json'), 'utf8'));
    for (const d of c.datasets) d.topic = TOPIC_MERGE[d.topic] ?? d.topic;
    return c;
  } catch { return { datasets: [] }; }
}
export function loadSeries(d: Dataset): Row[] {
  try { return JSON.parse(fs.readFileSync(path.join(DATA, d.files.json), 'utf8')).data ?? []; }
  catch { return []; }
}
export const TOPICS: Record<string, string> = {
  macro: 'Actividad', precios: 'Precios', empleo: 'Empleo', externo: 'Sector externo',
  fiscal: 'Fiscal', regional: 'Actividad regional', social: 'Pobreza y desigualdad',
  salud: 'Salud', educacion: 'Educación', demografia: 'Demografía', energia: 'Energía', medioambiente: 'Medio ambiente',
  empresas: 'Empresas', finanzas: 'Finanzas y crédito', gobernanza: 'Gobernanza', seguridad: 'Seguridad y delitos', vivienda: 'Vivienda e infraestructura',
  pensiones: 'Pensiones', comunal: 'Comunal',
};
export const FREQ: Record<string, string> = { A: 'Anual', Q: 'Trimestral', M: 'Mensual', D: 'Diaria' };
export const GEO: Record<string, string> = { pais: 'Nacional', region: 'Regional', comuna: 'Comunal' };

export function fmt(v: number | null | undefined, unit = ''): string {
  if (v == null || Number.isNaN(v)) return '—';
  const abs = Math.abs(v);
  const digits = abs >= 1000 ? 0 : abs >= 100 ? 1 : 2;
  return v.toLocaleString('es-CL', { maximumFractionDigits: digits, minimumFractionDigits: abs >= 1000 ? 0 : 1 });
}
