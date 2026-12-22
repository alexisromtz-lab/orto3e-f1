# Salida 4 — `orto3e-f1` v1.0.0

Corte técnico cerrado / **nota de falsación** sobre `H_ORTO_3E` con el corpus
emparejado `wheels_29` en el mismo snapshot. Las hipótesis nuevas quedan
separadas en *Trabajo abierto* y no sostienen las afirmaciones principales.

## Bloques cerrados

1. **F1 (relevo de puentes vs `φ`) evaluado en mismo snapshot.**
   29/29 wheels medidos con el instrumento congelado (`fase_py v0.4.0`,
   sha256 `52585d9f…`); verificación 29/29 de `N`, `E_all` y `cuenta` contra
   `grafos_29.json` (0 mismatches). Corpus: 5,780 puentes, 3,399 enlaces,
   209 enlaces-relevo; 19 paquetes estimables (10 `deferred` + 9 `type`).
   - Prueba principal (`relay_rate = relay_links / links`, definición original
     de F1): `deferred n=10`, `ρ(φ, relay_rate) = −0.2671`, `p_perm = 0.4466`,
     IC bootstrap 95% `[−0.788, 0.503]`; `pooled n=19`, `ρ = −0.2448`,
     `p_perm = 0.3074`. En ambos `|ρ| < 0.65`: **el falsador no se dispara**.
   - Secundaria por puentes (`relay / bridges`): `deferred −0.3356`,
     `pooled −0.1746`. Mismo veredicto.
   - No se vende como independencia: 6/10 tasas `deferred` son cero y `n=10`
     es modesto.
2. **Empalme exacto con el corpus congelado `a286029`.**
   Los 4 paquetes comunes reproducen 473 puentes (`97+211+23+142`), 15
   `relay_edges` idénticos y 384 enlaces idénticos; las estadísticas de enlace
   antiguas (`0/71`, `14/165`, `6/15`, `28/133`) se reproducen exactamente.
   Distinción de denominadores explícita: `sentry-sdk 6/15 = 40 %` (enlaces) vs
   `2/23 = 8.7 %` (puentes).
3. **Falsación de dos identidades de dirección.**
   `c2_implies_forward_only` y `r_implies_terminal` fallan en 5/29 paquetes
   (`anthropic`, `dagster`, `huggingface_hub`, `mlflow`, `pinecone`; 24/29
   pasan). Los 38 puentes-relevo se reparten **29 forward-only / 7 return-only
   / 2 both** (9/38 no forward-only). `terminal_equals_c2_zero` 29/29. La
   regularidad «todo relevo es forward-only» no rige como ley universal.

## Trabajo abierto (no parte de las afirmaciones principales)

- **`H_RELEVO_OBS` (exploratoria, post-hoc):** `ρ(relay_rate, Δ_obs_jaccard)
  = +0.785` en `deferred n=10` (también `cycles_rt_L2_L4 = +0.669`); requiere
  prueba fuera de muestra antes de afirmarse.
- **`H_RELEVO_DIRECCION`:** falta la condición estructural que separa
  `forward_only` de `return_only`/`both`; los 5 paquetes contraejemplo y el
  reparto `29/7/2` dejan la pregunta abierta.

Ningún otro frente se trata en este corte.

## Contenido

- `f1_emparejado/` — bundle congelado (19 archivos, `SHA256SUMS.txt` 19/19 OK):
  - `NOTA_F1_EMPAREJADO.md` — nota de falsación completa.
  - `ORDEN_OPERATIVO_F1_EMPAREJADO.md` — índice operativo.
  - `medir_relevo_wheels.py` (GPL-3.0-or-later) — medición sobre 29 wheels.
  - `analizar_f1_emparejado.py` (GPL-3.0-or-later) — F1 y checks.
  - `relevo_wheels_29.json`, `resultado_f1_emparejado.json`,
    `salida_f1_emparejado.txt` — datos y salida (CC BY 4.0).
  - `SHA256SUMS_F1_EMPAREJADO.txt` — manifiesto del corte (7/7 OK).
  - `datos/` — `grafos_29.json`, `resultado_orto_3e.json`,
    `brazo_extincion_a286029.json` (entradas congeladas, CC BY 4.0).
  - `instrumento/` — módulos congelados (`fase_py.py` MIT; resto
    GPL-3.0-or-later; `PROVENANCE.md`).
- `LICENSE` (GPLv3), `LICENSE-CC-BY-4.0.txt`, `LICENSE-MIT-fase_py.txt`,
  `LICENSES.md`.
- `verificar_publicacion.py` — verificador integral sin red (7 bloques).
- `CITATION.cff`, `.zenodo.json`, `zenodo.md` — metadatos de cita/depósito.
- `depositar_zenodo.py` — ensayo por defecto; publica solo con `--ejecutar` y
  `ZENODO_TOKEN`.
- `RELEASE_NOTES_v1.0.0.md` — notas de la etiqueta `v1.0.0`.
- `SHA256SUMS_PUBLICACION.txt` — hashes de los entregables de publicación.

## Reproducir

```bash
python3.14 -B verificar_publicacion.py          # 7/7 bloques VERDE

cd f1_emparejado
shasum -a 256 -c SHA256SUMS_F1_EMPAREJADO.txt   # 7/7 OK
shasum -a 256 -c SHA256SUMS.txt                 # 19/19 OK
python3.14 -B analizar_f1_emparejado.py         # reproduce JSON byte a byte

# re-medición completa (~7 min; requiere extraer los 29 wheels de PyPI;
# nombres y sha256 en datos/resultado_orto_3e.json):
python3.14 -B medir_relevo_wheels.py \
  --wheels-dir /ruta/a/wheels_29/extracted \
  --out /tmp/relevo_wheels_29.json
```

## Cita

Cita la release `v1.0.0` del repositorio
`https://github.com/alexisromtz-lab/orto3e-f1` y el DOI de Zenodo (pendiente
de depósito del dueño; ver `zenodo.md`). Código GPL-3.0-or-later; nota, datos
y salida CC BY 4.0.
