#!/usr/bin/env python3.14
# SPDX-License-Identifier: GPL-3.0-or-later
"""Medicion de relevo de puentes sobre wheels_29 (mismo snapshot que ORTO 3E).

Reutiliza el instrumento congelado:
  - prev.extraer (fase_py v0.4.0, sha256 52585d9f...)
  - fast_puentes
  - mdp.analizar_puentes
  - mbe.espectro
Uso:
  python3.14 -B medir_relevo_wheels.py --wheels-dir DIR --out relevo_wheels_29.json
El grafo de referencia por defecto es `datos/grafos_29.json` (o `--ref`).
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import sys
import time
from collections import Counter, defaultdict

HERE = pathlib.Path(__file__).resolve().parent
INSTRUMENTO = HERE / "instrumento"
if not INSTRUMENTO.is_dir():
    INSTRUMENTO = HERE.parent / "instrumento"
sys.path.insert(0, str(INSTRUMENTO))

import medir_redundancia_peeler as prev  # noqa: E402
import medir_dominador_puentes as mdp  # noqa: E402
import medir_brazo_extincion as mbe  # noqa: E402
import medir_bisagra_ancla as mba  # noqa: E402
import proyectar_direccion as pd  # noqa: E402

_SAFE_CALLS = {"n": 0}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _lost_seguro(g, u, v):
    """Igual que mba.lost_de_arista salvo cs vacio (sin SCC > 1 tras quitar e).

    En ese caso, por definicion, el SCC mayor restante es vacio y lost = base.
    No modifica el modulo congelado; se inyecta solo en este proceso.
    """
    ady2 = {k: set(ws) for k, ws in g["ady"].items()}
    if v in ady2.get(u, ()):
        ady2[u].discard(v)
    cs = prev.fp._scc(ady2)
    if not cs:
        _SAFE_CALLS["n"] += 1
        return set(g["base"]), set()
    big = set(sorted(cs, key=lambda c: (-len(c), sorted(c)[0] if c else ""))[0])
    return g["base"] - big, big


mba.lost_de_arista = _lost_seguro


def construir_enlaces_local(rows):
    """Mismo criterio que mba.construir_enlaces, restringido a un solo paquete."""
    links = []
    byu = defaultdict(list)
    for r in rows:
        byu[r["u"]].append(r)
    for r in rows:
        a = (r["pkg"], r["u"], r["v"])
        for rb in byu.get(r["v"], []):
            b = (r["pkg"], rb["u"], rb["v"])
            if a != b:
                links.append((a, b))
    return sorted(links)


def medir_pkg(name, raiz):
    _SAFE_CALLS["n"] = 0
    t0 = time.time()
    g = pd.grafo_de(name, raiz)
    t1 = time.time()
    pf = prev.mn.fast_puentes(g["all_e"], g["nodos"])
    rows = [{"pkg": name, "u": u, "v": v} for u, v, _ in pf["puentes"]]
    t2 = time.time()
    lost_by_edge, filas = mdp.analizar_puentes(rows, {name: g})
    t3 = time.time()
    for x in filas:
        x["lado"] = pd.lado(x)
        spec = mbe.espectro(g, x["u"], x["v"])
        x.update({k: spec[k] for k in ("n_ge2", "max_ge2", "singletons", "terminal", "C2_size")})
    t4 = time.time()
    terminal = sum(1 for x in filas if x["terminal"])
    relay = len(filas) - terminal
    part = Counter(x["lado"] for x in filas)
    relay_edges = [
        {"u": x["u"], "v": x["v"], "dc": x["dc"], "F": x["F"], "R": x["R"], "C2": x["C2_size"]}
        for x in filas if x["C2_size"] > 0
    ]
    term_by_edge = {(x["u"], x["v"]): x["terminal"] for x in filas}
    links = construir_enlaces_local(filas)
    relay_keys = {(x["u"], x["v"]) for x in filas if x["C2_size"] > 0}

    def enlace_relay(a, b):
        ta = term_by_edge[(a[1], a[2])]
        tb = term_by_edge[(b[1], b[2])]
        return not (ta and tb)

    relay_links = sum(1 for a, b in links if enlace_relay(a, b))
    relay_links_v2 = sum(
        1 for a, b in links
        if (a[1], a[2]) in relay_keys or (b[1], b[2]) in relay_keys
    )
    puentes = [
        {
            "u": x["u"], "v": x["v"], "dc": x["dc"], "M": x["M"], "F": x["F"],
            "R": x["R"], "FR": x["FR"], "terminal": x["terminal"],
            "C2_size": x["C2_size"], "lado": x["lado"],
        }
        for x in filas
    ]
    checks = {
        "terminal_equals_c2_zero": all(x["terminal"] == (x["C2_size"] == 0) for x in filas),
        "c2_implies_forward_only": all(x["lado"] == "forward_only" for x in filas if x["C2_size"] > 0),
        "r_implies_terminal": all(x["C2_size"] == 0 for x in filas if x["R"] > 0),
        "n_bridges_matches_fast_puentes": len(rows) == pf["n"],
        "links_relay_equiv_no_terminal": relay_links == relay_links_v2,
        "links_endpoints_existen": all(
            (a[1], a[2]) in term_by_edge and (b[1], b[2]) in term_by_edge
            for a, b in links
        ),
    }
    out = {
        "name": name,
        "N": g["N"],
        "E_union": g["E_union"],
        "SCC": g["SCC"],
        "base": len(g["base"]),
        "bridges": len(rows),
        "terminal": terminal,
        "relay": relay,
        "relay_rate": round(relay / len(rows), 6) if rows else None,
        "links": len(links),
        "relay_links": relay_links,
        "relay_rate_links": round(relay_links / len(links), 6) if links else None,
        "partition": dict(part),
        "relay_edges": relay_edges,
        "puentes": puentes,
        "checks": checks,
        "tiempos_s": {
            "grafo": round(t1 - t0, 1),
            "fast_puentes": round(t2 - t1, 1),
            "analizar_puentes": round(t3 - t2, 1),
            "espectro": round(t4 - t3, 1),
            "total": round(t4 - t0, 1),
        },
        "layers_cuenta": {k: len(v) for k, v in g["layers"].items()},
        "safe_lost_casos_vacios": _SAFE_CALLS["n"],
    }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wheels-dir", required=True)
    ap.add_argument("--ref", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default=None)
    args = ap.parse_args()
    if args.ref is None:
        cands = [HERE / "datos" / "grafos_29.json",
                 HERE.parent / "datos" / "grafos_29.json"]
        args.ref = next((str(c) for c in cands if c.exists()), None)
        if args.ref is None:
            raise SystemExit("no se encuentra grafos_29.json; pasa --ref")
    W = pathlib.Path(args.wheels_dir)
    ref = json.loads(pathlib.Path(args.ref).read_text())["paquetes"]
    out_path = pathlib.Path(args.out)
    data = json.loads(out_path.read_text()) if out_path.exists() else {"paquetes": {}}
    meta = {
        "schema": "relevo-wheels/1",
        "fecha": datetime.date.today().isoformat(),
        "snapshot": "wheels_29/extracted",
        "wheels_dir": str(W.resolve()),
        "ref": str(pathlib.Path(args.ref).resolve()),
        "ref_sha256": sha256_file(pathlib.Path(args.ref)),
        "herramienta_fase_py": {
            "path": "/Users/marlene/alexisromtz-lab/tools/fase_py.py",
            "sha256": sha256_file(pathlib.Path("/Users/marlene/alexisromtz-lab/tools/fase_py.py")),
            "tag": "v0.4.0",
        },
        "nota": "safe_lost: wrapper local exacto solo cuando cs vacio (SCC mayor=emptyset); "
                "se inyecta en proceso y no modifica modulos congelados",
        "nota_links": "links/relay_links siguen analisis_familias.fam_stats: "
                      "enlaces = pares (a,b) de puentes donde v(a)=u(b); relay_links = "
                      "enlaces con al menos un extremo no terminal (C2_size>0)",
    }
    data = {"meta": meta, "paquetes": data.get("paquetes", {})}
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    pkgs = args.only.split(",") if args.only else sorted(ref)
    for name in pkgs:
        if name not in ref or not (W / name).is_dir():
            print(f"SKIP {name} (no existe)", flush=True)
            continue
        if name in data["paquetes"] and data["paquetes"][name].get("checks", {}).get("todo_ok"):
            print(f"CACHE {name}", flush=True)
            continue
        print(f"START {name}", flush=True)
        rec = medir_pkg(name, W / name)
        r = ref[name]
        rec["verificacion_ref"] = {
            "N_match": rec["N"] == len(r["nodos"]),
            "E_match": rec["E_union"] == r["E_all"],
            "cuenta_match": rec["layers_cuenta"] == r["cuenta"],
        }
        rec["checks"]["todo_ok"] = all(rec["checks"].values()) and all(rec["verificacion_ref"].values())
        data["paquetes"][name] = rec
        out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        print(
            f"DONE {name} bridges={rec['bridges']} relay={rec['relay']} "
            f"rate={rec['relay_rate']} ok={rec['checks']['todo_ok']} t={rec['tiempos_s']['total']}s",
            flush=True,
        )


if __name__ == "__main__":
    main()
