"""Genera presentacion.pptx a partir de results/ y figs/. Uso:  python -I src/slides.py"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FUENTE = "Calibri"
TINTA = RGBColor(59, 47, 37)
SUBTITULO = RGBColor(107, 98, 89)
TEXTO = RGBColor(45, 45, 45)


def nueva_presentacion():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    return prs


def lamina(prs, titulo: str, subtitulo: str = ""):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    r = s.shapes.add_textbox(Inches(0.5), Inches(0.25), Inches(12.3), Inches(0.7)).text_frame.paragraphs[0].add_run()
    r.text, r.font.size, r.font.bold, r.font.name = titulo, Pt(30), True, FUENTE
    r.font.color.rgb = TINTA
    if subtitulo:
        r2 = s.shapes.add_textbox(Inches(0.5), Inches(0.95), Inches(12.3), Inches(0.5)).text_frame.paragraphs[0].add_run()
        r2.text, r2.font.size, r2.font.name = subtitulo, Pt(14), FUENTE
        r2.font.color.rgb = SUBTITULO
    return s


def vinetas(s, elementos, izquierda=0.6, arriba=1.6, ancho=12.1, alto=5.4, tamano=18):
    marco = s.shapes.add_textbox(Inches(izquierda), Inches(arriba), Inches(ancho), Inches(alto)).text_frame
    marco.word_wrap = True
    for i, elemento in enumerate(elementos):
        p = marco.paragraphs[0] if i == 0 else marco.add_paragraph()
        negrita, _, resto = elemento.partition("|")
        for texto, es_negrita in ((negrita.strip() + (" " if resto else ""), bool(resto)), (resto.strip(), False)):
            if not texto:
                continue
            run = p.add_run()
            run.text, run.font.bold, run.font.size, run.font.name = texto, es_negrita, Pt(tamano), FUENTE
            run.font.color.rgb = TEXTO
        p.space_after = Pt(10)
    return marco


def tabla(s, df: pd.DataFrame, izquierda=0.6, arriba=1.6, ancho=12.1, alto=3.2, tamano=12):
    forma = s.shapes.add_table(len(df) + 1, len(df.columns), Inches(izquierda), Inches(arriba),
                               Inches(ancho), Inches(alto)).table
    for j, col in enumerate(df.columns):
        forma.cell(0, j).text = str(col)
    for i, fila in enumerate(df.itertuples(index=False), start=1):
        for j, valor in enumerate(fila):
            forma.cell(i, j).text = str(valor)
    for i in range(len(df) + 1):
        for j in range(len(df.columns)):
            for p in forma.cell(i, j).text_frame.paragraphs:
                for r in p.runs:
                    r.font.size, r.font.name = Pt(tamano), FUENTE
                    r.font.bold = i == 0
    return forma


def imagen(s, ruta: Path, izquierda, arriba, ancho_max, alto_max):
    with Image.open(ruta) as im:
        an, al = im.size
    escala = min(ancho_max / an, alto_max / al)
    s.shapes.add_picture(str(ruta), Inches(izquierda), Inches(arriba), Inches(an * escala), Inches(al * escala))


def main():
    res = json.loads((ROOT / "results" / "resumen.json").read_text(encoding="utf-8"))
    ranking = pd.read_csv(ROOT / "results" / "ranking.csv", encoding="utf-8-sig")
    registros = pd.read_csv(ROOT / "results" / "registros.csv", encoding="utf-8-sig")
    evid = pd.read_csv(ROOT / "results" / "evidencia_top6.csv", encoding="utf-8-sig")
    colores = pd.read_csv(ROOT / "results" / "color_top6.csv", encoding="utf-8-sig").set_index("puesto")
    glob = pd.read_csv(ROOT / "results" / "permutacion_global.csv", encoding="utf-8-sig").set_index("nivel")
    g, c, kperm = res["grupo"], res["cuerda"], res["permutaciones"]
    top5, sexto = ranking.head(5), (ranking.iloc[5] if len(ranking) > 5 else None)
    n_sig = int(top5.significativa.sum())
    sumas, grupos = res["modelo_sumas"], res["modelo_grupos"]
    bloque_a = sum(v for v, e in zip(sumas, grupos) if e in (1, 2, 6))
    bloque_b = sum(v for v, e in zip(sumas, grupos) if e in (3, 4, 7))
    gl, cl = glob.loc["grupo"], glob.loc["cuerda"]

    prs = nueva_presentacion()

    s = lamina(prs, "¿Qué quipus del corpus se leen como el Quipu de Huánuco?",
               "Hackatón Global del Quipu 2026 · pregunta principal: nivel 2 (cinco quipus) · también niveles 1 y 3")
    vinetas(s, [
        "Regla|declarada antes de recorrer el corpus y aplicada igual al orden registrado y a mezclas de ese orden.",
        f"Respuesta corta|solo {g['evaluables']} de {g['fichas_kh']} fichas se pueden evaluar con la regla. "
        f"{g['significativas_p05']} tienen un orden que se acerca al modelo más que sus propias mezclas (el azar predeciría {g['esperadas_por_azar']:.1f}); "
        f"las {g['compatibles']} que quedan bajo el umbral estricto no destacan del azar.",
        "Alcance|una coincidencia evidencia una estructura compatible; no traduce el quipu ni prueba que registraba lo mismo.",
    ], tamano=20)

    s = lamina(prs, "El modelo: el Quipu de Huánuco (1549)",
               "Ficha oficial QU1001: 26 cuerdas colgantes y 2 subsidiarias, en el orden registrado")
    imagen(s, ROOT / "figs" / "modelo_huanuco.png", 0.5, 1.45, 12.3, 2.9)
    vinetas(s, [
        f"Bloque A, servicios estatales|(800 + 700) + 500 = {bloque_a:g}.",
        f"Bloque B, servicios locales|(800 + 580) + 500 = {bloque_b:g}. No es simétrico: el segundo tramo local suma 580, no 700.",
        "Tramo X|(68 + 40 + 40) queda fuera de la suma. En el objeto A y B se intercalan: A1 A2 B1 B2 X A3 B3.",
    ], arriba=4.45, alto=2.8, tamano=17)

    s = lamina(prs, "La regla, declarada antes de recorrer el corpus")
    vinetas(s, [
        "Unidad|la ficha (código KH dentro de su quipu QU), con sus cuerdas de nivel 1 en el orden registrado.",
        "Grupos|rachas contiguas de okr_group_id (el espaciado registrado). Un campo vacío no es cero: si falta un valor, la ficha no se evalúa.",
        "Ajuste|se reparten los grupos, en orden y sin saltos, entre los 7 tramos del modelo (o 6 si se omite X) minimizando la distancia L1 entre proporciones.",
        f"Compatible|distancia d ≤ {res['tau']}. El umbral es tres veces la asimetría interna del propio modelo (0,03).",
        f"Significativa|ficha con p ≤ {res.get('alfa', 0.05)}: menos del 5 % de sus mezclas quedan tan cerca del modelo como su orden real.",
        "Orden de los cinco|fichas significativas primero y luego por cercanía d. El orden predeclarado (por p y luego d) se cambió al ver que premiaba fichas lejanas; ambos están en el README.",
        f"Validación|{kperm} mezclas del orden de las cuerdas por ficha (valor y color juntos, tamaño de grupo intacto); p = mezclas que quedan tan cerca o más.",
        "Control|se repite todo cortando por cuerda en vez de por grupo, para medir cuánto debe la regla a su flexibilidad.",
    ], tamano=17)

    s = lamina(prs, "Uso del corpus", f"Open Quipu, edición Small (commit {res['commit'][:7]}), cuerdas de nivel 1")
    vinetas(s, [
        f"Partida|{g['fichas_kh']} fichas KH ({g['quipus_qu']} quipus QU) y {int(registros.n_cuerdas.sum())} cuerdas de nivel 1.",
        f"Filtro|{g['valores_completos']} fichas tienen todos los valores de nivel 1; {g['evaluables']} tienen además seis grupos o más, que es lo mínimo que pide la regla.",
        "No evaluables por grupos|" + " · ".join(f"{v} por {k}" for k, v in g["no_evaluables_motivo"].items()) + ".",
        "Sin forzar datos|KH0304 (Puruchuco), el ejemplo de la guía, queda fuera porque tiene valores faltantes.",
        "Campos usados|orden, valor, grupo y color. No se usaron subsidiarias ni el espaciado en centímetros.",
    ], tamano=17)

    s = lamina(prs, "Resultado: los cinco quipus más cercanos al modelo",
               "Fichas con orden significativo (p ≤ 0,05) primero, y luego por distancia d")
    t = top5[["puesto", "okr_id", "quipu_id", "alias", "n_cuerdas", "n_grupos", "d_grupo", "p_grupo", "k_grupo"]].copy()
    t.columns = ["Puesto", "Ficha", "Quipu", "Nombre", "Cuerdas", "Grupos", "d", "p", "Tramos"]
    t["d"], t["p"] = t["d"].map(lambda x: f"{x:.3f}"), t["p"].map(lambda x: f"{x:.3f}")
    t["Tramos"], t["Nombre"] = t["Tramos"].astype(int), t["Nombre"].fillna("").str.slice(0, 22)
    tabla(s, t, arriba=1.5, alto=2.2)
    imagen(s, ROOT / "figs" / "top5.png", 0.5, 3.8, 12.3, 3.5)

    if sexto is not None:
        s = lamina(prs, "¿Por qué el quinto y no el sexto?", "Los dos cortados por grupos de espaciado: evidencia tramo a tramo")
        filas = []
        for puesto in (5, 6):
            for f in evid[evid.puesto == puesto].itertuples():
                filas.append({"Puesto": puesto, "Tramo": f.tramo, "Cuerdas": f"{int(f.cuerdas_de)}–{int(f.cuerdas_a)}",
                              "Suma": f"{f.suma:g}", "%": f"{100 * f.proporcion:.0f}", "Modelo %": f"{100 * f.modelo:.0f}",
                              "Colores": str(f.colores)[:44]})
        tabla(s, pd.DataFrame(filas), arriba=1.5, alto=4.5, tamano=11)
        q5 = top5.iloc[4]
        if bool(q5.significativa) and bool(sexto.significativa):
            por_que = (f"Las dos tienen orden significativo (p = {q5.p_grupo:.3f} y {sexto.p_grupo:.3f}). "
                       f"El quinto está más cerca del modelo (d = {q5.d_grupo:.3f} frente a {sexto.d_grupo:.3f}) "
                       f"y con menos repartos posibles que lo logren: {int(q5.opciones)} frente a {int(sexto.opciones)}.")
        elif bool(q5.significativa):
            por_que = (f"El quinto tiene orden significativo (p = {q5.p_grupo:.3f}); el sexto no (p = {sexto.p_grupo:.3f}), "
                       f"aunque esté a la distancia d = {sexto.d_grupo:.3f} frente a {q5.d_grupo:.3f}.")
        else:
            por_que = f"Ninguna de las dos tiene orden significativo (p = {q5.p_grupo:.3f} y {sexto.p_grupo:.3f}); las ordena d."
        c5, c6 = colores.loc[5], colores.loc[6]
        vinetas(s, [por_que + f" Acento de color A/B en el quinto: {c5.acento_A_estatal}/{c5.acento_B_local}; en el sexto: {c6.acento_A_estatal}/{c6.acento_B_local}. "
                    "Ninguna de las dos fichas tiene valores faltantes."],
               arriba=6.15, alto=1.2, tamano=14)

    s = lamina(prs, "Validación: ¿el orden registrado destaca sobre el azar?", f"{kperm} mezclas por ficha; semilla {res['semilla']}")
    imagen(s, ROOT / "figs" / "distancia_vs_nulo.png", 0.4, 1.5, 6.3, 3.9)
    imagen(s, ROOT / "figs" / "coincidencias_nulo.png", 6.7, 1.5, 6.3, 3.9)
    razon = cl.mezcla_media / max(gl.mezcla_media, 1e-9)
    vinetas(s, [
        f"Por grupos|{int(gl.compatibles_observadas)} fichas compatibles en el orden registrado, frente a una media de "
        f"{gl.mezcla_media:.1f} por mezcla global (máximo {int(gl.mezcla_max)}); p global = {gl.p_global:.3f}.",
        f"Por cuerdas|{int(cl.compatibles_observadas)} compatibles frente a {cl.mezcla_media:.1f} por mezcla (p global = {cl.p_global:.3f}): "
        + ("es tan flexible que acierta por azar, y por eso no sirve para elegir." if 0.5 < razon < 2.0 else
           f"genera {razon:.1f} veces más coincidencias que sus mezclas."),
        f"Por ficha|{g['significativas_p05']} de {g['evaluables']} fichas quedan con p ≤ 0,05; por azar cabría esperar {g['esperadas_por_azar']:.1f} "
        f"(p binomial = {g['p_binomial']:.4f}).",
    ], arriba=5.5, alto=1.9, tamano=15)

    s = lamina(prs, "Límites y siguientes pasos")
    vinetas(s, [
        "Cobertura|la regla exige valores completos y seis grupos o más, y excluye la mayor parte del corpus. No se forzó ningún dato.",
        "Transparencia|el orden del ranking se cambió después de ver los resultados; el orden predeclarado sigue publicado en results/.",
        "Significancia|con pocas fichas evaluables una d pequeña no basta: en el orden manda primero p y luego d.",
        "Color|se documenta tramo a tramo pero no puntúa: el modelo no fija un color por bloque (A1 y A2 mezclan W y KB; B1 y B2 mezclan AB y W).",
        "Siguiente|atender fichas incompletas marcando bloques incompletos; usar el espaciado en cm; contrastar los cinco con el Khipu Field Guide.",
    ], tamano=17)

    s = lamina(prs, "Declaración de uso de inteligencia artificial")
    vinetas(s, [
        "Herramienta|asistente de IA ZCode (modelo GLM-5.4), usado durante la hackatón.",
        "Qué hizo|escribió el código de src/run.py y src/slides.py, ejecutó el análisis y redactó README y láminas a partir de los resultados.",
        "Qué decidió|el umbral τ = 0,10 y la plantilla de 7 tramos los fijó el asistente, no el equipo. El equipo los revisa y los explica.",
        "Qué no verifica|la lectura con el objeto físico ni con la literatura primaria; eso corresponde al equipo.",
        "Control|todo se reproduce con un comando; reglas, supuestos y exclusiones están a la vista en el README.",
    ], tamano=17)

    prs.save(ROOT / "presentacion.pptx")
    print("ok ->", ROOT / "presentacion.pptx")


if __name__ == "__main__":
    main()
