// Botones de descarga y cita para los paneles de los mapas.
export function renderActions(el: HTMLElement, meta: any, base: string, onImage?: () => void) {
  const e = (s: string) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
  el.innerHTML = `
    <a class="btn primary mfull" href="${base}/datos/${meta.id}">Ver ficha completa de la serie →</a>
    <div class="mact">
      <a class="btn" href="${base}/data/${meta.files.csv}" download>Descargar CSV</a>
      <a class="btn" href="${base}/data/${meta.files.json}" download>JSON</a>
      ${onImage ? '<button class="btn" type="button" data-img>Descargar imagen</button>' : ''}
      <button class="btn" type="button" data-cite>Copiar cita</button>
    </div>
    <p class="mcite">${e(meta.citation)}</p>
    <p class="msrc">Fuente original: <a href="${e(meta.source_url)}" target="_blank" rel="noopener">${e(meta.source)}</a>${meta.notes ? ` · <span title="${e(meta.notes)}">ver notas metodológicas en la ficha</span>` : ''}</p>`;
  if (onImage) el.querySelector('[data-img]')!.addEventListener('click', onImage);
  el.querySelector<HTMLButtonElement>('[data-cite]')!.addEventListener('click', async (ev) => {
    const b = ev.currentTarget as HTMLButtonElement;
    await navigator.clipboard.writeText(meta.citation);
    b.textContent = 'Cita copiada ✓'; setTimeout(() => (b.textContent = 'Copiar cita'), 1500);
  });
}
