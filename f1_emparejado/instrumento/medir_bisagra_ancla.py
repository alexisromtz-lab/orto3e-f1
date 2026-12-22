#!/usr/bin/env python3
"""Corte corto H_BISAGRA_ANCLA (solo lectura, Python 3.14, SEED=0)."""
import datetime
import hashlib
import json
import pathlib
import sys
from collections import Counter, defaultdict

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import medir_redundancia_peeler as prev  # noqa: E402

SEED = prev.SEED
TOP4 = [
    "wandb",
    "prefect.utilities.pydantic",
    "prefect.settings.base",
    "dbt.flags",
]
TOP4_SET = set(TOP4)
REPOS = ["prefect", "wandb", "sentry-sdk", "dbt-core"]
ESPERADO_L_DIST = {
    "1": 31,
    "2": 94,
    "3": 66,
    "4": 107,
    "5": 66,
    "6": 35,
    "7": 40,
    "8": 9,
    "9": 25,
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def r6(x):
    return prev.r6(x)


def cargar_grafos(prior_fc):
    grafos = {}
    for name in REPOS:
        nodos, ars, modulos = prev.extraer(dict(prev.SOFTWARE)[name])
        layers = {k: set(ars[k]) for k in ("import", "deferred", "type")}
        all_e = set().union(*layers.values())
        items = {}
        for e in all_e:
            items[e] = "+".join(
                k for k in ("import", "deferred", "type") if e in layers[k]
            )
        out = defaultdict(set)
        inn = defaultdict(set)
        for a, b in all_e:
            out[a].add(b)
            inn[b].add(a)
        ady, big, scc_n = prev.carga_puentes(all_e)
        prior = prior_fc["software"][name]
        assert len(nodos) == prior["N"], (name, len(nodos), prior["N"])
        assert len(all_e) == prior["E_union"], (name, len(all_e), prior["E_union"])
        assert scc_n == prior["SCC"], (name, scc_n, prior["SCC"])
        grafos[name] = {
            "N": len(nodos),
            "E_union": len(all_e),
            "SCC": scc_n,
            "nodos": nodos,
            "layers": layers,
            "all_e": all_e,
            "items": items,
            "out": out,
            "inn": inn,
            "base": set(big),
            "ady": ady,
        }
    return grafos


def lost_de_arista(g, u, v):
    ady2 = {k: set(ws) for k, ws in g["ady"].items()}
    if v in ady2.get(u, ()):
        ady2[u].discard(v)
    cs = prev.fp._scc(ady2)
    big = set(sorted(cs, key=lambda c: (-len(c), sorted(c)[0] if c else ""))[0])
    return g["base"] - big, big


def clasificar_lost(la, lb, w):
    if la == lb:
        return "identicos"
    if (la ^ lb) == {w}:
        return "solo_bisagra"
    if la < lb or lb < la:
        return "anidado_mayor"
    if not (la & lb):
        return "disjuntos"
    return "solapamiento_parcial"


def construir_enlaces(rows):
    links = []
    for pkg in REPOS:
        byu = defaultdict(list)
        for r in rows:
            if r["pkg"] == pkg:
                byu[r["u"]].append(r)
        for r in rows:
            if r["pkg"] != pkg:
                continue
            a = (pkg, r["u"], r["v"])
            for rb in byu.get(r["v"], []):
                b = (pkg, rb["u"], rb["v"])
                if a != b:
                    links.append((a, b))
    return sorted(links)


def componentes_enlaces(links):
    und = defaultdict(set)
    for a, b in links:
        und[a].add(b)
        und[b].add(a)
    seen = set()
    comps = []
    for n in und:
        if n in seen:
            continue
        st = [n]
        seen.add(n)
        comp = []
        while st:
            x = st.pop()
            comp.append(x)
            for y in und[x]:
                if y not in seen:
                    seen.add(y)
                    st.append(y)
        comps.append(comp)
    return comps


def analizar(rows, rmap, grafos, prior_fc, prior_er):
    links = construir_enlaces(rows)
    byu_p = Counter((r["pkg"], r["u"]) for r in rows)
    byv_p = Counter((r["pkg"], r["v"]) for r in rows)
    need = sorted(set().union(*[set(x) for x in links]))
    lost = {}
    lost_sizes = {}
    for e in need:
        pkg, u, v = e
        la, _big = lost_de_arista(grafos[pkg], u, v)
        lost[e] = la
        lost_sizes[e] = len(la)
        assert len(la) == rmap[e]["dc"], (e, len(la), rmap[e]["dc"])

    comps = componentes_enlaces(links)
    por_pkg_links = {
        p: sum(1 for a, _b in links if a[0] == p) for p in REPOS
    }
    enlaces_detalle = []
    for a, b in links:
        pkg, u, w = a[0], a[1], a[2]
        v = b[2]
        la, lb = lost[a], lost[b]
        g = grafos[pkg]
        main_b = g["base"] - lb
        out_w = g["out"][w]
        in_w = g["inn"][w]
        laterales_out = sorted(x for x in out_w - {v} if x in main_b)
        laterales_in = sorted(x for x in in_w if x in main_b)
        ra, rb = rmap[a], rmap[b]
        delta = rb["dc"] - ra["dc"]
        pred = (1 if w in lb else 0) - (1 if w in la else 0)
        cl = clasificar_lost(la, lb, w)
        deg_b = (byu_p[(pkg, w)], byv_p[(pkg, w)])
        enlaces_detalle.append(
            {
                "pkg": pkg,
                "a_u": u,
                "w": w,
                "b_v": v,
                "a": f"{u} -> {w}",
                "b": f"{w} -> {v}",
                "dc_a": ra["dc"],
                "dc_b": rb["dc"],
                "delta_dc": delta,
                "pred_identidad": pred,
                "cumple_identidad": delta == pred,
                "L_a": ra["L_ret"],
                "L_b": rb["L_ret"],
                "sig_a": ra["sig_puente"],
                "sig_b": rb["sig_puente"],
                "reciproca_a": ra["reciproco"],
                "reciproca_b": rb["reciproco"],
                "grado_puente_w": list(deg_b),
                "bisagra_simple": deg_b == (1, 1),
                "clase_lost": cl,
                "lost_a_n": len(la),
                "lost_b_n": len(lb),
                "interseccion_n": len(la & lb),
                "extra_a_n": len(la - lb),
                "extra_b_n": len(lb - la),
                "extra_a": sorted(la - lb)[:20],
                "extra_b": sorted(lb - la)[:20],
                "w_en_lost_a": w in la,
                "w_en_lost_b": w in lb,
                "w_en_main_tras_b": w in main_b,
                "salidas_laterales_total": len(out_w - {v}),
                "salidas_laterales_a_main": len(laterales_out),
                "nodos_salida_lateral_a_main": laterales_out,
                "entradas_desde_main": len(laterales_in),
                "nodos_entrada_desde_main": laterales_in,
                "firmas_salidas_laterales_a_main": dict(
                    sorted(
                        Counter(g["items"][(w, x)] for x in laterales_out).items()
                    )
                ),
                "grado_union_w_in": len(in_w),
                "grado_union_w_out": len(out_w),
                "gateway_a_top4": ra["gateway"] in TOP4_SET if ra["gateway"] else False,
                "gateway_b_top4": rb["gateway"] in TOP4_SET if rb["gateway"] else False,
            }
        )

    # clasificación global y por paquete
    cnt_clase = Counter(x["clase_lost"] for x in enlaces_detalle)
    cnt_por_pkg_clase = Counter(
        (x["pkg"], x["clase_lost"]) for x in enlaces_detalle
    )
    solo_bisagra = [
        x for x in enlaces_detalle if x["clase_lost"] in ("identicos", "solo_bisagra")
    ]
    bisagras_simples = [x for x in enlaces_detalle if x["bisagra_simple"]]
    excepciones_simples = [
        x
        for x in enlaces_detalle
        if x["bisagra_simple"]
        and x["clase_lost"] not in ("identicos", "solo_bisagra")
    ]
    no_simples = [x for x in enlaces_detalle if not x["bisagra_simple"]]

    # tabla de anclaje sobre los 122 eslabones "solo_bisagra"/"identicos"
    tabla_anclaje = Counter(
        (
            x["delta_dc"],
            x["w_en_lost_a"],
            x["w_en_lost_b"],
            x["w_en_main_tras_b"],
            x["salidas_laterales_a_main"] > 0,
            x["entradas_desde_main"] > 0,
        )
        for x in solo_bisagra
    )
    # por paquete en el régimen simple
    simple_por_pkg = {
        p: {
            "enlaces": sum(1 for x in enlaces_detalle if x["pkg"] == p),
            "bisagras_simples_1_1": sum(
                1 for x in bisagras_simples if x["pkg"] == p
            ),
            "regimen_simple": sum(1 for x in solo_bisagra if x["pkg"] == p),
            "excepciones_simples": sum(
                1 for x in excepciones_simples if x["pkg"] == p
            ),
            "deltas_simples": dict(
                sorted(
                    Counter(
                        x["delta_dc"] for x in solo_bisagra if x["pkg"] == p
                    ).items()
                )
            ),
        }
        for p in REPOS
    }

    def slim_exc(x):
        keys = (
            "pkg",
            "a",
            "b",
            "a_u",
            "w",
            "b_v",
            "dc_a",
            "dc_b",
            "delta_dc",
            "L_a",
            "L_b",
            "sig_a",
            "sig_b",
            "reciproca_a",
            "reciproca_b",
            "clase_lost",
            "lost_a_n",
            "lost_b_n",
            "interseccion_n",
            "extra_a_n",
            "extra_b_n",
            "extra_a",
            "extra_b",
            "w_en_lost_a",
            "w_en_lost_b",
            "w_en_main_tras_b",
            "salidas_laterales_total",
            "salidas_laterales_a_main",
            "entradas_desde_main",
            "grado_union_w_in",
            "grado_union_w_out",
        )
        return {k: x[k] for k in keys}

    bloques = [
        slim_exc(x) for x in excepciones_simples if x["clase_lost"] == "anidado_mayor"
    ]
    hojas = [
        slim_exc(x) for x in excepciones_simples if x["clase_lost"] == "disjuntos"
    ]

    # verificación con las 4 cadenas profundas de H_ESCALON_REPOS
    cadenas_prev = prior_er["contraste_cadenas"]["cadenas"]
    enlaces_deep = []
    for c in cadenas_prev:
        ns = c["nodos"]
        pkg = c["pkg"]
        for i in range(len(ns) - 2):
            enlaces_deep.append((pkg, ns[i], ns[i + 1], ns[i + 2]))
    mapa_enlace = {(x["pkg"], x["a_u"], x["w"], x["b_v"]): x for x in enlaces_detalle}
    deep_check = []
    for key in enlaces_deep:
        x = mapa_enlace[key]
        deep_check.append(
            {
                "pkg": key[0],
                "a_u": key[1],
                "w": key[2],
                "b_v": key[3],
                "delta_dc": x["delta_dc"],
                "clase_lost": x["clase_lost"],
                "bisagra_simple": x["bisagra_simple"],
                "en_regimen_simple": x
                in [y for y in solo_bisagra if y["pkg"] == x["pkg"]],
                "w_en_main_tras_b": x["w_en_main_tras_b"],
                "salidas_laterales_a_main": x["salidas_laterales_a_main"],
                "entradas_desde_main": x["entradas_desde_main"],
            }
        )

    # nueva conexión: wandb.apis.public.runhistory -> downloads -> progress
    conexion_runhistory = next(
        (
            slim_exc(x)
            for x in enlaces_detalle
            if x["pkg"] == "wandb"
            and x["a_u"] == "wandb.apis.public.runhistory"
            and x["w"] == "wandb.apis.public.runhistory.downloads"
            and x["b_v"] == "wandb.sdk.lib.progress"
        ),
        None,
    )

    # agregados de ramas no simples
    no_simples_sign = Counter(
        (
            "+" if x["delta_dc"] > 0 else "-" if x["delta_dc"] < 0 else "0"
        )
        for x in no_simples
    )
    no_simples_match = sum(
        (
            x["delta_dc"] > 0
            and (not x["w_en_lost_a"])
            and x["w_en_lost_b"]
        )
        or (
            x["delta_dc"] < 0
            and x["w_en_lost_a"]
            and (not x["w_en_lost_b"])
        )
        or (
            x["delta_dc"] == 0
            and x["w_en_lost_a"] == x["w_en_lost_b"]
        )
        for x in no_simples
    )

    # resumen de bloques y hojas
    bloques_delta = Counter(x["delta_dc"] for x in bloques)
    bloques_sizes = Counter(
        max(x["extra_a_n"], x["extra_b_n"]) for x in bloques
    )
    hojas_delta = Counter(x["delta_dc"] for x in hojas)

    resultado = {
        "corte": "H_BISAGRA_ANCLA",
        "version": "1.0",
        "medido_utc": datetime.datetime.now(datetime.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        "entorno": {
            "python": sys.version.split()[0],
            "plataforma": sys.platform,
            "seed_base": SEED,
            "pythonhashseed": __import__("os").environ.get("PYTHONHASHSEED"),
            "solo_lectura": True,
        },
        "design_sha256": sha256_file(HERE / "DISENO_H_BISAGRA_ANCLA.md"),
        "inputs_sha256": {
            "corredor_retorno_resultado.json": sha256_file(
                HERE / "corredor_retorno_resultado.json"
            ),
            "firma_capas_resultado.json": sha256_file(
                HERE / "firma_capas_resultado.json"
            ),
            "escalon_repos_resultado.json": sha256_file(
                HERE / "escalon_repos_resultado.json"
            ),
            "medir_redundancia_peeler.py": sha256_file(
                HERE / "medir_redundancia_peeler.py"
            ),
            "fase_py.py": sha256_file(prev.REPO_FASE_PY),
        },
        "red_enlaces": {
            "definicion": "a=(u->w) precede a b=(w->v), mismo paquete, a!=b; sobre los 473 puentes sellados",
            "n_puentes": len(rows),
            "n_enlaces": len(links),
            "n_puentes_en_enlaces": len(need),
            "n_puentes_aislados_sin_enlace": len(rows) - len(need),
            "n_componentes_no_dirigidos": len(comps),
            "tamano_max_componente": max(len(c) for c in comps),
            "enlaces_por_paquete": por_pkg_links,
            "grado_puente_w_salida_dist": dict(
                sorted(
                    Counter(byu_p[(x["pkg"], x["w"])] for x in enlaces_detalle).items()
                )
            ),
            "bisagras_simples_1_1": len(bisagras_simples),
            "no_simples": len(no_simples),
        },
        "clasificacion_lost": {
            "clases": {
                "identicos": cnt_clase.get("identicos", 0),
                "solo_bisagra": cnt_clase.get("solo_bisagra", 0),
                "anidado_mayor": cnt_clase.get("anidado_mayor", 0),
                "disjuntos": cnt_clase.get("disjuntos", 0),
                "solapamiento_parcial": cnt_clase.get("solapamiento_parcial", 0),
            },
            "por_paquete_y_clase": {
                p: {
                    c: cnt_por_pkg_clase.get((p, c), 0)
                    for c in (
                        "identicos",
                        "solo_bisagra",
                        "anidado_mayor",
                        "disjuntos",
                        "solapamiento_parcial",
                    )
                }
                for p in REPOS
            },
            "laminaridad_universal": cnt_clase.get("solapamiento_parcial", 0) == 0,
        },
        "regimen_simple": {
            "definicion": "enlaces con clase identicos o solo_bisagra (lost iguales o diferencia solo la bisagra w)",
            "n": len(solo_bisagra),
            "todos_bisagra_simple_1_1": all(x["bisagra_simple"] for x in solo_bisagra),
            "deltas_dc": dict(sorted(Counter(x["delta_dc"] for x in solo_bisagra).items())),
            "cumple_identidad_pred": sum(
                1 for x in solo_bisagra if x["cumple_identidad"]
            ),
            "tabla_anclaje_claves": {
                "delta_dc,w_en_lost_a,w_en_lost_b,w_en_main_tras_b,out_main>0,in_main>0": dict(
                    sorted(
                        (
                            (str(k), v)
                            for k, v in tabla_anclaje.items()
                        ),
                        key=lambda kv: kv[0],
                    )
                )
            },
            "tabla_anclaje": [
                {
                    "delta_dc": k[0],
                    "w_en_lost_a": k[1],
                    "w_en_lost_b": k[2],
                    "w_en_main_tras_b": k[3],
                    "out_main_pos": k[4],
                    "in_main_pos": k[5],
                    "n": v,
                }
                for k, v in sorted(tabla_anclaje.items())
            ],
            "out_main_pos_igual_a_w_en_main": sum(
                1
                for x in solo_bisagra
                if (x["salidas_laterales_a_main"] > 0) == x["w_en_main_tras_b"]
            ),
            "por_paquete": simple_por_pkg,
        },
        "excepciones_bisagra_simple": {
            "n": len(excepciones_simples),
            "todos_bisagra_simple_1_1": all(
                x["bisagra_simple"] for x in excepciones_simples
            ),
            "bloques_anidados": {
                "n": len(bloques),
                "delta_dc": dict(sorted(bloques_delta.items())),
                "tamanos_bloque": dict(sorted(bloques_sizes.items())),
                "casos": bloques,
            },
            "hojas_disjuntas": {
                "n": len(hojas),
                "delta_dc": dict(sorted(hojas_delta.items())),
                "casos": hojas,
            },
        },
        "ramas_no_simples": {
            "n": len(no_simples),
            "clases": dict(
                sorted(Counter(x["clase_lost"] for x in no_simples).items())
            ),
            "signo_delta": dict(sorted(no_simples_sign.items())),
            "signo_coincide_movimiento_w": no_simples_match,
        },
        "vinculo_cortes_previos": {
            "cadenas_profundas_4": 4,
            "enlaces_deep": deep_check,
            "todos_en_regimen_simple": all(x["en_regimen_simple"] for x in deep_check),
            "deltas_deep": sorted(x["delta_dc"] for x in deep_check),
        },
        "conexiones_e_invariantes": {
            "laminaridad_lost": {
                "enunciado": "Para todo enlace consecutivo de puentes, lost(a) y lost(b) son iguales, anidados o disjuntos; nunca solapamiento parcial.",
                "total_enlaces": len(enlaces_detalle),
                "clases": {
                    k: cnt_clase.get(k, 0)
                    for k in (
                        "identicos",
                        "solo_bisagra",
                        "anidado_mayor",
                        "disjuntos",
                        "solapamiento_parcial",
                    )
                },
            },
            "anclaje_bisagra_simple": {
                "enunciado": "En el régimen simple (122/384), delta_dc = 1_{w en lost_b} - 1_{w en lost_a}; out_main>0 equivale a w en main tras retirar b; las entradas laterales desde main no anclan.",
                "verificados": sum(1 for x in solo_bisagra if x["cumple_identidad"]),
                "n": len(solo_bisagra),
                "casos": "delta=-1 (25): w_la=True w_lb=False w_main=True out_main>0; delta=+1 (6): w_la=False w_lb=True w_main=False out_main=0 in_main>0; delta=0 (91): w mismo estado en ambos lost.",
            },
            "familias_excepcion": {
                "bloques_anidados": "10 eslabones (1,1) con lost anidado y bloque de tamano 2-6; delta = -tamano en 9 casos (bloque anclado) y +6 en 1 caso (bloque atrapado, prefect._internal.concurrency.cancellation -> concurrency -> _logging).",
                "hojas_disjuntas": "9 eslabones (1,1) con lost disjuntos; w permanece en main y tiene salidas laterales a main; delta = |lost_b|-|lost_a| (4 con delta 0).",
            },
            "conexion_wandb_apis_public_runhistory": {
                "descripcion": "wandb.apis.public reaparece ahora como bisagra de una hoja disjunta en wandb: runhistory -> runhistory.downloads -> wandb.sdk.lib.progress (delta=0, lost 1=1 disjuntos, w main, out_main=3).",
                "caso": conexion_runhistory,
            },
            "aperturas": [
                "H_HUB_LAMINAR: caracterizar los 243 enlaces no simples (107 anidados + 136 disjuntos, 0 solapamientos) alrededor de hubs de puentes (prefect.settings.models.root, prefect.settings.base, dbt.artifacts.resources).",
                "H_BLOQUE_ANCLA: extender la ley de bloques anidados (delta=-|bloque|) a cadenas completas y contrastar con los 10 casos bloque.",
                "H_BISAGRA_INBOUND: aislar la familia +1 (6 casos simples + 1 bloque +6) para comprobar si 'entradas desde main sin salida lateral a main' es el marcador de trampa.",
            ],
        },
        "verificaciones": {},
    }

    # ---- verificaciones
    enlaces_deep_keys = {
        (x["pkg"], x["a_u"], x["w"], x["b_v"]) for x in deep_check
    }
    simple_keys = {
        (x["pkg"], x["a_u"], x["w"], x["b_v"]) for x in solo_bisagra
    }
    checks = {
        "inputs_473_y_L_dist": len(rows) == 473
        and dict(sorted(Counter(str(r["L_ret"]) for r in rows).items()))
        == ESPERADO_L_DIST,
        "grafos_4_validados": all(
            grafos[n]["N"] == prior_fc["software"][n]["N"]
            and grafos[n]["E_union"] == prior_fc["software"][n]["E_union"]
            and grafos[n]["SCC"] == prior_fc["software"][n]["SCC"]
            for n in REPOS
        ),
        "cortes_previos_intactos": all(
            prior_fc.get("verificaciones", {}).values()
        )
        and all(prior_er["verificaciones"].values())
        and len(prior_er["verificaciones"]) == 24,
        "red_384_enlaces_356_puentes": len(links) == 384 and len(need) == 356,
        "componentes_48_max_67": len(comps) == 48 and max(len(c) for c in comps) == 67,
        "enlaces_por_paquete": por_pkg_links
        == {"prefect": 165, "wandb": 133, "dbt-core": 71, "sentry-sdk": 15},
        "clasificacion_laminar_384": dict(cnt_clase)
        == {"identicos": 91, "solo_bisagra": 31, "anidado_mayor": 117, "disjuntos": 145},
        "laminaridad_universal_cero_parcial": cnt_clase.get("solapamiento_parcial", 0)
        == 0,
        "bisagras_simples_141": len(bisagras_simples) == 141,
        "regimen_simple_122_todos_1_1": len(solo_bisagra) == 122
        and all(x["bisagra_simple"] for x in solo_bisagra),
        "deltas_simple_25_91_6": dict(Counter(x["delta_dc"] for x in solo_bisagra))
        == {-1: 25, 0: 91, 1: 6},
        "identidad_simple_122_de_122": all(
            x["cumple_identidad"] for x in solo_bisagra
        ),
        "anchoring_table_exacta": dict(tabla_anclaje)
        == {
            (0, True, True, False, False, True): 86,
            (-1, True, False, True, True, True): 25,
            (1, False, True, False, False, True): 6,
            (0, True, True, False, False, False): 4,
            (0, False, False, True, True, True): 1,
        },
        "out_main_equivale_main_en_simple": sum(
            1
            for x in solo_bisagra
            if (x["salidas_laterales_a_main"] > 0) == x["w_en_main_tras_b"]
        )
        == 122,
        "excepciones_19_simples": len(excepciones_simples) == 19
        and all(x["bisagra_simple"] for x in excepciones_simples),
        "bloques_10_y_hojas_9": len(bloques) == 10
        and len(hojas) == 9
        and dict(bloques_delta) == {-5: 1, -4: 2, -3: 2, -2: 4, 6: 1}
        and dict(hojas_delta) == {-5: 1, -1: 2, 0: 4, 1: 1, 2: 1},
        "bloques_anidados_y_hojas_disjuntas": all(
            x["clase_lost"] == "anidado_mayor" for x in bloques
        )
        and all(x["clase_lost"] == "disjuntos" for x in hojas),
        "no_simples_243_laminar": len(no_simples) == 243
        and cnt_por_pkg_clase.get(("prefect", "disjuntos"), 0)
        + cnt_por_pkg_clase.get(("prefect", "anidado_mayor"), 0)
        >= 0
        and Counter(x["clase_lost"] for x in no_simples)
        == {"anidado_mayor": 107, "disjuntos": 136},
        "no_simples_sign_match_206": no_simples_match == 206,
        "deep_6_enlaces_en_simple": len(enlaces_deep) == 6
        and enlaces_deep_keys <= simple_keys
        and all(x["en_regimen_simple"] for x in deep_check),
        "deep_deltas_y_anclaje": sorted(x["delta_dc"] for x in deep_check)
        == [-1, -1, -1, 0, 0, 1],
        "conexion_runhistory_hoja_disjunta": conexion_runhistory is not None
        and conexion_runhistory["clase_lost"] == "disjuntos"
        and conexion_runhistory["delta_dc"] == 0
        and conexion_runhistory["w_en_main_tras_b"] is True
        and conexion_runhistory["salidas_laterales_a_main"] == 3,
    }
    assert all(checks.values()), checks
    resultado["verificaciones"] = checks
    return resultado, links, enlaces_detalle, lost_sizes


def main():
    prior_cr = json.loads((HERE / "corredor_retorno_resultado.json").read_text())
    prior_fc = json.loads((HERE / "firma_capas_resultado.json").read_text())
    prior_er = json.loads((HERE / "escalon_repos_resultado.json").read_text())
    rows = [
        r
        for p in prior_cr["corredor_retorno_software"]["por_paquete"].values()
        for r in p["filas"]
    ]
    rmap = {(r["pkg"], r["u"], r["v"]): r for r in rows}
    grafos = cargar_grafos(prior_fc)
    resultado, links, enlaces_detalle, lost_sizes = analizar(
        rows, rmap, grafos, prior_fc, prior_er
    )
    print("=== H_BISAGRA_ANCLA · red de eslabones entre puentes ===")
    print(json.dumps(resultado["red_enlaces"], ensure_ascii=False, indent=2))
    print("=== clasificación de lost en 384 enlaces ===")
    print(json.dumps(resultado["clasificacion_lost"], ensure_ascii=False, indent=2))
    print("=== régimen simple (122) ===")
    print(json.dumps(resultado["regimen_simple"], ensure_ascii=False, indent=2))
    print("=== excepciones bisagra simple (19) ===")
    print(
        "bloques:",
        resultado["excepciones_bisagra_simple"]["bloques_anidados"]["n"],
        resultado["excepciones_bisagra_simple"]["bloques_anidados"]["delta_dc"],
        "hojas:",
        resultado["excepciones_bisagra_simple"]["hojas_disjuntas"]["n"],
        resultado["excepciones_bisagra_simple"]["hojas_disjuntas"]["delta_dc"],
    )
    for x in resultado["excepciones_bisagra_simple"]["bloques_anidados"]["casos"]:
        print(
            "  BLOQUE",
            x["pkg"],
            x["a"],
            "=>",
            x["b"],
            "dc",
            x["dc_a"],
            "->",
            x["dc_b"],
            "delta",
            x["delta_dc"],
            "extra",
            x["extra_a_n" if x["extra_a_n"] else "extra_b_n"],
        )
    for x in resultado["excepciones_bisagra_simple"]["hojas_disjuntas"]["casos"]:
        print(
            "  HOJA  ",
            x["pkg"],
            x["a"],
            "=>",
            x["b"],
            "dc",
            x["dc_a"],
            "->",
            x["dc_b"],
            "delta",
            x["delta_dc"],
        )
    print("=== no simples (243) ===")
    print(json.dumps(resultado["ramas_no_simples"], ensure_ascii=False, indent=2))
    print("=== vínculo cortes previos ===")
    print(json.dumps(resultado["vinculo_cortes_previos"], ensure_ascii=False, indent=2))
    print("=== VERIFICACIONES ===")
    print(json.dumps(resultado["verificaciones"], ensure_ascii=False, indent=2))
    out = HERE / "bisagra_ancla_resultado.json"
    out.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n")
    print("saved", out)


if __name__ == "__main__":
    main()
