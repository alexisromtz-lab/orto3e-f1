# Orden operativo · F1 con corpus emparejado `wheels_29`

**Fecha:** 22-Dic-2026 · **Estado:** corte técnico cerrado, congelado para
publicación (sin HTML nuevo).
**Licencia:** código `GPL-3.0-or-later`; nota, JSON, salida y manifiesto
`CC BY 4.0` (ver `LICENSES.md` del paquete de publicación).
**Base científica:** `NOTA_F1_EMPAREJADO.md` (F1 evaluado en mismo snapshot;
falsación de dos identidades de dirección).

## 1. Piezas del corte

| pieza | ubicación | estado |
|---|---|---|
| driver de medición | `medir_relevo_wheels.py` | reutiliza instrumento congelado; 29/29 wheels |
| medición cruda | `relevo_wheels_29.json` | 29/29 `N/E/cuenta` contra `grafos_29.json`, 0 mismatches |
| análisis F1 | `analizar_f1_emparejado.py` → `resultado_f1_emparejado.json` · `salida_f1_emparejado.txt` | `deferred n=10 ρ=−0.2671`; `pooled n=19 ρ=−0.2448`; falsador no dispara |
| nota | `NOTA_F1_EMPAREJADO.md` | completa |
| manifiesto del corte | `SHA256SUMS_F1_EMPAREJADO.txt` | 7/7 OK |
| entradas congeladas | `datos/` | `grafos_29.json`, `resultado_orto_3e.json`, `brazo_extincion_a286029.json` |
| instrumento vendorizado | `instrumento/` | `fase_py.py` (MIT) + módulos (GPL-3.0-or-later) |
| manifiesto del bundle | `SHA256SUMS.txt` | todo el bundle (incluye `datos/` e `instrumento/`) |

## 2. Decisiones que se pueden sostener

- **F1 no colapsa:** con `n=10` deferred y `n=19` estimables en el mismo
  snapshot, `|ρ| < 0.65`; se mantienen `φ` y `relevo` como ejes separados.
- **No mezclar denominadores:** `relay_rate` oficial de F1 es
  `relay_links / links` (p. ej. `sentry-sdk 6/15 = 40 %`); la tasa por puentes
  (`relay / bridges`, `2/23 = 8.7 %`) es secundaria.
- **4 paquetes comunes:** misma extracción/snapshot que el corpus sellado
  (473 puentes = 97+211+23+142; 15 `relay_edges` idénticos; 384 enlaces
  idénticos). El caveat de snapshot de `H_ORTO_3E` queda sustituido por esta
  verificación.
- **Dirección:** `c2_implies_forward_only` y `r_implies_terminal` fallan en
  5/29 paquetes; los 38 puentes-relevo se reparten 29 forward / 7 return /
  2 both. La regularidad «todo relevo es forward-only» no rige como ley.

## 3. Comandos exactos

```bash
cd /Users/marlene/lanzamiento-corpus/investigacion-f1-emparejado

# regenerar análisis F1 (segundos; deterministico)
python3.14 -B analizar_f1_emparejado.py

# verificar manifiestos del corte
shasum -a 256 -c SHA256SUMS_F1_EMPAREJADO.txt
shasum -a 256 -c SHA256SUMS.txt

# re-medir los 29 wheels (~7 min; requiere wheels_29/extracted)
python3.14 -B medir_relevo_wheels.py \
  --wheels-dir /ruta/a/wheels_29/extracted \
  --out relevo_wheels_29.json
```

## 4. Orden y git

- `/Users/marlene/lanzamiento-corpus` no es repo git: no se inicializó repo ni
  se crearon commits allí.
- El corte publicado vive como repo propio en
  `publicacion/salida-4/` → `alexisromtz-lab/orto3e-f1` (tag/release `v1.0.0`).
- No se modificó ningún árbol sellado previo (`investigacion-orto-3e`,
  `investigacion-familias`, `investigacion-mapa-fases-29`, `leads-fase-py`,
  `dictamen-operativo-platino`, `publicacion/salida-2*`, `publicacion/salida-3`).
- `leads-fase-py` sigue intacto (44 archivos sin seguimiento previos).
- `/Users/marlene/primer` y worktrees siguen intactos.
- Corte nuevo = carpeta nueva con su propio `SHA256SUMS`; sin archivos sueltos.

## 5. Trabajo abierto (no forma parte de las afirmaciones principales)

- **`H_RELEVO_OBS` (exploratoria, post-hoc):** en los 10 wheels `deferred`,
  `ρ(relay_rate, Δ_obs_jaccard) = +0.785` (`n=10`); requiere fuera de muestra.
- **`H_RELEVO_DIRECCION`:** falta la condición estructural que separa
  `forward_only` de `return_only`/`both` (5 paquetes contraejemplo; reparto
  `29/7/2`).

Ningún otro frente se trata en este corte. No publicar T1–T8 como hallazgos
empíricos ni añadir HTML/etiquetas nuevas aquí.
