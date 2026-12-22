# Procedencia del instrumento vendorizado

Módulos congelados usados por `medir_relevo_wheels.py`; se copiaron al bundle
para que la re-medición no dependa de rutas temporales de sesión.

| archivo local | origen | sha256 original | cambio aplicado |
|---|---|---|---|
| `fase_py.py` | `alexisromtz-lab/alexisromtz-lab` (`tools/fase_py.py`, tag `v0.4.0`, commit `9a7dc54`) | `52585d9f143509c9c901d2300a55e0b47aac32f5080e68a5c96d9a3017d90152` | ninguno |
| `metricas_null.py` | `.../scratchpad/comun/metricas_null.py` | `397691d28add863b37a618850c3d70f43ba2d25a1e67f7861d1cb6b3ae517714` | `REPO_FASE_PY` → `fase_py.py` hermano |
| `medir_redundancia_peeler.py` | `.../H_REDUNDANCIA_PEELER/medir_redundancia_peeler.py` | `93192b86fe9f3a5d1b462a616ea1d302e3b673c1586212af45d8c364fd7c1330` | `sys.path` → `HERE`; `REPO_FASE_PY` → `fase_py.py` hermano |
| `medir_bisagra_ancla.py` | `.../H_REDUNDANCIA_PEELER/medir_bisagra_ancla.py` | `8388352786568b4624e9fc0500fa3f4043209cf5d28a0d1f204fe130189a1c7b` | ninguno |
| `medir_dominador_puentes.py` | `leads-fase-py/medir_dominador_puentes.py` (`a286029`) | `b69f206a59f5287b224d149f80cf691f8e73c2f95c05b6802cdc150a4bce1e67` | `PRIOR` → `TARGET` (carpeta local) |
| `medir_brazo_extincion.py` | `leads-fase-py/medir_brazo_extincion.py` (`a286029`) | `20e5d04e2b6d1b96018a39d11cb3dc9295a6097aaca0c6f08b6e48180ea78ef6` | ninguno |
| `proyectar_direccion.py` | `investigacion-familias/proyectar_direccion.py` | `ac9e3c53a2fe9bd7373c224d453acfbf42ff8306faa680217ddbbe6fe01f57ec` | `sys.path` → carpeta local |

Los cambios son solo de resolución de rutas; la lógica de extracción, SCC,
puentes, dominadores y espectro es la del instrumento congelado.

Licencias: `fase_py.py` es MIT (ver `LICENSE-MIT-fase_py.txt` en la raíz del
paquete de publicación); el resto de `instrumento/*.py` queda bajo
GPL-3.0-or-later. Los datos de `../datos/` quedan bajo CC BY 4.0.
