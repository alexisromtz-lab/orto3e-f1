#!/usr/bin/env python3
"""Corte corto H_REDUNDANCIA_PEELER / H_ANATOMIA_COLA / cierre H_RUNTIME_CUELLOS.

Solo lectura sobre grafos ya extraidos (scc/ex, multiplex_celegans/data,
grn_regulondb_2/NetworkRegulatorRegulator.tsv). Python 3.14.8, PYTHONHASHSEED=0.
No modifica tools/fase_py.py ni los recibos previos.
"""
import ast
import csv
import datetime
import hashlib
import itertools
import json
import math
import pathlib
import random
import statistics
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction

HERE = pathlib.Path(__file__).resolve().parent
SCRATCH_CUR = HERE.parent
PREV = pathlib.Path(
    "/private/tmp/commandcode-503/-Users-marlene/ddbbe8e7-dfa2-4646-929e-c8e2ebc2e0fe/scratchpad"
)
OLD = pathlib.Path(
    "/private/tmp/commandcode-503/-Users-marlene/9dbfaa80-28cd-4bf8-927e-89e6ef744746/scratchpad"
)
BASE = OLD / "scc" / "ex"
CE = PREV / "multiplex_celegans"
GRN = PREV / "grn_regulondb_2"
REPO_FASE_PY = pathlib.Path(__file__).resolve().with_name("fase_py.py")
sys.path.insert(0, str(HERE))
import metricas_null as mn  # noqa: E402

fp = mn.fp
SEED = 20261222
PERM_MC = 10000
EXACT_MAX = 50000
SOFTWARE = [
    ("dbt-core", BASE / "dbt_core"),
    ("prefect", BASE / "prefect"),
    ("wandb", BASE / "wandb"),
    ("sentry-sdk", BASE / "sentry_sdk"),
]
CATS = ["import", "deferred", "type", "multi"]


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def r6(x, nd=6):
    if x is None:
        return None
    if isinstance(x, float):
        if math.isnan(x):
            return None
        return round(x, nd)
    return x


def gini_or_none(vals):
    xs = sorted(float(x) for x in vals)
    n = len(xs)
    if n < 2:
        return None
    s = sum(xs)
    if s == 0:
        return 0.0
    return sum((2 * (i + 1) - n - 1) * v for i, v in enumerate(xs)) / (n * s)


def gini_shap(vals):
    xs = sorted(float(x) for x in vals)
    n = len(xs)
    if n < 2:
        return 0.0
    s = sum(xs)
    if s == 0:
        return 0.0
    return sum((2 * (i + 1) - n - 1) * v for i, v in enumerate(xs)) / (n * s)


def assign_strata(values, k=4):
    """Estratos por cuartiles de `values`; empates en el mismo estrato."""
    n = len(values)
    if n == 0:
        return []
    if k > n:
        k = n
    ordered = sorted(values)
    # umbrales en posiciones cuantiles; bisect_right mantiene empates juntos
    cuts = [ordered[min(n - 1, int(i * n / k))] for i in range(1, k)]
    # deduplicar cortes repetidos para no crear estratos vacios por empates
    cuts = sorted(set(cuts))
    return [bisect_right(cuts, v) for v in values]


def hypergeom_tail(N, K, n, x, direction):
    """P(X >= x) o P(X <= x) exacta para X ~ Hipergeom(N, K, n)."""
    if n == 0:
        if direction == "ge":
            return 1.0 if x <= 0 else 0.0
        return 1.0 if x >= 0 else 0.0
    lo = max(0, n - (N - K))
    hi = min(K, n)
    if x < lo:
        return 0.0 if direction == "le" else 1.0
    if x > hi:
        return 1.0 if direction == "le" else 0.0
    if direction == "ge":
        rng = range(x, hi + 1)
    else:
        rng = range(lo, x + 1)
    num = 0
    for i in rng:
        if 0 <= n - i <= N - K:
            num += math.comb(K, i) * math.comb(N - K, n - i)
    den = math.comb(N, n)
    return float(Fraction(num, den))


def extraer(raiz):
    """Misma extraccion congelada que los recibos v0.4.0."""
    modulos, colisiones = fp._indice(raiz)
    topes = {n.split(".")[0] for n in modulos}
    bases = [raiz / "src"] if (raiz / "src").is_dir() else []
    bases.append(raiz)
    aristas = {c: set() for c in fp.CLASES}
    for nombre in sorted(modulos):
        ruta = modulos[nombre]
        datos = ruta.read_bytes()
        try:
            arbol = ast.parse(datos, filename=str(ruta))
        except SyntaxError:
            continue
        lector = fp.Lector(nombre, ruta.name == "__init__.py", modulos, topes, bases)
        lector.visit(arbol)
        for c in fp.CLASES:
            for d in lector.aristas[c]:
                aristas[c].add((nombre, d))
    return set(modulos), aristas, modulos


def load_celegans():
    labels = [l.strip() for l in open(CE / "data" / "labels.csv") if l.strip()]
    nodos = set(labels)

    def layer(name):
        rows = list(csv.reader(open(CE / "data" / name)))
        assert len(rows) == len(labels) and all(len(r) == len(labels) for r in rows)
        return {
            (labels[i], labels[j])
            for i, row in enumerate(rows)
            for j, cell in enumerate(row)
            if float(cell) != 0 and i != j
        }

    chem = layer("Chem_headless.csv")
    gap = layer("Gap_headless.csv")
    assert all((b, a) in gap for a, b in gap)
    return nodos, chem, gap, labels


def carga_puentes(edges):
    ady = defaultdict(set)
    for o, d in edges:
        ady[o].add(d)
        ady.setdefault(d, set())
    cs = fp._scc(ady)
    L = set(sorted(cs, key=lambda c: (-len(c), c))[0]) if cs else set()
    return ady, L, len(L)


def lost_nodes_for_bridge(ady0, L, base, u, v):
    ady = {k: set(w) for k, w in ady0.items()}
    ady[u].discard(v)
    cs2 = fp._scc(ady)
    L2 = set(sorted(cs2, key=lambda c: (-len(c), c))[0]) if cs2 else set()
    return base - len(L2), L - L2, L2.issubset(L)


def rank_test_dc(records, strata=None, rng=None):
    """Prueba de permutacion/rangos sobre dc de los puentes, multi vs single.

    Estadistico T = mean(dc_single) - mean(dc_multi). Positivo => multi mas peeler.
    """
    dcs = [float(x["dc"]) for x in records]
    flags = [bool(x["multi"]) for x in records]
    n = len(dcs)
    k = sum(flags)
    ns = n - k
    out = {
        "n_bridges": n,
        "n_multi": k,
        "n_single": ns,
        "evaluable": bool(k >= 1 and ns >= 1),
    }
    if not out["evaluable"]:
        out["nota"] = "sin puentes en uno de los dos grupos"
        return out
    total = sum(dcs)
    mean_m = sum(d for d, f in zip(dcs, flags) if f) / k
    mean_s = sum(d for d, f in zip(dcs, flags) if not f) / ns
    t_obs = mean_s - mean_m
    # Mann-Whitney U (con empates)
    u_m = 0.0
    for dm, fm in zip(dcs, flags):
        if fm:
            for ds, fs in zip(dcs, flags):
                if not fs:
                    if dm < ds:
                        u_m += 1.0
                    elif dm == ds:
                        u_m += 0.5
    out.update(
        {
            "mean_dc_multi": r6(mean_m),
            "mean_dc_single": r6(mean_s),
            "median_dc_multi": r6(statistics.median([d for d, f in zip(dcs, flags) if f])),
            "median_dc_single": r6(statistics.median([d for d, f in zip(dcs, flags) if not f])),
            "peelers_multi": sum(1 for d, f in zip(dcs, flags) if f and d == 1),
            "peelers_single": sum(1 for d, f in zip(dcs, flags) if (not f) and d == 1),
            "frac_dc1_multi": r6(sum(1 for d, f in zip(dcs, flags) if f and d == 1) / k),
            "frac_dc1_single": r6(sum(1 for d, f in zip(dcs, flags) if (not f) and d == 1) / ns),
            "T_obs_single_minus_multi": r6(t_obs),
            "U_multi_menor_que_single": r6(u_m),
        }
    )
    if strata is None:
        combos = math.comb(n, k)
        if combos <= EXACT_MAX:
            vals = []
            for comb in itertools.combinations(range(n), k):
                sm = sum(dcs[i] for i in comb)
                vals.append((total - sm) / ns - sm / k)
            ge = sum(1 for v in vals if v >= t_obs - 1e-12)
            le = sum(1 for v in vals if v <= t_obs + 1e-12)
            p_ge = ge / len(vals)
            p_le = le / len(vals)
            method = "exacto"
            m = len(vals)
        else:
            ge = le = 0
            for _ in range(PERM_MC):
                sel = rng.sample(range(n), k)
                sm = sum(dcs[i] for i in sel)
                v = (total - sm) / ns - sm / k
                if v >= t_obs - 1e-12:
                    ge += 1
                if v <= t_obs + 1e-12:
                    le += 1
            p_ge = (1 + ge) / (1 + PERM_MC)
            p_le = (1 + le) / (1 + PERM_MC)
            method = f"permutacion_{PERM_MC}"
            m = PERM_MC
        out.update(
            {
                "tipo_prueba": method,
                "p_1_multi_menor": r6(p_ge),
                "p_1_multi_mayor": r6(p_le),
                "p_2_colas": r6(min(1.0, 2.0 * min(p_ge, p_le))),
                "permutaciones_o_combinaciones": m,
            }
        )
    else:
        # permutacion estratificada por grado: preserva cuantos multi hay por estrato
        assert len(strata) == n
        idx_by_s = defaultdict(list)
        for i, s in enumerate(strata):
            idx_by_s[s].append(i)
        k_by_s = {s: sum(1 for i in idl if flags[i]) for s, idl in idx_by_s.items()}
        ge = le = 0
        for _ in range(PERM_MC):
            sel = []
            for s, idl in idx_by_s.items():
                ks = k_by_s[s]
                if ks:
                    sel.extend(rng.sample(idl, ks))
            sm = sum(dcs[i] for i in sel)
            v = (total - sm) / ns - sm / k
            if v >= t_obs - 1e-12:
                ge += 1
            if v <= t_obs + 1e-12:
                le += 1
        p_ge = (1 + ge) / (1 + PERM_MC)
        p_le = (1 + le) / (1 + PERM_MC)
        out.update(
            {
                "tipo_prueba": f"permutacion_estratificada_grado_{PERM_MC}",
                "estratos_grado": {
                    str(s): {"n": len(idl), "k_multi": k_by_s[s]} for s, idl in sorted(idx_by_s.items())
                },
                "p_1_multi_menor_grado": r6(p_ge),
                "p_1_multi_mayor_grado": r6(p_le),
                "p_2_colas_grado": r6(min(1.0, 2.0 * min(p_ge, p_le))),
            }
        )
    return out


def spearman_perm(xs, ys, rng, mc=5000):
    n = len(xs)
    if n < 3:
        return None
    def rank(vals):
        order = sorted(range(n), key=lambda i: vals[i])
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1.0
            for t in range(i, j + 1):
                ranks[order[t]] = avg
            i = j + 1
        return ranks
    rx = rank(xs)
    ry = rank(ys)
    def corr(a, b):
        ma = sum(a) / n
        mb = sum(b) / n
        num = sum((u - ma) * (v - mb) for u, v in zip(a, b))
        da = math.sqrt(sum((u - ma) ** 2 for u in a))
        db = math.sqrt(sum((v - mb) ** 2 for v in b))
        return num / (da * db) if da and db else 0.0
    obs = corr(rx, ry)
    ge = le = 0
    perm_y = ry[:]
    for _ in range(mc):
        rng.shuffle(perm_y)
        c = corr(rx, perm_y)
        if c >= obs - 1e-12:
            ge += 1
        if c <= obs + 1e-12:
            le += 1
    p_ge = (1 + ge) / (1 + mc)
    p_le = (1 + le) / (1 + mc)
    return {
        "rho": r6(obs),
        "p_2_colas": r6(min(1.0, 2.0 * min(p_ge, p_le))),
        "n": n,
        "mc": mc,
    }


def interface_analysis(items, indicator_funcs, rng):
    """items: [{'u','v','multi','stratum'}]. Indicadores booleanos por arista."""
    N = len(items)
    K = sum(1 for it in items if it["multi"])
    out = {"N_edges": N, "K_multi": K, "base_multi_frac": r6(K / N) if N else None, "indicators": {}}
    if K == 0 or K == N:
        out["nota"] = "sin aristas multi o sin single-layer"
        return out
    # precomputar strata
    strata_items = defaultdict(list)
    for idx, it in enumerate(items):
        strata_items[it["stratum"]].append(idx)
    for name, fn in indicator_funcs.items():
        flags = [bool(fn(it)) for it in items]
        nI = sum(flags)
        x = sum(1 for it, fl in zip(items, flags) if it["multi"] and fl)
        p_multi = x / K
        p_single = (nI - x) / (N - K)
        # tasas por estrato y base condicionada (peso = masa multi del estrato)
        sdetail = {}
        p_single_cond_num = 0.0
        for s, idxs in sorted(strata_items.items(), key=lambda kv: str(kv[0])):
            ns = len(idxs)
            ks = sum(1 for i in idxs if items[i]["multi"])
            nIs = sum(1 for i in idxs if flags[i])
            xs = sum(1 for i in idxs if items[i]["multi"] and flags[i])
            rate_s = (nIs - xs) / (ns - ks) if ns - ks else None
            rate_m = xs / ks if ks else None
            p_single_cond_num += (ks / K) * (nIs / ns) if ks else 0.0
            sdetail[str(s)] = {
                "n": ns,
                "k_multi": ks,
                "n_indicador": nIs,
                "x_multi_indicador": xs,
                "rate_single": r6(rate_s),
                "rate_multi": r6(rate_m),
            }
        p_single_cond = p_single_cond_num
        ratio_cond = (p_multi / p_single_cond) if p_single_cond > 0 else None
        # permutacion estratificada: preserva k por estrato
        ge = le = 0
        # preparar listas de flags por estrato
        flags_by_s = {s: [flags[i] for i in idxs] for s, idxs in strata_items.items()}
        ks_by_s = {s: sum(1 for i in idxs if items[i]["multi"]) for s, idxs in strata_items.items()}
        for _ in range(PERM_MC):
            x_null = 0
            for s, flist in flags_by_s.items():
                ks = ks_by_s[s]
                if ks:
                    sample = rng.sample(range(len(flist)), ks)
                    x_null += sum(1 for i in sample if flist[i])
            rate_null = x_null / K
            if rate_null >= p_multi - 1e-12:
                ge += 1
            if rate_null <= p_multi + 1e-12:
                le += 1
        p_hi = (1 + ge) / (1 + PERM_MC)
        p_lo = (1 + le) / (1 + PERM_MC)
        out["indicators"][name] = {
            "n_con_indicador": nI,
            "x_multi_con_indicador": x,
            "rate_multi": r6(p_multi),
            "rate_single": r6(p_single),
            "rate_single_condicionada_grado": r6(p_single_cond),
            "ratio_multi_single": r6(p_multi / p_single) if p_single > 0 else None,
            "ratio_multi_single_condicionado": r6(ratio_cond),
            "hypergeom_p_hi": r6(hypergeom_tail(N, K, nI, x, "ge")),
            "hypergeom_p_lo": r6(hypergeom_tail(N, K, nI, x, "le")),
            "perm_p_hi_grado": r6(p_hi),
            "perm_p_lo_grado": r6(p_lo),
            "perm_p_2colas_grado": r6(min(1.0, 2.0 * min(p_hi, p_lo))),
            "estratos": sdetail,
        }
    return out


def phase_attribution(bridge_records):
    """Composicion por fase de fracturas/peelers y atribucion del gini_cuts."""
    vals_by_cat = {c: [] for c in CATS}
    counts_by_cat = Counter()
    for rec in bridge_records:
        c = rec["cat"]
        if c not in vals_by_cat:
            vals_by_cat[c] = []
        vals_by_cat[c].append(float(rec["dc"]))
    all_dcs = [float(r["dc"]) for r in bridge_records]
    full_gini = gini_or_none(all_dcs)
    fr_counts = Counter(r["cat"] for r in bridge_records if r["dc"] > 1)
    peel_counts = Counter(r["cat"] for r in bridge_records if r["dc"] == 1)
    cat_info = {}
    for c in CATS:
        vals = vals_by_cat.get(c, [])
        cat_info[c] = {
            "n_bridges": len(vals),
            "sum_dc": int(sum(vals)) if vals else 0,
            "n_fracturas": fr_counts.get(c, 0),
            "n_peelers": peel_counts.get(c, 0),
            "gini_solo_categoria": r6(gini_or_none(vals)),
            "share_n": r6(len(vals) / len(bridge_records)) if bridge_records else None,
            "share_sum_dc": r6(sum(vals) / sum(all_dcs)) if all_dcs and sum(all_dcs) else None,
            "share_exceso_dc": r6(
                sum(v - 1 for v in vals) / (sum(all_dcs) - len(all_dcs))
            )
            if (sum(all_dcs) - len(all_dcs)) > 0
            else None,
        }
    # top-k composicion
    for k in (5, 10):
        top = bridge_records[:k]
        cat_info[f"top{k}"] = {
            "n": len(top),
            "por_categoria": dict(Counter(r["cat"] for r in top)),
            "imp_def_single": sum(1 for r in top if r["cat"] in ("import", "deferred")),
            "multi": sum(1 for r in top if r["cat"] == "multi"),
            "type": sum(1 for r in top if r["cat"] == "type"),
        }
    # Shapley exacto de gini por las 4 categorias
    cats_present = CATS[:]
    phi = {c: 0.0 for c in cats_present}
    for c in cats_present:
        others = [x for x in cats_present if x != c]
        for r in range(len(others) + 1):
            for S in itertools.combinations(others, r):
                S = set(S)
                w = math.factorial(r) * math.factorial(len(cats_present) - 1 - r) / math.factorial(
                    len(cats_present)
                )
                vals_s = [v for cc in cats_present if cc in S for v in vals_by_cat.get(cc, [])]
                vals_sc = [
                    v for cc in cats_present if (cc in S or cc == c) for v in vals_by_cat.get(cc, [])
                ]
                phi[c] += w * (gini_shap(vals_sc) - gini_shap(vals_s))
    imp_def_vals = vals_by_cat.get("import", []) + vals_by_cat.get("deferred", [])
    other_vals = vals_by_cat.get("type", []) + vals_by_cat.get("multi", [])
    return {
        "categorias": cat_info,
        "gini_cuts": r6(full_gini),
        "gini_import_deferred_single": r6(gini_or_none(imp_def_vals)),
        "gini_resto_type_multi": r6(gini_or_none(other_vals)),
        "shapley_gini": {c: r6(phi[c]) for c in cats_present},
        "shapley_pct_gini": {
            c: r6(100.0 * phi[c] / full_gini) if full_gini else None for c in cats_present
        },
        "shapley_import_deferred_pct": r6(100.0 * (phi.get("import", 0.0) + phi.get("deferred", 0.0)) / full_gini)
        if full_gini
        else None,
        "imp_def_single": {
            "n_bridges": len(imp_def_vals),
            "n_share_pct": r6(100.0 * len(imp_def_vals) / len(bridge_records)) if bridge_records else None,
            "sum_dc": int(sum(imp_def_vals)),
            "sum_dc_share_pct": r6(100.0 * sum(imp_def_vals) / sum(all_dcs)) if all_dcs else None,
            "exceso_dc": sum(v - 1 for v in imp_def_vals),
            "exceso_dc_share_pct": r6(
                100.0 * sum(v - 1 for v in imp_def_vals) / (sum(all_dcs) - len(all_dcs))
            )
            if (sum(all_dcs) - len(all_dcs)) > 0
            else None,
            "top5_share": r6(
                sum(1 for r in bridge_records[:5] if r["cat"] in ("import", "deferred")) / min(5, len(bridge_records))
            )
            if bridge_records
            else None,
            "top10_share": r6(
                sum(1 for r in bridge_records[:10] if r["cat"] in ("import", "deferred")) / min(10, len(bridge_records))
            )
            if bridge_records
            else None,
        },
        "verificacion_sum_shapley_igual_gini": r6(sum(phi.values()) - (full_gini or 0.0)),
    }


def longest_fracture_chain(fractures):
    """Cadena dirigida simple mas larga en aristas de fractura (u->v)."""
    if not fractures:
        return {
            "chain_index_edges": 0,
            "chain_nodes": 1,
            "primary_chain": [],
            "n_cadenas_maximas": 0,
            "ciclos_fractura": [],
            "top5_in_chain": 0,
            "top5_frac": None,
        }
    adj = defaultdict(set)
    nodes = set()
    for u, v in fractures:
        adj[u].add(v)
        adj[v]  # asegura nodo
        nodes.add(u)
        nodes.add(v)
    cycles = [sorted(c) for c in fp._scc(adj)]
    best_len = 0
    best_paths = []

    def dfs(x, path, visited):
        nonlocal best_len, best_paths
        L = len(path)
        if L > best_len:
            best_len = L
            best_paths = [list(path)]
        elif L == best_len and L > 0 and len(best_paths) < 200:
            best_paths.append(list(path))
        for y in sorted(adj.get(x, ())):
            if y not in visited:
                visited.add(y)
                path.append((x, y))
                dfs(y, path, visited)
                path.pop()
                visited.remove(y)

    for s in sorted(nodes):
        dfs(s, [], {s})
    best_paths.sort()
    primary = best_paths[0] if best_paths else []
    return {
        "chain_index_edges": best_len,
        "chain_index_nodes": best_len + 1 if best_len else 0,
        "primary_chain": [[u, v] for u, v in primary],
        "n_cadenas_maximas": len(best_paths),
        "cadenas_maximas_muestra": [[[u, v] for u, v in p] for p in best_paths[:5]],
        "ciclos_fractura": cycles,
    }


def analyze_software_graph(name, raiz, seed_idx):
    nodos, ars, modulos = extraer(raiz)
    layers = {"import": ars["import"], "deferred": ars["deferred"], "type": ars["type"]}
    all_e = set().union(*layers.values())
    memberships = {e: [lab for lab, es in layers.items() if e in es] for e in all_e}
    multi = {e for e, m in memberships.items() if len(m) >= 2}
    # verificar contra recibos previos
    scc_info = fp._metricas_scc(all_e, nodos)
    pf = mn.fast_puentes(all_e, nodos)
    prior = json.load(open(PREV / "software_multiplex" / f"{name}.json"))
    diag = prior["diagnostico"]
    emp = prior["emp"]
    checks = {
        "N": len(nodos) == diag["N"],
        "E_unique": len(all_e) == diag["E_unique"],
        "SCC": scc_info["scc_mayor"] == emp["scc"],
        "B": pf["n"] == emp["bridges"],
        "peelers": pf["peelers"] == emp["peelers"],
        "fracturas": pf["fracturas"] == emp["fracturas"],
        "max_dcmax": pf["max_dcmax"] == emp["max_dcmax"],
        "residual": pf["residual"] == emp["residual"],
    }
    assert all(checks.values()), (name, checks)
    # grados en la union
    indeg = Counter(d for _, d in all_e)
    outdeg = Counter(o for o, _ in all_e)
    deg = {v: indeg[v] + outdeg[v] for v in nodos}
    for u, v in all_e:
        deg.setdefault(u, indeg[u] + outdeg[u])
        deg.setdefault(v, indeg[v] + outdeg[v])
    # puentes
    bridge_records = []
    for u, v, dc in pf["puentes"]:
        m = memberships[(u, v)]
        cat = "multi" if len(m) >= 2 else m[0]
        bridge_records.append({"u": u, "v": v, "dc": dc, "multi": len(m) >= 2, "members": m, "cat": cat})
    bridge_records.sort(key=lambda x: (-x["dc"], x["u"], x["v"]))
    # grados de aristas para estratos
    bridge_strata = assign_strata([deg[r["u"]] + deg[r["v"]] for r in bridge_records], 4)
    all_sorted = sorted(all_e)
    all_strata = assign_strata([deg[u] + deg[v] for u, v in all_sorted], 4)
    items = [
        {"u": u, "v": v, "multi": (u, v) in multi, "stratum": all_strata[i], "pkg": name}
        for i, (u, v) in enumerate(all_sorted)
    ]
    # metadata funcs
    def is_init(node):
        return modulos[node].name == "__init__.py"

    def is_public(node):
        return all(not p.startswith("_") for p in node.split("."))

    ind_funcs = {
        "toca_init": lambda it: is_init(it["u"]) or is_init(it["v"]),
        "origen_init": lambda it: is_init(it["u"]),
        "destino_init": lambda it: is_init(it["v"]),
        "toca_publico": lambda it: is_public(it["u"]) or is_public(it["v"]),
        "publico_ambos": lambda it: is_public(it["u"]) and is_public(it["v"]),
    }
    rng_rank = random.Random(SEED + 101 * seed_idx + 1)
    rank = rank_test_dc(bridge_records, rng=rng_rank)
    rng_rank_g = random.Random(SEED + 101 * seed_idx + 2)
    rank_g = rank_test_dc(bridge_records, strata=bridge_strata, rng=rng_rank_g)
    rng_if = random.Random(SEED + 101 * seed_idx + 3)
    iface = interface_analysis(items, ind_funcs, rng_if)
    # Spearman dc vs grado de arista en puentes
    sp = spearman_perm(
        [r["dc"] for r in bridge_records],
        [deg[r["u"]] + deg[r["v"]] for r in bridge_records],
        random.Random(SEED + 101 * seed_idx + 4),
        3000,
    )
    # top4 lost nodes + overlap
    ady0, L, base = carga_puentes(all_e)
    top4 = bridge_records[:4]
    union_lost = set()
    per = []
    for r in top4:
        dc2, lost, subset = lost_nodes_for_bridge(ady0, L, base, r["u"], r["v"])
        assert dc2 == r["dc"], (name, r, dc2)
        assert subset, (name, r)
        union_lost |= lost
        per.append({"u": r["u"], "v": r["v"], "dc": r["dc"], "lost_n": len(lost)})
    sum_top4 = sum(r["dc"] for r in top4)
    overlap = {
        "top4": per,
        "union_lost_n": len(union_lost),
        "sum_dc_top4": sum_top4,
        "O4": r6(len(union_lost) / sum_top4) if sum_top4 else None,
        "nota": "|union nodos_perdidos(top4)| / sum dcmax(top4)",
    }
    # cadena de fracturas
    fr_edges = [(r["u"], r["v"]) for r in bridge_records if r["dc"] > 1]
    chain = longest_fracture_chain(fr_edges)
    top5_edges = {(r["u"], r["v"]) for r in bridge_records[:5]}
    chain_edges = {tuple(e) for e in chain["primary_chain"]}
    chain["top5_in_chain"] = len(top5_edges & chain_edges)
    chain["top5_frac"] = r6(len(top5_edges & chain_edges) / 5.0)
    if len(chain["cadenas_maximas_muestra"]) > 1:
        fr_fracs = []
        for p in chain["cadenas_maximas_muestra"]:
            ce = {tuple(e) for e in p}
            fr_fracs.append(round(len(top5_edges & ce) / 5.0, 6))
        chain["top5_frac_rango_cadenas_maximas"] = [min(fr_fracs), max(fr_fracs)]
    # atribucion por fase
    attribution = phase_attribution(bridge_records)
    return {
        "nombre": name,
        "N": len(nodos),
        "E_union": len(all_e),
        "SCC": scc_info["scc_mayor"],
        "bridges": pf["n"],
        "peelers": pf["peelers"],
        "fracturas": pf["fracturas"],
        "max_dcmax": pf["max_dcmax"],
        "residual": pf["residual"],
        "multi_edges": len(multi),
        "base_multi_frac": r6(len(multi) / len(all_e)),
        "verificacion_recibo_previo": checks,
        "puentes_multi": [r for r in bridge_records if r["multi"]],
        "top5": bridge_records[:5],
        "rank_test_dc": rank,
        "rank_test_dc_grado": rank_g,
        "spearman_dc_grado_puentes": sp,
        "interface": iface,
        "anatomia_cola": {"top4_overlap": overlap, "chain": chain},
        "atribucion_fase": attribution,
        "items_para_pool": items,
        "modulos_meta": {n: {"es_init": modulos[n].name == "__init__.py", "publico": is_public(n)} for n in nodos},
    }


def class_lex(name):
    if name[-1].isdigit():
        return name.rstrip("0123456789")
    if name[-1] in ("L", "R") and len(name) > 2:
        return name[:-1]
    return name


def analyze_celegans(seed_idx):
    nodos, chem, gap, labels = load_celegans()
    multi = chem & gap
    scc_info = fp._metricas_scc(chem, nodos)
    pf = mn.fast_puentes(chem, nodos)
    assert len(nodos) == 279 and len(chem) == 2217 and scc_info["scc_mayor"] == 251
    assert pf["n"] == 32 and pf["peelers"] == 24 and pf["fracturas"] == 8 and pf["max_dcmax"] == 7
    layers = {"Chem": chem, "Gap": gap}
    bridge_records = []
    for u, v, dc in pf["puentes"]:
        mem = [lab for lab, es in layers.items() if (u, v) in es]
        cat = "multi" if len(mem) >= 2 else "Chem"
        bridge_records.append(
            {"u": u, "v": v, "dc": dc, "multi": len(mem) >= 2, "members": mem, "cat": cat}
        )
    bridge_records.sort(key=lambda x: (-x["dc"], x["u"], x["v"]))
    # grados en Chem (grafo analizado)
    indeg = Counter(d for _, d in chem)
    outdeg = Counter(o for o, _ in chem)
    deg = {v: indeg[v] + outdeg[v] for v in nodos}
    bridge_strata = assign_strata([deg[r["u"]] + deg[r["v"]] for r in bridge_records], 4)
    chem_sorted = sorted(chem)
    chem_strata = assign_strata([deg[u] + deg[v] for u, v in chem_sorted], 4)
    items = [
        {"u": u, "v": v, "multi": (u, v) in multi, "stratum": chem_strata[i]}
        for i, (u, v) in enumerate(chem_sorted)
    ]
    # SCC mayor
    ady0, L, base = carga_puentes(chem)
    assert base == 251
    ind_funcs = {
        "cruce_SCC": lambda it: ((it["u"] in L) != (it["v"] in L)),
        "misma_clase": lambda it: class_lex(it["u"]) == class_lex(it["v"]),
    }
    iface = interface_analysis(items, ind_funcs, random.Random(SEED + 101 * seed_idx + 3))
    # pares de clase
    pair_total = Counter()
    pair_multi = Counter()
    for u, v in chem:
        key = (class_lex(u), class_lex(v))
        pair_total[key] += 1
        if (u, v) in multi:
            pair_multi[key] += 1
    pair_rows = []
    K = len(multi)
    N = len(chem)
    for pair, tot in pair_total.items():
        x = pair_multi[pair]
        if x == 0:
            continue
        p_multi = x / K
        p_single = (tot - x) / (N - K)
        pair_rows.append(
            {
                "par_clase": [pair[0], pair[1]],
                "n_total": tot,
                "n_multi": x,
                "rate_multi": r6(p_multi),
                "rate_single": r6(p_single),
                "ratio": r6(p_multi / p_single) if p_single > 0 else None,
                "hypergeom_p_hi": r6(hypergeom_tail(N, K, tot, x, "ge")),
            }
        )
    pair_rows.sort(key=lambda r: (-r["n_multi"], -(r["ratio"] or 0), r["par_clase"]))
    # clases tocadas
    class_total = Counter()
    class_multi = Counter()
    for u, v in chem:
        cu, cv = class_lex(u), class_lex(v)
        for c in {cu, cv}:
            class_total[c] += 1
            if (u, v) in multi:
                class_multi[c] += 1
    class_rows = []
    for c, tot in class_total.items():
        x = class_multi[c]
        if x == 0:
            continue
        p_m = x / K
        p_s = (tot - x) / (N - K)
        class_rows.append(
            {
                "clase": c,
                "n_total": tot,
                "n_multi": x,
                "rate_multi": r6(p_m),
                "rate_single": r6(p_s),
                "ratio": r6(p_m / p_s) if p_s > 0 else None,
            }
        )
    class_rows.sort(key=lambda r: (-r["n_multi"], -(r["ratio"] or 0), r["clase"]))
    def hhi(counts):
        s = sum(counts.values())
        return r6(sum((v / s) ** 2 for v in counts.values())) if s else None
    top5_pairs_multi = sum(v for _, v in pair_multi.most_common(5))
    top5_pairs_total = sum(v for _, v in pair_total.most_common(5))
    # rank tests
    rank = rank_test_dc(bridge_records, rng=random.Random(SEED + 101 * seed_idx + 1))
    rank_g = rank_test_dc(
        bridge_records, strata=bridge_strata, rng=random.Random(SEED + 101 * seed_idx + 2)
    )
    sp = spearman_perm(
        [r["dc"] for r in bridge_records],
        [deg[r["u"]] + deg[r["v"]] for r in bridge_records],
        random.Random(SEED + 101 * seed_idx + 4),
        3000,
    )
    # top4 overlap
    top4 = bridge_records[:4]
    union_lost = set()
    per = []
    for r in top4:
        dc2, lost, subset = lost_nodes_for_bridge(ady0, L, base, r["u"], r["v"])
        assert dc2 == r["dc"] and subset, (r, dc2, subset)
        union_lost |= lost
        per.append({"u": r["u"], "v": r["v"], "dc": r["dc"], "lost_n": len(lost)})
    sum_top4 = sum(r["dc"] for r in top4)
    overlap = {
        "top4": per,
        "union_lost_n": len(union_lost),
        "sum_dc_top4": sum_top4,
        "O4": r6(len(union_lost) / sum_top4) if sum_top4 else None,
    }
    fr_edges = [(r["u"], r["v"]) for r in bridge_records if r["dc"] > 1]
    chain = longest_fracture_chain(fr_edges)
    top5_edges = {(r["u"], r["v"]) for r in bridge_records[:5]}
    chain_edges = {tuple(e) for e in chain["primary_chain"]}
    chain["top5_in_chain"] = len(top5_edges & chain_edges)
    chain["top5_frac"] = r6(len(top5_edges & chain_edges) / 5.0)
    if len(chain["cadenas_maximas_muestra"]) > 1:
        fr_fracs = []
        for p in chain["cadenas_maximas_muestra"]:
            ce = {tuple(e) for e in p}
            fr_fracs.append(round(len(top5_edges & ce) / 5.0, 6))
        chain["top5_frac_rango_cadenas_maximas"] = [min(fr_fracs), max(fr_fracs)]
    return {
        "nombre": "C. elegans (Chem)",
        "N": len(nodos),
        "E_union": len(chem),
        "SCC": scc_info["scc_mayor"],
        "bridges": pf["n"],
        "peelers": pf["peelers"],
        "fracturas": pf["fracturas"],
        "max_dcmax": pf["max_dcmax"],
        "residual": pf["residual"],
        "multi_edges": len(multi),
        "base_multi_frac": r6(len(multi) / len(chem)),
        "puentes_multi": [r for r in bridge_records if r["multi"]],
        "top5": bridge_records[:5],
        "rank_test_dc": rank,
        "rank_test_dc_grado": rank_g,
        "spearman_dc_grado_puentes": sp,
        "interface": iface,
        "pares_clase": {
            "top_pares_por_multi": pair_rows[:15],
            "pares_con_mas_de_un_multi": [r for r in pair_rows if r["n_multi"] >= 2][:25],
            "hhi_pares_multi": hhi(pair_multi),
            "hhi_pares_single": hhi({k: v - pair_multi.get(k, 0) for k, v in pair_total.items()}),
            "top5_pares_share_multi": r6(top5_pairs_multi / K),
            "top5_pares_share_total": r6(top5_pairs_total / N),
        },
        "clases_tocadas": class_rows[:15],
        "anatomia_cola": {"top4_overlap": overlap, "chain": chain},
    }


def analyze_regulondb():
    """Exploratorio con enmienda de esquema (NetworkRegulatorRegulator)."""
    tsv = GRN / "NetworkRegulatorRegulator.tsv"
    with open(tsv, newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert len(rows) == 594
    src_col, dst_col = "1)regulatorId", "4)regulatedId"
    edges = []
    for r in rows:
        u, v = r[src_col].strip(), r[dst_col].strip()
        assert u and v
        edges.append((u, v))
    nodos = set()
    for u, v in edges:
        nodos.add(u)
        nodos.add(v)
    N, E = len(nodos), len(edges)
    loops = [e for e in edges if e[0] == e[1]]
    nonloops = [e for e in edges if e[0] != e[1]]
    assert N == 243 and E == 594 and len(loops) == 135
    prior = json.load(open(GRN / "grn2_resultado.json"))
    assert prior["emp"]["scc"] == 36 and prior["diagnostico_construccion"]["lazos"] == 135
    # SCC y L
    adj = defaultdict(set)
    for u, v in nonloops:
        adj[u].add(v)
        adj.setdefault(v, set())
    comps = fp._scc(adj)
    L = set(sorted(comps, key=lambda c: (-len(c), c))[0])
    assert len(L) == 36
    # particion completa
    comp_of = {}
    for i, c in enumerate(comps):
        for v in c:
            comp_of[v] = i
    nxt = len(comps)
    for v in sorted(nodos):
        if v not in comp_of:
            comp_of[v] = nxt
            nxt += 1
    # nodos frontera
    frontier_scc = set()
    frontier_L = set()
    for u, v in nonloops:
        if comp_of[u] != comp_of[v]:
            frontier_scc.add(u)
            frontier_scc.add(v)
        if (u in L) != (v in L):
            if u in L:
                frontier_L.add(u)
            if v in L:
                frontier_L.add(v)
    # nodos con solo lazo (sin aristas no-lazo incidentes)
    nodos_no_lazo_conectados = set()
    for u, v in nonloops:
        nodos_no_lazo_conectados.add(u)
        nodos_no_lazo_conectados.add(v)
    solo_lazo = nodos - nodos_no_lazo_conectados
    # grados
    indeg = Counter(d for _, d in edges)
    outdeg = Counter(o for o, _ in edges)
    grado = {v: indeg[v] + outdeg[v] for v in nodos}
    sorted_deg = sorted(grado.values())
    idx90 = int(math.floor(0.9 * (N - 1)))
    umbral90 = sorted_deg[idx90]
    hubs = {v for v in nodos if grado[v] >= umbral90}
    loop_counts = Counter(u for u, v in loops)
    loop_nodes = set(loop_counts)
    nonloop_nodes = nodos - loop_nodes
    assert len(loop_nodes) == 135
    # atributos nodales
    attrs = {
        "hub_p90": hubs,
        "frontera_scc": frontier_scc,
        "frontera_L": frontier_L,
        "en_SCC_mayor": L,
    }
    rng = random.Random(SEED + 9001)
    # estratos de grado para permutacion condicionada (nodos)
    node_list = sorted(nodos)
    node_deg_vals = [grado[v] for v in node_list]
    node_strata = assign_strata(node_deg_vals, 4)
    attr_results = {}
    for name, aset in attrs.items():
        n_attr = len(aset)
        x = len(loop_nodes & aset)
        # tabla 2x2
        a = x
        b = len(loop_nodes) - x
        c = len(nonloop_nodes & aset)
        d = len(nonloop_nodes) - c
        or_ = ((a + 0.5) * (d + 0.5)) / ((b + 0.5) * (c + 0.5))
        p_hi = hypergeom_tail(N, 135, n_attr, x, "ge")
        p_lo = hypergeom_tail(N, 135, n_attr, x, "le")
        res = {
            "n_nodos_con_atributo": n_attr,
            "lazos_en_atributo": x,
            "lazos_total": 135,
            "tasa_entre_nodos_con_lazo": r6(x / 135),
            "tasa_entre_nodos_sin_lazo": r6(c / 108),
            "tasa_base_condicionada_grado": None,
            "ratio_condicionado": None,
            "or_haldane": r6(or_),
            "hypergeom_p_hi": r6(p_hi),
            "hypergeom_p_lo": r6(p_lo),
            "tabla_2x2": {"lazo_si_attr_si": a, "lazo_si_attr_no": b, "lazo_no_attr_si": c, "lazo_no_attr_no": d},
        }
        if name in ("frontera_scc", "frontera_L", "en_SCC_mayor", "hub_p90"):
            # base condicionada por cuartiles de grado (peso = masa de lazos del estrato)
            strata_nodes = defaultdict(list)
            for i, s in enumerate(node_strata):
                strata_nodes[s].append(node_list[i])
            flags_attr = {v: (v in aset) for v in node_list}
            loops_flag = {v: (v in loop_nodes) for v in node_list}
            k_by_s = {s: sum(1 for v in vs if loops_flag[v]) for s, vs in strata_nodes.items()}
            p_cond = 0.0
            strata_detail = {}
            for s, vs in sorted(strata_nodes.items()):
                ns = len(vs)
                ks = k_by_s[s]
                nAs = sum(1 for v in vs if flags_attr[v])
                xs = sum(1 for v in vs if flags_attr[v] and loops_flag[v])
                rate_s = xs / ks if ks else None
                p_cond += (ks / 135) * (nAs / ns) if ks else 0.0
                strata_detail[str(s)] = {
                    "n": ns,
                    "k_lazos": ks,
                    "n_atributo": nAs,
                    "x_lazos_atributo": xs,
                    "rate_lazos": r6(rate_s),
                    "rate_nodos": r6(nAs / ns),
                }
            res["tasa_base_condicionada_grado"] = r6(p_cond)
            res["ratio_condicionado"] = r6((x / 135) / p_cond) if p_cond > 0 else None
            res["estratos_grado"] = strata_detail
        if name in ("frontera_scc", "frontera_L", "en_SCC_mayor"):
            # permutacion estratificada por grado de nodos: preserva #lazos por estrato
            obs_rate_loop = x / 135
            ge = le = 0
            for _ in range(PERM_MC):
                sel = []
                for s, vs in strata_nodes.items():
                    ks = k_by_s[s]
                    if ks:
                        sel.extend(rng.sample(vs, ks))
                x_null = sum(1 for v in sel if flags_attr[v])
                rate_null = x_null / 135
                if rate_null >= obs_rate_loop - 1e-12:
                    ge += 1
                if rate_null <= obs_rate_loop + 1e-12:
                    le += 1
            res.update(
                {
                    "perm_p_hi_grado": r6((1 + ge) / (1 + PERM_MC)),
                    "perm_p_lo_grado": r6((1 + le) / (1 + PERM_MC)),
                    "perm_p_2colas_grado": r6(min(1.0, 2.0 * min((1 + ge) / (1 + PERM_MC), (1 + le) / (1 + PERM_MC)))),
                }
            )
        attr_results[name] = res
    # grado de nodos con vs sin lazo
    deg_loops = [grado[v] for v in sorted(loop_nodes)]
    deg_non = [grado[v] for v in sorted(nonloop_nodes)]
    mean_l = sum(deg_loops) / len(deg_loops)
    mean_n = sum(deg_non) / len(deg_non)
    # permutacion de etiquetas loop sobre nodos para diferencia de medias de grado
    all_deg_list = [grado[v] for v in node_list]
    obs_diff = mean_l - mean_n
    ge = le = 0
    for _ in range(PERM_MC):
        sel = set(rng.sample(range(N), 135))
        ml = sum(all_deg_list[i] for i in sel) / 135
        mn_ = sum(all_deg_list[i] for i in range(N) if i not in sel) / 108
        d_ = ml - mn_
        if d_ >= obs_diff - 1e-12:
            ge += 1
        if d_ <= obs_diff + 1e-12:
            le += 1
    sp = spearman_perm(
        [1 if v in loop_nodes else 0 for v in node_list],
        node_deg_vals,
        random.Random(SEED + 9002),
        3000,
    )
    return {
        "caracter": "exploratorio con enmienda de esquema (RegulonDB v14.5.1 NetworkRegulatorRegulator)",
        "N": N,
        "E": E,
        "lazos": 135,
        "lazos_frac": r6(135 / E),
        "SCC": 36,
        "scc_n": len(comps),
        "nodos_frontera_scc": len(frontier_scc),
        "nodos_frontera_L": len(frontier_L),
        "nodos_en_L": len(L),
        "nodos_solo_lazo": len(solo_lazo),
        "lazos_en_nodos_solo_lazo": len(loop_nodes & solo_lazo),
        "umbral_hub_p90": umbral90,
        "n_hubs_p90": len(hubs),
        "nodos_con_lazo": len(loop_nodes),
        "lazos_multipor_nodo": {k: v for k, v in loop_counts.items() if v > 1},
        "atributos_nodales": attr_results,
        "grado_loop_vs_noloop": {
            "mean_grado_con_lazo": r6(mean_l),
            "mean_grado_sin_lazo": r6(mean_n),
            "median_grado_con_lazo": r6(statistics.median(deg_loops)),
            "median_grado_sin_lazo": r6(statistics.median(deg_non)),
            "diff_medias": r6(obs_diff),
            "perm_p_hi_con_mayor_grado": r6((1 + ge) / (1 + PERM_MC)),
            "perm_p_lo": r6((1 + le) / (1 + PERM_MC)),
            "perm_p_2colas": r6(min(1.0, 2.0 * min((1 + ge) / (1 + PERM_MC), (1 + le) / (1 + PERM_MC)))),
        },
        "spearman_lazo_grado": sp,
        "top_hubs": sorted(
            [
                {"nodo": v, "grado": grado[v], "tiene_lazo": v in loop_nodes}
                for v in hubs
            ],
            key=lambda x: (-x["grado"], x["nodo"]),
        )[:12],
    }


def main():
    design_path = HERE / "DISENO_H_REDUNDANCIA_PEELER.md"
    result = {
        "medido_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "nota": "corte exploratorio H_REDUNDANCIA_PEELER / H_ANATOMIA_COLA / cierre H_RUNTIME_CUELLOS",
        "python": sys.version.split()[0],
        "design_sha256": sha256_file(design_path),
        "seeds": {"base": SEED, "perm_mc": PERM_MC, "exact_max": EXACT_MAX},
        "inputs_sha256": {
            "fase_py.py": sha256_file(REPO_FASE_PY),
            "Chem_headless.csv": sha256_file(CE / "data" / "Chem_headless.csv"),
            "Gap_headless.csv": sha256_file(CE / "data" / "Gap_headless.csv"),
            "labels.csv": sha256_file(CE / "data" / "labels.csv"),
            "NetworkRegulatorRegulator.tsv": sha256_file(GRN / "NetworkRegulatorRegulator.tsv"),
            "grn2_resultado.json": sha256_file(GRN / "grn2_resultado.json"),
            "acoplamiento_resultado.json": sha256_file(PREV / "H_ACOPLAMIENTO_COLA" / "acoplamiento_resultado.json"),
        },
        "paquetes": {},
    }
    pool_items = []
    for idx, (name, raiz) in enumerate(SOFTWARE):
        res = analyze_software_graph(name, raiz, idx)
        pool_items.extend(res.pop("items_para_pool"))
        # keep module metadata only summary? guardar solo en JSON como dict por paquete no necesario; quitar
        res.pop("modulos_meta", None)
        result["paquetes"][name] = res
        print(
            f"{name}: N={res['N']} E={res['E_union']} SCC={res['SCC']} B={res['bridges']} "
            f"multiB={len(res['puentes_multi'])} O4={res['anatomia_cola']['top4_overlap']['O4']} "
            f"chain={res['anatomia_cola']['chain']['chain_index_edges']} "
            f"top5chain={res['anatomia_cola']['chain']['top5_frac']}"
        )
    # C. elegans
    ce_res = analyze_celegans(len(SOFTWARE))
    result["celegans_chem"] = ce_res
    print(
        f"C.elegans Chem: N={ce_res['N']} E={ce_res['E_union']} SCC={ce_res['SCC']} B={ce_res['bridges']} "
        f"multiB={len(ce_res['puentes_multi'])} O4={ce_res['anatomia_cola']['top4_overlap']['O4']} "
        f"chain={ce_res['anatomia_cola']['chain']['chain_index_edges']} "
        f"top5chain={ce_res['anatomia_cola']['chain']['top5_frac']}"
    )
    # Pooled software interface test: strata = package x quartile
    # Need regenerate items with package metadata to compute indicators; re-run extraction quickly
    pool_items_full = []
    for name, raiz in SOFTWARE:
        nodos, ars, modulos = extraer(raiz)
        layers = {k: ars[k] for k in ("import", "deferred", "type")}
        all_e = set().union(*layers.values())
        multi = {e for e in all_e if sum(1 for es in layers.values() if e in es) >= 2}
        indeg = Counter(d for _, d in all_e)
        outdeg = Counter(o for o, _ in all_e)
        deg = {v: indeg[v] + outdeg[v] for v in nodos}
        for u, v in all_e:
            deg.setdefault(u, indeg[u] + outdeg[u])
            deg.setdefault(v, indeg[v] + outdeg[v])
        es = sorted(all_e)
        strata = assign_strata([deg[u] + deg[v] for u, v in es], 4)
        def is_init(node):
            return modulos[node].name == "__init__.py"
        def is_public(node):
            return all(not p.startswith("_") for p in node.split("."))
        for i, (u, v) in enumerate(es):
            pool_items_full.append(
                {
                    "u": u,
                    "v": v,
                    "multi": (u, v) in multi,
                    "stratum": (name, strata[i]),
                    "pkg": name,
                    "is_init_u": is_init(u),
                    "is_init_v": is_init(v),
                    "public_u": is_public(u),
                    "public_v": is_public(v),
                }
            )
    pool_inds = {
        "toca_init": lambda it: it["is_init_u"] or it["is_init_v"],
        "origen_init": lambda it: it["is_init_u"],
        "destino_init": lambda it: it["is_init_v"],
        "toca_publico": lambda it: it["public_u"] or it["public_v"],
        "publico_ambos": lambda it: it["public_u"] and it["public_v"],
    }
    pooled = interface_analysis(pool_items_full, pool_inds, random.Random(SEED + 7777))
    result["software_pooled_interface"] = pooled
    result["regulondb"] = analyze_regulondb()
    # Runtime control summary table compacta
    runtime_rows = {}
    top5_total_impdef = 0
    top5_total_multi = 0
    top5_total_type = 0
    top5_total = 0
    for name in [s[0] for s in SOFTWARE]:
        a = result["paquetes"][name]["atribucion_fase"]
        cats = a["categorias"]
        row = {
            "fracturas": {c: cats[c]["n_fracturas"] for c in CATS},
            "peelers": {c: cats[c]["n_peelers"] for c in CATS},
            "gini_cuts": a["gini_cuts"],
            "imp_def_single": a["imp_def_single"],
            "shapley_pct_gini": a["shapley_pct_gini"],
            "shapley_import_deferred_pct": a["shapley_import_deferred_pct"],
            "top5_categorias": cats["top5"]["por_categoria"],
            "top5_imp_def_single": cats["top5"]["imp_def_single"],
            "top5_multi": cats["top5"]["multi"],
            "top5_type": cats["top5"]["type"],
        }
        runtime_rows[name] = row
        top5_total += cats["top5"]["n"]
        top5_total_impdef += cats["top5"]["imp_def_single"]
        top5_total_multi += cats["top5"]["multi"]
        top5_total_type += cats["top5"]["type"]
    result["cierre_runtime_cuellos"] = {
        "tabla": runtime_rows,
        "top5_agregado": {
            "n_top5": top5_total,
            "imp_def_single": top5_total_impdef,
            "frac_imp_def_single": r6(top5_total_impdef / top5_total) if top5_total else None,
            "multi": top5_total_multi,
            "type": top5_total_type,
        },
    }
    out_json = HERE / "redundancia_peeler_resultado.json"
    out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print("\nregulondb loops hub/frontier:")
    for k, v in result["regulondb"]["atributos_nodales"].items():
        print(
            k,
            "loops_en_attr=",
            v["lazos_en_atributo"],
            "tasa_lazo=",
            v["tasa_entre_nodos_con_lazo"],
            "tasa_sin=",
            v["tasa_entre_nodos_sin_lazo"],
            "OR=",
            v["or_haldane"],
            "p_hi=",
            v["hypergeom_p_hi"],
        )
    print("grado loop vs noloop", result["regulondb"]["grado_loop_vs_noloop"])
    print("top5 agregado", result["cierre_runtime_cuellos"]["top5_agregado"])
    print("saved", out_json)


if __name__ == "__main__":
    main()
