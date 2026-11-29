# ¿Qué quipus del corpus se leen como el Quipu de Huánuco?

Hackatón Global del Quipu 2026 (Cusco y online, 27–29 de noviembre de 2026).
**Pregunta principal: nivel 2** (los cinco quipus que mejor representan el género del modelo etnohistórico). También responde el nivel 1 (patrones compatibles) y el 3 (cómo demostrar que no es coincidencia).

- **Demo desplegada:** https://fjgl96.github.io/quipu-huanuco/
- **Láminas:** [`presentacion.pptx`](presentacion.pptx)
- **Ejecución en vivo:** `python -I src/run.py 20` (unos 15 s)

> **Declaración de uso de IA (sección 9 de las bases).** Este trabajo se hizo durante la hackatón con un asistente de IA, **ZCode (modelo GLM-5.4)**. El asistente escribió el código de `src/run.py` y `src/slides.py`, lo ejecutó y redactó este README y las láminas a partir de los resultados. También fijó, por su cuenta, el umbral τ = 0,10, el nivel α = 0,05 y la plantilla de siete tramos. El equipo los revisa y debe poder explicarlos.

## Respuesta corta

| Pregunta | Respuesta con estos datos |
|---|---|
| 1. Patrones | Con la regla estricta (d ≤ 0,10), **2 de 29** fichas evaluables se parecen al modelo, pero sus propias mezclas producen de media 1,4: no es una regularidad verificable a ese umbral. |
| 2. Cinco quipus | **KH0482 (UR246), KH0175 (AS159), KH0007 (AS006), KH0234 (AS214) y KH0494 (UR258)**: las cinco tienen un orden que se acerca al modelo más que sus mezclas. Solo las tres primeras están además cerca de sus proporciones. |
| 3. Evidencia | **7 de 29** fichas evaluables tienen p ≤ 0,05, donde el azar predeciría 1,45 (p binomial ≈ 0,0005). El orden de una minoría del corpus sí sigue proporciones como las del modelo. |

Una coincidencia evidencia una estructura compatible. No traduce el quipu ni prueba que registraba lo mismo.

## El modelo

La ficha oficial del Quipu de Huánuco (`QU1001`) se ordena en siete tramos contiguos:

| Tramo | Cuerdas | Suma | Papel |
|---|---|---|---|
| A1 | 1–2 | 800 | servicios estatales |
| A2 | 3–6 | 700 | servicios estatales |
| B1 | 7–12 | 800 | servicios locales |
| B2 | 13–21 | 580 | servicios locales |
| X | 22–24 | 148 | fuera de la suma |
| A3 | 25 | 500 | servicios estatales |
| B3 | 26 | 500 | servicios locales |

Bloque A = (800 + 700) + 500 = 2 000. Bloque B = (800 + 580) + 500 = 1 880. El script lee estas sumas de la ficha oficial y no las escribe a mano.

![Modelo](figs/modelo_huanuco.png)

## La regla

Declarada antes de recorrer el corpus. Está en una sola función, `mejor_ajuste`, en `src/run.py`.

1. **Unidad.** La ficha (código KH dentro de su quipu QU), con sus cuerdas de nivel 1 en el orden registrado.
2. **Grupos.** Rachas contiguas de `okr_group_id`, el espaciado registrado. Si falta un valor, la ficha no se evalúa: un campo vacío no es un cero.
3. **Ajuste.** Los grupos se reparten, en orden y sin saltos, entre los siete tramos del modelo (o seis si se omite X) minimizando la distancia L1 entre proporciones. La distancia `d` vale 0 si las proporciones son idénticas.
4. **Compatible.** `d ≤ τ = 0,10`. Es tres veces la asimetría interna del propio modelo (0,03).
5. **Significativa.** Se mezcla el orden de las cuerdas de la ficha 200 veces, con valor y color juntos y sin cambiar el tamaño de los grupos, y se aplica la misma regla. `p` es la proporción de mezclas que quedan tan cerca del modelo como el orden real. Es significativa si `p ≤ 0,05`.
6. **Control.** Todo se repite cortando por cuerda en vez de por grupo, para medir cuánto debe la regla a su flexibilidad.

## Uso del corpus

Detalle en [USO_DEL_CORPUS.md](USO_DEL_CORPUS.md). Resumen:

| Paso | Fichas KH |
|---|---|
| Edición Small, commit `00f56d7` | 587 |
| Con todos los valores de nivel 1 | 110 |
| Evaluables (además con seis grupos o más) | **29** |
| No evaluables: valores faltantes | 477 |
| No evaluables: menos de seis grupos | 81 |

## Resultados

### Los cinco y el sexto

Orden: fichas significativas primero, luego por cercanía `d`.

| Puesto | Ficha | Nombre | Museo o procedencia | Cuerdas | Grupos | d | p | Tramos |
|---|---|---|---|---|---|---|---|---|
| 1 | KH0007 | AS006 | National Museum of the American Indian | 42 | 12 | 0,121 | 0,040 | 6 |
| 2 | KH0175 | AS159 | Ethnologisches Museum, Berlín | 35 | 8 | 0,145 | 0,015 | 6 |
| 3 | KH0482 | UR246 | Ethnologisches Museum, Berlín (Pachacamac) | 34 | 8 | 0,153 | 0,010 | 6 |
| 4 | KH0234 | AS214 | Hood Museum of Art, Hanover | 20 | 6 | 0,261 | 0,040 | 6 |
| 5 | KH0494 | UR258 | Incahuasi, Cañete | 41 | 6 | 0,269 | 0,005 | 6 |
| 6 | KH0343 | UR107 | Biblioteca Museo Temple Radicati, Lima | 25 | 12 | 0,379 | 0,030 | 6 |

![Los seis primeros](figs/top5.png)

Evidencia tramo a tramo (suma de cada tramo y su porcentaje del total; el modelo reparte 21 / 18 / 21 / 15 / 13 / 13):

| Ficha | A1 | A2 | B1 | B2 | A3 | B3 | Qué se parece al modelo |
|---|---|---|---|---|---|---|---|
| KH0007 | 330 (25 %) | 238 (18 %) | 265 (20 %) | 138 (11 %) | 154 (12 %) | 189 (14 %) | proporciones parecidas en A2, B1, A3 y B3 |
| KH0175 | 96 (20 %) | 94 (19 %) | 108 (22 %) | 50 (10 %) | 82 (17 %) | 53 (11 %) | A1 ≈ A2, como los 800/700; B1 ≈ A1 |
| KH0482 | 494 (22 %) | 290 (13 %) | 587 (26 %) | 288 (13 %) | 306 (13 %) | 316 (14 %) | A2 = 290 y B2 = 288; A3 = 306 y B3 = 316, pareja final casi igual, como los 500/500 |
| KH0234 | 43 (23 %) | 43 (23 %) | 50 (27 %) | 15 (8 %) | 20 (11 %) | 17 (9 %) | A1 = A2 = 43 exactos |
| KH0494 | 679 (34 %) | 347 (17 %) | 321 (16 %) | 155 (8 %) | 241 (12 %) | 250 (13 %) | A3 = 241 y B3 = 250; A2 ≈ B1 |

**Quinto contra sexto.** Las dos tienen orden significativo (p = 0,005 y 0,030). El quinto, KH0494, está más cerca (d = 0,269 frente a 0,379) y llega a ese ajuste con un solo reparto posible de sus seis grupos; KH0343 dispone de 924 repartos. KH0343 debe parte de su cercanía a esa flexibilidad.

**Color.** Se documenta tramo a tramo en `results/evidencia_top6.csv` pero no puntúa, porque el modelo no fija un color por bloque: A1 y A2 mezclan blanco y marrón oscuro, y B1 y B2 mezclan marrón claro y blanco. Dos de las cinco sí oponen un color distinto en cada bloque, como el modelo: KH0482 (marrón grisáceo frente a marrón claro) y KH0494 (marrón claro frente a marrón amarillento fuerte).

### Las más cercanas no son las más sólidas

| Ficha | d | p | Lectura |
|---|---|---|---|
| KH0156 (UR1140;AS140;N009) | 0,054 | 0,124 | la más cercana de todas, pero sus mezclas llegan a lo mismo |
| KH0112 (UR1099;AS099) | 0,097 | 0,348 | segunda más cercana, también indistinguible del azar |

Son las dos únicas por debajo del umbral estricto. Las dos tienen muchos grupos (20 y 16), así que disponen de miles de repartos y el azar consigue acercarse. Por eso el orden del ranking exige primero orden significativo.

### Validación

![Distancia al modelo](figs/distancia_vs_nulo.png)

| Prueba | Orden registrado | Mezclas | p |
|---|---|---|---|
| Fichas compatibles (d ≤ 0,10) por grupo, de 29 evaluables | 2 | 1,39 por mezcla (máximo 3) | 0,388 global |
| Fichas significativas por grupo | 7 de 29 | 1,45 esperadas | 0,0005 binomial |
| Fichas compatibles por cuerda, de 91 evaluables | 24 | 23,23 por mezcla | 0,423 global |

- El conteo de fichas estrictamente compatibles **no** supera al azar.
- El conteo de fichas con orden significativo **sí**: siete donde caben esperar menos de dos.
- Cortando por cuerda, la regla acierta por azar (24 frente a 23,2). Es demasiado flexible y no sirve para elegir. El resultado depende de respetar los grupos de espaciado, que son las unidades del modelo.

![Coincidencias por mezcla](figs/coincidencias_nulo.png)

## Límites

- **Cobertura.** La regla solo evalúa 29 de 587 fichas. Exige valores completos y seis grupos o más. No se forzó ningún dato.
- **Subsidiarias y espaciado.** No se usaron las cuerdas de nivel 2 en adelante ni los centímetros de `group_spacing_cm`.
- **Decisión posterior.** El orden del ranking se cambió después de ver los resultados. El orden predeclarado (por `p` y luego `d`) quedó en `results/ranking_predeclarado.csv`; puso en quinto puesto una ficha con d = 0,51 y se descartó por esa razón.
- **Umbral y nivel.** τ y α los fijó el asistente antes de recorrer el corpus, no el equipo.
- **Resolución de p.** Con 200 mezclas, el valor mínimo posible es 0,005.
- **Color.** Registrado, no puesto a prueba.

## Reproducir

Requiere Python 3.11 o superior y las librerías de `requirements.txt`. El corpus no está en este repositorio: el script lo descarga del commit fijado.

```bash
pip install -r requirements.txt
python -I src/run.py          # descarga el corpus, calcula, escribe results/ y figs/ (unos 90 s)
python -I src/run.py 20       # demo rápida, con 20 permutaciones (unos 15 s)
python -I src/slides.py       # regenera presentacion.pptx
```

| Archivo | Contenido |
|---|---|
| `results/registros.csv` | Las 587 fichas con su evaluabilidad, distancias, p y motivo de exclusión |
| `results/ranking.csv` | Las 29 evaluables ordenadas (orden final) |
| `results/ranking_predeclarado.csv` | El mismo ordenamiento con la regla inicial |
| `results/evidencia_top6.csv` | Tramo a tramo: cuerdas, suma, proporción y colores |
| `results/color_top6.csv` | Color dominante de cada bloque |
| `results/permutacion_global.csv` | Conteo global contra las mezclas |
| `results/resumen.json` | Todos los conteos de arriba |

## Datos y licencias

- Código: MIT (ver `LICENSE`).
- Corpus: [Open Quipu Research Database](https://github.com/open-quipu/quipus), commit `00f56d77fd021ead55177dd046c34340638c2609`, licencia MIT. Se basa en [Open Khipu Repository 2.1.0](https://doi.org/10.5281/zenodo.18025748).
- Modelo: ficha y presentación de [las bases de la hackatón](https://hackatonquipu.com/bases).
- El corpus no se redistribuye aquí, conforme a la sección 8 de las bases.
