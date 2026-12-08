"""
Gráficos del experimento a partir de resultados/mediciones.csv.
Necesita matplotlib (el Python base de Anaconda lo trae):  python graficos.py
Salida: resultados/fig_exp01_latencia.png, fig_exp02_volumen.png, fig_exp02_nucleos.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RES = Path(__file__).resolve().parent / "resultados"
AZUL, NARANJA, AGUA, GRIS, TEXTO, TEXTO2 = "#257de0", "#f47230", "#00b894", "#9a9a9a", "#191919", "#666666"

plt.rcParams.update({"font.family": "Calibri", "font.size": 10, "axes.edgecolor": "#cccccc",
                     "axes.labelcolor": TEXTO2, "xtick.color": TEXTO2, "ytick.color": TEXTO2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "legend.frameon": False, "figure.dpi": 200})

d = pd.read_csv(RES / "mediciones.csv")
d = d[(d["estado"] == "OK") & (d["repeticion"] > 0)]


def exp01():
    e = d[(d["experimento"] == "EXP-01") & (d["cache"] == "caliente")]
    orden = ["I1-I5", "E1", "E2", "E3", "E4", "E5", "E6"]
    configs = [("C1 B-tree actual", AZUL), ("C2 sin indice", NARANJA), ("C3 columnstore", AGUA)]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ancho = 0.26
    for k, (cfg, color) in enumerate(configs):
        q = e[e["configuracion"] == cfg].groupby("consulta")["segundos"]
        med, q1, q3 = (q.median().reindex(orden), q.quantile(0.25).reindex(orden), q.quantile(0.75).reindex(orden))
        xs = [i + (k - 1) * (ancho + 0.02) for i in range(len(orden))]
        ax.bar(xs, med, ancho, color=color, label=cfg.replace("indice", "índice"),
               yerr=[med - q1, q3 - med], error_kw={"elinewidth": 0.8, "capsize": 2, "ecolor": "#555555"})
    ax.set_xticks(range(len(orden)), orden)
    ax.set_ylabel("Latencia mediana (s)")
    ax.set_title("EXP-01. Latencia por consulta e índice (caché caliente, n = 10; mediana y rango intercuartílico)",
                 loc="left", fontsize=10.5, color=TEXTO)
    ax.legend(ncols=3, loc="upper left")
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(RES / "fig_exp01_latencia.png")


def exp02_volumen():
    s = d[(d["experimento"] == "EXP-02") & (d["configuracion"] == "local[*]")]
    p = d[d["experimento"] == "EXP-03"]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    x = {"1x": 1, "2x": 2, "4x": 4}
    for datos, nombre, color in ((s, "Spark (12 núcleos)", AZUL), (p, "pandas (1 núcleo)", NARANJA)):
        g = datos.groupby("volumen")["segundos"].agg(["mean", "std"]).reindex(["1x", "2x", "4x"])
        xs = [x[v] for v in g.index]
        ax.errorbar(xs, g["mean"], yerr=g["std"], color=color, marker="o", markersize=6, linewidth=2,
                    capsize=3, label=nombre)
        ax.plot(xs, [g["mean"].iloc[0] * v for v in xs], color=color, linestyle=":", linewidth=1, alpha=0.7)
        ax.annotate(f"{g['mean'].iloc[-1]:.0f} s", (4, g["mean"].iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", color=TEXTO, fontsize=9)
    ax.set_xticks([1, 2, 4], ["1x\n497 mil filas", "2x\n994 mil filas", "4x\n1.99 M filas"])
    ax.set_xlim(0.7, 4.6)
    ax.set_ylabel("Tiempo de proceso (s)")
    ax.set_title("EXP-02/03. Tiempo frente a volumen (media ± desv. est.; Spark n = 3, pandas n = 8; punteado = proporcional)",
                 loc="left", fontsize=10.5, color=TEXTO)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(RES / "fig_exp02_volumen.png")


def exp02_nucleos():
    s = d[(d["experimento"] == "EXP-02") & (d["volumen"] == "4x")]
    g = s.groupby("nucleos")["segundos"].agg(["mean", "std"]).sort_index()
    base = g["mean"].loc[1]
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    ax.plot(g.index, [base / m for m in g["mean"]], color=AZUL, marker="o", markersize=6, linewidth=2,
            label="Aceleración medida")
    ax.plot(g.index, g.index, color=GRIS, linestyle="--", linewidth=1, label="Aceleración ideal (lineal)")
    for n, m in zip(g.index, g["mean"]):
        ax.annotate(f"{base / m:.2f}x  ({m:.0f} s)", (n, base / m), xytext=(6, -12), textcoords="offset points",
                    color=TEXTO, fontsize=9)
    ax.set_xticks(list(g.index))
    ax.set_xlabel("Núcleos de Spark (local[n])")
    ax.set_ylabel("Aceleración = T(1) / T(n)")
    ax.set_ylim(0, max(g.index) + 0.5)
    ax.set_title("EXP-02. Aceleración de Spark con el volumen 4x (n = 3 por configuración)",
                 loc="left", fontsize=10.5, color=TEXTO)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(RES / "fig_exp02_nucleos.png")


if __name__ == "__main__":
    exp01()
    exp02_volumen()
    exp02_nucleos()
    print("Gráficos guardados en", RES)
