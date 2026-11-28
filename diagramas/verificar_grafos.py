"""Verifica E, N, P e o posto GF(2) das incidências dos caminhos nos DOT."""
from pathlib import Path
import re

BASES = {
    "consultarQuantidade": [
        "C1 C2 C3 C4 C10 C11",
        "C1 C2 C3 C4 C5 C6 C7 C8 C10 C11",
        "C1 C2 C3 C4 C5 C6 C4 C10 C11",
        "C1 C2 C3 C9 C10 C11",
        "C1 C2 C3 C4 C9 C10 C11",
        "C1 C2 C3 C4 C5 C6 C11",
        "C1 C2 C3 C4 C5 C6 C7 C11",
    ],
    "registrarSaida": [
        "R1 R2 R3 R4 R5 R6 R7 R10",
        "R1 R2 R3 R9 R10",
        "R1 R2 R3 R4 R8 R9 R10",
        "R1 R2 R3 R4 R5 R8 R9 R10",
        "R1 R2 R10",
    ],
}

for nome, caminhos in BASES.items():
    texto = (Path(__file__).resolve().parent / (nome + ".dot")).read_text()
    arestas = re.findall(r"\b([CR]\d+)\s*->\s*([CR]\d+)\b", texto)
    nos = set(re.findall(r"^\s*([CR]\d+)\s*\[", texto, re.M))
    assert len(arestas) == len(set(arestas))
    # Componentes conexos ignorando direção.
    restantes = set(nos)
    p = 0
    while restantes:
        fila = [restantes.pop()]
        p += 1
        while fila:
            no = fila.pop()
            for a, b in arestas:
                viz = b if a == no else a if b == no else None
                if viz in restantes:
                    restantes.remove(viz)
                    fila.append(viz)
    v = len(arestas) - len(nos) + 2 * p
    # Constrói vetores de incidência e faz eliminação gaussiana binária.
    pivots = {}
    for caminho in caminhos:
        sequencia = caminho.split()
        vetor = 0
        for a, b in zip(sequencia, sequencia[1:]):
            vetor ^= 1 << arestas.index((a, b))
        while vetor:
            k = vetor.bit_length() - 1
            if k not in pivots:
                pivots[k] = vetor
                break
            vetor ^= pivots[k]
    print(f"{nome}: N={len(nos)}, E={len(arestas)}, P={p}, V(G)={v}, posto={len(pivots)}")
    assert v == len(caminhos) == len(pivots)
