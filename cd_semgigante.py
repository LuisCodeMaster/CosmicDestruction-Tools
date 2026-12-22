"""Tira o "Tartagira + SELECT vira o Gigante" de uma ISO que já tem o mod.

Uso: python cd_semgigante.py jogo_com_mod.iso saida.iso

A sessão do Gigante carrega um modelo à parte, guarda o direcional e deixa o mod "ativo"
até o jogador sair; se algo a interrompe, o mod fica preso nesse estado. Aqui a chamada que
inicia a sessão vira uma instrução vazia: SELECT como Tartagira não faz nada (ele não tem
Ultimate). Nada mais muda. A roda do Ben com os golpes do Gigante (segurar R) continua.
"""
import argparse
from pathlib import Path

import cd_iso
import cd_rath as ra
import cd_scripts as vm

exigir = ra.exigir


def sem_gigante(globais):
    f = ra.funcoes(globais)
    chamada = vm.instr(0x07, 6, 0, 0, vm.F_GIG_ENTRAR) + vm.instr(0x20, 6, 8, 0, 7)
    novos = {h: (corpo.replace(chamada, vm.NOP * (len(chamada) // 4)), n)
             for h, (corpo, n) in f.items() if chamada in corpo}
    exigir(novos, "Esta ISO não tem o Gigante do mod (ou já foi tirado)")
    return ra.acrescentar(globais, novos)


def gerar(entrada, destino):
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        saidas = {"scripts/globals.ds": sem_gigante(ra.ler_arquivo(f, indice, "scripts/globals.ds"))}
    ra.gravar(entrada, destino, indice, saidas, ())
    print("ISO sem o Gigante:", destino)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("entrada", "destino"):
        parser.add_argument(arg, type=Path)
    gerar(**vars(parser.parse_args()))
