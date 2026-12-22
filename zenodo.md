# Zenodo — Salida 4 (`orto3e-f1` v1.0.0)

## Registro

- **Título:** H_ORTO_3E — F1 en corpus emparejado: φ frente a relevo de puentes y falsación de dos identidades de dirección
- **Autor:** José Alexis Román Martínez (`Román Martínez, José Alexis`)
- **ORCID:** `0009-0001-9116-075X`
- **Correo:** `alexis_romtz@hotmail.com`
- **Afiliación:** Platino Labs
- **Tipo:** Preprint (nota de falsación) + Software/Dataset (código, datos y manifiesto)
- **Versión:** v1.0.0
- **Idioma:** Español (`spa`)
- **Fecha:** 2026-12-22
- **Licencia del registro:** CC BY 4.0 (nota, JSON, salida, datos y manifiesto); el código se distribuye bajo **GPL-3.0-or-later**; `fase_py.py` upstream bajo **MIT**. Ver `LICENSES.md`.
- **DOI:** `[DOI]`
- **Repositorio:** https://github.com/alexisromtz-lab/orto3e-f1 (tag `v1.0.0`)

## Abstract

Corte técnico cerrado sobre `H_ORTO_3E` con el corpus emparejado `wheels_29` en
el mismo snapshot. Se midieron 29/29 wheels con el instrumento congelado
(`fase_py v0.4.0`) y se verificó 29/29 `N`, `E_all` y `cuenta` contra
`grafos_29.json` (0 mismatches): 5,780 puentes, 3,399 enlaces, 209
enlaces-relevo y 19 paquetes estimables (10 `deferred` + 9 `type`). La prueba
principal de F1, con la definición original `relay_rate = relay_links / links`,
da en `deferred n=10`: `ρ(φ, relay_rate) = −0.2671`, `p_perm = 0.4466`, IC
bootstrap 95% `[−0.788, 0.503]`; y en pooled `n=19`: `ρ = −0.2448`,
`p_perm = 0.3074`. Con el umbral congelado `|ρ| ≥ 0.65` el falsador no se
dispara; no se afirma independencia (6/10 tasas `deferred` nulas). La tasa
por puentes (secundaria) da `deferred −0.3356` y `pooled −0.1746`. Los 4
paquetes comunes reproducen exactamente el corpus congelado `a286029`: 473
puentes (`97+211+23+142`), 15 puentes-relevo y 384 enlaces idénticos; se
explicita la distinción de denominadores (p. ej. `sentry-sdk 6/15 = 40 %` por
enlaces vs `2/23 = 8.7 %` por puentes). En el mismo snapshot se falsan
`c2_implies_forward_only` y `r_implies_terminal` en 5/29 paquetes (`anthropic`,
`dagster`, `huggingface_hub`, `mlflow`, `pinecone`; 24/29 pasan): los 38
puentes-relevo se reparten 29 `forward_only` / 7 `return_only` / 2 `both`
(9/38 no `forward_only`). Trabajo abierto, separado de las afirmaciones
principales: `H_RELEVO_OBS` (`ρ(relay_rate, Δ_obs_jaccard) = +0.785`, post-hoc,
`n=10`) y `H_RELEVO_DIRECCION` (condición estructural pendiente que separe
`forward_only` de `return_only`/`both`).

## Métodos (resumen)

Corpus congelado `wheels_29` (29 wheels extraídos, mismo snapshot que el censo
`H_ORTO_3E`). Extracción con `fase_py v0.4.0` (sha256
`52585d9f143509c9c901d2300a55e0b47aac32f5080e68a5c96d9a3017d90152`);
`fast_puentes`; `analizar_puentes` (`Dom/PDom`, `F`, `R`, `dc`); `espectro`
(`C2_size`, `terminal`); dirección por `lado` (`F>0`/`R>0`). `link` = par de
puentes con `v(a)=u(b)`; `relay_link` = enlace con al menos un extremo no
terminal; `relay_rate = relay_links / links`. En `mba.lost_de_arista` se
inyectó en proceso un wrapper exacto solo para el caso sin SCC restante
(`nbconvert`, `tokenizers`; 4+4 llamadas), sin modificar los módulos
congelados. Verificación offline con `verificar_publicacion.py` (7 bloques
VERDE, sin red): manifiestos 7/7 y 19/19, hashes de fuentes, extracción 29/29,
empalme 473/15/384, dirección/totales, y reproducción byte a byte del JSON de
análisis.

## Límites

- `n=10` deferred (y 6/10 tasas en cero) es potencia baja: `|ρ| < 0.65` no
  prueba independencia entre `φ` y `relevo`.
- `φ` no está definido en 10/29 wheels; 2/29 no tienen enlaces; no son
  estimables para F1.
- En `dom=type`, `φ=0` en 9/9 (identidad algebraica); por eso la prueba
  principal es `deferred`.
- La regularidad de dirección se falsa dentro de este snapshot; no se propone
  una condición sustituta cerrada.
- `H_RELEVO_OBS` y `H_RELEVO_DIRECCION` son trabajo abierto y no forman parte
  de las afirmaciones principales.
- El paquete no reabre otros frentes (p. ej. F4/F5): quedan fuera de este
  corte.

## Keywords

dependency graphs; strong bridges; relay rate; falsification; paired corpus;
Python packaging; SCC spectrum; reproducibility.

## Ficheros para subir

- `orto3e-f1-v1.0.0.tar.gz` (archivo determinista del tag `v1.0.0`)
- `SHA256SUMS_PUBLICACION.txt`
- `README.md`, `LICENSES.md`, `LICENSE`, `LICENSE-CC-BY-4.0.txt`,
  `LICENSE-MIT-fase_py.txt`
- `zenodo.md`, `CITATION.cff`, `.zenodo.json`

## Metadatos JSON

Bloque listo para pegar/llamar a la API en `.zenodo.json` y al final de este
archivo:

```json
{
  "title": "H_ORTO_3E — F1 en corpus emparejado: φ frente a relevo de puentes y falsación de dos identidades de dirección",
  "upload_type": "publication",
  "publication_type": "preprint",
  "description": "<p>Corte técnico cerrado / nota de falsación sobre <code>H_ORTO_3E</code> con el corpus emparejado <code>wheels_29</code> en el mismo snapshot.</p><p><strong>F1 (relevo de puentes frente a φ):</strong> 29/29 wheels medidos con <code>fase_py v0.4.0</code> y verificados 29/29 contra <code>grafos_29.json</code>; 5,780 puentes, 3,399 enlaces, 209 enlaces-relevo; 19 paquetes estimables (10 deferred + 9 type). Prueba principal con <code>relay_rate = relay_links / links</code>: <code>deferred n=10</code>, <code>ρ = −0.2671</code>, <code>p_perm = 0.4466</code>; <code>pooled n=19</code>, <code>ρ = −0.2448</code>, <code>p_perm = 0.3074</code>. Con umbral <code>|ρ| ≥ 0.65</code> el falsador no se dispara (no se afirma independencia: 6/10 tasas deferred nulas).</p><p><strong>Empalme exacto:</strong> los 4 paquetes comunes reproducen 473 puentes (97+211+23+142), 15 puentes-relevo y 384 enlaces idénticos frente a <code>a286029</code>; denominadores explícitos (<code>sentry-sdk 6/15 = 40%</code> por enlaces vs <code>2/23 = 8.7%</code> por puentes).</p><p><strong>Falsación de dirección:</strong> <code>c2_implies_forward_only</code> y <code>r_implies_terminal</code> caen en 5/29 paquetes (<code>anthropic</code>, <code>dagster</code>, <code>huggingface_hub</code>, <code>mlflow</code>, <code>pinecone</code>); reparto de 38 relevos: 29 forward-only / 7 return-only / 2 both.</p><p><strong>Trabajo abierto (no parte de las afirmaciones principales):</strong> <code>H_RELEVO_OBS</code> (ρ = +0.785 con Δ_obs en deferred n=10, post-hoc) y <code>H_RELEVO_DIRECCION</code> (condición estructural pendiente).</p><p>Licencia: nota, JSON, salida, datos y manifiesto bajo CC BY 4.0; código bajo GPL-3.0-or-later; <code>fase_py.py</code> upstream bajo MIT.</p>",
  "language": "spa",
  "license": "cc-by-4.0",
  "access_right": "open",
  "version": "1.0.0",
  "publication_date": "2026-12-22",
  "creators": [
    {"name": "Román Martínez, José Alexis", "affiliation": "Platino Labs", "orcid": "0009-0001-9116-075X"}
  ],
  "keywords": ["dependency graphs", "strong bridges", "relay rate", "falsification", "paired corpus", "Python packaging", "SCC spectrum", "reproducibility"],
  "related_identifiers": [
    {"identifier": "https://github.com/alexisromtz-lab/orto3e-f1", "relation": "isSupplementTo", "resource_type": "software", "scheme": "url"}
  ],
  "notes": "Bundle f1_emparejado con 19 archivos y manifiesto SHA-256 verificado (7/7 corte + 19/19 bundle); verificador integral VERDE en 7 bloques. Código GPL-3.0-or-later; fase_py.py upstream MIT; nota, JSON, salida, datos y manifiesto CC BY 4.0. Repositorio: https://github.com/alexisromtz-lab/orto3e-f1 (tag v1.0.0)."
}
```
