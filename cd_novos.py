"""Chama e XLR8 na segunda página da roda, sem perder o Fogo Fátuo nem o Macaco-Aranha.

Uso: python cd_novos.py chama.ppst xlr8.ppst jogo_com_mod.iso saida.iso

Ben + R + SELECT: cima = Quatro Braços, direita = Rath, baixo = Chama, esquerda = XLR8.
Na segunda página o Chama é o cadastro do Fogo Fátuo carregando outro corpo (g_ht.psp), e o
XLR8 o do Macaco-Aranha (g_xl.psp). De volta à primeira página, os corpos originais voltam.
A ISO de entrada precisa já ter os slots (cd_quatro.py --slots).
"""
import argparse
from pathlib import Path
import struct

import cd_chama
import cd_iso
import cd_rath as ra
import cd_scripts as vm
import cd_slots
import cd_xlr8

exigir = ra.exigir

# (nome, campo na tabela de personagens, pacote original, pacote novo)
NOVOS = (("chama", 0x90511efe, "g_sf", "g_ht"), ("xlr8", 0x188259c4, "g_sm", "g_xl"))
CARREGA = 0xaac6a726            # carrega os pacotes da roda, depois de descarregar os antigos
ARQUIVO = 0x8a5ef474            # campo "characterfile" do cadastro
VIRAR_SM = 0x91b89ffb           # transformação em Macaco-Aranha
FICHA_SM = 0xfb8cb989           # ficha "person" do Macaco-Aranha no psp.ddf
FICHA_XLR8 = vm.crc("cd_person_xlr8")
VELOCIDADE = 10.0               # a do Macaco-Aranha é 5.5
FICHA = vm.crc("cd_novos_ficha")
ORIGINAL = vm.crc("cd_novos_carrega_original")
PAGINA2 = vm.crc("cd_novos_pagina2")
PAGINA = tuple(vm.crc("cd_novos_pagina%d" % n) for n in range(1, 5))


def g(r, h):
    return vm.instr(0x07, r, 0, 0, h)


def s(r, h):
    return vm.instr(0x08, r, 0, 0, h)


def campo(obj, dst, nome):
    return vm.instr(0x17, obj, dst, 0, nome)


def tabela(dst):
    return [g(20, vm.TABELA_ALIENS), vm.instr(0x20, 20, 21, 0, dst)]


def troca_de_corpos():
    """Antes de carregar: o pacote de cada cadastro é o da página que vai aparecer."""
    def nomes(novo):
        itens = []
        for k, (nome, base, antigo, outro) in enumerate(NOVOS):
            rotulo = "p%d_%d" % (novo, k)
            itens += [campo(2, 3, base), vm.instr(0x18, 1, 3, 4), ("se_nao", 4, rotulo),
                      vm.texto(5, outro if novo else antigo), vm.instr(0x19, 4, 5, 0, ARQUIVO),
                      ("rotulo", rotulo)]
        return itens

    return b"".join(vm.montar([
        g(1, vm.crc("gformdata")), ("se_nao", 1, "carrega"), *tabela(2),
        g(6, PAGINA2), ("se_nao", 6, "primeira"),
        *nomes(1), ("vai", "carrega"),
        ("rotulo", "primeira"), *nomes(0),
        ("rotulo", "carrega"),
        g(6, ORIGINAL), vm.instr(0x20, 6, 8, 0, 7), vm.RETORNA,
    ]))


def repetido(regs):
    """r19 = verdadeiro se dois dos registradores têm o mesmo alien (usa r23)."""
    itens = [vm.instr(0x02, 19, 0, 0)]
    for i, a in enumerate(regs):
        for b in regs[i + 1:]:
            itens += [vm.instr(0x10, a, b, 23), vm.instr(0x14, 23, a, 23), vm.instr(0x15, 19, 23, 19)]
    return itens


def pagina_da_roda():
    """Ben + R + SELECT: troca os quatro aliens da roda."""
    pagina = []
    for n in range(1, 5):                                    # r11..r14 = aliens da roda
        pagina += [g(20, vm.crc("gformhotkey")), vm.num(21, n), vm.instr(0x18, 20, 21, 22),
                   campo(22, 10 + n, vm.crc("formid"))]
    volta = []
    padrao = (cd_slots.CAMPO_HM, vm.crc("terraspin"), NOVOS[0][1], NOVOS[1][1])
    for k in range(4):                                       # r15..r18 = o que volta
        volta += [g(15 + k, PAGINA[k]), ("se_nao", 15 + k, "p%d" % k), ("vai", "ok%d" % k),
                  ("rotulo", "p%d" % k), campo(22, 15 + k, padrao[k]), ("rotulo", "ok%d" % k)]
    padroes = [campo(22, 15 + k, padrao[k]) for k in range(4)]
    return [
        g(1, vm.PENDENTE), ("se_nao", 1, "p"), ("vai", "normal"), ("rotulo", "p"),
        g(1, vm.FORMA_ULT), ("se_nao", 1, "e"), ("vai", "normal"), ("rotulo", "e"),
        g(1, vm.R_SEGURO), ("se_nao", 1, "normal"),
        *tabela(22), campo(22, 21, vm.crc("ben")), g(20, vm.crc("gcurrentcharacter")),
        vm.instr(0x10, 20, 21, 23), ("se_nao", 23, "normal"),
        *pagina,
        vm.instr(0x02, 6, 1, 0), s(6, vm.TRAVA_INPUT), s(6, vm.TRAVA_MOD),
        *tabela(22),
        # roda com um alien repetido (corrompida): recompõe com a padrão, sem guardar nada
        *repetido([11, 12, 13, 14]), ("se_nao", 19, "sem_repetido"),
        *padroes, vm.instr(0x01, 6), s(6, PAGINA2), ("vai", "carrega"),
        ("rotulo", "sem_repetido"),
        vm.num(15, cd_slots.QUATRO), vm.instr(0x10, 11, 15, 1), ("se_nao", 1, "ir"),
        vm.instr(0x01, 6), s(6, PAGINA2), *volta,
        *repetido([15, 16, 17, 18]), ("se_nao", 19, "volta_ok"), *padroes, ("rotulo", "volta_ok"),
        ("vai", "carrega"),
        ("rotulo", "ir"), *[s(11 + k, PAGINA[k]) for k in range(4)],
        vm.instr(0x02, 6, 1, 0), s(6, PAGINA2),
        vm.num(15, cd_slots.QUATRO), vm.num(16, cd_slots.RATH),
        campo(22, 17, NOVOS[0][1]), campo(22, 18, NOVOS[1][1]),
        ("rotulo", "carrega"),
        g(24, vm.PRECARREGAR), *[vm.instr(0x06, 15 + k, 25 + k, 0) for k in range(4)],
        g(29, cd_slots.PRONTA), vm.instr(0x20, 24, 25, 5, 30),
        g(8, cd_slots.PRONTA), vm.num(9, 8), vm.num(10, 1), g(6, vm.crc("createtimer")),
        vm.instr(0x20, 6, 8, 3, 7),
        vm.RETORNA,
        ("rotulo", "normal"),
    ]


def ficha_rapida(psp_ddf):
    """Ficha própria do XLR8: a do Macaco-Aranha, correndo mais."""
    fichas = ra.registros_ddf(psp_ddf, "<")
    exigir(FICHA_XLR8 not in fichas, "A ficha do XLR8 já existe")
    cab, dados = fichas[FICHA_SM]
    exigir(struct.unpack_from("<f", dados, 24)[0] == 5.5, "Ficha do Macaco-Aranha inesperada")
    dados = bytearray(dados)
    struct.pack_into("<f", dados, 24, VELOCIDADE)
    return psp_ddf + struct.pack("<6I", FICHA_XLR8, *cab[1:5], len(dados)) + dados


def virar_com_ficha(corpo):
    """A transformação em Macaco-Aranha passa a usar a ficha da página que está na roda."""
    alvo = [p for p, op, _, i, _ in vm.ops_de(corpo) if op == 0x05 and i and i[0] == FICHA_SM]
    exigir(len(alvo) == 1, "Transformação do Macaco-Aranha diferente")
    p = alvo[0]
    corpo = corpo[:p] + g(corpo[p+1], FICHA) + corpo[p+8:]
    prefixo = b"".join(vm.montar([
        g(6, PAGINA2), ("se_nao", 6, "primeira"),
        vm.instr(0x05, 6, 0, 0, FICHA_XLR8), ("vai", "fim"),
        ("rotulo", "primeira"), vm.instr(0x05, 6, 0, 0, FICHA_SM),
        ("rotulo", "fim"), s(6, FICHA),
    ]))
    return prefixo + vm.realocar(corpo, len(prefixo) // 4)


def sem_pagina_com_ultimate():
    """Ben + R + SELECT com Ultimate do mod em andamento: nada (nem a página antiga abre)."""
    return [
        g(1, vm.ATIVA), g(2, vm.GIGANTE), vm.instr(0x15, 1, 2, 1), ("se_nao", 1, "livre"),
        g(1, vm.R_SEGURO), ("se_nao", 1, "livre"),
        *tabela(22), campo(22, 21, vm.crc("ben")), g(20, vm.crc("gcurrentcharacter")),
        vm.instr(0x10, 20, 21, 23), ("se_nao", 23, "livre"),
        vm.RETORNA,
        ("rotulo", "livre"),
    ]


def so_volta_ao_ben():
    """Segunda página aberta e SELECT com Chama ou XLR8: volta ao Ben, sem Ultimate do mod."""
    return [
        g(1, PAGINA2), ("se_nao", 1, "pagina1"),
        *tabela(22), campo(22, 21, vm.crc("swampfire")), g(20, vm.crc("gcurrentcharacter")),
        vm.instr(0x10, 20, 21, 23),
        campo(22, 21, vm.crc("spidermonkey")), vm.instr(0x10, 20, 21, 24), vm.instr(0x15, 23, 24, 23),
        ("se_nao", 23, "pagina1"),
        g(8, vm.crc("cd_pagina_voltou")), g(6, vm.FUNC_DESTRANSF), vm.instr(0x20, 6, 8, 1, 7),
        vm.RETORNA,
        ("rotulo", "pagina1"),
    ]


def scripts(globais, ficha=False):
    f = ra.funcoes(globais)
    exigir(cd_slots.PRONTA in f and CARREGA in f and ORIGINAL not in f,
           "A ISO precisa ter os slots, e ainda não os personagens novos")
    corpo, n = f[vm.F_SELECT]
    prefixo = b"".join(vm.montar(sem_pagina_com_ultimate() + so_volta_ao_ben() + pagina_da_roda()))
    return ra.acrescentar(globais, {
        ORIGINAL: f[CARREGA],
        CARREGA: (troca_de_corpos(), f[CARREGA][1]),
        **({VIRAR_SM: (virar_com_ficha(f[VIRAR_SM][0]), f[VIRAR_SM][1])} if ficha else {}),
        vm.F_SELECT: (prefixo + vm.realocar(corpo, len(prefixo) // 4), n),
    })


def gerar(chama, xlr8, entrada, destino, com_ficha=False):
    ram_chama, ram_xlr8 = cd_chama.memoria(chama), cd_chama.memoria(xlr8)
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        exigir(ra.PASTA + "g_ht.psp" not in indice, "Esta ISO já tem os personagens novos")

        def ler(nome):
            return ra.ler_arquivo(f, indice, nome)

        psp_ddf = ler("scripts/psp.ddf")
        sf = cd_chama.pacote.ler(ler("g_sf.psp"))            # cabeçalho de textura 64x128
        textura_sf, = struct.unpack_from("<I", dict(sf[4])[sf[22][0][0]], 176)
        cabecalho = dict(sf[0])[textura_sf]
        saidas = {
            "scripts/globals.ds": scripts(ler("scripts/globals.ds"), com_ficha),
            "g_ht.psp": cd_chama.montar(ler("g_sf.psp"), *cd_chama.modelo_chama(ram_chama), nome="chama"),
            "g_xl.psp": cd_chama.montar(ler("g_sm.psp"), *cd_chama.modelo_xlr8(ram_xlr8), nome="xlr8",
                                        cabecalho=cabecalho, encaixe=cd_xlr8.vestir),
        }
    if com_ficha:
        saidas["scripts/psp.ddf"] = ficha_rapida(psp_ddf)
    ra.gravar(entrada, destino, indice, saidas, ("g_ht.psp", "g_xl.psp"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("chama", "xlr8", "entrada", "destino"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--com-ficha", action="store_true",
                        help="XLR8 mais rápido (acrescenta a 21ª ficha no psp.ddf: faz os inimigos travarem)")
    gerar(**vars(parser.parse_args()))

