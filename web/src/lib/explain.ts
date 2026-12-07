// Explicación de una línea por serie («qué mide y por qué importa»), para público general.
// Fuente: src/data/explicaciones.tsv, generado por pipeline/manual/explicaciones_gen.py.
import raw from '../data/explicaciones.tsv?raw';
const EXPL = new Map(raw.split('\n').filter(Boolean).map((l) => l.split('\t') as [string, string]));
export const explain = (id: string) => EXPL.get(id) ?? '';
