// Zoom y arrastre para los mapas: botones + / − / ⟲, pellizco en celular y ctrl/⌘ + rueda en computador
// (la rueda sola sigue desplazando la página).
import * as d3 from 'd3';

export function zoomLayer(svgSel: string, holder: HTMLElement) {
  const svg = d3.select<SVGSVGElement, unknown>(svgSel);
  let g = svg.select<SVGGElement>('g.zl');
  if (!g.empty()) return g;
  g = svg.append('g').attr('class', 'zl');
  const zoom = d3.zoom<SVGSVGElement, unknown>()
    .scaleExtent([1, 10])
    .filter((ev: any) => (ev.type === 'wheel' ? ev.ctrlKey || ev.metaKey : !ev.button))
    .on('zoom', (ev) => { g.attr('transform', ev.transform.toString()); holder.classList.toggle('zoomed', ev.transform.k > 1.01); });
  svg.call(zoom).on('dblclick.zoom', null);
  const box = document.createElement('div');
  box.className = 'zoom-ctl';
  box.innerHTML = '<button type="button" data-z="in" aria-label="Acercar mapa">+</button><button type="button" data-z="out" aria-label="Alejar mapa">−</button><button type="button" data-z="reset" aria-label="Restablecer zoom" title="Ver todo">⟲</button>';
  box.addEventListener('click', (ev) => {
    const z = (ev.target as HTMLElement).closest('button')?.dataset.z;
    const t = svg.transition().duration(300);
    if (z === 'in') zoom.scaleBy(t, 1.6);
    else if (z === 'out') zoom.scaleBy(t, 1 / 1.6);
    else if (z === 'reset') zoom.transform(t, d3.zoomIdentity);
  });
  holder.append(box);
  (svg.node() as any).__resetZoom = () => svg.call(zoom.transform, d3.zoomIdentity);
  return g;
}

export function resetZoom(svgSel: string) {
  const n = document.querySelector(svgSel) as any;
  n?.__resetZoom?.();
}
