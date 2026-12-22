"""Devolve às Ultimates os pacotes originais (sem as animações de interação com o cenário).

Uso: python cd_semultimates.py original.iso jogo_com_mod.iso saida.iso

O mod antigo acrescentou animações (empurrar caixas, beiradas) nos g_ubc/uec/uhm/usf/usm.psp e
alterou 35 das 36 animações do g_uhm. Na cena de Roma em que os inimigos deslizam sem animação
(evento do Humungossauro Supremo) esse é o único pedaço do mod em uso. Aqui os cinco pacotes
voltam a ser os da ISO original. Custo: as Ultimates não têm mais as animações de empurrar caixa
e de beirada (a habilidade fica no script e, sem a animação, não deve ser usada).
"""
import argparse
from pathlib import Path

import cd_iso
import cd_rath as ra

exigir = ra.exigir
PACOTES = ("g_ubc.psp", "g_uec.psp", "g_uhm.psp", "g_usf.psp", "g_usm.psp")


def gerar(original, entrada, destino):
    with original.open("rb") as o, entrada.open("rb") as f:
        io, im = cd_iso.listar(o), cd_iso.listar(f)
        nomes = [n for n in io if n.endswith(PACOTES) and "/global/" in n]
        exigir(len(nomes) == len(PACOTES) and all(n in im for n in nomes), "ISO original inesperada")
        saidas = {}
        for n in nomes:
            o.seek(io[n][1] * 2048)
            saidas[n] = o.read(io[n][2])
    ra.gravar(entrada, destino, im, saidas, ())
    print("ISO com as Ultimates originais:", destino)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("original", "entrada", "destino"):
        parser.add_argument(arg, type=Path)
    gerar(**vars(parser.parse_args()))
