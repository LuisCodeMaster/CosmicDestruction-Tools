"""SELECT durante os eventos de Ultimate das fases.

A fase preenche FORMA_ULT e, ao virar a Ultimate, trava os botões. Aqui:
- na Ultimate do evento, SELECT volta para o Ben (que pode virar outros aliens);
- em outro alien, SELECT volta para o Ben;
- no alien normal do evento, SELECT vira a Ultimate de novo (para dar para terminar a fase).
"""
import struct

import cd_rath as ra
import cd_scripts as vm

FIM_VOLTA = vm.crc("cd_evento_fim_volta")
DE_NOVO = vm.crc("cd_evento_de_novo")
RELIGAR = vm.crc("cd_evento_religar")
PULOU = vm.crc("cd_romd_pulou_cena")
FIM_LUTA = 0x8d400098        # a fase chama no fim da luta: desfaz a Ultimate e segue em frente
FIM_LUTA_ORIG = vm.crc("cd_fim_luta_original")
CONTINUAR_FASE = 0x7a8c31cc  # loadpreultimateform (em Roma é o que faz a fase continuar)
TRANSFORMAR = 0x577e126c     # o que o direcional chama
DIRECOES = (0x121e04c6, 0xdce586bf, 0xeebfc3e9, 0x8827b4ba)   # cima, direita, baixo, esquerda


def g(r, h):
    return vm.instr(0x07, r, 0, 0, h)


def s(r, h):
    return vm.instr(0x08, r, 0, 0, h)


def sem_evento(rotulo):
    """Pula para o rótulo se não há evento DA FASE nem cena pulada (usa r20..r22)."""
    return [g(20, PULOU), ("se_nao", 20, rotulo + "_q"), ("vai", rotulo + "_s"), ("rotulo", rotulo + "_q"),
            g(20, vm.FORMA_ULT), ("se_nao", 20, rotulo),
            g(21, vm.FORMA_MOD), vm.instr(0x10, 20, 21, 22), ("se_nao", 22, rotulo + "_n"),
            ("vai", rotulo), ("rotulo", rotulo + "_n"),
            g(21, vm.PENDENTE), ("se_nao", 21, rotulo + "_p"), ("vai", rotulo), ("rotulo", rotulo + "_p"),
            ("rotulo", rotulo + "_s")]


def voltar_ben(rotulo_ocupado):
    """Se o jogador não está ocupado, solta a trava e volta a ser Ben (usa r20..r28)."""
    itens = [g(20, vm.TRANSF_EM_CURSO), ("se_nao", 20, "vb_t"), ("vai", rotulo_ocupado), ("rotulo", "vb_t")]
    for k, metodo in enumerate(("isattacking", "isinteracting", "isstruggling")):
        itens += [g(28, vm.crc("player")), g(25, vm.crc("player")),
                  vm.instr(0x17, 25, 3, 0, vm.crc("person")), vm.instr(0x20, 3, 28, 1, 20),
                  vm.instr(0x17, 20, 21, 0, vm.crc(metodo)), vm.instr(0x06, 20, 22, 0),
                  vm.instr(0x20, 21, 22, 1, 23),
                  ("se_nao", 23, "vb%d" % k), ("vai", rotulo_ocupado), ("rotulo", "vb%d" % k)]
    return itens + [vm.instr(0x01, 6), s(6, vm.TRAVA_INPUT),
                    g(8, FIM_VOLTA), g(6, vm.FUNC_DESTRANSF), vm.instr(0x20, 6, 8, 1, 7)]


def personagem_atual(dst):
    """rdst = é o Ben? (usa r20..r22)"""
    return [g(20, vm.TABELA_ALIENS), vm.instr(0x20, 20, 21, 0, 22),
            vm.instr(0x17, 22, 21, 0, vm.crc("ben")), g(20, vm.crc("gcurrentcharacter")),
            vm.instr(0x10, 20, 21, dst)]


def metodo(objeto, nome, *args):
    """objeto:nome(args), usando r28 em diante para a chamada."""
    itens = [g(28, vm.crc(objeto)), g(25, vm.crc(objeto)), vm.instr(0x17, 25, 3, 0, vm.crc(nome))]
    for k, a in enumerate(args):
        itens.append(a(29 + k))
    return itens + [vm.instr(0x20, 3, 28, 1 + len(args), 20)]


def na_ultimate(rotulo_sim):
    """Pula para o rótulo se o personagem atual é uma Ultimate (usa r20..r23)."""
    itens = [g(20, vm.TABELA_ALIENS), vm.instr(0x20, 20, 21, 0, 22), g(21, vm.crc("gcurrentcharacter"))]
    for k, campo in enumerate(vm.IDS_ULTIMATE):
        itens += [vm.instr(0x17, 22, 20, 0, campo), vm.instr(0x10, 21, 20, 23),
                  ("se_nao", 23, "u%d" % k), ("vai", rotulo_sim), ("rotulo", "u%d" % k)]
    return itens


def select_no_evento(controle, saida, so_ultimate=False):
    """SELECT fora do que o mod já trata: Ultimate posta pela fase, botões travados, câmera presa."""
    numero = lambda v: lambda r: vm.num(r, v)
    nao = "se_nao_" + saida
    outro = [("vai", nao)] if so_ultimate else [*sem_evento(nao + "_e"), ("vai", "vale")]
    return [
        ("se_nao", controle, nao), vm.instr(0x17, controle, 20, 0, vm.crc("btn_select")),
        ("se_nao", 20, nao),
        g(20, vm.PENDENTE), ("se_nao", 20, "nao_mod"), ("vai", nao),     # Ultimate do mod: como antes
        ("rotulo", "nao_mod"),
        *na_ultimate("vale"),
        *outro,
        ("rotulo", "vale"),
        # clarão: mostra no teste que o botão chegou até aqui
        *metodo("overlay", "setgloweffect", numero(3), numero(1), numero(0)),
        g(20, vm.MORTO), ("se_nao", 20, "vivo"), ("vai", nao), ("rotulo", "vivo"),
        *metodo("cutscene", "isplaying"), ("se_nao", 20, "sem_cena"), ("vai", nao),
        ("rotulo", "sem_cena"),
        # A troca de alien volta a valer, mesmo com a câmera presa. Só o F_ZONA precisa
        # religar o controle, e um instante depois: nunca de dentro do próprio controle.
        vm.instr(0x01, 6), s(6, vm.ZONA_ATIVA),
        *([g(8, RELIGAR), vm.num(9, 0.1), vm.num(10, 1), g(6, vm.crc("createtimer")),
           vm.instr(0x20, 6, 8, 3, 7)] if controle == 0 and not so_ultimate else []),
        *personagem_atual(23), ("se_nao", 23, "alien"),
        vm.instr(0x01, 6), s(6, vm.TRAVA_INPUT),            # Ben: tela de troca do jogo
        vm.instr(0x01, 8), g(6, vm.F_SELECT), vm.instr(0x20, 6, 8, 1, 7), vm.RETORNA,
        ("rotulo", "alien"),
        g(20, vm.crc("gcurrentcharacter")), g(21, vm.FORMA_ULT), vm.instr(0x10, 20, 21, 22),
        ("se_nao", 22, "voltar"),
        vm.instr(0x01, 6), s(6, vm.TRAVA_INPUT),
        g(6, DE_NOVO), vm.instr(0x20, 6, 8, 0, 7), vm.RETORNA,
        ("rotulo", "voltar"),
        *voltar_ben("ocupado"),
        ("rotulo", "ocupado"), vm.RETORNA,
        ("rotulo", nao + "_e"), ("rotulo", nao),
    ]


def direcional_no_evento():
    """Ben no meio de um evento: se o jogo não deixa transformar, o direcional transforma."""
    itens = [("se_nao", 0, "dir_fim"), *sem_evento("dir_ev"), *personagem_atual(23), ("se_nao", 23, "dir_fim"),
             g(28, vm.crc("player")), g(25, vm.crc("player")),
             vm.instr(0x17, 25, 3, 0, vm.crc("isabletotransform")), vm.instr(0x20, 3, 28, 1, 20),
             ("se_nao", 20, "dir_bloqueado"), ("vai", "dir_fim"), ("rotulo", "dir_bloqueado"),
             g(20, vm.MORTO), ("se_nao", 20, "dir_vivo"), ("vai", "dir_fim"), ("rotulo", "dir_vivo"),
             *metodo("cutscene", "isplaying"), ("se_nao", 20, "dir_sem_cena"), ("vai", "dir_fim"),
             ("rotulo", "dir_sem_cena")]
    for n, campo in enumerate(DIRECOES, 1):
        prox = "dir%d" % n
        itens += [vm.instr(0x17, 0, 20, 0, campo), ("se_nao", 20, prox),
                  g(20, vm.crc("gformhotkey")), vm.num(21, n), vm.instr(0x18, 20, 21, 22),
                  ("se_nao", 22, prox), vm.instr(0x17, 22, 26, 0, vm.crc("formid")), ("se_nao", 26, prox),
                  g(25, TRANSFORMAR), vm.instr(0x20, 25, 26, 1, 27), ("vai", "dir_fim"),
                  ("rotulo", prox)]
    return itens + [("rotulo", "dir_ev"), ("rotulo", "dir_fim")]


def depois(funcao, segundos):
    """createtimer(funcao, segundos, 1)"""
    return [g(8, funcao), vm.num(9, segundos), vm.num(10, 1), g(6, vm.crc("createtimer")),
            vm.instr(0x20, 6, 8, 3, 7)]


def aplicar(globais):
    f = ra.funcoes(globais)
    novos = {}

    def com_prefixo(h, itens, npar=None):
        corpo, n = f[h]
        prefixo = b"".join(vm.montar(itens))
        novos[h] = (prefixo + vm.realocar(corpo, len(prefixo) // 4), n if npar is None else npar)

    def com_prefixo_de_novo(h, itens):
        corpo, n = novos[h]
        prefixo = b"".join(vm.montar(itens))
        novos[h] = (prefixo + vm.realocar(corpo, len(prefixo) // 4), n)

    novos[FIM_VOLTA] = (vm.instr(0x01, 6) + s(6, vm.TRANSF_EM_CURSO) + s(6, vm.TRAVA_INPUT)
                        + vm.RETORNA, 0)

    novos[RELIGAR] = (b"".join(vm.montar(
        metodo("inputmgr", "setinputcb", lambda r: vm.num(r, 1), lambda r: g(r, vm.H_UPD)))) + vm.RETORNA, 0)
    # o alien do evento volta a ser a Ultimate que a fase carregou
    novos[DE_NOVO] = (b"".join(vm.chamar0(vm.crc("switch_to_ultimate"))) + vm.RETORNA, 0)

    # botões travados pela fase: F_QUADRO(motivo, controle) passa a olhar o SELECT
    com_prefixo(vm.F_QUADRO, select_no_evento(1, "original"), npar=2)
    # câmera presa em trilho (arenas de chefe): o controle vira F_ZONA
    com_prefixo(vm.F_ZONA, select_no_evento(0, "original"))

    # na Ultimate posta pela fase o botão passa pela roda (nada travado)
    com_prefixo(vm.F_RODA, select_no_evento(0, "original", so_ultimate=True))

    com_prefixo_de_novo(vm.F_RODA, direcional_no_evento())

    # cena pulada: no fim da luta não há Ultimate para desfazer, só a fase para continuar
    ra.exigir(FIM_LUTA in f, "Fim da luta não encontrado")
    novos[FIM_LUTA_ORIG] = f[FIM_LUTA]
    novos[FIM_LUTA] = (b"".join(vm.montar([
        g(1, PULOU), ("se_nao", 1, "normal"), vm.instr(0x01, 6), s(6, PULOU),
        *vm.chamar0(CONTINUAR_FASE), vm.RETORNA,
        ("rotulo", "normal"), *vm.chamar0(FIM_LUTA_ORIG), vm.RETORNA])), f[FIM_LUTA][1])

    # SELECT num alien durante o evento (F_SELECT -> F_ENTRAR)
    com_prefixo(vm.F_ENTRAR, [
        *sem_evento("normal"),
        g(20, vm.crc("gcurrentcharacter")), g(21, vm.FORMA_ULT), vm.instr(0x10, 20, 21, 22),
        ("se_nao", 22, "outro"),
        g(6, DE_NOVO), vm.instr(0x20, 6, 8, 0, 7), vm.RETORNA,       # alien do evento: Ultimate
        ("rotulo", "outro"),
        *voltar_ben("fim"),
        ("rotulo", "fim"), vm.RETORNA,
        ("rotulo", "normal"),
    ])

    # switch_form_update: passa também o controle (r0) para F_QUADRO
    corpo, n = f[vm.H_UPD]
    antes = g(16, vm.F_QUADRO) + vm.instr(0x20, 16, 14, 1, 17)
    ra.exigir(corpo.count(antes) == 1, "switch_form_update sem a saída do mod")
    novos[vm.H_UPD] = (corpo.replace(antes, vm.instr(0x06, 0, 15, 0) + g(16, vm.F_QUADRO)
                                     + vm.instr(0x20, 16, 14, 2, 17)), n)
    return ra.acrescentar(globais, novos)


# ---------- cena do Humungossauro Supremo em Roma ----------

CENA = 0x11152a3b            # l_romd.ds: começa a cena da Ultimate na luta do Vulkanus
CENA_ORIG = vm.crc("cd_romd_cena_original")
HUMUNGOSSAURO = 0xe201c289


FIM_CENA = 0x66d364a3        # golpe final da luta: usa a Ultimate e derruba o jogo sem ela
FIM_ORIG = vm.crc("cd_romd_final_original")
FIM_ARG = vm.crc("cd_romd_final_argumento")
FIM_VIRAR_HM = vm.crc("cd_romd_final_virar")
FIM_ULT = vm.crc("cd_romd_final_ultimate")
FIM_SEGUIR = vm.crc("cd_romd_final_seguir")
CAMPO_ULT_HM = 0x0aa213a1


def romd(fase):
    """Com outro alien, a cena inicial não acontece e a luta segue livre. No golpe final, que só
    existe para a Ultimate, o jogador vira o Humungossauro Supremo antes."""
    f = ra.funcoes(fase)
    ra.exigir(CENA in f and FIM_CENA in f and CENA_ORIG not in f, "l_romd.ds diferente do esperado")
    npar = f[FIM_CENA][1]
    ra.exigir(npar <= 1, "Golpe final com argumentos inesperados")

    def id_de(campo, dst):
        return [g(20, vm.TABELA_ALIENS), vm.instr(0x20, 20, 21, 0, 22), vm.instr(0x17, 22, dst, 0, campo)]

    def atual_e(campo, dst):
        return [*id_de(campo, 23), g(24, vm.crc("gcurrentcharacter")), vm.instr(0x10, 23, 24, dst)]

    def original():
        return [g(8, FIM_ARG), g(6, FIM_ORIG), vm.instr(0x20, 6, 8, npar, 7), vm.RETORNA]

    cena = vm.montar([
        *atual_e(HUMUNGOSSAURO, 25), ("se_nao", 25, "nao_hm"), ("vai", "cena"), ("rotulo", "nao_hm"),
        *atual_e(vm.crc("ben"), 25), ("se_nao", 25, "pular"),
        ("rotulo", "cena"),
        vm.instr(0x01, 6), s(6, PULOU), *vm.chamar0(CENA_ORIG), vm.RETORNA,
        ("rotulo", "pular"),
        vm.instr(0x02, 6, 1, 0), s(6, PULOU),
        vm.RETORNA,                     # nada mais: mexer no controle aqui derruba o jogo
    ])
    final = vm.montar([
        *([s(0, FIM_ARG)] if npar else [vm.instr(0x01, 6), s(6, FIM_ARG)]),
        vm.instr(0x01, 6), s(6, PULOU),
        *atual_e(CAMPO_ULT_HM, 25), ("se_nao", 25, "preparar"), *original(),
        ("rotulo", "preparar"),
        g(20, vm.FORMA_ULT), ("se_nao", 20, "carregar"),             # cena inicial pulada
        *atual_e(HUMUNGOSSAURO, 25), ("se_nao", 25, "outro"), ("vai", "esperar"),
        ("rotulo", "outro"),
        *atual_e(vm.crc("ben"), 25), ("se_nao", 25, "alien"),
        *vm.chamar0(FIM_VIRAR_HM), ("vai", "esperar"),
        ("rotulo", "alien"),
        g(8, FIM_VIRAR_HM), g(6, vm.VOLTAR_BEN), vm.instr(0x20, 6, 8, 1, 7), ("vai", "esperar"),
        ("rotulo", "carregar"),
        *vm.chamar0(CENA_ORIG),                                      # o mesmo preparo do jogo
        ("rotulo", "esperar"),
        *depois(FIM_ULT, 3), vm.RETORNA,
    ])
    virar = vm.montar([
        vm.instr(0x01, 6), s(6, vm.TRANSF_EM_CURSO),
        *id_de(HUMUNGOSSAURO, 8), g(6, vm.VIRAR_ALIEN), vm.instr(0x20, 6, 8, 1, 7), vm.RETORNA,
    ])
    ult = vm.montar([
        *id_de(HUMUNGOSSAURO, 8), s(8, vm.FORMA_ULT),
        *atual_e(CAMPO_ULT_HM, 25), ("se_nao", 25, "virar"), ("vai", "segue"), ("rotulo", "virar"),
        *vm.chamar0(vm.crc("switch_to_ultimate")),
        ("rotulo", "segue"), *depois(FIM_SEGUIR, 2), vm.RETORNA,
    ])
    return ra.acrescentar(fase, {
        CENA_ORIG: f[CENA], CENA: (b"".join(cena), f[CENA][1]),
        FIM_ORIG: f[FIM_CENA], FIM_CENA: (b"".join(final), npar),
        FIM_VIRAR_HM: (b"".join(virar), 0), FIM_ULT: (b"".join(ult), 0),
        FIM_SEGUIR: (b"".join(original()), 0),
    })
