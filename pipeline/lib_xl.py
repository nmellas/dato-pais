"""Lectura de planillas XLSX/XLS/XLSB/CSV descargadas, devolviendo listas de filas (listas de celdas)."""
import csv
import datetime
import io
import re

MONTHS = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8,
          "sep": 9, "set": 9, "oct": 10, "nov": 11, "dic": 12}
MONTH_NAMES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
               "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def _is_xlsx(b):
    return b[:2] == b"PK"


def _is_xls(b):
    return b[:4] == b"\xd0\xcf\x11\xe0"


def sheet_names(data):
    if _is_xlsx(data):
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        return list(wb.sheetnames)
    if _is_xls(data):
        import xlrd
        return xlrd.open_workbook(file_contents=data).sheet_names()
    import pyxlsb
    with pyxlsb.open_workbook(io.BytesIO(data)) as wb:
        return list(wb.sheets)


def read_sheet(data, sheet=None):
    """Filas de una hoja (por nombre o índice; por defecto la primera). Fechas de Excel -> datetime."""
    if _is_xlsx(data):
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        ws = wb[sheet] if isinstance(sheet, str) else wb[wb.sheetnames[sheet or 0]]
        try:
            ws.reset_dimensions()  # algunas planillas del INE declaran dimensión A1
        except Exception:
            pass
        return [list(r) for r in ws.iter_rows(values_only=True)]
    if _is_xls(data):
        import xlrd
        wb = xlrd.open_workbook(file_contents=data)
        ws = wb.sheet_by_name(sheet) if isinstance(sheet, str) else wb.sheet_by_index(sheet or 0)
        out = []
        for r in range(ws.nrows):
            row = []
            for ci in range(ws.ncols):
                cell = ws.cell(r, ci)
                v = cell.value
                if cell.ctype == xlrd.XL_CELL_DATE:
                    v = datetime.datetime(*xlrd.xldate_as_tuple(v, wb.datemode))
                elif cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                    v = None
                row.append(v)
            out.append(row)
        return out
    import pyxlsb
    with pyxlsb.open_workbook(io.BytesIO(data)) as wb:
        name = sheet if isinstance(sheet, str) else wb.sheets[sheet or 0]
        with wb.get_sheet(name) as ws:
            return [[c.v for c in row] for row in ws.rows()]


def read_csv(data, delimiter=";", encodings=("utf-8-sig", "cp1252")):
    for enc in encodings:
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    return [r for r in csv.reader(io.StringIO(text), delimiter=delimiter)]


def num(v):
    """Número desde celda o texto con coma decimal. None si no es numérico."""
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace("\xa0", "").replace(" ", "")
    if s in ("", "-", "..", "...", "n.d.", "nd", "s/i", "///"):
        return None
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", s):
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def ym(year, month):
    return f"{int(year):04d}-{int(month):02d}"


def parse_month_label(v):
    """'ene-09', 'Enero 2020', datetime, '2020-01' -> 'YYYY-MM' (None si no se puede)."""
    if isinstance(v, (datetime.datetime, datetime.date)):
        return ym(v.year, v.month)
    if v is None:
        return None
    s = str(v).strip().lower()
    m = re.fullmatch(r"(\d{4})[-/](\d{1,2})", s)
    if m:
        return ym(m.group(1), m.group(2))
    m = re.fullmatch(r"([a-záéíóú]+)[\s.\-/]+(?:de\s+)?(\d{2,4})", s)
    if m:
        mon = MONTHS.get(m.group(1)[:3])
        if m.group(1) in MONTH_NAMES:
            mon = MONTH_NAMES[m.group(1)]
        if mon:
            y = int(m.group(2))
            y = y + (2000 if y < 70 else 1900) if y < 100 else y
            return ym(y, mon)
    return None
