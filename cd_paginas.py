"""Rath e Quatro Braços na roda, trocando só os dois primeiros slots e SEM descarregar nada.

Uso (depois de cd_quatro.py --slots e cd_semgigante.py): python cd_paginas.py entrada.iso saida.iso

Por que existe: a troca de página antiga (cd_slots.py / cd_novos.py) descarregava os quatro aliens da roda e
carregava outros no meio da fase, e depois disso os inimigos ficavam sem animação. Aqui:
- 1ª vez que você aperta Ben + R + SELECT na fase: carrega só os pacotes do Quatro Braços e do Rath
  (rotina de carga do jogo, sem a de descarga), enquanto os aliens originais continuam carregados;
- depois disso, cada Ben + R + SELECT só troca QUEM APARECE nos slots 1 e 2 (nada carrega ou descarrega);
- ao fim da fase, a roda volta ao normal (o jogo descarrega só os da roda; ver docs/pendencias.md).
Slot 1 = Quatro Braços, slot 2 = Rath; os slots 3 e 4 não mudam.
"""
import argparse
from pathlib import Path

import cd_alienx
import cd_iso
import cd_rath as ra
import cd_scripts as vm
import cd_slots

exigir = ra.exigir

CARREGA = 0xaac6a726          # rotina do jogo que carrega os aliens da lista (sem descarregar antes)
LISTA = 0xc0e4d100            # lista dos 4 aliens a carregar
CALLBACK = 0xc26104d1         # chamado quando terminar de carregar
FIM_DA_FASE = 0x8cebc0f5      # global_mission_unload
GUARDA_DA_RODA = 0x9a9fabac   # começo de um evento de Ultimate: guarda a roda e procura o slot do alien do evento
QUATRO, RATH = cd_slots.QUATRO, cd_slots.RATH
ATIVA2 = vm.crc("cd_pg_ativa")          # slots 1 e 2 mostrando Quatro Braços e Rath
CARREGADA = vm.crc("cd_pg_carregada")   # pacotes do Quatro Braços e do Rath já carregados nesta fase
GUARDA = [vm.crc("cd_pg_guarda%d" % n) for n in range(1, 5)]    # formids da roda antes de trocar
CAMPO_PADRAO = (cd_slots.CAMPO_HM, vm.crc("terraspin"))         # se a guarda se perdeu


def g(r, h):
    return vm.instr(0x07, r, 0, 0, h)


def s(r, h):
    return vm.instr(0x08, r, 0, 0, h)


def campo(obj, dst, nome):
    return vm.instr(0x17, obj, dst, 0, nome)


def poe(obj, valor, nome):
    return vm.instr(0x19, obj, valor, 0, nome)


def tabela(dst):
    return [g(20, vm.TABELA_ALIENS), vm.instr(0x20, 20, 21, 0, dst)]


def slot(n, dst):
    """rdst = gformhotkey[n] (usa r20, r21)."""
    return [g(20, vm.crc("gformhotkey")), vm.num(21, n), vm.instr(0x18, 20, 21, dst)]


def trocar_slot(n, reg):
    """gformhotkey[n].formid = reg (usa r20..r22)."""
    return [*slot(n, 22), poe(22, reg, vm.crc("formid"))]


def prefixo_select():
    pagina = []
    for n in range(1, 5):                                    # r11..r14 = aliens da roda
        pagina += [*slot(n, 22), campo(22, 10 + n, vm.crc("formid"))]
    return [
        g(1, vm.PENDENTE), ("se_nao", 1, "p"), ("vai", "normal"), ("rotulo", "p"),
        g(1, vm.FORMA_ULT), ("se_nao", 1, "e"), ("vai", "normal"), ("rotulo", "e"),
        g(1, vm.R_SEGURO), ("se_nao", 1, "normal"),
        *tabela(22), campo(22, 21, vm.crc("ben")), g(20, vm.crc("gcurrentcharacter")),
        vm.instr(0x10, 20, 21, 23), ("se_nao", 23, "normal"),
        # com Ultimate do mod em andamento: nada (nem a página antiga abre)
        g(1, vm.ATIVA), g(2, vm.GIGANTE), vm.instr(0x15, 1, 2, 1), ("se_nao", 1, "livre"), vm.RETORNA,
        ("rotulo", "livre"),
        g(1, vm.TRAVA_INPUT), ("se_nao", 1, "sem_trava"), vm.RETORNA, ("rotulo", "sem_trava"),
        *pagina,
        vm.num(15, QUATRO), vm.num(16, RATH), vm.instr(0x10, 11, 15, 1), ("se_nao", 1, "ir"),
        # --- página 2 aberta: volta os aliens guardados (só muda quem aparece) ---
        *tabela(22),
        g(17, GUARDA[0]), ("se_nao", 17, "g1"), ("vai", "ok1"), ("rotulo", "g1"),
        campo(22, 17, CAMPO_PADRAO[0]), ("rotulo", "ok1"),
        g(18, GUARDA[1]), ("se_nao", 18, "g2"), ("vai", "ok2"), ("rotulo", "g2"),
        campo(22, 18, CAMPO_PADRAO[1]), ("rotulo", "ok2"),
        vm.instr(0x10, 17, 18, 19), ("se_nao", 19, "distintos"),     # guarda repetida: usa o padrão
        *tabela(22), campo(22, 17, CAMPO_PADRAO[0]), campo(22, 18, CAMPO_PADRAO[1]),
        ("rotulo", "distintos"),
        *trocar_slot(1, 17), *trocar_slot(2, 18),
        vm.instr(0x01, 6), s(6, ATIVA2),
        vm.RETORNA,
        # --- página 1: guarda os dois primeiros e mostra Quatro Braços e Rath ---
        ("rotulo", "ir"),
        ("se_nao", 11, "nada"), ("se_nao", 12, "nada"),            # roda incompleta: não troca
        vm.instr(0x10, 11, 12, 19), ("se_nao", 19, "nao_igual"), ("vai", "nada"), ("rotulo", "nao_igual"),
        *[s(11 + k, GUARDA[k]) for k in range(4)],
        vm.instr(0x02, 6, 1, 0), s(6, ATIVA2),
        g(1, CARREGADA), ("se_nao", 1, "carregar"),
        *trocar_slot(1, 15), *trocar_slot(2, 16),                  # já carregados: só troca
        vm.RETORNA,
        ("rotulo", "carregar"),
        vm.instr(0x02, 6, 1, 0), s(6, CARREGADA), s(6, vm.TRAVA_INPUT), s(6, vm.TRAVA_MOD),
        # lista [Quatro Braços, Rath, nil, nil] -> a rotina de carga mexe só nos dois primeiros
        vm.instr(0x16, 5, 0, 0), s(5, LISTA),
        g(6, LISTA), vm.num(7, 1), vm.instr(0x1a, 6, 7, 15),
        g(6, LISTA), vm.num(7, 2), vm.instr(0x1a, 6, 7, 16),
        g(6, LISTA), vm.num(7, 3), vm.instr(0x01, 17), vm.instr(0x1a, 6, 7, 17),
        g(6, LISTA), vm.num(7, 4), vm.instr(0x01, 18), vm.instr(0x1a, 6, 7, 18),
        g(24, cd_slots.PRONTA), s(24, CALLBACK),
        g(6, CARREGA), vm.instr(0x20, 6, 8, 0, 7),
        # a rotina de carga limpou os slots 3 e 4: devolve os que estavam
        g(13, GUARDA[2]), g(14, GUARDA[3]), *trocar_slot(3, 13), *trocar_slot(4, 14),
        # rede de segurança: se o aviso de fim de carga não vier, solta os botões em 8 s
        g(8, cd_slots.PRONTA), vm.num(9, 8), vm.num(10, 1), g(6, vm.crc("createtimer")),
        vm.instr(0x20, 6, 8, 3, 7),
        vm.RETORNA,
        ("rotulo", "nada"), vm.RETORNA,
        ("rotulo", "normal"),
    ]


def fechar_pagina():
    """Antes de um evento de Ultimate: se a página 2 está aberta, devolve os slots 1 e 2 ao normal.

    O evento procura na roda o slot do alien dele (Humungossauro, no caso de Roma). Se a página 2 o escondeu,
    o jogo não acha o slot e o evento nunca termina (o Ben fica preso na Ultimate)."""
    volta = [g(17, GUARDA[0]), g(18, GUARDA[1]), ("se_nao", 17, "fim"), ("se_nao", 18, "fim"),
             *trocar_slot(1, 17), *trocar_slot(2, 18), ("rotulo", "fim")]
    return [g(1, ATIVA2), ("se_nao", 1, "fora"), *volta, vm.instr(0x01, 6), s(6, ATIVA2), ("rotulo", "fora")]


def limpar_fim_da_fase():
    """Ao fim da fase: se a página 2 estiver aberta, a roda volta ao normal antes de o jogo descarregar."""
    volta = [g(17, GUARDA[0]), g(18, GUARDA[1]), ("se_nao", 17, "fim"), ("se_nao", 18, "fim"),
             *trocar_slot(1, 17), *trocar_slot(2, 18), ("rotulo", "fim")]
    return [g(1, ATIVA2), ("se_nao", 1, "limpa"), *volta, ("rotulo", "limpa"),
            vm.instr(0x01, 6), s(6, ATIVA2), s(6, CARREGADA), *[s(6, x) for x in GUARDA]]


def prefixo_bloqueio():
    """Só impede a página antiga (cd_slots) de abrir: Ben + R + SELECT não faz nada. Para diagnóstico."""
    return [
        g(1, vm.PENDENTE), ("se_nao", 1, "p"), ("vai", "normal"), ("rotulo", "p"),
        g(1, vm.FORMA_ULT), ("se_nao", 1, "e"), ("vai", "normal"), ("rotulo", "e"),
        g(1, vm.R_SEGURO), ("se_nao", 1, "normal"),
        *tabela(22), campo(22, 21, vm.crc("ben")), g(20, vm.crc("gcurrentcharacter")),
        vm.instr(0x10, 20, 21, 23), ("se_nao", 23, "normal"),
        vm.RETORNA,
        ("rotulo", "normal"),
    ]


def scripts(globais, so_bloquear=False):
    f = ra.funcoes(globais)
    exigir(cd_slots.PRONTA in f and CARREGA in f and FIM_DA_FASE in f and GUARDA_DA_RODA in f and ATIVA2 not in f,
           "A ISO precisa ter os slots (cd_quatro --slots) e ainda não esta troca")
    corpo, n = f[vm.F_SELECT]
    prefixo = b"".join(vm.montar(prefixo_bloqueio() if so_bloquear else prefixo_select()))
    novos = {vm.F_SELECT: (prefixo + vm.realocar(corpo, len(prefixo) // 4), n)}
    if not so_bloquear:
        novos.update(cd_alienx.embrulhar(f, FIM_DA_FASE, limpar_fim_da_fase(), "paginas"))
        novos.update(cd_alienx.embrulhar(f, GUARDA_DA_RODA, fechar_pagina(), "evento"))
    return ra.acrescentar(globais, novos)


def gerar(entrada, destino, so_bloquear=False):
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        saidas = {"scripts/globals.ds": scripts(ra.ler_arquivo(f, indice, "scripts/globals.ds"), so_bloquear)}
    ra.gravar(entrada, destino, indice, saidas, ())
    print("ISO com a troca sem descarregar:", destino)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("entrada", "destino"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--so-bloquear", action="store_true",
                        help="diagnóstico: Ben + R + SELECT não faz nada (nenhuma troca de roda)")
    gerar(**vars(parser.parse_args()))

