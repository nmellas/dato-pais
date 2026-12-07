// Un color por región, asignado de norte a sur y alternando tonos para que las regiones vecinas contrasten.
export const NORTE_A_SUR = ['15', '01', '02', '03', '04', '05', '13', '06', '07', '16', '08', '09', '14', '10', '11', '12'];
const PALETA = [
  '#e4572e', '#2e86ab', '#f2a541', '#6a4c93', '#3bb273', '#d1495b', '#1d4ed8', '#c08b2c',
  '#8e44ad', '#17a398', '#ef6f6c', '#2f4858', '#9bc53d', '#b5179e', '#0b7a75', '#5c6bc0',
];
export const REGION_COLOR: Record<string, string> = Object.fromEntries(NORTE_A_SUR.map((c, i) => [c, PALETA[i]]));
export const regionColor = (cut?: string) => (cut && REGION_COLOR[cut]) || '#888';
// Nombre corto para botones y leyendas
export const regionShort = (n = '') => n.replace(/^Región (de |del )?/i, '').replace('Metropolitana de Santiago', 'Metropolitana').replace("Libertador General Bernardo O'Higgins", "O'Higgins")
  .replace(/^Aysén.*/, 'Aysén').replace(/^Magallanes.*/, 'Magallanes').replace(/^La Araucanía$/, 'Araucanía');
