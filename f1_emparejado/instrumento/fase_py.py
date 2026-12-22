#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# HUELLA-FASE-PY-20261128
"""Fase PY: la particion por fase de ejecucion, decidida solo con la sintaxis.

El mismo invariante de `fase_ast.py` en otro lenguaje, y con una diferencia que
es algebraica y no comercial: TypeScript tiene DOS operadores sobre las aristas
—la sintaxis (`f`, `import type`) y la elision por uso (`g`, lo que el emisor
borra aunque nadie lo declarase)—, asi que su grafo de ejecucion no se puede
reconstruir sin el compilador. CPython tiene uno solo:

  · `g` NO EXISTE. Ningun importador de Python borra una sentencia `import`:
    `from __future__ import annotations` difiere la evaluacion de anotaciones,
    no la ejecucion del import. Por construccion del lenguaje, `g == 0` en todo
    interprete CPython. No es una medicion: es una propiedad.

Lo que Python si tiene es un operador DISTINTO, invisible en el grafo que
publican los linters de arquitectura (import-linter, tach, grimp): el import
dentro del cuerpo de una funcion no se ejecuta al importar el modulo, sino al
llamarla. Un grafo de modulos que lo cuenta como arista de importacion infla el
grafo y, con el, inventa ciclos. La particion honesta es ternaria y disjunta:

    E = E_import  (se ejecuta mientras el modulo se importa)
      u E_deferred (solo se ejecuta al llamar a una funcion del modulo)
      u E_type    (no se ejecuta nunca: guarda TYPE_CHECKING, que es False)

Las tres clases se deciden sobre el AST sin ejecutar el sujeto, sin compilar y
sin perfil de emision. Eso es un resultado de diseno para un lector de grafos:
en Python la particion es EXACTA; en TypeScript es una cota inferior que el
emisor tiene que cerrar.

Universo declarado (U): ficheros `.py` del arbol, excluidos `.git`,
`node_modules`, `__pycache__`, `.venv`, `build`, `dist`, `.tox`, `.mypy_cache`
y `.pytest_cache`. Arista = sentencia `import`/`from ... import` cuyo modulo
resuelve a un fichero DEL arbol; los desnudos (`import os`) son externos y no
entran. Una arista sin resolver se publica en `sin_resolver` y nunca se cuenta
como cero.

Un nombre que NO puede estar en el arbol se decide EN DISCO: si un prefijo intermedio
—`poetry/core/`— no existe, el nombre pertenece a otra distribucion que comparte el
espacio de nombres y la arista es externa, como `import os`; su masa se publica en
`externos_por_prefijo`. Si el prefijo existe y la hoja no, es un fallo del indice y va
a `sin_resolver`. Se pregunta al disco y no al indice a proposito: un fichero podado
(`.venv`, `build`) existe, y absolverlo seria un cero que no lo es.

Codominio de <E_type> (`rho_reserva`, H-P6-6). `V_runtime` es el destino de una arista
que se ejecuta —de importacion o diferida, porque la diferida se ejecuta al llamar—, y
`rho_reserva` es la fraccion de aristas de tipo cuyo destino queda FUERA de el. Decide
si `t` mide superficie de tipos reservada o solo una convencion de importacion.

Particion de dominio (`t_prod`, H-P6-8). V = V_prod u V_test, donde V_test son los ficheros
de ORIGEN cuya ruta cae bajo un directorio `tests`/`test` o cuyo nombre es `conftest.py`,
`test_*.py` o `*_test.py`. El corte es por origen —cada arista tiene un unico origen—, asi
que la particion es EXACTA y se verifica, no se asume: origen_prod + origen_test == aristas
y tipo_prod + tipo_test == type. Como `t` = type/aristas, `t` es la media ponderada de
`t_prod` y `t_test` con peso sigma = origen_test/aristas. Una sola cifra colapsa tres
numeros: no distingue un nucleo tipado de un arbol de pruebas tipado, y `t_prod` es la
parte que si habla de lo que se envia.

Proxies gratuitos del peso (`sigma`, H-P6-9). `sigma` es una cuota de ARISTAS y un recuento
del sistema de ficheros es una cuota de NODOS: la pregunta practica es si la segunda predice
la primera, porque entonces un auditor ligero acota `sigma` sin parser. Se miden dos:
`r_fich` = fich_test/ficheros y `r_lineas` = lineas_test/lineas —contar lineas no cuesta una
lectura, el fichero se lee igual para el AST—. Las dos particiones son exactas sobre el
universo indexado (fich_prod + fich_test == ficheros y lineas_prod + lineas_test == lineas)
y se verifican, no se asumen.

Cota que (t, sigma) deja sobre `t_prod` sin medir el dominio: es algebra, no medicion. De
`t_prod = (t - sigma*t_test)/(1 - sigma)` con `t_test` en [0, 1] sale
[ max(0, (t - sigma)/(1 - sigma)), min(1, t/(1 - sigma)) ], y el ancho de ese intervalo es
lo unico que la pareja aporta sobre el nucleo. Con `sigma = 0` colapsa en `t` (exacto).

Fuera de muestra (H-P6-10). La cohorte de seis es el material publicado: cambiar su tamano
moveria cada tabla ya citada y el veredicto de H-P6-9, que es una funcion de la cohorte. El
septimo sujeto se mide aparte, con su pin fijado ANTES de clonar (`OOS`) y en su propia
captura, y el veredicto se lee contra la captura de la cohorte —nunca contra el arbol
abierto—. Sus tres clausulas van selladas aqui antes de que exista el dato.

Espina del nucleo (H-P6-11). `t` dice cuanta masa de tipo hay; `sigma` dice de que lado
del arbol nace; ninguna de las dos dice EN CUANTOS MODULOS aterriza, que es lo unico que
un lector puede intervenir. La espina es el reparto de las aristas productivo -> productivo
por modulo destino, y se publica como el numero minimo de modulos que cubren la mitad de
esa masa. Dos clausulas selladas antes de medir: que ese numero quepa en el 20 % del nucleo
(presupuesto de remediacion) y que cubrir la mitad del acoplamiento TOTAL no pida menos
modulos que cubrir la mitad del de TIPO (especificidad: el tipo es una espina, no una niebla).

Informe y recuperacion (H-P6-12). La espina se vende como lista de ficheros a blindar, y la
pregunta que decide quien puede producirla es si esa lista se recupera del grafo que CPython
EJECUTA —fase `import`, con `TYPE_CHECKING` plegado a False—, que se obtiene sin resolver
anotaciones. Dos clausulas selladas antes de leer el dato: que el grafo ejecutado nombre al
menos tres cuartos de la lista de tipo (falsador: menos de la mitad) y que su destino mas
cargado pertenezca a esa lista (falsador: queda fuera). El informe por sujeto se emite desde
las tres capturas y nunca desde el arbol: se regenera y se compara byte a byte, que es como
una cifra publicada deja de derivar.

Guardas: el test de un `if` se evalua con un plegado de constantes minimo bajo
`TYPE_CHECKING == False`. `if not TYPE_CHECKING:` es runtime (su cuerpo SI se
ejecuta), y contarlo como tipo seria el falso verde de la direccion peligrosa.
`if TYPE_CHECKING or <desconocido>:` no se decide: se cuenta como importacion y
se publica en `guardas_indecisas`. Un `if` corriente (`if os.name == "nt":`) no
es una guarda de tipos: su cuerpo se cuenta como importacion —la direccion
conservadora, que no esconde ciclos— y NO engorda `guardas_indecisas`, que si no
publicaria el censo de todos los `if` del sujeto bajo un nombre que promete otra
cosa.

Gramatica: el universo lo recorta el parser, no el repositorio. Un fichero que
la version de Python que corre el instrumento no sabe leer queda FUERA de las
aristas, asi que se publica en `fallos_parse` y un sujeto con ficheros ilegibles
no entra en el veredicto (RC de cobertura). Medido: con CPython 3.9 el sujeto
`pydantic` perdia 6 ficheros —entre ellos `_internal/_generics.py`— y 45 aristas.
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

PODADOS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "build", "dist",
    ".tox", ".mypy_cache", ".pytest_cache", ".eggs", "site-packages",
}

# El pin es un SHA COMPLETO a proposito: `git fetch origin <abreviado>` lo lee como
# nombre de rama y falla con "couldn't find remote ref". Medido, no supuesto.
SUJETOS = [
    {"etiqueta": "rich", "repo": "https://github.com/Textualize/rich",
     "pin": "3a109ccdffe5b2d0e30684a304fbd388e99ce57b"},
    {"etiqueta": "textual", "repo": "https://github.com/Textualize/textual",
     "pin": "5e5b7ef58b8c5572c13a3ff9027d756623661495"},
    {"etiqueta": "httpx", "repo": "https://github.com/encode/httpx",
     "pin": "e347fb5e93b91f7cf63a575f595f33db8d90fe20"},
    {"etiqueta": "fastapi", "repo": "https://github.com/tiangolo/fastapi",
     "pin": "05e6df7e906c3decba377c37548019973f40bf15"},
    {"etiqueta": "pydantic", "repo": "https://github.com/pydantic/pydantic",
     "pin": "6449f80db0214a95178b6b80a3613451b924a4f1"},
    {"etiqueta": "poetry", "repo": "https://github.com/python-poetry/poetry",
     "pin": "3cc663a738522c90dc2b50fcadc74e39ada4b73a"},
]

# Septimo sujeto, FUERA DE MUESTRA (H-P6-10). No entra en SUJETOS: la cohorte de seis es
# el material ya publicado, y una septima fila moveria cada tabla citada. Su pin se fija
# antes de clonar —un sujeto elegido despues de ver su numero no es una muestra— y su
# captura es propia, para que el turno siguiente responda sin red y sin AST.
OOS = {
    "etiqueta": "aiohttp",
    "repo": "https://github.com/aio-libs/aiohttp",
    "pin": "34cd9bed988cebc11d3b5e541d9bd616c4e69d16",
}

CLASES = ("import", "deferred", "type")


def _podado(ruta: pathlib.Path, raiz: pathlib.Path) -> bool:
    return any(p in PODADOS or p.endswith(".egg-info") for p in ruta.relative_to(raiz).parts)


def _es_test(ruta: pathlib.Path, raiz: pathlib.Path) -> bool:
    """¿El ORIGEN es codigo de pruebas? Se decide por ruta, no por contenido.

    Un directorio `tests`/`test` en cualquier nivel, o un nombre `conftest.py`,
    `test_*.py` o `*_test.py`. Es una definicion, no un juicio: por eso se publica
    junto a `t_prod` y quien discrepe puede recalcularla con su propio criterio.
    """
    partes = ruta.relative_to(raiz).parts
    if any(p in ("tests", "test") for p in partes[:-1]):
        return True
    nombre = partes[-1]
    return nombre == "conftest.py" or nombre.startswith("test_") or nombre.endswith("_test.py")


def verdad_runtime(test: ast.expr):
    """Verdad del test en tiempo de importacion, con TYPE_CHECKING == False.

    Devuelve True, False o None (indecidible sin ejecutar el sujeto).
    """
    if isinstance(test, ast.Name):
        if test.id == "TYPE_CHECKING":
            return False
        if test.id == "__debug__":
            return None
        if test.id in ("True", "False"):
            return test.id == "True"
        return None
    if isinstance(test, ast.Attribute):
        return False if test.attr == "TYPE_CHECKING" else None
    if isinstance(test, ast.Constant) and isinstance(test.value, bool):
        return test.value
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        v = verdad_runtime(test.operand)
        return None if v is None else (not v)
    if isinstance(test, ast.BoolOp):
        valores = [verdad_runtime(v) for v in test.values]
        if isinstance(test.op, ast.And):
            if any(v is False for v in valores):
                return False
            return True if all(v is True for v in valores) else None
        if any(v is True for v in valores):
            return True
        return False if all(v is False for v in valores) else None
    return None


def _menciona_guarda(test: ast.AST) -> bool:
    """True si el test nombra `TYPE_CHECKING`: es una guarda de tipos, se decida o no."""
    for nodo in ast.walk(test):
        if isinstance(nodo, ast.Name) and nodo.id == "TYPE_CHECKING":
            return True
        if isinstance(nodo, ast.Attribute) and nodo.attr == "TYPE_CHECKING":
            return True
    return False


def _indice(raiz: pathlib.Path):
    """Modulo punteado -> fichero. Soporta `src/` y paquetes de espacio de nombres (PEP 420).

    La raiz de un modulo no la decide un `__init__.py`: hay arboles validos sin uno solo
    (`poetry` declara `src/poetry/` como espacio de nombres), y anclar el indice en el
    `__init__.py` los parte en ficheros sueltos que nadie puede resolver.
    """
    raices = [raiz / "src"] if (raiz / "src").is_dir() else []
    raices.append(raiz)
    modulos: dict[str, pathlib.Path] = {}
    colisiones = 0
    for p in sorted(raiz.rglob("*.py")):
        if _podado(p, raiz):
            continue
        base = max((r for r in raices if r in p.parents), key=lambda r: len(r.parts))
        partes = list(p.relative_to(base).parts)
        partes[-1] = p.stem
        if partes[-1] == "__init__":
            partes = partes[:-1]
        if not partes:
            continue
        nombre = ".".join(partes)
        if nombre in modulos:
            colisiones += 1
            continue
        modulos[nombre] = p
    return modulos, colisiones


def _aviso_raiz_paquete(raiz: pathlib.Path):
    """La RUTA que se pasa es el ARBOL, no el paquete de dentro.

    `_indice` deja fuera el `__init__.py` de la raiz porque ahi ES la raiz, no un modulo
    dentro de ella (linea `if not partes: continue`). Consecuencia medible: apuntar a
    `mipaq/` en vez de al directorio que lo contiene mide dos ficheros de tres y pierde
    las importaciones del `__init__` sin contarlas como `sin_resolver` — el denominador
    de todas las cuotas se encoge en silencio, que es justo lo que el contrato prohibe.
    Se avisa; no se inventa un nombre para un modulo que no tiene uno.
    """
    if (raiz / "__init__.py").is_file():
        return (f"{raiz.name}: aviso — la raiz tiene __init__.py y no se cuenta como"
                " modulo (la raiz es el arbol, no un paquete dentro de si misma);"
                " sus importaciones se declaran como deuda de cobertura."
                " Pasa el directorio que la CONTIENE para medirla como paquete.")
    return None


def _destino(candidatos, modulos):
    """Primer candidato que existe, del mas especifico al mas general."""
    for c in sorted(candidatos, key=len, reverse=True):
        if c in modulos:
            return c
    return None


def _existe(segs, bases) -> bool:
    """El prefijo `segs`, como fichero o como directorio, en alguna raiz de codigo."""
    return any(
        (b.joinpath(*segs).with_suffix(".py")).is_file() or b.joinpath(*segs).is_dir()
        for b in bases
    )


def _en_arbol(nombre: str, bases) -> bool:
    """¿Puede este nombre vivir en el arbol? Se decide EN DISCO, no en el indice.

    Un prefijo intermedio ausente cierra la pregunta: `poetry.core.constraints.version`
    no puede existir si no hay `poetry/core/`. Es OTRA distribucion que comparte el
    espacio de nombres, no un fallo del indice; contarla como fallo hunde la cobertura
    de un sujeto entero y fabrica un NO_MEDIDO donde habia una medicion.

    Se pregunta al disco y no al indice a proposito: un fichero que el indice poda
    (`.venv`, `build`) SI existe, y absolverlo seria un cero que no lo es. Solo el
    nombre completo y sus prefijos cuentan; la hoja ausente de un prefijo vivo se queda
    en `sin_resolver`, que es donde el lector mira cuando el indice pierde algo.
    """
    segs = nombre.split(".")
    return all(_existe(segs[:i], bases) for i in range(1, len(segs)))


class Lector(ast.NodeVisitor):
    def __init__(self, modulo: str, es_paquete: bool, modulos, topes, bases=None):
        self.modulo = modulo
        self.es_paquete = es_paquete
        self.modulos = modulos
        self.topes = topes
        self.bases = bases if bases is not None else [pathlib.Path(".")]
        self.profundidad = 0
        self.guarda = 0
        self.externos = 0
        self.cuenta = {c: 0 for c in CLASES}
        self.aristas: dict[str, set[str]] = {c: set() for c in CLASES}
        # Ocurrencias por destino: el codominio de E_type es el objeto de H-P6-6, y
        # `aristas` lo deduplica. Mismo denominador que la columna `type` publicada.
        self.destinos: dict[str, dict[str, int]] = {c: {} for c in CLASES}
        self.sin_resolver: list[str] = []
        self.indecisas = 0
        self.p563 = False

    # Una funcion difiere sus imports; sus decoradores y valores por defecto no.
    def visit_FunctionDef(self, node):
        self._funzione(node)

    def visit_AsyncFunctionDef(self, node):
        self._funzione(node)

    def _funzione(self, node):
        for d in node.decorator_list:
            self.visit(d)
        for d in list(node.args.defaults) + [x for x in node.args.kw_defaults if x]:
            self.visit(d)
        self.profundidad += 1
        for s in node.body:
            self.visit(s)
        self.profundidad -= 1

    def visit_If(self, node):
        v = verdad_runtime(node.test)
        if v is None:
            if _menciona_guarda(node.test):
                self.indecisas += 1
            self.generic_visit(node)
            return
        cuerpo = (True, False) if v else (False, True)
        for ejecuta, rama in ((cuerpo[0], node.body), (cuerpo[1], node.orelse)):
            if not ejecuta:
                self.guarda += 1
            for s in rama:
                self.visit(s)
            if not ejecuta:
                self.guarda -= 1

    def visit_ImportFrom(self, node):
        if node.module == "__future__" and any(a.name == "annotations" for a in node.names):
            self.p563 = True
        if node.level:
            pkg = self.modulo.split(".") if self.es_paquete else self.modulo.split(".")[:-1]
            base = pkg[: max(0, len(pkg) - (node.level - 1))]
        else:
            base = []
        cands = []
        if node.module:
            cands.append(".".join(base + node.module.split(".")))
            cands.extend(
                ".".join(base + node.module.split(".") + [a.name])
                for a in node.names if a.name != "*"
            )
        else:
            cands.extend(".".join(base + [a.name]) for a in node.names if a.name != "*")
            # `from . import X` donde X es un ATRIBUTO y no un submodulo: lo que se
            # importa es el paquete. Sin este candidato la arista desaparece del grafo
            # y el denominador de todas las cuotas se encoge sin decirlo.
            if base:
                cands.insert(0, ".".join(base))
        if not cands:
            return
        self._registrar(cands, node.module or cands[0], cands[0])

    def visit_Import(self, node):
        for alias in node.names:
            partes = alias.name.split(".")
            cands = [".".join(partes[: i + 1]) for i in range(len(partes))]
            if not cands:
                continue
            self._registrar(cands, alias.name, alias.name)

    def _registrar(self, cands, nombre, modulo):
        destino = _destino(cands, self.modulos)
        if destino is None:
            if modulo.split(".")[0] in self.topes:
                if _en_arbol(modulo, self.bases):
                    self.sin_resolver.append(nombre)
                else:
                    self.externos += 1
            return
        clase = "type" if self.guarda else ("deferred" if self.profundidad else "import")
        self.cuenta[clase] += 1
        self.aristas[clase].add(destino)
        self.destinos[clase][destino] = self.destinos[clase].get(destino, 0) + 1


def _scc(ady: dict[str, set[str]]):
    """Componentes fuertemente conexas de tamano > 1 (Tarjan iterativo)."""
    idx: dict[str, int] = {}
    low: dict[str, int] = {}
    pila: list[str] = []
    en_pila: set[str] = set()
    salida: list[list[str]] = []
    reloj = 0
    for raiz in sorted(ady):
        if raiz in idx:
            continue
        idx[raiz] = low[raiz] = reloj
        reloj += 1
        pila.append(raiz)
        en_pila.add(raiz)
        trabajo = [(raiz, iter(sorted(ady.get(raiz, ()))))]
        while trabajo:
            v, it = trabajo[-1]
            hijo = None
            for w in it:
                if w not in idx:
                    hijo = w
                    break
                if w in en_pila:
                    low[v] = min(low[v], idx[w])
            if hijo is not None:
                idx[hijo] = low[hijo] = reloj
                reloj += 1
                pila.append(hijo)
                en_pila.add(hijo)
                trabajo.append((hijo, iter(sorted(ady.get(hijo, ())))))
                continue
            trabajo.pop()
            if trabajo:
                padre = trabajo[-1][0]
                low[padre] = min(low[padre], low[v])
            if low[v] == idx[v]:
                comp = []
                while True:
                    w = pila.pop()
                    en_pila.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                if len(comp) > 1:
                    salida.append(sorted(comp))
    return salida


def _scc_todas(ady: dict[str, set[str]], nodos) -> list[list[str]]:
    """Particion SCC completa sobre el universo declarado, con aislados y lazos.

    `_scc` devuelve solo componentes de tamano > 1 porque es lo que la tabla publica como
    ciclos; para los ciclos de un grafo (beta1) las clases unitarias tambien existen. Un
    modulo con un lazo importa un ciclo de longitud 1 y no aparece en `_scc`.
    """
    comps = _scc(ady)
    ocupadas = {v for c in comps for v in c}
    return comps + [[v] for v in sorted(nodos) if v not in ocupadas]


def _metricas_scc(aristas: set[tuple[str, str]], nodos) -> dict:
    """Metricas de SCC de un grafo ya construido: no mide fases ni arboles.

    `aristas` son pares unicos (origen, destino), lazos incluidos. `nodos` declara el
    universo del grafo —todos los modulos indexados—, asi que `cond_v` y `cond_c` cuentan
    tambien los aislados: `beta1_cond = E_c - V_c + c` se calcula sobre esa particion y no
    sobre una foto que borra los nodos sin aristas.
    """
    universo = set(nodos) | {o for o, _ in aristas} | {d for _, d in aristas}
    ady: dict[str, set[str]] = {}
    for o, d in aristas:
        ady.setdefault(o, set()).add(d)
        ady.setdefault(d, set())
    comps = _scc(ady)
    part = _scc_todas(ady, universo)
    m = len(part)
    beta_scc = 0
    for comp in part:
        dentro = set(comp)
        e = sum(1 for u in comp for v in ady.get(u, ()) if v in dentro)
        beta_scc += e - len(comp) + 1
    cid = {}
    for i, comp in enumerate(part):
        for v in comp:
            cid[v] = i
    ec = set()
    for o, d in aristas:
        a, b = cid[o], cid[d]
        if a != b:
            ec.add((a, b))
    padre = list(range(m))

    def raiz(x):
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x

    for a, b in ec:
        ra, rb = raiz(a), raiz(b)
        if ra != rb:
            padre[ra] = rb
    c = len({raiz(i) for i in range(m)})
    return {
        "scc_mayor": max((len(c) for c in comps), default=0),
        "scc_n": len(comps),
        "scc_modulos": sum(len(c) for c in comps),
        "m": m,
        "beta1_scc": beta_scc,
        "beta1_cond": len(ec) - m + c,
        "cond_e": len(ec),
        "cond_v": m,
        "cond_c": c,
    }


def _puentes_fuertes(aristas: set[tuple[str, str]], nodos,
                     aristas_clases: dict[str, set[tuple[str, str]]], base: dict) -> dict:
    """Puentes fuertes de la SCC mayor de la union, con impacto por arista.

    Un puente fuerte es una arista intra-SCC cuya retirada parte la SCC. Se publica el
    impacto real —`dcmax` = Delta |C_max|, `dm` = Delta m_S—, no solo el conteo: un
    `peelers` con Delta 1 suelta una hoja y no parte el nucleo; una `fractura` con Delta > 1
    si lo parte. Los lazos no son puentes y las aristas fuera de la SCC mayor no entran.
    """
    ady: dict[str, set[str]] = {}
    for o, d in aristas:
        ady.setdefault(o, set()).add(d)
        ady.setdefault(d, set())
    cs = _scc(ady)
    base_vacio = {
        "fase": "all",
        "universo": len(set(nodos) | {o for o, _ in aristas} | {d for _, d in aristas}),
        "scc_mayor": base["scc_mayor"],
        "m": base["m"],
        "n": 0,
        "peelers": 0,
        "fracturas": 0,
        "sin_cambio_cmax": 0,
        "max_dcmax": 0,
        "por_tipo": {},
        "por_clase": {c: 0 for c in CLASES},
        "dcmax_hist": {},
        "dm_hist": {},
        "aristas": [],
        "conjunto": {"scc_mayor": base["scc_mayor"], "m": base["m"], "dcmax": 0, "dm": 0},
        "hub": None,
        "top_incidencia": [],
    }
    if not cs:
        return base_vacio
    L = set(sorted(cs, key=lambda c: (-len(c), c))[0])
    intra = sorted((o, d) for o, d in aristas if o in L and d in L and o != d)
    n = len(set(nodos) | {o for o, _ in aristas} | {d for _, d in aristas})
    puentes = []
    for o, d in intra:
        ady[o].discard(d)
        try:
            cs2 = _scc(ady)
            cmax2 = max((len(c) for c in cs2), default=0)
            m2 = n - sum(len(c) for c in cs2) + len(cs2)
            dm = m2 - base["m"]
            dc = base["scc_mayor"] - cmax2
            if dm > 0 or dc > 0:
                clases = [c for c in CLASES if (o, d) in aristas_clases[c]]
                tipo = "+".join(clases) if clases else "desconocido"
                puentes.append({
                    "origen": o,
                    "destino": d,
                    "tipo": tipo,
                    "clases": clases,
                    "dcmax": dc,
                    "dm": dm,
                })
        finally:
            ady[o].add(d)
    if not puentes:
        return base_vacio
    resto = aristas - {(p["origen"], p["destino"]) for p in puentes}
    m3 = _metricas_scc(resto, nodos)
    inc = {}
    for p in puentes:
        for v in (p["origen"], p["destino"]):
            inc[v] = inc.get(v, 0) + 1
    top = sorted(inc.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    dcmax_hist: dict[int, int] = {}
    dm_hist: dict[int, int] = {}
    for p in puentes:
        dcmax_hist[p["dcmax"]] = dcmax_hist.get(p["dcmax"], 0) + 1
        dm_hist[p["dm"]] = dm_hist.get(p["dm"], 0) + 1
    por_tipo: dict[str, int] = {}
    for p in puentes:
        por_tipo[p["tipo"]] = por_tipo.get(p["tipo"], 0) + 1
    return {
        "fase": "all",
        "universo": n,
        "scc_mayor": base["scc_mayor"],
        "m": base["m"],
        "n": len(puentes),
        "peelers": sum(1 for p in puentes if p["dcmax"] == 1),
        "fracturas": sum(1 for p in puentes if p["dcmax"] > 1),
        "sin_cambio_cmax": sum(1 for p in puentes if p["dcmax"] == 0),
        "max_dcmax": max(p["dcmax"] for p in puentes),
        "por_tipo": dict(sorted(por_tipo.items())),
        "por_clase": {c: sum(1 for p in puentes if c in p["clases"]) for c in CLASES},
        "dcmax_hist": dict(sorted(dcmax_hist.items())),
        "dm_hist": dict(sorted(dm_hist.items())),
        "aristas": puentes,
        "conjunto": {
            "scc_mayor": m3["scc_mayor"],
            "m": m3["m"],
            "dcmax": base["scc_mayor"] - m3["scc_mayor"],
            "dm": m3["m"] - base["m"],
        },
        "hub": {"vertice": top[0][0], "puentes": top[0][1]},
        "top_incidencia": [{"vertice": v, "puentes": k} for v, k in top],
    }


def _aristas_no_indexadas(raiz: pathlib.Path, modulos) -> int:
    """Aristas de import que viven en el `__init__.py` de la RUTA y el indice no nombra.

    `_indice` no puede darle nombre a ese fichero —si la RUTA es el paquete, la raiz de
    resolucion es ella misma, y el `__init__` de la raiz no es un modulo dentro de ella
    (`if not partes: continue`)—, asi que sus importaciones no se cuentan ni como aristas
    ni como `sin_resolver`, y la cobertura salia 1.0 sobre un universo incompleto.
    Medido el 29-Nov-2026 con un paquete de 4 ficheros: la misma RUTA daba 3 aristas de 7
    con `cobertura = 1.0`. Ese es el falso verde de la direccion peligrosa: el recibo
    acredita integridad sobre el denominador encogido. Se declaran como deuda.
    """
    init = raiz / "__init__.py"
    if not init.is_file() or raiz.name in modulos:
        return 0
    try:
        arbol = ast.parse(init.read_bytes(), filename=str(init))
    except SyntaxError:
        return 1
    return sum(1 for n in ast.walk(arbol) if isinstance(n, (ast.Import, ast.ImportFrom)))


def _modulos_omitidos(raiz: pathlib.Path, modulos) -> int:
    """Ficheros `.py` del arbol que el indice no nombra: deuda PAGADA, no declarada.

    `_aristas_no_indexadas` cuenta lo que se pierde al no ver el `__init__` de la raiz;
    esto cuenta los NODOS que faltan del grafo. Son dos deudas de signo distinto y se
    publican por separado a proposito: un paquete con 40 imports en su `__init__` y otro
    con uno pesan igual por arista declarada y muy distinto por grafo omitido. Se cuenta
    sobre los ficheros que el indice DEBERIA haber nombrado, con su misma poda, para que
    la resta compare dos universos con la misma raiz declarada.
    """
    indexados = set(modulos.values())
    return sum(1 for p in raiz.rglob("*.py") if not _podado(p, raiz) and p not in indexados)


def _medir(raiz: pathlib.Path) -> dict:
    modulos, colisiones = _indice(raiz)
    no_indexadas = _aristas_no_indexadas(raiz, modulos)
    omitidos = _modulos_omitidos(raiz, modulos)
    topes = {n.split(".")[0] for n in modulos}
    bases = [raiz / "src"] if (raiz / "src").is_dir() else []
    bases.append(raiz)
    cuenta = {c: 0 for c in CLASES}
    aristas = {c: set() for c in CLASES}
    destinos: dict[str, dict[str, int]] = {c: {} for c in CLASES}
    sin_resolver: list[str] = []
    externos = 0
    indecisas = 0
    p563 = 0
    fallos: list[str] = []
    # Particion de dominio por ORIGEN (H-P6-8): ocurrencias, no aristas deduplicadas,
    # para que `t_prod` sea comparable a `t` — mismo denominador que la columna `type`.
    origen = {"prod": 0, "test": 0}
    tipo = {"prod": 0, "test": 0}
    # Proxies del peso (H-P6-9): cuotas de NODOS. Se cuentan sobre el universo INDEXADO
    # —tambien el fichero ilegible—, asi que suman exactamente `ficheros`: la resta
    # contra una cuota de aristas compara dos universos con la misma raiz declarada.
    fich = {"prod": 0, "test": 0}
    lineas = {"prod": 0, "test": 0}
    # Espina del nucleo (H-P6-11): ocurrencias de una arista cuyo ORIGEN y cuyo DESTINO
    # estan los dos en el arbol productivo. Las pruebas importan tipos del nucleo con
    # profusion y por eso no entran: contarlas mide el arnes, no el acoplamiento que un
    # cliente tendria que blindar.
    espina: dict[str, dict[str, int]] = {c: {} for c in CLASES}
    dominio = {n: ("test" if _es_test(modulos[n], raiz) else "prod") for n in modulos}
    for nombre in sorted(modulos):
        ruta = modulos[nombre]
        clase_dominio = dominio[nombre]
        datos = ruta.read_bytes()
        fich[clase_dominio] += 1
        lineas[clase_dominio] += datos.count(b"\n")
        try:
            arbol = ast.parse(datos, filename=str(ruta))
        except SyntaxError as exc:
            fallos.append(f"{nombre}: {exc.msg}")
            continue
        lector = Lector(nombre, ruta.name == "__init__.py", modulos, topes, bases)
        lector.visit(arbol)
        origen[clase_dominio] += sum(lector.cuenta.values())
        tipo[clase_dominio] += lector.cuenta["type"]
        for c in CLASES:
            cuenta[c] += lector.cuenta[c]
            for d, n in lector.destinos[c].items():
                destinos[c][d] = destinos[c].get(d, 0) + n
            for d, n in lector.destinos[c].items():
                if clase_dominio == "prod" and dominio.get(d) == "prod":
                    espina[c][d] = espina[c].get(d, 0) + n
            for d in lector.aristas[c]:
                aristas[c].add((nombre, d))
        sin_resolver.extend(lector.sin_resolver)
        externos += lector.externos
        indecisas += lector.indecisas
        p563 += 1 if lector.p563 else 0

    total = sum(cuenta.values())
    nodos = set(modulos)
    aristas_fase = {
        "all": aristas["import"] | aristas["deferred"] | aristas["type"],
        "runtime": aristas["import"] | aristas["deferred"],
        "import": set(aristas["import"]),
    }
    scc_all = _metricas_scc(aristas_fase["all"], nodos)
    scc_runtime = _metricas_scc(aristas_fase["runtime"], nodos)
    scc_import = _metricas_scc(aristas_fase["import"], nodos)
    puentes = _puentes_fuertes(aristas_fase["all"], nodos, aristas, scc_all)
    # H-P6-6: el codominio de E_type. `V_runtime` es el destino de una arista que SI
    # se ejecuta al importar o al llamar — la diferida cuenta: se ejecuta, solo que
    # despues. Un destino fuera de el no existe para ejecutar nada.
    runtime = set(destinos["import"]) | set(destinos["deferred"])
    reservados = {d: n for d, n in destinos["type"].items() if d not in runtime}
    # H-P6-7: la FORMA del codominio, no su cardinalidad. Si la masa de tipo se
    # concentra en pocos destinos, `t` es su sombra proyectada sobre el arbol y no una
    # propiedad del arbol; si esta repartida, `t` si habla del sujeto.
    ranking = sorted(destinos["type"].items(), key=lambda kv: (-kv[1], kv[0]))
    return {
        "ficheros": len(modulos),
        "aristas": total,
        "import": cuenta["import"],
        "deferred": cuenta["deferred"],
        "type": cuenta["type"],
        "d": round(cuenta["deferred"] / total, 4) if total else None,
        "t": round(cuenta["type"] / total, 4) if total else None,
        "sobreconteo": round((cuenta["deferred"] + cuenta["type"]) / total, 4) if total else None,
        "origen_prod": origen["prod"],
        "origen_test": origen["test"],
        "tipo_prod": tipo["prod"],
        "tipo_test": tipo["test"],
        "t_prod": round(tipo["prod"] / origen["prod"], 4) if origen["prod"] else None,
        "t_test": round(tipo["test"] / origen["test"], 4) if origen["test"] else None,
        "fich_prod": fich["prod"],
        "fich_test": fich["test"],
        "lineas_prod": lineas["prod"],
        "lineas_test": lineas["test"],
        "r_fich": round(fich["test"] / len(modulos), 4) if modulos else None,
        "r_lineas": (
            round(lineas["test"] / (lineas["prod"] + lineas["test"]), 4)
            if lineas["prod"] + lineas["test"] else None
        ),
        "t_destinos": len(destinos["type"]),
        "t_only": len(reservados),
        "rho_reserva": (
            round(sum(reservados.values()) / cuenta["type"], 4) if cuenta["type"] else None
        ),
        "t_top1": round(ranking[0][1] / cuenta["type"], 4) if cuenta["type"] else None,
        "t_top3": (
            round(sum(n for _, n in ranking[:3]) / cuenta["type"], 4) if cuenta["type"] else None
        ),
        "t_ranking": ranking[:3],
        "espina": {c: espina[c] for c in CLASES},
        "ciclos_todas": scc_all["scc_n"],
        "modulos_todas": scc_all["scc_modulos"],
        "scc_mayor": scc_all["scc_mayor"],
        "ciclos_import": scc_import["scc_n"],
        "modulos_import": scc_import["scc_modulos"],
        "scc_universo": len(nodos),
        "scc_mayor_all": scc_all["scc_mayor"],
        "scc_mayor_runtime": scc_runtime["scc_mayor"],
        "scc_mayor_import": scc_import["scc_mayor"],
        "m_all": scc_all["m"],
        "m_runtime": scc_runtime["m"],
        "m_import": scc_import["m"],
        "beta1_scc_all": scc_all["beta1_scc"],
        "beta1_scc_runtime": scc_runtime["beta1_scc"],
        "beta1_scc_import": scc_import["beta1_scc"],
        "beta1_cond_all": scc_all["beta1_cond"],
        "beta1_cond_runtime": scc_runtime["beta1_cond"],
        "beta1_cond_import": scc_import["beta1_cond"],
        "cond_e_all": scc_all["cond_e"],
        "cond_v_all": scc_all["cond_v"],
        "cond_c_all": scc_all["cond_c"],
        "cond_e_runtime": scc_runtime["cond_e"],
        "cond_v_runtime": scc_runtime["cond_v"],
        "cond_c_runtime": scc_runtime["cond_c"],
        "cond_e_import": scc_import["cond_e"],
        "cond_v_import": scc_import["cond_v"],
        "cond_c_import": scc_import["cond_c"],
        "puentes_fuertes": puentes,
        "sin_resolver": len(sin_resolver),
        "externos_prefix": externos,
        "no_indexadas": no_indexadas,
        "modulos_omitidos": omitidos,
        "cobertura": (round(total / (total + len(sin_resolver) + no_indexadas), 4)
                      if total + len(sin_resolver) + no_indexadas else None),
        "colisiones": colisiones,
        "guardas_indecisas": indecisas,
        "p563": p563,
        "fallos_parse": fallos,
    }


def fila(etiqueta: str, m: dict, sha: str, nota: str = "") -> dict:
    return {"sujeto": etiqueta, "commit": sha, "nota": nota, **m}


def _pct(x, coma: bool = False):
    """Porcentaje para tabla. `coma` para el medio en espanol: una cifra no cambia de valor
    al cambiar de documento, pero si de forma, y dos formateadores serian dos verdades."""
    if x is None:
        return "—"
    return f"{x * 100:.1f} %".replace(".", ",") if coma else f"{x * 100:.1f} %"


def tabla(filas) -> str:
    # `cobertura` NO se imprime: sale de `sin_resolver` y `aristas`, que ya estan en la
    # fila, y una cifra derivada que se copia deriva (midio 0,798 despues de medir 1,000).
    # Vive en el JSON y en la compuerta de `_h_p6_5`/`_h_p6_6`, donde decide algo.
    cab = "| sujeto | commit | aristas | import | deferred | type | d | t | ciclos | modulos | scc all/runtime/import | sin_resolver |"
    sep = "|---" * 12 + "|"
    lineas = [cab, sep]
    for f in filas:
        scc = "/".join(
            _num(f.get(k, f.get("scc_mayor") if k == "scc_mayor_all" else None))
            for k in ("scc_mayor_all", "scc_mayor_runtime", "scc_mayor_import")
        )
        lineas.append(
            f"| `{f['sujeto']}` | {f['commit']} | {f['aristas']} | {f['import']}"
            f" | {f['deferred']} | {f['type']} | {_pct(f['d'])} | {_pct(f['t'])}"
            f" | {f['ciclos_todas']}->{f['ciclos_import']}"
            f" | {f['modulos_todas']}->{f['modulos_import']}"
            f" | {scc} | {f['sin_resolver']} |"
        )
    return "\n".join(lineas)


def _h_p6_5(filas) -> str:
    """Veredicto de la prediccion pre-registrada, en prosa y con nombre.

    Un sujeto cuya cobertura de resolucion no llega a 0,9 no entra en el test: sus
    denominadores son cotas inferiores y decidir con ellos seria decidir con una
    parte. Se publica como NO_MEDIDO con su cobertura, nunca como cero.
    """
    rompen = []
    no_medidos = []
    for f in filas:
        if f["cobertura"] is None or f["cobertura"] < 0.9:
            no_medidos.append(f"{f['sujeto']} ({f['cobertura']})")
            continue
        if f.get("fallos_parse"):
            no_medidos.append(f"{f['sujeto']} ({len(f['fallos_parse'])} ilegibles)")
            continue
        fallas = []
        if not f["type"]:
            fallas.append("sin-guarda")
        if not f["deferred"]:
            fallas.append("sin-diferido")
        if f["t"] is None or not (0.02 <= f["t"] <= 0.35):
            fallas.append("t-fuera")
        if f["d"] is None or not (0.01 <= f["d"] <= 0.30):
            fallas.append("d-fuera")
        if fallas:
            rompen.append((f["sujeto"], f["t"], f["d"], "+".join(fallas)))
    cola = ""
    if no_medidos:
        cola = " Fuera del test (cobertura < 0,9 o universo incompleto): " + ", ".join(no_medidos) + "."
    if not rompen:
        return (
            "H-P6-5 CONFIRMADA en los sujetos medibles: las tres clases son no vacias,"
            " t in [0,02, 0,35] y d in [0,01, 0,30]." + cola
        )
    detalle = "; ".join(
        f"`{s}` rompe {(f'{t:.4f}' if t is not None else 'NO_MEDIDO')}/"
        f"{(f'{d:.4f}' if d is not None else 'NO_MEDIDO')} ({c})"
        for s, t, d, c in rompen
    )
    return (
        f"H-P6-5 REFUTADA: {detalle}. La refutacion nombra el sujeto y la clausula;"
        " una banda que se mueve es dato, no ruido." + cola
    )


def tabla_top(filas) -> str:
    """La forma del codominio: los tres destinos que mas superficie de tipo reciben."""
    cab = "| sujeto | destino | ocurrencias | del total de tipo | top-3 |"
    sep = "|---" * 5 + "|"
    lineas = [cab, sep]
    for f in filas:
        if not f["type"]:
            lineas.append(f"| `{f['sujeto']}` | — | 0 | — | — |")
            continue
        for i, (destino, n) in enumerate(f["t_ranking"]):
            cola = "" if i else f" {f['t_top3'] * 100:.1f} %"
            lineas.append(
                f"| `{f['sujeto']}` | `{destino}` | {n} | {n / f['type'] * 100:.1f} % |{cola} |"
            )
    return "\n".join(lineas)


def _h_p6_7(filas) -> str:
    """Veredicto de H-P6-7: `t` es una propiedad del arbol, o la sombra de unos pocos.

    Pre-registro, declarado ANTES de correr la cohorte: en `poetry` la masa de tipo se
    concentra — los tres primeros destinos reciben >= 0,50 de E_type. Falsador: < 0,25,
    que es masa repartida y devuelve `t` al arbol como propiedad. La banda [0,25; 0,50)
    es predicha-fallida y no se redondea: se publica con su nombre.
    """
    poe = next((f for f in filas if f["sujeto"] == "poetry"), None)
    if poe is None or not poe.get("t_top3"):
        return "H-P6-7 NO_MEDIDO: el sujeto `poetry` no esta en la cohorte o no tiene aristas de tipo."
    top3 = poe["t_top3"]
    cifra = (
        f"top3(poetry)={top3:.4f} sobre {poe['type']} aristas de tipo en"
        f" {poe['t_destinos']} destinos ({poe['t_ranking'][0][0]} sola lleva {poe['t_top1'] * 100:.1f} %)"
    )
    if top3 < 0.25:
        return (
            f"H-P6-7 REFUTADA (falsador disparado): {cifra}. La masa esta repartida: `t`"
            " si es una propiedad del arbol y no la sombra de un nucleo."
        )
    if top3 < 0.50:
        return (
            f"H-P6-7 REFUTADA POR COTA: {cifra}, fuera de la banda [0,50; 1]. La"
            " direccion es la predicha y la magnitud no: queda como tendencia."
        )
    return (
        f"H-P6-7 CONFIRMADA: {cifra}. `t` es la sombra de pocos destinos proyectada"
        " sobre el arbol, y se publica con ellos: la cuota sin el ranking no dice"
        " donde tocar el codigo."
    )


def tabla_destino(filas) -> str:
    """El codominio de E_type: a donde apunta lo que solo existe para el checador."""
    cab = "| sujeto | type | destinos | t_only | rho_reserva |"
    sep = "|---" * 5 + "|"
    lineas = [cab, sep]
    for f in filas:
        rho = "—" if f.get("rho_reserva") is None else f"{f['rho_reserva'] * 100:.1f} %"
        lineas.append(
            f"| `{f['sujeto']}` | {f['type']} | {f['t_destinos']} | {f['t_only']} | {rho} |"
        )
    return "\n".join(lineas)


def _h_p6_6(filas) -> str:
    """Veredicto de H-P6-6: `t` mide superficie de tipos RESERVADA, o solo estilo.

    Pre-registro: rho_reserva(poetry) >= 0,80 con cota_error +/-0,15 — la banda de
    aceptacion es [0,65; 0,95] — y el falsador dispara por debajo de 0,50. La banda
    muerta [0,50, 0,65) NO se redondea hacia arriba: es prediccion fallada sin
    falsador, y se publica con ese nombre.
    """
    poe = next((f for f in filas if f["sujeto"] == "poetry"), None)
    if poe is None or poe.get("rho_reserva") is None:
        return "H-P6-6 NO_MEDIDO: el sujeto `poetry` no esta en la cohorte o no tiene aristas de tipo."
    rho = poe["rho_reserva"]
    cifra = f"rho_reserva(poetry)={rho:.4f} sobre {poe['type']} aristas de tipo resueltas"
    if poe["cobertura"] is None or poe["cobertura"] < 0.9 or poe.get("fallos_parse"):
        return (
            f"H-P6-6 NO_MEDIDO EN COBERTURA ({poe['cobertura']}): {cifra}, medido sobre el"
            " subgrafo resuelto. No se emite veredicto sobre un universo incompleto:"
            " subir la cobertura es el acto, no bajar el umbral."
        )
    if rho < 0.50:
        return (
            f"H-P6-6 REFUTADA (falsador disparado): {cifra}. La reserva de tipos no"
            " explica `t`; el mecanismo hay que buscarlo en el estilo de reexportacion"
            " (`__all__`, modulos fachada) o en el tamano del nucleo tipado."
        )
    if rho < 0.65:
        return (
            f"H-P6-6 REFUTADA POR COTA: {cifra}, fuera de [0,65; 0,95]. La direccion es"
            " la predicha pero la magnitud no: se conserva como tendencia, no como ley."
        )
    if rho <= 0.95:
        return (
            f"H-P6-6 CONFIRMADA dentro de la cota: {cifra}. `t` mide superficie de tipos"
            " reservada: los destinos de E_type no reciben ninguna arista que se ejecute."
        )
    return (
        f"H-P6-6 CONFIRMADA mas alla de la cota: {cifra}. La prediccion se quedo corta;"
        " el codominio entero de E_type es reservado."
    )


def tabla_origen(filas) -> str:
    """El dominio partido: cuanto de `t` lo pone el arbol de pruebas."""
    cab = "| sujeto | origen_test | t | t_prod | t_test |"
    sep = "|---" * 5 + "|"
    lineas = [cab, sep]
    for f in filas:
        sigma = f["origen_test"] / f["aristas"] if f["aristas"] else None
        lineas.append(
            f"| `{f['sujeto']}` | {_pct(sigma)} | {_pct(f['t'])} | {_pct(f['t_prod'])}"
            f" | {_pct(f['t_test'])} |"
        )
    return "\n".join(lineas)


def _h_p6_8(filas) -> str:
    """Veredicto de H-P6-8: `t` habla del nucleo que se envia, o del arbol de pruebas.

    Pre-registro, escrito ANTES de correr la cohorte sobre los clones ya cacheados:

    C1 (mezcla):  t_test(poetry) > t_prod(poetry) + 0,05 — la densidad de tipo vive en
                  el arbol de pruebas. Falsador: t_test <= t_prod. Banda muerta (0; 0,05].
    C2 (residuo): t_prod(poetry) < 0,20 — descontado V_test, el nucleo no llega a una
                  quinta parte. Falsador: > 0,25. Banda muerta [0,20; 0,25].

    Las dos clausulas se publican por separado y con su banda: una prediccion que se
    queda corta es tendencia, no ley, y no se redondea hacia arriba. Se exige cobertura:
    con un universo incompleto el veredicto es NO_MEDIDO, no un cero.
    """
    poe = next((f for f in filas if f["sujeto"] == "poetry"), None)
    if poe is None or poe.get("t_prod") is None or poe.get("t_test") is None:
        return ("H-P6-8 NO_MEDIDO: el sujeto `poetry` no esta en la cohorte o le falta"
                " alguno de los dos origenes.")
    if poe["cobertura"] is None or poe["cobertura"] < 0.9 or poe.get("fallos_parse"):
        return (
            f"H-P6-8 NO_MEDIDO EN COBERTURA ({poe['cobertura']}): t_prod(poetry)="
            f"{poe['t_prod']:.4f} medido sobre el subgrafo resuelto. No se emite veredicto"
            " sobre un universo incompleto."
        )
    prod, prue = poe["t_prod"], poe["t_test"]
    delta = prue - prod
    if delta <= 0:
        c1 = f"C1 REFUTADA (falsador): t_test={prue:.4f} <= t_prod={prod:.4f}"
    elif delta <= 0.05:
        c1 = f"C1 REFUTADA POR COTA: t_test-t_prod={delta:.4f}, en (0; 0,05]"
    else:
        c1 = f"C1 CONFIRMADA: t_test={prue:.4f} = t_prod={prod:.4f} + {delta:.4f}"
    if prod > 0.25:
        c2 = f"C2 REFUTADA (falsador): t_prod={prod:.4f} > 0,25"
    elif prod >= 0.20:
        c2 = f"C2 REFUTADA POR COTA: t_prod={prod:.4f}, en [0,20; 0,25]"
    else:
        c2 = f"C2 CONFIRMADA: t_prod={prod:.4f} < 0,20"
    n_ok = sum(x.startswith(("C1 CONFIRMADA", "C2 CONFIRMADA")) for x in (c1, c2))
    n_aristas = poe.get("aristas") or 0
    sigma = poe.get("origen_test", 0) / n_aristas if n_aristas else 0.0
    if n_ok == 2:
        cabeza = "H-P6-8 CONFIRMADA"
        cola = (
            " `t` es una mezcla y su peso es el tamano del arbol de pruebas: la cuota sin"
            " `t_prod` le atribuye al nucleo lo que puso el arnes."
        )
    elif n_ok == 0:
        cabeza = "H-P6-8 REFUTADA"
        cola = (
            " El arbol de pruebas no infla la cuota: `t` ya hablaba del nucleo, y la"
            " particion de dominio no aporta un segundo eje."
        )
    else:
        cabeza = "H-P6-8 PARCIAL"
        cola = (
            " Las clausulas no caen juntas: se publica cada una con su banda y `t` se lee"
            " como par (cuota, origen), no como escalar."
        )
    return (
        f"{cabeza} sobre {n_aristas} aristas de `poetry`, sigma={sigma:.4f} de origen"
        f" prueba y {poe['type']} aristas de tipo. {c1}. {c2}.{cola}"
    )


def _pp(x):
    """Diferencia entre dos cuotas: puntos porcentuales. No es un porcentaje."""
    return "—" if x is None else f"{x * 100:.1f} pp"


def _desvios(filas):
    """(sujeto, sigma, |sigma - r_lineas|, |sigma - r_fich|) por fila medible."""
    salida = []
    for f in filas:
        aristas = f.get("aristas") or 0
        sigma = f["origen_test"] / aristas if aristas else None
        rl, rf = f.get("r_lineas"), f.get("r_fich")
        if sigma is None or rl is None or rf is None:
            continue
        salida.append((f["sujeto"], sigma, abs(sigma - rl), abs(sigma - rf)))
    return salida


def tabla_proxy(filas) -> str:
    """El peso `sigma`, predicho por un recuento de ficheros o de lineas (H-P6-9).

    `d_lineas` y `d_fich` son |sigma - r| en puntos porcentuales: se restan dos cuotas
    sobre universos distintos (aristas y nodos), y la diferencia no es un porcentaje.
    """
    cab = "| sujeto | sigma | r_lineas | r_fich | d_lineas | d_fich |"
    sep = "|---" * 6 + "|"
    salida = [cab, sep]
    for f in filas:
        aristas = f.get("aristas") or 0
        sigma = f["origen_test"] / aristas if aristas else None
        rl, rf = f.get("r_lineas"), f.get("r_fich")
        d_l = abs(sigma - rl) if sigma is not None and rl is not None else None
        d_f = abs(sigma - rf) if sigma is not None and rf is not None else None
        salida.append(
            f"| `{f['sujeto']}` | {_pct(sigma)} | {_pct(rl)} | {_pct(rf)}"
            f" | {_pp(d_l)} | {_pp(d_f)} |"
        )
    return "\n".join(salida)


def _h_p6_9(filas) -> str:
    """Veredicto de H-P6-9: un recuento del arbol predice `sigma` sin parser.

    Pre-registro, escrito ANTES de correr la cohorte sobre los clones ya cacheados:

    C1 (proxy):  |sigma - r_lineas| <= 0,10 en todos los sujetos medibles. Falsador:
                 > 0,20. Banda muerta (0,10; 0,20].
    C2 (orden):  max|sigma - r_lineas| <= max|sigma - r_fich| - 0,02 — contar lineas
                 predice mejor que contar ficheros. Falsador: max_lin >= max_fich.
                 Banda muerta [max_fich - 0,02; max_fich).

    Un sujeto con ficheros ilegibles o con cobertura < 0,9 no entra: su cuota de nodos y
    su cuota de aristas se medirian sobre universos distintos y la resta no compararia
    nada. El maximo exige al menos dos sujetos: sobre uno solo no es una ley, es una fila.
    """
    flojas = [
        f["sujeto"]
        for f in filas
        if f.get("fallos_parse") or (f.get("cobertura") or 0) < 0.9
    ]
    if flojas:
        return (
            f"H-P6-9 NO_MEDIDO EN COBERTURA ({', '.join(flojas)}): la cuota de nodos y la de"
            " aristas no se medirian sobre el mismo universo. No se emite veredicto."
        )
    desvios = _desvios(filas)
    if len(desvios) < 2:
        return (
            "H-P6-9 NO_MEDIDO: hacen falta al menos dos sujetos con sigma, r_lineas y r_fich"
            " para que un maximo signifique algo."
        )
    s_lin = sorted(desvios, key=lambda d: (-d[2], d[0]))[0]
    s_fich = sorted(desvios, key=lambda d: (-d[3], d[0]))[0]
    dl, df = s_lin[2], s_fich[3]
    if dl > 0.20:
        c1 = f"C1 REFUTADA (falsador): max|sigma-r_lineas|={dl:.4f} en `{s_lin[0]}` > 0,20"
    elif dl > 0.10:
        c1 = (
            f"C1 REFUTADA POR COTA: max|sigma-r_lineas|={dl:.4f} en `{s_lin[0]}`, en"
            " (0,10; 0,20]"
        )
    else:
        c1 = (
            f"C1 CONFIRMADA: max|sigma-r_lineas|={dl:.4f} en `{s_lin[0]}` <= 0,10 — contar"
            " lineas sin parser acota el peso de la mezcla."
        )
    if dl >= df:
        c2 = f"C2 REFUTADA (falsador): lineas={dl:.4f} no mejora a ficheros={df:.4f}"
    elif dl > df - 0.02:
        c2 = (
            f"C2 REFUTADA POR COTA: lineas={dl:.4f} contra ficheros={df:.4f}, mejora de"
            f" {df - dl:.4f} < 0,02"
        )
    else:
        c2 = (
            f"C2 CONFIRMADA: lineas={dl:.4f} contra ficheros={df:.4f} en `{s_fich[0]}`,"
            f" una mejora de {df - dl:.4f}."
        )
    n_ok = sum(x.startswith(("C1 CONFIRMADA", "C2 CONFIRMADA")) for x in (c1, c2))
    if n_ok == 2:
        cabeza = "H-P6-9 CONFIRMADA"
        cola = (
            " `sigma` es una propiedad que un recuento de texto acota: el auditor ligero"
            " puede publicar el peso de la mezcla sin abrir un AST."
        )
    elif n_ok == 0:
        cabeza = "H-P6-9 REFUTADA"
        cola = (
            " `sigma` vive en el grafo de dependencias y no en el sistema de ficheros: el"
            " proxy barato no sustituye a la particion."
        )
    else:
        cabeza = "H-P6-9 PARCIAL"
        cola = (
            " Las clausulas no caen juntas: se publica cada una con su banda y `sigma` se"
            " lee como medida del grafo, no del arbol."
        )
    return f"{cabeza} sobre {len(desvios)} sujetos. {c1}. {c2}.{cola}"


def cota_rescate(filas, tolerancia: float = 0.05):
    """La cota sobre `t_prod` que deja (t, sigma) sin medir el dominio. Algebra, no medicion.

    De `t = (1-sigma)t_prod + sigma t_test` con `t_test` en [0, 1]:
        t_prod = (t - sigma*t_test)/(1 - sigma)  recorre
        [ max(0, (t - sigma)/(1 - sigma)), min(1, t/(1 - sigma)) ]
    El ancho de ese intervalo es lo unico que la pareja aporta sobre el nucleo. Se devuelve
    por sujeto junto al `t_prod` medido —que debe caer dentro— y un resumen: el ancho no se
    lee como precision de `t_prod`, se lee como lo que (t, sigma) alcanza a decir de el.
    """
    cotas = []
    for f in filas:
        aristas = f.get("aristas") or 0
        if not aristas or f.get("type") is None:
            continue
        sigma = f["origen_test"] / aristas
        t = f["type"] / aristas
        if sigma >= 1.0:
            continue  # sin nucleo no hay cota: la identidad se degenera en t = t_test
        lo = max(0.0, (t - sigma) / (1.0 - sigma))
        hi = min(1.0, t / (1.0 - sigma))
        prod, prog = f.get("tipo_prod"), f.get("origen_prod") or 0
        medido = prod / prog if prod is not None and prog else None
        cotas.append((f["sujeto"], lo, hi, hi - lo, medido))
    if not cotas:
        return [], "cota NO_MEDIDA: ninguna fila tiene aristas ni sigma < 1."
    ancha = sorted(cotas, key=lambda c: (-c[3], c[0]))[0]
    angosta = sorted(cotas, key=lambda c: (c[3], c[0]))[0]
    dentro = sum(c[3] <= tolerancia for c in cotas)
    resumen = (
        f"la pareja (t, sigma) acota `t_prod` en {len(cotas)} sujetos con un ancho de"
        f" {angosta[3]:.4f} (`{angosta[0]}`) a {ancha[3]:.4f} (`{ancha[0]}`); con tolerancia"
        f" {tolerancia:.2f} determina el nucleo en {dentro} de {len(cotas)}"
    )
    return cotas, resumen


def _sigma(f):
    """Cuota de ARISTAS nacidas en pruebas; `None` si el sujeto no tiene aristas."""
    aristas = f.get("aristas") or 0
    return f["origen_test"] / aristas if aristas else None


def _t_prod(f):
    """`t` restringido al nucleo: tipo_prod/origen_prod."""
    prod, origen = f.get("tipo_prod"), f.get("origen_prod") or 0
    return prod / origen if prod is not None and origen else None


def _alpha(f):
    """Razon de densidades internas: importaciones por fichero de prueba sobre nucleo.

    Es el unico operador que separa la cuota de aristas `sigma` de la cuota de nodos
    `r_fich`, y el que decide el signo de la resta publicada en H-P6-9: contar ficheros
    predice el peso de la mezcla exactamente cuando `alpha = 1`, y se equivoca hacia
    arriba (sigma > r) cuando `alpha > 1`.
    """
    e_test, n_test = f.get("origen_test") or 0, f.get("fich_test") or 0
    e_prod, n_prod = f.get("origen_prod") or 0, f.get("fich_prod") or 0
    if not n_test or not n_prod or not e_prod:
        return None
    return (e_test / n_test) / (e_prod / n_prod)


def _ancho(f):
    """Ancho del intervalo que (t, sigma) deja sobre `t_prod`; `None` si sigma >= 1."""
    aristas = f.get("aristas") or 0
    sigma = _sigma(f)
    if not aristas or sigma is None or f.get("type") is None or sigma >= 1.0:
        return None
    t = f["type"] / aristas
    lo = max(0.0, (t - sigma) / (1.0 - sigma))
    hi = min(1.0, t / (1.0 - sigma))
    return hi - lo


def _d4(x):
    return "—" if x is None else f"{x:.4f}"


def tabla_oos(f) -> str:
    """La fila del septimo sujeto con las tres cuotas que la vuelven interpretable.

    `alpha` va junto a `sigma` y `r_fich` porque es el operador que convierte una cuota
    de nodos en cuota de aristas: sin el, la resta entre las dos no significa nada.
    """
    cab = "| sujeto | commit | aristas | tipo | sigma | r_fich | alpha | t | t_prod | ancho |"
    sep = "|---" * 10 + "|"
    aristas = f.get("aristas") or 0
    t = f["type"] / aristas if aristas and f.get("type") is not None else None
    cuerpo = (
        f"| `{f['sujeto']}` | `{f.get('commit') or '—'}` | {aristas} | {f.get('type') or 0}"
        f" | {_pct(_sigma(f))} | {_pct(f.get('r_fich'))} | {_d4(_alpha(f))}"
        f" | {_pct(t)} | {_pct(_t_prod(f))} | {_d4(_ancho(f))} |"
    )
    return "\n".join([cab, sep, cuerpo])


def _h_p6_10(cohorte, oos) -> str:
    """Veredicto de H-P6-10: las leyes de H-P6-8 y H-P6-9 sobre un septimo sujeto NO visto.

    Pre-registro, sellado ANTES de clonar el septimo arbol (su pin vive en `OOS`):

    C1 (signo):  sigma < r_fich — los tests importan el arbol con menos densidad que el
                 nucleo, es decir `alpha < 1`. Sostuvo en 4 de 6 sujetos de la cohorte.
                 Falsador: sigma - r_fich > 1,0 pp. Banda muerta (0; 1,0] pp: ahi no se
                 lee un signo, se lee un empate de densidades.
    C2 (ancho):  ancho de la cota sobre `t_prod` > 0,05, o sea que la pareja (t, sigma) NO
                 determina el nucleo y hay que medir el dominio. Sostuvo en 5 de 6.
                 Falsador: ancho < 0,04. Banda muerta [0,04; 0,05].
    C3 (rango):  el septimo sujeto ocupa un puesto distinto al ordenar la cohorte de siete
                 por `t` y por `t_prod`: la no inyectividad de H-P6-8 no seria un accidente
                 de `poetry` y `pydantic`. Falsador: mismo puesto. Los empates se rompen
                 por nombre, asi que un empate no se lee como inversion.

    Un septimo sujeto con ficheros ilegibles o cobertura < 0,9 no entra: sus cuotas de
    aristas y de nodos se medirian sobre universos distintos y la resta no compararia nada.
    """
    nombre = oos.get("sujeto") or OOS["etiqueta"]
    if oos.get("fallos_parse") or (oos.get("cobertura") or 0) < 0.9:
        return (
            f"H-P6-10 NO_MEDIDO EN COBERTURA (`{nombre}`): la cuota de aristas y la de nodos"
            " no se medirian sobre el mismo universo. No se emite veredicto."
        )
    if len(cohorte) < 2:
        return (
            "H-P6-10 NO_MEDIDO: un puesto sobre menos de tres sujetos no es una inversion,"
            " y una clausula sobre uno solo es una fila, no una ley."
        )
    sigma, rf, alpha = _sigma(oos), oos.get("r_fich"), _alpha(oos)
    if sigma is None or rf is None:
        return f"H-P6-10 NO_MEDIDO: `{nombre}` no trae sigma o r_fich."
    d = sigma - rf
    signo = "alpha=" + _d4(alpha)
    if d > 0.01:
        clausulas = [f"C1 REFUTADA (falsador): sigma-r_fich={_pp(d)} > 1,0 pp ({signo})"]
    elif d > 0:
        clausulas = [f"C1 REFUTADA POR COTA: sigma-r_fich={_pp(d)} en (0; 1,0] pp ({signo})"]
    else:
        clausulas = [f"C1 CONFIRMADA: sigma-r_fich={_pp(d)} <= 0 ({signo})"]
    ancho = _ancho(oos)
    if ancho is None:
        clausulas.append("C2 NO_MEDIDA: sigma >= 1 deja al sujeto sin nucleo que acotar")
    elif ancho < 0.04:
        clausulas.append(f"C2 REFUTADA (falsador): ancho={ancho:.4f} < 0,04")
    elif ancho <= 0.05:
        clausulas.append(f"C2 REFUTADA POR COTA: ancho={ancho:.4f} en [0,04; 0,05]")
    else:
        clausulas.append(f"C2 CONFIRMADA: ancho={ancho:.4f} > 0,05")

    siete = list(cohorte) + [oos]

    def _puesto(clave):
        orden = sorted(
            siete,
            key=lambda f: (-(clave(f) if clave(f) is not None else -1.0), f["sujeto"]),
        )
        return {f["sujeto"]: i + 1 for i, f in enumerate(orden)}

    def _t(f):
        aristas = f.get("aristas") or 0
        return f["type"] / aristas if aristas and f.get("type") is not None else None

    por_t = _puesto(_t).get(nombre)
    por_prod = _puesto(_t_prod).get(nombre)
    if por_t != por_prod:
        clausulas.append(
            f"C3 CONFIRMADA: puesto {por_t} por `t` y {por_prod} por `t_prod`"
            f" en la cohorte de {len(siete)}"
        )
    else:
        clausulas.append(f"C3 REFUTADA (falsador): mismo puesto {por_t} en los dos ordenes")

    estados = [c.split()[1].rstrip(":") for c in clausulas]
    n_ok, n_med = estados.count("CONFIRMADA"), sum(e != "NO_MEDIDA" for e in estados)
    if n_med and n_ok == n_med:
        cabeza = "H-P6-10 CONFIRMADA"
        cola = (
            " Las leyes de la cohorte se sostienen en un arbol que no participo en formarlas:"
            " el portafolio puede citar (t, sigma) fuera de sus seis sujetos."
        )
    elif not n_ok:
        cabeza = "H-P6-10 REFUTADA"
        cola = (
            " Ninguna clausula se sostiene fuera de muestra: la cohorte de seis era el"
            " alcance del instrumento, no una ley sobre el lenguaje."
        )
    else:
        cabeza = "H-P6-10 PARCIAL"
        cola = (
            " Las clausulas no caen juntas fuera de muestra: se publica cada una con su"
            " banda y el alcance de la cohorte se declara con ella."
        )
    return (
        f"{cabeza} sobre 1 sujeto fuera de muestra (`{nombre}`)"
        f" contra una cohorte de {len(cohorte)}. " + ". ".join(clausulas) + f".{cola}"
    )


def _correr_oos(captura: pathlib.Path, cache) -> int:
    """Mide el septimo sujeto una vez y lo deja en `medicion_oos.json` junto a la cohorte.

    La captura se lee antes de clonar: si ya hay una fila del mismo pin, el turno siguiente
    emite el veredicto sin red y sin AST. Un pin que cambio invalida la fila anterior.
    """
    if not captura.is_file():
        print(f"cohorte NO_MEDIDA: no existe {captura}", file=sys.stderr)
        return 2
    cohorte = json.loads(captura.read_text(encoding="utf-8")).get("filas", [])
    destino = captura.parent / "medicion_oos.json"
    fila_oos = None
    if destino.is_file():
        for f in json.loads(destino.read_text(encoding="utf-8")).get("filas", []):
            if (f.get("sujeto") == OOS["etiqueta"]
                    and str(f.get("commit") or "").startswith(OOS["pin"][:7])):
                fila_oos = f
    if fila_oos is None:
        base = pathlib.Path(cache) if cache else pathlib.Path(tempfile.mkdtemp())
        base.mkdir(parents=True, exist_ok=True)
        temporal = None if cache else base
        try:
            raiz = base / OOS["etiqueta"]
            sha, nota = _clonar(OOS["repo"], raiz, OOS["pin"])
            if sha is None:
                print(f"{OOS['etiqueta']}: NO_MEDIDO ({nota})", file=sys.stderr)
                return 5
            fila_oos = fila(OOS["etiqueta"], _medir(raiz), sha, nota)
            gramatica = "%d.%d.%d" % sys.version_info[:3]
            destino.write_text(
                json.dumps(
                    {
                        "medido_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "comando": " ".join(
                            ["python" + gramatica.rsplit(".", 1)[0]] + sys.argv
                        ),
                        "gramatica": gramatica,
                        "filas": [fila_oos],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
        finally:
            if temporal is not None:
                shutil.rmtree(temporal, ignore_errors=True)
    print(tabla_oos(fila_oos))
    print()
    print(_h_p6_10(cohorte, fila_oos))
    return 0


def _masa_espina(f, clase=None) -> dict:
    """Peso por modulo DESTINO del acoplamiento dentro del nucleo; `clase=None` suma fases."""
    esp = f.get("espina") or {}
    acumulado: dict[str, int] = {}
    for c in (CLASES if clase is None else (clase,)):
        for d, n in (esp.get(c) or {}).items():
            acumulado[d] = acumulado.get(d, 0) + n
    return acumulado


def _conjunto_cubre(masa, fraccion: float = 0.5):
    """Prefijo minimo por peso que cubre `fraccion` de la masa, con el nombre del modulo.

    Cobertura en UNA dimension: para cubrir `fraccion` con `k` modulos hay que tomar los `k`
    mas pesados, asi que el prefijo es exacto y no una heuristica. Se compara contra la masa
    total y no contra un porcentaje redondeado: la mitad de un entero es exacta y una celda
    de la tabla no debe decidir un empate.

    Orden `(-peso, nombre)`: a igual peso manda el nombre, para que el CONJUNTO sea funcion
    del diccionario y no del orden en que el parser lo lleno. El empate en la frontera se
    rompe lexicograficamente —una convencion declarada, no una medicion—; `_cubre`, que solo
    publica el tamano, no depende de ella.
    """
    total = sum(masa.values())
    if not total:
        return None
    meta, acumulado, fuera = fraccion * total, 0, []
    for nombre, n in sorted(masa.items(), key=lambda kv: (-kv[1], kv[0])):
        fuera.append((nombre, n))
        acumulado += n
        if acumulado >= meta - 1e-12:
            return fuera
    return fuera


def _cubre(conteos, fraccion: float = 0.5):
    """Modulos minimos que cubren `fraccion` de la masa; `None` si no hay masa.

    Cardinal del conjunto de `_conjunto_cubre`, y no una segunda version de la regla: dos
    implementaciones de la mitad podrian divergir en el desempate y publicar dos tamanos
    para el mismo reparto. Acepta la lista de pesos que usan las tablas ya publicadas.
    """
    if not isinstance(conteos, dict):
        conteos = {str(i): n for i, n in enumerate(conteos)}
    conjunto = _conjunto_cubre(conteos, fraccion)
    return None if conjunto is None else len(conjunto)


def tabla_espina(filas) -> str:
    """El reparto del acoplamiento del nucleo por modulo destino (H-P6-11).

    `destinos` es el soporte: cuantos modulos del nucleo reciben al menos una arista de
    tipo. `mitad` es el numero minimo de modulos que cubren la mitad de esa masa, y
    `mitad/nucleo` lo pone en el unico denominador que un cliente puede comprar: su arbol.
    """
    cab = ("| sujeto | t_prod | nucleo | destinos | tipo | mitad | mitad/nucleo"
           " | todas | todas/nucleo |")
    sep = "|---" * 9 + "|"
    lineas = [cab, sep]
    for f in filas:
        v_prod = f.get("fich_prod") or 0
        tipo = _masa_espina(f, "type")
        todas = _masa_espina(f)
        k_tipo, k_todas = _cubre(list(tipo.values())), _cubre(list(todas.values()))
        razon = _pct(k_tipo / v_prod) if k_tipo and v_prod else "—"
        razon_t = _pct(k_todas / v_prod) if k_todas and v_prod else "—"
        lineas.append(
            f"| `{f['sujeto']}` | {_pct(f.get('t_prod'))} | {v_prod}"
            f" | {len(tipo)} | {sum(tipo.values())}"
            f" | {k_tipo if k_tipo else '—'} | {razon}"
            f" | {k_todas if k_todas else '—'} | {razon_t} |"
        )
    return "\n".join(lineas)


def _h_p6_11(filas) -> str:
    """Veredicto de H-P6-11: la forma del acoplamiento del nucleo, sellado antes de medirla.

    C1 (presupuesto): la mitad de la masa de tipo del nucleo se cubre con el 20 % de sus
        modulos o menos, en TODOS los sujetos medidos. Una cola pesada pone la mitad de la
        masa en pocos por ciento, asi que 0,20 es un techo generoso y no una apuesta.
        Falsador: algun sujeto por encima de 0,40 — ahi hay que tocar casi la mitad del
        nucleo para cubrir la mitad de su acoplamiento, y el diagnostico no es accionable.
        Banda muerta (0,20; 0,40].
    C2 (especificidad): cubrir la mitad del acoplamiento TOTAL no pide menos modulos que
        cubrir la mitad del de TIPO, en cada sujeto. El tipo converge en modulos-contrato
        (modelos, protocolos, `__init__`); el acoplamiento total se reparte porque cada
        modulo importa a sus hermanos. Falsador: `todas < tipo` en algun sujeto — el tipo
        seria mas difuso que el grafo que lo contiene, y no habria espina que blindar.

    Las dos clausulas son por sujeto y no sobre un maximo de la cohorte: H-P6-10 midio que
    un maximo esconde inversiones de 20 pp entre sujetos. Un sujeto sin masa de tipo en su
    nucleo no entra —no tiene espina que medir— y se nombra en el veredicto.
    """
    medidos, excluidos = [], []
    for f in filas:
        v_prod = f.get("fich_prod") or 0
        tipo = _masa_espina(f, "type")
        todas = _masa_espina(f)
        if f.get("fallos_parse") or (f.get("cobertura") or 0) < 0.9:
            excluidos.append(f["sujeto"] + " (cobertura)")
            continue
        if not v_prod or not tipo or not todas:
            excluidos.append(f["sujeto"] + " (sin espina)")
            continue
        medidos.append((f["sujeto"], _cubre(list(tipo.values())) / v_prod,
                        _cubre(list(tipo.values())), _cubre(list(todas.values()))))
    if len(medidos) < 3:
        return ("H-P6-11 NO_MEDIDO: la concentracion sobre menos de tres sujetos es una"
                " anecdota; hacen falta al menos tres nucleos con espina medible.")
    peor = max(medidos, key=lambda m: (m[1], m[0]))
    if peor[1] > 0.40:
        c1 = f"C1 REFUTADA (falsador): `{peor[0]}` pide {_pct(peor[1])} > 40 % del nucleo"
    elif peor[1] > 0.20:
        c1 = f"C1 REFUTADA POR COTA: `{peor[0]}` pide {_pct(peor[1])} en (20; 40] %"
    else:
        c1 = f"C1 CONFIRMADA: el peor, `{peor[0]}`, pide {_pct(peor[1])} <= 20 % del nucleo"
    difusos = [(m[0], m[2], m[3]) for m in medidos if m[3] < m[2]]
    if difusos:
        nombre, k_tipo, k_todas = difusos[0]
        c2 = (f"C2 REFUTADA (falsador): en `{nombre}` el tipo pide {k_tipo} modulos y el"
              f" acoplamiento total {k_todas}: el tipo es mas difuso que su grafo")
    else:
        c2 = (f"C2 CONFIRMADA: `todas >= tipo` en {len(medidos)} de {len(medidos)}"
              " nucleos medidos")
    clausulas = [c1, c2]
    estados = [c.split()[1].rstrip(":") for c in clausulas]
    n_ok = estados.count("CONFIRMADA")
    cola = f" Fuera de la medicion: {', '.join(excluidos)}." if excluidos else ""
    if n_ok == len(estados):
        cabeza = "H-P6-11 CONFIRMADA"
        cuerpo = (" El acoplamiento de tipo del nucleo es una espina: se cubre con un"
                  " presupuesto pequeno de modulos y es mas concentrado que el grafo que"
                  " lo contiene, asi que el diagnostico se convierte en una lista de"
                  " ficheros y no en un porcentaje.")
    elif not n_ok:
        cabeza = "H-P6-11 REFUTADA"
        cuerpo = (" El acoplamiento del nucleo no tiene forma accionable: se publica el"
                  " reparto medido y no se promete una intervencion dirigida.")
    else:
        cabeza = "H-P6-11 PARCIAL"
        cuerpo = (" Las dos clausulas no caen juntas: una espina barata que no es mas"
                  " concentrada que el grafo no autoriza a vender remediacion dirigida.")
    return (f"{cabeza} sobre {len(medidos)} nucleos con espina medible. "
            + ". ".join(clausulas) + f".{cuerpo}{cola}")


def _h_p6_12(filas) -> str:
    """Veredicto de H-P6-12: si la lista de ficheros sobrevive al grafo que ejecuta.

    H-P6-11 publica la espina como lista de modulos a blindar. La pregunta que decide si un
    auditor ligero puede producir esa lista es si se RECUPERA del grafo que CPython ejecuta
    —fase `import`, con `TYPE_CHECKING` plegado a False—, que se obtiene sin resolver
    anotaciones. Dos clausulas, selladas antes de leer el dato, por sujeto:

    C1 (recuperacion): `4*|C_type & C_run| >= 3*|C_type|`, es decir tres cuartos de la lista
        de tipo ya los nombra el grafo ejecutado. Falsador `2*|&| < |C_type|`: menos de la
        mitad, y entonces la espina de tipos es informacion que el runtime no contiene y un
        escaner sintactico no puede vender la misma lista. Banda muerta `[1/2, 3/4)`.
    C2 (la cabeza): el destino de mayor peso del grafo ejecutado PERTENECE al conjunto de
        tipo. No es una fraccion sino una pertenencia: si el modulo que CPython carga mas
        queda fuera de la espina de tipos, los dos grafos no comparten centro de gravedad y
        ninguna recuperacion barata es posible. Falsador: queda fuera.

    Las dos comparaciones son de enteros (`4*|&|` contra `3*|C_type|`): ningun umbral en coma
    flotante decide el veredicto de una lista de ficheros. Un sujeto sin masa de tipo o sin
    masa de importacion en su nucleo no entra y se nombra.
    """
    medidos, excluidos = [], []
    for f in filas:
        if f.get("fallos_parse") or (f.get("cobertura") or 0) < 0.9:
            excluidos.append(f["sujeto"] + " (cobertura)")
            continue
        tipo, ejecutado = _masa_espina(f, "type"), _masa_espina(f, "import")
        c_tipo, c_run = _conjunto_cubre(tipo), _conjunto_cubre(ejecutado)
        if not c_tipo or not c_run:
            excluidos.append(f["sujeto"] + " (sin espina)")
            continue
        nombres = {n for n, _ in c_tipo}
        comunes = sorted(nombres & {n for n, _ in c_run})
        cabeza = sorted(ejecutado.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        presentes = sum(1 for n in nombres if n in ejecutado)
        medidos.append((f["sujeto"], len(comunes), len(nombres), cabeza in nombres,
                        sorted(nombres - set(comunes)), cabeza, presentes))
    if len(medidos) < 3:
        return ("H-P6-12 NO_MEDIDO: la recuperacion sobre menos de tres sujetos es una"
                " anecdota; hacen falta al menos tres nucleos con espina y runtime medibles.")
    fallos_c1 = [m for m in medidos if 2 * m[1] < m[2]]
    banda_c1 = [m for m in medidos if not (2 * m[1] < m[2]) and 4 * m[1] < 3 * m[2]]
    if fallos_c1:
        n, comunes, total, _, faltan, _, _ = fallos_c1[0]
        c1 = (f"C1 REFUTADA (falsador): en `{n}` el grafo ejecutado nombra {comunes} de"
              f" {total} modulos de la lista de tipo; faltan {', '.join(faltan[:3])}")
    elif banda_c1:
        n, comunes, total, _, faltan, _, _ = banda_c1[0]
        c1 = (f"C1 EN BANDA MUERTA: en `{n}` la recuperacion es {comunes} de {total}, entre"
              f" la mitad y los tres cuartos; falta {', '.join(faltan[:3])}")
    else:
        peor = min(medidos, key=lambda m: (m[1] / m[2], m[0]))
        c1 = (f"C1 CONFIRMADA: el peor, `{peor[0]}`, recupera {peor[1]} de {peor[2]}"
              " modulos de la lista de tipo desde el grafo ejecutado")
    fuera = [m for m in medidos if not m[3]]
    if fuera:
        n, comunes, total, _, faltan, cabeza, _ = fuera[0]
        c2 = (f"C2 REFUTADA (falsador): en {len(fuera)} de {len(medidos)} nucleos el destino"
              f" mas cargado en ejecucion queda fuera de la espina de tipo; el primero, en"
              f" `{n}` (`{cabeza}`, {comunes} de {total})")
    else:
        c2 = (f"C2 CONFIRMADA: el destino mas cargado en ejecucion esta en la espina de tipo"
              f" en {len(medidos)} de {len(medidos)} nucleos medidos")
    clausulas = [c1, c2]
    estados = [c.split()[1].rstrip(":") for c in clausulas]
    n_ok = estados.count("CONFIRMADA")
    cola = f" Fuera de la medicion: {', '.join(excluidos)}." if excluidos else ""
    if n_ok == len(estados):
        cabeza_v = "H-P6-12 CONFIRMADA"
        cuerpo = (" La lista de ficheros se recupera del grafo que ejecuta: un lector sin"
                  " resolucion de anotaciones puede publicarla y la pasada de tipos afina"
                  " el orden, no descubre los modulos.")
    elif not n_ok:
        cabeza_v = "H-P6-12 REFUTADA"
        presentes = sum(m[6] for m in medidos)
        listados = sum(m[2] for m in medidos)
        cuerpo = (f" Los {listados} modulos de la lista si se cargan en ejecucion"
                  f" ({presentes} de {listados} presentes en el grafo), pero el prefijo de la"
                  " mitad no se conserva: la lista es el prefijo de un ranking y el ranking"
                  " cambia al reproyectar las masas. Quien publique la lista a blindar tiene"
                  " que resolver anotaciones, y eso separa el instrumento ligero del que"
                  " vende la remediacion dirigida.")
    else:
        cabeza_v = "H-P6-12 PARCIAL"
        cuerpo = (" El grafo ejecutado acierta la cabeza pero no la cola de la lista: la"
                  " recuperacion es parcial y se publica como tal, sin prometer la lista"
                  " completa sin anotaciones.")
    return (f"{cabeza_v} sobre {len(medidos)} nucleos con espina y runtime medibles. "
            + ". ".join(clausulas) + f".{cuerpo}{cola}")


def _masa_ejecutada(f) -> dict:
    """Masa por destino del grafo que SI se ejecuta: `import` al importar, `deferred` al
    llamar. Es el universo del lector barato —distinguir el cuerpo de una funcion de una
    guarda `TYPE_CHECKING` es mirar la profundidad del nodo, no resolver anotaciones— y se
    toma la lectura MAS FAVORABLE a ese lector: si pierde sumando la fase diferida, pierde
    con cualquier subconjunto suyo.
    """
    a, b = _masa_espina(f, "import"), _masa_espina(f, "deferred")
    return {n: a.get(n, 0) + b.get(n, 0) for n in set(a) | set(b)}


def _presupuesto(tipo, ejecutado, num: int, den: int, masa: int):
    """Modulos minimos del ranking de ejecucion cuya masa de tipo alcanza `num/den` de `masa`.

    `objetivo` es el techo entero de la fraccion y la comparacion es entre enteros: el
    redondeo de una celda no puede mover el presupuesto de ficheros que se le factura a un
    cliente. Devuelve `None` si el ranking se agota antes de alcanzarlo — una captura
    imposible no es cero modulos.
    """
    objetivo, acumulado = -(-num * masa // den), 0
    orden = sorted(ejecutado.items(), key=lambda kv: (-kv[1], kv[0]))
    for k, (nombre, _) in enumerate(orden, 1):
        acumulado += tipo.get(nombre, 0)
        if acumulado >= objetivo:
            return k
    return None


def _fila_p6_13(f):
    """Coordenadas de H-P6-13 para un sujeto, o `(motivo,)` si queda fuera.

    Una sola implementacion: el veredicto y la linea del informe no pueden discrepar por
    calcular la masa alcanzable en dos sitios.
    """
    if f.get("fallos_parse") or (f.get("cobertura") or 0) < 0.9:
        return (f["sujeto"] + " (cobertura)",)
    tipo, ejecutado = _masa_espina(f, "type"), _masa_ejecutada(f)
    if not _conjunto_cubre(tipo) or not ejecutado:
        return (f["sujeto"] + " (sin espina)",)
    masa = sum(tipo.values())
    dentro = sum(n for d, n in tipo.items() if d in ejecutado)
    nucleo = f.get("fich_prod") or 0
    if not dentro:
        return (f["sujeto"] + " (sin masa ejecutable)",)
    if nucleo <= 0:
        return (f["sujeto"] + " (sin nucleo)",)
    return (f["sujeto"], masa, dentro, _presupuesto(tipo, ejecutado, 3, 4, dentro), nucleo)


def _h_p6_13(filas) -> str:
    """Veredicto de H-P6-13: cuanto del acoplamiento de tipo vive en el grafo que ejecuta y
    cuanto cuesta, en ficheros, blindar lo que vive alli.

    Retirada previa, por algebra y no por medida. La propuesta era comparar el prefijo de la
    mitad sobre `import + deferred` contra `C_type`. H-P6-12 ya midio que los 26 modulos de
    la lista SE CARGAN en ejecucion: el conjunto de la espina esta entero en el grafo que
    ejecuta, y lo que no sobrevive es el ORDEN —un prefijo es funcion del vector de pesos—.
    Cambiar `import` por `import + deferred` no anade ni un destino a la espina: solo
    RERRANKEA. Asi que la dicotomia propuesta (defecto de fase contra defecto de resolucion)
    es vacia en el conjunto, y en el orden pregunta por la invariancia que H-P6-12 ya refuto.
    Se retira antes de medirla; en su lugar se pide a la curva lo que un prefijo no puede
    prometer sin depender del desempate: (modulos blindados, masa cubierta).

    C1 (cobertura): el grafo que ejecuta contiene `4*dentro >= 3*masa` de la masa de tipo del
        nucleo, en todos los sujetos medidos. Falsador `2*dentro < masa`: mas de la mitad del
        acoplamiento de tipo se nombra en anotaciones que jamas se importan, y entonces el
        grafo barato no contiene la magnitud que el cliente quiere reducir. Banda muerta
        `[1/2, 3/4)`.
    C2 (presupuesto): el numero de modulos `k*` que el ranking de ejecucion necesita para
        cubrir tres cuartos de la masa ALCANZABLE cumple `5*k* <= nucleo`, en todos los
        sujetos medidos. Falsador `2*k* > nucleo`: blindar la espina pide mas de medio
        nucleo y no hay compromiso acotado que vender. Banda muerta `(nucleo/5, nucleo/2]`.

    C1 y C2 no se implican: C1 mide la masa que el grafo contiene; C2 mide a que precio se
    compra la que contiene. El denominador de C2 es la masa alcanzable y no la total, para
    que la cobertura no pueda confundir el veredicto del presupuesto. El umbral es
    universal sobre los medidos, como en H-P6-11 y H-P6-12: con siete sujetos una mayoria es
    una moneda, y un vendedor que con seis acierta y uno miente sigue mintiendo al septimo.
    """
    medidos, excluidos = [], []
    for f in filas:
        fila = _fila_p6_13(f)
        if len(fila) == 1:
            excluidos.append(fila[0])
        else:
            medidos.append(fila)
    if len(medidos) < 3:
        return ("H-P6-13 NO_MEDIDO: la cobertura y el presupuesto sobre menos de tres"
                " sujetos son una anecdota; hacen falta al menos tres nucleos con espina y"
                " masa ejecutable.")
    fallos_c1 = [m for m in medidos if 2 * m[2] < m[1]]
    banda_c1 = [m for m in medidos if 2 * m[2] >= m[1] and 4 * m[2] < 3 * m[1]]
    if fallos_c1:
        n, masa, dentro, _, _ = min(fallos_c1, key=lambda m: (m[2] / m[1], m[0]))
        c1 = (f"C1 REFUTADA (falsador): en {len(fallos_c1)} de {len(medidos)} nucleos el"
              f" grafo que ejecuta contiene menos de la mitad de la masa de tipo; el peor,"
              f" `{n}`, con {dentro} de {masa}")
    elif banda_c1:
        n, masa, dentro, _, _ = min(banda_c1, key=lambda m: (m[2] / m[1], m[0]))
        c1 = (f"C1 EN BANDA MUERTA: en `{n}` el grafo que ejecuta contiene {dentro} de {masa}"
              " de la masa de tipo, entre la mitad y los tres cuartos")
    else:
        peor = min(medidos, key=lambda m: (m[2] / m[1], m[0]))
        c1 = (f"C1 CONFIRMADA: el peor, `{peor[0]}`, guarda {peor[2]} de {peor[1]} de la"
              " masa de tipo del nucleo en el grafo que ejecuta")
    fallos_c2 = [m for m in medidos if m[3] is None or 2 * m[3] > m[4]]
    banda_c2 = [m for m in medidos if m[3] is not None and 2 * m[3] <= m[4]
                and 5 * m[3] > m[4]]
    if fallos_c2:
        n, _, _, k, nucleo = min(
            fallos_c2, key=lambda m: (m[4] if m[3] is None else m[3] / m[4], m[0]))
        detalle = ("no alcanza tres cuartos ni comprando el nucleo entero" if k is None
                   else f"pide {k} de {nucleo} modulos para cubrir tres cuartos")
        c2 = (f"C2 REFUTADA (falsador): en {len(fallos_c2)} de {len(medidos)} nucleos el"
              f" ranking de ejecucion {detalle}; el primero, `{n}`")
    elif banda_c2:
        n, _, _, k, nucleo = min(banda_c2, key=lambda m: (m[3] / m[4], m[0]))
        c2 = (f"C2 EN BANDA MUERTA: en `{n}` blindar tres cuartos de la masa alcanzable pide"
              f" {k} de {nucleo} modulos, entre un quinto y la mitad del nucleo")
    else:
        peor = min(medidos, key=lambda m: (m[4] / m[3] if m[3] else 0, m[0]))
        c2 = (f"C2 CONFIRMADA: el peor, `{peor[0]}`, compra tres cuartos de la masa"
              f" alcanzable con {peor[3]} de {peor[4]} modulos")
    clausulas = [c1, c2]
    estados = [c.split()[1].rstrip(":") for c in clausulas]
    n_ok = estados.count("CONFIRMADA")
    cola = f" Fuera de la medicion: {', '.join(excluidos)}." if excluidos else ""
    fuera_masa = sum(m[1] - m[2] for m in medidos)
    total_masa = sum(m[1] for m in medidos)
    if n_ok == len(estados):
        cabeza_v = "H-P6-13 CONFIRMADA"
        cuerpo = (" El grafo que ejecuta contiene el acoplamiento de tipo y lo compra con una"
                  " fraccion acotada del nucleo: un lector sin resolucion de anotaciones"
                  " puede dimensionar el trabajo, y la pasada de tipos afina el orden.")
    elif not n_ok:
        cabeza_v = "H-P6-13 REFUTADA"
        cuerpo = (f" {fuera_masa} de {total_masa} aristas de tipo del nucleo no viven en"
                  " ningun grafo que se ejecute, y las que viven no se compran con un"
                  " presupuesto acotado: el valor del instrumento es la resolucion de"
                  " anotaciones, no la lista de ficheros que un linter sintactico puede"
                  " escribir.")
    else:
        cabeza_v = "H-P6-13 PARCIAL"
        cuerpo = (f" {fuera_masa} de {total_masa} aristas de tipo del nucleo quedan fuera de"
                  " todo grafo que se ejecute: una de las dos mitades del precio esta"
                  " resuelta y se publica sola, sin prometer la otra.")
    return (f"{cabeza_v} sobre {len(medidos)} nucleos con espina y masa ejecutable. "
            + ". ".join(clausulas) + f".{cuerpo}{cola}")


def _escalera(f):
    """Coordenadas de la escalera de lectores (H-P6-14), o `(motivo,)` si el sujeto no
    tiene espina medida.

    Tres peldaños sobre un objetivo FIJO: `9/10` de la masa de tipo del nucleo, `Sigma`.
    Fijarlo es lo que hace de esto una escalera; si el objetivo se recalcula por peldaño
    —`3/4` de la masa ALCANZABLE, como el presupuesto de H-P6-13— el liston sube justo
    cuando el lector mejora y la comparacion mide dos objetos distintos con el mismo nombre.

    `k1` ordena por lo que corre al importar (`import`), `k2` por `import + deferred`, `k3`
    por la masa de tipo misma —el lector que resuelve anotaciones—. `None` es INACCESIBLE:
    el peldaño no ve masa bastante para el objetivo y ningun numero de modulos lo alcanza.
    `residuo` son los destinos con masa de tipo que el peldaño 2 no ve: el precio del
    resolutor en direcciones, no en aristas.
    """
    fila = _fila_p6_13(f)
    if len(fila) == 1:
        return fila
    _, masa, _, _, nucleo = fila
    tipo = _masa_espina(f, "type")
    ejecutado = _masa_ejecutada(f)
    return (f["sujeto"], masa,
            _presupuesto(tipo, _masa_espina(f, "import"), 9, 10, masa),
            _presupuesto(tipo, ejecutado, 9, 10, masa),
            _presupuesto(tipo, tipo, 9, 10, masa),
            len(set(tipo) - set(ejecutado)), nucleo)


def _h_p6_14(filas) -> str:
    """Veredicto de H-P6-14: hasta donde llega un lector sin resolucion de anotaciones,
    medido por peldaños sobre un objetivo fijo.

    Retirada previa, por algebra y no por medida, y correccion de esa misma algebra al medirla.
    Se propuso sellar la monotonia `k(import + deferred) <= k(import)` como hipotesis. Con
    objetivo fijo seria un teorema SI el ranking ordenara por la misma masa que se acumula: la
    suma de los `k` mayores es monotona en el vector, y el peso del peldaño 2 domina coordenada
    a coordenada al del 1. Pero el ranking ordena por la masa que EJECUTA y lo acumulado es la
    masa de TIPO —dos vectores distintos, y dominar uno no ordena el otro—, asi que la monotonia
    es condicional y no un lema. La medida lo demuestra donde la propuesta la daba por hecha: en
    poetry el peldaño 2 pide mas modulos que el 1, porque los destinos que solo anade la fase
    diferida entran con peso minimo y desplazan, dentro del bloque de empate, a un modulo-contrato
    pesado. Plegar la fase diferida no es una mejora gratuita: se mide, y puede costar. Queda la
    frontera que si es algebra: el peldaño es INACCESIBLE cuando lo que ve no llega al objetivo.

    Y queda la trampa que motivo la retirada: el presupuesto de H-P6-13 cubre `3/4` de la masa
    ALCANZABLE, de modo que alli el liston sube al subir el lector y `k*` puede crecer teniendo
    mas masa a la vista. Dos cantidades distintas con el mismo nombre; esta escalera fija `9/10`
    de `Sigma` para que los peldaños sean comparables.

    C1 (suficiencia del peldaño 1): el lector que solo ve `import` alcanza `9/10` de `Sigma`
        en al menos tres cuartos de los sujetos medidos. Falsador: mas de la mitad de los
        sujetos INACCESIBLE — ahi plegar la fase diferida deja de ser una optimizacion y
        pasa a ser requisito, y el lector barato no es un producto. Banda muerta: mas de un
        cuarto y hasta la mitad.
    C2 (residuo fino): el residuo de anotacion se paga en pocas direcciones: en cada sujeto
        con residuo, `10*|R| <= nucleo`. Falsador `5*|R| > nucleo`: el resolutor compra mas
        de un quinto de los ficheros del nucleo y su precio no es un instrumento sino una
        campana. Banda muerta: `10*|R| > nucleo >= 5*|R|`.

    C1 no implica C2: C1 mide hasta donde llega el lector barato; C2 mide cuanto anade el
    caro, en direcciones. El denominador de C1 es `Sigma`, la masa TOTAL de tipo, y no la
    alcanzable, para que ningun peldaño pueda abaratar su propio liston.
    """
    medidos, excluidos = [], []
    for f in filas:
        fila = _escalera(f)
        if len(fila) == 1:
            excluidos.append(fila[0])
        else:
            medidos.append(fila)
    if len(medidos) < 3:
        return ("H-P6-14 NO_MEDIDO: la escalera sobre menos de tres sujetos es una anecdota;"
                " hacen falta al menos tres nucleos con espina, masa ejecutable y nucleo.")
    ciegos = [m for m in medidos if m[2] is None]
    fuente = {f.get("sujeto"): f for f in filas}
    if 2 * len(ciegos) > len(medidos):
        n = max(ciegos, key=lambda m: (m[1], m[0]))
        tipo_n = _masa_espina(fuente[n[0]], "type")
        visible = _masa_espina(fuente[n[0]], "import")
        visto = sum(w for d, w in tipo_n.items() if d in visible)
        c1 = (f"C1 REFUTADA (falsador): en {len(ciegos)} de {len(medidos)} sujetos el"
              f" peldaño 1 es INACCESIBLE; el mayor, `{n[0]}`, con {visto} de {n[1]} aristas"
              " de tipo a la vista")
    elif 4 * len(ciegos) > len(medidos):
        c1 = (f"C1 EN BANDA MUERTA: {len(ciegos)} de {len(medidos)} sujetos son INACCESIBLE"
              f" en el peldaño 1 —{', '.join(m[0] for m in ciegos)}—: mas de un cuarto y"
              " hasta la mitad")
    else:
        peor = max((m for m in medidos if m[2] is not None), key=lambda m: (m[2], m[0]))
        c1 = ("C1 CONFIRMADA: el peldaño 1 alcanza nueve decimos de la masa de tipo en"
              f" {len(medidos) - len(ciegos)} de {len(medidos)} sujetos; el mas caro,"
              f" `{peor[0]}`, con {peor[2]} de {peor[6]} modulos")
    con_residuo = [m for m in medidos if m[5] > 0]
    if not con_residuo:
        c2 = ("C2 NO_MEDIDO: ningun sujeto medido deja residuo de anotacion, asi que el"
              " resolutor no tiene precio que cobrar")
    else:
        caros = [m for m in con_residuo if 5 * m[5] > m[6]]
        banda = [m for m in con_residuo if 10 * m[5] > m[6] >= 5 * m[5]]
        if caros:
            n = max(caros, key=lambda m: (m[5] / m[6], m[0]))
            c2 = (f"C2 REFUTADA (falsador): en {len(caros)} de {len(con_residuo)} sujetos"
                  " con residuo el resolutor compra mas de un quinto del nucleo; el mayor,"
                  f" `{n[0]}`, con {n[5]} destinos en {n[6]} modulos")
        elif banda:
            n = max(banda, key=lambda m: (m[5] / m[6], m[0]))
            c2 = (f"C2 EN BANDA MUERTA: en `{n[0]}` el residuo toca {n[5]} destinos de"
                  f" {n[6]} modulos, entre un decimo y un quinto del nucleo")
        else:
            peor = max(con_residuo, key=lambda m: (m[5], m[0]))
            c2 = ("C2 CONFIRMADA: el residuo de anotacion no pasa de un decimo del nucleo en"
                  f" {len(con_residuo)} sujetos; el mayor, `{peor[0]}`, con {peor[5]}"
                  f" destinos en {peor[6]} modulos")
    clausulas = [c1, c2]
    estados = [c.split()[1].rstrip(":") for c in clausulas]
    n_ok = estados.count("CONFIRMADA")
    cola = f" Fuera de la medicion: {', '.join(excluidos)}." if excluidos else ""
    costosos = [(m[0], m[2], m[3]) for m in medidos
                if m[2] is not None and m[3] is not None and m[3] > m[2]]
    extra = ""
    if costosos:
        n, k_uno, k_dos = max(costosos, key=lambda c: (c[2] - c[1], c[0]))
        extra = (f" El peldaño 2 no es gratis: en `{n}` pide {k_dos} modulos frente a {k_uno}"
                 " del peldaño 1, porque el ranking ordena por la masa que ejecuta y acumula"
                 " la de tipo.")
    anchos = [f"`{m[0]}` {m[4]}" for m in sorted(medidos, key=lambda m: (-m[4], m[0]))[:2]]
    if n_ok == len(estados):
        cabeza_v = "H-P6-14 CONFIRMADA"
        cuerpo = (" Un lector sin resolucion de anotaciones alcanza el objetivo en casi todo"
                  f" el censo y el residuo se paga en pocas direcciones: la escalera es una"
                  f" decision de compra. El lector pleno pide {', '.join(anchos)} modulos.")
    elif not n_ok:
        cabeza_v = "H-P6-14 REFUTADA"
        cuerpo = (" Ni el lector barato llega al objetivo en el censo ni el residuo es barato:"
                  " el valor del instrumento esta en los dos peldaños caros, y ninguno de los"
                  " dos se sustituye con un conteo de ficheros.")
    else:
        cabeza_v = "H-P6-14 PARCIAL"
        cuerpo = (" Una de las dos mitades de la escalera esta resuelta y se publica sola:"
                  " el peldaño que la sostiene y el que no se nombran en las clausulas.")
    return (f"{cabeza_v} sobre {len(medidos)} nucleos con espina y masa ejecutable. "
            + ". ".join(clausulas) + f".{extra}{cuerpo}{cola}")


def _lector_minimo(fila):
    """El peldaño mas barato que ALCANZA el objetivo, o `None` si ninguno lo hace.

    Se ordena por peldaño y no por numero de modulos: subir de peldaño exige un lector mas
    caro —resolver anotaciones no es una optimizacion de un `ast.Import`—, asi que el orden
    de compra es el de la escalera. El peldaño 3 ordena y acumula el mismo vector, de modo
    que solo es `None` si el sujeto no tiene masa de tipo, y entonces no se publica un
    numero: un cero de indice no es estado del objeto.
    """
    for peldano, k in enumerate(fila[2:5], start=1):
        if k is not None:
            return peldano
    return None


def tabla_escalera(filas) -> str:
    """La escalera de lectores por sujeto: que ve cada peldaño y cual es el minimo que llega.

    `inaccesible` no es un cero: el peldaño no ve masa bastante para cubrir nueve decimos de
    `Sigma` y ningun numero de modulos lo alcanza. `lector` nombra el primer peldaño que si
    llega, que es lo que un cliente tiene que comprar.
    """
    cab = ("| sujeto | Sigma | import | import+deferred | anotaciones | residuo | nucleo"
           " | lector |")
    lineas = [cab, "|---" * 8 + "|"]

    def celda(k, nucleo):
        if k is None:
            return "inaccesible"
        return f"{k} ({_pct(k / nucleo, coma=True)})" if nucleo else str(k)

    for f in filas:
        fila = _escalera(f)
        if len(fila) == 1:
            lineas.append(f"| `{f.get('sujeto')}` | NO_MEDIDO: {fila[0]}"
                          " | — | — | — | — | — | — |")
            continue
        sujeto, sigma, k1, k2, k3, residuo, nucleo = fila
        minimo = _lector_minimo(fila)
        lineas.append(
            f"| `{sujeto}` | {sigma} | {celda(k1, nucleo)} | {celda(k2, nucleo)}"
            f" | {celda(k3, nucleo)} | {residuo} | {nucleo}"
            f" | {'—' if minimo is None else minimo} |")
    return "\n".join(lineas)


def _recomendacion(filas) -> str:
    """Lectura comercial de la escalera: que lector hay que comprar en cada sujeto.

    No inventa umbrales. Publica el primer peldaño accesible y, cuando no es el primero, el
    hecho que lo obliga: el lector de `import` no ve el objetivo. La cohorte se resume con
    `_h_p6_14`, que solo dicta veredicto con tres sujetos o mas.
    """
    lineas = []
    for f in filas:
        fila = _escalera(f)
        if len(fila) == 1:
            lineas.append(f"- `{f.get('sujeto')}`: NO_MEDIDO ({fila[0]}).")
            continue
        sujeto, _, k1, k2, k3, residuo, nucleo = fila
        minimo = _lector_minimo(fila)
        if minimo is None:
            lineas.append(f"- `{sujeto}`: ningun peldaño alcanza el objetivo; sin cifra.")
            continue
        k = fila[1 + minimo]
        obligado = ("el lector de `import` no ve el objetivo"
                    if k1 is None else f"`import` pide {k1} modulos" if minimo > 1
                    else "el lector barato alcanza")
        lineas.append(
            f"- `{sujeto}`: peldaño {minimo} de 3 pide {k} de {nucleo} modulos"
            f" ({_pct(k / nucleo, coma=True)}); {obligado}."
            + (f" Residuo de anotacion: {residuo} destino(s)." if residuo else ""))
    lineas.append("")
    lineas.append(_h_p6_14(filas))
    return "\n".join(lineas)


def _ciego(f):
    """Coordenadas de H-P6-15: el precio de ordenar sin separar la fase, o `(motivo,)`.

    El lector CIEGO a la guarda —el que lee toda sentencia `import` y no resuelve una sola
    anotacion— ve un CONJUNTO que contiene a `E_type` por construccion: su universo es la
    union de las tres fases, que es lo que ya suma `_masa_espina(f)` sin clase. De ahi que
    su alcance no sea una medida y que el unico numero que lo separa del lector de tipo sea
    el ORDEN: se ordena por la union y se acumula la masa de tipo.

    Devuelve `(sujeto, Sigma, k3, k_ciego, Sigma_R, nucleo)`. `k3` ordena y acumula el mismo
    vector —es el oraculo de tipo, y por eso no se agota mientras haya masa—; `Sigma_R` es
    la masa de tipo de los destinos que el grafo que ejecuta no nombra.
    """
    fila = _fila_p6_13(f)
    if len(fila) == 1:
        return fila
    _, sigma, _, _, nucleo = fila
    tipo, ejecutado = _masa_espina(f, "type"), _masa_ejecutada(f)
    return (f["sujeto"], sigma,
            _presupuesto(tipo, tipo, 9, 10, sigma),
            _presupuesto(tipo, _masa_espina(f), 9, 10, sigma),
            sum(w for d, w in tipo.items() if d not in ejecutado), nucleo)


def tabla_ciego(filas) -> str:
    """El precio del orden: que pide el oraculo de tipo y que pide el lector sin fase.

    `factor` es `k_ciego/k3`, cuantas veces mas caro sale el mismo objetivo si el lector no
    separa la fase. `Sigma_R` es MASA, no destinos: lo que la guarda nombra y lo que el
    lector de tipo anade al conjunto. Va al lado del factor para que nadie confunda el
    precio del orden con el precio del residuo, que es lo que la hipotesis daba por hecho.
    """
    cab = "| sujeto | Sigma | k3 (tipo) | ciego | factor | Sigma_R | nucleo |"
    lineas = [cab, "|---" * 7 + "|"]
    for f in filas:
        fila = _ciego(f)
        if len(fila) == 1:
            lineas.append(f"| `{f.get('sujeto')}` | NO_MEDIDO: {fila[0]}"
                          " | — | — | — | — | — |")
            continue
        sujeto, sigma, k3, kc, sigma_r, nucleo = fila
        if not k3 or kc is None:
            factor = "—"
        else:
            factor = f"{round(kc / k3, 2):.2f}".replace(".", ",") + "×"
        lineas.append(f"| `{sujeto}` | {sigma} | {'—' if k3 is None else k3}"
                      f" | {'—' if kc is None else kc} | {factor} | {sigma_r} | {nucleo} |")
    return "\n".join(lineas)


NIVELES = {1: "N1 autodiagnostico", 2: "N2 auditoria estatica", 3: "N3 orden profunda"}
PRECIO = "precio_medido.json"
CALIBRACION = "calibracion_b2b.json"
RAIZ_REPO = pathlib.Path(__file__).resolve().parent.parent
REPRO = ("uvx --from git+https://github.com/alexisromtz-lab/alexisromtz-lab@v0.4.0"
         " fase-py --sujeto mio=RUTA --recibo-md")


def _linea_repro(tarifas=None) -> str:
    """El comando que reproduce la corrida, con la bandera que hace falta para repetirla.

    Un recibo que cotiza y cuyo comando impreso no puede volver a producir esa cifra promete
    un numero que el lector no vera: la bandera viaja en la linea, no en la memoria del autor.
    """
    return REPRO if not tarifas else f"{REPRO} --tarifas {tarifas}"


def _tarifas(ruta=None):
    """Cifra publicada por nivel comercial, segun la calibracion declarada: `(mapa, fuente)`.

    El contrato del fichero es explicito y se declara aqui porque no habia lector: `niveles`
    es un mapa `N1|N2|N3 -> {"importe": ...}`. Un fichero que no lo declara NO cotiza
    ninguno, y `precio_medido.json` es exactamente ese caso —mide la escalera de OTRO sujeto
    (`studiocity.app`: Basico/Pro/Ilimitado), asi que cruzar sus importes con los niveles de
    este instrumento seria un predicado con dos sujetos—. Ausencia de calibracion se publica
    `NO_COTIZADO`: el hueco no se rellena con una cifra.
    """
    ruta = pathlib.Path(ruta) if ruta else RAIZ_REPO / PRECIO
    if not ruta.is_file():
        return {}, f"sin calibracion (`{ruta.name}` ausente)"
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError, OSError):
        return {}, f"calibracion ilegible (`{ruta.name}`)"
    declarados = datos.get("niveles") if isinstance(datos, dict) else None
    if not isinstance(declarados, dict) or not declarados:
        medido = datos.get("sujeto", "?") if isinstance(datos, dict) else "?"
        return {}, f"`{ruta.name}` no declara niveles (mide `{medido}`)"
    limpio = {}
    for nivel in NIVELES:
        entrada = declarados.get(f"N{nivel}")
        if isinstance(entrada, dict) and entrada.get("importe") not in (None, ""):
            periodo = entrada.get("periodo", "")
            limpio[nivel] = str(entrada["importe"]) + (f" {periodo}" if periodo else "")
    return limpio, f"`{ruta.name}`"


def _cotiza(nivel, tarifas, fuente) -> str:
    """Cifra del nivel, o `NO_COTIZADO` con la fuente que la niega. Dos estados, no tres."""
    if nivel in tarifas:
        return f"{tarifas[nivel]} ({fuente})"
    return f"NO_COTIZADO ({fuente})"


def _razon(motivo, sujeto) -> str:
    """El motivo sin el prefijo del sujeto: el recibo ya lo nombra en su titulo."""
    if motivo.startswith(sujeto):
        motivo = motivo[len(sujeto):].strip()
    return motivo.strip("()") or "sin motivo declarado"


def _num(x) -> str:
    return "—" if x is None else str(x).replace(".", ",")


def _nivel(f):
    """Nivel comercial de un sujeto, derivado de lector y obra: `(nivel, k, nucleo, motivo, p)`.

    Un solo umbral, y es el que la pagina ya publica —un quinto del nucleo—, aplicado al
    numero de modulos que factura el peldaño que llega:

      N1 autodiagnostico: el peldaño 1 llega y pide a lo sumo un quinto del nucleo.
      N3 orden de trabajo profunda: el peldaño 1 y el 2 no llegan, o el que llega pide mas
         de un quinto del nucleo. En ese segundo caso el lector de tipo no es un adorno: es
         lo que baja la factura, y `tabla_ciego` publica cuanto.
      N2 auditoria de acoplamiento estatico: el resto —el 1 no llega, el 2 si, y cabe—.

    Una sola implementacion: `_precios` y `--recibo-md` no pueden discrepar porque el nivel
    se calcule dos veces. `nivel` es `None` cuando no hay precio que poner y entonces
    `motivo` dice por que, con el prefijo del sujeto que `_precios` ya publicaba.
    """
    fila = _escalera(f)
    if len(fila) == 1:
        return None, None, None, fila[0], None
    _, _, _, _, _, _, nucleo = fila
    minimo = _lector_minimo(fila)
    if minimo is None or not nucleo:
        return None, None, None, "sin lector", None
    k = fila[1 + minimo]
    if minimo == 3 or 5 * k > nucleo:
        nivel = 3
    elif minimo == 1:
        nivel = 1
    else:
        nivel = 2
    return nivel, k, nucleo, None, minimo


def _precios(filas) -> str:
    """La lista de precios, derivada de la escalera: el nivel lo deciden lector y obra.

    El nivel no es una medida y no se publica como coordenada: se deriva de dos que si lo
    son. Un sujeto sin lector accesible se nombra y no se le pone precio.
    """
    niveles: dict[int, list[str]] = {1: [], 2: [], 3: []}
    sin = []
    for f in filas:
        nivel, k, nucleo, motivo, _ = _nivel(f)
        if nivel is None:
            sin.append(f"{f.get('sujeto')} ({motivo})")
            continue
        niveles[nivel].append(f"{f.get('sujeto')} ({k}/{nucleo})")
    partes = [f"{NIVELES[n]}: {len(niveles[n])} sujeto(s)"
              + (f" — {', '.join(niveles[n])}" if niveles[n] else "")
              for n in (1, 2, 3)]
    linea = "Precios: " + "; ".join(partes) + "."
    if sin:
        linea += " Sin precio: " + ", ".join(sin) + "."
    return linea



def _recibo(filas, tarifas_ruta=None) -> str:
    """Recibo Markdown de una corrida: lo que un extrano reproduce en cinco segundos.

    Publica lo que la medicion ya decidio —aristas por fase, lector minimo, presupuesto,
    factor de orden, cobertura con la deuda desglosada y nivel comercial— y el comando.
    El precio SOLO aparece si la calibracion lo declara: un recibo que cotiza sin fuente es
    una cifra inventada con firma, y el primer contacto es el unico acto irreversible del
    producto. Sin `tarifas_ruta` la salida es la de siempre —`NO_COTIZADO`— porque cotizar
    exige un acto explicito y no lo que el fichero contiguo tenga ese dia.
    """
    tarifas, fuente = _tarifas(tarifas_ruta)
    gramatica = "%d.%d.%d" % sys.version_info[:3]
    salida = [
        "## Recibo — particion por fase de ejecucion",
        f"- repro: `{_linea_repro(tarifas_ruta)}`",
        f"- gramatica: {gramatica} · universo: `.py` sin `.git`/`node_modules`/`venv`/`build` ·"
        " arista = `import` que resuelve al arbol",
    ]
    for f in filas:
        sujeto = f.get("sujeto", "?")
        nivel, k, nucleo, motivo, minimo = _nivel(f)
        ciego = _ciego(f)
        salida += ["", f"### `{sujeto}` @ {f.get('commit', '?')}"]
        scc_all = f.get("scc_mayor_all", f.get("scc_mayor"))
        salida.append(
            f"- aristas: {f['aristas']} · import {f['import']} · deferred {f['deferred']}"
            f" · type {f['type']} · {f['ficheros']} modulo(s) indexado(s)"
            f" · {f.get('modulos_omitidos', 0)} omitido(s)"
            f" · scc mayor all {_num(scc_all)} · runtime {_num(f.get('scc_mayor_runtime'))}"
            f" · import {_num(f.get('scc_mayor_import'))}")
        salida.append(
            f"- scc: universo {_num(f.get('scc_universo', f.get('ficheros')))}"
            f" · m all {_num(f.get('m_all'))} · runtime {_num(f.get('m_runtime'))}"
            f" · import {_num(f.get('m_import'))}"
            f" · beta1 SCC all {_num(f.get('beta1_scc_all'))}"
            f" · runtime {_num(f.get('beta1_scc_runtime'))}"
            f" · import {_num(f.get('beta1_scc_import'))}"
            f" · beta1 cond all {_num(f.get('beta1_cond_all'))}"
            f" · runtime {_num(f.get('beta1_cond_runtime'))}"
            f" · import {_num(f.get('beta1_cond_import'))}")
        pu = f.get("puentes_fuertes")
        if pu is not None:
            tipos = ", ".join(
                f"{k} {v}" for k, v in pu.get("por_tipo", {}).items()
            ) or "sin aristas"
            hub = pu.get("hub")
            hub_txt = f"{hub['vertice']} ({hub['puentes']})" if hub else "—"
            conj = pu.get("conjunto", {})
            salida.append(
                f"- puentes fuertes all: {_num(pu.get('n'))} ({tipos})"
                f" · peelers {_num(pu.get('peelers'))} · fracturas {_num(pu.get('fracturas'))}"
                f" · delta Cmax max {_num(pu.get('max_dcmax'))}"
                f" · conjunto Cmax {_num(conj.get('scc_mayor'))}"
                f" (delta {_num(conj.get('dcmax'))})"
                f" · m {_num(conj.get('m'))} (delta {_num(conj.get('dm'))})"
                f" · hub {hub_txt}")
        if len(ciego) > 1 and ciego[2] and ciego[3]:
            factor = f"{ciego[3] / ciego[2]:.2f}".replace(".", ",") + "×"
        else:
            factor = "NO_MEDIDO"
        if nivel is None:
            lector = "NO_MEDIDO"
            presupuesto = "NO_MEDIDO"
        else:
            lector = "P%d" % minimo
            presupuesto = "%d/%d del nucleo" % (k, nucleo)
        salida.append(
            f"- lector minimo: {lector} · presupuesto {presupuesto}"
            f" · factor de orden {factor}")
        deuda = (" — deuda pagada: pasa el directorio que lo CONTIENE"
                 if f.get("modulos_omitidos") else "")
        salida.append(
            f"- cobertura: {_num(f.get('cobertura'))} · aristas no indexadas"
            f" {f.get('no_indexadas', 0)}{deuda}")
        if nivel is None:
            salida.append(f"- nivel: NO_MEDIDO ({_razon(motivo or '', sujeto)})"
                          " · precio: NO_COTIZADO")
        else:
            salida.append(f"- nivel: {NIVELES[nivel]}"
                          f" · precio: {_cotiza(nivel, tarifas, fuente)}")
    return "\n".join(salida)



def _h_p6_15(filas) -> str:
    """Veredicto de H-P6-15: si el peldaño caro se sustituye por un lector que no ve la fase.

    Retirada previa, por algebra y no por medida —la tercera de esta linea—. Se propuso
    partir el residuo de 22 aristas en `R_alias` y `R_inferencia` para decidir si una tabla
    de simbolos `O(N)` rescataba el septimo arbol. Pero `_registrar` tiene exactamente dos
    llamantes, `visit_Import` y `visit_ImportFrom`: TODA arista contada es una sentencia
    `import`, y un nombre que solo aparece en una anotacion no produce arista alguna. Por
    construccion `R_inferencia` es vacio y la particion colapsa a `R_alias = R3`: no hay
    masa que medir ahi. La clausula de rescate que la acompanaba —`P3a` accesible— tambien
    es teorema: la union de las tres fases contiene a `E_type` en todo arbol, asi que su
    cobertura es `Sigma/Sigma = 1` por definicion, no por medida. Las dos se retiran antes
    de medirlas.

    Lo que NO es teorema es el orden, y ahi vive el precio del producto.

    C1 (el orden ciego encarece el peldaño): ordenar por la union de las fases y acumular la
        masa de tipo pide ESTRICTAMENTE mas modulos que ordenar por la masa de tipo, en
        todos los sujetos medidos. Falsador: dos o mas sujetos donde el lector ciego cueste
        lo mismo o menos. Banda muerta: exactamente uno.
    C2 (el residuo no es lo que cuesta): en todo sujeto con residuo, `4*Sigma_R <= Sigma`.
        Las aristas que solo nombra la guarda son minoria de la masa de tipo, de modo que el
        peldaño caro no se paga por ellas. Falsador `2*Sigma_R > Sigma`. Banda muerta
        `(Sigma/4, Sigma/2]`.

    C1 y C2 no se implican: C1 mide el precio de NO separar la fase; C2 mide donde NO esta
    ese precio. Juntas autorizan una sola frase comercial: lo que se compra con el
    instrumento de tipo es la DIRECCION del trabajo, no su magnitud.
    """
    medidos, excluidos = [], []
    for f in filas:
        fila = _ciego(f)
        if len(fila) == 1:
            excluidos.append(fila[0])
        else:
            medidos.append(fila)
    if len(medidos) < 3:
        return ("H-P6-15 NO_MEDIDO: el precio del orden sobre menos de tres sujetos es una"
                " anecdota; hacen falta al menos tres nucleos con espina y masa ejecutable.")
    baratos = [m for m in medidos
               if m[2] is not None and m[3] is not None and m[3] <= m[2]]
    if len(baratos) >= 2:
        n = min(baratos, key=lambda m: (m[3] / m[2] if m[2] else 0, m[0]))
        c1 = (f"C1 REFUTADA (falsador): en {len(baratos)} de {len(medidos)} sujetos el lector"
              f" sin fase no cuesta mas que el de tipo; el mas barato, `{n[0]}`, con {n[3]}"
              f" frente a {n[2]} modulos")
    elif baratos:
        n = baratos[0]
        c1 = (f"C1 EN BANDA MUERTA: en `{n[0]}` el lector sin fase pide {n[3]} modulos y el"
              f" de tipo {n[2]}: el orden no separa a los dos lectores en ese sujeto")
    else:
        peor = max(medidos, key=lambda m: ((m[3] if m[3] is not None else float("inf"))
                                           / m[2] if m[2] else 0, m[0]))
        visto = ("inaccesible sin separarla" if peor[3] is None
                 else f"{peor[3]} modulos sin separarla")
        c1 = ("C1 CONFIRMADA: en los "
              f"{len(medidos)} sujetos medidos separar la fase abarata el objetivo; el peor,"
              f" `{peor[0]}`, pide {visto} y {peor[2]} separandola")
    con_residuo = [m for m in medidos if m[4] > 0]
    if not con_residuo:
        c2 = ("C2 NO_MEDIDO: ningun sujeto medido deja masa de tipo fuera del grafo que"
              " ejecuta, asi que el residuo no tiene precio que cobrar")
    else:
        gordos = [m for m in con_residuo if 2 * m[4] > m[1]]
        banda = [m for m in con_residuo if 2 * m[4] <= m[1] and 4 * m[4] > m[1]]
        if gordos:
            n = max(gordos, key=lambda m: (m[4] / m[1], m[0]))
            c2 = (f"C2 REFUTADA (falsador): en {len(gordos)} de {len(con_residuo)} sujetos"
                  f" con residuo la guarda nombra mas de la mitad de la masa; el primero,"
                  f" `{n[0]}`, con {n[4]} de {n[1]} aristas de tipo")
        elif banda:
            n = max(banda, key=lambda m: (m[4] / m[1], m[0]))
            c2 = (f"C2 EN BANDA MUERTA: en `{n[0]}` la guarda nombra {n[4]} de {n[1]} aristas"
                  " de tipo, entre un cuarto y la mitad de la masa")
        else:
            peor = max(con_residuo, key=lambda m: (m[4], m[0]))
            c2 = ("C2 CONFIRMADA: en "
                  f"{len(con_residuo)} sujetos con residuo la guarda nombra a lo sumo un"
                  f" cuarto de la masa de tipo; el mayor, `{peor[0]}`, con {peor[4]} de"
                  f" {peor[1]} aristas")
    clausulas = [c1, c2]
    estados = [c.split()[1].rstrip(":") for c in clausulas]
    n_ok = estados.count("CONFIRMADA")
    cola = f" Fuera de la medicion: {', '.join(excluidos)}." if excluidos else ""
    fuente = {f.get("sujeto"): f for f in filas}
    ahorros = []
    for m in medidos:
        fila = _escalera(fuente[m[0]])
        if len(fila) == 1 or m[2] is None or fila[2] is None:
            continue
        if fila[2] > m[2]:
            ahorros.append((m[0], fila[2], m[2]))
    extra = ""
    if ahorros:
        n, k_uno, k_tres = max(ahorros, key=lambda c: (c[1] - c[2], c[0]))
        extra = (f" El lector de tipo no compra menos masa: abarata la factura del lector"
                 f" barato —en `{n}`, de {k_uno} a {k_tres} modulos—.")
    if n_ok == len(estados):
        cabeza_v = "H-P6-15 CONFIRMADA"
        cuerpo = (" Un lector sin fase no sustituye al de tipo —ordena peor— y el residuo que"
                  " aquel no ve no es lo que encarece el trabajo: el instrumento vende la"
                  " direccion del refactor, no su tamano.")
    elif not n_ok:
        cabeza_v = "H-P6-15 REFUTADA"
        cuerpo = (" El lector sin fase llega al mismo objetivo con no mas modulos: el peldaño"
                  " caro no aporta direccion, y su precio no se sostiene con estas capturas.")
    else:
        cabeza_v = "H-P6-15 PARCIAL"
        cuerpo = (" Una de las dos mitades esta resuelta y se publica sola: el orden ciego y"
                  " el tamano del residuo son dos precios distintos y solo uno se mide aqui.")
    return (f"{cabeza_v} sobre {len(medidos)} nucleos con espina y masa ejecutable. "
            + ". ".join(clausulas) + f".{extra}{cuerpo}{cola}")


def _informe_texto(fuentes):
    """Compone el informe desde las capturas ya cargadas. Devuelve `(rc, texto)`.

    Se separa del I/O para que el banco sintetico pueda falsarlo con tres capturas de papel
    y sin escribir en disco ni ruido en la salida. Ninguna cifra se recalcula por una via
    distinta de la que usa la tabla publicada: `_sigma`, `_ancho` y `_masa_espina` son los
    mismos operadores, y por eso el informe no puede discrepar de la pagina.
    """
    if len(fuentes) != 3:
        return 2, "informe NO_MEDIDO: hacen falta las tres capturas (fase, fuera de muestra, espina)."
    gramaticas = {d.get("gramatica") for _, d in fuentes}
    if len(gramaticas) != 1 or None in gramaticas:
        return 4, ("informe NO_MEDIDO: las capturas no comparten gramatica "
                   + ", ".join(f"{n}={d.get('gramatica')}" for n, d in fuentes))
    gramatica = gramaticas.pop()
    # El orden de `fuentes` es el contrato: fase, fuera de muestra, espina. Las dos primeras
    # traen la fila de fase del sujeto; la tercera trae `sujeto` TAMBIEN y pisaria la fase
    # —un dict por sujeto y la ultima escritura gana—, asi que la espina no entra aqui.
    fase = []
    for _, d in fuentes[:2]:
        fase += d.get("filas") or []
    por_sujeto = {f["sujeto"]: f for f in fase}
    espina = fuentes[2][1].get("filas") or []

    lineas = [
        "<!-- informe generado por `tools/fase_py.py --informe`; no se edita a mano: se"
        " regenera -->",
        f"# Acoplamiento de tipos por sujeto — {len(espina)} arboles, seis coordenadas",
        "",
        "Cada sujeto lleva las mismas coordenadas y la lista que las convierte en trabajo: `t`"
        " (cuota de tipo sobre las aristas), `sigma` (cuota nacida en el arbol de pruebas),"
        " `t_prod` (cuota dentro del nucleo) y la espina (en cuantos modulos aterriza la masa"
        " de tipo del nucleo, y en cuales). El ancho del intervalo que `(t, sigma)` deja sobre"
        " `t_prod` se publica junto a `t_prod` porque decide si la pareja basta o si el nucleo"
        " hay que medirlo; cuando el ancho supera al propio nucleo, la pareja no lo contiene.",
        "La quinta coordenada es el precio: cuanta de esa masa de tipo vive en el grafo que"
        " se ejecuta y cuantos modulos del nucleo hay que blindar, ordenando por ese grafo,"
        " para cubrir tres cuartos de ella.",
        "La sexta es la escalera: cuantos modulos pide cada lector —`import`, `import` mas"
        " diferidas, y las anotaciones— para cubrir nueve decimos de esa misma masa, con el"
        " residuo que solo ve un resolutor de anotaciones. La magnitud es barata de saber;"
        " el domicilio de la masa y el lector que hace falta para hallarlo, no.",
        "La septima es el precio de ordenar sin separar la fase: el lector que ve todas las"
        " aristas pide mas modulos que el de tipo en todos los sujetos medidos, asi que la"
        " separacion no es un refinamiento del diagnostico sino su condicion de uso.",
        "",
        "Todo lo que sigue sale de tres capturas versionadas —cero red, cero AST, cero"
        f" arbol abierto— y de una sola gramatica: {gramatica}.",
        "",
    ]
    for nombre, d in fuentes:
        lineas.append(f"- `{nombre}` · medido_en `{d.get('medido_en')}` ·"
                      f" {len(d.get('filas') or [])} filas")
    lineas.append("")
    # El comando se publica junto a la tabla porque es la unica razon por la que la tabla
    # sirve fuera: quien lee puede medir su propio arbol con el mismo instrumento. Y la
    # frontera: estas cifras son resolucion Python; TypeScript resuelve por otra via.
    lineas.append(
        "Cualquier arbol se mide con el mismo instrumento y sin red:"
        " `python3 tools/fase_py.py --sujeto mio=RUTA --escalera --ciego` publica los tres"
        " peldaños, el lector minimo de ese arbol y lo que cuesta no separar la fase.")
    lineas.append(
        "El alcance es resolucion Python (`sys.path`, `__init__.py`, imports relativos): un"
        " monorepo TypeScript resuelve por `exports`, `paths` y `node_modules`, asi que estas"
        " cifras no lo describen y su auditoria pide el instrumento de resolucion de paquetes.")
    lineas.append("")
    medidos = 0
    for f in espina:
        sujeto = f["sujeto"]
        base = por_sujeto.get(sujeto)
        lineas.append(f"## `{sujeto}` @ `{f.get('commit')}`")
        lineas.append("")
        lineas.append("| coordenada | valor |")
        lineas.append("|---|---|")
        if base is None:
            lineas.append("| `t` | NO_MEDIDO: el sujeto no esta en las capturas de fase |")
            lineas.append("")
            continue
        medidos += 1
        aristas = base.get("aristas") or 0
        sigma = _sigma(base)
        t_prod = f.get("t_prod")
        ancho = _ancho(base)
        t_cruda = base["type"] / aristas if aristas and base.get("type") is not None else None
        lineas.append(f"| `t` | {_pct(t_cruda, coma=True)} |")
        lineas.append(f"| `sigma` | {_pct(sigma, coma=True)} |")
        lineas.append(f"| `t_prod` | {_pct(t_prod, coma=True)} |")
        lineas.append(f"| ancho de `(t, sigma)` | {'—' if ancho is None else f'{ancho:.4f}'.replace('.', ',')} |")
        lineas.append(f"| nucleo | {f.get('fich_prod') or 0} de {base.get('ficheros') or 0} modulos |")
        tipo, ejecutado = _masa_espina(f, "type"), _masa_espina(f, "import")
        c_tipo, c_run = _conjunto_cubre(tipo), _conjunto_cubre(ejecutado)
        lineas.append(f"| destinos de tipo | {len(tipo)} |")
        lineas.append(f"| masa de tipo en el nucleo | {sum(tipo.values())} de {aristas} aristas |")
        lista = " · ".join(f"`{n}` ({w})" for n, w in (c_tipo or [])) or "—"
        lineas.append(f"| lista de la mitad (tipo) | {lista} |")
        if c_tipo and c_run:
            comunes = {n for n, _ in c_tipo} & {n for n, _ in c_run}
            presentes = sum(1 for n, _ in c_tipo if n in ejecutado)
            faltan = sorted({n for n, _ in c_tipo} - comunes)
            recupera = (f"{len(comunes)} de {len(c_tipo)} en el prefijo de la mitad;"
                        f" {presentes} de {len(c_tipo)} cargados en ejecucion"
                        + (f"; fuera del prefijo {', '.join(f'`{n}`' for n in faltan[:3])}"
                           if faltan else ""))
        else:
            recupera = "NO_MEDIDO: sin masa de importacion en el nucleo"
        lineas.append(f"| recuperacion por el grafo ejecutado | {recupera} |")
        fila = _fila_p6_13(f)
        if len(fila) == 1:
            lineas.append(f"| masa de tipo en el grafo que ejecuta | NO_MEDIDO: {fila[0]} |")
        else:
            _, masa, dentro, k_estrella, nucleo = fila
            lineas.append(f"| masa de tipo en el grafo que ejecuta | {dentro} de {masa}"
                          f" ({_pct(dentro / masa, coma=True)}) |")
            presupuesto = ("no alcanza" if k_estrella is None else
                           f"{k_estrella} de {nucleo} modulos"
                           f" ({_pct(k_estrella / nucleo, coma=True)})")
            lineas.append(f"| presupuesto para tres cuartos | {presupuesto} |")
        escalera = _escalera(f)
        if len(escalera) == 1:
            lineas.append(f"| escalera de lectores | NO_MEDIDO: {escalera[0]} |")
        else:
            _, masa_esc, k1, k2, k3, residuo, nucleo_esc = escalera

            def celda(k):
                return ("inaccesible" if k is None
                        else f"{k} ({_pct(k / nucleo_esc, coma=True)})")

            lineas.append(f"| escalera a nueve decimos de {masa_esc} aristas"
                          f" | `import` {celda(k1)} · `import+deferred` {celda(k2)}"
                          f" · anotaciones {celda(k3)}, sobre {nucleo_esc} modulos |")
            lineas.append(f"| residuo de anotacion | {residuo} destino(s) que solo ve el"
                          " resolutor |")
        lineas.append("")

    lineas += [
        "## El precio del orden",
        "",
        "El lector ciego (ordena por la union de las tres fases y acumula la masa de tipo) ve"
        " por construccion TODA la masa de tipo —su conjunto contiene al de las anotaciones—,"
        " pero eso hace su cobertura un teorema y no una medida. Lo que si se mide es su"
        " factura: cuantos modulos del nucleo pide para el mismo objetivo de nueve decimos."
        " Esa diferencia de modulos es lo que se compra al separar la fase.",
        "",
        tabla_ciego(espina),
        "",
        _h_p6_15(espina),
        "",
        _precios(espina),
        "",
    ]
    lineas += [
        "## Veredictos",
        "",
        f"`H-P6-11` — {_h_p6_11(espina)}",
        "",
        f"`H-P6-12` — {_h_p6_12(espina)}",
        "",
        f"`H-P6-13` — {_h_p6_13(espina)}",
        "",
        f"`H-P6-14` — {_h_p6_14(espina)}",
        "",
        f"`H-P6-15` — {_h_p6_15(espina)}",
        "",
        "## Limites declarados",
        "",
        "- El lector ciego NO es un cuarto peldaño: un peldaño se lee como potencia que crece"
        " con el coste, y este lector es estrictamente peor que el de anotaciones en los siete"
        " sujetos medidos. Se publica como cota de lo que cuesta no separar la fase, con la"
        " columna de residuo al lado para que no se confunda `ve todo` con `cubre barato`.",
        "- La lista de la mitad es un prefijo por peso del acoplamiento entrante: nombra los"
        " modulos cuya firma rompe a mas consumidores, no los que mas importan.",
        "- Dos conjuntos se llaman ejecucion y no son el mismo: H-P6-12 mide la fase"
        " `import` —lo que corre al importar el modulo, con `TYPE_CHECKING` plegado a"
        " False—, y H-P6-13 mide `import + deferred`, la diferida incluida, porque el"
        " import dentro de una funcion tambien se ejecuta, solo que al llamarla. La"
        " cobertura y el presupuesto de H-P6-13 son sobre el segundo; la recuperacion y"
        " las cabezas de H-P6-12, sobre el primero. Un lector que trate las ramas de tipo"
        " como runtime mide otro universo y su lista no es esta.",
        "- El presupuesto de H-P6-13 ordena por `import + deferred`, la lectura mas"
        " favorable al lector barato. Con `import` solo el universo alcanzable es un"
        " subconjunto y la masa dentro no puede crecer, pero el presupuesto en modulos es"
        " funcion del orden y NO se deduce de este: lo mide H-P6-14 en el peldaño 1 y la"
        " diferencia entre peldaños es lo que compra plegar la fase diferida.",
        "- Dos presupuestos se llaman `k` y no son el mismo objeto: el de H-P6-13 cubre tres"
        " cuartos de la masa ALCANZABLE por el lector de su sujeto, asi que su liston cambia"
        " con el lector; el de H-P6-14 cubre nueve decimos de la masa TOTAL, el mismo objetivo"
        " en los tres peldaños. Fijar el objetivo es lo que hace comparables los peldaños, no"
        " lo que los ordena: la comparacion se publica medida. Un `k` sin su objetivo no es"
        " una cifra.",
        "- La escalera no es monotona por construccion: cada peldaño ordena por la masa que"
        " EJECUTA y acumula la masa de TIPO, dos vectores distintos, asi que anadir destinos"
        " al ranking puede retrasar la cobertura —se publica medido y el caso del censo se"
        " nombra en el veredicto—. El mismo desajuste gobierna el peldaño 3: ordenar y"
        " acumular el mismo vector es otra proyeccion, y esa es la que H-P6-8 midio en `t`.",
        "- Un sujeto cuya cobertura de resolucion baje de 0,9 o con ficheros ilegibles queda"
        " fuera de los veredictos y se nombra en ellos.",
        "",
    ]
    texto = "\n".join(lineas)
    return 0, texto


def _informe(destino: pathlib.Path) -> int:
    """El informe por sujeto que un cliente puede sostener en la mano.

    Lee SOLO capturas —`medicion_fase.json`, `medicion_oos.json` y `medicion_espina.json`,
    resueltas contra el directorio del destino— y no abre un arbol ni toca la red. El
    entregable es entonces una funcion de lo ya medido: se regenera en milisegundos y se
    compara byte a byte. Esa es la razon de que exista —una cifra copiada a mano deriva y
    nadie la vigila; un informe regenerable se refuta con un `cmp`— y por eso no lleva fecha
    de generacion: `medido_en` de cada captura ya dice cuando se midio el sujeto.
    """
    raiz = destino.parent
    fuentes = []
    for nombre in ("medicion_fase.json", "medicion_oos.json", "medicion_espina.json"):
        ruta = raiz / nombre
        if not ruta.is_file():
            print(f"informe NO_MEDIDO: no existe {ruta}", file=sys.stderr)
            return 2
        fuentes.append((nombre, json.loads(ruta.read_text(encoding="utf-8"))))
    rc, texto = _informe_texto(fuentes)
    if rc:
        print(texto, file=sys.stderr)
        return rc
    destino.write_text(texto, encoding="utf-8")
    print(texto)
    return 0


def _correr_espina(captura: pathlib.Path, cache) -> int:
    """Mide la espina de la cohorte una vez y la deja en `medicion_espina.json`.

    Misma capa progresiva que el septimo sujeto: la captura se lee antes de tocar el AST y
    solo se recalcula si un pin cambio. El septimo sujeto entra si su captura ya existe: la
    espina es una propiedad del arbol, no de la muestra, y se publica junto a la cohorte
    que la sostiene.
    """
    if not captura.is_file():
        print(f"espina NO_MEDIDA: no existe {captura}", file=sys.stderr)
        return 2
    fuentes = [(s["etiqueta"], s["repo"], s["pin"]) for s in SUJETOS]
    hermano = captura.parent / "medicion_oos.json"
    if hermano.is_file():
        fuentes.append((OOS["etiqueta"], OOS["repo"], OOS["pin"]))
    destino = captura.parent / "medicion_espina.json"
    filas = None
    if destino.is_file():
        previas = json.loads(destino.read_text(encoding="utf-8")).get("filas", [])
        guardadas = {f["sujeto"]: str(f.get("commit") or "") for f in previas}
        if len(previas) == len(fuentes) and all(
            guardadas.get(e, "").startswith(p[:7]) for e, _, p in fuentes
        ):
            filas = previas
    if filas is None:
        base = pathlib.Path(cache) if cache else pathlib.Path(tempfile.mkdtemp())
        base.mkdir(parents=True, exist_ok=True)
        temporal = None if cache else base
        try:
            filas = []
            for etiqueta, repo, pin in fuentes:
                raiz = base / etiqueta
                sha, nota = _clonar(repo, raiz, pin)
                if sha is None:
                    print(f"{etiqueta}: NO_MEDIDO ({nota})", file=sys.stderr)
                    return 5
                m = _medir(raiz)
                filas.append({
                    "sujeto": etiqueta, "commit": sha, "nota": nota,
                    "t_prod": m.get("t_prod"), "fich_prod": m["fich_prod"],
                    "espina": m["espina"],
                    "cobertura": m["cobertura"], "fallos_parse": m["fallos_parse"],
                })
            gramatica = "%d.%d.%d" % sys.version_info[:3]
            destino.write_text(
                json.dumps(
                    {
                        "medido_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "comando": " ".join(
                            ["python" + gramatica.rsplit(".", 1)[0]] + sys.argv),
                        "gramatica": gramatica,
                        "filas": filas,
                    },
                    ensure_ascii=False, indent=2,
                ) + "\n",
                encoding="utf-8",
            )
        finally:
            if temporal is not None:
                shutil.rmtree(temporal, ignore_errors=True)
    print(tabla_espina(filas))
    print()
    print(_h_p6_11(filas))
    return 0


def _sha(destino: pathlib.Path):
    r = subprocess.run(
        ["git", "-C", str(destino), "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True,
    )
    return r.stdout.strip() if r.returncode == 0 else None


def _traer(destino: pathlib.Path, ref: str) -> bool:
    r = subprocess.run(
        ["git", "-C", str(destino), "fetch", "-q", "--depth", "1", "origin", ref],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        return False
    return subprocess.run(
        ["git", "-C", str(destino), "checkout", "-q", "--detach", "FETCH_HEAD"],
        capture_output=True, text=True,
    ).returncode == 0


def _clonar(repo: str, destino: pathlib.Path, ref: str | None = None):
    """Deja el clon en `ref`. Un pin que no se alcanza NO se sustituye por otro sujeto."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    sha = _sha(destino)
    nota = "cache"
    if sha is None:
        shutil.rmtree(destino, ignore_errors=True)
        r = subprocess.run(
            ["git", "clone", "-q", "--depth", "1", repo, str(destino)],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            return None, (r.stderr.strip().splitlines() or ["clone fallo"])[-1]
        sha, nota = _sha(destino), "clonado"
    if ref and sha and not (ref.startswith(sha) or sha.startswith(ref)):
        if not _traer(destino, ref):
            return None, f"pin {ref[:7]} no alcanzable"
        sha, nota = _sha(destino), "pin"
    return sha, nota


def self_test() -> int:
    ok = []
    with tempfile.TemporaryDirectory() as tmp:
        raiz = pathlib.Path(tmp)
        pkg = raiz / "pkg"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("")
        (pkg / "b.py").write_text("X = 1\nTipo = int\nOtro = 2\nTardio = 3\n")
        (pkg / "a.py").write_text(
            "from __future__ import annotations\n"
            "import os\n"
            "from . import b\n"
            "from .b import X\n"
            "if TYPE_CHECKING:\n"
            "    from .b import Tipo\n"
            "if not TYPE_CHECKING:\n"
            "    from .b import Otro\n"
            "if TYPE_CHECKING or os.environ:\n"
            "    from .b import X as Dudoso\n"
            "def f():\n"
            "    from .b import Tardio\n"
            "    return Tardio\n"
        )
        modulos, colisiones = _indice(raiz)
        ok.append(("indice", set(modulos) == {"pkg", "pkg.b", "pkg.a"} and colisiones == 0))
        lector = Lector("pkg.a", False, modulos, {"pkg"})
        lector.visit(ast.parse((pkg / "a.py").read_bytes()))
        # 3 de runtime + la indecisa (`TYPE_CHECKING or x`), que se cuenta como importacion
        ok.append(("import", lector.cuenta["import"] == 4))
        ok.append(("deferred", lector.cuenta["deferred"] == 1))
        ok.append(("type", lector.cuenta["type"] == 1))
        ok.append(("indecisa", lector.indecisas == 1))
        ok.append(("p563", lector.p563 is True))

        v = verdad_runtime(ast.parse("not TYPE_CHECKING", mode="eval").body)
        ok.append(("not-type-checking-es-runtime", v is True))
        v = verdad_runtime(ast.parse("TYPE_CHECKING and x", mode="eval").body)
        ok.append(("and-type-checking-es-tipo", v is False))
        v = verdad_runtime(ast.parse("TYPE_CHECKING or x", mode="eval").body)
        ok.append(("or-type-checking-es-indecisa", v is None))

        ady = {"a": {"b"}, "b": {"a"}, "c": {"c"}}
        ok.append(("scc", _scc(ady) == [["a", "b"]]))

        anid = {"a": {"b", "c"}, "b": {"a"}, "c": {"d"}, "d": set()}
        gruesas, finas = _scc(anid), _scc({"a": {"b"}, "b": {"a"}})
        ok.append(("anidamiento", all(any(set(f) <= set(g) for g in gruesas) for f in finas)))

        # Un ciclo que existe con todas las aristas y desaparece sin las de tipo.
        cic = raiz / "cic"
        cic.mkdir()
        (cic / "__init__.py").write_text("")
        (cic / "x.py").write_text("from cic import y\n")
        (cic / "y.py").write_text("if TYPE_CHECKING:\n    from cic import x\n")
        m = _medir(raiz)
        ok.append(("ciclo-todas", m["ciclos_todas"] >= 1))
        ok.append(("ciclo-fantasma", m["ciclos_todas"] - m["ciclos_import"] >= 1))
        ok.append(("scc-mayor", m["scc_mayor"] == 2))
        ok.append(("particion-cerrada", m["aristas"] == m["import"] + m["deferred"] + m["type"]))

        vacio = raiz / "vacio"
        vacio.mkdir()
        (vacio / "solo.py").write_text("import os\n")
        m = _medir(vacio)
        ok.append(("sin-aristas", m["aristas"] == 0 and m["t"] is None and m["scc_mayor"] == 0))

        # v0.4.0: tres fases encadenadas import < runtime < all, m_S, beta1 y puentes.
        base_fases = raiz / "base_fases"
        fases = base_fases / "pkg"
        fases.mkdir(parents=True)
        (fases / "__init__.py").write_text("")
        (fases / "i1.py").write_text("import pkg.i2\nimport pkg.t1\n")
        (fases / "i2.py").write_text("import pkg.i1\n\ndef f():\n    import pkg.d1\n")
        (fases / "d1.py").write_text("def g():\n    import pkg.i1\n")
        (fases / "t1.py").write_text("if TYPE_CHECKING:\n    import pkg.i1\n")
        (fases / "solo.py").write_text("X = 1\n")
        (fases / "rap.py").write_text("from . import rap\n")
        mf = _medir(base_fases)
        ok.append(("scc-fases-mayor", (mf["scc_mayor_all"], mf["scc_mayor_runtime"],
                                        mf["scc_mayor_import"]) == (4, 3, 2)))
        ok.append(("scc-fases-m", (mf["m_all"], mf["m_runtime"], mf["m_import"]) == (4, 5, 6)))
        ok.append(("scc-fases-beta1", (mf["beta1_scc_all"], mf["beta1_scc_runtime"],
                                        mf["beta1_scc_import"]) == (4, 3, 2)))
        ok.append(("scc-fases-cond", (mf["beta1_cond_all"], mf["beta1_cond_runtime"],
                                      mf["beta1_cond_import"]) == (0, 0, 0)))
        p = mf["puentes_fuertes"]
        ok.append(("puentes-cuenta", (p["n"], p["peelers"], p["fracturas"], p["max_dcmax"])
                   == (5, 4, 1, 2)))
        ok.append(("puentes-tipo", p["por_tipo"] == {"deferred": 2, "import": 2, "type": 1}))
        ok.append(("puentes-hub", p["hub"] == {"vertice": "pkg.i1", "puentes": 4}))
        ok.append(("puentes-conjunto", p["conjunto"] == {
            "scc_mayor": 0, "m": 7, "dcmax": 4, "dm": 3}))
        diam = _metricas_scc({("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")},
                             {"a", "b", "c", "d"})
        ok.append(("beta1-cond-diamante", (diam["scc_mayor"], diam["m"], diam["beta1_scc"],
                                           diam["beta1_cond"]) == (0, 4, 0, 1)))
        lazo = _metricas_scc({("s", "s")}, {"s"})
        ok.append(("beta1-scc-lazo", (lazo["scc_mayor"], lazo["m"], lazo["beta1_scc"])
                   == (0, 1, 1)))

        # Un `if` corriente no es una guarda de tipos: su import se cuenta como
        # importacion y no engorda el censo de guardas.
        corriente = raiz / "corriente"
        corriente.mkdir()
        (corriente / "__init__.py").write_text("")
        (corriente / "b.py").write_text("X = 1\n")
        (corriente / "c.py").write_text(
            "import os\n"
            "if os.name == 'nt':\n"
            "    from .b import X\n"
        )
        mods, _ = _indice(raiz)
        lec = Lector("corriente.c", False, mods, {"corriente", "pkg", "cic"})
        lec.visit(ast.parse((corriente / "c.py").read_bytes()))
        ok.append(("if-corriente-no-es-guarda", lec.indecisas == 0 and lec.cuenta["import"] == 1))

        # H-P6-6: reservado es el destino que NO recibe ninguna arista que se ejecute.
        # La diferida cuenta como runtime: se ejecuta, solo que al llamar.
        dest = raiz / "dest"
        dest.mkdir()
        (dest / "__init__.py").write_text("")
        (dest / "solo_tipos.py").write_text("Alias = int\n")
        (dest / "mixto.py").write_text("Valor = 1\n")
        (dest / "difiere.py").write_text("Tardio = 2\n")
        (dest / "usa.py").write_text(
            "from .mixto import Valor\n"
            "if TYPE_CHECKING:\n"
            "    from .solo_tipos import Alias\n"
            "    from .mixto import Valor as V\n"
            "    from .difiere import Tardio\n"
            "def f():\n"
            "    from .difiere import Tardio\n"
            "    return Tardio\n"
        )
        (dest / "atributo.py").write_text("from . import NADA\n")
        mods, _ = _indice(raiz)
        lec = Lector("dest.atributo", False, mods, {"dest"}, [raiz])
        lec.visit(ast.parse((dest / "atributo.py").read_bytes()))
        ok.append(("from-import-atributo-es-paquete",
                   lec.cuenta["import"] == 1 and lec.sin_resolver == []))
        m = _medir(dest)
        ok.append(("rho-reserva", m["type"] == 3 and m["t_only"] == 1 and m["rho_reserva"] == 0.3333))
        ok.append(("rho-vacio", _medir(vacio)["rho_reserva"] is None))

        # H-P6-8: el dominio se parte por ORIGEN y la particion es exacta — se verifica,
        # no se asume. `conftest.py` cuenta como prueba aunque viva en la raiz.
        dom = raiz / "dom"
        (dom / "tests").mkdir(parents=True)
        (dom / "__init__.py").write_text("")
        (dom / "nucleo.py").write_text("Valor = 1\nTipo = int\nDos = 2\n")
        (dom / "usa.py").write_text(
            "from .nucleo import Valor\n"
            "if TYPE_CHECKING:\n"
            "    from .nucleo import Tipo\n"
        )
        (dom / "tests" / "__init__.py").write_text("")
        (dom / "tests" / "test_usa.py").write_text(
            "from nucleo import Valor\n"
            "if TYPE_CHECKING:\n"
            "    from nucleo import Tipo\n"
            "    from nucleo import Dos\n"
        )
        (dom / "conftest.py").write_text(
            "if TYPE_CHECKING:\n"
            "    from nucleo import Dos\n"
        )
        ok.append(("dominio-marca", _es_test(dom / "tests" / "test_usa.py", raiz)
                   and _es_test(dom / "conftest.py", raiz)
                   and not _es_test(dom / "usa.py", raiz)))
        md = _medir(dom)
        ok.append(("dominio-cerrado",
                   md["origen_prod"] + md["origen_test"] == md["aristas"]
                   and md["tipo_prod"] + md["tipo_test"] == md["type"]))
        ok.append(("dominio-cuenta", (md["origen_prod"], md["origen_test"]) == (2, 4)))
        ok.append(("dominio-cuota", md["t_prod"] == 0.5 and md["t_test"] == 0.75))

        # H-P6-9: `sigma` es cuota de ARISTAS y el proxy una cuota de NODOS. Las dos
        # particiones suman exactamente el universo indexado; la hipotesis se juega en la
        # resta, y por eso lo que se comprueba aqui son los dos denominadores.
        prox = raiz / "prox"
        (prox / "tests").mkdir(parents=True)
        (prox / "nucleo.py").write_text("Valor = 1\nTipo = int\n")
        (prox / "usa.py").write_text(
            "from .nucleo import Valor\n"
            "if TYPE_CHECKING:\n"
            "    from .nucleo import Tipo\n"
        )
        (prox / "tests" / "test_usa.py").write_text(
            "from nucleo import Valor\n"
            "if TYPE_CHECKING:\n"
            "    from nucleo import Tipo\n"
        )
        mp = _medir(prox)
        ok.append(("proxy-cerrado", mp["fich_prod"] + mp["fich_test"] == mp["ficheros"]))
        ok.append(("proxy-cuenta", (mp["fich_prod"], mp["fich_test"], mp["lineas_prod"],
                                    mp["lineas_test"]) == (2, 1, 5, 3)))
        ok.append(("proxy-cuota", (mp["r_fich"], mp["r_lineas"]) == (0.3333, 0.375)))

        def fp(sujeto, sigma, rl, rf, **extra):
            base = {"sujeto": sujeto, "cobertura": 1.0, "fallos_parse": [], "aristas": 100,
                    "origen_test": int(round(sigma * 100)), "r_lineas": rl, "r_fich": rf}
            base.update(extra)
            return base

        cerca = [fp("a", 0.50, 0.45, 0.30), fp("b", 0.60, 0.55, 0.60)]
        ok.append(("hp69-confirma", _h_p6_9(cerca).startswith("H-P6-9 CONFIRMADA")))
        ok.append(("hp69-c1-banda", "C1 REFUTADA POR COTA" in _h_p6_9([fp("a", 0.50, 0.35, 0.30),
                                                                       fp("b", 0.60, 0.55, 0.60)])))
        ok.append(("hp69-c1-falsador", "C1 REFUTADA (falsador)" in _h_p6_9([fp("a", 0.50, 0.10, 0.40),
                                                                           fp("b", 0.60, 0.55, 0.60)])))
        ok.append(("hp69-c2-banda", "C2 REFUTADA POR COTA" in _h_p6_9([fp("a", 0.50, 0.35, 0.34),
                                                                      fp("b", 0.60, 0.55, 0.60)])))
        ok.append(("hp69-c2-falsador", "C2 REFUTADA (falsador)" in _h_p6_9([fp("a", 0.50, 0.90, 0.50),
                                                                           fp("b", 0.60, 0.55, 0.60)])))
        ok.append(("hp69-cobertura", _h_p6_9([fp("a", 0.50, 0.45, 0.30),
                                              fp("b", 0.60, 0.55, 0.60, fallos_parse=["x"])]).startswith(
            "H-P6-9 NO_MEDIDO EN COBERTURA")))
        ok.append(("hp69-un-solo-sujeto", _h_p6_9([fp("a", 0.50, 0.45, 0.30)]).startswith(
            "H-P6-9 NO_MEDIDO:")))
        ok.append(("hp69-tabla-columnas",
                   {len(t.split("|")) for t in tabla_proxy(cerca).splitlines()} == {8}))

        # La cota de (t, sigma) es algebra: el medido tiene que caer dentro, y con sigma = 0
        # colapsa en t sin dejar ancho.
        cotas, resumen = cota_rescate([
            {"sujeto": "x", "aristas": 100, "type": 5, "origen_test": 40,
             "tipo_prod": 1, "origen_prod": 60},
            {"sujeto": "y", "aristas": 10, "type": 2, "origen_test": 0,
             "tipo_prod": 2, "origen_prod": 10},
        ])
        ok.append(("cota-contiene", all(c[1] - 1e-12 <= c[4] <= c[2] + 1e-12 for c in cotas)))
        ok.append(("cota-sigma-cero", (cotas[1][1], cotas[1][2], cotas[1][3]) == (0.2, 0.2, 0.0)))
        ok.append(("cota-resumen", "1 de 2" in resumen and "`x`" in resumen))

        # H-P6-10: el septimo sujeto se juega contra una cohorte, no contra si mismo. Las
        # filas sinteticas fijan `t` y `t_prod` derivandolos de las cuotas, y el puesto se
        # calcula sobre la cohorte de siete: un empate de nombre no es una inversion.
        def fo(sujeto, sigma, rf, t, tprod, aristas=200, **extra):
            origen_test = int(round(sigma * aristas))
            origen_prod = aristas - origen_test
            base = {"sujeto": sujeto, "aristas": aristas, "origen_test": origen_test,
                    "origen_prod": origen_prod, "r_fich": rf, "fich_test": 10,
                    "fich_prod": 30, "type": int(round(t * aristas)),
                    "tipo_prod": int(round(tprod * origen_prod)),
                    "cobertura": 1.0, "fallos_parse": [], "commit": OOS["pin"][:7]}
            base.update(extra)
            return base

        co6 = [fo("a", 0.10, 0.20, 0.10, 0.10), fo("b", 0.10, 0.20, 0.50, 0.50)]
        conf = fo("z", 0.10, 0.20, 0.30, 0.70)
        ok.append(("hp610-confirma", _h_p6_10(co6, conf).startswith("H-P6-10 CONFIRMADA")))
        ok.append(("hp610-c1-falsador", "C1 REFUTADA (falsador)"
                   in _h_p6_10(co6, fo("z", 0.30, 0.20, 0.30, 0.70))))
        ok.append(("hp610-c1-banda", "C1 REFUTADA POR COTA"
                   in _h_p6_10(co6, fo("z", 0.205, 0.20, 0.30, 0.70))))
        ok.append(("hp610-c2-falsador", "C2 REFUTADA (falsador)"
                   in _h_p6_10(co6, fo("z", 0.0, 0.20, 0.90, 0.90))))
        ok.append(("hp610-c3-falsador", "C3 REFUTADA (falsador)"
                   in _h_p6_10(co6, fo("z", 0.10, 0.20, 0.30, 0.30))))
        ok.append(("hp610-cobertura", _h_p6_10(
            co6, fo("z", 0.1, 0.2, 0.3, 0.7, fallos_parse=["x"])).startswith(
                "H-P6-10 NO_MEDIDO EN COBERTURA")))
        ok.append(("hp610-cohorte-corta", _h_p6_10(
            [fo("a", 0.1, 0.2, 0.1, 0.1)], conf).startswith("H-P6-10 NO_MEDIDO:")))
        ok.append(("hp610-tabla-columnas",
                   {len(t.split("|")) for t in tabla_oos(conf).splitlines()} == {12}))
        ok.append(("hp610-alpha", abs(_alpha(conf) - (0.10 / 10) / (0.90 / 30)) < 1e-12))
        ok.append(("hp610-ancho", abs(_ancho(conf) - (1 / 3 - 2 / 9)) < 1e-12))

        # H-P6-11: la espina. `_cubre` es el unico operador nuevo y tiene que ser exacto
        # en el empate —la mitad de un entero no se decide por redondeo— y devolver `None`
        # sobre masa cero, que es NO_MEDIDO y no cero modulos.
        ok.append(("cubre-mitad-exacta", _cubre([3, 3, 3, 3]) == 2))
        ok.append(("cubre-cola", _cubre([5, 1, 1, 1]) == 1 and _cubre([9, 1]) == 1))
        ok.append(("cubre-vacio", _cubre([]) is None and _cubre([0, 0]) is None))
        ok.append(("cubre-todo", _cubre([1, 1, 1, 1, 1]) == 3))

        def fe(nombre, v_prod, wtype, wtodas=None):
            """Fila sintetica con espina: pesos por modulo destino, no cuotas."""
            todas = list(wtodas if wtodas is not None else wtype)
            return {
                "sujeto": nombre, "fich_prod": v_prod, "t_prod": 0.05,
                "cobertura": 1.0, "fallos_parse": [],
                "espina": {
                    "type": {f"d{i}": n for i, n in enumerate(wtype)},
                    "import": {f"d{i}": n for i, n in enumerate(todas)},
                    "deferred": {},
                },
            }

        # Un nucleo de 20 modulos con la masa de tipo en dos: la mitad se cubre con 1.
        cerrada = [fe("a", 20, [10, 2, 2, 1]), fe("b", 20, [8, 4, 1]),
                   fe("c", 20, [6, 6, 2])]
        ok.append(("hp611-confirma", _h_p6_11(cerrada).startswith("H-P6-11 CONFIRMADA")))
        # La misma masa repartida sobre 20 modulos: 10 cubren la mitad = 50 % del nucleo.
        difusa = [fe("a", 20, [1] * 20), fe("b", 20, [8, 4, 1]), fe("c", 20, [6, 6, 2])]
        ok.append(("hp611-c1-falsador",
                   "C1 REFUTADA (falsador)" in _h_p6_11(difusa)))
        # 6 de 20 = 30 %: ni confirma ni refuta.
        # 11 modulos con un solo peso cada uno: la mitad pide 6, o sea el 30 % del nucleo.
        media = [fe("a", 20, [1] * 11), fe("b", 20, [8, 4, 1]), fe("c", 20, [6, 6, 2])]
        ok.append(("hp611-c1-banda", "C1 REFUTADA POR COTA" in _h_p6_11(media)))
        # El tipo repartido en dos modulos y el total en uno: el tipo seria mas difuso.
        niebla = [fe("a", 20, [3, 3, 3, 1], [10]), fe("b", 20, [8, 4, 1]), fe("c", 20, [6, 6, 2])]
        ok.append(("hp611-c2-falsador", "C2 REFUTADA (falsador)" in _h_p6_11(niebla)))
        ok.append(("hp611-cohorte-corta",
                   _h_p6_11(cerrada[:2]).startswith("H-P6-11 NO_MEDIDO:")))
        ok.append(("hp611-sin-espina", _h_p6_11(
            cerrada + [fe("v", 20, [])]).startswith("H-P6-11 CONFIRMADA")))
        ok.append(("hp611-tabla-columnas",
                   {len(t.split("|")) for t in tabla_espina(cerrada).splitlines()} == {11}))
        # La espina NO cuenta el arbol de pruebas: si las contase, `tests` apareceria como
        # destino dominante en el nucleo, que es justo el artefacto que H-P6-10 midio.
        esp = raiz / "esp_root" / "esp"
        (esp / "tests").mkdir(parents=True)
        (esp / "__init__.py").write_text("")
        (esp / "tipos.py").write_text("X = 1\n")
        (esp / "a.py").write_text("if TYPE_CHECKING:\n    from esp.tipos import X\n")
        (esp / "b.py").write_text("if TYPE_CHECKING:\n    from esp import tipos\n")
        (esp / "c.py").write_text("from esp import tipos\n")
        (esp / "tests" / "test_x.py").write_text(
            "if TYPE_CHECKING:\n    from esp.tipos import X\n")
        m_esp = _medir(esp.parent)
        ok.append(("espina-solo-nucleo", m_esp["espina"]["type"] == {"esp.tipos": 2}))
        ok.append(("espina-importa", m_esp["espina"]["import"].get("esp.tipos") == 1))
        ok.append(("espina-suma-fases",
                   _masa_espina(m_esp) == {"esp.tipos": 3}))

        # H-P6-12: el conjunto que cubre la mitad. Mismo operador que `_cubre` —el cardinal
        # tiene que salir de aqui y no de una segunda regla— y orden declarado: peso
        # descendente, nombre ascendente en el empate.
        ok.append(("conjunto-mitad", [n for n, _ in _conjunto_cubre(
            {"a": 3, "b": 3, "c": 3, "d": 3})] == ["a", "b"]))
        ok.append(("conjunto-cardinal-igual",
                   _cubre({"a": 3, "b": 3, "c": 3, "d": 3}) == len(
                       _conjunto_cubre({"a": 3, "b": 3, "c": 3, "d": 3}))))
        ok.append(("conjunto-vacio", _conjunto_cubre({}) is None
                   and _conjunto_cubre({"a": 0}) is None))
        ok.append(("conjunto-desempate-nombre",
                   [n for n, _ in _conjunto_cubre({"e": 1, "d": 1, "b": 1, "a": 1, "c": 1})]
                   == ["a", "b", "c"]))
        ok.append(("conjunto-todo", len(_conjunto_cubre({"a": 1, "b": 1, "c": 1})) == 2))

        def fr(nombre, wtype, wrun, v_prod=20):
            """Fila sintetica con espina de tipo y de ejecucion SEPARADAS por nombre."""
            return {
                "sujeto": nombre, "fich_prod": v_prod, "t_prod": 0.05,
                "cobertura": 1.0, "fallos_parse": [],
                "espina": {"type": dict(wtype), "import": dict(wrun), "deferred": {}},
            }

        # Recuperacion plena: la cabeza de ejecucion es la cabeza de tipo.
        rec = [fr("a", {"a": 10, "b": 2}, {"a": 9, "b": 1}),
               fr("b", {"a": 8, "b": 4}, {"a": 7, "b": 3}),
               fr("c", {"a": 6, "b": 6}, {"a": 5, "b": 5})]
        ok.append(("hp612-confirma", _h_p6_12(rec).startswith("H-P6-12 CONFIRMADA")))
        # Menos de la mitad de la lista: el grafo ejecutado habla de otros modulos.
        otro = [fr("a", {"a": 3, "b": 3, "c": 3, "d": 3}, {"z": 50}),
                fr("b", {"a": 8, "b": 4}, {"a": 7, "b": 3}),
                fr("c", {"a": 6, "b": 6}, {"a": 5, "b": 5})]
        ok.append(("hp612-c1-falsador", "C1 REFUTADA (falsador)" in _h_p6_12(otro)))
        # Dos de cuatro: la mitad justa no refuta (2*2 < 4 es falso) y no llega a 3/4.
        banda = [fr("a", {"a": 3, "b": 3, "c": 3, "d": 3, "e": 3, "f": 3, "g": 3, "h": 3},
                    {"a": 5, "b": 5, "z": 1}),
                 fr("b", {"a": 8, "b": 4}, {"a": 7, "b": 3}),
                 fr("c", {"a": 6, "b": 6}, {"a": 5, "b": 5})]
        ok.append(("hp612-banda", "C1 EN BANDA MUERTA" in _h_p6_12(banda)))
        # La lista entera se recupera pero la cabeza de ejecucion esta fuera de ella: C2
        # cae sola y el veredicto es PARCIAL, no CONFIRMADA.
        cola = [fr("a", {"a": 10}, {"z": 30, "a": 25, "b": 25}),
                fr("b", {"a": 8}, {"a": 8}),
                fr("c", {"a": 6}, {"a": 6})]
        ok.append(("hp612-c2-falsador", "C2 REFUTADA (falsador)" in _h_p6_12(cola)
                   and "H-P6-12 PARCIAL" in _h_p6_12(cola)))
        ok.append(("hp612-cohorte-corta",
                   _h_p6_12(rec[:2]).startswith("H-P6-12 NO_MEDIDO:")))
        ok.append(("hp612-sin-runtime", _h_p6_12(
            rec + [fr("v", {"a": 1}, {})]).startswith("H-P6-12 CONFIRMADA")))

        # H-P6-13: la fase diferida SUMA al grafo que ejecuta —es el universo del lector
        # barato— y el presupuesto se cuenta con enteros, con techo exacto y `None` cuando
        # el ranking se agota: una captura imposible no es cero modulos.
        ok.append(("p613-masa-ejecutada", _masa_ejecutada(
            {"espina": {"import": {"a": 2}, "deferred": {"a": 3, "b": 1},
                        "type": {"z": 9}}}) == {"a": 5, "b": 1}))
        ok.append(("p613-presupuesto-techo",
                   _presupuesto({"a": 3, "b": 3, "c": 2}, {"a": 1, "b": 1, "c": 1},
                                3, 4, 8) == 2))
        ok.append(("p613-presupuesto-agotado",
                   _presupuesto({"a": 5, "b": 5}, {"a": 9}, 3, 4, 10) is None))
        ok.append(("p613-confirma", _h_p6_13(rec).startswith("H-P6-13 CONFIRMADA")))
        # La mayor parte de la masa de tipo se nombra y no se importa: el grafo que ejecuta
        # no contiene la magnitud que el cliente quiere reducir.
        ok.append(("p613-c1-falsador", "C1 REFUTADA (falsador)" in _h_p6_13(
            [fr("a", {"z": 10, "a": 1}, {"a": 50})] + rec[1:])))
        # Dos de cinco: ni el falsador (2*2 < 5 es falso) ni los tres cuartos (4*2 < 15).
        ok.append(("p613-c1-banda", "C1 EN BANDA MUERTA" in _h_p6_13(
            [fr("a", {"a": 5, "b": 5}, {"a": 5})] + rec[1:])))
        # La masa esta entera en el grafo, pero el ranking barato pone tres modulos vacios
        # delante de ella: tres cuartos de 10 pide 11 de 20 modulos y el precio no es un
        # compromiso acotado.
        def fr13(nombre, tipo, importa, v_prod=20):
            return {"sujeto": nombre, "fich_prod": v_prod, "t_prod": 0.05,
                    "cobertura": 1.0, "fallos_parse": [],
                    "espina": {"type": dict(tipo), "import": dict(importa),
                               "deferred": {}}}

        caro = fr13("b", {f"t{i}": 1 for i in range(10)},
                    {"j0": 1000, "j1": 1000, "j2": 1000,
                     **{f"t{i}": 1 for i in range(10)}})
        ok.append(("p613-c2-falsador", "C2 REFUTADA (falsador)" in _h_p6_13(
            [caro] + rec[1:]) and "H-P6-13 PARCIAL" in _h_p6_13([caro] + rec[1:])))
        # Un modulo basura menos: diez de veinte, entre un quinto y la mitad del nucleo.
        medio = fr13("b", {f"t{i}": 1 for i in range(10)},
                     {"j0": 1000, "j1": 1000, **{f"t{i}": 1 for i in range(10)}})
        ok.append(("p613-c2-banda", "C2 EN BANDA MUERTA" in _h_p6_13([medio] + rec[1:])))
        ok.append(("p613-cohorte-corta",
                   _h_p6_13(rec[:2]).startswith("H-P6-13 NO_MEDIDO:")))
        ok.append(("p613-sin-espina", _h_p6_13(
            rec + [fr("v", {}, {"a": 1})]).startswith("H-P6-13 CONFIRMADA")))

        # H-P6-14: la escalera con objetivo FIJO. El lema —plegar la fase diferida no puede
        # encarecer el prefijo, porque domina coordenada a coordenada— se vigila sobre filas
        # donde los dos primeros peldaños no ven lo mismo, y la frontera INACCESIBLE se
        # comprueba aparte: un peldaño que no ve la masa no se arregla con mas modulos.
        def fr14(nombre, tipo, importa, difiere, v_prod=20):
            return {"sujeto": nombre, "fich_prod": v_prod, "t_prod": 0.05,
                    "cobertura": 1.0, "fallos_parse": [],
                    "espina": {"type": dict(tipo), "import": dict(importa),
                               "deferred": dict(difiere)}}

        bajo = fr14("a", {"a": 10, "b": 10}, {"a": 8, "b": 8}, {"a": 2, "b": 2})
        # El peldaño 2 NO es gratis: ordena por la masa que ejecuta y acumula la de tipo, y
        # tres destinos diferidos de peso minimo empujan al modulo-contrato detras del
        # empate. Dos modulos bastan al peldaño 1 y cinco al 2; sin este guardia el
        # instrumento podria suponer una monotonia que el censo refuta en `poetry`.
        empate = fr14("h", {"m": 10}, {"a": 5, "m": 1}, {"b": 1, "c": 1, "d": 1})
        ok.append(("p614-lema-si-mismo-vector",
                   _escalera(bajo)[2] == 2 and _escalera(bajo)[3] <= _escalera(bajo)[2]))
        ok.append(("p614-peldano-2-puede-costar", _escalera(empate)[2] == 2
                   and _escalera(empate)[3] == 5))
        # El peldaño 1 ve solo `a` y no llega a nueve decimos; el 2, sumando la diferida,
        # llega en dos modulos. Es la frontera declarada: INACCESIBLE no es cero.
        ciego = fr14("c", {"a": 9, "b": 9}, {"a": 9}, {"b": 9})
        ok.append(("p614-inaccesible", _escalera(ciego)[2] is None
                   and _escalera(ciego)[3] == 2 and _escalera(ciego)[5] == 0))
        ok.append(("p614-k3-nunca-ciego", all(
            _escalera(r)[4] is not None for r in (bajo, ciego))))
        ancho = fr14("d", {"a": 20, "b": 2}, {"a": 20, "b": 2}, {})
        fino = fr14("e", {"a": 5, "b": 5}, {"a": 5, "b": 5}, {})
        ok.append(("p614-c1-confirma",
                   "C1 CONFIRMADA" in _h_p6_14([bajo, ancho, fino])))
        # Uno de tres ciego: mas de un cuarto y hasta la mitad de la cohorte.
        ok.append(("p614-c1-banda", "C1 EN BANDA MUERTA" in _h_p6_14([bajo, ciego, ancho])))
        # Dos de tres ciegos: el lector barato deja de ser un producto.
        ok.append(("p614-c1-falsador", "C1 REFUTADA (falsador)" in _h_p6_14(
            [ciego, fr14("c2", {"a": 9, "b": 9}, {"a": 9}, {"b": 9}), ancho])))
        # Cinco destinos que solo ve el resolutor, sobre un nucleo de veinte: un cuarto.
        caro = fr14("f", {**{f"t{i}": 1 for i in range(5)}, "a": 95}, {"a": 100}, {})
        ok.append(("p614-c2-falsador", "C2 REFUTADA (falsador)" in _h_p6_14([caro, bajo, ancho])))
        uno = fr14("g", {"t0": 1, "a": 99}, {"a": 100}, {})
        ok.append(("p614-c2-confirma", "C2 CONFIRMADA" in _h_p6_14([uno, bajo, ancho])))
        ok.append(("p614-coste-en-el-veredicto", "El peldaño 2 no es gratis" in _h_p6_14(
            [empate, ancho, fino])))
        ok.append(("p614-cohorte-corta",
                   _h_p6_14([bajo, ancho]).startswith("H-P6-14 NO_MEDIDO:")))

        # H-P6-15: el peldaño caro no se sustituye por un lector sin fase. La union de las
        # tres fases contiene a E_type por construccion —la accesibilidad es teorema, no
        # medida—, asi que lo unico falsable es el ORDEN: ordenar por la union y acumular la
        # masa de tipo puede costar mas modulos que ordenar por el tipo mismo.
        def fr15(nombre, tipo, importa, difiere, v_prod=20):
            return fr14(nombre, tipo, importa, difiere, v_prod)

        ciego15 = fr15("n", {"a": 6, "b": 4}, {"a": 1, "b": 2, "c": 50}, {})
        ok.append(("p615-orden-ciego-cuesta",
                   _ciego(ciego15)[2] == 2 and _ciego(ciego15)[3] == 3))
        # El residuo se publica en MASA y no en destinos: un solo destino pesado fuera del
        # grafo que ejecuta vale sesenta aristas, y contarlo como "uno" lo haria invisible.
        grueso = fr15("g", {"a": 20, "b": 20, "z": 60}, {"a": 100, "b": 100}, {})
        ok.append(("p615-residuo-es-masa", _ciego(grueso)[4] == 60))
        par = fr15("p", {"m": 9, "n": 1}, {"m": 1, "x": 40}, {})
        tres = fr15("t", {"u": 5, "v": 5}, {"u": 1, "w": 30}, {})
        ok.append(("p615-c1-confirma",
                   "C1 CONFIRMADA" in _h_p6_15([ciego15, par, tres])))
        # Uno de tres empata: el banda muerta es exactamente uno, no una mayoria.
        ok.append(("p615-c1-banda", "C1 EN BANDA MUERTA" in _h_p6_15([ciego15, par, bajo])))
        # Dos de tres donde el ciego no cuesta mas: el orden no separa y la hipotesis cae.
        ok.append(("p615-c1-falsador", "C1 REFUTADA (falsador)" in _h_p6_15(
            [ciego15, fr15("a", {"a": 10, "b": 10}, {"a": 8, "b": 8}, {}),
             fr15("b", {"a": 10, "b": 10}, {"a": 8, "b": 8}, {})])))
        flojo = fr15("z", {"a": 1, "b": 1, "z": 8}, {"a": 5, "b": 5}, {})
        ok.append(("p615-c2-falsador", "C2 REFUTADA (falsador)" in _h_p6_15(
            [flojo, par, fr15("s", {"t0": 1, "a": 99}, {"a": 100}, {})])))
        ok.append(("p615-c2-confirma", "C2 CONFIRMADA" in _h_p6_15(
            [par, fr15("s", {"t0": 1, "a": 99}, {"a": 100}, {}), ciego15])))
        ok.append(("p615-cohorte-corta",
                   _h_p6_15([par, tres]).startswith("H-P6-15 NO_MEDIDO:")))
        # La lista de precios deriva del lector y de la obra: `s` compra el nivel 1, y un
        # sujeto cuyo lector barato pide medio nucleo se factura como orden profunda.
        ok.append(("p615-precios", "Precios: N1 autodiagnostico: 2 sujeto(s)" in _precios(
            [fr15("s", {"t0": 1, "a": 99}, {"a": 100}, {}), bajo, tres])
            and "N3 orden profunda: 1 sujeto(s)" in _precios(
                [fr15("s", {"t0": 1, "a": 99}, {"a": 100}, {}), bajo, tres])))

        # La RUTA es el arbol, no el paquete de dentro: un `__init__.py` en la raiz no se
        # indexa —es la raiz— y sus importaciones se pierden del universo. Se avisa, porque
        # un denominador que encoge en silencio invalida todas las cuotas a la vez.
        with tempfile.TemporaryDirectory() as td:
            con_init = pathlib.Path(td) / "paquete"
            con_init.mkdir()
            (con_init / "__init__.py").write_text("from . import x\n", encoding="utf-8")
            sin_init = pathlib.Path(td) / "arbol"
            sin_init.mkdir()
            (sin_init / "mod.py").write_text("", encoding="utf-8")
            ok.append(("p616-aviso-raiz-paquete",
                       "Pasa el directorio que la CONTIENE"
                       in (_aviso_raiz_paquete(con_init) or "")
                       and _aviso_raiz_paquete(sin_init) is None))
            ok.append(("p616-raiz-no-es-modulo",
                       _indice(con_init)[0] == {} and "mod" in _indice(sin_init)[0]))
            # Lo que el indice no nombra no desaparece: se declara y baja la cobertura,
            # que es lo que impide publicar un veredicto sobre el denominador encogido.
            ok.append(("p616-deuda-cobertura", _aristas_no_indexadas(con_init, {}) == 1
                       and _aristas_no_indexadas(sin_init, {}) == 0))

        # Cotizar es un acto explicito: la tarifa se lee de un fichero que el comando nombra,
        # un nivel que la calibracion no declara no hereda la cifra vecina, y la linea de repro
        # ensena la bandera —sin ella el recibo cotiza algo que el lector no puede reproducir.
        with tempfile.TemporaryDirectory() as tdc:
            cal = pathlib.Path(tdc) / "cal.json"
            cal.write_text(json.dumps({"niveles": {
                "N1": {"importe": "0", "periodo": "sin costo"},
                "N3": {"importe": "350", "periodo": "por repo"}}}), encoding="utf-8")
            tar, fuente_cal = _tarifas(cal)
            ok.append(("p617-paridad-de-niveles",
                       tar == {1: "0 sin costo", 3: "350 por repo"}
                       and _cotiza(2, tar, fuente_cal) == "NO_COTIZADO (`cal.json`)"))
        ok.append(("p617-bandera-en-el-repro",
                   _linea_repro() == REPRO
                   and _linea_repro("cal.json").endswith(" --tarifas cal.json")))

        # El informe se compone de capturas, no del arbol: tres capturas de papel bastan
        # para falsarlo y ninguna cifra se recalcula por una via distinta de la publicada.
        def capa(filas, gram="3.14.8"):
            return {"medido_en": "2026-11-29T00:00:00+00:00", "gramatica": gram, "filas": filas}
        fase_a = {"sujeto": "x", "commit": "abc1234", "aristas": 100, "type": 10,
                  "origen_test": 20, "fich_prod": 20, "ficheros": 30,
                  "origen_prod": 80, "tipo_prod": 10, "fallos_parse": []}
        esp_a = {"sujeto": "x", "commit": "abc1234", "t_prod": 0.1, "fich_prod": 20,
                 "espina": {"type": {"d0": 3, "d1": 3, "d2": 3, "d3": 3},
                            "import": {"d0": 5}, "deferred": {}},
                 "cobertura": 1.0, "fallos_parse": []}
        rc, texto = _informe_texto([("f", capa([fase_a])), ("o", capa([])), ("e", capa([esp_a]))])
        ok.append(("informe-rc", rc == 0))
        ok.append(("informe-t", "| `t` | 10,0 % |" in texto))
        ok.append(("informe-sigma", "| `sigma` | 20,0 % |" in texto))
        ok.append(("informe-lista", "`d0` (3) · `d1` (3)" in texto))
        ok.append(("informe-falta", "1 de 2 en el prefijo de la mitad; 1 de 2 cargados"
                   " en ejecucion; fuera del prefijo `d1`" in texto))
        # Un modulo de la lista que SI se carga pero queda fuera del prefijo: es el caso
        # que separa "no existe en ejecucion" de "existe y el orden cambio".
        esp_b = dict(esp_a, espina={"type": {"d0": 3, "d1": 3, "d2": 3, "d3": 3},
                                    "import": {"d1": 9, "d0": 1}, "deferred": {}})
        _, texto_b = _informe_texto([("f", capa([fase_a])), ("o", capa([])),
                                    ("e", capa([esp_b]))])
        ok.append(("informe-cargado-fuera",
                   "1 de 2 en el prefijo de la mitad; 2 de 2 cargados en ejecucion" in texto_b))
        ok.append(("informe-veredicto", "`H-P6-12` — H-P6-12" in texto
                   and "`H-P6-13` — H-P6-13" in texto))
        ok.append(("informe-presupuesto",
                   "| masa de tipo en el grafo que ejecuta | 3 de 12 (25,0 %) |" in texto
                   and "| presupuesto para tres cuartos | 1 de 20 modulos (5,0 %) |" in texto))
        ok.append(("informe-gramatica", _informe_texto(
            [("f", capa([fase_a])), ("o", capa([], "3.9.6")), ("e", capa([esp_a]))])[0] == 4))
        ok.append(("informe-falta-una", _informe_texto([("f", capa([]))])[0] == 2))

        # Direccion peligrosa: un prefijo ausente es OTRA distribucion (externo); una
        # hoja ausente bajo un prefijo vivo es un fallo del indice y se publica. La
        # segunda se pregunta al DISCO: un fichero podado existe, y absolverlo seria
        # un cero que no lo es.
        ext = raiz / "ext"
        (ext / "sub").mkdir(parents=True)
        (ext / "build").mkdir()
        (ext / "__init__.py").write_text("")
        (ext / "sub" / "__init__.py").write_text("")
        (ext / "build" / "x.py").write_text("Y = 1\n")
        (ext / "usa.py").write_text(
            "from ext.ausente.sub import Z\n"
            "from ext.sub.nada import Z\n"
            "from ext.build.x import Y\n"
        )
        mods, _ = _indice(raiz)
        lec = Lector("ext.usa", False, mods, {"ext"}, [raiz])
        lec.visit(ast.parse((ext / "usa.py").read_bytes()))
        ok.append(("prefijo-ausente-es-externo", lec.externos == 1))
        ok.append(("hoja-ausente-se-publica",
                   lec.sin_resolver == ["ext.sub.nada", "ext.build.x"]))
        p = {"sujeto": "poetry", "cobertura": 1.0, "type": 100, "fallos_parse": [],
             "rho_reserva": 0.9}
        ok.append(("hp66-confirma", _h_p6_6([p]).startswith("H-P6-6 CONFIRMADA dentro")))
        ok.append(("hp66-falsador", "REFUTADA (falsador" in _h_p6_6([{**p, "rho_reserva": 0.4}])))
        ok.append(("hp66-banda-muerta", "REFUTADA POR COTA" in _h_p6_6([{**p, "rho_reserva": 0.55}])))
        ok.append(("hp66-cobertura", _h_p6_6([{**p, "cobertura": 0.79}]).startswith(
            "H-P6-6 NO_MEDIDO EN COBERTURA")))
        ok.append(("hp66-sin-sujeto", _h_p6_6([{**p, "sujeto": "rich"}]).startswith("H-P6-6 NO_MEDIDO:")))

        # H-P6-7: la forma del codominio. El ranking ordena por ocurrencias y `top3`
        # suma los tres mayores; el gate no redondea su banda muerta hacia arriba.
        ok.append(("top3-forma", m["t_top1"] == 0.3333 and m["t_top3"] == 1.0))
        ok.append(("top3-ranking-ordena",
                   [d for d, _ in m["t_ranking"]] == ["difiere", "mixto", "solo_tipos"]))
        pk = {"sujeto": "poetry", "type": 100, "t_destinos": 40, "t_top1": 0.4,
              "t_top3": 0.6, "t_ranking": [("poetry.core.a", 40)]}
        ok.append(("hp67-confirma", _h_p6_7([pk]).startswith("H-P6-7 CONFIRMADA")))
        ok.append(("hp67-falsador", "REFUTADA (falsador" in _h_p6_7([{**pk, "t_top3": 0.2}])))
        ok.append(("hp67-banda-muerta", "REFUTADA POR COTA" in _h_p6_7([{**pk, "t_top3": 0.35}])))
        ok.append(("hp67-sin-sujeto", _h_p6_7([{**pk, "sujeto": "rich"}]).startswith("H-P6-7 NO_MEDIDO:")))

        # H-P6-8: dos clausulas, cada una con su banda, y ninguna se redondea hacia arriba.
        pd = {"sujeto": "poetry", "cobertura": 1.0, "fallos_parse": [], "aristas": 1000,
              "type": 200, "origen_test": 300, "t_prod": 0.10, "t_test": 0.50}
        ok.append(("hp68-confirma", _h_p6_8([pd]).startswith("H-P6-8 CONFIRMADA")))
        ok.append(("hp68-c1-falsador", "C1 REFUTADA (falsador)" in _h_p6_8([{**pd, "t_test": 0.10}])))
        ok.append(("hp68-c1-banda", "C1 REFUTADA POR COTA" in _h_p6_8([{**pd, "t_test": 0.13}])))
        ok.append(("hp68-c2-falsador", "C2 REFUTADA (falsador)" in _h_p6_8([{**pd, "t_prod": 0.30}])))
        ok.append(("hp68-c2-banda", "C2 REFUTADA POR COTA" in _h_p6_8([{**pd, "t_prod": 0.22}])))
        ok.append(("hp68-parcial", _h_p6_8([{**pd, "t_prod": 0.30}]).startswith("H-P6-8 PARCIAL")))
        ok.append(("hp68-refutada", _h_p6_8([{**pd, "t_prod": 0.30, "t_test": 0.10}]).startswith(
            "H-P6-8 REFUTADA")))
        ok.append(("hp68-sin-sujeto", _h_p6_8([{**pd, "sujeto": "rich"}]).startswith("H-P6-8 NO_MEDIDO:")))
        ok.append(("hp68-cobertura", _h_p6_8([{**pd, "cobertura": 0.5}]).startswith(
            "H-P6-8 NO_MEDIDO EN COBERTURA")))

        # El universo lo recorta el parser: un fichero ilegible se publica, no se calla.
        (corriente / "roto.py").write_text("def f(:\n")
        m = _medir(corriente)
        ok.append(("ilegible-publicado", len(m["fallos_parse"]) == 1 and m["aristas"] == 1))

        # Veredicto: la cobertura y el universo incompleto se nombran, no se redondean.
        buena = {"sujeto": "ok", "cobertura": 1.0, "type": 5, "deferred": 5, "t": 0.05,
                 "d": 0.05, "fallos_parse": []}
        flaca = {**buena, "sujeto": "flaca", "cobertura": 0.79}
        rota = {**buena, "sujeto": "rota", "fallos_parse": ["x: invalid syntax"]}
        ok.append(("veredicto-confirma", _h_p6_5([buena]).startswith("H-P6-5 CONFIRMADA")))
        v = _h_p6_5([buena, flaca, rota])
        ok.append(("veredicto-no-mide", "flaca (0.79)" in v and "rota (1 ilegibles)" in v))
        ok.append(("veredicto-nombra", "`x` rompe" in _h_p6_5([{**buena, "sujeto": "x", "t": 0.9}])))

        # Un pin inalcanzable no se sustituye por otro sujeto: se declara NO_MEDIDO.
        if shutil.which("git"):
            origen = raiz / "origen"
            origen.mkdir()
            git = ["git", "-C", str(origen), "-c", "user.email=t@t.t", "-c", "user.name=t"]
            subprocess.run(git + ["init", "-q"], capture_output=True)
            (origen / "uno.py").write_text("X = 1\n")
            subprocess.run(git + ["add", "-A"], capture_output=True)
            subprocess.run(git + ["commit", "-qm", "uno"], capture_output=True)
            sha, nota = _clonar(str(origen), raiz / "clon", None)
            ok.append(("clon-sin-pin", sha is not None and nota == "clonado"))
            malo, nota = _clonar(str(origen), raiz / "clon2", "deadbeef0")
            ok.append(("pin-inalcanzable", malo is None and "no alcanzable" in nota))

    fallos = [n for n, v in ok if not v]
    if fallos:
        print("BANCO FALLA: " + ", ".join(fallos))
        return 1
    print(f"BANCO OK: {len(ok)} comprobaciones · particion ternaria, guardas y proxies (RC 0)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Particion por fase de ejecucion de un grafo Python.")
    ap.add_argument("--json", action="store_true", help="filas crudas")
    ap.add_argument("--sujeto", action="append", default=[], metavar="ETIQUETA=RUTA",
                    help="mide un arbol local (repetible); sustituye a los pinneados")
    ap.add_argument("--cache", default=None, help="directorio de clones")
    ap.add_argument("--ref", default=None, help="rama o tag a clonar")
    ap.add_argument("--self-test", action="store_true", help="banco de los falsadores")
    ap.add_argument("--captura", default=None, metavar="RUTA",
                    help="escribe la corrida con fecha y comando: la capa que lee el siguiente")
    ap.add_argument("--por-destino", action="store_true",
                    help="publica el codominio de E_type (H-P6-6) en vez de la tabla")
    ap.add_argument("--t-por-origen", action="store_true",
                    help="parte el dominio en productivo y prueba (H-P6-8)")
    ap.add_argument("--proxy-sigma", action="store_true",
                    help="predice el peso sigma por recuento y acota t_prod (H-P6-9)")
    ap.add_argument("--escalera", action="store_true",
                    help="escalera de lectores por sujeto y lector minimo (H-P6-14)")
    ap.add_argument("--ciego", action="store_true",
                    help="precio de ordenar sin separar la fase y lista de precios (H-P6-15)")
    ap.add_argument("--recibo-md", action="store_true",
                    help="recibo Markdown reproducible: deuda desglosada, nivel y precio")
    ap.add_argument("--tarifas", default=None, metavar="RUTA",
                    help="calibracion con el mapa `niveles`; sin ella el recibo no cotiza")
    ap.add_argument("--h-p6-10", default=None, metavar="CAPTURA",
                    help="fuera de muestra: lee la cohorte de CAPTURA y mide el septimo sujeto")
    ap.add_argument("--espina", default=None, metavar="CAPTURA",
                    help="concentracion del acoplamiento del nucleo por modulo destino (H-P6-11)")
    ap.add_argument("--informe", default=None, metavar="RUTA",
                    help="emite el informe por sujeto leyendo las tres capturas hermanas (H-P6-12)")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    if args.informe:
        return _informe(pathlib.Path(args.informe))

    if args.h_p6_10:
        return _correr_oos(pathlib.Path(args.h_p6_10), args.cache)

    if args.espina:
        return _correr_espina(pathlib.Path(args.espina), args.cache)

    objetivo = []
    temporal = None
    if args.sujeto:
        for s in args.sujeto:
            etiqueta, _, ruta = s.partition("=")
            raiz = pathlib.Path(ruta).resolve()
            if not raiz.is_dir():
                print(f"{etiqueta}: NO_MEDIDO (no es directorio: {raiz})", file=sys.stderr)
                return 2
            sha = subprocess.run(
                ["git", "-C", str(raiz), "rev-parse", "--short", "HEAD"],
                capture_output=True, text=True,
            ).stdout.strip() or "local"
            aviso = _aviso_raiz_paquete(raiz)
            if aviso:
                print(aviso, file=sys.stderr)
            objetivo.append((etiqueta, raiz, sha, ""))
    else:
        base = pathlib.Path(args.cache) if args.cache else pathlib.Path(tempfile.mkdtemp())
        temporal = None if args.cache else base
        base.mkdir(parents=True, exist_ok=True)
        for s in SUJETOS:
            destino = base / s["etiqueta"]
            sha, nota = _clonar(s["repo"], destino, args.ref or s.get("pin"))
            if sha is None:
                print(f"{s['etiqueta']}: NO_MEDIDO ({nota})", file=sys.stderr)
                return 5
            objetivo.append((s["etiqueta"], destino, sha, nota))

    try:
        filas = [fila(e, _medir(r), sha, nota) for e, r, sha, nota in objetivo]
    finally:
        if temporal is not None:
            shutil.rmtree(temporal, ignore_errors=True)

    gramatica = "%d.%d.%d" % sys.version_info[:3]
    ilegibles = sum(len(f["fallos_parse"]) for f in filas)
    if args.captura:
        pathlib.Path(args.captura).write_text(
            json.dumps(
                {
                    "medido_en": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "comando": " ".join(["python" + gramatica.rsplit(".", 1)[0]] + sys.argv),
                    "gramatica": gramatica,
                    "filas": filas,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    if args.recibo_md:
        # El recibo es la cara publica de la MISMA corrida: no vuelve a medir ni elige otra
        # captura, para que el numero que firma no pueda discrepar del que se publico.
        print(_recibo(filas, args.tarifas))
        return 0
    if args.json:
        print(json.dumps({"gramatica": gramatica, "filas": filas}, ensure_ascii=False, indent=2))
        return 0
    print(f"<!-- universo: .py sin .git/node_modules/venv/build · arista = import que resuelve al arbol"
          f" · guarda evaluada con TYPE_CHECKING == False · gramatica={gramatica}"
          f" · externos_por_prefijo={sum(x['externos_prefix'] for x in filas)}"
          f" · ilegibles={ilegibles} -->")
    print(tabla(filas))
    print()
    # Las secciones se componen: una sola corrida publica todas las tablas y la captura
    # registra el comando exacto. Dos corridas para la misma pagina son dos sujetos.
    secciones = []
    if args.t_por_origen:
        secciones += [tabla_origen(filas), _h_p6_8(filas)]
    if args.por_destino:
        secciones += [tabla_destino(filas), _h_p6_6(filas), tabla_top(filas), _h_p6_7(filas)]
    if args.proxy_sigma:
        secciones += [tabla_proxy(filas), _h_p6_9(filas), cota_rescate(filas)[1]]
    if args.escalera:
        # Un solo `_medir` por arbol: la escalera es una vista de la misma corrida, no una
        # segunda medida. El lector minimo se publica por sujeto porque es lo que se compra.
        secciones += [tabla_escalera(filas), _recomendacion(filas)]
    if args.ciego:
        # Vista de la MISMA corrida: el lector ciego y el oraculo de tipo se ordenan sobre
        # el mismo `_medir`, asi que la tabla no puede discrepar de la escalera por red.
        secciones += [tabla_ciego(filas), _h_p6_15(filas), _precios(filas)]
    if secciones:
        print("\n\n".join(secciones))
        return 0
    print(_h_p6_5(filas))
    return 0


if __name__ == "__main__":
    sys.exit(main())
