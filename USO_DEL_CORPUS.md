# Uso del corpus

Responde qué quipus se usaron, cómo se filtraron y qué evidencias se obtuvieron.

## Qué se usó

- **Corpus:** Open Quipu Research Database, edición **Small** (`small/cords.csv`), commit `00f56d77fd021ead55177dd046c34340638c2609`. Licencia MIT. Se basa en Open Khipu Repository 2.1.0 (DOI 10.5281/zenodo.18025748) y usa la selección curada por Alejo Rojas para Ecosistema del Quipu.
- **Inventario:** `medium/quipus.csv` del mismo repositorio, solo para nombre, museo y procedencia.
- **Colores:** `large/csv/okr_ascher_color_dc.csv`, la tabla de códigos de color de Ascher, para pintar las figuras.
- **Modelo:** ficha publicada `QU1001` del Quipu de Huánuco, de Alejo Rojas ([sitio de la Hackatón Global del Quipu](https://hackatonquipu.com/bases#ficha-huanuco)): `recursos/huanuco/cords.csv` y `model_group_spacing.csv`.
- **Campos:** `recorded_order`, `total_value`, `color_pattern`, `okr_group_id`. Solo cuerdas de nivel 1.

## Cómo se filtró

1. Cada ficha es un código `okr_id` dentro de su `quipu_id`. Se filtra por los dos porque un mismo quipu QU puede contener varios códigos KH.
2. Las cuerdas se ordenan por `recorded_order` y `cord_id`, como en las consultas de ejemplo de la guía del corpus.
3. Una ficha es evaluable si todas sus cuerdas de nivel 1 tienen valor y tiene seis grupos o más (lo mínimo que pide repartir en seis o siete tramos).

| Paso | Fichas KH | Quipus QU |
|---|---|---|
| Edición Small | 587 | 582 |
| Valores de nivel 1 completos | 110 | |
| Evaluables | 29 | |
| Excluidas: valores faltantes | 477 | |
| Excluidas: menos de seis grupos | 81 | |

Ninguna ficha se descartó por su resultado.

## Qué se obtuvo

- **Evaluables (29):** distancias `d` entre 0,054 y 1,58; siete con `p ≤ 0,05`.
- **Cercanas y significativas a la vez:** KH0482 (UR246), KH0175 (AS159), KH0007 (AS006).
- **Significativas, más lejanas:** KH0234 (AS214), KH0494 (UR258), KH0343 (UR107), KH0191 (AS174).
- **Cercanas, no significativas:** KH0156 (d = 0,054, p = 0,124) y KH0112 (d = 0,097, p = 0,348).
- **Evidencia por ficha:** `results/evidencia_top6.csv` trae, para cada tramo, las cuerdas que lo forman, su suma, su proporción y sus códigos de color.

## Qué no se pudo evaluar

- **477 fichas con valores faltantes** (cuerdas sin nudos o con contribución inválida). Un campo vacío no es un cero, así que la regla no las toca.
- **81 fichas con menos de seis grupos de espaciado.**
- KH0304 (Puruchuco), la ficha de ejemplo de la guía del corpus, queda en el primer grupo: de sus 32 cuerdas de nivel 1, 14 no tienen valor usable.
- Las cuerdas subsidiarias (nivel 2 en adelante) y las distancias en centímetros no entraron en la regla.
