// Íconos (trazo, viewBox 24) y color por tipo de resultado o tema.
const P: Record<string, string> = {
  macro: 'M3 20h18M6 16l4-5 3 3 5-7M18 7h-3M18 7v3',
  precios: 'M20 12l-8 8-9-9V3h8l9 9zM7.5 7.5h.01',
  empleo: 'M4 8h16v11H4zM9 8V5h6v3M4 13h16',
  externo: 'M12 3a9 9 0 100 18 9 9 0 000-18zM3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18',
  fiscal: 'M3 10l9-6 9 6M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 20h18',
  social: 'M9 11a3 3 0 100-6 3 3 0 000 6zM3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M17 11a2.5 2.5 0 100-5M21 20c0-2.6-1.6-4.8-4-5.6',
  salud: 'M12 20s-7-4.4-7-10a4 4 0 017-2.6A4 4 0 0119 10c0 5.6-7 10-7 10zM9 11h6M12 8v6',
  educacion: 'M2 9l10-5 10 5-10 5L2 9zM6 11v5c0 1.5 2.7 3 6 3s6-1.5 6-3v-5',
  demografia: 'M7 7a2 2 0 100-4 2 2 0 000 4zM17 7a2 2 0 100-4 2 2 0 000 4zM5 21v-7H3l2-5h4l2 5H9v7M15 21v-7l-2-5h8l-2 5v7',
  energia: 'M13 2L4 14h7l-1 8 9-12h-7l1-8z',
  medioambiente: 'M5 21c0-9 6-15 15-16-1 9-7 15-15 16zM5 21l8-8',
  empresas: 'M4 21V7l6-3v17M10 21V9l10 3v9M7 9v.01M7 13v.01M7 17v.01M14 14v.01M17 14v.01M14 18v.01M17 18v.01M2 21h20',
  finanzas: 'M3 7h18v10H3zM12 12m-2.5 0a2.5 2.5 0 105 0 2.5 2.5 0 10-5 0M6 10v.01M18 14v.01',
  gobernanza: 'M12 3l8 4v5c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V7l8-4zM9 12l2 2 4-4',
  seguridad: 'M12 3l9 16H3L12 3zM12 10v4M12 17v.01',
  vivienda: 'M3 11l9-7 9 7M5 10v10h14V10M10 20v-5h4v5',
  pensiones: 'M8.6 6.6a2 2 0 100-4 2 2 0 000 4zM9.4 8.2c1.4 1.5 1.9 3.3 1.7 5.6M11.1 13.8l-1.6 7.2M11.1 13.8l1.6 7.2M9.8 9.8L6.6 12.6M5.4 21v-8.2c0-1.2 2.2-1.2 2.2 0M10.4 10.2l3.1 2.9M17.6 6.6a2 2 0 100-4 2 2 0 000 4zM17.6 8.6v5.4M17.6 14l-1.4 7M17.6 14l1.4 7M17.6 10.2l-3.6 3M17.6 10.2l2.4 3',
  comunal: 'M12 21s-7-6.2-7-11a7 7 0 0114 0c0 4.8-7 11-7 11zM12 12.5a2.5 2.5 0 100-5 2.5 2.5 0 000 5z',
  regional: 'M9 4L3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14',
  region: 'M9 4L3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14',
  comuna: 'M12 21s-7-6.2-7-11a7 7 0 0114 0c0 4.8-7 11-7 11zM12 12.5a2.5 2.5 0 100-5 2.5 2.5 0 000 5z',
  home: 'M3 11l9-7 9 7M5 10v10h14V10',
  map: 'M9 4L3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14',
  list: 'M8 6h13M8 12h13M8 18h13M3.5 6h.01M3.5 12h.01M3.5 18h.01',
  book: 'M4 4h6a3 3 0 013 3v14a2 2 0 00-2-2H4zM20 4h-6a3 3 0 00-3 3v14a2 2 0 012-2h7z',
  search: 'M11 18a7 7 0 100-14 7 7 0 000 14zM20 20l-4-4',
};
const C: Record<string, string> = {
  macro: '#1d4ed8', precios: '#e4572e', empleo: '#0b7a75', externo: '#2e86ab', fiscal: '#6a4c93', social: '#d1495b',
  salud: '#ef476f', educacion: '#f2a541', demografia: '#8e44ad', energia: '#e9b310', medioambiente: '#3bb273', empresas: '#2f4858',
  finanzas: '#c08b2c', gobernanza: '#5c6bc0', seguridad: '#8d3b3b', vivienda: '#9c6644', pensiones: '#17a398', comunal: '#b5179e', regional: '#0f5c63',
  region: '#0f5c63', comuna: '#b5179e', home: '#111316', map: '#0f5c63', list: '#464b53', book: '#464b53', search: '#464b53',
};
export const icon = (k: string, size = 18) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${P[k] ?? P.search}"/></svg>`;
export const iconColor = (k: string) => C[k] ?? '#464b53';
