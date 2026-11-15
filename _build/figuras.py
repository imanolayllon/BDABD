"""Genera las figuras del informe y la presentación a partir de res.json."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(sys.argv[1]); OUT.mkdir(exist_ok=True, parents=True)
res = json.loads((OUT.parent / "res.json").read_text(encoding="utf-8"))

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})


def clean(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False); ax.tick_params(length=0)


# ---------- Figura: indicadores por centro ----------
ind = res["indicadores"]
centros = list(ind)
fig, axs = plt.subplots(1, 2, figsize=(9, 3.4), dpi=200)
vals = [ind[c]["pct"] for c in centros]
b = axs[0].bar(centros, vals, color=BLUE, width=0.55)
for r, v in zip(b, vals):
    axs[0].text(r.get_x() + r.get_width() / 2, v + 0.6, f"{v:.2f} %", ha="center", color=INK, fontsize=9)
axs[0].set_ylim(0, 45); axs[0].set_title("Puntualidad (%)", loc="left", color=INK, fontsize=11)
clean(axs[0])
vals = [ind[c]["dem"] for c in centros]
b = axs[1].bar(centros, vals, color=BLUE, width=0.55)
for r, v in zip(b, vals):
    axs[1].text(r.get_x() + r.get_width() / 2, v + 150, f"{v:,.0f}".replace(",", " "), ha="center", color=INK, fontsize=9)
axs[1].set_ylim(0, 13000); axs[1].set_title("Minutos acumulados de demora", loc="left", color=INK, fontsize=11)
clean(axs[1])
fig.tight_layout(); fig.savefig(OUT / "fig_indicadores.png"); plt.close(fig)

# ---------- Figura: experimento de particiones ----------
part = res["particiones"]
fig, ax = plt.subplots(figsize=(7, 3.3), dpi=200)
xs = [p["n"] for p in part]; med = [p["med"] for p in part]
lo = [p["med"] - p["min"] for p in part]; hi = [p["max"] - p["med"] for p in part]
ax.errorbar(xs, med, yerr=[lo, hi], color=BLUE, linewidth=2, marker="o", markersize=7, capsize=4, ecolor=INK2, elinewidth=1)
for x, m in zip(xs, med):
    ax.annotate(f"{m:.1f} s", (x, m), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=9, color=INK)
ax.set_xscale("log", base=2); ax.set_xticks(xs); ax.set_xticklabels([str(x) for x in xs])
ax.set_xlabel("Número de particiones"); ax.set_ylabel("Tiempo (s)")
ax.set_ylim(0, max(p["max"] for p in part) * 1.25)
clean(ax)
fig.tight_layout(); fig.savefig(OUT / "fig_particiones.png"); plt.close(fig)


# ---------- Diagramas ----------
def box(ax, x, y, w, h, text, fc="#ffffff", ec=INK2, fs=None, bold=False, color=INK):
    fs = fs or _box_default
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=color,
            fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, x1, y1, x2, y2, color=INK2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.2))


for SUF, K in (("", 1.0), ("_ppt", 1.22)):
    _box_default = 8.5 * K
    # Flujo RDD
    fig, ax = plt.subplots(figsize=(10, 3.6), dpi=200); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 3.6)
    fila1 = [("textFile\n(CSV, solo lectura)", "#ffffff"), ("filter\n(quitar encabezado)", "#ffffff"),
             ("map\n(csv.reader → lista)", "#ffffff"), ("distinct\n(duplicados exactos)", "#fde8df"),
             ("map(evaluar)\n(tipos + motivos)", "#ffffff")]
    fila2 = [("filter\n(sin motivos y\nID no ambiguo)", "#ffffff"), ("map(a_par)\n(centro,(1,p,d))", "#ffffff"),
             ("reduceByKey\n(suma de tuplas)", "#fde8df"), ("mapValues\n(% puntualidad)", "#ffffff"), ("collect\n(driver)", "#e3eefb")]
    w, h = 1.62, 0.95
    for i, (t, fc) in enumerate(fila1):
        x = 0.15 + i * 1.97; box(ax, x, 2.35, w, h, t, fc=fc)
        if i: arrow(ax, x - 0.35, 2.35 + h / 2, x, 2.35 + h / 2)
    arrow(ax, 0.15 + 4 * 1.97 + w / 2, 2.35, 0.15 + w / 2, 1.30)
    for i, (t, fc) in enumerate(fila2):
        x = 0.15 + i * 1.97; box(ax, x, 0.35, w, h, t, fc=fc)
        if i: arrow(ax, x - 0.35, 0.35 + h / 2, x, 0.35 + h / 2)
    ax.add_patch(FancyBboxPatch((6.6, 0.02), 0.25, 0.16, boxstyle="square,pad=0", fc="#fde8df", ec=INK2, lw=0.8))
    ax.text(6.92, 0.10, "transformación amplia (shuffle)", va="center", fontsize=8*K, color=INK2)
    ax.add_patch(FancyBboxPatch((0.15, 0.02), 0.25, 0.16, boxstyle="square,pad=0", fc="#ffffff", ec=INK2, lw=0.8))
    ax.text(0.47, 0.10, "transformación estrecha (sin shuffle)", va="center", fontsize=8*K, color=INK2)
    ax.add_patch(FancyBboxPatch((3.5, 0.02), 0.25, 0.16, boxstyle="square,pad=0", fc="#e3eefb", ec=INK2, lw=0.8))
    ax.text(3.82, 0.10, "acción (resultado al driver)", va="center", fontsize=8*K, color=INK2)
    fig.tight_layout(); fig.savefig(OUT / f"fig_flujo{SUF}.png"); plt.close(fig)

    # Arquitectura local vs clúster
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=200); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 4.2)
    ax.text(2.35, 4.0, "Ejecución usada: local[2] (una sola máquina)", ha="center", fontsize=10*K, fontweight="bold", color=INK)
    box(ax, 0.1, 0.2, 4.5, 3.5, "", fc="#f7f7f5")
    box(ax, 0.35, 2.55, 4.0, 0.9, "JVM única: Driver (SparkContext, DAG, planificador)\n+ executor local con 2 hilos de tarea", fc="#e3eefb", fs=8.5*K)
    for i in range(2):
        box(ax, 0.45 + i * 2.0, 1.35, 1.8, 0.8, f"Hilo de tarea {i + 1}\n(una partición a la vez)", fs=8*K)
        box(ax, 0.45 + i * 2.0, 0.4, 1.8, 0.6, "Proceso Python worker", fc="#fff6e0", fs=8*K)
        arrow(ax, 1.35 + i * 2.0, 2.55, 1.35 + i * 2.0, 2.15); arrow(ax, 1.35 + i * 2.0, 1.35, 1.35 + i * 2.0, 1.0)
    ax.text(7.45, 4.0, "Referencia conceptual: clúster multinodo (no probado)", ha="center", fontsize=10*K, fontweight="bold", color=INK)
    box(ax, 5.2, 2.75, 2.0, 0.85, "Driver\n(nodo cliente o\nen el clúster)", fc="#e3eefb", fs=8*K)
    box(ax, 7.7, 2.75, 2.1, 0.85, "Gestor de clúster\n(Standalone / YARN /\nKubernetes)", fs=8*K)
    arrow(ax, 7.2, 3.18, 7.7, 3.18)
    for i in range(3):
        x = 5.2 + i * 1.57
        box(ax, x, 0.3, 1.45, 1.75, "", fc="#f7f7f5")
        ax.text(x + 0.72, 1.85, f"Nodo trabajador {i + 1}", ha="center", fontsize=7.5*K, color=INK2)
        box(ax, x + 0.1, 0.95, 1.25, 0.65, "Executor\n(JVM + caché)", fs=7.5*K)
        box(ax, x + 0.1, 0.4, 1.25, 0.42, "Python workers", fc="#fff6e0", fs=7*K)
        arrow(ax, 6.2, 2.75, x + 0.72, 2.05)
    fig.tight_layout(); fig.savefig(OUT / f"fig_arquitectura{SUF}.png"); plt.close(fig)
print("Figuras generadas en", OUT)
