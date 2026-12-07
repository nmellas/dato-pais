// Zoom y arrastre para los mapas: botones + / − / ⟲, pellizco en celular y ctrl/⌘ + rueda en computador
// (la rueda sola sigue desplazando la página).
import * as d3 from 'd3';

export function zoomLayer(svgSel: string, holder: HTMLElement) {
  const svg = d3.select<SVGSVGElement, unknown>(svgSel);
  let g = svg.select<SVGGElement>('g.zl');
  if (!g.empty()) return g;
  g = svg.append('g').attr('class', 'zl');
  // Tope de arrastre: el cuadro más un margen que crece con el zoom (lo justo para centrar una esquina);
  // sin zoom el margen es cero. Se recalcula porque el viewBox cambia al elegir región.
  const bounds = (k = d3.zoomTransform(svg.node()!).k): [[number, number], [number, number]] => {
    const vb = (svg.attr('viewBox') ?? '0 0 0 0').split(/\s+/).map(Number);
    const f = Math.min(1, Math.max(k - 1, 0)) / (2 * Math.max(k, 1));
    const mx = vb[2] * f, my = vb[3] * f;
    return [[vb[0] - mx, vb[1] - my], [vb[0] + vb[2] + mx, vb[1] + vb[3] + my]];
  };
  const zoom = d3.zoom<SVGSVGElement, unknown>()
    .scaleExtent([1, 10])
    .translateExtent(bounds())
    .filter((ev: any) => (ev.type === 'wheel' ? ev.ctrlKey || ev.metaKey : !ev.button))
    .on('start', () => { zoom.translateExtent(bounds()); })
    .on('zoom', (ev) => { zoom.translateExtent(bounds(ev.transform.k)); g.attr('transform', ev.transform.toString()); holder.classList.toggle('zoomed', ev.transform.k > 1.01); });
  svg.call(zoom).on('dblclick.zoom', null);
  const box = document.createElement('div');
  box.className = 'zoom-ctl';
  box.innerHTML = '<button type="button" data-z="in" aria-label="Acercar mapa">+</button><button type="button" data-z="out" aria-label="Alejar mapa">−</button><button type="button" data-z="reset" aria-label="Restablecer zoom" title="Ver todo">⟲</button>';
  box.addEventListener('click', (ev) => {
    const z = (ev.target as HTMLElement).closest('button')?.dataset.z;
    zoom.translateExtent(bounds());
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
