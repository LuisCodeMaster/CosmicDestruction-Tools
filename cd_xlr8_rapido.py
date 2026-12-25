"""XLR8 mais rápido: aumenta a velocidade máxima da ficha do Macaco-Aranha (que o XLR8 substitui).

Uso: python cd_xlr8_rapido.py entrada.iso saida.iso [velocidade]      (padrão 10.0; o original é 5.5)

Só vale depois do cd_substituir.py (XLR8 no lugar do Macaco-Aranha). Troca um número no mesmo lugar
do global/scripts/psp.ddf: nenhum registro novo e nenhum código novo (a ficha extra do cd_novos.py era
uma das suspeitas de instabilidade). A velocidade máxima é o float no byte 24 da ficha `person`.
"""
import argparse
import struct
from pathlib import Path

import cd_iso
import cd_rath as ra

exigir = ra.exigir
FICHA_SM = 0xFB8CB989          # ficha "person" do Macaco-Aranha
ORIGINAL = 5.5


def acelerar(psp_ddf, velocidade):
    fichas = ra.registros_ddf(psp_ddf, "<")
    exigir(FICHA_SM in fichas, "Ficha do Macaco-Aranha não encontrada")
    cab, dados = fichas[FICHA_SM]
    exigir(struct.unpack_from("<f", dados, 24)[0] == ORIGINAL, "Ficha do Macaco-Aranha inesperada (já alterada?)")
    # posição exata: percorre os registros na ordem do arquivo
    q = 4
    while q + 24 <= len(psp_ddf):
        h = struct.unpack_from("<I", psp_ddf, q)[0]
        tam = struct.unpack_from("<I", psp_ddf, q + 20)[0]
        if h == FICHA_SM:
            novo = bytearray(psp_ddf)
            struct.pack_into("<f", novo, q + 24 + 24, velocidade)
            return bytes(novo)
        q += 24 + tam
    raise ValueError("ficha não encontrada")


def gerar(entrada, saida, velocidade=10.0):
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        ddf = ra.ler_arquivo(f, indice, "scripts/psp.ddf")
    novo = acelerar(ddf, velocidade)
    exigir(len(novo) == len(ddf), "o tamanho do psp.ddf não pode mudar")
    ra.gravar(entrada, saida, indice, {"scripts/psp.ddf": novo}, ())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path)
    parser.add_argument("saida", type=Path)
    parser.add_argument("velocidade", type=float, nargs="?", default=10.0)
    gerar(**vars(parser.parse_args()))
