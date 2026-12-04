from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class ProblemaTransporte:
    costos: List[List[float]]
    oferta: List[float]
    demanda: List[float]
    nombres_origenes: List[str] = field(default_factory=list)
    nombres_destinos: List[str] = field(default_factory=list)

    def __post_init__(self):
        m, n = len(self.oferta), len(self.demanda)
        if not self.nombres_origenes:
            self.nombres_origenes = [f"O{i+1}" for i in range(m)]
        if not self.nombres_destinos:
            self.nombres_destinos = [f"D{j+1}" for j in range(n)]

    @property
    def m(self) -> int:
        return len(self.oferta)

    @property
    def n(self) -> int:
        return len(self.demanda)

    def total_oferta(self) -> float:
        return sum(self.oferta)

    def total_demanda(self) -> float:
        return sum(self.demanda)

    def esta_balanceado(self) -> bool:
        return abs(self.total_oferta() - self.total_demanda()) < 1e-9

    def validar(self) -> List[str]:
        errores = []
        m, n = self.m, self.n
        if m <= 0 or n <= 0:
            errores.append("Debe haber al menos un origen y un destino.")
            return errores
        if len(self.costos) != m:
            errores.append(f"La matriz de costos debe tener {m} filas (orígenes).")
        for i, fila in enumerate(self.costos):
            if len(fila) != n:
                errores.append(f"La fila {i+1} de costos debe tener {n} columnas.")
            for j, c in enumerate(fila):
                if c < 0:
                    errores.append(f"Costo negativo en ({i+1},{j+1}).")
        for i, a in enumerate(self.oferta):
            if a < 0:
                errores.append(f"Oferta negativa en origen {i+1}.")
        for j, b in enumerate(self.demanda):
            if b < 0:
                errores.append(f"Demanda negativa en destino {j+1}.")
        if self.total_oferta() <= 0:
            errores.append("La oferta total debe ser mayor que cero.")
        if self.total_demanda() <= 0:
            errores.append("La demanda total debe ser mayor que cero.")
        return errores

    def balancear(self) -> tuple["ProblemaTransporte", str]:
        if self.esta_balanceado():
            return self, ""
        oferta_t = self.total_oferta()
        demanda_t = self.total_demanda()
        costos = [fila[:] for fila in self.costos]
        oferta = self.oferta[:]
        demanda = self.demanda[:]
        nombres_o = self.nombres_origenes[:]
        nombres_d = self.nombres_destinos[:]
        if oferta_t > demanda_t:
            diff = oferta_t - demanda_t
            demanda.append(diff)
            nombres_d.append(f"D{len(nombres_d)+1}(Ficticio)")
            for fila in costos:
                fila.append(0.0)
            msg = f"Problema desequilibrado (oferta {fmt_num(oferta_t)} > demanda {fmt_num(demanda_t)}). Se agregó destino ficticio con demanda {fmt_num(diff)} y costos 0."
        else:
            diff = demanda_t - oferta_t
            oferta.append(diff)
            nombres_o.append(f"O{len(nombres_o)+1}(Ficticio)")
            costos.append([0.0] * len(demanda))
            msg = f"Problema desequilibrado (demanda {fmt_num(demanda_t)} > oferta {fmt_num(oferta_t)}). Se agregó origen ficticio con oferta {fmt_num(diff)} y costos 0."
        return ProblemaTransporte(costos, oferta, demanda, nombres_o, nombres_d), msg


def fmt_num(v: float) -> str:
    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    s = f"{v:.6g}"
    return s


def formular_pl(p: ProblemaTransporte) -> str:
    m, n = p.m, p.n
    lines = []
    lines.append("MODELO DE PROGRAMACIÓN LINEAL - PROBLEMA DE TRANSPORTE")
    lines.append("=" * 58)
    lines.append("")
    lines.append("Variables de decisión:")
    lines.append("  x_ij = cantidad asignada desde el origen i al destino j,  x_ij >= 0")
    for i in range(m):
        for j in range(n):
            lines.append(f"  x_{i+1}{j+1}: {p.nombres_origenes[i]} -> {p.nombres_destinos[j]}")
    lines.append("")
    lines.append("Función objetivo:")
    terms = []
    for i in range(m):
        for j in range(n):
            c = fmt_num(p.costos[i][j])
            terms.append(f"{c}*x_{i+1}{j+1}")
    # wrap terms
    obj = "Minimizar Z = " + " + ".join(terms)
    lines.extend(_wrap(obj, 100))
    lines.append("")
    lines.append("Restricciones de oferta:")
    for i in range(m):
        terms = [f"x_{i+1}{j+1}" for j in range(n)]
        lines.append(f"  {' + '.join(terms)} = {fmt_num(p.oferta[i])}   ({p.nombres_origenes[i]})")
    lines.append("")
    lines.append("Restricciones de demanda:")
    for j in range(n):
        terms = [f"x_{i+1}{j+1}" for i in range(m)]
        lines.append(f"  {' + '.join(terms)} = {fmt_num(p.demanda[j])}   ({p.nombres_destinos[j]})")
    lines.append("")
    lines.append("No negatividad:")
    lines.append("  x_ij >= 0  para todo i=1..%d, j=1..%d" % (m, n))
    lines.append("")
    lines.append(f"Balance: oferta total = {fmt_num(p.total_oferta())}, demanda total = {fmt_num(p.total_demanda())}")
    lines.append("Estado: " + ("Balanceado" if p.esta_balanceado() else "NO balanceado"))
    return "\n".join(lines)


def _wrap(text: str, width: int) -> List[str]:
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = "             " + w
    if cur:
        lines.append(cur)
    return lines
