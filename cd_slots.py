"""Segunda página da roda: Ben + R + SELECT troca os aliens de cima e da direita por
Quatro Braços e Rath (e volta). Os de baixo e da esquerda ficam como estão.
"""
import struct

import cd_rath as ra
import cd_scripts as vm

PAGINA_A = vm.crc("cd_pagina_cima")       # aliens guardados da página 1
PAGINA_B = vm.crc("cd_pagina_direita")
PRONTA = vm.crc("cd_pagina_pronta")
RATH, QUATRO = 18, 19
CAMPO_HM = 0xe201c289


def g(r, h):
    return vm.instr(0x07, r, 0, 0, h)


def s(r, h):
    return vm.instr(0x08, r, 0, 0, h)


def copia(de, para):
    return vm.instr(0x06, de, para, 0)


def e_novo(dst):
    """rdst = o personagem atual é o Rath ou o Quatro Braços (usa r20..r23)."""
    return [g(20, vm.crc("gcurrentcharacter")), vm.num(21, RATH), vm.instr(0x10, 20, 21, dst),
            vm.num(21, QUATRO), vm.instr(0x10, 20, 21, 23), vm.instr(0x15, dst, 23, dst)]


POSTMISSION = vm.crc("postmission")
UNLOCKED = vm.crc("unlocked")


def liberado(forma, dst, rotulo):
    """rdst = verdadeiro se postmission.unlocked[forma] estiver ligado (os cheats primus e classic ligam 18 e 19).
    Usa r20..r22; `rotulo` evita rótulos repetidos."""
    return [vm.instr(0x01, dst), g(20, POSTMISSION), ("se_nao", 20, rotulo),
            vm.instr(0x17, 20, 21, 0, UNLOCKED), ("se_nao", 21, rotulo),
            vm.num(22, forma), vm.instr(0x18, 21, 22, dst), ("rotulo", rotulo)]


def aplicar(globais, cheats=False):
    """cheats=True: Quatro Braços e Rath só aparecem na roda depois dos cheats classic e primus."""
    f = ra.funcoes(globais)
    ra.exigir(PRONTA not in f, "Os slots novos já foram acrescentados")
    novos = {}

    def com_prefixo(h, itens):
        corpo, n = f[h]
        prefixo = b"".join(vm.montar(itens))
        novos[h] = (prefixo + vm.realocar(corpo, len(prefixo) // 4), n)

    # fim do carregamento (e rede de segurança): solta os botões
    novos[PRONTA] = (b"".join(vm.montar([
        g(1, vm.TRAVA_MOD), ("se_nao", 1, "fim"), vm.instr(0x01, 6), s(6, vm.TRAVA_INPUT),
        s(6, vm.TRAVA_MOD), ("rotulo", "fim"), vm.RETORNA])), 0)

    pagina = []
    for n in range(1, 5):                                    # r11..r14 = aliens da roda
        pagina += [g(20, vm.crc("gformhotkey")), vm.num(21, n), vm.instr(0x18, 20, 21, 22),
                   vm.instr(0x17, 22, 10 + n, 0, vm.crc("formid"))]
    com_prefixo(vm.F_SELECT, [
        g(1, vm.PENDENTE), ("se_nao", 1, "p"), ("vai", "normal"), ("rotulo", "p"),
        g(1, vm.FORMA_ULT), ("se_nao", 1, "e"), ("vai", "normal"), ("rotulo", "e"),
        g(1, vm.R_SEGURO), ("se_nao", 1, "normal"),
        g(20, vm.TABELA_ALIENS), vm.instr(0x20, 20, 21, 0, 22), vm.instr(0x17, 22, 21, 0, vm.crc("ben")),
        g(20, vm.crc("gcurrentcharacter")), vm.instr(0x10, 20, 21, 23), ("se_nao", 23, "normal"),
        *pagina,
        *([vm.num(15, QUATRO), vm.num(16, RATH), vm.instr(0x10, 11, 15, 1), vm.instr(0x10, 12, 16, 2),
           vm.instr(0x15, 1, 2, 1), ("se_nao", 1, "abrindo"), ("vai", "ja_aberta"), ("rotulo", "abrindo"),
           *liberado(QUATRO, 17, "l17"), *liberado(RATH, 18, "l18"), vm.instr(0x15, 17, 18, 17),
           ("se_nao", 17, "nenhum"), ("vai", "ja_aberta"), ("rotulo", "nenhum"), vm.RETORNA,
           ("rotulo", "ja_aberta")] if cheats else []),
        vm.instr(0x02, 6, 1, 0), s(6, vm.TRAVA_INPUT), s(6, vm.TRAVA_MOD),
        vm.num(15, QUATRO), vm.num(16, RATH), vm.instr(0x10, 11, 15, 1),
        *([vm.instr(0x10, 12, 16, 2), vm.instr(0x15, 1, 2, 1)] if cheats else []),
        ("se_nao", 1, "ir"),
        # já está na página 2: volta (com um padrão, caso o jogo tenha sido salvo nela)
        g(15, PAGINA_A), ("se_nao", 15, "pa"), ("vai", "a_ok"), ("rotulo", "pa"),
        vm.instr(0x17, 22, 15, 0, CAMPO_HM), ("rotulo", "a_ok"),
        g(16, PAGINA_B), ("se_nao", 16, "pb"), ("vai", "carrega"), ("rotulo", "pb"),
        vm.instr(0x17, 22, 16, 0, vm.crc("terraspin")), ("vai", "carrega"),
        ("rotulo", "ir"), s(11, PAGINA_A), s(12, PAGINA_B),
        # cada um só entra na roda se o cheat dele já foi digitado; senão o slot continua como estava
        *([*liberado(QUATRO, 17, "m17"), ("se_nao", 17, "sem_fa"), ("vai", "fa_ok"), ("rotulo", "sem_fa"),
           copia(11, 15), ("rotulo", "fa_ok"),
           *liberado(RATH, 18, "m18"), ("se_nao", 18, "sem_ra"), ("vai", "ra_ok"), ("rotulo", "sem_ra"),
           copia(12, 16), ("rotulo", "ra_ok")] if cheats else []),
        ("rotulo", "carrega"),
        g(24, vm.PRECARREGAR), copia(15, 25), copia(16, 26), copia(13, 27), copia(14, 28), g(29, PRONTA),
        vm.instr(0x20, 24, 25, 5, 30),
        g(8, PRONTA), vm.num(9, 8), vm.num(10, 1), g(6, vm.crc("createtimer")),
        vm.instr(0x20, 6, 8, 3, 7),
        vm.RETORNA,
        ("rotulo", "normal"),
    ])

    # SELECT com o Rath ou o Quatro Braços da roda: volta para o Ben (não têm Ultimate)
    novos[vm.crc("cd_pagina_voltou")] = (vm.instr(0x01, 6) + s(6, vm.TRANSF_EM_CURSO) + vm.RETORNA, 0)
    com_prefixo(vm.F_ENTRAR, [
        *e_novo(22), ("se_nao", 22, "outro"),
        g(8, vm.crc("cd_pagina_voltou")), g(6, vm.FUNC_DESTRANSF), vm.instr(0x20, 6, 8, 1, 7),
        vm.RETORNA, ("rotulo", "outro"),
    ])

    # o jogo trata todo número acima de 10 como Ultimate: os dois novos são aliens comuns
    # (menos quando vieram do atalho antigo, que continua como era)
    corpo, n = f[vm.H_UPD]
    ops = vm.ops_de(corpo)
    inicio = next(k for k, o in enumerate(ops) if o[1] == 0x17 and o[3] == (vm.ULTIMO_NORMAL,))
    nega = next(o for o in ops[inicio:inicio + 5] if o[1] == 0x0F)
    pos = nega[0]
    original = corpo[pos:pos + 4]
    cauda = len(corpo) // 4
    volta = pos // 4 + 1
    trecho = b"".join([
        *e_novo(22), g(24, vm.PENDENTE), vm.instr(0x0F, 24, 24, 0), vm.instr(0x14, 22, 24, 22),
        original, vm.instr(0x15, nega[2][1], 22, nega[2][1]),     # instr. "não": (origem, destino)
        vm.instr(0x1D, volta & 0xFF, volta >> 8, 0),
    ])
    salto = vm.instr(0x1D, cauda & 0xFF, cauda >> 8, 0)
    novos[vm.H_UPD] = (corpo[:pos] + salto + corpo[pos + 4:] + trecho, n)
    return ra.acrescentar(globais, novos)
