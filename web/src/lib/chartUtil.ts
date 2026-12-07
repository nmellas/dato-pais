// Utilidades compartidas por los gráficos (fechas, ejes y cifras legibles).

/** Convierte una fecha de serie (AAAA, AAAA-MM, AAAA-Qn, AAAA-MM-DD) en Date. */
export function toDate(s: string): Date {
  s = String(s);
  if (/^\d{4}$/.test(s)) return new Date(+s, 0, 1);
  const q = s.match(/^(\d{4})-Q(\d)$/);
  if (q) return new Date(+q[1], (+q[2] - 1) * 3, 1);
  const [y, m, d] = s.split('-').map(Number);
  return new Date(y, (m || 1) - 1, d || 1);
}

/** Etiquetas compactas para el eje Y: 15 mil, 2,5 M, 1.200 M... */
export const yTick = (v: number) =>
  Math.abs(v) >= 10000 ? v.toLocaleString('es-CL', { notation: 'compact', maximumFractionDigits: 1 }) : v.toLocaleString('es-CL');

const PESOS: [RegExp, number][] = [
  [/^miles de millones de pesos/i, 1e9],
  [/^millones de pesos/i, 1e6],
  [/^miles de pesos/i, 1e3],
];

/** Cifra legible para montos en pesos: 14.925.256 «miles de pesos» → «$14.925 millones». Otras unidades, sin cambios. */
export function humanize(v: number | null | undefined, unit = ''): { num: string; unit: string; raw?: string } {
  if (v == null || Number.isNaN(v)) return { num: '—', unit };
  for (const [re, mult] of PESOS) {
    const m = unit.match(re);
    if (!m) continue;
    const rest = unit.slice(m[0].length).trim(); // p. ej. «nominales», «de 2018»
    const p = v * mult;
    const a = Math.abs(p);
    const [div, word] = a >= 1e12 ? [1e12, 'billones'] : a >= 1e6 ? [1e6, 'millones'] : [1, ''];
    const n = p / div;
    const num = '$' + n.toLocaleString('es-CL', { maximumFractionDigits: Math.abs(n) >= 100 ? 0 : 1 });
    return { num: word ? `${num} ${word}` : num, unit: ['de pesos', rest].filter(Boolean).join(' '), raw: `${v.toLocaleString('es-CL')} ${unit}` };
  }
  const a = Math.abs(v);
  return { num: v.toLocaleString('es-CL', { maximumFractionDigits: a >= 1000 ? 0 : a >= 100 ? 1 : 2 }), unit };
}

/** Formateador del eje Y según la unidad: los montos en pesos se muestran en «$… mill.» o «$… bill.». */
export function yTickFor(unit = '') {
  const hit = PESOS.find(([re]) => re.test(unit));
  if (!hit) return yTick;
  return (v: number) => {
    const p = v * hit[1], a = Math.abs(p);
    if (a >= 1e12) return '$' + (p / 1e12).toLocaleString('es-CL', { maximumFractionDigits: 1 }) + ' bill.';
    if (a >= 1e6) return '$' + (p / 1e6).toLocaleString('es-CL', { maximumFractionDigits: 0 }) + ' mill.';
    return '$' + p.toLocaleString('es-CL');
  };
}
