"""Tira do mod os "golpes do Gigante no Ben": devolve as animações originais do Ben.

Uso: python cd_semplyr.py original.iso jogo_com_mod.iso saida.iso

O mod antigo aumentou o a_plyr.psp (animações do Ben, uma cópia por fase) de 178 KB para 215 KB e
trocou o atk_bn.ddf e o g_wayb.psp. Suspeita (não provada): o jogo tem um limite de animações, e
as dos inimigos, que carregam depois, ficam de fora (pose de T, deslizando sem andar).
Aqui esses arquivos voltam a ser os da ISO original, e o script deixa de registrar os especiais do
Gigante e de mostrar os golpes dele na roda (segurar R como Ben). O resto do mod não muda.
"""
import argparse
from pathlib import Path

import cd_iso
import cd_rath as ra
import cd_scripts as vm

exigir = ra.exigir
NOP2 = vm.NOP * 2


def trechos(corpo):
    """[(posição, 8 bytes novos)]: a chamada que registra cada especial e a leitura do botão da roda."""
    ops = vm.ops_de(corpo)
    saida = []
    for k, (p, op, a, im, _) in enumerate(ops):
        if op == 0x05 and im and im[0] in vm.ESPECIAIS_BEN:
            chamada = next((o for o in ops[k + 1:k + 4] if o[1] == 0x20), None)
            if chamada:                                             # (None = já desligado)
                saida.append((chamada[0], NOP2))
        elif (op == 0x17 and im == (vm.BOTAO_ESPECIAIS,) and a[1] == 18
              and k + 1 < len(ops) and ops[k + 1][1] == 0x1F and ops[k + 1][2][0] == 18):
            saida.append((p, vm.instr(0x01, 18) + vm.NOP))          # "segurando o botão" = nunca
    return saida


def sem_golpes_do_gigante(globais):
    f = ra.funcoes(globais)
    novos, total = {}, 0
    for h, (corpo, n) in f.items():
        mudancas = trechos(corpo)
        if mudancas:
            novo = bytearray(corpo)
            for p, dados in mudancas:
                exigir(len(dados) == 8 and novo[p] in (0x17, 0x20), "Instrução inesperada")
                novo[p:p + 8] = dados
            novos[h] = (bytes(novo), n)
            total += len(mudancas)
    exigir(total, "Esta ISO não tem os golpes do Gigante no Ben (ou já foram tirados)")
    print("trechos desligados:", total, "em", len(novos), "função(ões)")
    return ra.acrescentar(globais, novos)


def gerar(original, entrada, destino):
    with original.open("rb") as o, entrada.open("rb") as f:
        io, im = cd_iso.listar(o), cd_iso.listar(f)
        nomes = [n for n in io if n.endswith("a_plyr.psp")] + [
            n for n in io if n.endswith(("global/scripts/atk_bn.ddf", "global/g_wayb.psp"))]
        exigir(len(nomes) == 11 and all(n in im for n in nomes), "ISO original inesperada")

        def ler(f_, i_, n):
            f_.seek(i_[n][1] * 2048)
            return f_.read(i_[n][2])

        saidas = {n: ler(o, io, n) for n in nomes}
        saidas["scripts/globals.ds"] = sem_golpes_do_gigante(ra.ler_arquivo(f, im, "scripts/globals.ds"))
    ra.gravar(entrada, destino, im, saidas, ())
    print("ISO sem os golpes do Gigante no Ben:", destino)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("original", "entrada", "destino"):
        parser.add_argument(arg, type=Path)
    gerar(**vars(parser.parse_args()))

