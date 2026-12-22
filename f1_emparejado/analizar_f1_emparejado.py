#!/usr/bin/env python3.14
# SPDX-License-Identifier: GPL-3.0-or-later
"""F1 sobre corpus emparejado wheels_29 (mismo snapshot que ORTO 3E).

Lee:
  - relevo_wheels_29.json (medido en este corte sobre wheels_29/extracted)
  - investigacion-orto-3e/resultado_orto_3e.json (metricas de wheels_29)
No modifica ningun arbol sellado.

Definicion de relevo (identica a analisis_familias.fam_stats / F1 de ORTO 3E):
  enlace = par (a, b) de puentes con v(a) == u(b)
  enlace relevo = enlace con al menos un extremo no terminal (C2_size > 0)
  relay_rate = relay_links / links
La tasa por puente (relay / bridges) se reporta como secundaria.
"""
import hashlib
import json
import math
import pathlib
import random

HERE = pathlib.Path(__file__).resolve().parent


def _ruta_orto():
    cands = [
        HERE / "datos" / "resultado_orto_3e.json",
        HERE.parent / "datos" / "resultado_orto_3e.json",
        HERE.parent / "investigacion-orto-3e" / "resultado_orto_3e.json",
        pathlib.Path("/Users/marlene/lanzamiento-corpus/investigacion-orto-3e/resultado_orto_3e.json"),
    ]
    for c in cands:
        if c.exists():
            return c
    raise SystemExit("no se encuentra resultado_orto_3e.json (datos/)")


ORTO = _ruta_orto()
UMBRAL = 0.65


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def spearman(xs, ys):
    n = len(xs)
    if n < 2:
        return None

    def ranq(vals):
        orden = sorted(range(n), key=lambda i: vals[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i + 1
            while j < n and vals[orden[j]] == vals[orden[i]]:
                j += 1
            rr = (i + j + 1) / 2.0
            for k in range(i, j):
                r[orden[k]] = rr
            i = j
        return r

    rx, ry = ranq(xs), ranq(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    dy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return num / (dx * dy) if dx and dy else None


def rho_ci(rows, xkey, ykey):
    d = [r for r in rows if r[xkey] is not None and r[ykey] is not None]
    return spearman([r[xkey] for r in d], [r[ykey] for r in d]), len(d)


def perm_p(xs, ys, seed=20261222, n_perm=100000):
    obs = spearman(xs, ys)
    if obs is None:
        return None, 0
    rng = random.Random(seed)
    y = list(ys)
    ge = 0
    for _ in range(n_perm):
        rng.shuffle(y)
        r = spearman(xs, y)
        if r is not None and abs(r) >= abs(obs) - 1e-12:
            ge += 1
    return (ge + 1) / (n_perm + 1), n_perm


def main():
    rel_doc = json.loads((HERE / "relevo_wheels_29.json").read_text())
    rel = rel_doc["paquetes"]
    orto = json.loads(ORTO.read_text())
    m = {x["id"]: x for x in orto["metricas"] if x.get("corpus") == "wheels"}

    rows = []
    for pkg in sorted(m):
        if pkg not in rel:
            continue
        r, x = rel[pkg], m[pkg]
        rows.append({
            "id": pkg,
            "version": x["version"],
            "N": x["N"],
            "E_all": x["E_all"],
            "dom": x["dom"],
            "phi": x.get("phi_ciclos"),
            "core": x.get("core_phantom_frac"),
            "delta_phi_core": x.get("delta_phi_core"),
            "delta_obs_jaccard": x.get("delta_obs_jaccard"),
            "FG_share": x.get("falso_verde_share_rt"),
            "FR_share": x.get("falso_rojo_share"),
            "cycles_rt_L2_L4": x.get("cycles_rt_L2_L4"),
            "runtime_cycles_density": x.get("runtime_cycles_density"),
            "links": r.get("links"),
            "relay_links": r.get("relay_links"),
            "relay_rate": r.get("relay_rate_links"),
            "bridges": r["bridges"],
            "relay": r["relay"],
            "relay_rate_puentes": r.get("relay_rate"),
            "partition": r["partition"],
            "checks": r["checks"],
            "verificacion_ref": r.get("verificacion_ref"),
        })

    estim = [r for r in rows if r["relay_rate"] is not None and r["phi"] is not None]
    d_estim = [r for r in estim if r["dom"] == "deferred"]
    t_estim = [r for r in estim if r["dom"] == "type"]
    none_estim = [r for r in estim if r["dom"] == "ninguna"]
    no_links = [r for r in rows if r["links"] == 0]

    out = {
        "schema": "f1-puentes-phi/2",
        "snapshot": "wheels_29/extracted (fase_py v0.4.0 sha256 52585d9f...)",
        "meta_relevo": rel_doc.get("meta"),
        "fuentes_sha256": {
            "relevo_wheels_29.json": sha256_file(HERE / "relevo_wheels_29.json"),
            "resultado_orto_3e.json": sha256_file(ORTO),
        },
        "definicion_relay_rate": "relay_links / links (criterio analisis_familias.fam_stats)",
        "n_wheels_con_relevo_medido": len(rows),
        "n_estimables": len(estim),
        "n_estimables_deferred": len(d_estim),
        "n_estimables_type": len(t_estim),
        "n_estimables_ninguna": len(none_estim),
        "n_paquetes_sin_enlaces": len(no_links),
        "umbral_abs_rho": UMBRAL,
        "prueba_principal_deferred": {
            "n": len(d_estim),
            "rho_phi_relevo_rate": rho_ci(d_estim, "phi", "relay_rate")[0],
            "falsador_dispara": None,
        },
        "prueba_pooled_estimables": {
            "n": len(estim),
            "rho_phi_relevo_rate": rho_ci(estim, "phi", "relay_rate")[0],
            "falsador_dispara": None,
        },
        "prueba_secundaria_puentes_deferred": {
            "n": len([r for r in d_estim if r["relay_rate_puentes"] is not None]),
            "rho_phi_relay_rate_puentes":
                rho_ci(d_estim, "phi", "relay_rate_puentes")[0],
        },
        "prueba_secundaria_puentes_pooled": {
            "n": len([r for r in estim if r["relay_rate_puentes"] is not None]),
            "rho_phi_relay_rate_puentes":
                rho_ci(estim, "phi", "relay_rate_puentes")[0],
        },
        "correlaciones_deferred": {},
        "correlaciones_pooled": {},
        "paquetes_estimables": estim,
        "paquetes_no_estimables": [r for r in rows if r not in estim],
        "hallazgos_puentes": {
            "paquetes_con_check_fallido": {
                r["id"]: {k: v for k, v in r["checks"].items() if k != "todo_ok" and not v}
                for r in rows if not all(v for k, v in r["checks"].items() if k != "todo_ok")
            },
            "checks_resumen": {
                k: {
                    "true": sum(1 for r in rows if r["checks"].get(k)),
                    "total": len(rows),
                }
                for k in ("terminal_equals_c2_zero", "c2_implies_forward_only",
                          "r_implies_terminal", "n_bridges_matches_fast_puentes",
                          "links_relay_equiv_no_terminal", "links_endpoints_existen")
            },
            "verificacion_ref_todas_ok": sum(
                1 for r in rows
                if r.get("verificacion_ref") and all(r["verificacion_ref"].values())
            ),
            "puentes_totales": sum(r["bridges"] for r in rows),
            "relevos_puente_totales": sum(r["relay"] for r in rows),
            "enlaces_totales": sum(r["links"] for r in rows),
            "relevos_enlace_totales": sum(r["relay_links"] for r in rows),
            "relevos_por_lado": {},
        },
    }
    for k in ("core", "FG_share", "FR_share", "cycles_rt_L2_L4",
              "runtime_cycles_density", "delta_obs_jaccard"):
        out["correlaciones_deferred"][f"rho_{k}"] = rho_ci(d_estim, k, "relay_rate")[0]
        out["correlaciones_pooled"][f"rho_{k}"] = rho_ci(estim, k, "relay_rate")[0]

    for name, subset in (("prueba_principal_deferred", d_estim),
                         ("prueba_pooled_estimables", estim)):
        rho = out[name]["rho_phi_relevo_rate"]
        out[name]["falsador_dispara"] = (abs(rho) >= UMBRAL) if rho is not None else None
        p, b = perm_p([r["phi"] for r in subset], [r["relay_rate"] for r in subset])
        out[name]["p_perm_2colas"] = p
        out[name]["n_permutaciones"] = b
        out[name]["seed"] = 20261222

    por_lado = {"forward_only": 0, "return_only": 0, "both": 0, "neither": 0}
    for pkg, r in rel.items():
        for e in r.get("relay_edges", []):
            F, R = e["F"], e["R"]
            if F > 0 and R > 0:
                lado = "both"
            elif F > 0:
                lado = "forward_only"
            elif R > 0:
                lado = "return_only"
            else:
                lado = "neither"
            por_lado[lado] += 1
    out["hallazgos_puentes"]["relevos_por_lado"] = por_lado

    (HERE / "resultado_f1_emparejado.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n"
    )
    L = []
    L.append(f"wheels medidos: {out['n_wheels_con_relevo_medido']} "
             f"(sin enlaces: {out['n_paquetes_sin_enlaces']})")
    L.append(f"estimables (phi y relay_rate definidos): {out['n_estimables']} "
             f"(deferred={out['n_estimables_deferred']}, type={out['n_estimables_type']}, "
             f"ninguna={out['n_estimables_ninguna']})")
    L.append("")
    L.append(f"{'id':18s} {'dom':9s} {'phi':>7s} {'links':>5s} {'relL':>4s} {'rateL':>7s} "
             f"{'br':>5s} {'relB':>4s} {'rateB':>7s}")
    for r in sorted(estim, key=lambda z: (z["dom"], z["phi"])):
        L.append(f"{r['id']:18s} {r['dom']:9s} {r['phi']:7.4f} {r['links']:5d} {r['relay_links']:4d} "
                 f"{r['relay_rate']:7.4f} {r['bridges']:5d} {r['relay']:4d} "
                 f"{(r['relay_rate_puentes'] or 0.0):7.4f}")
    L.append("")
    L.append("F1 deferred: rho=%s n=%s p_perm=%s -> falsador=%s" % (
        out["prueba_principal_deferred"]["rho_phi_relevo_rate"],
        out["prueba_principal_deferred"]["n"],
        out["prueba_principal_deferred"]["p_perm_2colas"],
        out["prueba_principal_deferred"]["falsador_dispara"]))
    L.append("F1 pooled:   rho=%s n=%s p_perm=%s -> falsador=%s" % (
        out["prueba_pooled_estimables"]["rho_phi_relevo_rate"],
        out["prueba_pooled_estimables"]["n"],
        out["prueba_pooled_estimables"]["p_perm_2colas"],
        out["prueba_pooled_estimables"]["falsador_dispara"]))
    L.append("secundaria puentes deferred: " + json.dumps(
        out["prueba_secundaria_puentes_deferred"], ensure_ascii=False))
    L.append("secundaria puentes pooled: " + json.dumps(
        out["prueba_secundaria_puentes_pooled"], ensure_ascii=False))
    L.append("correlaciones deferred: " + json.dumps(out["correlaciones_deferred"], ensure_ascii=False))
    L.append("relevos por lado: " + json.dumps(por_lado, ensure_ascii=False))
    L.append("checks fallidos: " + json.dumps(
        out["hallazgos_puentes"]["paquetes_con_check_fallido"], ensure_ascii=False))
    txt = "\n".join(L) + "\n"
    (HERE / "salida_f1_emparejado.txt").write_text(txt)
    print(txt)


if __name__ == "__main__":
    main()
