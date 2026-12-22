#!/usr/bin/env python3
"""Utilidades exactas de métricas y nulos usadas en los recibos de v0.4.0.

`fast_puentes` reproduce _puentes_fuertes de tools/fase_py.py @ v0.4.0
(verificado contra la implementación de referencia en los 7 paquetes chicos,
los 4 grandes y Chem de C. elegans). `swap_null` es el nulo de grados
dirigidos simple (10*E intentos por réplica). `swap_null_undirected` es el
análogo no dirigido para la capa gap.
"""
import importlib.util
import pathlib

REPO_FASE_PY = pathlib.Path(__file__).resolve().with_name("fase_py.py")
_spec = importlib.util.spec_from_file_location("fase_py", REPO_FASE_PY)
fp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fp)


def fast_puentes(aristas, nodos):
    aristas = set(aristas)
    ady = {}
    for o, d in aristas:
        ady.setdefault(o, set()).add(d)
        ady.setdefault(d, set())
    cs = fp._scc(ady)
    base_scc = max((len(c) for c in cs), default=0)
    base_vacio = {
        "n": 0, "peelers": 0, "fracturas": 0, "sin_cambio_cmax": 0,
        "max_dcmax": 0, "residual": base_scc, "puentes": [],
    }
    if not cs:
        return base_vacio
    L = set(sorted(cs, key=lambda c: (-len(c), c))[0])
    base_scc = len(L)
    intra = sorted((o, d) for o, d in aristas if o in L and d in L and o != d)

    def hay_camino_evitando(u, v):
        pila = [u]
        vistos = {u}
        while pila:
            x = pila.pop()
            for y in ady.get(x, ()):
                if x == u and y == v:
                    continue
                if y == v:
                    return True
                if y not in vistos:
                    vistos.add(y)
                    pila.append(y)
        return False

    puentes = []
    for o, d in intra:
        if hay_camino_evitando(o, d):
            continue
        ady[o].discard(d)
        cs2 = fp._scc(ady)
        cmax2 = max((len(c) for c in cs2), default=0)
        ady[o].add(d)
        dc = base_scc - cmax2
        puentes.append((o, d, dc))
    if not puentes:
        return base_vacio
    resto = aristas - {(o, d) for o, d, _ in puentes}
    m3 = fp._metricas_scc(resto, nodos)
    return {
        "n": len(puentes),
        "peelers": sum(1 for _, _, dc in puentes if dc == 1),
        "fracturas": sum(1 for _, _, dc in puentes if dc > 1),
        "sin_cambio_cmax": sum(1 for _, _, dc in puentes if dc == 0),
        "max_dcmax": max(dc for _, _, dc in puentes),
        "residual": m3["scc_mayor"],
        "puentes": puentes,
    }


def swap_null(nodos, edges, rng, attempts_factor=10):
    elist = list(edges)
    eset = set(elist)
    E = len(elist)
    for _ in range(attempts_factor * E):
        i = rng.randrange(E)
        j = rng.randrange(E)
        if i == j:
            continue
        a, b = elist[i]
        c, d = elist[j]
        if a == d or c == b or a == c or b == d:
            continue
        if (a, d) in eset or (c, b) in eset:
            continue
        eset.discard((a, b)); eset.discard((c, d))
        eset.add((a, d)); eset.add((c, b))
        elist[i] = (a, d); elist[j] = (c, b)
    return eset


def swap_null_undirected(nodos, edges_und, rng, attempts_factor=20):
    """Nulo de grados no dirigidos simple por doble intercambio de aristas."""
    elist = [tuple(e) for e in edges_und]
    eset = set(elist)
    E = len(elist)
    for _ in range(attempts_factor * E):
        i = rng.randrange(E)
        j = rng.randrange(E)
        if i == j:
            continue
        a, b = elist[i]
        c, d = elist[j]
        if len({a, b, c, d}) < 4:
            continue
        # intercambio (a,b),(c,d) -> (a,c),(b,d)
        n1 = (a, c) if a < c else (c, a)
        n2 = (b, d) if b < d else (d, b)
        if n1 == n2 or n1 in eset or n2 in eset:
            continue
        eset.discard((a, b) if a < b else (b, a))
        eset.discard((c, d) if c < d else (d, c))
        eset.add(n1); eset.add(n2)
        elist[i] = n1; elist[j] = n2
    return eset


def deg_sigs(edges):
    ins = {}
    outs = {}
    for a, b in edges:
        outs[a] = outs.get(a, 0) + 1
        ins[b] = ins.get(b, 0) + 1
    return ins, outs


def deg_und_sig(edges_und):
    deg = {}
    for a, b in edges_und:
        deg[a] = deg.get(a, 0) + 1
        deg[b] = deg.get(b, 0) + 1
    return deg


def pct_below(sorted_values, x):
    lo, hi = 0, len(sorted_values)
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_values[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return round(100.0 * lo / len(sorted_values), 1)


def resumen_nulo(vals, emp):
    vals = sorted(vals)
    import statistics
    return {
        "emp": emp,
        "mediana": statistics.median(vals),
        "media": round(statistics.fmean(vals), 3),
        "delta": emp - statistics.median(vals),
        "percentil": pct_below(vals, emp),
        "p25": vals[len(vals) // 4],
        "p75": vals[3 * len(vals) // 4],
        "min": vals[0],
        "max": vals[-1],
    }
