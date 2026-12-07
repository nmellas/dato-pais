// Descarga de imágenes PNG «para compartir»: título, gráfico o mapa, leyenda, fuente y marca de Dato País.
// Siempre en modo claro, para que se vean bien impresas o en redes. Se arma un SVG y se rasteriza a PNG.
import * as d3 from 'd3';

const LIGHT: Record<string, string> = {
  paper: '#ffffff', 'paper-2': '#e9ebe6', ink: '#111316', 'ink-2': '#464b53', 'ink-3': '#7a8089',
  rule: '#d5d8d2', accent: '#1d4ed8', 'accent-2': '#e4572e', card: '#ffffff',
  sans: 'IBM Plex Sans, Helvetica Neue, Arial, sans-serif', mono: 'IBM Plex Mono, Menlo, monospace',
};
const FONT = LIGHT.sans;
const esc = (s: unknown) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
const lightVars = (s: string) => s.replace(/var\(--([\w-]+)\)/g, (_, k) => LIGHT[k] ?? '#111316');

/** Corta un texto en líneas que quepan en `width` px (ancho aproximado por carácter). */
function wrap(text: string, width: number, size: number): string[] {
  const max = Math.max(10, Math.floor(width / (size * 0.53)));
  const out: string[] = []; let line = '';
  for (const w of String(text ?? '').split(/\s+/)) {
    if ((line + ' ' + w).trim().length > max && line) { out.push(line); line = w; } else line = (line + ' ' + w).trim();
  }
  if (line) out.push(line);
  return out;
}
function textBlock(lines: string[], x: number, y: number, size: number, attrs: string, lh = 1.25) {
  return lines.map((l, i) => `<text x="${x}" y="${y + size + i * size * lh}" font-size="${size}" ${attrs}>${esc(l)}</text>`).join('');
}

export type Head = { title: string; subtitle?: string; source: string };
type Legend = { color: string; label: string; dash?: boolean }[];

/** Arma el marco común: encabezado, contenido (svg interno de w×h) y pie. */
function frame(head: Head, w: number, inner: string, h: number, legend?: Legend) {
  const pad = Math.round(Math.max(28, w * 0.045));
  const W = w + 2 * pad;
  const tSize = Math.round(Math.min(30, Math.max(18, W / 34)));
  const tl = wrap(head.title, w, tSize);
  let y = pad;
  let out = `<rect width="100%" height="100%" fill="#ffffff"/><rect width="${W}" height="5" fill="${LIGHT.accent}"/>`;
  out += textBlock(tl, pad, y, tSize, `font-weight="700" fill="${LIGHT.ink}"`); y += tl.length * tSize * 1.25;
  if (head.subtitle) { const sl = wrap(head.subtitle, w, 14); out += textBlock(sl, pad, y + 4, 14, `fill="${LIGHT['ink-2']}"`); y += 6 + sl.length * 17.5; }
  if (legend?.length) {
    y += 10; let x = pad;
    for (const it of legend) {
      const lw = 26 + it.label.length * 7.2;
      if (x + lw > pad + w) { x = pad; y += 20; }
      out += `<line x1="${x}" x2="${x + 18}" y1="${y + 9}" y2="${y + 9}" stroke="${it.color}" stroke-width="3" ${it.dash ? 'stroke-dasharray="4,3"' : ''}/>`;
      out += `<text x="${x + 24}" y="${y + 13}" font-size="13" fill="${LIGHT['ink-2']}">${esc(it.label)}</text>`;
      x += lw + 12;
    }
    y += 20;
  }
  y += 14;
  out += `<g transform="translate(${pad},${y})">${inner}</g>`; y += h + 18;
  out += `<line x1="${pad}" x2="${W - pad}" y1="${y}" y2="${y}" stroke="${LIGHT.rule}"/>`; y += 8;
  // Imagotipo a la izquierda (cuadrado = 0,625 y separación = 0,375 × tamaño de letra, como en el encabezado del sitio); fuente a la derecha
  const fs = 22, sq = fs * 0.625, gap = fs * 0.375, logoW = sq + gap + fs * 0.6 * 9;
  y += 6;
  out += `<rect x="${pad}" y="${y + fs * 0.72 - sq}" width="${sq}" height="${sq}" fill="${LIGHT['accent-2']}"/>`;
  out += `<text x="${pad + sq + gap}" y="${y + fs * 0.78}" font-size="${fs}" font-weight="600" letter-spacing="${-0.02 * fs}" font-family="${LIGHT.mono}" fill="${LIGHT.ink}">Dato País</text>`;
  out += `<text x="${pad + sq + gap}" y="${y + fs * 0.78 + 16}" font-size="11" font-family="${LIGHT.mono}" fill="${LIGHT['ink-3']}">datopais.cl</text>`;
  const fl = wrap('Fuente: ' + head.source, w - logoW - 40, 12);
  fl.forEach((l, i) => { out += `<text x="${W - pad}" y="${y + 13 + i * 15}" font-size="12" text-anchor="end" fill="${LIGHT['ink-3']}">${esc(l)}</text>`; });
  y += Math.max(fs + 20, fl.length * 15) + pad - 10;
  return { svg: `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${Math.round(y)}" viewBox="0 0 ${W} ${Math.round(y)}" font-family="${FONT}">${out}</svg>`, W, H: Math.round(y) };
}

/** Imagen de un gráfico de Observable Plot ya dibujado en `holder`. */
export function chartImage(holder: Element, head: Head, legend?: Legend) {
  const svgs = [...holder.querySelectorAll('svg')] as SVGSVGElement[];
  const src = svgs.sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight)[0];
  if (!src) return null;
  const c = src.cloneNode(true) as SVGSVGElement;
  c.querySelectorAll('[aria-label="tip"], [aria-label="rule"][pointer-events]').forEach((n) => n.remove());
  const w = +(src.getAttribute('width') ?? src.clientWidth), h = +(src.getAttribute('height') ?? src.clientHeight);
  c.setAttribute('x', '0'); c.setAttribute('y', '0'); c.setAttribute('width', String(w)); c.setAttribute('height', String(h));
  c.style.color = LIGHT['ink-2']; c.style.background = 'transparent';
  const inner = lightVars(new XMLSerializer().serializeToString(c)).replace(/currentColor/g, LIGHT['ink-2']);
  return frame(head, w, inner, h, legend);
}

// ---------- Mapas ----------
export const PALETTES: Record<string, string[]> = {
  'Atardecer': ['#fde7a9', '#f8a65a', '#e4572e', '#a3226b', '#3b0f70'],
  'Azules': ['#eff3ff', '#bdd7e7', '#6baed6', '#3182bd', '#08519c'],
  'Verdes': ['#edf8e9', '#bae4b3', '#74c476', '#31a354', '#006d2c'],
  'Rojos': ['#fee5d9', '#fcae91', '#fb6a4a', '#de2d26', '#a50f15'],
  'Morados': ['#f2f0f7', '#cbc9e2', '#9e9ac8', '#756bb1', '#54278f'],
  'Viridis': ['#fde725', '#5ec962', '#21918c', '#3b528b', '#440154'],
  'Grises': ['#f0f0f0', '#bdbdbd', '#969696', '#636363', '#252525'],
  'Rojo–azul': ['#ca0020', '#f4a582', '#f2f2f2', '#92c5de', '#0571b0'],
};
export type MapData = Head & {
  vbW: number; vbH: number; unit: string;
  items: { d: string; value: number | null; name: string }[];
  /** Lista ordenada de mayor a menor de los territorios con dato. */
  ranked: { name: string; value: number }[];
  fmt: (v: number) => string;
  /** Cuántos mostrar arriba y abajo; si caben todos, se muestra el ranking completo. */
  topN?: number;
};
export type MapOpts = { layout: 'map' | 'rank'; palette: string; invert: boolean };

export function mapImage(m: MapData, o: MapOpts) {
  const pal = [...(PALETTES[o.palette] ?? PALETTES['Atardecer'])]; if (o.invert) pal.reverse();
  const vals = m.items.map((i) => i.value).filter((v): v is number => v != null);
  const q = d3.scaleQuantile<string>().domain(vals).range(pal);
  const th = q.quantiles();
  const maxH = 720, mapW0 = 560;
  const s = Math.min(mapW0 / m.vbW, maxH / m.vbH), mw = m.vbW * s, mh = m.vbH * s;
  const sw = m.items.length > 60 ? 0.35 : 0.8;
  let inner = `<g transform="scale(${s})">${m.items.map((i) => `<path d="${i.d}" fill="${i.value != null ? q(i.value) : '#e9ebe6'}" stroke="#ffffff" stroke-width="${sw / s}" stroke-linejoin="round"/>`).join('')}</g>`;
  // Leyenda de quintiles bajo el mapa
  const legW = Math.max(mw, 420), cell = legW / pal.length;
  const lab = (i: number) => (i === 0 ? '< ' + m.fmt(th[0]) : i === pal.length - 1 ? '≥ ' + m.fmt(th[i - 1]) : m.fmt(th[i - 1]) + '–' + m.fmt(th[i]));
  let ly = mh + 22;
  inner += pal.map((c, i) => `<rect x="${i * cell}" y="${ly}" width="${cell - 4}" height="12" fill="${c}" stroke="#d5d8d2" stroke-width="0.5"/><text x="${i * cell}" y="${ly + 28}" font-size="11.5" fill="${LIGHT['ink-2']}">${esc(lab(i))}</text>`).join('');
  inner += `<text x="0" y="${ly + 48}" font-size="11.5" fill="${LIGHT['ink-3']}">Quintiles · ${esc(m.unit)}</text>`;
  let w = legW, h = ly + 52;
  if (o.layout === 'rank') {
    const x0 = legW + 44, colW = 330, n = m.topN ?? 10, rh = 23;
    const all = m.ranked.length <= 2 * n + 1;
    const row = (r: { name: string; value: number }, i: number, y: number) =>
      `<rect x="${x0}" y="${y + 6}" width="10" height="10" fill="${q(r.value)}" stroke="#d5d8d2" stroke-width="0.5"/>` +
      `<text x="${x0 + 18}" y="${y + 16}" font-size="12" fill="${LIGHT['ink-3']}" font-family="${LIGHT.mono}">${i}</text>` +
      `<text x="${x0 + 46}" y="${y + 16}" font-size="13.5" fill="${LIGHT.ink}">${esc(r.name.length > 30 ? r.name.slice(0, 29) + '…' : r.name)}</text>` +
      `<text x="${x0 + colW}" y="${y + 16}" font-size="13.5" text-anchor="end" fill="${LIGHT.ink}" font-family="${LIGHT.mono}">${esc(m.fmt(r.value))}</text>` +
      `<line x1="${x0}" x2="${x0 + colW}" y1="${y + rh}" y2="${y + rh}" stroke="#ececea"/>`;
    const headTxt = (t: string, y: number) => `<text x="${x0}" y="${y + 14}" font-size="13" font-weight="700" fill="${LIGHT.ink}" letter-spacing=".04em">${esc(t.toUpperCase())}</text><line x1="${x0}" x2="${x0 + colW}" y1="${y + 22}" y2="${y + 22}" stroke="${LIGHT.ink}" stroke-width="1.5"/>`;
    let y = 0;
    if (all) {
      inner += headTxt('Ranking', y); y += 26;
      m.ranked.forEach((r, i) => { inner += row(r, i + 1, y); y += rh; });
    } else {
      inner += headTxt('Más altos', y); y += 26;
      m.ranked.slice(0, n).forEach((r, i) => { inner += row(r, i + 1, y); y += rh; });
      y += 22; inner += headTxt('Más bajos', y); y += 26;
      const L = m.ranked.length;
      m.ranked.slice(-n).reverse().forEach((r, i) => { inner += row(r, L - i, y); y += rh; });
    }
    w = x0 + colW; h = Math.max(h, y);
  }
  return frame(m, w, inner, h);
}

// ---------- Rasterizado y descarga ----------
export async function toPNG(svg: string, W: number): Promise<Blob> {
  const scale = Math.max(2, Math.min(3, 2400 / W));
  const img = new Image();
  const url = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml;charset=utf-8' }));
  try {
    await new Promise((ok, err) => { img.onload = ok; img.onerror = err; img.src = url; });
    const cv = document.createElement('canvas');
    cv.width = Math.round(img.width * scale); cv.height = Math.round(img.height * scale);
    const ctx = cv.getContext('2d')!; ctx.scale(scale, scale); ctx.drawImage(img, 0, 0);
    return await new Promise((ok) => cv.toBlob((b) => ok(b!), 'image/png'));
  } finally { URL.revokeObjectURL(url); }
}
async function download(svg: string, W: number, name: string) {
  const b = await toPNG(svg, W);
  const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = name.replace(/[^\w.-]+/g, '-') + '.png';
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

// ---------- Diálogo con vista previa ----------
let dlg: HTMLDialogElement | null = null;
function dialog() {
  if (dlg) return dlg;
  dlg = document.createElement('dialog');
  dlg.className = 'imgdlg';
  dlg.innerHTML = `<form method="dialog" class="imgdlg-in">
    <div class="imgdlg-head"><strong>Descargar imagen</strong><button class="imgdlg-x" value="x" aria-label="Cerrar">✕</button></div>
    <div class="imgdlg-opts"></div>
    <div class="imgdlg-prev"></div>
    <div class="imgdlg-foot"><button type="button" class="btn primary imgdlg-go">Descargar PNG</button><span class="small muted">Imagen en alta resolución, lista para redes o documentos.</span></div>
  </form>`;
  document.body.append(dlg);
  dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg!.close(); });
  return dlg;
}

/** Abre el diálogo para un gráfico (sin opciones). */
export function openChartDialog(build: () => { svg: string; W: number } | null, name: string) {
  const d = dialog();
  const r = build(); if (!r) return;
  d.querySelector('.imgdlg-opts')!.innerHTML = '';
  d.querySelector('.imgdlg-prev')!.innerHTML = r.svg;
  (d.querySelector('.imgdlg-go') as HTMLButtonElement).onclick = () => download(r.svg, r.W, name);
  d.showModal();
}

/** Abre el diálogo para un mapa, con diseño (solo mapa o con ranking) y paleta de colores. */
export function openMapDialog(get: () => MapData, name: string) {
  const d = dialog();
  const m = get();
  const o: MapOpts = { layout: 'map', palette: localStorage.getItem('img-pal') ?? 'Atardecer', invert: false };
  if (!PALETTES[o.palette]) o.palette = 'Atardecer';
  const opts = d.querySelector('.imgdlg-opts')!;
  opts.innerHTML = `
    <div class="imgdlg-row" role="radiogroup" aria-label="Diseño"><span class="imgdlg-lab">Diseño</span>
      <label><input type="radio" name="lay" value="map" checked> Solo el mapa</label>
      <label><input type="radio" name="lay" value="rank"> Mapa con ${m.ranked.length <= 2 * (m.topN ?? 10) + 1 ? 'el ranking' : 'más altos y más bajos'}</label></div>
    <div class="imgdlg-row"><span class="imgdlg-lab">Colores</span><span class="imgdlg-pals">${Object.entries(PALETTES).map(([k, p]) => `<button type="button" data-p="${k}" title="${k}" aria-label="Paleta ${k}"><span>${p.map((c) => `<i style="background:${c}"></i>`).join('')}</span>${k}</button>`).join('')}</span>
      <label><input type="checkbox" name="inv"> Invertir</label></div>`;
  const prev = d.querySelector('.imgdlg-prev')!;
  let cur = mapImage(m, o);
  const paint = () => {
    cur = mapImage(m, o); prev.innerHTML = cur.svg;
    opts.querySelectorAll<HTMLButtonElement>('[data-p]').forEach((b) => b.classList.toggle('on', b.dataset.p === o.palette));
  };
  opts.querySelectorAll<HTMLInputElement>('input[name=lay]').forEach((i) => i.addEventListener('change', () => { o.layout = i.value as MapOpts['layout']; paint(); }));
  opts.querySelector<HTMLInputElement>('input[name=inv]')!.addEventListener('change', (e) => { o.invert = (e.target as HTMLInputElement).checked; paint(); });
  opts.querySelectorAll<HTMLButtonElement>('[data-p]').forEach((b) => b.addEventListener('click', () => { o.palette = b.dataset.p!; localStorage.setItem('img-pal', o.palette); paint(); }));
  (d.querySelector('.imgdlg-go') as HTMLButtonElement).onclick = () => download(cur.svg, cur.W, name);
  paint();
  d.showModal();
}
