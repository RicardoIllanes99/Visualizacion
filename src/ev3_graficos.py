"""
EV3 - Gráficos estáticos del informe ejecutivo (images/ev3_*.png).
Usa las mismas reglas que Power Query (src/eda_streamview.py).

Uso (desde la raíz del proyecto):  python src/ev3_graficos.py
"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eda_streamview as e

OUT = os.path.join(e.ROOT, "images")
AZUL, NARANJA, GRIS, AZUL_OSC = "#2A78D6", "#EB6834", "#B8B7B1", "#1A4F91"
INK, INK2 = "#0b0b0b", "#52514e"


def pct(v):
    return f"{v:.1f} %".replace(".", ",")


def h1(a):
    s = a.assign(noen=a.language.ne("en")).groupby(["release_year", "tipo"]).noen.mean().unstack() * 100
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(s.index, s["Película"], color=AZUL, lw=2.2, marker="o", ms=4, label="Películas")
    ax.plot(s.index, s["Serie"], color=NARANJA, lw=2.2, marker="o", ms=4, label="Series")
    ax.set_ylim(0, 100); ax.yaxis.set_major_formatter(mt.PercentFormatter(decimals=0))
    for col, c in [("Película", AZUL), ("Serie", NARANJA)]:
        for yr in (2010, 2025):
            ax.annotate(pct(s.loc[yr, col]), (yr, s.loc[yr, col]), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8, color=c)
    ax.set_title("Películas en otro idioma: de 39 % (2010) a 45 % (2025); en series, 71 %", loc="left")
    ax.set_ylabel("% de títulos no inglés"); ax.legend(frameon=False, loc="lower right", ncol=2)
    fig.text(0, -.03, "Fuente: catálogo StreamView, año de estreno 2010–2025. Eje desde 0 %.", color=INK2, fontsize=8)
    fig.savefig(os.path.join(OUT, "ev3_h1_idioma.png")); plt.close(fig)


def h2(a):
    bg = e.puente(a, "genres", e.GENRE_MAP, "genero")
    g = bg.merge(a, on="id_contenido")
    t = g.groupby("genero").agg(n=("id_contenido", "nunique"), est=("es_estrella", "mean"))
    t = t[(t.n >= 500) & (t.index != "Sin información")].sort_values("est").tail(10) * [1, 100]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    colors = [NARANJA if i == "Animación" else GRIS for i in t.index]
    ax.barh(t.index, t.est, color=colors, zorder=3); ax.grid(axis="y", visible=False)
    ax.set_xlim(0, 30); ax.xaxis.set_major_formatter(mt.PercentFormatter(decimals=0))
    for i, v in enumerate(t.est):
        ax.text(v + .3, i, pct(v), va="center", fontsize=8, color=INK2)
    ax.set_title("Animación: 24,4 % de contenidos estrella, el doble del catálogo (12,0 %)", loc="left")
    ax.set_xlabel("% de títulos estrella (nota ≥ 7, ≥ 50 votos y popularidad ≥ mediana de su tipo)")
    fig.text(0, -.03, "Top 10 géneros con ≥ 500 títulos. Un título puede tener varios géneros.", color=INK2, fontsize=8)
    fig.savefig(os.path.join(OUT, "ev3_h2_estrella_genero.png")); plt.close(fig)


def h4(a):
    f = a[a.financiero_valido].copy()
    f["tramo"] = pd.cut(f.budget_usd, [0, 5e6, 20e6, 60e6, 1e10], labels=["USD <5 M", "USD 5–20 M", "USD 20–60 M", "USD >60 M"])
    t = f.groupby("tramo", observed=True).agg(roi=("roi", "median"), rent=("roi", lambda s: (s > 1).mean() * 100), n=("roi", "size"))
    fig, ax = plt.subplots(figsize=(8, 3.8))
    colors = [NARANJA if "5–20" in str(i) else AZUL for i in t.index]
    ax.bar([str(i) for i in t.index], t.roi, color=colors, width=.6, zorder=3); ax.grid(axis="x", visible=False)
    ax.set_ylim(0, 3); ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: f"{v:.1f}x".replace(".", ",")))
    for i, (r, p, n) in enumerate(zip(t.roi, t.rent, t.n)):
        ax.text(i, r + .06, f"{r:.2f}x".replace(".", ","), ha="center", fontsize=9, fontweight="bold", color=INK)
        ax.text(i, .12, f"{p:.0f} % rentables\nn = {n:,}".replace(",", "."), ha="center", fontsize=7.5, color="white")
    ax.set_title("El tramo USD 5–20 M rinde menos (1,30x); sobre USD 60 M, 2,58x", loc="left")
    ax.set_ylabel("ROI mediano (ingresos / presupuesto)")
    fig.text(0, -.03, "3.492 películas con presupuesto e ingresos ≥ USD 10.000 (21,8 % de las películas). Tramos en su orden natural.", color=INK2, fontsize=8)
    fig.savefig(os.path.join(OUT, "ev3_h4_roi_tramo.png")); plt.close(fig)


def caja(ax, x, y, w, h, q, r, pag, col, dim=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.015", fc="#F4F5F7" if not dim else "#FAFAFA",
                                ec=col, lw=1.4 if not dim else 0.8, ls="-" if not dim else "--"))
    ax.text(x + .012, y + h - .022, q, fontsize=7.6, fontweight="bold", va="top", color=INK if not dim else INK2, wrap=True)
    ax.text(x + .012, y + h - .09, r, fontsize=7.4, va="top", color=col)
    ax.text(x + .012, y + .012, pag, fontsize=6.4, style="italic", color=INK2)


def arbol():
    fig, ax = plt.subplots(figsize=(9.4, 5.8)); ax.set_xlim(-.09, 1.02); ax.set_ylim(0, 1.01); ax.axis("off")
    ln = dict(color=GRIS, lw=1)
    for (x1, y1, x2, y2) in [(.5, .8, .18, .74), (.5, .8, .5, .74), (.5, .8, .84, .74),
                             (.84, .555, .5, .495), (.84, .555, .84, .495), (.5, .31, .5, .25), (.84, .31, .84, .25)]:
        ax.plot([x1, x2], [y1, y2], **ln)
    for t, y in [("NIVEL 1", .87), ("NIVEL 2", .67), ("NIVEL 3", .42), ("NIVEL 4", .14)]:
        ax.text(-.085, y, t, fontsize=7, fontweight="bold", color=NARANJA)
    caja(ax, .3, .8, .4, .2, "¿Cómo cambió el catálogo 2010–2025\nen idioma y género?", "Se internacionaliza: películas en otro\nidioma 39 % → 45 %", "Resumen", AZUL)
    caja(ax, .05, .555, .26, .185, "¿Cambió el volumen de\ntítulos por año?", "No: 1.000 películas + 1.000\nseries cada año. Descartada", "Tendencias", INK2, dim=True)
    caja(ax, .345, .555, .3, .185, "¿Qué idiomas ganan espacio\ny cómo rinden?", "Japonés 7,20 y chino 7,07\nvs inglés 6,45 de nota", "Catálogo · Tendencias", AZUL)
    caja(ax, .68, .555, .32, .185, "¿Qué géneros combinan\npopularidad y nota ≥ 7?", "Animación: top 3 en ambas\n(películas)", "Popularidad", "#0E8A5F")
    caja(ax, .345, .31, .3, .185, "¿Popular significa\nbien evaluado?", "No: correlación 0,32 →\npromover 3.832 estrellas", "Popularidad", "#B07A00")
    caja(ax, .68, .31, .32, .185, "¿Animación rinde en dinero?\n¿Con qué presupuesto?", "ROI 2,29x vs 1,72x; tramo\nUSD 5–20 M sólo 1,30x", "Financiero · Detalle de género", "#0E8A5F")
    caja(ax, .05, .06, .95, .19, "¿Qué acción priorizar?", "Adquirir Animación y títulos asiáticos y en español · promocionar las estrellas ·\ncautela en el tramo USD 5–20 M", "Hallazgos y Recomendaciones", NARANJA)
    fig.savefig(os.path.join(OUT, "ev3_arbol_preguntas.png")); plt.close(fig)


def flujo():
    fig, ax = plt.subplots(figsize=(9, 2.6)); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    L = [("Nivel 1 · Resumen", "¿Hay un cambio?", "5 KPIs con\ncontexto"), ("Nivel 2 · Catálogo\ny Popularidad", "¿Dónde ocurre?", "qué hay y qué\npromocionar"),
         ("Nivel 3 · Tendencias\ny Financiero", "¿Por qué?", "año a año\ny ROI"), ("Nivel 4 · Detalle\nde género", "¿Conviene?", "género vs\ncatálogo"),
         ("Nivel 5 · Hallazgos", "¿Qué hacemos?", "4 decisiones\n+ evidencia")]
    puertas = ["botones", "botones", "clic derecho →\nObtener detalles", "Volver ·\nVer evidencia"]
    w = .17
    for i, (t, q, d) in enumerate(L):
        x = .01 + i * .2
        ax.add_patch(FancyBboxPatch((x, .3), w, .62, boxstyle="round,pad=0.005,rounding_size=0.02", fc="#F4F5F7", ec=AZUL, lw=1.2))
        ax.text(x + .01, .86, t, fontsize=7.2, fontweight="bold", va="top")
        ax.text(x + .01, .56, q, fontsize=8, style="italic", color=AZUL, va="top")
        ax.text(x + .01, .42, d, fontsize=7.3, color=INK2, va="top")
        if i < 4:
            ax.annotate("", xy=(x + .2, .61), xytext=(x + w, .61), arrowprops=dict(arrowstyle="->", color=INK2))
            ax.text(x + .185, .2, puertas[i], fontsize=6.8, ha="center", va="top", color=INK2)
    fig.savefig(os.path.join(OUT, "ev3_flujo_dashboard.png")); plt.close(fig)


if __name__ == "__main__":
    a, _ = e.cargar()
    h1(a); h2(a); h4(a); arbol(); flujo()
    print("Gráficos EV3 generados en images/")
