"""Extrae los resultados reales del notebook ejecutado a res.json."""
import csv
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

BASE = Path(sys.argv[1]); SCR = Path(__file__).parent
nb = json.loads((BASE / "02_Notebook" / "T3_Notebook_Resuelto.ipynb").read_text(encoding="utf-8"))
out = {}
for c in nb["cells"]:
    if c["cell_type"] != "code":
        continue
    tag = "".join(c["source"]).splitlines()[0]
    txt = "".join("".join(o.get("text", "")) for o in c.get("outputs", []) if o["output_type"] == "stream" and o.get("name") == "stdout")
    errs = [o for o in c.get("outputs", []) if o["output_type"] == "error"]
    if errs:
        raise SystemExit(f"Error en celda {tag}: {errs[0]['ename']} {errs[0]['evalue']}")
    m = re.match(r"# \[(\w+)\]", tag)
    if m:
        out[m.group(1)] = txt

def campo(t, k):
    return re.search(re.escape(k) + r"\s*:\s*(.+)", t).group(1).strip()

t = out["C01"]
mm = re.search(r"Master\s*:\s*(\S+) \| defaultParallelism = (\d+)", t)
res = {"versiones": {"so": campo(t, "Sistema operativo"), "conda": campo(t, "Entorno Conda"), "python": campo(t, "Python"),
                     "pyspark": campo(t, "PySpark"), "spark": campo(t, "Spark (JVM)"), "java": campo(t, "Java"),
                     "master": mm.group(1), "par": mm.group(2), "fecha": campo(t, "Fecha de ejecución")}}
res["sha"] = re.search(r"SHA-256 inicial:\s*(\w+)", out["C02"]).group(1)
res["total_filas"] = int(re.search(r"Filas de datos leídas\s*:\s*(\d+)", out["C11"]).group(1))
m = re.search(r"heredado = (\d+) \| corregido = (\d+)", out["C20"])
res["sel_heredado"], res["sel_corregido"] = int(m.group(1)), int(m.group(2))

ind = OrderedDict()
with open(BASE / "02_Notebook" / "salidas" / "indicadores_por_centro.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        ind[r["centro"]] = {"val": int(r["validos"]), "pun": int(r["puntuales"]), "pct": float(r["pct_puntualidad"]), "dem": float(r["minutos_demora"])}
res["indicadores"] = ind

muestra = []
for line in out["C37"].splitlines()[1:]:
    p = line.split()
    if len(p) < 6 or not p[0].startswith("E"):
        continue
    d = {"id": p[0], "centro": p[1], "temp": p[2], "meta": p[3], "real": p[4], "decision": p[5]}
    if d["decision"] == "VÁLIDO":
        d["puntual"], d["demora"] = p[6], p[7]
    for k in ("meta", "real"):
        d[k] = "—" if d[k] == "None" else (d[k][:-2] if d[k].endswith(".0") else d[k])
    muestra.append(d)
res["muestra"] = muestra

sens = []
for line in out["C38"].splitlines():
    m = re.match(r"(.+?)\s+válidos=\s*(\d+)\s+% puntual=\s*([\d.]+)", line)
    if m:
        sens.append({"escenario": m.group(1).strip(), "validos": int(m.group(2)), "pct": float(m.group(3))})
res["sensibilidad"] = sens

res["part_textfile"] = int(re.search(r"textFile:\s*(\d+)", out["E01"]).group(1))
part = []
for line in out["E01"].splitlines():
    m = re.match(r"\s*(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+-\d+)", line)
    if m:
        part.append({"n": int(m.group(1)), "med": float(m.group(2)), "min": float(m.group(3)), "max": float(m.group(4)), "tam": m.group(5).replace("-", "–")})
res["particiones"] = part
res["linaje"] = out["E02"]

ex = OrderedDict()
with open(BASE / "02_Notebook" / "salidas" / "registros_excluidos.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        ex.setdefault(r["motivo_principal"], []).append(r["id_envio"])
res["excluidos"] = ex
if res["versiones"]["so"].startswith("Windows-10-10.0.2"):
    res["versiones"]["so"] = "Windows 11 Home (compilación 26300; Python lo reporta como " + res["versiones"]["so"] + ")"
prev = SCR / "res.json"
if prev.exists():
    old = json.loads(prev.read_text(encoding="utf-8"))
    if "texto_particiones" in old:
        res["texto_particiones"] = old["texto_particiones"]
res.setdefault("texto_particiones", "PENDIENTE")
prev.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in res.items() if k not in ("excluidos", "linaje")}, ensure_ascii=False, indent=1))
print(res["linaje"])
