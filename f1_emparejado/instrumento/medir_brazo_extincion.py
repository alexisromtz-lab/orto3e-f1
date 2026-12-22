#!/usr/bin/env python3.14
"""Corte H_BRAZO_EXTINCION.

Cierra H_BRAZO_EXACTO, prueba H_PREFECT_UNICO y prototipa H_SAP_EXTINCION
sobre los 473 puentes congelados. Solo lectura sobre H_REDUNDANCIA_PEELER/.
"""
import datetime
import hashlib
import json
import pathlib
import sys
import time
from collections import Counter, defaultdict

TARGET = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(TARGET))
import medir_dominador_puentes as hd  # noqa: E402

HINGES = hd.HINGES
HINGE_PKG = hd.HINGE_PKG
REPOS = hd.REPOS


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def log(msg):
    print(msg, flush=True)


def info_paquetes(grafos):
    out = {}
    for pkg, g in grafos.items():
        L, idx, n, succ, pred, rsucc, rpred = hd.indice(g)
        deg = {x: len(succ[idx[x]]) + len(pred[idx[x]]) for x in L}
        r0 = sorted(L, key=lambda x: (-deg[x], x))[0]
        dom, _ = hd.dom_roots(n, pred, succ, [idx[r0]])
        domr, _ = hd.dom_roots(n, rpred, rsucc, [idx[r0]])
        _, ch = hd.idom_children(n, dom)
        _, chr_ = hd.idom_children(n, domr)
        out[pkg] = {
            "L": L,
            "idx": idx,
            "n": n,
            "succ": succ,
            "pred": pred,
            "rsucc": rsucc,
            "rpred": rpred,
            "dom": dom,
            "domr": domr,
            "ch": ch,
            "chr": chr_,
            "r0": r0,
        }
    return out


def subtree(ip, which, root_idx):
    dom = ip[which]
    idx = ip["idx"]
    return {x for x in ip["L"] if (dom[idx[x]] >> root_idx) & 1}


def child_arm(ip, which, w_idx, x_idx):
    dom = ip[which]
    ch = ip["ch"] if which == "dom" else ip["chr"]
    for c in ch[w_idx]:
        if (dom[x_idx] >> c) & 1:
            return c
    return None


def sombra_per_M(g, ip, u, v):
    la, M = hd.mba.lost_de_arista(g, u, v)
    idx, n = ip["idx"], ip["n"]
    roots = [idx[m] for m in M]
    dom, _ = hd.dom_roots(n, ip["pred"], ip["succ"], roots)
    domr, _ = hd.dom_roots(n, ip["rpred"], ip["rsucc"], roots)
    lost_idx = {idx[x] for x in la}
    iu, iv = idx[u], idx[v]
    subF = {i for i in lost_idx if (dom[i] >> iv) & 1}
    subR = {i for i in lost_idx if (domr[i] >> iu) & 1}
    F = lost_idx - hd.bfs_skip(roots, ip["succ"], iu, iv)
    R = lost_idx - hd.bfs_skip(roots, ip["rsucc"], iv, iu)
    return {
        "dc": len(la),
        "M": len(M),
        "F": len(F),
        "R": len(R),
        "ov": len(F & R),
        "postF": len(subF - F),
        "postR": len(subR - R),
        "sombraF": sorted(ip["L"][i - 1] for i in (subF - F)),
        "sombraR": sorted(ip["L"][i - 1] for i in (subR - R)),
    }


def espectro(g, u, v):
    la, M = hd.mba.lost_de_arista(g, u, v)
    ady2 = {k: set(ws) for k, ws in g["ady"].items()}
    ady2[u].discard(v)
    sccs = hd.prev.fp._scc(ady2)
    sccs_lost = [set(c) for c in sccs if set(c) & la]
    sizes = sorted((len(c) for c in sccs_lost), reverse=True)
    C2 = max(sccs_lost, key=len) if sccs_lost else set()
    return {
        "dc": len(la),
        "M": len(M),
        "n_ge2": len(sccs_lost),
        "max_ge2": sizes[0] if sizes else 0,
        "singletons": len(la) - sum(sizes),
        "terminal": not sccs_lost,
        "C2": sorted(C2),
        "C2_size": len(C2),
    }


def main():
    t0 = time.time()
    log("H_BRAZO_EXTINCION: cargando grafos")
    rows, grafos = hd.cargar()
    lost_by_edge, filas = hd.analizar_puentes(rows, grafos)
    fmap = {(x["pkg"], x["u"], x["v"]): x for x in filas}
    det = hd.enlaces(lost_by_edge, rows)
    info = info_paquetes(grafos)
    sap = hd.arts_bruto(grafos)
    log(f"  carga+puentes {time.time()-t0:.1f}s")

    edges = [(x["pkg"], x["u"], x["v"]) for x in filas]
    spec = {e: espectro(grafos[e[0]], e[1], e[2]) for e in edges}
    for e in edges:
        spec[e]["F"] = fmap[e]["F"]
        spec[e]["R"] = fmap[e]["R"]
        spec[e]["ov"] = fmap[e]["FR"]
    log(f"  espectro SCC {time.time()-t0:.1f}s")

    # ---------- H_NO_MIDDLE ----------
    ov_pos = [e for e, s in spec.items() if s["ov"] > 0]
    fyR = [e for e, s in spec.items() if s["F"] and s["R"]]
    no_middle = {
        "max_ov": max((s["ov"] for s in spec.values()), default=0),
        "n_ov_pos": len(ov_pos),
        "n_F_y_R": len(fyR),
        "ok": len(ov_pos) == 0,
    }

    # ---------- H_BRAZO_EXACTO ----------
    con = []
    sin = []
    patrones = Counter()
    simple_fail_pat = Counter()
    simple_ok = 0
    general_ok = 0
    full_lost = 0
    fallos = []
    for x in det:
        pkg = x["pkg"]
        ip = info[pkg]
        u, v, w = x["a"][1], x["b"][2], x["w"]
        iu, iv, iw = ip["idx"][u], ip["idx"][v], ip["idx"][w]
        la = lost_by_edge[tuple(x["a"])]
        lb = lost_by_edge[tuple(x["b"])]
        delta = len(lb) - len(la)
        cb = child_arm(ip, "dom", iw, iv)
        ca = child_arm(ip, "domr", iw, iu)
        fa = fmap[tuple(x["a"])]
        fb = fmap[tuple(x["b"])]
        pat = (fa["F"] == 0 and fa["R"] > 0, fb["F"] > 0 and fb["R"] == 0)
        patrones[pat] += 1
        if cb is None or ca is None:
            sin.append(x)
            continue
        sb = len(subtree(ip, "dom", cb))
        sa = len(subtree(ip, "domr", ca))
        stb = subtree(ip, "dom", cb)
        sta = subtree(ip, "domr", ca)
        full_eq = len(stb & lb) == sb and len(sta & la) == sa
        simple = (sb - sa) == delta
        general = (sb - sa - fa["F"]) == delta
        rec = {
            "pkg": pkg,
            "w": w,
            "a": x["a"],
            "b": x["b"],
            "delta": delta,
            "aFR": [fa["F"], fa["R"]],
            "bFR": [fb["F"], fb["R"]],
            "arm_a": {"nodo": u, "size": sa, "lost": len(sta & la)},
            "arm_b": {"nodo": v, "size": sb, "lost": len(stb & lb)},
            "full_eq_lost": full_eq,
            "simple_ok": simple,
            "general_ok": general,
            "patron": list(pat),
            "deg_b": list(x["deg_b"]),
            "sign_match": x["sign_match"],
        }
        con.append(rec)
        simple_ok += int(simple)
        general_ok += int(general)
        full_lost += int(full_eq)
        if not simple:
            simple_fail_pat[(fa["F"] > 0, fa["R"] > 0, fb["F"] > 0, fb["R"] > 0)] += 1
        if not general:
            fallos.append(rec)

    mismatches_all = [x for x in det if not x["sign_match"]]
    no_simple = [x for x in det if x["deg_b"] != (1, 1)]
    ex37 = [x for x in no_simple if not x["sign_match"]]
    extra_mis = [x for x in mismatches_all if x["deg_b"] == (1, 1)]
    detalle_42 = [r for r in con if not r["sign_match"]]
    brazo = {
        "n_enlaces": len(det),
        "con_brazos": len(con),
        "sin_brazos": len(sin),
        "simple_ok": simple_ok,
        "simple_fail": len(con) - simple_ok,
        "simple_fail_patterns": {str(k): v for k, v in simple_fail_pat.items()},
        "general_ok": general_ok,
        "general_fail": len(con) - general_ok,
        "full_eq_lost": full_lost,
        "mismatches_total": len(mismatches_all),
        "ex37": len(ex37),
        "extra_1_1": len(extra_mis),
        "mismatches_en_con": len(detalle_42),
        "mismatches_simple_ok": sum(1 for r in detalle_42 if r["simple_ok"]),
        "mismatches_general_ok": sum(1 for r in detalle_42 if r["general_ok"]),
        "patrones": {str(k): v for k, v in patrones.items()},
        "fallos_general": fallos,
        "detalle_42": detalle_42,
        "extra_1_1_detalle": [
            {
                "pkg": x["pkg"],
                "w": x["w"],
                "a": x["a"],
                "b": x["b"],
                "delta": x["delta"],
                "clase_lost": x["clase_lost"],
                "deg_b": list(x["deg_b"]),
            }
            for x in extra_mis
        ],
    }

    # ---------- H_PREFECT_UNICO ----------
    sombras = []
    for x in filas:
        if not (x["dom_ok"] and x["pdom_ok"]):
            e = (x["pkg"], x["u"], x["v"])
            s = sombra_per_M(grafos[x["pkg"]], info[x["pkg"]], x["u"], x["v"])
            s.update({"pkg": x["pkg"], "u": x["u"], "v": x["v"]})
            sombras.append(s)
    parciales = []
    for i in range(len(edges)):
        for j in range(i + 1, len(edges)):
            a = lost_by_edge[edges[i]]
            b = lost_by_edge[edges[j]]
            inter = a & b
            if inter and not (a <= b or b <= a):
                parciales.append(
                    {
                        "e1": list(edges[i]),
                        "e2": list(edges[j]),
                        "interseccion": len(inter),
                        "vertices": sorted({edges[i][1], edges[i][2], edges[j][1], edges[j][2]}),
                    }
                )
    shadow_vertices = set()
    for s in sombras:
        shadow_vertices |= {s["u"], s["v"]} | set(s["sombraF"]) | set(s["sombraR"])
    partial_vertices = set()
    for p in parciales:
        partial_vertices |= set(p["vertices"])
    shadow_edges = {(s["pkg"], s["u"], s["v"]) for s in sombras}
    partial_edges = set()
    for p in parciales:
        partial_edges.add(tuple(p["e1"]))
        partial_edges.add(tuple(p["e2"]))
    relay_edges = {e for e, s in spec.items() if not s["terminal"]}
    hinge_edges = {
        e for e in edges if e[1] in HINGES or e[2] in HINGES
    }
    prefect = {
        "sombras": sombras,
        "paquetes_sombra": dict(Counter(s["pkg"] for s in sombras)),
        "parciales_473": parciales,
        "n_parciales": len(parciales),
        "parciales_por_paquete": dict(Counter(p["e1"][0] for p in parciales)),
        "shadow_vertices": sorted(shadow_vertices),
        "interseccion_vertices": sorted(shadow_vertices & partial_vertices),
        "n_interseccion": len(shadow_vertices & partial_vertices),
        "sombras_en_parciales": sorted(shadow_edges & partial_edges),
        "parciales_con_relay": sum(
            1 for p in parciales if tuple(p["e1"]) in relay_edges or tuple(p["e2"]) in relay_edges
        ),
        "parciales_con_hinge": sum(
            1 for p in parciales if tuple(p["e1"]) in hinge_edges or tuple(p["e2"]) in hinge_edges
        ),
    }

    # ---------- H_SAP_EXTINCION ----------
    global_c = Counter("terminal" if s["terminal"] else "relevo" for s in spec.values())
    ex37_edges = set()
    for x in ex37:
        ex37_edges.add(tuple(x["a"]))
        ex37_edges.add(tuple(x["b"]))
    ex37_c = Counter(
        "terminal"
        if spec[tuple(x["a"])]["terminal"] and spec[tuple(x["b"])]["terminal"]
        else "relevo"
        for x in ex37
    )
    ff = [x for x in no_simple if not x["w_la"] and not x["w_lb"]]
    ff_eq = [x for x in ff if x["dc_a"] == x["dc_b"]]
    empates_c = Counter(
        "terminal"
        if spec[tuple(x["a"])]["terminal"] and spec[tuple(x["b"])]["terminal"]
        else "relevo"
        for x in ff_eq
    )
    relays = [
        {
            "edge": list(e),
            **spec[e],
            "en_ex37": e in ex37_edges,
            "en_parcial": e in partial_edges,
            "es_hinge": e[1] in HINGES or e[2] in HINGES,
        }
        for e in sorted(edges)
        if not spec[e]["terminal"]
    ]
    hinges_ext = {}
    for h in HINGES:
        pkg = HINGE_PKG[h]
        inc = [e for e in edges if e[0] == pkg and h in (e[1], e[2])]
        hinges_ext[h] = {
            "pkg": pkg,
            "n_aristas": len(inc),
            "relays": sum(1 for e in inc if not spec[e]["terminal"]),
            "terminal": sum(1 for e in inc if spec[e]["terminal"]),
            "es_SAP": h in sap[pkg],
        }
    blk = hd.bloque6(det, lost_by_edge, grafos)
    if blk.get("encontrado"):
        blk["spec_a"] = spec[tuple(blk["a"])]
        blk["spec_b"] = spec[tuple(blk["b"])]
    sap_ext = {
        "global": dict(global_c),
        "ex37": dict(ex37_c),
        "empates_100": dict(empates_c),
        "relays": relays,
        "n_relays": len(relays),
        "relays_en_ex37": sum(1 for r in relays if r["en_ex37"]),
        "ex37_con_relay": len(ex37) - ex37_c.get("terminal", 0),
        "bloque6": blk,
        "hinges": hinges_ext,
        "regla_relevo_implica_excepcion": f"{sum(1 for r in relays if r['en_ex37'])}/{len(relays)}",
        "regla_excepcion_implica_relevo": f"{len(ex37) - ex37_c.get('terminal', 0)}/{len(ex37)}",
    }

    # ---------- rutina unificada (demo 7 bisagras) ----------
    demo = {}
    for h in HINGES:
        pkg = HINGE_PKG[h]
        inc = [e for e in edges if e[0] == pkg and h in (e[1], e[2])]
        demo[h] = {
            "pkg": pkg,
            "es_SAP": h in sap[pkg],
            "aristas": [
                {
                    "edge": list(e),
                    "dc": spec[e]["dc"],
                    "F": fmap[e]["F"],
                    "R": fmap[e]["R"],
                    "ov": spec[e]["ov"],
                    "C2_size": spec[e]["C2_size"],
                    "terminal": spec[e]["terminal"],
                }
                for e in inc
            ],
        }

    verificaciones = {
        "473_puentes": len(filas) == 473,
        "384_enlaces": len(det) == 384,
        "H_NO_MIDDLE_473": no_middle["ok"],
        "H_BRAZO_168": len(con) == 168 and general_ok == 168,
        "H_BRAZO_147": simple_ok == 147,
        "H_BRAZO_full_lost_168": full_lost == 168,
        "H_BRAZO_42": len(detalle_42) == 42 and all(r["simple_ok"] for r in detalle_42),
        "H_BRAZO_37": len(ex37) == 37 and all(
            r["simple_ok"] for r in detalle_42 if not r["sign_match"] and r["deg_b"] != [1, 1]
        ),
        "H_PREFECT_UNICO_0_interseccion": prefect["n_interseccion"] == 0,
        "H_PREFECT_UNICO_sombras_2_1": prefect["paquetes_sombra"] == {"prefect": 2, "wandb": 1},
        "H_SAP_473": sum(global_c.values()) == 473,
        "H_SAP_empates_100_terminal": empates_c.get("terminal", 0) == 100,
        "H_SAP_ex37_23_14": ex37_c.get("terminal", 0) == 23
        and ex37_c.get("relevo", 0) == 14,
    }

    out = {
        "corte": "H_BRAZO_EXTINCION",
        "version": "v1",
        "medido_utc": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "entorno": {
            "python": sys.version.split()[0],
            "seed": hd.prev.SEED,
            "prior": str(hd.PRIOR),
        },
        "design_sha256": sha256_file(TARGET / "DISENO_H_BRAZO_EXTINCION.md"),
        "inputs_sha256": {
            "dominador_puentes_resultado.json": sha256_file(
                TARGET / "dominador_puentes_resultado.json"
            ),
            "medir_dominador_puentes.py": sha256_file(TARGET / "medir_dominador_puentes.py"),
            "fase_py.py": sha256_file(hd.prev.REPO_FASE_PY),
        },
        "H_NO_MIDDLE": {**no_middle, "nota": "lost(e) = F(e) ⊔ R(e)"},
        "H_BRAZO_EXACTO": brazo,
        "H_PREFECT_UNICO": prefect,
        "H_SAP_EXTINCION": sap_ext,
        "rutina_unificada": {"demo_hinges": demo},
        "verificaciones": verificaciones,
        "filas": [
            {
                **x,
                "n_ge2": spec[(x["pkg"], x["u"], x["v"])]["n_ge2"],
                "max_ge2": spec[(x["pkg"], x["u"], x["v"])]["max_ge2"],
                "singletons": spec[(x["pkg"], x["u"], x["v"])]["singletons"],
                "terminal": spec[(x["pkg"], x["u"], x["v"])]["terminal"],
                "C2_size": spec[(x["pkg"], x["u"], x["v"])]["C2_size"],
                "ov": spec[(x["pkg"], x["u"], x["v"])]["ov"],
                "es_SAP_u": x["u"] in sap[x["pkg"]],
                "es_SAP_v": x["v"] in sap[x["pkg"]],
            }
            for x in filas
        ],
        "enlaces": det,
    }
    return out


if __name__ == "__main__":
    out = main()
    log("escribiendo resultado")
    (TARGET / "brazo_extincion_resultado.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True)
    )
    log(json.dumps(
        {
            "H_NO_MIDDLE": out["H_NO_MIDDLE"],
            "H_BRAZO_EXACTO": {
                k: out["H_BRAZO_EXACTO"][k]
                for k in (
                    "con_brazos",
                    "sin_brazos",
                    "simple_ok",
                    "general_ok",
                    "full_eq_lost",
                    "mismatches_total",
                    "ex37",
                    "extra_1_1",
                    "mismatches_simple_ok",
                    "mismatches_general_ok",
                )
            },
            "H_PREFECT_UNICO": {
                k: out["H_PREFECT_UNICO"][k]
                for k in (
                    "paquetes_sombra",
                    "n_parciales",
                    "n_interseccion",
                    "parciales_por_paquete",
                    "parciales_con_relay",
                    "parciales_con_hinge",
                )
            },
            "H_SAP_EXTINCION": {
                k: out["H_SAP_EXTINCION"][k]
                for k in (
                    "global",
                    "ex37",
                    "empates_100",
                    "n_relays",
                    "relays_en_ex37",
                    "ex37_con_relay",
                    "regla_relevo_implica_excepcion",
                    "regla_excepcion_implica_relevo",
                )
            },
            "verificaciones": out["verificaciones"],
        },
        ensure_ascii=False,
        indent=1,
    ))
