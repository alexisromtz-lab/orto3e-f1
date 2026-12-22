#!/usr/bin/env python3.14
"""Corte H_DOMINADOR_PUENTES.

Dualidad Dom/PDom sobre los 473 puentes fuertes de los cuatro grafos congelados
(prefect, wandb, sentry-sdk, dbt-core). Solo lectura sobre la extraccion previa;
las salidas se escriben junto a este script (lanzamiento-corpus/leads-fase-py).

Definiciones (las del instrumento congelado):
  L = SCC mayor; M(e) = SCC mayor de G-e; lost(e) = L - M(e); dc = |lost|.
  F(e) = lost - Reach(M, G-e); R(e) = lost - Reach(M, (G-e)^R).
  Dom/PDom se calculan en G (con e presente) con raiz virtual rho -> M(e).
"""
import datetime
import hashlib
import json
import pathlib
import sys
import time
from collections import Counter, defaultdict

TARGET = pathlib.Path(__file__).resolve().parent
PRIOR = TARGET
sys.path.insert(0, str(PRIOR))
import medir_bisagra_ancla as mba  # noqa: E402
import medir_redundancia_peeler as prev  # noqa: E402

REPOS = ["prefect", "wandb", "sentry-sdk", "dbt-core"]
HINGES = [
    "wandb",
    "sentry_sdk",
    "wandb.sdk.artifacts.artifact",
    "prefect",
    "prefect.settings",
    "prefect.settings.models.root",
    "wandb.data_types",
]
HINGE_PKG = {
    "wandb": "wandb",
    "wandb.sdk.artifacts.artifact": "wandb",
    "wandb.data_types": "wandb",
    "sentry_sdk": "sentry-sdk",
    "prefect": "prefect",
    "prefect.settings": "prefect",
    "prefect.settings.models.root": "prefect",
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def log(msg):
    print(msg, flush=True)


def bfs_skip(roots, adj, a, b):
    """Alcanzabilidad desde roots saltando la arista a->b."""
    seen = set(roots)
    stack = list(roots)
    while stack:
        x = stack.pop()
        for y in adj[x]:
            if x == a and y == b:
                continue
            if y not in seen:
                seen.add(y)
                stack.append(y)
    return seen


def dom_roots(n, pred, succ, roots):
    """Dominadores con raiz virtual rho=0 conectada a roots. Devuelve mscaras."""
    allmask = (1 << n) - 1
    seen = [False] * n
    post = []
    for r in roots:
        if seen[r]:
            continue
        seen[r] = True
        stack = [(r, 0)]
        while stack:
            v, pi = stack[-1]
            if pi < len(succ[v]):
                w = succ[v][pi]
                stack[-1] = (v, pi + 1)
                if not seen[w]:
                    seen[w] = True
                    stack.append((w, 0))
            else:
                post.append(v)
                stack.pop()
    rpo = [0] + post[::-1]
    isroot = [False] * n
    for r in roots:
        isroot[r] = True
    dom = [0] * n
    dom[0] = 1
    for i in range(1, n):
        dom[i] = allmask
    passes = 0
    while True:
        changed = False
        passes += 1
        for i in rpo:
            if i == 0:
                continue
            m = allmask
            if isroot[i]:
                m &= 1
            for p in pred[i]:
                m &= dom[p]
            new = m | (1 << i)
            if new != dom[i]:
                dom[i] = new
                changed = True
        if not changed:
            break
    return dom, passes


def idom_children(n, dom):
    parent = [-1] * n
    for i in range(1, n):
        if dom[i] == 0:
            continue
        pc = dom[i].bit_count()
        m = dom[i] & ~(1 << i)
        cand = -1
        while m:
            lb = m & -m
            x = lb.bit_length() - 1
            m ^= lb
            if dom[x].bit_count() == pc - 1:
                cand = x
                break
        parent[i] = cand
    children = defaultdict(list)
    for i in range(1, n):
        p = parent[i]
        if p not in (-1, None):
            children[p].append(i)
    return parent, children


def cargar():
    fc = json.loads((PRIOR / "firma_capas_resultado.json").read_text())
    cr = json.loads((PRIOR / "corredor_retorno_resultado.json").read_text())
    rows = [
        r
        for p in cr["corredor_retorno_software"]["por_paquete"].values()
        for r in p["filas"]
    ]
    grafos = mba.cargar_grafos(fc)
    return rows, grafos


def indice(g):
    L = sorted(g["base"])
    idx = {name: i + 1 for i, name in enumerate(L)}
    n = len(L) + 1
    succ = [[] for _ in range(n)]
    pred = [[] for _ in range(n)]
    rsucc = [[] for _ in range(n)]
    rpred = [[] for _ in range(n)]
    for a in L:
        ia = idx[a]
        for b in g["ady"].get(a, ()):
            ib = idx.get(b)
            if ib is None:
                continue
            succ[ia].append(ib)
            pred[ib].append(ia)
            rsucc[ib].append(ia)
            rpred[ia].append(ib)
    return L, idx, n, succ, pred, rsucc, rpred


def analizar_puentes(rows, grafos):
    byu_p = Counter((r["pkg"], r["u"]) for r in rows)
    byv_p = Counter((r["pkg"], r["v"]) for r in rows)
    lost_by_edge = {}
    res = {}
    t0 = time.time()
    filas = []
    idxs = {pkg: indice(g) for pkg, g in grafos.items()}
    for k, r in enumerate(rows, 1):
        pkg, u, v = r["pkg"], r["u"], r["v"]
        g = grafos[pkg]
        L, idx, n, succ, pred, rsucc, rpred = idxs[pkg]
        la, M = mba.lost_de_arista(g, u, v)
        lost_by_edge[(pkg, u, v)] = la
        iu, iv = idx[u], idx[v]
        roots = [idx[m] for m in M]
        lost_idx = {idx[x] for x in la}
        dom, p1 = dom_roots(n, pred, succ, roots)
        domr, p2 = dom_roots(n, rpred, rsucc, roots)
        subdom = {i for i in lost_idx if (dom[i] >> iv) & 1}
        subp = {i for i in lost_idx if (domr[i] >> iu) & 1}
        adj = succ
        radj_adj = rsucc
        F = lost_idx - bfs_skip(roots, adj, iu, iv)
        R = lost_idx - bfs_skip(roots, radj_adj, iv, iu)
        preF = F - subdom
        postF = subdom - F
        preR = R - subp
        postR = subp - R
        filas.append(
            {
                "pkg": pkg,
                "u": u,
                "v": v,
                "dc": len(la),
                "M": len(M),
                "F": len(F),
                "R": len(R),
                "FR": len(F & R),
                "preF": len(preF),
                "postF": len(postF),
                "preR": len(preR),
                "postR": len(postR),
                "dom_ok": not preF and not postF,
                "pdom_ok": not preR and not postR,
                "dom_passes": p1,
                "pdom_passes": p2,
            }
        )
        if k % 50 == 0:
            log(f"  puentes {k}/{len(rows)} ({time.time()-t0:.1f}s)")
    return lost_by_edge, filas


def laminar(edges, conjuntos, linkset):
    vals = list(conjuntos)
    parciales = 0
    enlazados = 0
    ejemplos = []
    for i in range(len(vals)):
        a = vals[i]
        for j in range(i + 1, len(vals)):
            b = vals[j]
            inter = a & b
            if inter and not (a <= b or b <= a):
                parciales += 1
                if (edges[i], edges[j]) in linkset or (edges[j], edges[i]) in linkset:
                    enlazados += 1
                if len(ejemplos) < 5:
                    ejemplos.append(
                        {
                            "e1": list(edges[i]),
                            "e2": list(edges[j]),
                            "interseccion": len(inter),
                            "enlazados": (edges[i], edges[j]) in linkset
                            or (edges[j], edges[i]) in linkset,
                        }
                    )
    return parciales, enlazados, ejemplos


def enlaces(lost_by_edge, rows):
    links = mba.construir_enlaces(rows)
    byu_p = Counter((r["pkg"], r["u"]) for r in rows)
    byv_p = Counter((r["pkg"], r["v"]) for r in rows)
    det = []
    for a, b in links:
        pkg, u, w = a
        v = b[2]
        la = lost_by_edge[a]
        lb = lost_by_edge[b]
        delta = len(lb) - len(la)
        w_la = w in la
        w_lb = w in lb
        sign_match = (
            (delta > 0 and not w_la and w_lb)
            or (delta < 0 and w_la and not w_lb)
            or (delta == 0 and w_la == w_lb)
        )
        det.append(
            {
                "pkg": pkg,
                "a": list(a),
                "b": list(b),
                "w": w,
                "dc_a": len(la),
                "dc_b": len(lb),
                "delta": delta,
                "w_la": w_la,
                "w_lb": w_lb,
                "sign_match": sign_match,
                "clase_lost": mba.clasificar_lost(la, lb, w),
                "deg_b": (byu_p[(pkg, w)], byv_p[(pkg, w)]),
                "extra_b_n": len(lb - la),
            }
        )
    return det


def bloque6(det, lost_by_edge, grafos):
    cand = [
        x
        for x in det
        if x["pkg"] == "prefect"
        and x["extra_b_n"] == 6
        and x["deg_b"] == (1, 1)
        and x["delta"] == 6
    ]
    if not cand:
        return {"encontrado": False}
    x = cand[0]
    pkg, u, v = x["b"]
    la = lost_by_edge[tuple(x["a"])]
    lb = lost_by_edge[tuple(x["b"])]
    extra = sorted(lb - la)
    extra_set = set(extra)
    g = grafos[pkg]
    intra = sorted((a, b) for a, b in g["all_e"] if a in extra_set and b in extra_set)
    outd = Counter(a for a, _ in intra)
    ind = Counter(b for _, b in intra)
    ady = defaultdict(set)
    for a, b in intra:
        ady[a].add(b)
    comps = prev.fp._scc(ady)
    strong = len(comps) == 1 and len(comps[0]) == 6
    ciclo = (
        strong
        and len(intra) == 6
        and all(outd[n] == 1 for n in extra)
        and all(ind[n] == 1 for n in extra)
    )
    base = x["w"]

    def alcanza(n):
        seen = {n}
        st = [n]
        while st:
            y = st.pop()
            for z in ady.get(y, ()):
                if z not in seen:
                    seen.add(z)
                    st.append(z)
        return base in seen

    abanico = outd[base] == 0 and all(alcanza(n) for n in extra if n != base)
    return {
        "encontrado": True,
        "pkg": pkg,
        "a": x["a"],
        "b": x["b"],
        "w": x["w"],
        "base": base,
        "delta": x["delta"],
        "dc_a": x["dc_a"],
        "dc_b": x["dc_b"],
        "extra_b": extra,
        "extra_b_n": len(extra),
        "intra_aristas": [list(e) for e in intra],
        "intra_n": len(intra),
        "scc_inducida": [sorted(c) for c in comps],
        "fuerte": strong,
        "ciclo_6": ciclo,
        "abanico": abanico,
        "out_deg": {n: outd[n] for n in extra},
        "in_deg": {n: ind[n] for n in extra},
        "todos_prefect_internal": all(
            n.startswith("prefect._internal.") for n in extra
        ),
    }


def bisagras_fuertes(grafos):
    out = {}
    for pkg, g in grafos.items():
        L, idx, n, succ, pred, rsucc, rpred = indice(g)
        deg = {x: len(succ[idx[x]]) + len(pred[idx[x]]) for x in L}
        r0 = sorted(L, key=lambda x: (-deg[x], x))[0]
        dom, _ = dom_roots(n, pred, succ, [idx[r0]])
        domr, _ = dom_roots(n, rpred, rsucc, [idx[r0]])
        _, ch = idom_children(n, dom)
        _, chr_ = idom_children(n, domr)
        arts = []
        for i in range(1, n):
            nodo = L[i - 1]
            if nodo == r0:
                sap = len(ch[i]) >= 2 or len(chr_[i]) >= 2
            else:
                sap = len(ch[i]) >= 1 or len(chr_[i]) >= 1
            if sap:
                arts.append(
                    {
                        "nodo": nodo,
                        "hijos_dom": len(ch[i]),
                        "hijos_pdom": len(chr_[i]),
                        "ramificado": len(ch[i]) >= 2 or len(chr_[i]) >= 2,
                        "tamanos_dom": sorted(_tam(ch, i)),
                        "tamanos_pdom": sorted(_tam(chr_, i)),
                    }
                )
        out[pkg] = {"r0": r0, "n": len(arts), "nodos": arts}
    return out


def arts_bruto(grafos):
    """Puntos de articulacion fuertes por fuerza bruta: L-v no fuertemente conexo."""
    out = {}
    for pkg, g in grafos.items():
        L = set(g["base"])
        sap = set()
        for v in sorted(L):
            nodes = [x for x in L if x != v]
            ady = defaultdict(set)
            for a in nodes:
                for b in g["ady"].get(a, ()):
                    if b in L and b != v:
                        ady[a].add(b)
            comps = prev.fp._scc_todas(ady, nodes)
            mx = max((len(c) for c in comps), default=0)
            if mx != len(nodes):
                sap.add(v)
        out[pkg] = sap
    return out


def _tam(children, i):
    """Tamanos de los subarboles de los hijos directos de i."""
    res = []
    for c in children[i]:
        st = [c]
        seen = set()
        while st:
            x = st.pop()
            if x in seen:
                continue
            seen.add(x)
            st.extend(children[x])
        res.append(len(seen))
    return res


def main():
    t0 = time.time()
    log("H_DOMINADOR_PUENTES: cargando grafos congelados")
    rows, grafos = cargar()
    log(f"  {len(rows)} puentes; extraccion {time.time()-t0:.1f}s")

    lost_by_edge, filas = analizar_puentes(rows, grafos)
    log(f"  analisis de puentes {time.time()-t0:.1f}s")

    n473 = len(filas)
    dom_ok = sum(1 for x in filas if x["dom_ok"])
    pdom_ok = sum(1 for x in filas if x["pdom_ok"])
    ambos = sum(1 for x in filas if x["dom_ok"] and x["pdom_ok"])
    solo_F = sum(1 for x in filas if x["F"] and not x["R"])
    solo_R = sum(1 for x in filas if x["R"] and not x["F"])
    ambos_FR = sum(1 for x in filas if x["F"] and x["R"])
    nada = sum(1 for x in filas if not x["F"] and not x["R"])
    preF = sum(x["preF"] for x in filas)
    postF = sum(x["postF"] for x in filas)
    preR = sum(x["preR"] for x in filas)
    postR = sum(x["postR"] for x in filas)

    conj_edges = [(x["pkg"], x["u"], x["v"]) for x in filas]
    conj = [lost_by_edge[e] for e in conj_edges]
    det = enlaces(lost_by_edge, rows)
    linkset = {(tuple(x["a"]), tuple(x["b"])) for x in det}
    parciales, parciales_enlazados, ejemplos = laminar(conj_edges, conj, linkset)

    sound = all(x["preF"] == 0 and x["preR"] == 0 for x in filas)
    activo_ok = sum(
        1
        for x in filas
        if (not x["F"] or x["dom_ok"]) and (not x["R"] or x["pdom_ok"])
    )
    sombra_dom = sum(x["postF"] for x in filas if x["F"] == 0)
    sombra_pdom = sum(x["postR"] for x in filas if x["R"] == 0)
    simple = [
        x
        for x in det
        if x["deg_b"] == (1, 1)
        and x["clase_lost"] in ("identicos", "solo_bisagra")
    ]
    neg = [x for x in simple if x["delta"] == -1]
    zero = [x for x in simple if x["delta"] == 0]
    plus1 = [x for x in simple if x["delta"] == 1]
    b6 = [
        x
        for x in det
        if x["deg_b"] == (1, 1)
        and x["clase_lost"] == "anidado_mayor"
        and x["delta"] == 6
    ]
    no_simple = [x for x in det if x["deg_b"] != (1, 1)]
    ex37 = [x for x in no_simple if not x["sign_match"]]
    ff = [x for x in no_simple if not x["w_la"] and not x["w_lb"]]
    ff_eq = [x for x in ff if x["dc_a"] == x["dc_b"]]
    ff_neq = [x for x in ff if x["dc_a"] != x["dc_b"]]
    clase = Counter(x["clase_lost"] for x in det)
    # identidad de signo: delta = |lost_b|-|lost_a| = |M(a)| - |M(b)|
    sign_ok = 0
    sign_bad = []
    Mmap = {(x["pkg"], x["u"], x["v"]): x["M"] for x in filas}
    for x in det:
        ma = Mmap[tuple(x["a"])]
        mb = Mmap[tuple(x["b"])]
        d = ma - mb
        if (d > 0) - (d < 0) == (x["delta"] > 0) - (x["delta"] < 0):
            sign_ok += 1
        else:
            sign_bad.append((x["a"], x["b"], x["delta"], d))

    blk = bloque6(det, lost_by_edge, grafos)
    arts = bisagras_fuertes(grafos)
    bruto = arts_bruto(grafos)
    sap_cmp = {}
    for pkg in grafos:
        dom_set = {a["nodo"] for a in arts[pkg]["nodos"]}
        b = bruto[pkg]
        sap_cmp[pkg] = {
            "dom_n": len(dom_set),
            "bruto_n": len(b),
            "iguales": dom_set == b,
            "faltan_en_dom": sorted(b - dom_set)[:10],
            "sobran_en_dom": sorted(dom_set - b)[:10],
        }
    hinges_en_arts = {}
    for pkg in grafos:
        nodos = {a["nodo"] for a in arts[pkg]["nodos"]}
        hinges_en_arts[pkg] = {h: (h in nodos) for h in HINGES}

    verificaciones = {
        "473_puentes": n473 == 473,
        "H_RAIZ_473": all(x["dc"] == len(grafos[x["pkg"]]["base"]) - x["M"] for x in filas),
        "H_PROY_sound_473": sound,
        "H_PROY_activo_473": activo_ok == 473,
        "H_PROY_exacto_global": ambos,
        "H_PROY_exacto_473": ambos == 473,
        "H_LAMINAR_enlaces_0_parciales": clase.get("solapamiento_parcial", 0) == 0,
        "H_LAMINAR_473_parciales": parciales,
        "H_LAMINAR_473_enlazados": parciales_enlazados,
        "384_enlaces": len(det) == 384,
        "simple_122": len(simple) == 122,
        "deltas_25_91_6": (len(neg), len(zero), len(plus1)) == (25, 91, 6),
        "block6_1": len(b6) == 1,
        "ex37": len(ex37) == 37,
        "ex37_repos_29_4_4_0": Counter(x["pkg"] for x in ex37)
        == Counter({"wandb": 29, "prefect": 4, "sentry-sdk": 4}),
        "ff_eq_100": len(ff_eq) == 100 and all(x["sign_match"] for x in ff_eq),
        "ff_neq_37": len(ff_neq) == 37 and not any(x["sign_match"] for x in ff_neq),
        "clase_0_parciales_enlaces": clase.get("solapamiento_parcial", 0) == 0,
        "H_SIGNO_384": sign_ok == len(det),
        "block6_6_nodos": blk.get("extra_b_n", 0) == 6,
        "block6_abanico": blk.get("abanico", False),
        "H_BISAGRA_FUERTE_7": all(
            hinges_en_arts[HINGE_PKG[h]][h] for h in HINGES
        ),
        "H_BISAGRA_FUERTE_ILS": all(v["iguales"] for v in sap_cmp.values()),
    }

    out = {
        "corte": "H_DOMINADOR_PUENTES",
        "version": "v1",
        "medido_utc": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "entorno": {
            "python": sys.version.split()[0],
            "seed": prev.SEED,
            "prior": str(PRIOR),
        },
        "design_sha256": sha256_file(TARGET / "DISENO_H_DOMINADOR_PUENTES.md"),
        "inputs_sha256": {
            "medir_redundancia_peeler.py": sha256_file(PRIOR / "medir_redundancia_peeler.py"),
            "medir_bisagra_ancla.py": sha256_file(PRIOR / "medir_bisagra_ancla.py"),
            "firma_capas_resultado.json": sha256_file(PRIOR / "firma_capas_resultado.json"),
            "corredor_retorno_resultado.json": sha256_file(PRIOR / "corredor_retorno_resultado.json"),
            "fase_py.py": sha256_file(prev.REPO_FASE_PY),
        },
        "resumen_puentes": {
            "n": n473,
            "dom_ok": dom_ok,
            "pdom_ok": pdom_ok,
            "ambos_ok": ambos,
            "solo_F": solo_F,
            "solo_R": solo_R,
            "F_y_R": ambos_FR,
            "ni_F_ni_R": nada,
            "residuos_totales": {
                "preF": preF,
                "postF": postF,
                "preR": preR,
                "postR": postR,
            },
            "por_paquete": {
                pkg: {
                    "n": sum(1 for x in filas if x["pkg"] == pkg),
                    "dom_ok": sum(
                        1 for x in filas if x["pkg"] == pkg and x["dom_ok"]
                    ),
                    "pdom_ok": sum(
                        1 for x in filas if x["pkg"] == pkg and x["pdom_ok"]
                    ),
                }
                for pkg in REPOS
            },
        },
        "H_RAIZ": {
            "identidad": "|lost(e)| = |L| - |M(e)|",
            "ok": verificaciones["H_RAIZ_473"],
        },
        "H_PROY": {
            "definicion": "F = Subarbol_Dom(v)∩lost; R = Subarbol_PDom(u)∩lost",
            "sound_473": sound,
            "activo_ok_473": activo_ok,
            "exacto_ok": ambos,
            "dom_ok": dom_ok,
            "pdom_ok": pdom_ok,
            "residuos": {
                "preF": preF,
                "postF": postF,
                "preR": preR,
                "postR": postR,
            },
            "sombra_dom": sombra_dom,
            "sombra_pdom": sombra_pdom,
            "fallos": [
                x
                for x in filas
                if not (x["dom_ok"] and x["pdom_ok"])
            ][:20],
        },
        "H_LAMINAR": {
            "pares_parciales_473": parciales,
            "pares_parciales_473_enlazados": parciales_enlazados,
            "ejemplos": ejemplos,
            "enlaces_clase": dict(clase),
            "enlaces_parciales": clase.get("solapamiento_parcial", 0),
            "nota": "384/384 vale para enlaces; la familia global de 473 no es laminar",
        },
        "H_SIGNO": {
            "n_enlaces": len(det),
            "identidad": "sign(|lost_b|-|lost_a|) = sign(|M(a)|-|M(b)|)",
            "ok": sign_ok,
            "fallos": sign_bad[:20],
            "simple": len(simple),
            "neg": len(neg),
            "zero": len(zero),
            "plus1": len(plus1),
            "block6": len(b6),
            "no_simple": len(no_simple),
            "ex37": len(ex37),
            "ex37_por_repo": dict(Counter(x["pkg"] for x in ex37)),
            "ff": len(ff),
            "ff_eq": len(ff_eq),
            "ff_neq": len(ff_neq),
            "ex37_signos": {
                "+": sum(1 for x in ex37 if x["delta"] > 0),
                "-": sum(1 for x in ex37 if x["delta"] < 0),
                "0": sum(1 for x in ex37 if x["delta"] == 0),
            },
        },
        "H_BLOQUE6": blk,
        "H_BISAGRA_FUERTE": {
            "criterio": ">=2 hijos en Dom(r0) o PDom(r0) (Italiano-Laura-Santaroni)",
            "por_paquete": arts,
            "bruto_validacion": sap_cmp,
            "hinges_en_arts": hinges_en_arts,
        },
        "verificaciones": verificaciones,
        "filas": filas,
        "enlaces": det,
    }
    return out


if __name__ == "__main__":
    out = main()
    log("escribiendo resultado")
    (TARGET / "dominador_puentes_resultado.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True)
    )
    log(
        json.dumps(
            {
                "n": out["resumen_puentes"]["n"],
                "dom_ok": out["resumen_puentes"]["dom_ok"],
                "pdom_ok": out["resumen_puentes"]["pdom_ok"],
                "ambos_ok": out["resumen_puentes"]["ambos_ok"],
                "solo_F": out["resumen_puentes"]["solo_F"],
                "solo_R": out["resumen_puentes"]["solo_R"],
                "F_y_R": out["resumen_puentes"]["F_y_R"],
                "parciales_473": out["H_LAMINAR"]["pares_parciales_473"],
                "sign_ok": out["H_SIGNO"]["ok"],
                "block6_ciclo": out["H_BLOQUE6"].get("ciclo_6"),
                "verificaciones": out["verificaciones"],
            },
            ensure_ascii=False,
            indent=1,
        )
    )
