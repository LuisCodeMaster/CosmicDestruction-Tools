"""EXPERIMENTO: inicia a fase em um checkpoint (base do seletor de chefes).

Uso: python cd_checkpoint.py entrada.iso saida.iso

O jogo já sabe: o menu da demo da E3 chama world:worldstart(world, fase, checkpoint). O seletor de fases
termina na função 0xa7209dc7 (misscr.ds, chamada por levelselect_exit), que chama worldstart(world, fase)
sem checkpoint. A "Continuar" do menu principal usa o continuegame (frontend.ds), com o mesmo formato.
Estas cópias passam também um número de checkpoint N, que SOBE 1 a cada início de fase (1, 2, 3...) e
volta a 1 ao fechar o jogo. Serve para descobrir, por tentativa, onde cada N cai em cada fase.
"""
import argparse
import zlib
from pathlib import Path

import cd_iso
import cd_rath as ra
import cd_scripts as vm

exigir = ra.exigir
CONTINUEGAME = zlib.crc32(b"continuegame")
CONFIRMAR_FASE = 0xA7209DC7
WORLDSTART = zlib.crc32(b"worldstart")
CHECKPOINT_N = vm.crc("luis_checkpoint_n")


def com_checkpoint(arquivo, funcao):
    """Cópia de `funcao` em que o primeiro worldstart(world, fase) recebe um terceiro argumento N."""
    f = ra.funcoes(arquivo)
    exigir(funcao in f, "função não encontrada")
    corpo, n = f[funcao]
    ops = vm.ops_de(corpo)
    k = min(j for j, o in enumerate(ops) if o[1] == 0x17 and o[3] == (WORLDSTART,))
    chamada = ops[k + 1]
    exigir(chamada[1] == 0x20 and chamada[2][2] == 2, "chamada de worldstart inesperada")
    base = chamada[2][1]                     # registrador do primeiro argumento (world)
    rn, rt = base + 2, base + 3              # N e um auxiliar: livres neste trecho
    exigir(rn not in {o[2][0] for o in ops[:k + 2] if o[1] in (0x07, 0x17, 0x18, 0x03, 0x04, 0x05)}
           and rt not in {o[2][0] for o in ops[:k + 2] if o[1] in (0x07, 0x17, 0x18, 0x03, 0x04, 0x05)},
           "registradores do argumento ocupados")
    pos = chamada[0] // 4
    bloco = vm.montar([
        vm.instr(0x07, rn, 0, 0, CHECKPOINT_N), ("se_nao", rn, "zero"), ("vai", "soma"),
        ("rotulo", "zero"), vm.num(rn, 0),
        ("rotulo", "soma"), vm.num(rt, 1), vm.instr(0x0A, rn, rt, rn), vm.instr(0x08, rn, 0, 0, CHECKPOINT_N),
    ])
    bloco = vm.realocar(b"".join(bloco), pos)
    palavras = len(bloco) // 4
    novo = bytearray(corpo[:pos * 4]) + bloco
    novo += vm.instr(0x20, chamada[2][0], base, 3, chamada[3][0]) + corpo[chamada[0] + 8:]
    # saltos que apontavam para depois do ponto de inserção andam junto
    for p0, op, (a, b, c), imm, _ in ops:
        p = p0 + (palavras * 4 if p0 >= chamada[0] else 0)      # posição da instrução no corpo novo
        if op == 0x1D and (a | b << 8) > pos:
            t = (a | b << 8) + palavras
            novo[p + 1], novo[p + 2] = t & 0xFF, t >> 8
        elif op == 0x1F and (b | c << 8) > pos:
            t = (b | c << 8) + palavras
            novo[p + 2], novo[p + 3] = t & 0xFF, t >> 8
        elif op in (0x1B, 0x1C, 0x1E):
            raise ValueError("instrução de salto desconhecida (0x%02x)" % op)
    return ra.acrescentar(arquivo, {funcao: (bytes(novo), n)})


def gerar(entrada, saida):
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        misscr = ra.ler_arquivo(f, indice, "scripts/misscr.ds")
        frontend = ra.ler_arquivo(f, indice, "scripts/frontend.ds")
    ra.gravar(entrada, saida, indice, {
        "scripts/misscr.ds": com_checkpoint(misscr, CONFIRMAR_FASE),
        "scripts/frontend.ds": com_checkpoint(frontend, CONTINUEGAME),
    }, ())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("entrada", "saida"):
        parser.add_argument(arg, type=Path)
    gerar(**vars(parser.parse_args()))
