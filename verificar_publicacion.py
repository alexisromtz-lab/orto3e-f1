#!/usr/bin/env python3.14
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verificacion integral del paquete publicable `orto3e-f1` v1.0.0.

Comprueba, sin red:
  1. Manifiestos SHA-256 del bundle (`SHA256SUMS_F1_EMPAREJADO.txt`, 7/7).
  2. Procedencia (sha256 de fuentes y `fase_py.py` v0.4.0).
  3. Extraccion 29/29 contra `grafos_29.json` (N, E_all, cuenta).
  4. Empalme exacto con el corpus congelado `a286029`:
     473 puentes / 15 puentes-relevo / 384 enlaces.
  5. Falsacion de direccion: 5/29 paquetes, reparto 29/7/2, totales.
  6. Reproducibilidad del analisis F1 byte a byte.
"""
import hashlib
import json
import pathlib
import subprocess
import sys
from collections import defaultdict

HERE = pathlib.Path(__file__).resolve().parent
F1 = HERE / "f1_emparejado"
DATOS = F1 / "datos"
CUATRO = ("dbt-core", "prefect", "sentry-sdk", "wandb")
ESPERADO_FALLOS = {"anthropic", "dagster", "huggingface_hub", "mlflow", "pinecone"}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def links_de(puentes):
    byu = defaultdict(list)
    for r in puentes:
        byu[r["u"]].append(r)
    links = set()
    for r in puentes:
        a = (r["u"], r["v"])
        for rb in byu.get(r["v"], []):
            b = (rb["u"], rb["v"])
            if a != b:
                links.add((a, b))
    return links


def main():
    out = {"checks": {}, "ok": True}

    def add(nombre, ok, detalle=None):
        out["checks"][nombre] = {"ok": bool(ok), "detalle": detalle}
        out["ok"] = out["ok"] and bool(ok)

    # 1. Manifiestos
    m1 = subprocess.run(["shasum", "-a", "256", "-c", "SHA256SUMS_F1_EMPAREJADO.txt"],
                        cwd=F1, capture_output=True, text=True)
    n1 = len([x for x in (F1 / "SHA256SUMS_F1_EMPAREJADO.txt").read_text().splitlines() if x.strip()])
    add("manifiesto_corte_7_7", m1.returncode == 0 and n1 == 7, {"entradas": n1, "rc": m1.returncode})
    m2 = subprocess.run(["shasum", "-a", "256", "-c", "SHA256SUMS.txt"],
                        cwd=F1, capture_output=True, text=True)
    n2 = len([x for x in (F1 / "SHA256SUMS.txt").read_text().splitlines() if x.strip()])
    add("manifiesto_bundle", m2.returncode == 0 and n2 >= 7, {"entradas": n2, "rc": m2.returncode})

    # 2. Procedencia
    rel = json.loads((F1 / "relevo_wheels_29.json").read_text())
    res = json.loads((F1 / "resultado_f1_emparejado.json").read_text())
    grafos = json.loads((DATOS / "grafos_29.json").read_text())["paquetes"]
    old = json.loads((DATOS / "brazo_extincion_a286029.json").read_text())
    hashes = {
        "relevo": sha256_file(F1 / "relevo_wheels_29.json") == res["fuentes_sha256"]["relevo_wheels_29.json"],
        "orto": sha256_file(DATOS / "resultado_orto_3e.json") == res["fuentes_sha256"]["resultado_orto_3e.json"],
        "grafos": sha256_file(DATOS / "grafos_29.json") == rel["meta"]["ref_sha256"],
        "fase_py": sha256_file(F1 / "instrumento" / "fase_py.py") == rel["meta"]["herramienta_fase_py"]["sha256"],
        "fase_py_v040": rel["meta"]["herramienta_fase_py"]["sha256"].startswith("52585d9f"),
    }
    add("procedencia_sha256", all(hashes.values()), hashes)

    # 3. Extraccion 29/29
    paq = rel["paquetes"]
    mism = []
    for pkg, r in paq.items():
        g = grafos[pkg]
        ok = (r["N"] == len(g["nodos"]) and r["E_union"] == g["E_all"]
              and r["layers_cuenta"] == g["cuenta"]
              and all(r.get("verificacion_ref", {}).values()))
        if not ok:
            mism.append(pkg)
    add("extraccion_29_29", len(paq) == 29 and not mism,
        {"medidos": len(paq), "mismatches": mism})

    # 4. Empalme con a286029
    old_filas = old["filas"]
    old_enlaces = old["enlaces"]
    old_por_pkg = defaultdict(int)
    old_relay_edges = set()
    term_old = {}
    for f in old_filas:
        old_por_pkg[f["pkg"]] += 1
        term_old[(f["pkg"], f["u"], f["v"])] = f["terminal"]
        if f["C2_size"] > 0:
            old_relay_edges.add((f["pkg"], f["u"], f["v"], f["F"], f["R"], f["C2_size"]))
    old_links = {(tuple(x["a"]), tuple(x["b"])) for x in old_enlaces}
    old_link_relay = defaultdict(int)
    for x in old_enlaces:
        a, b = tuple(x["a"]), tuple(x["b"])
        if not (term_old[a] and term_old[b]):
            old_link_relay[a[0]] += 1
    new_links = set()
    new_relay_edges = set()
    puentes_cuatro = {}
    for pkg in CUATRO:
        r = paq[pkg]
        puentes_cuatro[pkg] = r["bridges"]
        links_pkg = links_de(r["puentes"])
        for a, b in links_pkg:
            new_links.add(((pkg, a[0], a[1]), (pkg, b[0], b[1])))
        for e in r["relay_edges"]:
            new_relay_edges.add((pkg, e["u"], e["v"], e["F"], e["R"], e["C2"]))
    ok_puentes = (sum(puentes_cuatro.values()) == 473
                  and puentes_cuatro == {"dbt-core": 97, "prefect": 211, "sentry-sdk": 23, "wandb": 142}
                  and all(old_por_pkg[p] == puentes_cuatro[p] for p in CUATRO))
    ok_links = len(old_links) == 384 and new_links == old_links
    ok_relay = len(old_relay_edges) == 15 and new_relay_edges == old_relay_edges
    ok_link_rates = all(paq[p]["links"] == sum(1 for x in old_enlaces if x["a"][0] == p)
                        and paq[p]["relay_links"] == old_link_relay[p] for p in CUATRO)
    add("empalme_a286029", ok_puentes and ok_links and ok_relay and ok_link_rates, {
        "puentes_cuatro": puentes_cuatro,
        "puentes_total_473": sum(puentes_cuatro.values()),
        "links_iguales_384": new_links == old_links,
        "relay_edges_iguales_15": new_relay_edges == old_relay_edges,
        "link_stats_cuatro": {p: [paq[p]["links"], paq[p]["relay_links"]] for p in CUATRO},
    })

    # 5. Direccion y totales
    fails = set()
    checks_bool = defaultdict(int)
    for pkg, r in paq.items():
        for k in ("terminal_equals_c2_zero", "c2_implies_forward_only",
                  "r_implies_terminal", "n_bridges_matches_fast_puentes",
                  "links_relay_equiv_no_terminal", "links_endpoints_existen"):
            if r["checks"].get(k):
                checks_bool[k] += 1
        if not (r["checks"].get("c2_implies_forward_only")
                and r["checks"].get("r_implies_terminal")):
            fails.add(pkg)
    lados = {"forward_only": 0, "return_only": 0, "both": 0, "neither": 0}
    for r in paq.values():
        for e in r["relay_edges"]:
            if e["F"] > 0 and e["R"] > 0:
                lados["both"] += 1
            elif e["F"] > 0:
                lados["forward_only"] += 1
            elif e["R"] > 0:
                lados["return_only"] += 1
            else:
                lados["neither"] += 1
    totales = {
        "puentes": sum(r["bridges"] for r in paq.values()),
        "relevos_puente": sum(r["relay"] for r in paq.values()),
        "enlaces": sum(r["links"] for r in paq.values()),
        "relevos_enlace": sum(r["relay_links"] for r in paq.values()),
    }
    ok_dir = (fails == ESPERADO_FALLOS
              and checks_bool["c2_implies_forward_only"] == 24
              and checks_bool["r_implies_terminal"] == 24
              and checks_bool["terminal_equals_c2_zero"] == 29
              and checks_bool["n_bridges_matches_fast_puentes"] == 29
              and checks_bool["links_relay_equiv_no_terminal"] == 29
              and checks_bool["links_endpoints_existen"] == 29
              and dict(lados) == {"forward_only": 29, "return_only": 7, "both": 2, "neither": 0}
              and totales == {"puentes": 5780, "relevos_puente": 38,
                              "enlaces": 3399, "relevos_enlace": 209})
    add("direccion_y_totales", ok_dir, {
        "paquetes_con_check_fallido": sorted(fails),
        "checks_true": dict(checks_bool),
        "relevos_por_lado": dict(lados),
        "totales": totales,
    })

    # 6. Reproducibilidad del analisis F1 byte a byte
    antes = sha256_file(F1 / "resultado_f1_emparejado.json")
    salida_antes = sha256_file(F1 / "salida_f1_emparejado.txt")
    r = subprocess.run([sys.executable, "-B", "analizar_f1_emparejado.py"],
                       cwd=F1, capture_output=True, text=True)
    despues = sha256_file(F1 / "resultado_f1_emparejado.json")
    salida_despues = sha256_file(F1 / "salida_f1_emparejado.txt")
    pd = res["prueba_principal_deferred"]
    pp = res["prueba_pooled_estimables"]
    f1_ok = (r.returncode == 0 and antes == despues and salida_antes == salida_despues
             and pd["n"] == 10 and pd["falsador_dispara"] is False
             and abs(pd["rho_phi_relevo_rate"]) < 0.65
             and pp["n"] == 19 and pp["falsador_dispara"] is False
             and abs(pp["rho_phi_relevo_rate"]) < 0.65)
    add("reproducibilidad_f1", f1_ok, {
        "rc": r.returncode,
        "json_byte_identico": antes == despues,
        "salida_byte_identica": salida_antes == salida_despues,
        "deferred": {"n": pd["n"], "rho": pd["rho_phi_relevo_rate"], "falsador": pd["falsador_dispara"]},
        "pooled": {"n": pp["n"], "rho": pp["rho_phi_relevo_rate"], "falsador": pp["falsador_dispara"]},
    })

    out["veredicto"] = "VERDE" if out["ok"] else "ROJO"
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
