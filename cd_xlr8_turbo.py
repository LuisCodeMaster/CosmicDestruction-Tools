"""Velocidade do XLR8 (no slot do Macaco-Aranha) e supervelocidade no R + bolinha.

Uso: python cd_xlr8_turbo.py entrada.iso saida.iso
     Só vale numa ISO com o mod das Ultimates (cd_scripts.py: função luis_f_roda) e com o XLR8 do PoE
     (cd_xlr8_poe.py: animação spidermonkey_turbo_run_01). Normalmente é chamado pelo cd_xlr8_poe.py gerar.

O que muda:
  1. psp.ddf, ficha "person" do Macaco-Aranha (0xfb8cb989): velocidade (byte 24) = VELOCIDADE (original 5,5) e
     raio da área de acerto dos golpes (melee.targetradius, byte 728) = RAIO_ALVO (original 1,0).
  2. player.ddf, tabela de animações do Macaco-Aranha (0x0c53101c): entradas de 7 palavras
     (estado, animação, 0, 0, f32 velocidade de referência, f32 mistura, 0). A animação toca na razão
     velocidade real / referência (confere: o pé apoiado do Macaco-Aranha anda 4,56 u/s na corrida, referência
     4,0; 1,52 u/s no andar, referência 1,5; o Gigante tem 10). O XLR8 do PoE dá passos maiores: corrida e
     andar ganham as referências dele (REF_CORRIDA, x ESCALA_ANDAR).
     E uma tabela NOVA (TABELA_TURBO, no fim do arquivo, como as fichas novas do cd_formas_novas.py), igual à
     do Macaco-Aranha, mas com a referência da corrida da supervelocidade (REF_TURBO): a patinada do XLR8 desliza
     mais longe por passada.
  3. globals.ds (a última cópia de uma função é a que vale; as camadas do mod acrescentam cópias no fim):
     - luis_f_roda (chamada a cada quadro com o controle) ganha no começo luis_f_turbo(controle);
     - luis_f_turbo: no XLR8, R + bolinha (só o aperto novo) liga/desliga. Ligada: setspeedfactor(FATOR) a
       cada quadro (como as fases fazem, l_rush.ds) e, só na troca, person:changeanimtable(TABELA_TURBO);
       desligada: fator 1 e a tabela normal. Trocou de personagem: fator 1 (a transformação põe a tabela dele);
     - 0x8a6bfd0f (registra os golpes do Macaco-Aranha a cada transformação) sem o especial 4 (chute do
       macaco), que é o R + bolinha (psp.ddf 0x45bb6cdb: special4 = máscara 0x80000 = bolinha 0x2000 << 6;
       special1 = 0x200000 = quadrado, o mesmo do ataque). Sem isso o chute tocava junto com a supervelocidade.
       E os especiais 1 a 3 sem a melhoria comprada entram no nível 1 (ESPECIAIS_NIVEL1).
"""
import struct
import sys
from pathlib import Path

import cd_iso
import cd_rath as ra
import cd_scripts as vm
from cd_scripts import crc, instr, num

exigir = ra.exigir
F_TURBO = crc("luis_f_turbo")
TURBO = crc("luis_turbo")                   # supervelocidade ligada
BOLINHA_ANTES = crc("luis_bolinha_antes")   # bolinha apertada no quadro anterior (para pegar só o aperto)
FICHA_SM = 0xFB8CB989
VELOCIDADE = 13.0          # o jogo original tem 5,5; o cd_xlr8_rapido.py punha 10 ("ainda lento", 24/12)
FATOR = 2.5                # supervelocidade: 32,5
TABELA_SM = 0x0C53101C
TABELA_TURBO = crc("luis_xlr8_turbo_anims")
# A corrida do XLR8 do PoE é uma PATINADA (os pés quase não saem do chão). Na supervelocidade a mesma animação
# toca com uma referência maior: ele desliza mais longe a cada passada em vez de mexer as pernas mais rápido.
# (A 1ª tentativa, com a corrida da supervelocidade do PoE, Atk_S_Idle, um ciclo de 4 quadros, "bugava".)
CORRIDA_TURBO = crc("spidermonkey_run_01")
ESTADOS_CORRIDA = (0x9, 0xB, 0xC)
REF_CORRIDA = 9.0          # a 13: ciclo de 0,70 s tocado 1,4 vez mais rápido
ESCALA_ANDAR = 1.45        # andar do PoE: 1,78 u/s contra 1,23 do Macaco-Aranha
REF_TURBO = 26.0           # a 32,5: 1,25 vez
GOLPES_SM = 0x8A6BFD0F
CHUTE = (0x2E425505, 0xB74B04BF, 0xC04C3429)   # o especial 4 nos três níveis de melhoria


def g(r, h):
    return instr(0x07, r, 0, 0, h)


def s(r, h):
    return instr(0x08, r, 0, 0, h)


def pessoa(metodo, valor=None, hash_=None):
    """player.person(player):metodo(valor ou hash)   (usa r3, r20..r28, como o escala() do cd_scripts)"""
    h_player = crc("player")
    arg = num(21, valor) if hash_ is None else instr(0x05, 21, 0, 0, hash_)
    return [g(28, h_player), g(25, h_player), instr(0x17, 25, 3, 0, crc("person")),
            instr(0x20, 3, 28, 1, 20), arg, instr(0x17, 20, 22, 0, crc(metodo)),
            instr(0x06, 20, 26, 0), instr(0x06, 21, 27, 0), instr(0x20, 22, 26, 2, 23)]


# (Testes 10 a 12: o fator 2,5 só durante os golpes, por person:isattacking; teste 13: a velocidade de aproximação
# dos golpes, travelSpeed/travelAnimSpeed. Nenhum resolveu.) Teste 14: o XLR8 tem SEMPRE o fator da supervelocidade
# (FATOR_NORMAL) e a velocidade-base da ficha é dividida por ele: a corrida continua a 13, mas por dentro ele fica
# igual ao modo rápido, em que o usuário via os golpes acertando (testes 9 a 13). Supervelocidade: fator x FATOR.
FATOR_NORMAL = 2.5
ATIVO = crc("luis_xlr8_fator")      # o fator do XLR8 está aplicado (para voltar a 1 ao trocar de personagem)


def funcao_turbo(fator=FATOR):
    """Corpo de luis_f_turbo(r0 = controle)."""
    return vm.montar([
        # r10 = o personagem atual é o do slot do Macaco-Aranha (o XLR8)?
        g(30, vm.TABELA_ALIENS), instr(0x20, 30, 31, 0, 11),
        g(12, crc("gcurrentcharacter")), instr(0x17, 11, 17, 0, crc("spidermonkey")), instr(0x10, 12, 17, 10),
        ("se_nao", 10, "outro"),
        instr(0x17, 0, 13, 0, vm.BOTAO_ESPECIAIS),     # r13 = segurando R
        instr(0x17, 0, 14, 0, crc("btn_circle")),      # r14 = bolinha
        g(15, BOLINHA_ANTES), s(14, BOLINHA_ANTES),
        ("se_nao", 13, "aplica"), ("se_nao", 14, "aplica"),
        ("se_nao", 15, "alterna"), ("vai", "aplica"),  # bolinha já estava apertada: não é um aperto novo
        ("rotulo", "alterna"),
        g(16, TURBO), ("se_nao", 16, "liga"),
        instr(0x01, 16), s(16, TURBO), *pessoa("changeanimtable", hash_=TABELA_SM), ("vai", "aplica"),
        ("rotulo", "liga"),
        instr(0x02, 16, 1, 0), s(16, TURBO), *pessoa("changeanimtable", hash_=TABELA_TURBO),
        ("rotulo", "aplica"),                          # a cada quadro: o fator do modo atual
        instr(0x02, 17, 1, 0), s(17, ATIVO),
        g(16, TURBO), ("se_nao", 16, "normal"),
        *pessoa("setspeedfactor", fator * FATOR_NORMAL), vm.RETORNA,
        ("rotulo", "normal"),
        *pessoa("setspeedfactor", FATOR_NORMAL), vm.RETORNA,
        ("rotulo", "outro"),                           # trocou de personagem: fator 1 (uma vez)
        g(16, ATIVO), ("se_nao", 16, "fim"),
        instr(0x01, 16), s(16, TURBO), s(16, ATIVO), *pessoa("setspeedfactor", 1.0),
        ("rotulo", "fim"),
    ])


def sem_chute(corpo):
    """Corpo de 0x8a6bfd0f com as chamadas addstartattack do especial 4 trocadas por NOPs (mesmo tamanho)."""
    ops = vm.ops_de(corpo)
    novo = bytearray(corpo)
    tirados = 0
    for k, o in enumerate(ops):
        if o[1] == 0x05 and o[3] and o[3][0] in CHUTE:
            cham = next(j for j in range(k + 1, min(k + 5, len(ops))) if ops[j][1] == 0x20)
            p = ops[cham][0]
            exigir(ops[cham][2][1] == o[2][0] - 1 and len(ops[cham][3]) == 1, "Chamada do especial inesperada")
            novo[p:p + 8] = vm.NOP * 2
            tirados += 1
    exigir(tirados == len(CHUTE), "Especial 4 do Macaco-Aranha não encontrado")
    return bytes(novo)


# Especiais 1 a 3 no nível 1 (o id do registro do 1º nível no atk_sm.ddf): socos rápidos, tornado (era a fúria) e
# chute (era o tiro de teia). O 0x8a6bfd0f só registra um especial se upgrades.spidermonkey.<0x4c6b3fe3>[n] for
# 0, 1 ou 2 (nível comprado); sem a melhoria, nada: o R + X (tornado) "não fazia nada" no teste 6.
ESPECIAIS_NIVEL1 = {1: 0x5335A140, 2: 0x7818F283, 3: 0x6103C3C2}
CAMPO_NIVEIS = 0x4C6B3FE3


def especiais_sempre(corpo):
    """Instruções acrescentadas no fim de 0x8a6bfd0f: especial sem nível comprado -> registra o nível 1.
    (Os saltos do corpo original que iam para o fim agora caem aqui, o que é o desejado.)"""
    itens = []
    for n, id_ in ESPECIAIS_NIVEL1.items():
        itens += [
            g(30, vm.TABELA_ALIENS), instr(0x20, 30, 31, 0, 5), instr(0x17, 5, 6, 0, crc("spidermonkey")),
            g(12, crc("upgrades")), instr(0x18, 12, 6, 4),            # r4 = upgrades[spidermonkey]
            instr(0x17, 4, 7, 0, CAMPO_NIVEIS), num(12, n), instr(0x18, 7, 12, 8),   # r8 = níveis[n]
            num(12, 0), instr(0x10, 12, 8, 9), num(12, 1), instr(0x10, 12, 8, 10), instr(0x15, 9, 10, 9),
            num(12, 2), instr(0x10, 12, 8, 10), instr(0x15, 9, 10, 9),
            ("se_nao", 9, "registra%d" % n), ("vai", "fim%d" % n),
            ("rotulo", "registra%d" % n),
            g(15, crc("player")), instr(0x05, 16, 0, 0, id_), g(12, crc("player")),
            instr(0x17, 12, 4, 0, crc("addstartattack")), instr(0x20, 4, 15, 2, 5),
            ("rotulo", "fim%d" % n),
        ]
    return bytes(corpo) + vm.realocar(b"".join(vm.montar(itens)), len(corpo) // 4)


def novo_globals(d, fator=FATOR):
    ops, funcs = vm.ler(d)
    exigir(all(f[1] != F_TURBO for f in funcs), "A supervelocidade já está nesta ISO")
    ultima = lambda h: [f for f in funcs if f[1] == h][-1]
    roda = [f for f in funcs if f[1] == vm.F_RODA]
    exigir(roda, "Função do controle do mod (luis_f_roda) não encontrada: falta o mod das Ultimates")
    p, h, npar, fim = roda[-1]
    exigir(npar == 3, "luis_f_roda com parâmetros inesperados")
    corpo = d[p + 16:fim]
    pre = b"".join([g(6, F_TURBO), instr(0x06, 0, 20, 0), instr(0x20, 6, 20, 1, 7)])   # luis_f_turbo(r0)
    pg, _, npg, fg = ultima(GOLPES_SM)
    novas = [(F_TURBO, 1, b"".join(funcao_turbo(fator))),
             (vm.F_RODA, npar, pre + vm.realocar(corpo, len(pre) // 4)),
             (GOLPES_SM, npg, especiais_sempre(sem_chute(d[pg + 16:fg])))]
    saida = bytearray(d)
    for hh, n, c in novas:
        saida += vm.registro(hh, n, c)
    struct.pack_into("<I", saida, 4, struct.unpack_from("<I", d, 4)[0] + len(novas))
    _, funcs2 = vm.ler(bytes(saida))
    exigir([f[1] for f in funcs2[-3:]] == [x[0] for x in novas] and len(funcs2) == len(funcs) + 3,
           "Script inválido depois da troca")
    exigir(saida[:len(d)] == d[:4] + struct.pack("<I", struct.unpack_from("<I", d, 4)[0] + 3) + d[8:],
           "O começo do arquivo mudou")
    return bytes(saida)


# Campos da ficha "person" (tabela de nomes/tipos/posições no EBOOT, 0x3f3b00..: entrada = tipo, posição, ponteiro
# para o nome): speed.max = 24 (o que o cd_xlr8_rapido.py mexia), melee.damagemultiplier = 252,
# melee.targetradius = 728 (1,0 em todos os personagens): o raio da área de acerto dos golpes corpo a corpo.
POS_VELOCIDADE = 24
POS_RAIO_ALVO = 728
RAIO_ALVO = 2.0      # "hit box maior" (pedido do usuário no teste 11: às vezes o golpe não pegava)


def novo_psp_ddf(d, velocidade=VELOCIDADE, raio=RAIO_ALVO):
    q = 4
    while q + 24 <= len(d):
        h, tam = struct.unpack_from("<I", d, q)[0], struct.unpack_from("<I", d, q + 20)[0]
        if h == FICHA_SM:
            antes = struct.unpack_from("<f", d, q + 24 + POS_VELOCIDADE)[0]
            exigir(antes in (5.5, 10.0), "Velocidade do Macaco-Aranha inesperada: %.2f" % antes)
            exigir(struct.unpack_from("<f", d, q + 24 + POS_RAIO_ALVO)[0] == 1.0, "Raio de acerto inesperado")
            novo = bytearray(d)
            # a ficha guarda a velocidade sem o fator, que o luis_f_turbo aplica a cada quadro (FATOR_NORMAL)
            struct.pack_into("<f", novo, q + 24 + POS_VELOCIDADE, velocidade / FATOR_NORMAL)
            struct.pack_into("<f", novo, q + 24 + POS_RAIO_ALVO, raio)
            return bytes(novo)
        q += 24 + tam
    raise ValueError("Ficha do Macaco-Aranha não encontrada no psp.ddf")


def _entradas(dados):
    n = struct.unpack_from("<I", dados, 0)[0]
    exigir(0 < n < 100 and len(dados) >= 4 + 28 * n, "Tabela de animações inesperada")
    return n


def novo_player_ddf(d):
    """Tabela do Macaco-Aranha com as referências do XLR8 (mesmo tamanho) + a tabela da supervelocidade no fim."""
    regs = ra.registros_ddf(d, "<")
    exigir(TABELA_SM in regs and TABELA_TURBO not in regs, "Tabela de animações do Macaco-Aranha inesperada")
    cab, dados = regs[TABELA_SM]
    n = _entradas(dados)
    normal, turbo = bytearray(dados), bytearray(dados)
    corridas = 0
    for k in range(n):
        o = 4 + 28 * k
        estado, anim, _, _, ref, mistura, _ = struct.unpack_from("<IIIIffI", dados, o)
        if anim == crc("spidermonkey_run_01"):
            struct.pack_into("<f", normal, o + 16, REF_CORRIDA)
            if estado in ESTADOS_CORRIDA:
                struct.pack_into("<If", turbo, o + 4, CORRIDA_TURBO, 0.0)
                struct.pack_into("<f", turbo, o + 16, REF_TURBO)
                corridas += 1
        elif anim == crc("spidermonkey_walk_01"):
            struct.pack_into("<f", normal, o + 16, ref * ESCALA_ANDAR)
            struct.pack_into("<f", turbo, o + 16, ref * ESCALA_ANDAR)
    exigir(corridas == len(ESTADOS_CORRIDA), "Estados de corrida inesperados")
    q, saida = 4, bytearray(d)
    while q + 24 <= len(d):
        h, tam = struct.unpack_from("<I", d, q)[0], struct.unpack_from("<I", d, q + 20)[0]
        if h == TABELA_SM:
            saida[q + 24:q + 24 + tam] = normal
        q += 24 + tam
    saida += struct.pack("<6I", TABELA_TURBO, *cab[1:5], len(turbo)) + bytes(turbo)
    exigir(len(ra.registros_ddf(bytes(saida), "<")) == len(regs) + 1, "player.ddf inválido")
    return bytes(saida)


def saidas(f, indice, fator=FATOR, velocidade=VELOCIDADE):
    def nome(fim):
        return next(n for n in indice if n.endswith("global/scripts/" + fim))
    ler = lambda fim: ra.ler_arquivo(f, indice, nome(fim))
    return {nome("globals.ds"): novo_globals(ler("globals.ds"), fator),
            nome("psp.ddf"): novo_psp_ddf(ler("psp.ddf"), velocidade),
            nome("player.ddf"): novo_player_ddf(ler("player.ddf"))}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    entrada, destino = Path(sys.argv[1]), Path(sys.argv[2])
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        novos = saidas(f, indice)
    ra.gravar(entrada, destino, indice, novos, ())
    print("XLR8: velocidade %.1f, supervelocidade x%.1f no R + bolinha -> %s" % (VELOCIDADE, FATOR, destino))
