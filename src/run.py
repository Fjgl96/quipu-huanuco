"""Busca en el corpus Open Quipu los quipus que se leen con la estructura del Quipu de Huánuco.

Regla (declarada antes de recorrer el corpus)
---------------------------------------------
El modelo de Huánuco (ficha QU1001) se ordena en 7 tramos contiguos:

    A1  A2  B1  B2   X   A3  B3  =  800, 700, 800, 580, (148), 500, 500

A = servicios estatales, B = servicios locales y X = el tramo "fuera de la suma".
Para cada ficha KH se toman sus cuerdas de nivel 1 en el orden registrado, se agrupan por
espaciado (okr_group_id) y se busca la mejor forma de repartir sus grupos, en orden, entre los
7 tramos (o 6 si se omite X). La distancia d es la suma de diferencias absolutas entre las
proporciones observadas y las del modelo (0 = idéntico, 2 = opuesto).

* "compatible":  d <= TAU.
* Validación: la misma regla se aplica a K_PERMUTACIONES mezclas del orden de las cuerdas de la
  misma ficha (valor y color viajan juntos; el tamaño de los grupos no cambia). p es la
  proporción de mezclas que quedan tan cerca del modelo o más que el orden real.

Como control de sensibilidad se repite todo cortando por cuerda en vez de por grupo.

Uso:  python -I src/run.py
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from collections import Counter
from math import comb
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "00f56d77fd021ead55177dd046c34340638c2609"
RAW = f"https://raw.githubusercontent.com/open-quipu/quipus/{COMMIT}"
FILES = {
    "small_cords": f"{RAW}/small/cords.csv",
    "medium_quipus": f"{RAW}/medium/quipus.csv",
    "color_dc": f"{RAW}/large/csv/okr_ascher_color_dc.csv",
    "huanuco_cords": "https://hackatonquipu.com/recursos/huanuco/cords.csv",
    "huanuco_groups": "https://hackatonquipu.com/recursos/huanuco/model_group_spacing.csv",
}
TAU = 0.10          # umbral de compatibilidad, fijado antes de recorrer el corpus
ALFA = 0.05         # nivel de significancia por ficha
if len(sys.argv) > 1:
    K_PERMUTACIONES = int(sys.argv[1])
SEMILLA = 20261129
GRUPO_FUERA_DE_SUMA = 5  # tramo X de la ficha: cuerdas 22-24 (68, 40, 40)
SLOTS = {
    6: ["A1", "A2", "B1", "B2", "A3", "B3"],
    7: ["A1", "A2", "B1", "B2", "X", "A3", "B3"],
}
BLOQUE_A = ["A1", "A2", "A3"]  # estatal
BLOQUE_B = ["B1", "B2", "B3"]  # local
FONDO = "#f7f3ea"
TINTA = "#3b2f25"


# --------------------------------------------------------------------------- datos
def descargar(nombre: str) -> Path:
    destino = ROOT / "data" / f"{nombre}.csv"
    if not destino.exists():
        req = urllib.request.Request(FILES[nombre], headers={"User-Agent": "quipu-huanuco/1.0"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            destino.write_bytes(resp.read())
    return destino


def leer(nombre: str) -> pd.DataFrame:
    df = pd.read_csv(descargar(nombre), encoding="utf-8-sig", dtype=str, keep_default_na=False)
    df.columns = [c.strip() for c in df.columns]
    return df


def preparar_corpus():
    cords = leer("small_cords")
    cords["valor"] = pd.to_numeric(cords["total_value"], errors="coerce")
    cords["orden"] = pd.to_numeric(cords["recorded_order"], errors="coerce").astype("Int64")
    cords = cords.sort_values(["quipu_id", "okr_id", "orden", "cord_id"], kind="mergesort")
    inv = leer("medium_quipus")
    por_kh = {}
    for _, fila in inv.iterrows():
        try:
            khs = json.loads(fila["okr_ids"] or "[]")
        except json.JSONDecodeError:
            khs = []
        for kh in khs:
            por_kh[kh] = (fila["quipu_id"], fila["alias"], fila["museum"], fila["provenance"])
    return cords, por_kh


def cargar_colores():
    dc = leer("color_dc")
    dc["AS_COLOR_CD"] = dc["AS_COLOR_CD"].str.strip().str.upper()
    rgb = {
        r.AS_COLOR_CD: (float(r.R_DEC), float(r.G_DEC), float(r.B_DEC))
        for r in dc.itertuples()
    }
    return rgb


def color_rgb(codigo: str, rgb: dict) -> tuple[float, float, float]:
    codigo = codigo.strip().upper()
    if codigo in rgb:
        return rgb[codigo]
    if len(codigo) > 2 and codigo[:2] in rgb:  # sufijos como H/T (grosor) en el suplemento AS
        return rgb[codigo[:2]]
    return (0.62, 0.62, 0.62)


def codigos_base(color: str) -> list[str]:
    return [c.upper() for c in re.split(r"[^A-Za-z0-9]+", color or "") if c]


def plantillas():
    """Proporciones del modelo, leídas de la ficha oficial (no escritas a mano)."""
    cords = leer("huanuco_cords")
    cords["valor"] = pd.to_numeric(cords["total_value"], errors="coerce")
    nivel1 = cords[pd.to_numeric(cords["okr_level"]) == 1]
    nivel1 = nivel1.set_index(pd.to_numeric(nivel1["recorded_order"]))["valor"]
    grupos = leer("huanuco_groups").sort_values("first_order", key=lambda s: pd.to_numeric(s))
    sumas, etiquetas = [], []
    for g in grupos.itertuples():
        primero, ultimo = int(g.first_order), int(g.last_order)
        sumas.append(float(nivel1.loc[primero:ultimo].sum()))
        etiquetas.append(int(g.model_group))
    suma7 = np.array(sumas, float)
    sin_x = np.array([e != GRUPO_FUERA_DE_SUMA for e in etiquetas])
    suma6 = suma7[sin_x]
    return [(suma6 / suma6.sum(), 6), (suma7 / suma7.sum(), 7)], sumas, etiquetas


# --------------------------------------------------------------------------- regla
def mejor_ajuste(sumas: np.ndarray, plantillas_: list) -> tuple[float, int, list[int]] | None:
    """Reparte `sumas` (en orden) en tramos contiguos minimizando la distancia L1 al modelo."""
    total = float(sumas.sum())
    if not np.isfinite(total) or total <= 0:
        return None
    m = len(sumas)
    acum = np.concatenate(([0.0], np.cumsum(sumas)))
    mejor = None
    for q, k in plantillas_:
        if m < k:
            continue
        objetivo = q * total
        dp = np.full((k + 1, m + 1), np.inf)
        ant = np.zeros((k + 1, m + 1), dtype=np.int32)
        dp[0, 0] = 0.0
        for i in range(1, k + 1):
            for b in range(i, m - (k - i) + 1):
                a = np.arange(i - 1, b)
                vals = dp[i - 1, a] + np.abs(acum[b] - acum[a] - objetivo[i - 1])
                j = int(np.argmin(vals))
                dp[i, b] = vals[j]
                ant[i, b] = a[j]
        d = float(dp[k, m]) / total
        if mejor is None or d < mejor[0]:
            cortes = [0] * (k + 1)
            b = m
            for i in range(k, 0, -1):
                b = int(ant[i, b])
                cortes[i - 1] = b
            cortes[k] = m
            mejor = (d, k, cortes)
    return mejor


def p_valor(obs: float, nulo: np.ndarray) -> float:
    return float((1 + np.sum(nulo <= obs)) / (len(nulo) + 1))


def analizar_ficha(df: pd.DataFrame, plantillas_, rng, k_perm=K_PERMUTACIONES):
    """Devuelve el ajuste por grupo y por cuerda, con su distribución nula."""
    vals = df["valor"].to_numpy(float)
    n = len(df)
    gid = df["okr_group_id"].fillna("").to_numpy(str)
    # grupos = rachas contiguas de okr_group_id (un mismo id que reaparece se trata aparte)
    nueva = np.ones(n, dtype=bool)
    nueva[1:] = gid[1:] != gid[:-1]
    seg_id = np.cumsum(nueva) - 1
    m = int(seg_id[-1]) + 1
    onehot = np.zeros((n, m))
    onehot[np.arange(n), seg_id] = 1.0
    perms = rng.permuted(np.tile(np.arange(n), (k_perm, 1)), axis=1)
    val_perm = vals[perms]  # (k_perm, n): valor y color viajan juntos
    salidas = {}
    for nombre, obs_sumas, nulo_sumas in (
        ("grupo", vals @ onehot, val_perm @ onehot),
        ("cuerda", vals, val_perm),
    ):
        completo = bool(np.all(np.isfinite(vals)))
        if not completo:
            salidas[nombre] = {"evaluable": False, "motivo": "valores faltantes"}
            continue
        unidad = "grupos" if nombre == "grupo" else "cuerdas"
        if len(obs_sumas) < 6:
            salidas[nombre] = {"evaluable": False, "motivo": f"menos de 6 {unidad}"}
            continue
        ajuste = mejor_ajuste(obs_sumas, plantillas_)
        if ajuste is None:
            salidas[nombre] = {"evaluable": False, "motivo": "suma cero"}
            continue
        d, k, cortes = ajuste
        nulo = np.array([mejor_ajuste(fila, plantillas_)[0] for fila in nulo_sumas])
        salidas[nombre] = {
            "evaluable": True, "d": d, "k": k, "cortes": cortes, "nulo": nulo,
            "p": p_valor(d, nulo),
            "z": float((d - nulo.mean()) / nulo.std(ddof=1)) if nulo.std(ddof=1) > 0 else float("nan"),
            "n_unidades": len(obs_sumas),
        }
    salidas["seg_id"] = seg_id
    salidas["n"] = n
    salidas["n_faltantes"] = int(np.sum(~np.isfinite(vals)))
    salidas["m"] = m
    orden = pd.to_numeric(df["recorded_order"]).to_numpy()
    saltos = int(np.sum(np.diff(orden) != 1))
    salidas["saltos_orden"] = saltos
    return salidas


def tabla_tramos(df: pd.DataFrame, res: dict, nivel: str, modelo: list[float], etiquetas: list[int]):
    """Evidencia tramo a tramo: cuerdas, suma, proporción y colores."""
    filas = []
    if not res[nivel]["evaluable"]:
        return pd.DataFrame(filas)
    cortes, k = res[nivel]["cortes"], res[nivel]["k"]
    seg_id = res["seg_id"]
    unidades = seg_id if nivel == "grupo" else np.arange(res["n"])
    orden = pd.to_numeric(df["recorded_order"]).to_numpy()
    vals = df["valor"].to_numpy(float)
    colores = df["color_pattern"].fillna("").to_numpy(str)
    total = float(np.nansum(vals))
    modelo_por_k = [v for v, e in zip(modelo, etiquetas) if k == 7 or e != GRUPO_FUERA_DE_SUMA]
    for i, nombre in enumerate(SLOTS[k]):
        sel = (unidades >= cortes[i]) & (unidades < cortes[i + 1])
        codigos = Counter(c for col in colores[sel] for c in codigos_base(col))
        frec = Counter(colores[sel])
        filas.append({
            "nivel": nivel, "tramo": nombre,
            "bloque": "A" if nombre in BLOQUE_A else ("B" if nombre in BLOQUE_B else "X"),
            "cuerdas_de": int(orden[sel].min()), "cuerdas_a": int(orden[sel].max()),
            "n_cuerdas": int(sel.sum()), "suma": float(vals[sel].sum()),
            "proporcion": float(vals[sel].sum() / total),
            "modelo": modelo_por_k[i] / sum(modelo_por_k),
            "colores": ", ".join(f"{c}×{v}" for c, v in frec.most_common()),
            "codigo_dominante": codigos.most_common(1)[0][0] if codigos else "",
        })
    return pd.DataFrame(filas)


def acento(colores: list[str]) -> str:
    """Color no blanco más frecuente de un conjunto de cuerdas."""
    cuenta = Counter(c for col in colores for c in codigos_base(col) if c != "W")
    return cuenta.most_common(1)[0][0] if cuenta else "—"


# --------------------------------------------------------------------------- figuras
def dibujar_ficha(ax, df: pd.DataFrame, res: dict, rgb: dict, nivel: str = "grupo", titulo: str = ""):
    n = res["n"]
    x = np.arange(1, n + 1)
    ax.set_facecolor(FONDO)
    ax.axhline(1.0, color="#6b4a35", linewidth=5, zorder=3, solid_capstyle="butt")
    colores = df["color_pattern"].fillna("").to_numpy(str)
    vals = df["valor"].to_numpy(float)
    for i in range(n):
        codigos = codigos_base(colores[i]) or ["W"]
        trozos = len(codigos)
        for t, codigo in enumerate(codigos):
            arriba = 1.0 - 0.6 * t / trozos
            abajo = 1.0 - 0.6 * (t + 1) / trozos
            ax.add_patch(plt.Rectangle((x[i] - 0.3, abajo), 0.6, arriba - abajo,
                                       facecolor=color_rgb(codigo, rgb), edgecolor="#8d867b",
                                       linewidth=0.4, zorder=2))
        etiqueta = "∅" if not np.isfinite(vals[i]) else (f"{vals[i]:g}" if vals[i] < 1e6 else f"{vals[i]:.0e}")
        ax.text(x[i], 0.30, etiqueta, ha="center", va="top", fontsize=6.5, color=TINTA,
                rotation=90 if n > 45 else 0)
    if res[nivel]["evaluable"]:
        cortes, k = res[nivel]["cortes"], res[nivel]["k"]
        unidades = res["seg_id"] if nivel == "grupo" else np.arange(n)
        for i, nombre in enumerate(SLOTS[k]):
            sel = (unidades >= cortes[i]) & (unidades < cortes[i + 1])
            izq, der = x[sel].min() - 0.5, x[sel].max() + 0.5
            ax.axvline(izq, color="#b23a48" if nombre in BLOQUE_B else "#2f5d8a",
                       linewidth=0.9, ymin=0.22, ymax=0.86, zorder=4)
            ax.text((izq + der) / 2, 1.09, f"{nombre} = {np.nansum(vals[sel]):g}", ha="center",
                    va="bottom", fontsize=7.5, color=TINTA, fontweight="bold")
        ax.text(1.0, 1.09, f"azul = estatal (A)   rojo = local (B)   d = {res[nivel]['d']:.3f}",
                ha="right", va="bottom", fontsize=6.5, color="#6b6259", transform=ax.transAxes)
    ax.set_xlim(0.2, n + 0.8)
    ax.set_ylim(0.0, 1.22)
    ax.set_yticks([])
    ax.set_xticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    if titulo:
        ax.set_title(titulo, loc="left", fontsize=9.5, color=TINTA, pad=14)


def figuras(top: pd.DataFrame, fichas: dict, corpus: pd.DataFrame, rgb: dict, plantillas_, modelo, etiquetas):
    # 1) los cinco primeros
    fig, ejes = plt.subplots(len(top), 1, figsize=(15, 2.35 * len(top)), facecolor="white")
    ejes = np.atleast_1d(ejes)
    for ax, (_, fila) in zip(ejes, top.iterrows()):
        df = corpus[(corpus.quipu_id == fila.quipu_id) & (corpus.okr_id == fila.okr_id)]
        res = fila["_res"]
        dibujar_ficha(ax, df, res, rgb, "grupo",
                      f"{fila.puesto}º  {fila.okr_id} ({fila.quipu_id}{', ' + fila.alias if fila.alias else ''})  ·  "
                      f"{res['n']} cuerdas, {res['m']} grupos  ·  d = {res['grupo']['d']:.3f}  ·  p = {res['grupo']['p']:.3f}")
    fig.suptitle("Cinco quipus más cercanos al modelo de Huánuco, en el orden registrado (nivel 1; sin subsidiarias)",
                 x=0.01, ha="left", fontsize=12, color=TINTA)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(ROOT / "figs" / "top5.png", dpi=130)
    plt.close(fig)

    # 2) distancia observada contra el azar
    fig, ax = plt.subplots(figsize=(10, 4.2), facecolor="white")
    nulo = np.concatenate([f["grupo"]["nulo"] for f in fichas.values() if f["grupo"]["evaluable"]])
    obs = np.array([f["grupo"]["d"] for f in fichas.values() if f["grupo"]["evaluable"]])
    ax.hist(nulo, bins=60, color="#c9c2b6", label="orden mezclado (todas las permutaciones)")
    ax.hist(obs, bins=60, color="#2f5d8a", alpha=0.85, label="orden registrado")
    ax.axvline(TAU, color="#b23a48", linestyle="--", linewidth=1.2, label=f"umbral τ = {TAU}")
    ax.set_xlabel("distancia d al modelo (0 = idéntico)")
    ax.set_ylabel("fichas")
    ax.set_title("Distancia al modelo: orden registrado contra 200 mezclas por ficha", loc="left", color=TINTA)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(ROOT / "figs" / "distancia_vs_nulo.png", dpi=130)
    plt.close(fig)

    # 3) cuántas fichas "compatibles" aparecen en cada mezcla global
    filas = []
    for nombre in ("grupo", "cuerda"):
        evaluables = [f for f in fichas.values() if f[nombre]["evaluable"]]
        if not evaluables:
            continue
        obs_n = sum(f[nombre]["d"] <= TAU for f in evaluables)
        nulos = np.array([f[nombre]["nulo"] for f in evaluables])  # (fichas, permutaciones)
        conteos = (nulos <= TAU).sum(axis=0)
        filas.append({"nivel": nombre, "fichas_evaluables": len(evaluables), "compatibles_observadas": obs_n,
                      "mezcla_media": float(conteos.mean()), "mezcla_max": int(conteos.max()),
                      "p_global": float((1 + np.sum(conteos >= obs_n)) / (len(conteos) + 1))})
    pd.DataFrame(filas).to_csv(ROOT / "results" / "permutacion_global.csv", index=False, encoding="utf-8-sig")
    fig, ax = plt.subplots(figsize=(10, 4.2), facecolor="white")
    evalables_g = [f for f in fichas.values() if f["grupo"]["evaluable"]]
    conteos_g = (np.array([f["grupo"]["nulo"] for f in evalables_g]) <= TAU).sum(axis=0)
    ax.hist(conteos_g, bins=range(0, conteos_g.max() + 2), color="#c9c2b6",
            label="fichas compatibles en cada mezcla global")
    obs_g = sum(f["grupo"]["d"] <= TAU for f in evalables_g)
    ax.axvline(obs_g - 0.5, color="#2f5d8a", linewidth=2.5, label=f"orden registrado: {obs_g}")
    ax.set_xlabel("número de fichas compatibles (d ≤ τ) por grupo")
    ax.set_ylabel("mezclas")
    ax.set_title("¿Aparecen tantas coincidencias si se mezcla el orden de todas las fichas?", loc="left", color=TINTA)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(ROOT / "figs" / "coincidencias_nulo.png", dpi=130)
    plt.close(fig)

    # 4) el modelo, dibujado con la misma función (control positivo)
    hc = leer("huanuco_cords")
    hc["valor"] = pd.to_numeric(hc["total_value"], errors="coerce")
    hc = hc[pd.to_numeric(hc["okr_level"]) == 1].sort_values(pd.to_numeric(hc["recorded_order"]).name)
    hc = hc.assign(recorded_order=pd.to_numeric(hc["recorded_order"])).sort_values(["recorded_order", "cord_id"])
    n = len(hc)
    gid = hc["group_spacing_cm"].fillna("").to_numpy(str)
    nueva = np.ones(n, dtype=bool)
    nueva[1:] = gid[1:] != gid[:-1]
    res_h = {"n": n, "seg_id": np.cumsum(nueva) - 1, "grupo": {"evaluable": True, "k": 7,
            "cortes": list(range(8)), "d": 0.0, "p": 0.0}}
    fig, ax = plt.subplots(figsize=(15, 2.8), facecolor="white")
    dibujar_ficha(ax, hc, res_h, rgb, "grupo", "Modelo: Quipu de Huánuco (QU1001), ficha oficial")
    fig.tight_layout()
    fig.savefig(ROOT / "figs" / "modelo_huanuco.png", dpi=130)
    plt.close(fig)


# --------------------------------------------------------------------------- main
def main():
    rng = np.random.default_rng(SEMILLA)
    plantillas_, modelo, etiquetas = plantillas()
    rgb = cargar_colores()
    corpus, por_kh = preparar_corpus()

    fichas = {}
    for (qu, kh), df in corpus.groupby(["quipu_id", "okr_id"], sort=False):
        fichas[(qu, kh)] = analizar_ficha(df, plantillas_, rng)

    filas = []
    for (qu, kh), res in fichas.items():
        alias, museo, prov = por_kh.get(kh, (qu, "", "", ""))[1:]
        base = {"okr_id": kh, "quipu_id": qu, "alias": alias, "museo": museo, "procedencia": prov,
                "n_cuerdas": res["n"], "n_faltantes": res["n_faltantes"], "n_grupos": res["m"],
                "saltos_orden": res["saltos_orden"], "suma": float(np.nansum(corpus[(corpus.quipu_id == qu) & (corpus.okr_id == kh)]["valor"].to_numpy(float)))}
        for nombre in ("grupo", "cuerda"):
            r = res[nombre]
            for clave in ("d", "k", "p", "z", "n_unidades"):
                base[f"{clave}_{nombre}"] = r.get(clave, np.nan)
            base[f"evaluable_{nombre}"] = r["evaluable"]
            base[f"motivo_{nombre}"] = r.get("motivo", "")
        filas.append(base)
    registros = pd.DataFrame(filas).sort_values(["d_grupo", "okr_id"], na_position="last")
    registros.to_csv(ROOT / "results" / "registros.csv", index=False, encoding="utf-8-sig")

    eval_g = registros[registros.evaluable_grupo].copy()
    eval_g = registros[registros.evaluable_grupo].copy()
    eval_g["compatible"] = eval_g["d_grupo"] <= TAU
    eval_g["significativa"] = eval_g["p_grupo"] <= ALFA
    # formas distintas de repartir m grupos entre 6 o 7 tramos: mide la flexibilidad del ajuste
    eval_g["opciones"] = [comb(int(m) - 1, 5) + comb(int(m) - 1, 6) for m in eval_g.n_grupos]
    eval_g = eval_g.reset_index(drop=True)
    # Orden v1, declarado antes de recorrer el corpus: por p y luego por d.
    v1 = eval_g.sort_values(["p_grupo", "d_grupo", "okr_id"], kind="mergesort").reset_index(drop=True)
    v1.insert(0, "puesto", v1.index + 1)
    v1.to_csv(ROOT / "results" / "ranking_predeclarado.csv", index=False, encoding="utf-8-sig")
    # Orden v2, con los resultados a la vista: orden significativo primero (p <= ALFA) y luego cercanía d.
    # Motivo: ordenar solo por p premia fichas lejísimas del modelo (v1 pone en 5º puesto una con d = 0,51).
    v2 = eval_g.sort_values(["significativa", "d_grupo", "p_grupo", "okr_id"], ascending=[False, True, True, True],
                            kind="mergesort").reset_index(drop=True)
    v2.insert(0, "puesto", v2.index + 1)
    v2.to_csv(ROOT / "results" / "ranking.csv", index=False, encoding="utf-8-sig")
    eval_g = v2

    top = eval_g.head(6).copy()
    top["_res"] = [fichas[(r.quipu_id, r.okr_id)] for r in top.itertuples()]
    evid = []
    for r in top.itertuples():
        df = corpus[(corpus.quipu_id == r.quipu_id) & (corpus.okr_id == r.okr_id)]
        t = tabla_tramos(df, fichas[(r.quipu_id, r.okr_id)], "grupo", modelo, etiquetas)
        t.insert(0, "puesto", r.puesto)
        t.insert(1, "okr_id", r.okr_id)
        evid.append(t)
    evidencia = pd.concat(evid, ignore_index=True) if evid else pd.DataFrame()
    evidencia.to_csv(ROOT / "results" / "evidencia_top6.csv", index=False, encoding="utf-8-sig")

    # acentos de color por bloque para las seis primeras
    acentos = []
    for r in top.itertuples():
        df = corpus[(corpus.quipu_id == r.quipu_id) & (corpus.okr_id == r.okr_id)]
        t = evidencia[evidencia.okr_id == r.okr_id]
        colores = df["color_pattern"].fillna("").to_numpy(str)
        orden = pd.to_numeric(df["recorded_order"]).to_numpy()
        pa, pb = [], []
        for e in t.itertuples():
            sel = (orden >= e.cuerdas_de) & (orden <= e.cuerdas_a)
            (pa if e.bloque == "A" else pb if e.bloque == "B" else []).extend(colores[sel])
        acentos.append({"puesto": r.puesto, "okr_id": r.okr_id, "acento_A_estatal": acento(pa),
                        "acento_B_local": acento(pb), "contraste": acento(pa) != acento(pb)})
    acentos = pd.DataFrame(acentos)
    acentos.to_csv(ROOT / "results" / "color_top6.csv", index=False, encoding="utf-8-sig")

    figuras(top, fichas, corpus, rgb, plantillas_, modelo, etiquetas)

    def embudo(nombre):
        ev = registros[f"evaluable_{nombre}"]
        return {
            "fichas_kh": int(len(registros)),
            "quipus_qu": int(registros.quipu_id.nunique()),
            "valores_completos": int((registros.n_faltantes == 0).sum()),
            "evaluables": int(ev.sum()),
            "no_evaluables_motivo": registros.loc[~ev, f"motivo_{nombre}"].value_counts().to_dict(),
            "compatibles": int((registros.loc[ev, f"d_{nombre}"] <= TAU).sum()),
            "compatibles_y_significativas": int(((registros.loc[ev, f"d_{nombre}"] <= TAU) & (registros.loc[ev, f"p_{nombre}"] <= 0.05)).sum()),
            "significativas_p05": int((registros.loc[ev, f"p_{nombre}"] <= ALFA).sum()),
            # ¿cuántas fichas significativas caben esperar por azar? (binomial, 29 tiradas al 5 %)
            "esperadas_por_azar": float(ALFA * int(ev.sum())),
            "p_binomial": float(sum(comb(int(ev.sum()), i) * ALFA ** i * (1 - ALFA) ** (int(ev.sum()) - i)
                                   for i in range(int((registros.loc[ev, f"p_{nombre}"] <= ALFA).sum()), int(ev.sum()) + 1))),
            "d_min": float(registros.loc[ev, f"d_{nombre}"].min()),
            "d_mediana_nulo": float(np.median(np.concatenate([f[nombre]["nulo"] for f in fichas.values() if f[nombre]["evaluable"]]))),
        }
    resumen = {
        "commit": COMMIT, "tau": TAU, "permutaciones": K_PERMUTACIONES, "semilla": SEMILLA,
        "modelo_sumas": modelo, "modelo_grupos": etiquetas,
        "grupo": embudo("grupo"), "cuerda": embudo("cuerda"),
    }
    (ROOT / "results" / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")

    cols = ["puesto", "okr_id", "quipu_id", "alias", "n_cuerdas", "n_grupos", "d_grupo", "p_grupo", "z_grupo", "k_grupo", "suma"]
    pd.set_option("display.width", 220, "display.max_columns", 30)
    print(json.dumps(resumen["grupo"], ensure_ascii=False))
    print(json.dumps(resumen["cuerda"], ensure_ascii=False))
    print(top[cols].to_string(index=False))
    print(acentos.to_string(index=False))
    print(pd.read_csv(ROOT / "results" / "permutacion_global.csv").to_string(index=False))


if __name__ == "__main__":
    main()
