"""INE (Instituto Nacional de Estadísticas): planillas oficiales descargadas desde ine.gob.cl.

Las URL se descubren consultando el widget de descargas de cada página (lib_ine), porque algunas
planillas cambian de nombre cada período (p. ej. 'series-empalmadas-y-mensuales-a-octubre-2026.xls').
Si el descubrimiento falla, ENE usa la URL estable conocida."""
import re
import unicodedata

from .. import common as c
from .. import lib_ine as ine
from .. import lib_xl as xl

NAME = "ine"
INE_NAME = "Instituto Nacional de Estadísticas"
LICENSE = "Datos abiertos del INE (https://www.ine.gob.cl/terminos-de-uso-y-licencia-de-datos-abiertos), citar la fuente"

P_ENE = "mercado-laboral/ocupacion-y-desocupacion"
P_IPC = "precios-e-inflacion/indice-de-precios-al-consumidor"
P_IPI = "industria-energia-y-construccion/indice-de-produccion-industrial"
P_REM = "mercado-laboral/remuneraciones-y-costos-laborales"
P_ESI = "mercado-laboral/encuesta-suplementaria-de-ingresos"

ENE_FALLBACK = ("https://www.ine.gob.cl/docs/default-source/ocupacion-y-desocupacion/cuadros-estadisticos/"
                "series-vigentes/indicadores_principales_reg_sex.xlsx")

# Pestañas de la ENE: código ISO 3166-2:CL -> CUT
ENE_REGIONS = {"AP": "15", "TA": "01", "AN": "02", "AT": "03", "CO": "04", "VA": "05", "RM": "13",
               "LI": "06", "ML": "07", "NB": "16", "BI": "08", "AR": "09", "LR": "14", "LL": "10",
               "AI": "11", "MA": "12"}

ENE_NOTES = ("Trimestres móviles mensuales: la fecha 'AAAA-MM' es el mes en que termina el trimestre móvil "
             "(p. ej. '2025-10' = agosto-octubre 2025). Es una media de tres meses consecutivos, por lo que las "
             "observaciones sucesivas se solapan. Estimaciones muestrales con error: las regionales pueden ser poco "
             "fiables (el INE las califica con notas a/b en la planilla; aquí no se descartan). Las cifras entre "
             "febrero-abril 2024 y enero-marzo 2025 fueron actualizadas en julio de 2025 (revisión anual). "
             "Serie con proyecciones de población base Censo 2017; el INE recalibra los factores de expansión con "
             "cada actualización, por lo que cifras anteriores pueden ser revisadas.")

REGION_KEYS = [("arica", "15"), ("tarapac", "01"), ("antofag", "02"), ("atacama", "03"), ("coquimbo", "04"),
               ("valpara", "05"), ("metropolitana", "13"), ("libertador", "06"), ("higgins", "06"),
               ("maule", "07"), ("uble", "16"), ("biob", "08"), ("araucan", "09"), ("ríos", "14"),
               ("rios", "14"), ("lagos", "10"), ("ays", "11"), ("magallanes", "12")]


def region_code(name):
    n = str(name or "").lower()
    for k, code in REGION_KEYS:
        if k in n:
            return code
    return None


def _meta(id_, title, desc, topic, geo, freq, unit, source_url, api_url, cite_title, cite_detail,
          notes, extra=None):
    ex = {"notes": notes}
    if geo == "region":
        ex["region_code_system"] = "CUT-2"
    if extra:
        ex.update(extra)
    return c.make_meta(id_, title, desc, topic, geo, freq, unit, INE_NAME, "INE", source_url, api_url,
                       LICENSE, c.citation(INE_NAME, cite_title, cite_detail), ex)


def _discover(page, root, folder_re, title_re=None, file_re=None):
    """Devuelve (url, titulo) del primer archivo encontrado."""
    found = ine.find_files(page, root, folder_re, file_re)
    if title_re:
        found = [f for f in found if re.search(title_re, f[1].get("Titulo") or "", re.I)]
    if not found:
        raise RuntimeError(f"no se encontró archivo ({page}: {folder_re} {title_re or file_re})")
    return ine.clean_url(found[0][1]["Url"]), found[0][1].get("Titulo")


def _page_url(page):
    return ine.page_url(page)


# ---------------------------------------------------------------- ENE
def _ene_end_month(year, label):
    """'Ago - Oct' (año = año del mes central) -> 'AAAA-MM' del mes final."""
    parts = [p.strip().lower()[:3] for p in str(label).split("-")]
    if len(parts) != 2 or parts[1] not in xl.MONTHS or parts[0] not in xl.MONTHS:
        return None
    m0, m1 = xl.MONTHS[parts[0]], xl.MONTHS[parts[1]]
    y = int(year)
    if m1 == 1:  # nov-ene: el año de la planilla es el del mes central (diciembre)
        y += 1
    return xl.ym(y, m1)


def _ene_parse(rows):
    """Detecta columnas por encabezado y entrega {indicador: [(fecha, valor)]}."""
    hdr = next(i for i, r in enumerate(rows) if r and str(r[0]).strip() == "Año")
    head = rows[hdr]
    want = {"fuerza": r"^Fuerza de trabajo \(Total\)", "ocupados": r"^Población ocupada \(Total\)",
            "desocupacion": r"^Tasa de desocupaci", "ocupacion": r"^Tasa de ocupaci",
            "participacion": r"^Tasa de participaci"}
    cols = {}
    for k, rx in want.items():
        for j, h in enumerate(head):
            if h and re.search(rx, re.sub(r"\s+", " ", str(h)).strip()):
                cols[k] = j + 1  # la columna siguiente trae el valor (la anterior es la 'nota')
                break
    if len(cols) != len(want):
        raise RuntimeError(f"encabezados ENE no reconocidos: {sorted(cols)}")
    out = {k: [] for k in cols}
    for r in rows[hdr + 2:]:
        if not r or not isinstance(r[0], (int, float)):
            continue
        d = _ene_end_month(r[0], r[1])
        if not d:
            continue
        for k, j in cols.items():
            v = xl.num(r[j]) if j < len(r) else None
            if v is not None:
                out[k].append((d, v))
    return out


ENE_DEFS = {
    "desocupacion": ("desocupacion", "Tasa de desocupación", "% de la fuerza de trabajo",
                     "Tasa de desocupación de la ENE: desocupados como porcentaje de la fuerza de trabajo."),
    "ocupados": ("ocupados", "Personas ocupadas", "miles de personas",
                 "Población ocupada según la ENE, en miles de personas."),
    "fuerza": ("fuerza-trabajo", "Fuerza de trabajo", "miles de personas",
               "Fuerza de trabajo (ocupados más desocupados) según la ENE, en miles de personas."),
    "participacion": ("participacion", "Tasa de participación laboral", "% de la población en edad de trabajar",
                      "Fuerza de trabajo como porcentaje de la población en edad de trabajar (15 años y más)."),
}


def run_ene():
    try:
        url, _ = _discover(P_ENE, "CUADROS", r"Series trimestrales \(vigentes\)", file_re="indicadores_principales_reg_sex")
    except Exception as e:
        c.log(f"AVISO [ine] descubrimiento ENE falló ({e}); uso URL estable")
        url = ENE_FALLBACK
    data = ine.download(url)
    names = xl.sheet_names(data)
    nat = _ene_parse(xl.read_sheet(data, "AS"))
    reg = {}
    for iso, cut in ENE_REGIONS.items():
        sh = f"AS_{iso}"
        if sh not in names:
            c.record_error(NAME, f"ENE: falta hoja {sh}")
            continue
        reg[cut] = _ene_parse(xl.read_sheet(data, sh))
    src = _page_url(P_ENE)
    for key, (slug, title, unit, desc) in ENE_DEFS.items():
        try:
            meta = _meta(f"ene-{slug}-nacional", f"{title} (ENE, nacional)",
                         f"{desc} Total país, ambos sexos, trimestres móviles mensuales.",
                         "empleo", "pais", "M", unit, src, url,
                         f"Encuesta Nacional de Empleo (ENE), {title.lower()}, total nacional, ambos sexos",
                         "Series de trimestres móviles, indicadores principales de empleo, ine.gob.cl", ENE_NOTES)
            c.save_dataset(meta, [{"date": d, "value": v} for d, v in nat[key]])
            rows = [{"date": d, "value": v, "region_code": cut, "region": c.REGIONS[cut]}
                    for cut, ser in reg.items() for d, v in ser[key]]
            meta = _meta(f"ene-{slug}-regional", f"{title} (ENE, por región)",
                         f"{desc} Por región, ambos sexos, trimestres móviles mensuales.",
                         "empleo", "region", "M", unit, src, url,
                         f"Encuesta Nacional de Empleo (ENE), {title.lower()}, por región, ambos sexos",
                         "Series de trimestres móviles, indicadores principales de empleo por sexo y región, ine.gob.cl",
                         ENE_NOTES)
            c.save_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"ENE {key}: {e}")
    _ene_sexo(data, names, url, src)


SEX_DEFS = {
    "desocupacion": ("desocupacion", "Tasa de desocupación", "% de la fuerza de trabajo"),
    "participacion": ("participacion", "Tasa de participación laboral", "% de la población en edad de trabajar"),
    "ocupacion": ("ocupacion", "Tasa de ocupación", "% de la población en edad de trabajar"),
}


def _ene_sexo(data, names, url, src):
    """Indicadores por sexo (hojas H y M, nacional y regionales) y brecha de participación hombres − mujeres."""
    sheets = {}
    for sx in ("H", "M"):
        try:
            sheets[(sx, None)] = _ene_parse(xl.read_sheet(data, sx))
            for iso, cut in ENE_REGIONS.items():
                if f"{sx}_{iso}" in names:
                    sheets[(sx, cut)] = _ene_parse(xl.read_sheet(data, f"{sx}_{iso}"))
        except Exception as e:
            c.record_error(NAME, f"ENE sexo {sx}: {e}")
    lab = {"H": ("hombres", "hombres"), "M": ("mujeres", "mujeres")}
    for key, (slug, title, unit) in SEX_DEFS.items():
        for sx, (word, sl) in lab.items():
            try:
                nat = sheets.get((sx, None), {}).get(key, [])
                meta = _meta(f"ene-{slug}-{sl}-nacional", f"{title}, {word} (ENE, nacional)",
                             f"{title} de {word} según la ENE, total país, trimestres móviles mensuales.",
                             "empleo", "pais", "M", unit, src, url,
                             f"Encuesta Nacional de Empleo (ENE), {title.lower()}, total nacional, {word}",
                             "Series de trimestres móviles, indicadores principales de empleo por sexo y región, ine.gob.cl", ENE_NOTES)
                c.save_dataset(meta, [{"date": d, "value": v} for d, v in nat])
                rows = [{"date": d, "value": v, "region_code": cut, "region": c.REGIONS[cut]}
                        for (s2, cut), ser in sheets.items() if s2 == sx and cut for d, v in ser.get(key, [])]
                meta = _meta(f"ene-{slug}-{sl}-regional", f"{title}, {word} (ENE, por región)",
                             f"{title} de {word} según la ENE, por región, trimestres móviles mensuales.",
                             "empleo", "region", "M", unit, src, url,
                             f"Encuesta Nacional de Empleo (ENE), {title.lower()}, por región, {word}",
                             "Series de trimestres móviles, indicadores principales de empleo por sexo y región, ine.gob.cl", ENE_NOTES)
                c.save_dataset(meta, rows)
            except Exception as e:
                c.record_error(NAME, f"ENE {key} {sx}: {e}")
    # Brecha de participación (puntos porcentuales)
    try:
        def gap(cut):
            h = dict(sheets.get(("H", cut), {}).get("participacion", []))
            m = dict(sheets.get(("M", cut), {}).get("participacion", []))
            return [(d, round(h[d] - m[d], 2)) for d in sorted(h) if d in m]
        note = ENE_NOTES + " Derivada: tasa de participación de hombres menos la de mujeres (puntos porcentuales)."
        meta = _meta("ene-brecha-participacion-nacional", "Brecha de género en participación laboral (ENE, nacional)",
                     "Diferencia entre la tasa de participación laboral de hombres y la de mujeres, total país.",
                     "empleo", "pais", "M", "puntos porcentuales", src, url,
                     "Encuesta Nacional de Empleo (ENE), tasas de participación por sexo, total nacional",
                     "Series de trimestres móviles, indicadores principales de empleo por sexo y región, ine.gob.cl", note)
        c.save_dataset(meta, [{"date": d, "value": v} for d, v in gap(None)])
        meta = _meta("ene-brecha-participacion-regional", "Brecha de género en participación laboral (ENE, por región)",
                     "Diferencia entre la tasa de participación laboral de hombres y la de mujeres, por región.",
                     "empleo", "region", "M", "puntos porcentuales", src, url,
                     "Encuesta Nacional de Empleo (ENE), tasas de participación por sexo, por región",
                     "Series de trimestres móviles, indicadores principales de empleo por sexo y región, ine.gob.cl", note)
        c.save_dataset(meta, [{"date": d, "value": v, "region_code": cut, "region": c.REGIONS[cut]}
                              for cut in ENE_REGIONS.values() for d, v in gap(cut)])
    except Exception as e:
        c.record_error(NAME, f"ENE brecha: {e}")


# ---------------------------------------------------------------- Informalidad (ENE)
P_INF = "mercado-laboral/informalidad-laboral"
INF_FALLBACK = ("https://www.ine.gob.cl/docs/default-source/informalidad-y-condiciones-laborales/cuadros-estadisticos/"
                "proyecciones_censo_2017/informalidad_tasas.xlsx")
INF_NOTES = (ENE_NOTES + " Ocupación informal según la definición del INE (17.ª CIET de la OIT): asalariados sin "
             "cotización de salud y pensión por su trabajo, y trabajadores independientes o familiares de unidades "
             "económicas sin registro en el SII o sin contabilidad. Tasa = ocupados informales / ocupados totales.")


def _inf_parse(rows):
    hdr = next(i for i, r in enumerate(rows) if r and str(r[0]).strip() == "Año")
    head = [re.sub(r"\s+", " ", str(h or "")).strip() for h in rows[hdr]]
    want = {"total": r"^Ambos sexos Tasa de ocupaci", "hombres": r"^Hombres Tasa de ocupaci",
            "mujeres": r"^Mujeres Tasa de ocupaci", "ocupados": r"^Ambos sexos \(informales\)"}
    cols = {}
    for k, rx in want.items():
        j = next((j for j, h in enumerate(head) if re.search(rx, h)), None)
        if j is None:
            raise RuntimeError(f"encabezado de informalidad no reconocido: {k}")
        cols[k] = j + 1
    out = {k: [] for k in cols}
    for r in rows[hdr + 2:]:
        if not r or not isinstance(r[0], (int, float)):
            continue
        d = _ene_end_month(r[0], r[1])
        if not d:
            continue
        for k, j in cols.items():
            v = xl.num(r[j]) if j < len(r) else None
            if v is not None:
                out[k].append((d, round(v, 3)))
    return out


def run_informalidad():
    try:
        url, _ = _discover(P_INF, "CUADROS", r"Series trimestrales \(vigentes\)", file_re="informalidad_tasas")
    except Exception as e:
        c.log(f"AVISO [ine] descubrimiento informalidad falló ({e}); uso URL estable")
        url = INF_FALLBACK
    data = ine.download(url)
    names = xl.sheet_names(data)
    nat = _inf_parse(xl.read_sheet(data, "AS"))
    reg = {}
    for iso, cut in ENE_REGIONS.items():
        if iso in names:
            reg[cut] = _inf_parse(xl.read_sheet(data, iso))
        else:
            c.record_error(NAME, f"informalidad: falta hoja {iso}")
    src = _page_url(P_INF)
    defs = {"total": ("informalidad", "Tasa de ocupación informal", "ambos sexos", "% de los ocupados"),
            "hombres": ("informalidad-hombres", "Tasa de ocupación informal, hombres", "hombres", "% de los ocupados"),
            "mujeres": ("informalidad-mujeres", "Tasa de ocupación informal, mujeres", "mujeres", "% de las ocupadas"),
            "ocupados": ("ocupados-informales", "Personas ocupadas informales", "ambos sexos", "miles de personas")}
    for key, (slug, title, who, unit) in defs.items():
        try:
            desc = f"{title} según la ENE ({who}): ocupados informales como porcentaje del total de ocupados." if key != "ocupados" \
                else "Personas ocupadas en empleos informales según la ENE, en miles."
            meta = _meta(f"ene-{slug}-nacional", f"{title} (ENE, nacional)", desc + " Total país, trimestres móviles.",
                         "empleo", "pais", "M", unit, src, url,
                         f"Encuesta Nacional de Empleo (ENE), {title.lower()}, total nacional",
                         "Serie de informalidad laboral y tasa de ocupación informal, ine.gob.cl", INF_NOTES)
            c.save_dataset(meta, [{"date": d, "value": v} for d, v in nat[key]])
            rows = [{"date": d, "value": v, "region_code": cut, "region": c.REGIONS[cut]}
                    for cut, ser in reg.items() for d, v in ser[key]]
            meta = _meta(f"ene-{slug}-regional", f"{title} (ENE, por región)", desc + " Por región, trimestres móviles.",
                         "empleo", "region", "M", unit, src, url,
                         f"Encuesta Nacional de Empleo (ENE), {title.lower()}, por región",
                         "Serie de informalidad laboral y tasa de ocupación informal por región, ine.gob.cl", INF_NOTES)
            c.save_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"informalidad {key}: {e}")



# ---------------------------------------------------------------- IPC
DIVISIONS = {1: ("alimentos-bebidas-no-alcoholicas", "Alimentos y bebidas no alcohólicas"),
             2: ("bebidas-alcoholicas-tabaco", "Bebidas alcohólicas y tabaco"),
             3: ("vestuario-calzado", "Vestuario y calzado"),
             4: ("vivienda-servicios-basicos", "Vivienda y servicios básicos"),
             5: ("equipamiento-mantencion-hogar", "Equipamiento y mantención del hogar"),
             6: ("salud", "Salud"),
             7: ("transporte", "Transporte"),
             8: ("informacion-comunicacion", "Información y comunicación"),
             9: ("recreacion-deportes-cultura", "Recreación, deportes y cultura"),
             10: ("educacion", "Educación"),
             11: ("restaurantes-alojamiento", "Restaurantes y alojamiento"),
             12: ("seguros-servicios-financieros", "Seguros y servicios financieros"),
             13: ("bienes-servicios-diversos", "Bienes y servicios diversos")}


def _norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", s).strip()


def _prev12(d):
    return xl.ym(int(d[:4]) - 1, d[5:])


def run_ipc():
    def pick(title_re, folder_re):
        return _discover(P_IPC, "CUADROS", folder_re, title_re)
    u_main, _ = pick(r"^IPC CSV$", r"2023=100 / Series de tiempo")
    u_emp, _ = pick(r"Empalmada IPC Diciembre 2009 a la fecha CSV", r"empalmadas diciembre 2009")
    u_div, _ = pick(r"DIVISIONES CCIF2018 CSV", r"2023=100 / Series de tiempo")

    # Serie general: empalmada (dic-2009 en adelante) y, desde 2024, el archivo oficial base 2023
    gen = {}  # fecha -> (índice, var_mensual, var_12m)
    for r in xl.read_csv(ine.download(u_emp))[1:]:
        if len(r) >= 5 and r[0].strip().isdigit():
            gen[xl.ym(r[0], r[1])] = (xl.num(r[2]), xl.num(r[3]), xl.num(r[4]))
    main = xl.read_csv(ine.download(u_main))
    hdr = main[0]
    ix = {h: i for i, h in enumerate(hdr)}
    div_rows = {}  # código -> {fecha: (índice, var_m, var_12)}
    div_names = {}
    rent = {}  # grupo 4.1 «Arriendo» (canasta CCIF 2018)
    for r in main[1:]:
        if len(r) < len(hdr) or not r[0].strip().isdigit():
            continue
        d = xl.ym(r[ix["Año"]], r[ix["Mes"]])
        vals = (xl.num(r[ix["Índice"]]), xl.num(r[ix["Variación Mensual (%)"]]), xl.num(r[ix["Variación 12 Meses (%)"]]))
        if r[ix["Glosa"]].strip().upper() == "IPC GENERAL":
            gen[d] = vals
        elif r[ix["División"]].strip() == "4" and r[ix["Grupo"]].strip() == "1" and not r[ix["Clase"]].strip():
            rent[d] = vals
        elif r[ix["División"]].strip() and not r[ix["Grupo"]].strip():
            code = int(r[ix["División"]])
            div_rows.setdefault(code, {})[d] = vals
            div_names[_norm(r[ix["Glosa"]])] = code
    src = _page_url(P_IPC)
    cite_d = "Índice de Precios al Consumidor (IPC), series de tiempo, ine.gob.cl"
    notes_g = ("Serie empalmada del INE (diciembre 2009 en adelante) con base anual 2023=100; desde enero 2024 se usa el "
               "archivo oficial de la base 2023=100 (canasta CCIF 2018, 13 divisiones), que reemplazó a la base 2018=100. "
               "El empalme es del INE; los valores pre-2024 son retropolaciones, no el índice publicado en su época.")
    for key, idx, unit, title in (("indice", 0, "índice (base 2023=100)", "IPC general: índice"),
                                  ("variacion-mensual", 1, "% variación mensual", "IPC general: variación mensual"),
                                  ("variacion-12m", 2, "% variación en 12 meses", "IPC general: variación en 12 meses")):
        try:
            rows = [{"date": d, "value": v[idx]} for d, v in gen.items() if v[idx] is not None]
            meta = _meta(f"ipc-general-{key}", title,
                         f"Índice de Precios al Consumidor, nivel general, Chile. {title.split(': ')[1].capitalize()}.",
                         "precios", "pais", "M", unit, src, u_main, "IPC general, base anual 2023=100 (serie empalmada)",
                         cite_d, notes_g)
            c.save_dataset(meta, rows)
        except Exception as e:
            c.record_error(NAME, f"IPC general {key}: {e}")

    # Arriendo (grupo 4.1 del IPC): índice y variación en 12 meses
    try:
        notes_a = ("Grupo «Arriendo» del IPC (división 4, Vivienda y servicios básicos; canasta CCIF 2018, base anual 2023=100). "
                   "Mide la variación del precio de los arriendos efectivamente pagados por los hogares de las capitales regionales "
                   "y sus zonas conurbadas; pondera cerca de 7,2% de la canasta. Disponible desde enero de 2024 (inicio de la base "
                   "2023=100). Donde el INE no publica la variación en 12 meses se calcula como índice(t)/índice(t-12)-1.")
        if not rent:
            raise RuntimeError("no se encontró el grupo Arriendo en el archivo del IPC")
        meta = _meta("ipc-arriendo-indice", "IPC arriendo: índice", "Índice de precios de los arriendos pagados por los hogares (grupo Arriendo del IPC), Chile.",
                     "vivienda", "pais", "M", "índice (base 2023=100)", src, u_main, "IPC, grupo Arriendo, índice (base anual 2023=100)", cite_d, notes_a)
        c.save_dataset(meta, [{"date": d, "value": v[0]} for d, v in sorted(rent.items()) if v[0] is not None])
        rows = []
        for d in sorted(rent):
            v = rent[d][2]
            if v is None and rent[d][0] is not None and rent.get(_prev12(d), (None,))[0]:
                v = round((rent[d][0] / rent[_prev12(d)][0] - 1) * 100, 1)
            if v is not None:
                rows.append({"date": d, "value": v})
        meta = _meta("ipc-arriendo-variacion-12m", "IPC arriendo: variación en 12 meses", "Variación en 12 meses del precio de los arriendos (grupo Arriendo del IPC), Chile.",
                     "vivienda", "pais", "M", "% variación en 12 meses", src, u_main, "IPC, grupo Arriendo, variación en 12 meses (base anual 2023=100)", cite_d, notes_a)
        c.save_dataset(meta, rows)
    except Exception as e:
        c.record_error(NAME, f"IPC arriendo: {e}")

    # Divisiones: base 2023 oficial (2024-) sobre la serie analítica retropolada CCIF 2018 (2019-)
    try:
        for r in xl.read_csv(ine.download(u_div))[1:]:
            if len(r) < 6 or not r[0].strip().isdigit():
                continue
            code = div_names.get(_norm(r[2]))
            if code is None:
                continue
            d = xl.ym(r[0], r[1])
            div_rows.setdefault(code, {}).setdefault(d, (xl.num(r[3]), xl.num(r[4]), xl.num(r[5])))
        notes_d = ("Divisiones de la canasta CCIF 2018 (13 divisiones, base anual 2023=100). Serie desde 2019 (retropolada por el "
                   "INE a la nueva clasificación; no es comparable con las 12 divisiones COICOP de la base 2018). Se usa la "
                   "variación en 12 meses publicada; donde el INE no la publica (p. ej. 2024, primer año de la base) se calcula "
                   "como índice(t)/índice(t-12)-1 con los índices publicados (redondeo a 1 decimal).")
        for code, (slug, nombre) in DIVISIONS.items():
            ser = div_rows.get(code)
            if not ser:
                c.record_error(NAME, f"IPC división {code} sin datos")
                continue
            rows = []
            for d in sorted(ser):
                v = ser[d][2]
                if v is None and ser[d][0] is not None and ser.get(_prev12(d), (None,))[0]:
                    v = round((ser[d][0] / ser[_prev12(d)][0] - 1) * 100, 1)
                if v is not None:
                    rows.append({"date": d, "value": v})
            meta = _meta(f"ipc-division-{code:02d}-{slug}", f"IPC división {code}: {nombre} (variación 12 meses)",
                         f"Variación en 12 meses del IPC de la división «{nombre}» (CCIF 2018), Chile.",
                         "precios", "pais", "M", "% variación en 12 meses", src, u_main,
                         f"IPC por división, {nombre}, variación en 12 meses (base anual 2023=100)", cite_d, notes_d)
            c.save_dataset(meta, rows)
    except Exception as e:
        c.record_error(NAME, f"IPC divisiones: {e}")


# ---------------------------------------------------------------- Índices de producción
def run_ipi():
    url, _ = _discover(P_IPI, "CUADROS", r"Base promedio 2018=100", r"Series empalmadas y mensuales")
    data = ine.download(url)
    src = _page_url(P_IPI)
    notes = ("Base promedio 2018=100 (CIIU4.CL 2012), cifras provisionales (P) los últimos meses y rectificadas (R) después; "
             "el INE las revisa en cada publicación. Series empalmadas por el INE con bases anteriores. ")
    rows3 = xl.read_sheet(data, "3")
    h = next(i for i, r in enumerate(rows3) if r and any(str(x).strip().startswith("Mes y a") for x in r if x))
    cols = {"ipmin": "Minera", "ipman": "Manufacturera", "ipega": "Electricidad", "ipi": "Producción Industrial"}
    defs = {"ipi": ("ipi-industrial", "Índice de Producción Industrial (IPI)", "total industria (minería, manufactura, electricidad, gas y agua)"),
            "ipmin": ("ipmin-minera", "Índice de Producción Minera (IPMin)", "producción minera"),
            "ipman": ("ipman-manufacturera", "Índice de Producción Manufacturera (IPMan)", "producción manufacturera"),
            "ipega": ("ipega-electricidad-gas-agua", "Índice de Producción de Electricidad, Gas y Agua (IPEGA)", "electricidad, gas y agua")}
    for k, (slug, title, what) in defs.items():
        try:
            j = next(j for j, x in enumerate(rows3[h]) if x and cols[k] in str(x))
            series = []
            for r in rows3[h + 1:]:
                d = xl.parse_month_label(r[1]) if len(r) > 1 else None
                v = xl.num(r[j]) if d else None
                if v is not None:
                    series.append({"date": d, "value": v})
            n = notes
            if k == "ipi":  # serie larga empalmada desde 2009 en el cuadro 1
                rows1 = xl.read_sheet(data, "1")
                h1 = next(i for i, r in enumerate(rows1) if r and r[1] and str(r[1]).startswith("Mes y a"))
                longs = []
                for r in rows1[h1 + 1:]:
                    d = xl.parse_month_label(r[1])
                    v = xl.num(r[2])
                    if d and v is not None:
                        longs.append({"date": d, "value": v})
                if len(longs) > len(series):
                    series = longs
                    n += "Serie empalmada desde enero 2009 (cuadro 1 de la planilla del INE). "
            meta = _meta(f"ine-{slug}", title,
                         f"{title}: índice mensual de volumen físico de {what}, base promedio 2018=100.",
                         "macro", "pais", "M", "índice (2018=100)", src, url,
                         f"{title}, base promedio 2018=100", "Índice de Producción Industrial, cuadros estadísticos, ine.gob.cl", n.strip())
            c.save_dataset(meta, series)
        except Exception as e:
            c.record_error(NAME, f"{k}: {e}")


# ---------------------------------------------------------------- Remuneraciones y costo laboral
def run_rem():
    src = _page_url(P_REM)
    base_notes = ("Índice de Remuneraciones (IR) e Índice de Costo Laboral (ICL), base anual 2023=100, series empalmadas por el INE "
                  "con las bases anteriores (IR-ICMO 2016=100 y 2009=100); el empalme altera niveles pasados respecto a lo publicado "
                  "en su época. Estado P = provisional (últimos meses). El ICL reemplazó al Índice de Costo de la Mano de Obra (ICMO). ")
    items = [("ir", r"IR Nominal Empalmado", "Índice de Remuneraciones (nominal)", "remuneraciones por hora de los trabajadores (IR)"),
             ("icl", r"ICL Nominal Empalmado", "Índice de Costo Laboral (nominal)", "costo laboral por hora (ICL)"),
             ("ir-real", r"IR Real Empalmado", "Índice de Remuneraciones real", "remuneraciones reales (deflactadas por IPC base 2023)")]
    for slug, title_re, title, what in items:
        try:
            url, _ = _discover(P_REM, "CUADROS", r"Series empalmadas$", title_re)
            rows = xl.read_sheet(ine.download(url), "General")
            hdr = [str(x).strip().lower() for x in rows[0]]
            ia, im, ii, iv = hdr.index("año"), hdr.index("mes"), hdr.index("índice"), hdr.index("var_12")
            idx, v12 = [], []
            for r in rows[1:]:
                if not isinstance(r[ia], (int, float)):
                    continue
                d = xl.ym(r[ia], r[im])
                if xl.num(r[ii]) is not None:
                    idx.append({"date": d, "value": xl.num(r[ii])})
                if xl.num(r[iv]) is not None:
                    v12.append({"date": d, "value": xl.num(r[iv])})
            for kind, ser, unit, tt in (("indice", idx, "índice (base 2023=100)", f"{title}: índice"),
                                        ("variacion-12m", v12, "% variación en 12 meses", f"{title}: variación en 12 meses")):
                meta = _meta(f"{slug}-{kind}", tt, f"{tt}. Nivel general; {what}.", "empleo", "pais", "M", unit, src, url,
                             f"{title}, nivel general, serie empalmada base anual 2023=100",
                             "Índice de Remuneraciones y Costo Laboral, cuadros estadísticos, ine.gob.cl", base_notes.strip())
                c.save_dataset(meta, ser)
        except Exception as e:
            c.record_error(NAME, f"remuneraciones {slug}: {e}")


# ---------------------------------------------------------------- ESI
def run_esi():
    url, _ = _discover(P_ESI, "CUADROS", r"^2021", r"Ingreso medio mensual por regi")
    rows = xl.read_sheet(ine.download(url))
    out, nat = [], []
    for r in rows:
        if len(r) > 3 and isinstance(r[1], (int, float)) and r[2] and xl.num(r[3]) is not None:
            d = str(int(r[1]))
            if str(r[2]).strip().lower() == "nacional":
                nat.append({"date": d, "value": round(xl.num(r[3]), 1)})
                continue
            code = region_code(r[2])
            if code:
                out.append({"date": d, "value": round(xl.num(r[3]), 1), "region_code": code, "region": c.REGIONS[code]})
    notes = ("Ingreso medio nominal mensual de la ocupación principal de los ocupados, trimestre octubre-diciembre de cada año "
             "(ESI, valores en pesos corrientes, no deflactados). Esta planilla del INE llega solo hasta 2021: los resultados ESI "
             "2022-2025 se publican en PDF y microdatos (RData), no en cuadros Excel, por lo que no se incorporan (ver manual/PENDIENTES.md). "
             "Hay un cambio de marco muestral y de calibración desde 2017 (proyecciones Censo 2017). El ingreso mediano por región "
             "no está publicado en cuadros.")
    src = _page_url(P_ESI)
    meta = _meta("esi-ingreso-medio-regional", "Ingreso medio mensual de la ocupación principal por región (ESI, 2010-2021)",
                 "Ingreso medio nominal mensual de la ocupación principal, por región, Encuesta Suplementaria de Ingresos.",
                 "empleo", "region", "A", "pesos corrientes por mes", src, url,
                 "Encuesta Suplementaria de Ingresos (ESI), ingreso medio mensual por región 2010-2021",
                 "Cuadros estadísticos ESI, ine.gob.cl", notes)
    c.save_dataset(meta, out)
    meta = _meta("esi-ingreso-medio-nacional", "Ingreso medio mensual de la ocupación principal, nacional (ESI, 2010-2021)",
                 "Ingreso medio nominal mensual de la ocupación principal, total país, Encuesta Suplementaria de Ingresos.",
                 "empleo", "pais", "A", "pesos corrientes por mes", src, url,
                 "Encuesta Suplementaria de Ingresos (ESI), ingreso medio mensual nacional 2010-2021",
                 "Cuadros estadísticos ESI, ine.gob.cl", notes)
    c.save_dataset(meta, nat)


def run():
    # run_esi (cuadros 2010-2021) quedó reemplazado por sources/esi.py, que calcula 2010-hoy desde los microdatos
    for fn in (run_ene, run_informalidad, run_ipc, run_ipi, run_rem):
        try:
            fn()
        except Exception as e:
            c.record_error(NAME, f"{fn.__name__}: {e}")
