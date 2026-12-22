#!/usr/bin/env python3.14
"""Proyeccion de H_DIRECCION a un paquete fuera del corpus congelado.

Reutiliza la extraccion y el analisis del corpus, pero construye el grafo de un
paquete nuevo en memoria. No escribe en leads-fase-py ni en el corpus.

Uso:
    python3.14 proyectar_direccion.py --name requests --path /ruta/a/requests
"""
import argparse
import importlib.metadata as md
import json
import pathlib
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import medir_redundancia_peeler as prev  # noqa: E402
import medir_dominador_puentes as mdp  # noqa: E402
import medir_brazo_extincion as mbe  # noqa: E402


def lado(x):
    if x["F"] > 0 and x["R"] > 0:
        return "both"
    if x["F"] > 0:
        return "forward_only"
    if x["R"] > 0:
        return "return_only"
    return "neither"


def grafo_de(nombre, raiz):
    nodos, aristas, modulos = prev.extraer(raiz)
    layers = {k: set(aristas[k]) for k in ("import", "deferred", "type")}
    all_e = set().union(*layers.values())
    items = {
        e: "+".join(k for k in ("import", "deferred", "type") if e in layers[k])
        for e in all_e
    }
    out, inn = defaultdict(set), defaultdict(set)
    for a, b in all_e:
        out[a].add(b)
        inn[b].add(a)
    ady, big, scc_n = prev.carga_puentes(all_e)
    return {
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--path", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    raiz = pathlib.Path(args.path).resolve()
    if not raiz.is_dir():
        raise SystemExit(f"no existe: {raiz}")
    try:
        version = md.version(args.name)
    except md.PackageNotFoundError:
        version = None

    g = grafo_de(args.name, raiz)
    pf = prev.mn.fast_puentes(g["all_e"], g["nodos"])
    rows = [{"pkg": args.name, "u": u, "v": v} for u, v, _ in pf["puentes"]]
    lost_by_edge, filas = mdp.analizar_puentes(rows, {args.name: g})

    for x in filas:
        x["lado"] = lado(x)
        spec = mbe.espectro(g, x["u"], x["v"])
        x.update({
            k: spec[k]
            for k in ("n_ge2", "max_ge2", "singletons", "terminal", "C2_size")
        })
    terminal = sum(1 for x in filas if x["terminal"])
    relay = len(filas) - terminal
    part = Counter(x["lado"] for x in filas)
    relay_edges = [
        {"u": x["u"], "v": x["v"], "dc": x["dc"], "F": x["F"],
         "R": x["R"], "C2": x["C2_size"]}
        for x in filas if x["C2_size"] > 0
    ]
    checks = {
        "terminal_equals_c2_zero": all(
            x["terminal"] == (x["C2_size"] == 0) for x in filas
        ),
        "c2_implies_forward_only": all(
            x["lado"] == "forward_only" for x in filas if x["C2_size"] > 0
        ),
        "r_implies_terminal": all(
            x["C2_size"] == 0 for x in filas if x["R"] > 0
        ),
        "n_bridges_matches_fast_puentes": len(rows) == pf["n"],
    }
    out = {
        "name": args.name,
        "version": version,
        "path": str(raiz),
        "N": g["N"],
        "E_union": g["E_union"],
        "SCC": g["SCC"],
        "base": len(g["base"]),
        "bridges": len(rows),
        "terminal": terminal,
        "relay": relay,
        "partition": dict(part),
        "relay_edges": relay_edges,
        "checks": checks,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    if args.out:
        pathlib.Path(args.out).write_text(
            json.dumps(out, indent=2, ensure_ascii=False) + "\n"
        )


if __name__ == "__main__":
    main()
