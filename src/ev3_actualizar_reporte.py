"""
EV3 - Actualiza el informe PBIR de StreamView (dashboard/StreamView_EP2.Report).

Aplica los criterios de la clase "Diseñar el análisis y evaluar críticamente una visualización":
  * Títulos-conclusión (Information Scent) y la pregunta del árbol + usuario en cada página.
  * Resumen con menos KPIs y con contexto (comparación), sin área apilada ni treemap.
  * Página "Detalle de género" con obtención de detalles (Progressive Disclosure).
  * Ejes desde cero y colores distinguibles por personas con daltonismo.

Uso (desde la raíz del proyecto):  python src/ev3_actualizar_reporte.py
El script es idempotente sólo sobre la versión EP2 (commit "Version final EP2").
"""
import json, os, shutil, glob, copy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(ROOT, "dashboard", "StreamView_EP2.Report", "definition")
PAGES = os.path.join(REP, "pages")
VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.14.0/schema.json"
PG_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"


# ----------------------------------------------------------------- helpers
def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def s(txt):  # literal de texto PBIR
    return lit("'" + txt.replace("'", "''") + "'")


def meas(entity, prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def col(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def proj(field, name):
    kind = "Measure" if "Measure" in field else "Column"
    ent = field[kind]["Expression"]["SourceRef"]["Entity"]
    prop = field[kind]["Property"]
    p = {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": name, "displayName": name}
    if kind == "Column":
        p["active"] = True
    return p


def vpath(page, vid):
    hits = glob.glob(os.path.join(PAGES, page, "visuals", vid + "*", "visual.json"))
    assert len(hits) == 1, (page, vid, hits)
    return hits[0]


def load(page, vid):
    p = vpath(page, vid)
    return p, json.load(open(p, encoding="utf-8"))


def save(p, d):
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=2)


def delete(page, vid):
    shutil.rmtree(os.path.dirname(vpath(page, vid)))


def set_titles(v, title=None, subtitle=None, subtitle_measure=None):
    vco = v["visual"].setdefault("visualContainerObjects", {})
    if title is not None:
        vco["title"] = [{"properties": {"show": lit("true"), "text": s(title)}}]
    if subtitle is not None:
        vco["subTitle"] = [{"properties": {"show": lit("true"), "text": s(subtitle)}}]
    if subtitle_measure is not None:
        vco["subTitle"] = [{"properties": {"show": lit("true"),
                                           "text": {"expr": meas("_Medidas", subtitle_measure)}}}]


def pos(v, x, y, w, h):
    v["position"].update({"x": x, "y": y, "width": w, "height": h})


def topn_filter(entity, prop, measure, n=10, exclude=("Sin información",), fname="ev3topn"):
    """Filtro TopN de nivel visual (misma estructura que generó Power BI en la EP2)."""
    where = []
    if exclude:
        where = [{"Condition": {"Not": {"Expression": {"In": {
            "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": prop}}],
            "Values": [[{"Literal": {"Value": "'" + e + "'"}}] for e in exclude]}}}}}]
    sub = {"Version": 2,
           "From": [{"Name": "c", "Entity": entity, "Type": 0}, {"Name": "_", "Entity": "_Medidas", "Type": 0}],
           "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": prop}, "Name": "field"}],
           "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "_"}}, "Property": measure}}}],
           "Top": n}
    if where:
        sub["Where"] = where
    return {"name": fname, "field": col(entity, prop), "type": "TopN",
            "filter": {"Version": 2,
                       "From": [{"Name": "subquery", "Expression": {"Subquery": {"Query": sub}}, "Type": 2},
                                {"Name": "c", "Entity": entity, "Type": 0}],
                       "Where": [{"Condition": {"In": {
                           "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": prop}}],
                           "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}


def bar_query(cat_field, cat_name, y_field, y_name):
    return {"queryState": {"Category": {"projections": [proj(cat_field, cat_name)]},
                           "Y": {"projections": [proj(y_field, y_name)]}},
            "sortDefinition": {"sort": [{"field": y_field, "direction": "Descending"}], "isDefaultSort": True}}


def header(page, vid, title, user, question, hint=None, height=None):
    p, v = load(page, vid)
    paras = [
        {"textRuns": [{"value": title, "textStyle": {"fontSize": "22pt", "color": "#0B0B0B", "fontWeight": "bold"}}]},
        {"textRuns": [{"value": "Usuario: ", "textStyle": {"fontSize": "11pt", "color": "#52514E", "fontWeight": "bold"}},
                      {"value": user + "   ·   ", "textStyle": {"fontSize": "11pt", "color": "#52514E"}},
                      {"value": question, "textStyle": {"fontSize": "11pt", "color": "#0B0B0B"}}]}]
    if hint:
        paras.append({"textRuns": [{"value": hint, "textStyle": {"fontSize": "10pt", "color": "#1A4F91", "fontStyle": "italic"}}]})
    v["visual"]["objects"]["general"][0]["properties"]["paragraphs"] = paras
    if height:
        v["position"]["height"] = height
    save(p, v)


# ============================================================ 1. Resumen
P1 = "p01resumen0000000000"
for vid in ["1a3828", "4ed8b0", "54fc50", "6ac717", "778fcf", "c7051e", "fe5601"]:
    delete(P1, vid)

KPIS = [  # (id, medida, etiqueta, medida de contexto)
    ("c78734", "KPI Total Contenidos", "Títulos en catálogo", "Ctx Total"),
    ("942c05", "% Contenido No Inglés", "% en idioma distinto del inglés", "Ctx No Inglés"),
    ("3ab31a", "Calificación Promedio", "Calificación promedio (0–10)", "Ctx Calificación"),
    ("525e85", "% Contenidos Estrella", "% contenidos estrella", "Ctx Estrella"),
    ("8410db", "ROI Agregado", "ROI agregado de películas", "Ctx ROI"),
]
for i, (vid, m, label, ctx) in enumerate(KPIS):
    p, v = load(P1, vid)
    pos(v, 20 + i * 315, 100, 300, 130)
    v["visual"]["query"]["queryState"]["Data"]["projections"] = [proj(meas("_Medidas", m), label)]
    set_titles(v, subtitle_measure=ctx)
    v["visual"]["visualContainerObjects"]["title"] = [{"properties": {"show": lit("false")}}]
    save(p, v)

# Línea: % no inglés (ya parte en cero)
p, v = load(P1, "c60ad2")
pos(v, 20, 245, 770, 400)
set_titles(v, "Películas en otro idioma: de 39 % (2010) a 45 % (2025); en series ya son 71 %",
           "% de títulos en idioma distinto del inglés, por año de estreno y tipo")
save(p, v)

# Área apilada (1.000 + 1.000 por año, no aporta) -> barras % estrella por género
p, v = load(P1, "3d85d7")
pos(v, 810, 245, 770, 400)
v["visual"]["visualType"] = "clusteredBarChart"
v["visual"]["query"] = bar_query(col("Puente_Genero", "genero"), "Género",
                                 meas("_Medidas", "% Contenidos Estrella"), "% contenidos estrella")
v["visual"]["objects"] = {"labels": [{"properties": {"show": lit("true")}}],
                          "valueAxis": [{"properties": {"start": lit("0D")}}]}
v["filterConfig"] = {"filters": [topn_filter("Puente_Genero", "genero", "% Contenidos Estrella",
                                             exclude=("Sin información", "Western", "Música", "Noticias"))]}
set_titles(v, "Historia, Animación y Ciencia Ficción tienen más contenidos estrella (22–25 %)",
           "% de títulos con nota ≥ 7, ≥ 50 votos y popularidad ≥ mediana. Excluye géneros con < 500 títulos")
save(p, v)

# Treemap de 22 géneros -> barras ordenadas por participación
p, v = load(P1, "484a25")
pos(v, 20, 660, 770, 400)
v["visual"]["visualType"] = "clusteredBarChart"
v["visual"]["query"] = bar_query(col("Puente_Genero", "genero"), "Género",
                                 meas("_Medidas", "Participación en Catálogo"), "% del catálogo")
v["visual"]["objects"] = {"labels": [{"properties": {"show": lit("true")}}],
                          "valueAxis": [{"properties": {"start": lit("0D")}}]}
v["filterConfig"] = {"filters": [topn_filter("Puente_Genero", "genero", "Total Contenidos")]}
set_titles(v, "Drama está en 46 % del catálogo y Comedia en 28,5 %",
           "% de títulos por género (top 10). Un título puede tener varios géneros. Clic derecho → Obtener detalles")
save(p, v)

# Países: tasa en vez de conteo
p, v = load(P1, "6fa0e2")
pos(v, 810, 660, 770, 400)
y = meas("_Medidas", "Participación en Catálogo")
v["visual"]["query"]["queryState"]["Y"]["projections"] = [proj(y, "% del catálogo")]
v["visual"]["query"]["sortDefinition"]["sort"][0]["field"] = y
v["visual"]["objects"]["valueAxis"] = [{"properties": {"start": lit("0D")}}]
set_titles(v, "EE.UU. participa en 34 % del catálogo; Japón, Reino Unido, China y Corea suman 31 %",
           "% de títulos por país productor (top 10). Las coproducciones cuentan en cada país")
save(p, v)

header(P1, "663353", "Resumen Ejecutivo", "Directorio",
       "Nivel 1: ¿Cómo cambió el catálogo 2010–2025 en idioma, género, nota y rentabilidad?",
       "Detalle a un clic: clic derecho en un género → Obtener detalles → Detalle de género", height=90)

# ============================================================ 2. Catálogo
P2 = "p02catalogo000000000"
TIT = {
    (P2, "b2a620"): ("Drama y Comedia lideran tanto en películas como en series",
                     "N.º de títulos por género y tipo. Suspenso, Romance y Terror no existen en la taxonomía de series"),
    (P2, "9ba9c1"): ("Ningún director supera 21 títulos: la producción está muy atomizada",
                     "N.º de títulos por director (top 10)"),
    (P2, "21948d"): ("8 de los 10 actores con más títulos son actores de voz japoneses (anime)",
                     "N.º de títulos por actor (top 10)"),
    (P2, "6670ec"): ("Japón (7,17) y China (7,05) superan en nota a EE.UU. (6,49), líder en volumen",
                     "Países con ≥ 300 títulos. Ordene por cualquier columna con clic en el encabezado"),
}
p, v = load(P2, "365336")
y = meas("_Medidas", "Participación en Catálogo")
v["visual"]["query"]["queryState"]["Y"]["projections"] = [proj(y, "% del catálogo")]
if "sortDefinition" in v["visual"]["query"]:
    v["visual"]["query"]["sortDefinition"]["sort"][0]["field"] = y
set_titles(v, "El inglés es 44 % del catálogo; chino, japonés y coreano suman 25 %",
           "% de títulos por idioma original (top 10)")
save(p, v)
header(P2, "6828a4", "Catálogo", "Contenidos y Adquisición",
       "Nivel 2: ¿Qué géneros, idiomas y países concentran los títulos 2010–2025?",
       "Clic derecho en un género → Obtener detalles", height=90)

# ============================================================ 3. Popularidad
P3 = "p03popularidad000000"
TIT.update({
    (P3, "40b42f"): ("Animación es el único género de películas en el top 3 de popularidad y de nota (6,94)",
                     "Arriba-derecha = popular y bien evaluado. Compare películas y series por separado (filtro Tipo)"),
    (P3, "ae4ebd"): ("Los títulos más populares (talk shows) tienen nota 5,8–6,5: popular no es bien evaluado",
                     "Popularidad promedio del índice TMDB (no son reproducciones)"),
    (P3, "61dbfe"): ("Arcane (8,8) e Interstellar (8,5) encabezan la nota: base para campañas de calidad",
                     "Valoración ponderada (bayesiana, m = 200 votos): evita títulos con pocos votos"),
    (P3, "b543b7"): ("48 % de las series tiene nota ≥ 7, el doble que las películas (24 %)",
                     "Distribución por nivel de valoración. Ojo: 23 % de las series no tiene votos"),
})
header(P3, "8f2622", "Popularidad y Valoración", "Marketing",
       "Nivel 2: ¿Qué géneros y títulos combinan popularidad alta y nota ≥ 7?",
       "Clic derecho en un punto del mapa → Obtener detalles del género", height=90)

# Colores ordenados (naranja = bajo, azul = alto, gris = sin dato) para la escala de valoración
SEG = [("Baja (<5)", "#D55E00"), ("Media (5–6,9)", "#F4B183"), ("Alta (7–7,9)", "#7FB0EA"),
       ("Excelente (≥8)", "#1A4F91"), ("Sin votos", "#BDBDBD")]
p, v = load(P3, "b543b7")
v["visual"]["objects"]["dataPoint"] = [
    {"properties": {"fill": {"solid": {"color": lit("'" + c + "'")}}},
     "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0,
                                                       "Left": col("Contenido", "segmento_valoracion"),
                                                       "Right": {"Literal": {"Value": "'" + seg + "'"}}}}}]}}
    for seg, c in SEG]
save(p, v)

# ============================================================ 4. Tendencias
P4 = "p04tendencias0000000"
TIT.update({
    (P4, "b5447f"): ("El inglés baja de 46 % (2010) a 42 % (2025) de los estrenos del catálogo",
                     "Composición por grupo de idioma y año de estreno (100 % = títulos del año)"),
    (P4, "1c5b30"): ("Las series se evalúan mejor que las películas todos los años (2025: 7,31 vs 6,45)",
                     "Calificación promedio (0–10). El eje NO parte en cero para ver la diferencia: lea las cifras"),
    (P4, "005bf2"): ("Popularidad: películas suben hasta 2024 y series caen desde 2018 (2025 incompleto)",
                     "Mediana del índice TMDB por tipo; escalas de películas y series no comparables entre sí"),
    (P4, "911c83"): ("Los contenidos estrella suben de 8 % (2010) a 17,5 % (2019); 2025 aún no acumula votos",
                     "Nota ≥ 7, ≥ 50 votos y popularidad sobre la mediana de su tipo"),
})
p, v = load(P4, "005bf2")
v["visual"].setdefault("objects", {})["valueAxis"] = [{"properties": {"start": lit("0D")}}]
save(p, v)
header(P4, "cf93bc", "Tendencias", "Directorio y Producto",
       "Nivel 3: ¿Cómo variaron año a año el % no inglés, la nota y el % estrella (2010–2025)?",
       "Ojo: 2025 está incompleto (pocos votos acumulados); compárelo con cautela", height=90)

# ============================================================ 5. Financiero
P5 = "p05financiero0000000"
TIT.update({
    (P5, "054335"): ("El tramo USD 5–20 M rinde menos (ROI mediano 1,30x); sobre USD 60 M, 2,58x",
                     "ROI mediano = ingresos / presupuesto. Películas con datos ≥ USD 10.000 (n = 3.492)"),
    (P5, "a8d42a"): ("Animación (2,29x), Familiar (2,18x) y Terror (2,15x) tienen el mejor ROI mediano",
                     "Géneros con ≥ 50 películas con datos financieros. Clic derecho → Obtener detalles"),
    (P5, "7a425c"): ("Más presupuesto se asocia a más ingresos (Spearman 0,71), con alta dispersión",
                     "Escala logarítmica; cada punto es una película"),
    (P5, "c3052b"): ("Los mayores ingresos son superproducciones de USD 80 M o más (Avengers: Endgame, USD 2.799 M)",
                     "Top 10 por ingresos"),
    (P5, "0629ab"): ("Los ROI más altos son películas de USD 1–4,5 M, muchas de terror (hasta 125x)",
                     "Presupuesto ≥ USD 1 M. Referencia para adquisiciones de bajo costo"),
})
header(P5, "ff5f81", "Financiero Películas", "Directorio y Adquisición",
       "Nivel 3: ¿Qué tramos de presupuesto y géneros de películas logran mayor ROI mediano?",
       "Sólo 21,8 % de las películas tiene presupuesto e ingresos ≥ USD 10.000: no generalizar al resto", height=90)

# ============================================================ 6. Hallazgos
header("p06hallazgos00000000", "c3a835", "Hallazgos y Recomendaciones", "Todos",
       "Nivel 5: ¿Qué acción priorizar? Cada recomendación tiene su botón «Ver evidencia»", height=90)

for (pg, vid), (t, st) in TIT.items():
    p, v = load(pg, vid)
    set_titles(v, t, st)
    save(p, v)


# ============================================================ 7. Detalle de género (drill-through)
P7 = "p07detallegenero0000"
P7DIR = os.path.join(PAGES, P7)
if os.path.isdir(P7DIR):
    shutil.rmtree(P7DIR)
os.makedirs(os.path.join(P7DIR, "visuals"))
GEN = col("Puente_Genero", "genero")
page = {
    "$schema": PG_SCHEMA, "name": P7, "displayName": "Detalle de género", "displayOption": "FitToPage",
    "height": 1080, "width": 1920,
    "filterConfig": {"filters": [{"name": "ev3dtgenero", "field": GEN, "type": "Categorical",
                                  "howCreated": "Drillthrough"}]},
    "pageBinding": {"name": "ev3bindgenero", "type": "Drillthrough",
                    "parameters": [{"name": "ev3paramgenero", "boundFilter": "ev3dtgenero", "fieldExpr": GEN}]},
    "type": "Drillthrough",
}
with open(os.path.join(P7DIR, "page.json"), "w", encoding="utf-8") as fh:
    json.dump(page, fh, ensure_ascii=False, indent=2)

_z = [1000]


def new_visual(vid, x, y, w, h, visual, filters=None):
    _z[0] += 1000
    d = {"$schema": VC_SCHEMA, "name": vid,
         "position": {"x": x, "y": y, "z": _z[0], "height": h, "width": w, "tabOrder": _z[0]},
         "visual": visual}
    if filters:
        d["filterConfig"] = {"filters": filters}
    os.makedirs(os.path.join(P7DIR, "visuals", vid))
    save(os.path.join(P7DIR, "visuals", vid, "visual.json"), d)


def titles(title, subtitle):
    return {"title": [{"properties": {"show": lit("true"), "text": s(title)}}],
            "subTitle": [{"properties": {"show": lit("true"), "text": s(subtitle)}}]}


# Encabezado (copiado del Resumen para mantener el estilo)
_, hv = load(P1, "663353")
hv = copy.deepcopy(hv)
hv["name"] = "ev3dt00000000header0"
hv["position"].update({"x": 20, "y": 8, "width": 1500, "height": 90})
hv["visual"]["objects"]["general"][0]["properties"]["paragraphs"] = [
    {"textRuns": [{"value": "Detalle de género", "textStyle": {"fontSize": "22pt", "color": "#0B0B0B", "fontWeight": "bold"}}]},
    {"textRuns": [{"value": "Usuario: ", "textStyle": {"fontSize": "11pt", "color": "#52514E", "fontWeight": "bold"}},
                  {"value": "Contenidos, Adquisición y Marketing   ·   ", "textStyle": {"fontSize": "11pt", "color": "#52514E"}},
                  {"value": "Nivel 4: ¿Conviene adquirir o promocionar este género? Nota, % estrella, ROI e idiomas frente al catálogo",
                   "textStyle": {"fontSize": "11pt", "color": "#0B0B0B"}}]},
    {"textRuns": [{"value": "Se llega con clic derecho en un género → Obtener detalles. Respeta los filtros de la página de origen.",
                   "textStyle": {"fontSize": "10pt", "color": "#1A4F91", "fontStyle": "italic"}}]}]
os.makedirs(os.path.join(P7DIR, "visuals", hv["name"]))
save(os.path.join(P7DIR, "visuals", hv["name"], "visual.json"), hv)

# Botón volver (copia el estilo del botón «Limpiar filtros»)
_, bv = load(P1, "f00b7b")
bv = copy.deepcopy(bv)
bv["name"] = "ev3dt00000000volver0"
bv["position"].update({"x": 1700, "y": 22, "width": 200, "height": 48})
for t in bv["visual"]["objects"]["text"]:
    if "text" in t["properties"]:
        t["properties"]["text"] = s("← Volver")
bv["visual"]["visualContainerObjects"]["visualLink"] = [
    {"properties": {"show": lit("true"), "type": s("Back")}}]
os.makedirs(os.path.join(P7DIR, "visuals", bv["name"]))
save(os.path.join(P7DIR, "visuals", bv["name"], "visual.json"), bv)

# KPIs con comparación contra el catálogo
DT_KPIS = [("Género Seleccionado", "Género analizado", "Dt Ctx Títulos"),
           ("Calificación Promedio", "Calificación promedio", "Dt Ctx Calificación"),
           ("% Contenidos Estrella", "% contenidos estrella", "Dt Ctx Estrella"),
           ("ROI Mediano", "ROI mediano (películas)", "Dt Ctx ROI"),
           ("% Contenido No Inglés", "% en idioma distinto del inglés", "Dt Ctx No Inglés")]
for i, (m, label, ctx) in enumerate(DT_KPIS):
    new_visual(f"ev3dt0000000000kpi{i}", 20 + i * 379, 110, 364, 130, {
        "visualType": "cardVisual",
        "query": {"queryState": {"Data": {"projections": [proj(meas("_Medidas", m), label)]}}},
        "visualContainerObjects": {
            "title": [{"properties": {"show": lit("false")}}],
            "subTitle": [{"properties": {"show": lit("true"), "text": {"expr": meas("_Medidas", ctx)}}}]},
        "drillFilterOtherVisuals": True})

# ¿Crece el género?
new_visual("ev3dt00000000anio000", 20, 260, 925, 390, {
    "visualType": "clusteredColumnChart",
    "query": {"queryState": {
        "Category": {"projections": [proj(col("Calendario", "Año"), "Año de estreno")]},
        "Series": {"projections": [proj(col("Contenido", "tipo"), "Tipo")]},
        "Y": {"projections": [proj(meas("_Medidas", "Total Contenidos"), "Títulos")]}}},
    "objects": {"legend": [{"properties": {"show": lit("true"), "position": s("Top")}}],
                "valueAxis": [{"properties": {"start": lit("0D")}}]},
    "visualContainerObjects": titles("¿Crece el género? Títulos por año de estreno",
                                     "N.º de títulos del género por año y tipo. El catálogo total es constante: 1.000 películas y 1.000 series por año"),
    "drillFilterOtherVisuals": True})

# ¿En qué idiomas?
new_visual("ev3dt00000000idioma0", 975, 260, 925, 390, {
    "visualType": "clusteredBarChart",
    "query": bar_query(col("dim_Idioma", "idioma"), "Idioma",
                       meas("_Medidas", "Participación en Catálogo"), "% de títulos del género"),
    "objects": {"labels": [{"properties": {"show": lit("true")}}],
                "valueAxis": [{"properties": {"start": lit("0D")}}]},
    "visualContainerObjects": titles("¿En qué idiomas se produce? % de títulos del género por idioma",
                                     "Top 10 idiomas originales. Señala de qué mercados adquirir"),
    "drillFilterOtherVisuals": True},
    filters=[topn_filter("dim_Idioma", "idioma", "Total Contenidos", exclude=None)])

# ¿Qué títulos promocionar?
new_visual("ev3dt00000000titulos", 20, 670, 925, 390, {
    "visualType": "tableEx",
    "query": {"queryState": {"Values": {"projections": [
        proj(col("Contenido", "title"), "Título"), proj(col("Contenido", "tipo"), "Tipo"),
        proj(col("Contenido", "anio_estreno"), "Año"),
        proj(meas("_Medidas", "Valoración Ponderada"), "Nota ponderada"),
        proj(meas("_Medidas", "Popularidad Mediana"), "Popularidad")]}},
        "sortDefinition": {"sort": [{"field": meas("_Medidas", "Valoración Ponderada"), "direction": "Descending"}],
                           "isDefaultSort": True}},
    "objects": {"total": [{"properties": {"totals": lit("false")}}]},
    "visualContainerObjects": titles("¿Qué títulos promocionar? Top 10 por nota ponderada",
                                     "Valoración bayesiana (m = 200 votos): evita títulos con pocos votos"),
    "drillFilterOtherVisuals": True},
    filters=[topn_filter("Contenido", "title", "Valoración Ponderada", exclude=None)])

# ¿Con qué presupuesto rinde?
new_visual("ev3dt00000000tramo00", 975, 670, 925, 390, {
    "visualType": "clusteredColumnChart",
    "query": {"queryState": {
        "Category": {"projections": [proj(col("Contenido", "tramo_presupuesto"), "Tramo de presupuesto")]},
        "Y": {"projections": [proj(meas("_Medidas", "ROI Mediano"), "ROI mediano")]}},
        "sortDefinition": {"sort": [{"field": col("Contenido", "tramo_presupuesto"), "direction": "Ascending"}],
                           "isDefaultSort": True}},
    "objects": {"labels": [{"properties": {"show": lit("true")}}],
                "valueAxis": [{"properties": {"start": lit("0D")}}]},
    "visualContainerObjects": titles("¿Con qué presupuesto rinde? ROI mediano por tramo",
                                     "Sólo películas con presupuesto e ingresos ≥ USD 10.000. ROI 1x = recupera la inversión"),
    "drillFilterOtherVisuals": True})

# Registrar la página (al final, oculta en la navegación por pestañas no es necesario: es de obtención de detalles)
pj = os.path.join(PAGES, "pages.json")
meta = json.load(open(pj, encoding="utf-8"))
if P7 not in meta["pageOrder"]:
    meta["pageOrder"].append(P7)
meta["activePageName"] = P1
save(pj, meta)
print("Informe actualizado")

# Precisión del hallazgo de Animación en la página Hallazgos
p, v = load("p06hallazgos00000000", "c5024d")
for par in v["visual"]["objects"]["general"][0]["properties"]["paragraphs"]:
    for r in par["textRuns"]:
        r["value"] = r["value"].replace("Animación es el único género popular y bien evaluado en películas",
                                        "Animación es el único género de películas en el top 3 de popularidad y de nota")
save(p, v)
