"""EXPERIMENTO: aliens extras na tela do jogo que escolhe os aliens da roda.

Uso: python cd_tela_aliens.py entrada.iso saida.iso [formas...]     (padrão: 18 19 = Rath e Quatro Braços)

A tela (formassignmentselectionscreen_enter, circdisp.ds) troca UM slot da roda: monta a lista
0x4C9C726B com as formas 1..10 que não estão nos outros slots (gformhotkey) e mostra um menu
circular com (10 - 3) opções. O 10 vem da tabela de aliens (campo 0x39A39C8C), que o jogo também usa
para saber o que é Ultimate (11..17); por isso não se mexe nele. Esta cópia acrescenta à lista as
formas pedidas (precisam já ter cadastro em gformdata) e faz o número de opções ser o tamanho real
da lista. A ISO de entrada já precisa ter as formas novas (cd_quatro.py --slots trata o Rath e o
Quatro Braços como aliens comuns).
"""
import argparse
import struct
import zlib
from pathlib import Path

import cd_iso
import cd_rath as ra
import cd_scripts as vm

exigir = ra.exigir
TELA = zlib.crc32(b"formassignmentselectionscreen_enter")
LISTA = 0x4C9C726B
SELECAO = 0x294BA3A8
HOTKEYS = 0x2828F242
ULTIMO_NORMAL = 0x39A39C8C


def inserir(corpo, pos, bloco):
    """Insere `bloco` (palavras) na palavra `pos` e corrige os saltos que apontam para depois dela."""
    n = len(bloco) // 4
    ops = vm.ops_de(corpo)
    novo = bytearray(corpo[:pos * 4] + vm.realocar(bloco, pos) + corpo[pos * 4:])
    for p0, op, (a, b, c), _, _ in ops:
        p = p0 + (n * 4 if p0 >= pos * 4 else 0)
        if op == 0x1D and (a | b << 8) > pos:
            t = (a | b << 8) + n
            novo[p + 1], novo[p + 2] = t & 0xFF, t >> 8
        elif op in (0x1E, 0x1F) and (b | c << 8) > pos:
            t = (b | c << 8) + n
            novo[p + 2], novo[p + 3] = t & 0xFF, t >> 8
        elif op in (0x1B, 0x1C):
            raise ValueError("salto desconhecido")
    return bytes(novo)


def extras(formas):
    """Para cada forma: se não estiver nos outros slots (ou for a do slot atual, r0), entra na lista."""
    itens = []
    for k, forma in enumerate(formas):
        fim, nao_sel = "fim%d" % k, "ns%d" % k
        itens += [vm.num(5, forma), vm.instr(0x02, 28, 1, 0)]
        for slot in (1, 2, 3, 4):
            itens += [vm.instr(0x07, 29, 0, 0, HOTKEYS), vm.num(30, slot), vm.instr(0x18, 29, 30, 16),
                      vm.instr(0x11, 5, 16, 17), vm.instr(0x14, 28, 17, 28)]
        itens += [vm.instr(0x10, 5, 0, 27), vm.instr(0x15, 28, 27, 28), ("se_nao", 28, fim),
                  ("se_nao", 27, nao_sel), vm.instr(0x08, 4, 0, 0, SELECAO), ("rotulo", nao_sel),
                  vm.instr(0x07, 29, 0, 0, LISTA), vm.instr(0x1A, 29, 4, 5),
                  vm.num(29, 1), vm.instr(0x0A, 4, 29, 4), ("rotulo", fim)]
    return b"".join(vm.montar(itens))


def com_extras(circdisp, formas):
    f = ra.funcoes(circdisp)
    exigir(TELA in f, "Tela de escolha dos aliens não encontrada")
    corpo, n = f[TELA]
    ops = vm.ops_de(corpo)
    # fim do laço 1..10: o salto "se acabou, vai para X" (op 0x1E logo depois do op 0x13)
    laco = next(o for o in ops if o[1] == 0x1E)
    saida_laco = laco[2][1] | laco[2][2] << 8
    exigir(corpo[saida_laco * 4:saida_laco * 4 + 1] == b"\x04", "Fim do laço inesperado")
    # número de opções: "r17 = tabela.ultimo_normal; r29 = 3; r18 = r17 - r29" -> "r17 = r4; r29 = 1"
    alvo = [k for k, o in enumerate(ops) if o[1] == 0x17 and o[3] == (ULTIMO_NORMAL,) and o[0] // 4 > saida_laco]
    exigir(len(alvo) == 1, "Contagem das opções não encontrada")
    k = alvo[0]
    exigir(ops[k + 1][1] == 0x03 and ops[k + 2][1] == 0x0B, "Contagem em formato inesperado")
    novo = bytearray(corpo)
    p_tab, p_tres = ops[k][0], ops[k + 1][0]
    novo[p_tab:p_tab + 8] = vm.instr(0x06, 4, ops[k][2][1], 0) + vm.NOP
    novo[p_tres:p_tres + 8] = vm.num(ops[k + 1][2][0], 1)
    novo = inserir(bytes(novo), saida_laco, extras(formas))
    return ra.acrescentar(circdisp, {TELA: (novo, n)})


def gerar(entrada, saida, formas):
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        c = ra.ler_arquivo(f, indice, "scripts/circdisp.ds")
    ra.gravar(entrada, saida, indice, {"scripts/circdisp.ds": com_extras(c, formas)}, ())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path)
    parser.add_argument("saida", type=Path)
    parser.add_argument("formas", type=int, nargs="*", default=[18, 19])
    gerar(**vars(parser.parse_args()))
