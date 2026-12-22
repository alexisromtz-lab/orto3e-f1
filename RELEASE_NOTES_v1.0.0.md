# orto3e-f1 v1.0.0 — Salida 4

## Cerrado

- **F1 en mismo snapshot:** 29/29 wheels; `deferred n=10`
  `ρ(φ, relay_rate) = −0.2671` (`p_perm = 0.4466`), `pooled n=19`
  `ρ = −0.2448` (`p_perm = 0.3074`); `|ρ| < 0.65`, el falsador no se dispara
  (no es prueba de independencia).
- **Empalme exacto con `a286029`:** 473 puentes (`97+211+23+142`), 15
  puentes-relevo y 384 enlaces idénticos; denominadores enlaces vs puentes
  explícitos.
- **Falsación de dirección:** `c2_implies_forward_only` y
  `r_implies_terminal` caen en 5/29 paquetes; 38 relevos: 29 forward-only /
  7 return-only / 2 both.

## Trabajo abierto (no reclamado como cerrado)

- `H_RELEVO_OBS`: `ρ(relay_rate, Δ_obs_jaccard) = +0.785`, post-hoc, `n=10`.
- `H_RELEVO_DIRECCION`: condición estructural que separe `forward_only` de
  `return_only`/`both`.

## Verificación

- `f1_emparejado/SHA256SUMS_F1_EMPAREJADO.txt`: 7/7 OK.
- `f1_emparejado/SHA256SUMS.txt`: 19/19 OK.
- `verificar_publicacion.py`: VERDE en 7 bloques (sin red).
- Licencia dual: código GPL-3.0-or-later (`LICENSE`); `fase_py.py` upstream
  MIT (`LICENSE-MIT-fase_py.txt`); nota, JSON, salida, datos y manifiesto
  CC BY 4.0 (`LICENSE-CC-BY-4.0.txt`).
