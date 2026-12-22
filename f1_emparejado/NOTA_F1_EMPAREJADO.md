# H_ORTO_3E — F1 con corpus emparejado `wheels_29` (mismo snapshot)

**Fecha:** 22-Dic-2026 · **Estado:** corte técnico cerrado (nota de falsación),
congelado para publicación; ningún árbol sellado previo se modificó.
**Licencia:** código (`medir_relevo_wheels.py`, `analizar_f1_emparejado.py`)
bajo **GPL-3.0-or-later**; nota, JSON, salida y manifiesto bajo **CC BY 4.0**
(ver `LICENSES.md` del paquete de publicación).
**Base previa:** `../investigacion-orto-3e/NOTA_ORTO_3E_V02.md` (§3 F1 abierto:
`n=4`, pendiente de corpus emparejado `n≥8` en el mismo snapshot) y
`../investigacion-familias/NOTA_DIRECCION.md`.

## 1. Resultado en una línea

Con los 29 wheels de `wheels_29` medidos en el mismo snapshot que el censo
`H_ORTO_3E`:

- **F1 (deferred, definición original de enlaces):** `n=10`,
  `ρ(φ, relay_rate) = −0.2671`, `p_perm = 0.4466` (100,000 permutaciones),
  IC bootstrap 95% `[−0.788, 0.503]` → `|ρ| < 0.65`: **el falsador no se
  dispara**.
- **F1 (pooled estimables):** `n=19`, `ρ = −0.2448`, `p_perm = 0.3074`,
  IC bootstrap 95% `[−0.623, 0.216]` → tampoco se dispara.
- **Tasa por puente (secundaria):** deferred `ρ = −0.3356`; pooled
  `ρ = −0.1746`. Mismo veredicto.
- **Conclusión:** en el mismo snapshot y con `n≥8`, `φ` y `relevo` **no
  colapsan en un solo eje**. Se mantienen como hipótesis separadas. No se
  afirma independencia: con `n=10` y 6/10 tasas en cero la potencia es baja.

Hallazgos adicionales del mismo corte (sin tocar árboles sellados):

- Los 4 paquetes comunes reproducen **exactamente** los puentes y puentes-relevo
  del corpus congelado (`473 = 97+211+23+142` puentes; 15 puentes-relevo
  idénticos por conjunto de aristas); las tasas de relevo de
  `NOTA_ORTO_3E_V02` §4 se reproducen con el denominador **enlaces**
  (`71/165/15/133`), no con el de puentes. El caveat de snapshot/extracción
  de `H_ORTO_3E` queda sustituido por esta verificación exacta.
- En el mismo snapshot, `c2_implies_forward_only` y `r_implies_terminal`
  fallan en **5/29** paquetes (`anthropic`, `dagster`, `huggingface_hub`,
  `mlflow`, `pinecone`): los relevos ya no son 15/15 forward-only; hay
  **29 forward-only / 7 return-only / 2 both** (9/38 = 23.7 % no forward-only).

## 2. Fuentes, snapshot y verificación

| fuente | sha256 |
|---|---|
| `investigacion-mapa-fases-29/grafos_29.json` | `9f8f687e5e9a39ececfa76fdde50f842f6097f25a2f6de01749445e4fd176033` |
| `investigacion-orto-3e/resultado_orto_3e.json` | `3ba45ea171e2d5026af0e74e48c76ee27df92068ef4bdb5caf4e7bb957ec7877` |
| `alexisromtz-lab/tools/fase_py.py` (`v0.4.0`) | `52585d9f143509c9c901d2300a55e0b47aac32f5080e68a5c96d9a3017d90152` |
| `relevo_wheels_29.json` (este corte) | ver `resultado_f1_emparejado.json` → `fuentes_sha256` |

Verificación de extracción contra las referencias selladas de `grafos_29.json`:
**29/29** paquetes con `N`, `E_all` y `cuenta` (`import/deferred/type`) exactos,
0 mismatches. La medición se hizo sobre
`wheels_29/extracted` (ruta usada en la sesión:
`/private/tmp/commandcode-503/-Users-marlene/b87d0a3e-935e-4545-8675-073a438aa706/scratchpad/wheels_29/extracted`).

## 3. Método

Se reutilizó el instrumento congelado sin modificarlo:

1. `medir_redundancia_peeler.extraer(raiz)` (extracción `fase_py v0.4.0`).
2. `metricas_null.fast_puentes(all_e, nodos)` (puentes fuertes).
3. `medir_dominador_puentes.analizar_puentes(rows, {pkg: g})` (`Dom/PDom`,
   `F`, `R`, `dc`).
4. `medir_brazo_extincion.espectro(g, u, v)` (`C2_size`, `terminal`).
5. `proyectar_direccion.lado` (partición `forward_only/return_only/both/neither`).

**Definiciones para F1** (idénticas a `investigacion-familias/analisis_familias.py`
y al `analizar_f1` de `H_ORTO_3E`):

- `puente`: arista intra-SCC-mayor cuya eliminación reduce el SCC mayor
  (`dc > 0`).
- `terminal`: `C2_size == 0`; `relevo de puente`: `C2_size > 0`.
- `enlace`: par `(a, b)` de puentes con `v(a) == u(b)` (cadena de dos puentes).
- `relay_links`: enlaces con al menos un extremo no terminal
  (`not (terminal(a) and terminal(b))`, equivalente a que algún extremo tenga
  `C2_size > 0`; comprobado 29/29).
- **`relay_rate` principal = `relay_links / links`** (misma definición que F1
  original; NO es `relay / bridges`).
- Secundaria: `relay_rate_puentes = relay / bridges`.

`construir_enlaces_local` reproduce `mba.construir_enlaces` restringido a un
solo paquete; verificado contra los 4 paquetes congelados.

**Caso borde exacto (sin tocar módulos congelados):** `mba.lost_de_arista`
asume que tras quitar un puente queda algún SCC de tamaño > 1; en `nbconvert`
(SCC = 2-ciclo) y `tokenizers` hay llamadas en las que el mayor SCC restante es
vacío. El wrapper local inyectado en proceso devuelve exactamente
`big = ∅, lost = base` en ese caso (4 llamadas en `nbconvert` + 4 en
`tokenizers`); para cualquier otro caso la función es idéntica a la congelada.
`nbconvert` y `tokenizers` no son estimables para F1 (φ indefinido).

**Tamaño del corpus (29 wheels):**

| concepto | total |
|---|---:|
| puentes | 5,780 |
| puentes relevo (`C2>0`) | 38 |
| enlaces | 3,399 |
| enlaces relevo | 209 |
| paquetes con enlaces | 27/29 (`mercadopago`, `safetensors`: 0) |
| estimables (φ y `relay_rate` definidos) | 19 (10 deferred + 9 type) |

**Checks estructurales (29/29 salvo indicación):**

| check | true/total |
|---|---:|
| `terminal_equals_c2_zero` | 29/29 |
| `n_bridges_matches_fast_puentes` | 29/29 |
| `links_relay_equiv_no_terminal` | 29/29 |
| `links_endpoints_existen` | 29/29 |
| `c2_implies_forward_only` | **24/29** (falla: `anthropic`, `dagster`, `huggingface_hub`, `mlflow`, `pinecone`) |
| `r_implies_terminal` | **24/29** (mismos 5) |
| verificación de referencia (`N`, `E_all`, `cuenta`) | 29/29 |

## 4. Paquetes estimables (φ y relevo definidos)

| id | dom | φ | enlaces | rel_enlace | rate_enlace | puentes | rel_puente | rate_puente |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| mlflow | deferred | 0.2517 | 275 | 39 | 0.1418 | 376 | 13 | 0.0346 |
| databricks-sdk | deferred | 0.3333 | 5 | 0 | 0.0000 | 6 | 0 | 0.0000 |
| wandb | deferred | 0.5918 | 133 | 28 | 0.2105 | 142 | 8 | 0.0563 |
| gradio | deferred | 0.6826 | 90 | 0 | 0.0000 | 96 | 0 | 0.0000 |
| dbt-core | deferred | 0.8571 | 71 | 0 | 0.0000 | 97 | 0 | 0.0000 |
| aiohttp | deferred | 0.9170 | 3 | 0 | 0.0000 | 12 | 0 | 0.0000 |
| dagster | deferred | 0.9375 | 55 | 8 | 0.1455 | 166 | 3 | 0.0181 |
| prefect | deferred | 0.9829 | 165 | 14 | 0.0848 | 211 | 5 | 0.0237 |
| jupyter_server | deferred | 1.0000 | 10 | 0 | 0.0000 | 12 | 0 | 0.0000 |
| twilio | deferred | 1.0000 | 406 | 0 | 0.0000 | 568 | 0 | 0.0000 |
| anthropic | type | 0.0000 | 587 | 67 | 0.1141 | 1699 | 1 | 0.0006 |
| httpx | type | 0.0000 | 6 | 0 | 0.0000 | 8 | 0 | 0.0000 |
| huggingface_hub | type | 0.0000 | 76 | 13 | 0.1711 | 67 | 1 | 0.0149 |
| openai | type | 0.0000 | 452 | 2 | 0.0044 | 1154 | 1 | 0.0009 |
| pinecone | type | 0.0000 | 54 | 29 | 0.5370 | 48 | 3 | 0.0625 |
| sentry-sdk | type | 0.0000 | 15 | 6 | 0.4000 | 23 | 2 | 0.0870 |
| sqlalchemy | type | 0.0000 | 8 | 0 | 0.0000 | 28 | 0 | 0.0000 |
| stripe | type | 0.0000 | 740 | 0 | 0.0000 | 939 | 0 | 0.0000 |
| uvicorn | type | 0.0000 | 47 | 0 | 0.0000 | 13 | 0 | 0.0000 |

No estimables (10): `celery` y `tornado` (`dom=deferred` pero `φ=None`,
`uncovered=0`; familias `D_falso_verde`), `cohere`, `qdrant-client`,
`starlette` (`dom=type`, `φ=None`), `fastapi`, `nbconvert`, `tokenizers`
(`dom=ninguna`, `φ=None`), `mercadopago` y `safetensors` (sin puentes ni
enlaces).

## 5. F1: prueba y veredicto

Umbral congelado del falsador: `|ρ| ≥ 0.65`.

| prueba | n | ρ(φ, relay_rate) | p_perm 2 colas | IC bootstrap 95% | |ρ|≥0.65 | falsador dispara |
|---|---:|---:|---:|---|---:|---|
| **deferred (principal)** | 10 | **−0.2671** | 0.4466 | [−0.788, 0.503] | no | **no** |
| **pooled estimables** | 19 | **−0.2448** | 0.3074 | [−0.623, 0.216] | no | **no** |
| secundaria puentes, deferred | 10 | −0.3356 | — | — | no | no |
| secundaria puentes, pooled | 19 | −0.1746 | — | — | no | no |

`p_perm`: 100,000 permutaciones, semilla `20261222`. IC bootstrap: 10,000
remuestreos por pares, semilla `20261222` (calculado en este corte; no está
grabado en el JSON reproducible; el JSON sí guarda `p_perm`).

**Lectura honesta:**

- El falsador F1 queda **evaluado en mismo snapshot y con `n≥8`** (`n=10`
  deferred; `n=19` pooled) y **no se dispara**. Los dos ejes (`φ` y `relevo`)
  no son colapsables en este corpus.
- El resultado no es una prueba de independencia: 6 de las 10 tasas
  `deferred` son cero (`aiohttp`, `databricks-sdk`, `dbt-core`, `gradio`,
  `jupyter_server`, `twilio`); las 4 no nulas son `wandb 0.2105`,
  `dagster 0.1455`, `mlflow 0.1418`, `prefect 0.0848`. Con `n=10`, el IC
  bootstrap cubre el cero y `p_perm` no es significativo.
- En `dom=type`, `φ=0` en 9/9 (identidad algebraica); por eso la prueba
  principal es `deferred`. El pooled (que incluye esos 9) tampoco dispara.

## 6. Reconciliación con el corte sellado `H_ORTO_3E`

1. **Los 4 paquetes comunes son el mismo snapshot y la misma extracción:**
   `dbt-core`, `prefect`, `sentry-sdk`, `wandb` reproducen exactamente los
   conteos de puentes `97 / 211 / 23 / 142` (total 473) y el conjunto de 15
   `relay_edges` (`(u, v, F, R, C2)`) de `leads-fase-py/brazo_extincion_resultado.json`
   (commit `a286029`). No hay mismatch de snapshot para el relevo.
2. **Los valores de relevo de `NOTA_ORTO_3E_V02` §4 usan enlaces, no puentes:**
   `dbt-core 0/71`, `prefect 14/165`, `sentry-sdk 6/15`, `wandb 28/133` se
   reproducen exactamente con `relay_links / links` en esta medición. La tasa
   por puente equivalente es `0/97`, `5/211`, `2/23`, `8/142` (p. ej.
   `sentry-sdk`: 40.0 % por enlaces vs 8.7 % por puentes). **No mezclar ambas
   definiciones**; F1 y la tabla de decisión usan la de enlaces.
3. Por tanto, el caveat de `NOTA_ORTO_3E_V02` sobre snapshot/extracción distinto
   en la tabla de 4 paquetes queda **sustituido por la verificación exacta**
   anterior (se documenta aquí; no se edita el corte sellado).

## 7. Hallazgo de dirección de relevos (mismo snapshot)

Los checks de dirección de `NOTA_DIRECCION`/`analisis_familias` se recalcularon
sobre los 29 wheels:

- `c2_implies_forward_only`: **24/29** (falla en `anthropic`, `dagster`,
  `huggingface_hub`, `mlflow`, `pinecone`).
- `r_implies_terminal`: **24/29** (mismos 5).
- Reparto de los 38 puentes-relevo por lado: **29 `forward_only` / 7
  `return_only` / 2 `both` / 0 `neither`** → 9/38 (23.7 %) no son
  `forward_only`. En el corpus sellado de 4 paquetes eran 15/15 `forward_only`.
- Contraejemplos concretos (nuevos o ampliados):
  - `huggingface_hub.utils._runtime -> huggingface_hub`: `dc=37`, `F=23`,
    `R=18`, `C2=11` (`both`; ya aparecía en `NOTA_DIRECCION` con la versión
    1.16.1 y aquí con 2.5.0 y otro tamaño de `lost`).
  - `pinecone.admin -> pinecone.admin.admin`: `dc=9`, `F=8`, `R=1`, `C2=2`
    (`both`).
  - `anthropic._types -> anthropic._response`: `F=0`, `R=2061`, `C2=11`
    (`return_only`; `lost` masivo).
  - `pinecone._internal.http_client -> pinecone`: `F=0`, `R=32`, `C2=8`
    (`return_only`).
  - `mlflow`: 2 `return_only`; `dagster`: 3 `return_only`.

Conclusión: la regularidad «todo relevo es forward-only» queda **falsificada**
como enunciado universal también en este snapshot (la condición estructural
que la sustituya queda fuera de este cierre; ver §8).

## 8. Trabajo abierto (no forma parte de las afirmaciones principales)

- **`H_RELEVO_OBS` (exploratoria, post-hoc):** en los 10 wheels `deferred`,
  `ρ(relay_rate, Δ_obs_jaccard) = +0.785` (también
  `cycles_rt_L2_L4 = +0.669`; `n=10`). Surgió después de ver el resultado y no
  es confirmatoria; requiere prueba fuera de muestra antes de afirmarse.
- **`H_RELEVO_DIRECCION`:** falta la condición estructural que separa
  `forward_only` de `return_only`/`both`; los 5 paquetes con check fallido y el
  reparto `29/7/2` muestran que la regularidad simple no rige.

Ningún otro frente se trata en este corte.

## 9. Reproducibilidad

```bash
cd /Users/marlene/lanzamiento-corpus/investigacion-f1-emparejado
python3.14 -B analizar_f1_emparejado.py
shasum -a 256 -c SHA256SUMS_F1_EMPAREJADO.txt

# re-medición completa sobre wheels_29 (requiere extraer los 29 wheels;
# nombres y sha256 en datos/resultado_orto_3e.json; ~7 min):
python3.14 -B medir_relevo_wheels.py \
  --wheels-dir /ruta/a/wheels_29/extracted \
  --out relevo_wheels_29.json

# en el paquete de publicación, verificación integral:
python3.14 -B ../verificar_publicacion.py
```

## 10. Artefactos de este corte

- `medir_relevo_wheels.py` — driver de medición (instrumento congelado +
  wrapper local exacto para `cs` vacío + enlaces).
- `relevo_wheels_29.json` — medición cruda de 29 wheels (puentes, enlaces,
  relevos por lado, checks y metadatos).
- `analizar_f1_emparejado.py` — emparejamiento con `resultado_orto_3e.json`,
  F1, correlaciones exploratorias y hallazgos de puentes.
- `resultado_f1_emparejado.json` — resultado completo (incluye sha256 de
  fuentes y `p_perm`).
- `salida_f1_emparejado.txt` — resumen legible.
- `NOTA_F1_EMPAREJADO.md` — este documento.
- `ORDEN_OPERATIVO_F1_EMPAREJADO.md` — índice operativo.
- `SHA256SUMS_F1_EMPAREJADO.txt` — integridad del corte (7 entradas).
- `datos/` — entradas congeladas para verificación offline:
  `grafos_29.json`, `resultado_orto_3e.json`,
  `brazo_extincion_a286029.json`.
- `instrumento/` — módulos congelados usados por la medición
  (`fase_py.py` MIT de `alexisromtz-lab/alexisromtz-lab@v0.4.0`; el resto
  GPL-3.0-or-later; ver procedencia en el paquete).
- `SHA256SUMS.txt` — manifiesto de todo el bundle (incluye `datos/` e
  `instrumento/`).

## Caveats

- `construir_enlaces_local` se validó reproduciendo exactamente los enlaces de
  los 4 paquetes congelados; no modifica `medir_bisagra_ancla.py`.
- El wrapper `lost_seguro` solo cambia el caso sin SCC restante (`nbconvert`,
  `tokenizers`); documentado en el JSON (`safe_lost_casos_vacios`).
- La prueba F1 usa `relay_rate = relay_links / links`; la tasa por puentes se
  reporta como secundaria y no debe mezclarse.
- `p_perm` es Monte Carlo con semilla fija; el IC bootstrap se calculó en este
  corte (semilla `20261222`, 10,000 remuestreos) y no se guarda en el JSON.
- `wheels_29` tiene 2 paquetes sin enlaces y 10 sin `φ` definido; no son
  estimables para F1.
- Las hipótesis `H_RELEVO_OBS` y `H_RELEVO_DIRECCION` (§8) son trabajo abierto
  y no sostienen las afirmaciones cerradas de §§1–7.
