"""Tira dos pacotes do Rath e do Quatro Braços os recursos que são cópias exatas do pacote do Humungossauro.

Uso: python cd_dedup.py jogo_com_mod.iso saida.iso

Os dois pacotes foram montados em cima do pacote do Humungossauro e herdaram 36 recursos idênticos aos dele
(efeitos, materiais, partes da malha, texturas), com o mesmo identificador. Carregados ao mesmo tempo que o
Humungossauro (como na troca que não descarrega), o jogo registra cada um deles duas vezes, e o evento de
Ultimate do Humungossauro em Roma deixa de terminar. Sem as cópias, os dois pacotes usam as do Humungossauro,
que continua carregado.
"""
import argparse
from pathlib import Path

import cd_iso
import cd_ps3 as pacote
import cd_rath as ra

exigir = ra.exigir
PACOTES = ("g_ra.psp", "g_fa.psp")
BASE = "g_hm.psp"
TIPOS_RECONSTRUIDOS = (0, 3, 4)


def sem_copias(base, hm):
    """Pacote `base` sem os recursos (tipo, hash) que existem iguais no pacote `hm`."""
    p, h = pacote.ler(base), pacote.ler(hm)
    do_hm = {(t, k): z for t, regs in h.items() for k, z in regs}
    copias = {(t, k) for t, regs in p.items() for k, z in regs if do_hm.get((t, k)) == z}
    exigir(copias, "Nenhuma cópia do Humungossauro neste pacote")
    subpacotes = {k: (q, n) for k, q, n in pacote.subpacotes(base, "<")[1]}
    subs = []
    for tipo, regs in p.items():
        restantes = [(k, z) for k, z in regs if (tipo, k) not in copias]
        if len(restantes) == len(regs):                                   # nada a tirar: copia o bloco como está
            q, n = subpacotes[tipo]
            subs.append((tipo, base[q:q + n]))
        elif not restantes:
            continue                                                      # o tipo inteiro era cópia
        else:
            exigir(tipo in TIPOS_RECONSTRUIDOS, "Tipo %d parcialmente copiado: não sei remontar" % tipo)
            subs.append((tipo, ra.banco(tipo, restantes)))
    saida = bytearray(pacote.montar(subs))
    w, registros = pacote.entradas(saida, 0, "<")
    orig, ordem = pacote.entradas(base, 0, "<")
    presentes = {r[0] for r in registros}
    ordem = [x for x in ordem if x[0] in presentes]                       # a mesma ordem da tabela original
    exigir(len(ordem) == len(registros), "Tabela externa incompatível")
    local = {k: (t, q - w[7]) for k, t, q, _ in registros}
    for i, (k, _, _, _) in enumerate(ordem):
        pacote.struct.pack_into("<III", saida, 32 + w[11] + 12 * i, k, *local[k])
    saida = bytes(saida)
    r = pacote.ler(saida)
    ra.conferir_pacote(r, p)
    quem = {(t, k) for t, regs in r.items() for k, _ in regs}
    exigir(quem == {(t, k) for t, regs in p.items() for k, _ in regs} - copias, "Recursos remontados divergem")
    exigir(all(dict(r[t])[k] == dict(p[t])[k] for t, k in quem), "Conteúdo de recurso mudou")
    return saida, len(copias)


def gerar(entrada, destino):
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)

        def ler(n):
            return ra.ler_arquivo(f, indice, n)

        hm = ler(BASE)
        saidas = {}
        for nome in PACOTES:
            saidas[nome], n = sem_copias(ler(nome), hm)
            print(nome, "sem", n, "recursos duplicados do Humungossauro:", len(saidas[nome]), "bytes")
    ra.gravar(entrada, destino, indice, saidas, ())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("entrada", "destino"):
        parser.add_argument(arg, type=Path)
    gerar(**vars(parser.parse_args()))
