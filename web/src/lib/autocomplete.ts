// Autocompletado propio para todo <input list="…">: la lista nativa del navegador exige tildes
// («dolar» no encuentra «Dólar»). Lee las opciones del <datalist> (aunque se llenen después),
// filtra sin tildes ni mayúsculas, y al elegir escribe el valor exacto y dispara 'change',
// que es lo que ya escuchan las páginas.
const norm = (s: string) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().trim();

let box: HTMLUListElement | null = null;
function getBox() {
  if (box) return box;
  box = document.createElement('ul');
  box.className = 'ac-box';
  box.setAttribute('role', 'listbox');
  box.hidden = true;
  document.body.append(box);
  return box;
}

function enhance(input: HTMLInputElement) {
  const dl = document.getElementById(input.getAttribute('list')!) as HTMLDataListElement | null;
  if (!dl) return;
  input.removeAttribute('list');
  input.setAttribute('role', 'combobox');
  input.setAttribute('aria-autocomplete', 'list');
  input.setAttribute('aria-expanded', 'false');
  let items: { v: string; sub: string }[] = [], sel = -1;

  const options = () => [...dl.options].map((o) => ({ v: o.value, sub: o.textContent && o.textContent !== o.value ? o.textContent : '', n: norm(o.value) }));
  const place = () => {
    const b = getBox(), r = input.getBoundingClientRect();
    b.style.left = `${r.left}px`; b.style.top = `${r.bottom + 4}px`; b.style.width = `${Math.max(r.width, 260)}px`;
  };
  const hide = () => { if (box && box.dataset.for === input.id) box.hidden = true; input.setAttribute('aria-expanded', 'false'); sel = -1; };
  const choose = (v: string) => { input.value = v; hide(); input.dispatchEvent(new Event('change', { bubbles: true })); };
  const paint = () => box!.querySelectorAll('li').forEach((li, i) => { li.classList.toggle('on', i === sel); if (i === sel) li.scrollIntoView({ block: 'nearest' }); });

  function show() {
    const q = norm(input.value), words = q.split(/\s+/).filter(Boolean);
    const all = options();
    const hits = !words.length ? all : all.filter((o) => words.every((w) => o.n.includes(w)))
      .map((o) => ({ o, s: o.n === q ? 0 : o.n.startsWith(q) ? 1 : o.n.split(/[^a-z0-9ñ]+/).some((x) => x.startsWith(words[0])) ? 2 : 3 }))
      .sort((a, b) => a.s - b.s).map((x) => x.o);
    items = hits.slice(0, 60);
    const b = getBox();
    b.dataset.for = input.id;
    if (!items.length || (items.length === 1 && items[0].v === input.value)) { hide(); return; }
    b.innerHTML = items.map((o, i) => `<li role="option" data-i="${i}">${o.v.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]!)}${o.sub ? `<small>${o.sub}</small>` : ''}</li>`).join('');
    sel = -1; place(); b.hidden = false; input.setAttribute('aria-expanded', 'true');
    b.onmousedown = (e) => { const li = (e.target as HTMLElement).closest('li'); if (li) { e.preventDefault(); choose(items[+li.dataset.i!].v); } };
  }

  input.addEventListener('input', show);
  // Si las opciones llegan después (se descargan al enfocar), actualiza la lista abierta
  new MutationObserver(() => { if (document.activeElement === input) show(); }).observe(dl, { childList: true });
  input.addEventListener('focus', () => setTimeout(show, 0)); // deja que la página llene la lista al enfocar
  input.addEventListener('blur', hide);
  input.addEventListener('keydown', (e) => {
    const open = box && !box.hidden && box.dataset.for === input.id;
    if (e.key === 'ArrowDown' && open) { sel = Math.min(sel + 1, items.length - 1); paint(); e.preventDefault(); }
    else if (e.key === 'ArrowUp' && open) { sel = Math.max(sel - 1, 0); paint(); e.preventDefault(); }
    else if (e.key === 'Enter' && open && items.length) { e.preventDefault(); choose(items[Math.max(sel, 0)].v); }
    else if (e.key === 'Escape') hide();
  });
  addEventListener('scroll', () => { if (box && !box.hidden && box.dataset.for === input.id) place(); }, { passive: true });
}

document.querySelectorAll<HTMLInputElement>('input[list]').forEach(enhance);
