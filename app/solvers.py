from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
from .modelo import ProblemaTransporte, fmt_num


@dataclass
class Paso:
    descripcion: str
    matriz: List[List[Optional[float]]]
    oferta_rest: List[float]
    demanda_rest: List[float]
    filas_activas: List[bool]
    cols_activas: List[bool]


@dataclass
class ResultadoMetodo:
    nombre: str
    matriz: List[List[float]]  # x_ij, 0 si no asignado
    costo_total: float
    pasos: List[Paso]
    asignaciones: List[Tuple[int, int, float, float, float]]  # i,j,x,c,c*x
    observaciones: List[str] = field(default_factory=list)
    es_degenerada: bool = False
    num_basicas: int = 0


def _base_result(nombre: str, p: ProblemaTransporte) -> ResultadoMetodo:
    m, n = p.m, p.n
    r = ResultadoMetodo(nombre, [[0.0]*n for _ in range(m)], 0.0, [], [], [])
    r.basicas = set()
    return r


def _finalizar(r: ResultadoMetodo, p: ProblemaTransporte, basicas: set[tuple[int,int]] | None = None):
    m, n = p.m, p.n
    asigs = []
    basicas = set(basicas or [])
    # incluir asignaciones positivas
    for i in range(m):
        for j in range(n):
            x = r.matriz[i][j]
            if abs(x) > 1e-9:
                basicas.add((i, j))
    # si degenerada, completar con ceros básicos en celdas permitidas (no forman ciclo simple - heurística)
    esperado = m + n - 1
    if len(basicas) < esperado:
        for i in range(m):
            for j in range(n):
                if len(basicas) >= esperado:
                    break
                if (i, j) in basicas:
                    continue
                # agregar cero básico si no forma ciclo obvio (heurística: permitir, marcado)
                basicas.add((i, j))
                r.observaciones.append(f"Se marcó x_{i+1}{j+1}=0 como variable básica degenerada para completar m+n-1.")
    for i, j in sorted(basicas):
        x = r.matriz[i][j]
        c = p.costos[i][j]
        asigs.append((i, j, x, c, c*x))
    r.asignaciones = asigs
    r.costo_total = sum(a[4] for a in asigs)
    r.num_basicas = len(basicas)
    positivas = sum(1 for _,_,x,_,_ in asigs if abs(x) > 1e-9)
    r.es_degenerada = positivas < esperado
    if r.es_degenerada:
        r.observaciones.append(
            f"Solución degenerada: hay {positivas} asignaciones positivas; se esperaban {esperado} (m+n-1). Se completaron básicas con cero."
        )
    else:
        r.observaciones.append(f"Número de variables básicas: {r.num_basicas} (m+n-1={esperado}). OK.")
    # verificar oferta/demanda
    for i in range(m):
        s = sum(r.matriz[i][j] for j in range(n))
        if abs(s - p.oferta[i]) > 1e-6:
            r.observaciones.append(f"Oferta no satisfecha en {p.nombres_origenes[i]}: {fmt_num(s)} != {fmt_num(p.oferta[i])}.")
    for j in range(n):
        s = sum(r.matriz[i][j] for i in range(m))
        if abs(s - p.demanda[j]) > 1e-6:
            r.observaciones.append(f"Demanda no satisfecha en {p.nombres_destinos[j]}: {fmt_num(s)} != {fmt_num(p.demanda[j])}.")


def _snap(matriz, oferta, demanda, filas, cols):
    return [[(v if abs(v)>1e-9 else None) for v in row] for row in matriz], oferta[:], demanda[:], filas[:], cols[:]


def esquina_noroeste(p: ProblemaTransporte) -> ResultadoMetodo:
    r = _base_result("Esquina Noroeste", p)
    m, n = p.m, p.n
    oferta = p.oferta[:]
    demanda = p.demanda[:]
    filas = [True]*m
    cols = [True]*n
    i = j = 0
    pasos = 0
    while i < m and j < n:
        x = min(oferta[i], demanda[j])
        r.matriz[i][j] = x
        oferta[i] -= x
        demanda[j] -= x
        r.basicas.add((i,j))
        mat, ofr, der, fa, ca = _snap(r.matriz, oferta, demanda, filas, cols)
        desc = f"Asignar x_{i+1}{j+1} = {fmt_num(x)} en ({p.nombres_origenes[i]},{p.nombres_destinos[j]}) costo {fmt_num(p.costos[i][j])}."
        # regla de avance; manejar ceros para degeneración
        of_agot = abs(oferta[i]) < 1e-9
        dem_agot = abs(demanda[j]) < 1e-9
        if of_agot and dem_agot and (i < m-1 or j < n-1):
            # evitar perder variable básica: avanzar por fila por defecto (regla documentada)
            filas[i] = False
            fa = filas[:]
            desc += " Oferta y demanda agotadas simultáneamente; se avanza por fila (regla de desempate para degeneración)."
            i += 1
        elif of_agot:
            filas[i] = False; fa = filas[:]; desc += f" Oferta de {p.nombres_origenes[i]} agotada; baja a siguiente origen."; i += 1
        elif dem_agot:
            cols[j] = False; ca = cols[:]; desc += f" Demanda de {p.nombres_destinos[j]} agotada; avanza a siguiente destino."; j += 1
        else:
            # shouldn't happen
            filas[i] = False; i += 1
        r.pasos.append(Paso(desc, mat, ofr, der, fa, ca))
        pasos += 1
        if pasos > m*n + 5:
            break
    r.observaciones.append("Método: inicia en celda superior izquierda, sin considerar costos.")
    _finalizar(r, p, getattr(r, "basicas", None))
    return r


def costo_minimo(p: ProblemaTransporte) -> ResultadoMetodo:
    r = _base_result("Costo Mínimo", p)
    m, n = p.m, p.n
    oferta = p.oferta[:]
    demanda = p.demanda[:]
    filas = [True]*m
    cols = [True]*n
    for _ in range(m*n + 5):
        if not any(filas) or not any(cols):
            break
        # seleccionar celda activa de menor costo
        best = None
        for i in range(m):
            if not filas[i]: continue
            for j in range(n):
                if not cols[j]: continue
                cand = (p.costos[i][j], i, j)
                if best is None or cand < best:
                    best = cand
        if best is None:
            break
        _, i, j = best
        x = min(oferta[i], demanda[j])
        r.matriz[i][j] = x
        oferta[i] -= x
        demanda[j] -= x
        r.basicas.add((i,j))
        of_agot = abs(oferta[i]) < 1e-9
        dem_agot = abs(demanda[j]) < 1e-9
        desc = f"Seleccionar menor costo {fmt_num(p.costos[i][j])} en ({p.nombres_origenes[i]},{p.nombres_destinos[j]}), asignar x_{i+1}{j+1}={fmt_num(x)}."
        if of_agot and dem_agot:
            # empate: desactivar fila por defecto, mantener columna si aún hay otros; regla documentada
            # si es la última activa, desactivar ambas
            otras_filas = any(filas[k] and k != i for k in range(m))
            otras_cols = any(cols[k] and k != j for k in range(n))
            if otras_filas:
                filas[i] = False
                desc += " Oferta y demanda agotadas; se desactiva fila (regla de desempate)."
            elif otras_cols:
                cols[j] = False
                desc += " Oferta y demanda agotadas; se desactiva columna (regla de desempate)."
            else:
                filas[i] = False; cols[j] = False
        elif of_agot:
            filas[i] = False; desc += f" Oferta agotada en {p.nombres_origenes[i]}."
        elif dem_agot:
            cols[j] = False; desc += f" Demanda agotada en {p.nombres_destinos[j]}."
        mat, ofr, der, fa, ca = _snap(r.matriz, oferta, demanda, filas, cols)
        r.pasos.append(Paso(desc, mat, ofr, der, fa, ca))
        if all(abs(oferta[k]) < 1e-9 for k in range(m)) and all(abs(demanda[k]) < 1e-9 for k in range(n)):
            break
    r.observaciones.append("Método: selecciona siempre la celda activa de menor costo; empates por menor índice fila/columna.")
    _finalizar(r, p, getattr(r, "basicas", None))
    return r


def vogel(p: ProblemaTransporte) -> ResultadoMetodo:
    r = _base_result("Aproximación de Vogel (VAM)", p)
    m, n = p.m, p.n
    oferta = p.oferta[:]
    demanda = p.demanda[:]
    filas = [True]*m
    cols = [True]*n

    def costos_activos_fila(i):
        return sorted([(p.costos[i][j], j) for j in range(n) if cols[j]])
    def costos_activos_col(j):
        return sorted([(p.costos[i][j], i) for i in range(m) if filas[i]])

    for _ in range(m*n + 5):
        if not any(filas) or not any(cols):
            break
        # penalizaciones filas
        pen_f = []
        for i in range(m):
            if not filas[i]: continue
            cs = costos_activos_fila(i)
            if len(cs) >= 2:
                pen = cs[1][0] - cs[0][0]
            elif len(cs) == 1:
                pen = cs[0][0]
            else:
                continue
            pen_f.append((pen, i))
        pen_c = []
        for j in range(n):
            if not cols[j]: continue
            cs = costos_activos_col(j)
            if len(cs) >= 2:
                pen = cs[1][0] - cs[0][0]
            elif len(cs) == 1:
                pen = cs[0][0]
            else:
                continue
            pen_c.append((pen, j))
        if not pen_f and not pen_c:
            break

        max_pf = max((x[0] for x in pen_f), default=-1)
        max_pc = max((x[0] for x in pen_c), default=-1)

        elegir_fila = max_pf >= max_pc  # empate: preferir fila (regla documentada)
        if elegir_fila:
            # elegir fila con mayor penalización; empate: primera
            pen, i = max(pen_f, key=lambda x: (x[0], -x[1]))
            cs = costos_activos_fila(i)
            _, j = min(cs, key=lambda x: (x[0], x[1]))
            motivo = f"Mayor penalización en fila {p.nombres_origenes[i]} ({fmt_num(pen)})."
        else:
            pen, j = max(pen_c, key=lambda x: (x[0], -x[1]))
            cs = costos_activos_col(j)
            _, i = min(cs, key=lambda x: (x[0], x[1]))
            motivo = f"Mayor penalización en columna {p.nombres_destinos[j]} ({fmt_num(pen)})."

        x = min(oferta[i], demanda[j])
        r.matriz[i][j] = x
        oferta[i] -= x
        demanda[j] -= x
        r.basicas.add((i,j))
        of_agot = abs(oferta[i]) < 1e-9
        dem_agot = abs(demanda[j]) < 1e-9
        desc = f"{motivo} Asignar x_{i+1}{j+1}={fmt_num(x)} en ({p.nombres_origenes[i]},{p.nombres_destinos[j]}) costo {fmt_num(p.costos[i][j])}."
        if of_agot and dem_agot:
            otras_filas = any(filas[k] and k != i for k in range(m))
            otras_cols = any(cols[k] and k != j for k in range(n))
            if otras_filas:
                filas[i] = False
                desc += " Oferta y demanda agotadas; se desactiva fila (regla de desempate)."
            elif otras_cols:
                cols[j] = False
                desc += " Oferta y demanda agotadas; se desactiva columna (regla de desempate)."
            else:
                filas[i] = False; cols[j] = False
        elif of_agot:
            filas[i] = False; desc += f" Oferta agotada en {p.nombres_origenes[i]}."
        elif dem_agot:
            cols[j] = False; desc += f" Demanda agotada en {p.nombres_destinos[j]}."
        mat, ofr, der, fa, ca = _snap(r.matriz, oferta, demanda, filas, cols)
        r.pasos.append(Paso(desc, mat, ofr, der, fa, ca))
        if all(abs(oferta[k]) < 1e-9 for k in range(m)) and all(abs(demanda[k]) < 1e-9 for k in range(n)):
            break

    r.observaciones.append("Método: penalización = diferencia entre dos menores costos activos; empates en penalización: se prefiere fila; en celda: menor costo/índice.")
    _finalizar(r, p, getattr(r, "basicas", None))
    return r


def resolver_todos(p: ProblemaTransporte):
    return [esquina_noroeste(p), costo_minimo(p), vogel(p)]
