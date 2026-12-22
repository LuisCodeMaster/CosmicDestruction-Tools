"""Chama no lugar do Fogo Fátuo e XLR8 no lugar do Macaco-Aranha, sem troca de página.

Uso: python cd_substituir.py chama.ppst xlr8.ppst jogo_com_mod.iso saida.iso

Por que existe: com a segunda página (Ben + R + SELECT), o jogo descarrega e carrega pacotes de
aliens no meio da fase, e depois disso os inimigos ficam sem animação (pose de T, deslizando).
Os testes isolaram isso: pacotes novos sozinhos ou código de páginas sozinho não causam o defeito;
os dois juntos, sim. Aqui os dois personagens novos substituem os modelos dos aliens-base em todos os
g_sf.psp e g_sm.psp (global e fases): nenhum arquivo novo, nenhuma troca em jogo.
O Chama usa os golpes e os sons do Fogo Fátuo; o XLR8, os do Macaco-Aranha.
"""
import argparse
from pathlib import Path

import cd_chama
import cd_iso
import cd_rath as ra
import cd_xlr8

exigir = ra.exigir


def gerar(chama, xlr8, entrada, destino):
    ram_chama, ram_xlr8 = cd_chama.memoria(chama), cd_chama.memoria(xlr8)
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        copias_sf = [n for n in indice if n.endswith("/g_sf.psp")]
        copias_sm = [n for n in indice if n.endswith("/g_sm.psp")]
        exigir(copias_sf and copias_sm, "Pacotes do Fogo Fátuo e do Macaco-Aranha não encontrados")

        def ler(n):
            f.seek(indice[n][1] * 2048)
            return f.read(indice[n][2])

        modelo_sf = ler(copias_sf[0])
        sf = cd_chama.pacote.ler(modelo_sf)
        textura, = cd_chama.struct.unpack_from("<I", dict(sf[4])[sf[22][0][0]], 176)
        cabecalho = dict(sf[0])[textura]                       # cabeçalho de textura 64x128
        novo_sf = cd_chama.montar(modelo_sf, *cd_chama.modelo_chama(ram_chama), nome="chama")
        saidas = {n: novo_sf for n in copias_sf}
        modelo_sm = ler(copias_sm[0])
        novo_sm = cd_chama.montar(modelo_sm, *cd_chama.modelo_xlr8(ram_xlr8), nome="xlr8",
                                  cabecalho=cabecalho, encaixe=cd_xlr8.vestir)
        for n in copias_sm:
            exigir(ler(n) == modelo_sm, "Cópias do g_sm diferentes: " + n)
            saidas[n] = novo_sm
    ra.gravar(entrada, destino, indice, saidas, ())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("chama", "xlr8", "entrada", "destino"):
        parser.add_argument(arg, type=Path)
    gerar(**vars(parser.parse_args()))
