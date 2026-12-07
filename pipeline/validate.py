#!/usr/bin/env python3
"""Validación automática de todas las series en web/public/data. No descarga nada.
Uso: python3 pipeline/validate.py   → imprime alertas y escribe docs/validacion.md
Severidad: ERROR (dato o formato roto), AVISO (revisar a mano), INFO (contexto)."""
import json, os, re, statistics, datetime, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "web", "public", "data")
TODAY = datetime.date.today()
DATE_RE = {"A": r"^\d{4}$", "Q": r"^\d{4}-Q[1-4]$", "M": r"^\d{4}-(0[1-9]|1[0-2])$", "D": r"^\d{4}-\d{2}-\d{2}$"}
REQ = ["id", "title", "topic", "geo_level", "frequency", "unit", "source", "source_url", "citation", "updated", "files"]
# Antigüedad máxima razonable del último dato según frecuencia (años)
STALE = {"D": 0.1, "M": 0.5, "Q": 0.75, "A": 3}


def year_of(d):
    return int(d[:4])


def main():
    cat = json.load(open(os.path.join(DATA, "catalog.json")))
    out = collections.defaultdict(list)  # id -> [(sev, msg)]
    ids = collections.Counter(d["id"] for d in cat["datasets"])
    for i, n in ids.items():
        if n > 1:
            out[i].append(("ERROR", f"id duplicado en el catálogo ({n} veces)"))
    titles = collections.Counter((d["title"].lower(), d["geo_level"]) for d in cat["datasets"])
    tsv = os.path.join(ROOT, "web", "src", "data", "en-titles.tsv")
    en = {l.split("\t")[0] for l in open(tsv, encoding="utf-8") if "\t" in l} if os.path.exists(tsv) else None
    tsv2 = os.path.join(ROOT, "web", "src", "data", "explicaciones.tsv")
    ex = {l.split("\t")[0] for l in open(tsv2, encoding="utf-8") if "\t" in l} if os.path.exists(tsv2) else None

    for meta in cat["datasets"]:
        i = meta["id"]
        a = out[i].append
        if en is not None and i not in en:
            a(("AVISO", "sin título en inglés: agregar una línea en web/src/data/en-titles.tsv (si no, /en/data lo muestra en español)"))
        if ex is not None and i not in ex:
            a(("AVISO", "sin explicación de una línea: agregarla en pipeline/manual/explicaciones_gen.py y correr ese script"))
        for k in REQ:
            if not meta.get(k):
                a(("ERROR", f"falta el campo de metadatos '{k}'"))
        if titles[(meta["title"].lower(), meta["geo_level"])] > 1:
            a(("AVISO", "título repetido por otra serie del mismo nivel (posible duplicado)"))
        for kind in ("json", "csv"):
            p = os.path.join(DATA, meta.get("files", {}).get(kind, "-"))
            if not os.path.exists(p):
                a(("ERROR", f"falta el archivo {kind}"))
        try:
            rows = json.load(open(os.path.join(DATA, meta["files"]["json"])))["data"]
        except Exception as e:
            a(("ERROR", f"JSON ilegible: {e}"))
            continue
        vals = [r for r in rows if r.get("value") is not None]
        if not vals:
            a(("ERROR", "sin observaciones con valor"))
            continue
        f = meta.get("frequency")
        bad = [r["date"] for r in rows if f in DATE_RE and not re.match(DATE_RE[f], str(r["date"]))]
        if bad:
            a(("ERROR", f"{len(bad)} fechas con formato inválido para frecuencia {f} (ej. {bad[0]})"))
        # duplicados por clave
        key = lambda r: (r["date"], r.get("region_code"), r.get("comuna_code"))
        dup = [k for k, n in collections.Counter(map(key, rows)).items() if n > 1]
        if dup:
            a(("ERROR", f"{len(dup)} observaciones duplicadas (ej. {dup[0]})"))
        # antigüedad
        last = max(r["date"] for r in vals)
        proj = meta.get("projection_from")
        hist_last = max((r["date"] for r in vals if not proj or r["date"] < proj), default=last)
        age = TODAY.year - year_of(hist_last)
        if not proj and year_of(last) > TODAY.year:
            a(("ERROR", f"fecha futura {last} sin projection_from"))
        if age > STALE.get(f, 3) + 1:
            a(("AVISO", f"serie detenida: último dato {hist_last} ({age} años)"))
        # rangos plausibles
        unit = (meta.get("unit") or "").lower()
        v = [r["value"] for r in vals]
        if any(not isinstance(x, (int, float)) for x in v):
            a(("ERROR", "valores no numéricos"))
            continue
        is_pct = "%" in unit or "porcentaje" in unit or "tasa" in meta["title"].lower()
        is_change = any(w in (unit + meta["title"].lower()) for w in ["variación", "crecimiento", "balance", "cambio", "var."])
        if is_pct and not is_change:
            if min(v) < 0:
                a(("AVISO", f"porcentaje negativo (mín {min(v):.3g})"))
            if max(v) > 100 and "pib" not in unit:
                a(("AVISO", f"porcentaje mayor que 100 (máx {max(v):.3g})"))
        if "índice" in meta["title"].lower() and "gini" not in i and min(v) <= 0:
            a(("AVISO", f"índice con valores ≤ 0 (mín {min(v):.3g})"))
        if all(x == v[0] for x in v) and len(v) > 3:
            a(("AVISO", "serie constante"))
        # saltos bruscos por unidad geográfica
        groups = collections.defaultdict(list)
        for r in vals:
            groups[r.get("comuna_code") or r.get("region_code") or "_"].append(r)
        jumps = 0
        example = None
        for g, rs in groups.items():
            rs.sort(key=lambda r: r["date"])
            ch = [rs[k]["value"] - rs[k - 1]["value"] for k in range(1, len(rs))]
            if len(ch) < 6:
                continue
            med = statistics.median(abs(c) for c in ch) or 1e-9
            for k, c in enumerate(ch, 1):
                if abs(c) > 12 * med and abs(c) > 0.25 * (abs(rs[k - 1]["value"]) + 1e-9):
                    jumps += 1
                    example = example or f"{g} {rs[k-1]['date']}→{rs[k]['date']}: {rs[k-1]['value']:.4g}→{rs[k]['value']:.4g}"
        if jumps:
            sev = "AVISO" if meta["geo_level"] != "comuna" or jumps > len(groups) * 0.05 else "INFO"
            a((sev, f"{jumps} saltos bruscos (ej. {example})"))
        # cobertura geográfica
        if meta["geo_level"] == "region":
            last_n = len({r["region_code"] for r in vals if r["date"] == hist_last})
            if last_n < 16:
                a(("AVISO", f"solo {last_n}/16 regiones en {hist_last}"))
            codes = {r.get("region_code") for r in rows}
            if any(not re.match(r"^(0[1-9]|1[0-6])$", str(c)) for c in codes):
                a(("ERROR", f"códigos de región inválidos: {sorted(map(str, codes))[:5]}"))
        if meta["geo_level"] == "comuna":
            last_n = len({r["comuna_code"] for r in vals if r["date"] == hist_last})
            if last_n < 320:
                a(("AVISO", f"solo {last_n} comunas en {hist_last}"))
        if meta.get("geo_level") == "pais" and len(vals) < 5:
            a(("AVISO", f"muy pocas observaciones ({len(vals)})"))
        if "cita" not in meta and not re.search(r"Consultado el \d{4}-\d{2}-\d{2}", meta.get("citation", "")):
            a(("INFO", "la cita no incluye fecha de consulta"))

    # salida
    sev_order = {"ERROR": 0, "AVISO": 1, "INFO": 2}
    flagged = {k: sorted(v, key=lambda x: sev_order[x[0]]) for k, v in out.items() if v}
    counts = collections.Counter(s for v in flagged.values() for s, _ in v)
    lines = [f"# Validación de series ({TODAY})", "",
             f"{len(cat['datasets'])} series revisadas · {len(flagged)} con alertas · "
             f"{counts['ERROR']} errores, {counts['AVISO']} avisos, {counts['INFO']} info", ""]
    for k in sorted(flagged, key=lambda k: (sev_order[flagged[k][0][0]], k)):
        lines.append(f"- **{k}**")
        lines += [f"  - {s}: {m}" for s, m in flagged[k]]
    txt = "\n".join(lines) + "\n"
    open(os.path.join(ROOT, "docs", "validacion.md"), "w").write(txt)
    print(txt)
    return 1 if counts["ERROR"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
