# StreamView Analytics · Evaluación 3: diseñar el análisis y evaluar críticamente el dashboard

Proyecto de la **Evaluación 3** de **ADY1104 Visualización de Datos** (Duoc UC, Escuela de Informática y Telecomunicaciones). Continúa el caso de la Evaluación 2 (carpeta raíz del repositorio) con el mismo dataset: el catálogo de **31.991 películas y series (2010–2025)** de StreamView, una plataforma de streaming latinoamericana.

**Equipo:** Ricardo Illanes · Marvin Francisconi
**Docente:** Pablo Espinoza · **Sección:** 001V

---

## Entregables

| Entregable | Archivo |
| ---------- | ------- |
| Informe ejecutivo | `docs/Informe_Ejecutivo_StreamView_EV3.pdf` (editable: `.docx`) |
| Presentación | `docs/Presentacion_StreamView_EV3.pdf` (editable con notas del orador: `.pptx`) |
| Dashboard interactivo | `dashboard/StreamView_EV3.pbip` (Power BI) |
| Carpeta del proyecto | esta carpeta: datos, notebook, código, imágenes y este README |

El informe y la presentación siguen el mismo orden: problema, datos, preguntas de análisis (árbol), gráficos y hallazgos, por qué cada gráfico, dashboard, evaluación crítica y recomendaciones.

## Abrir el dashboard

1. Instala **Power BI Desktop** (gratis, en Microsoft Store).
2. Abre **`dashboard/StreamView_EV3.pbip`**. Las carpetas `StreamView_EV3.Report` y `StreamView_EV3.SemanticModel` deben estar al lado del archivo; no lo abras desde dentro de un .zip.
3. El modelo trae los datos en caché, así que se ve de inmediato.
4. Para recargar desde los CSV: **Inicio → Transformar datos → Editar parámetros → RutaDatos**, escribe la ruta de la carpeta `data\raw\` de esta carpeta, terminada en `\`, y luego **Actualizar**.

En Power BI Desktop los botones se usan con **Ctrl + clic**. La página **Detalle de género** se abre con **clic derecho en un género → Obtener detalles**.

## Estructura

```
Evaluacion_3/
├── README.md
├── requirements.txt               ← librerías de Python
├── data/
│   ├── raw/                       ← los 2 CSV originales del caso (sin modificar)
│   └── processed/                 ← KPIs de referencia calculados en Python
├── notebooks/
│   └── 01_EDA_StreamView.ipynb    ← análisis exploratorio y calidad de datos
├── src/
│   ├── powerquery/                ← código M de las 10 consultas
│   ├── dax/                       ← tablas calculadas y medidas DAX (incluye las de la EV3)
│   ├── eda_streamview.py          ← mismas reglas que Power Query, en Python
│   └── ev3_graficos.py            ← árbol de preguntas y gráficos del informe
├── dashboard/                     ← proyecto Power BI (PBIP) y tema de colores
├── images/                        ← gráficos del informe
└── docs/                          ← informe y presentación
```

## Volver a ejecutar

```
pip install -r requirements.txt
python src/eda_streamview.py     # valida los KPIs con las mismas reglas de Power Query
python src/ev3_graficos.py       # regenera images/ev3_*.png
```

## Qué cambió respecto de la Evaluación 2

| Criterio de la clase | Cambio |
| -------------------- | ------ |
| Design Thinking | Cada página indica su **usuario** y la **pregunta del árbol** que responde (nivel 1 a 5) |
| Information Scent | Los **títulos son conclusiones** verificables con el propio gráfico; el subtítulo explica la métrica |
| Exceso de información | El Resumen pasa de 10 a **5 KPIs** |
| Contexto insuficiente | Cada KPI muestra una comparación, por ejemplo «2025: 57,9 % (+4,1 pp vs 2010)» |
| Elegir bien el gráfico | Se reemplazan el área apilada (volumen constante) y el treemap de 22 géneros por **barras ordenadas** |
| Comparar con tasas | Géneros, países e idiomas se comparan en **% del catálogo**, no en conteos |
| Progressive Disclosure | Nueva página **Detalle de género** (obtención de detalles) con KPIs frente al catálogo |
| Escala truncada | Todas las barras parten en cero; la línea de calificación, que no parte en cero, lo advierte |
| Legibilidad y color | Paleta apta para daltonismo (base Okabe-Ito, sin par verde/rojo) |

Las medidas nuevas están en `src/dax/02_medidas.dax`, carpetas *08 Contexto EV3* y *09 Detalle de género*.

## Herramientas

Power BI Desktop (Power Query M, DAX, PBIP/TMDL) · Python 3 (pandas, matplotlib, Jupyter) · Visual Studio Code · GitHub
