"""
Reporte HTML de una corrida del pipeline: Gantt de los pasos (se ve que las dos rutas corren a la vez),
panel de verificación, comparación Spark vs DW, incidencias del ETL y tiempos. Un solo archivo, sin recursos externos.
"""
import html
from datetime import datetime

COLOR_RUTA = {"común": "#2a78d6", "RUTA 1": "#eda100", "RUTA 2": "#6250d6"}
NOMBRE_RUTA = {"común": "Pasos comunes", "RUTA 1": "Ruta 1 · ETL y DW", "RUTA 2": "Ruta 2 · Spark"}


def _e(texto):
    return html.escape(str(texto))


def _gantt(pasos, t0):
    """pasos: dicts con paso, nombre, ruta, inicio, fin (epoch), estado y espera [ini, fin] o None."""
    if not pasos:
        return ""
    total = max(p["fin"] for p in pasos) - t0
    total = max(total, 1)
    izq, ancho, alto_fila, arriba = 270, 980, 34, 30
    escala = (ancho - izq - 24) / total
    paso_tick = next(s for s in (10, 15, 30, 60, 120, 300) if total / s <= 10)
    filas = sorted(pasos, key=lambda p: (p["inicio"], p["paso"]))
    alto = arriba + len(filas) * alto_fila + 34
    o = [f'<svg viewBox="0 0 {ancho} {alto}" role="img" aria-label="Diagrama de Gantt de la corrida" '
         f'class="gantt"><defs><pattern id="rayas" width="6" height="6" patternUnits="userSpaceOnUse" '
         f'patternTransform="rotate(45)"><rect width="6" height="6" fill="var(--espera-fondo)"/>'
         f'<line x1="0" y1="0" x2="0" y2="6" stroke="{COLOR_RUTA["RUTA 2"]}" stroke-width="2"/></pattern></defs>']
    t = 0
    while t <= total + 0.01:
        x = izq + t * escala
        o.append(f'<line x1="{x:.1f}" y1="{arriba - 8}" x2="{x:.1f}" y2="{alto - 30}" class="rejilla"/>'
                 f'<text x="{x:.1f}" y="{alto - 12}" class="eje" text-anchor="middle">{t:.0f} s</text>')
        t += paso_tick
    for i, p in enumerate(filas):
        y = arriba + i * alto_fila
        x0 = izq + (p["inicio"] - t0) * escala
        w = max((p["fin"] - p["inicio"]) * escala, 3)
        color = COLOR_RUTA.get(p["ruta"], "#888")
        dur = p["fin"] - p["inicio"]
        o.append(f'<text x="{izq - 10}" y="{y + 21}" class="etiqueta" text-anchor="end">'
                 f'{p["paso"]} · {_e(p["nombre"])}</text>')
        o.append(f'<g><title>Paso {p["paso"]} · {_e(p["nombre"])} ({_e(NOMBRE_RUTA.get(p["ruta"], p["ruta"]))}): '
                 f'{dur:.1f} s · {_e(p["estado"])}</title>'
                 f'<rect x="{x0:.1f}" y="{y + 7}" width="{w:.1f}" height="20" rx="4" fill="{color}"/></g>')
        if p.get("espera") and p["espera"][1]:
            ex = izq + (p["espera"][0] - t0) * escala
            ew = max((p["espera"][1] - p["espera"][0]) * escala, 2)
            o.append(f'<g><title>Spark espera a que termine la ruta 1 para comparar: '
                     f'{p["espera"][1] - p["espera"][0]:.0f} s</title>'
                     f'<rect x="{ex:.1f}" y="{y + 7}" width="{ew:.1f}" height="20" fill="url(#rayas)" '
                     f'stroke="{COLOR_RUTA["RUTA 2"]}" stroke-width="1"/></g>')
        fin_barra = x0 + w
        o.append(f'<text x="{fin_barra + 6:.1f}" y="{y + 21}" class="valor">{dur:.0f} s</text>'
                 if fin_barra + 50 < ancho else
                 f'<text x="{fin_barra - 6:.1f}" y="{y + 21}" class="valor-dentro" text-anchor="end">{dur:.0f} s</text>')
        if p["estado"] != "OK":
            o.append(f'<text x="{fin_barra + 44:.1f}" y="{y + 21}" class="error">{_e(p["estado"])}</text>')
    o.append("</svg>")
    leyenda = "".join(f'<span><i style="background:{c}"></i>{_e(NOMBRE_RUTA[r])}</span>' for r, c in COLOR_RUTA.items())
    leyenda += '<span><i class="rayada"></i>Spark en espera del DW</span>'
    return f'<div class="leyenda">{leyenda}</div>' + "".join(o)


def _tabla(encabezados, filas, clase=""):
    cab = "".join(f"<th>{_e(h)}</th>" for h in encabezados)
    cuerpo = "".join("<tr>" + "".join(f"<td>{_e(c)}</td>" for c in f) + "</tr>" for f in filas)
    return f'<table class="{clase}"><thead><tr>{cab}</tr></thead><tbody>{cuerpo}</tbody></table>'


def generar(ruta, corrida, pasos, t0, checks, comparacion=None, incidencias=None, volumen=None):
    ok = all(c for c, _ in checks) and all(p["estado"] == "OK" for p in pasos)
    total = (max(p["fin"] for p in pasos) - t0) if pasos else 0
    estado = ("Corrida verificada", "ok") if ok else ("La corrida tiene errores", "mal")
    tarjetas = ""
    for etiqueta, valor in (volumen or {}).items():
        tarjetas += f'<div class="tarjeta"><b>{_e(valor)}</b><span>{_e(etiqueta)}</span></div>'
    tarjetas += f'<div class="tarjeta"><b>{total:.0f} s</b><span>duración total ({total / 60:.1f} min)</span></div>'
    lista = "".join(f'<li class="{"ok" if c else "mal"}"><span>{"OK" if c else "ERROR"}</span>{_e(t)}</li>'
                    for c, t in checks)
    tabla_pasos = _tabla(["Paso", "Nombre", "Ruta", "Inicio", "Duración (s)", "Estado"],
                         [(p["paso"], p["nombre"], NOMBRE_RUTA.get(p["ruta"], p["ruta"]),
                           datetime.fromtimestamp(p["inicio"]).strftime("%H:%M:%S"),
                           f'{p["fin"] - p["inicio"]:.1f}', p["estado"])
                          for p in sorted(pasos, key=lambda p: (p["inicio"], p["paso"]))], "num")
    seccion_cmp = ""
    if comparacion:
        seccion_cmp = ("<section><h2>Ruta 2: indicadores de Spark frente al DW</h2>"
                       "<p>Spark calculó I1 a I5 desde el CSV, sin pasar por el DW, y luego los comparó con las vistas "
                       "del DW (Consulta 7 del notebook).</p>" + _tabla(*comparacion, clase="num") + "</section>")
    seccion_inc = ""
    if incidencias:
        seccion_inc = ("<section><h2>Incidencias de calidad registradas por el ETL</h2>"
                       "<p>Cada regla deja constancia en <code>etl.Incidencia</code>: EXCLUIDO no entra al DW; "
                       "MARCADO entra con una marca (por ejemplo, el atípico de RC-05).</p>"
                       + _tabla(["Fuente", "Regla", "Acción", "Filas"], incidencias, "num") + "</section>")
    pagina = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Corrida del pipeline · Caso 7</title>
<style>
:root {{ --fondo:#f6f7f9; --papel:#ffffff; --tinta:#1f2328; --suave:#5f6670; --borde:#dfe2e6; --rejilla:#eceef1;
        --ok:#1a7f4b; --mal:#c62828; --espera-fondo:#ece9fb; }}
@media (prefers-color-scheme: dark) {{ :root {{ --fondo:#15181c; --papel:#1e2227; --tinta:#e8eaed; --suave:#a4abb4;
        --borde:#343a42; --rejilla:#2a3038; --ok:#4cc38a; --mal:#ff6b6b; --espera-fondo:#2b2745; }} }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--fondo); color:var(--tinta); font:15px/1.5 "Segoe UI",system-ui,sans-serif; }}
header {{ background:#1d5c73; color:#fff; padding:22px 32px; }}
header h1 {{ margin:0; font-size:24px; }} header p {{ margin:4px 0 0; color:#d6e6ec; }}
main {{ max-width:1100px; margin:0 auto; padding:24px 16px 48px; }}
section {{ background:var(--papel); border:1px solid var(--borde); border-radius:10px; padding:18px 22px; margin:0 0 18px; }}
h2 {{ font-size:17px; margin:0 0 10px; }} p {{ color:var(--suave); margin:0 0 12px; }}
.estado {{ display:inline-block; padding:4px 12px; border-radius:20px; font-weight:600; margin-top:10px; }}
.estado.ok {{ background:#e3f5ea; color:#14663c; }} .estado.mal {{ background:#fde7e7; color:#a11d1d; }}
.tarjetas {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin-bottom:18px; }}
.tarjeta {{ background:var(--papel); border:1px solid var(--borde); border-radius:10px; padding:14px 16px; }}
.tarjeta b {{ display:block; font-size:24px; }} .tarjeta span {{ color:var(--suave); font-size:13px; }}
.gantt {{ width:100%; height:auto; }}
.gantt .rejilla {{ stroke:var(--rejilla); }} .gantt .eje {{ fill:var(--suave); font-size:11px; }}
.gantt .etiqueta {{ fill:var(--tinta); font-size:12.5px; }} .gantt .valor {{ fill:var(--suave); font-size:12px; }}
.gantt .valor-dentro {{ fill:#fff; font-size:12px; font-weight:600; }} .gantt .error {{ fill:var(--mal); font-size:12px; }}
.leyenda {{ display:flex; flex-wrap:wrap; gap:16px; font-size:13px; color:var(--suave); margin-bottom:6px; }}
.leyenda i {{ display:inline-block; width:14px; height:14px; border-radius:3px; margin-right:6px; vertical-align:-2px; }}
.leyenda i.rayada {{ background:repeating-linear-gradient(45deg,#6250d6 0 2px,var(--espera-fondo) 2px 6px); border:1px solid #6250d6; }}
ul.checks {{ list-style:none; padding:0; margin:0; columns:2 320px; }}
ul.checks li {{ padding:5px 0; break-inside:avoid; }}
ul.checks li span {{ display:inline-block; min-width:44px; margin-right:8px; font-size:11px; font-weight:700; letter-spacing:.04em; }}
ul.checks li.ok span {{ color:var(--ok); }} ul.checks li.mal {{ color:var(--mal); }}
table {{ border-collapse:collapse; width:100%; font-size:13.5px; }}
th {{ text-align:left; color:var(--suave); font-weight:600; border-bottom:2px solid var(--borde); padding:6px 8px; }}
td {{ border-bottom:1px solid var(--borde); padding:6px 8px; }}
table.num td:not(:first-child) {{ font-variant-numeric:tabular-nums; }}
.tabla-scroll {{ overflow-x:auto; }}
code {{ background:var(--rejilla); padding:1px 5px; border-radius:4px; }}
footer {{ color:var(--suave); font-size:13px; text-align:center; }}
</style></head><body>
<header><h1>Corrida del pipeline · Caso 7 · Precios de combustibles</h1>
<p>{corrida:%d/%m/%Y %H:%M:%S} · Ruta 1: ETL en Python, DW en SQL Server y Power BI · Ruta 2: Spark (DataFrame y SparkSQL)</p>
<span class="estado {estado[1]}">{estado[0]}</span></header>
<main>
<div class="tarjetas">{tarjetas}</div>
<section><h2>Línea de tiempo de la corrida</h2>
<p>Cada barra es un paso. Las rutas 1 y 2 empiezan juntas porque las dos parten del mismo CSV; la parte rayada es el
tiempo en que Spark, con sus indicadores ya calculados, espera a que la ruta 1 termine para comparar.</p>
{_gantt(pasos, t0)}</section>
<section><h2>Verificación</h2><p>Cada comprobación se calcula sobre el DW o sobre la salida real de los pasos.</p>
<ul class="checks">{lista}</ul></section>
{seccion_cmp}
{seccion_inc}
<section><h2>Pasos ejecutados</h2><div class="tabla-scroll">{tabla_pasos}</div></section>
<footer>Generado por ejecutar_pipeline.py · salida completa en 07_Evidencias/pipeline_log.txt ·
duración de cada paso también en la tabla etl.EjecucionPipeline del DW</footer>
</main></body></html>"""
    ruta.write_text(pagina, encoding="utf-8")
    return ruta
