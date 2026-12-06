"""Mineduc, Datos Abiertos: «Resumen de matrícula por establecimiento educacional» (un archivo .rar por año con un CSV
por establecimiento, RBD). Se agrega por comuna del establecimiento. Los .rar se extraen con `bsdtar` (viene con macOS y
libarchive; en Linux: paquete libarchive-tools). Se cubren los años 2010 en adelante (antes no existe la columna de
dependencia agregada y los códigos de comuna son anteriores a 2010)."""
import csv
import glob
import io
import os
import re
import shutil
import subprocess
import tempfile

from .. import common as c
from .. import lib_comunas as L

NAME = "mineduc"
PAGE = "https://datosabiertos.mineduc.cl/resumen-de-matricula-por-establecimiento-educacional/"
AUTHOR = "Ministerio de Educación de Chile, Centro de Estudios (Datos Abiertos)"
LICENSE = ("Datos Abiertos del Mineduc (https://datosabiertos.mineduc.cl/); publicados bajo la licencia "
           "Creative Commons Atribución (CC BY) según el portal, verificar en la página del conjunto de datos")
FIRST_YEAR = 2010
NOTE = ("Matrícula oficial de cada año (declaración de abril de cada año; el Mineduc la consolida y publica meses después) "
        "agregada por la comuna donde está el establecimiento, no la comuna de residencia del estudiante: una comuna con "
        "muchos colegios que atraen alumnos de otras comunas muestra matrícula mayor que su población en edad escolar. "
        "Incluye educación parvularia, básica, media y de adultos; excluye educación superior. "
        "Antes de 2018 las comunas de Ñuble se reasignan a la región de la tabla CUT 2018. ")
# COD_DEPE2: 1 municipal, 2 particular subvencionado, 3 particular pagado, 4 corporación de administración delegada, 5 SLEP
PUBLIC = {"1", "5"}


def _urls():
    page = c.http_get(PAGE, headers={"User-Agent": "Mozilla/5.0 (compatible; datos-economicos-chile/0.1)"})
    urls = sorted(set(re.findall(r'https://datosabiertos\.mineduc\.cl/wp-content/uploads/[^"\'<> ]+\.rar', page)))
    out = {}
    for u in urls:
        m = re.search(r"((?:19|20)\d\d)(?:-\d)?\.rar$", u)
        if m:
            out[int(m.group(1))] = u
    return out


def _read_csv(rar_bytes):
    if not shutil.which("bsdtar"):
        raise RuntimeError("falta `bsdtar` para extraer .rar (macOS ya lo trae; Linux: libarchive-tools)")
    tmp = tempfile.mkdtemp(prefix="mineduc_")
    try:
        p = os.path.join(tmp, "a.rar")
        with open(p, "wb") as f:
            f.write(rar_bytes)
        out = os.path.join(tmp, "x")
        os.mkdir(out)
        subprocess.run(["bsdtar", "-xf", p, "-C", out], check=True, capture_output=True)
        files = sorted(glob.glob(os.path.join(out, "*.csv")), key=os.path.getsize, reverse=True)
        if not files:
            raise RuntimeError("el .rar no trae CSV")
        raw = open(files[0], "rb").read()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    sep = ";" if text.split("\n", 1)[0].count(";") > 3 else ","
    return [{k.strip().lower(): (v or "").strip() for k, v in r.items()}
            for r in csv.DictReader(io.StringIO(text), delimiter=sep)]


# códigos de comuna de Ñuble antes de 2018 (provincia 084 de Biobío) que los nombres truncados de 2011-2012 no resuelven
OLD_NUBLE = {"08401": "16101", "08406": "16103", "08413": "16107"}  # Chillán, Chillán Viejo, Quillón


def _fix(name):
    for _ in range(3):  # algunos años traen doble mojibake
        n2 = L.fix_mojibake(name)
        if n2 == name:
            break
        name = n2
    return name


def _cut(row):
    name = _fix(row.get("nom_com_rbd", ""))
    cut = L.cut_from_name(name)
    if cut:
        return cut
    try:
        code = "%05d" % int(row["cod_com_rbd"])
    except (KeyError, ValueError):
        return None
    if code in OLD_NUBLE:
        return OLD_NUBLE[code]
    if code in L.COMUNAS:
        return code
    # nombres truncados a 5 letras (2011-2012) o códigos anteriores a Ñuble (08xxx): prefijo único dentro de la región
    regs = {code[:2]} | ({"16"} if code[:2] == "08" else set())
    pre = L.norm(name)
    cand = [k for k, (nm, rg) in L.COMUNAS.items() if rg in regs and L.norm(nm).startswith(pre)] if len(pre) >= 4 else []
    return cand[0] if len(cand) == 1 else None


def run():
    urls = {y: u for y, u in _urls().items() if y >= FIRST_YEAR}
    if not urls:
        raise RuntimeError("no se encontraron archivos .rar en la página del Mineduc")
    tot, pub, nest = {}, {}, {}
    unmatched = {}
    for year, url in sorted(urls.items()):
        try:
            rows = _read_csv(L.download(url, timeout=300))
        except Exception as e:
            c.record_error(NAME, f"{year}: {e}")
            continue
        n_ok = 0
        for r in rows:
            try:
                m = int(float(r.get("mat_total") or 0))
            except ValueError:
                continue
            cut = _cut(r)
            if not cut:
                if m:
                    unmatched.setdefault(year, set()).add(r.get("nom_com_rbd"))
                continue
            k = (cut, str(year))
            tot[k] = tot.get(k, 0) + m
            if r.get("cod_depe2") in PUBLIC:
                pub[k] = pub.get(k, 0) + m
            if m > 0:
                nest[k] = nest.get(k, 0) + 1
            n_ok += 1
        c.log(f"mineduc {year}: {n_ok} establecimientos leídos")
    if unmatched:
        c.record_error(NAME, f"comunas sin CUT (matrícula omitida): { {y: sorted(v) for y, v in unmatched.items()} }")

    cite = c.citation(AUTHOR, f"Resumen de matrícula por establecimiento educacional, años {FIRST_YEAR}-{max(urls)}", "Datos Abiertos Mineduc, " + PAGE)
    defs = [
        ("mineduc-matricula-total-comuna", "Matrícula escolar total por comuna",
         "Matrícula total (párvulos, básica, media y adultos) de los establecimientos ubicados en la comuna, por año.",
         "estudiantes", tot, ""),
        ("mineduc-matricula-publica-comuna", "Matrícula en establecimientos municipales y SLEP, por comuna",
         "Matrícula de los establecimientos de administración municipal o de Servicios Locales de Educación Pública (SLEP) ubicados en la comuna, por año.",
         "estudiantes", pub, "La traspaso de colegios municipales a los SLEP no cambia esta serie porque se suman ambas dependencias. "),
        ("mineduc-establecimientos-comuna", "Establecimientos educacionales con matrícula, por comuna",
         "Número de establecimientos (RBD) con matrícula mayor que cero en la comuna, por año.",
         "establecimientos", nest, ""),
        ("mineduc-pct-matricula-publica-comuna", "Matrícula municipal y SLEP, % de la matrícula total de la comuna",
         "Porcentaje de la matrícula de los establecimientos de la comuna que corresponde a dependencia municipal o SLEP.",
         "% de la matrícula", {k: round(pub.get(k, 0) / v * 100, 2) for k, v in tot.items() if v}, "Derivada: matrícula municipal+SLEP / matrícula total. "),
    ]
    for id_, title, desc, unit, vals, extra in defs:
        try:
            rows = [L.comuna_row(k[0], k[1], v) for k, v in vals.items()]
            extra = extra.replace("La traspaso", "El traspaso")
            meta = c.make_meta(id_, title, desc, "educacion", "comuna", "A", unit, AUTHOR, "Mineduc", PAGE,
                               "https://datosabiertos.mineduc.cl/wp-content/uploads/…(Resumen matrícula EE, .rar por año)",
                               LICENSE, cite, {"comuna_code_system": "CUT-5", "notes": NOTE + extra})
            L.save_comunal_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"{id_}: {e}")
