"""XLR8 do Ben 10: Protector of Earth com o PRÓPRIO esqueleto e as PRÓPRIAS animações, no lugar do Macaco-Aranha.

Uso:
  python cd_xlr8_poe.py conferir poe.iso cosmic.iso          confere esqueleto e animações (sem gerar ISO)
  python cd_xlr8_poe.py gerar poe.iso iso_com_mod.iso saida.iso   troca as cópias do g_sm.psp pelo XLR8 do PoE
                                                                  (e põe a supervelocidade, cd_xlr8_turbo.py)

De onde vem cada coisa (detalhes em docs/pendencias.md e protector_of_earth/docs/formatos.md):
  - PoE, 99_95.r4s: esqueleto 0x1D0010 (35 ossos; as matrizes depois dos ossos são a INVERSA da pose de
    ligação), 57 animações (quatérnio (w, x, y, z), mundo = pai x local), modelo "M_mask" com os pesos
    originais (paletas de ossos no objeto 0x623a54 logo antes do modelo).
  - Cosmic: o quatérnio guardado é o CONJUGADO da rotação (mesma composição pai x local); o jogo calcula os
    ossos em ordem, então o pai tem de vir antes do filho. As animações são achadas por
    crc32("spidermonkey_" + nome) e apontam para os ossos pelo NÚMERO do osso.
Conversão: os ossos são reordenados (pai antes do filho), o personagem é girado (GIRO) e escalado para a altura
do Macaco-Aranha; os ossos equivalentes recebem os números do Macaco-Aranha. O número do osso é o índice na
tabela de nomes do EBOOT (0x3d3868: unknown, head, neck, ..., pelvis = 31, ..., tail4 = 115).
Golpes: o tempo de cada movimento do PoE é refeito para o impacto (eventos Impact_* do PoE) cair no quadro do
acerto do Macaco-Aranha, e a volta à guarda (_out) é o resto do mesmo movimento (TEMPOS, VOLTAS, CORRIDAS).
"""
import bisect
import math
import struct
import sys
import zlib

import cd_anim_cosmic as ac
import cd_poe

ESQUELETO_POE = 0x1D0010
QUADROS_POR_SEGUNDO = 30.0
# A matriz da raiz ("Scene Root") do PoE é um ESPELHO (troca Y e Z, determinante -1): ela só existe na pose de
# ligação, onde a malha está guardada com Y para cima. Os ossos e as animações do PoE vivem no espaço do
# esqueleto: Z para cima, XLR8 olhando para -Y. Para o Cosmic (Y para cima, olhando para +Z): -90 graus em X.
GIRO = (math.sqrt(0.5), -math.sqrt(0.5), 0.0, 0.0)   # (w, x, y, z)


def espelho(v):
    """Pose de ligação do PoE (malha) -> espaço do esqueleto do PoE (desfaz a troca de Y e Z da raiz)."""
    return (v[0], v[2], v[1])

# osso do PoE -> número do osso equivalente no Macaco-Aranha (os demais ganham números livres)
NUMEROS = {
    "Scene Root": 0, "D_ROOT": 31, "D_spine1": 32, "D_spine2": 33, "D_neck": 2, "D_head": 1, "M_mask": 182,
    "D_L_clavicle": 37, "D_L_uparm": 38, "D_L_4arm": 39, "D_L_hand": 40,
    "D_R_clavicle": 56, "D_R_uparm": 57, "D_R_4arm": 58, "D_R_hand": 59,
    "BoneLClaw1": 41, "BoneLClaw2": 44, "BoneLClaw3": 47, "BoneRClaw1": 60, "BoneRClaw2": 63, "BoneRClaw3": 66,
    "D_L_thigh": 75, "D_L_calf": 76, "D_L_horselink": 77, "D_L_foot": 78,
    "D_R_thigh": 93, "D_R_calf": 94, "D_R_horselink": 95, "D_R_foot": 96,
    "D_tail1": 112, "D_tail2": 113, "D_tail3": 114,
}


def exigir(cond, motivo):
    if not cond:
        raise ValueError(motivo)


# ---------- álgebra (só biblioteca padrão) ----------

def qmul(a, b):
    return cd_poe.qmul(a, b)


def qrot(q, v):
    return cd_poe.qrot(q, v)


def conj(q):
    return (q[0], -q[1], -q[2], -q[3])


def qnorm(q):
    n = math.sqrt(sum(x * x for x in q)) or 1.0
    return tuple(x / n for x in q)


def mat_q(R):
    """Quatérnio (w, x, y, z) de uma matriz de rotação no padrão coluna (v' = R v)."""
    t = R[0][0] + R[1][1] + R[2][2]
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = (0.25 * s, (R[2][1] - R[1][2]) / s, (R[0][2] - R[2][0]) / s, (R[1][0] - R[0][1]) / s)
    elif R[0][0] > R[1][1] and R[0][0] > R[2][2]:
        s = math.sqrt(1 + R[0][0] - R[1][1] - R[2][2]) * 2
        q = ((R[2][1] - R[1][2]) / s, 0.25 * s, (R[0][1] + R[1][0]) / s, (R[0][2] + R[2][0]) / s)
    elif R[1][1] > R[2][2]:
        s = math.sqrt(1 + R[1][1] - R[0][0] - R[2][2]) * 2
        q = ((R[0][2] - R[2][0]) / s, (R[0][1] + R[1][0]) / s, 0.25 * s, (R[1][2] + R[2][1]) / s)
    else:
        s = math.sqrt(1 + R[2][2] - R[0][0] - R[1][1]) * 2
        q = ((R[1][0] - R[0][1]) / s, (R[0][2] + R[2][0]) / s, (R[1][2] + R[2][1]) / s, 0.25 * s)
    return qnorm(q)


def inversa_rigida(M):
    """Inversa de uma matriz 4x4 de vetor-linha (v' = v M) com rotação pura + translação."""
    R = [[M[i][j] for j in range(3)] for i in range(3)]
    t = M[3][:3]
    Rt = [[R[j][i] for j in range(3)] for i in range(3)]
    ti = [-sum(t[k] * Rt[k][j] for k in range(3)) for j in range(3)]
    return [Rt[0] + [0.0], Rt[1] + [0.0], Rt[2] + [0.0], ti + [1.0]]


def mult(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


# ---------- leitura do PoE ----------

def esqueleto_poe(b):
    """[{nome, pai, q (repouso local, w x y z), t (repouso local)}] na ordem do PoE + mundo de ligação."""
    D = cd_poe.Dados(b)
    sk = D.esqueleto(ESQUELETO_POE)
    n = len(sk)
    exigir(n == 35, "Esqueleto do XLR8 não encontrado")
    mats = ESQUELETO_POE + 64 * n
    inv = [[list(struct.unpack_from("<4f", b, mats + 64 * k + 16 * i)) for i in range(4)] for k in range(n)]
    W = [inversa_rigida(m) for m in inv]                  # pose de ligação no mundo (vetor-linha)
    ossos = []
    for k, o in enumerate(sk):
        pai = o["pai"] if o["pai"] != k and o["pai"] < n else None
        if pai is None:
            L = W[k]
        else:
            L = mult(W[k], inversa_rigida(W[pai]))
        R = [[L[j][i] for j in range(3)] for i in range(3)]    # vetor-linha -> padrão coluna
        # a raiz é o espelho (sem quatérnio possível): no espaço do esqueleto ela é a identidade
        q = (1.0, 0.0, 0.0, 0.0) if pai is None else mat_q(R)
        ossos.append(dict(nome=o["nome"], pai=pai, q=q, t=tuple(L[3][:3]) if pai is not None else (0.0, 0.0, 0.0)))
        exigir(max(abs(a - c) for a, c in zip(L[3][:3], o["pos"])) < 1e-4 or pai is None,
               "Pose de ligação não confere com a posição local do osso %s" % o["nome"])
    return ossos, [espelho(tuple(w[3][:3])) for w in W]     # posições de ligação no espaço do esqueleto


def animacoes_poe(b):
    """{nome: (duração, [quadro (s)], [(rot {osso: q}, pos {osso: t})])} das 57 animações do XLR8."""
    D = cd_poe.Dados(b)
    saida = {}
    for p in D.animacoes():
        info = D.info(p)
        if info["ossos"] != 35 or max((~v if v < 0 else v) for v in info["canais"]) >= 35:
            continue
        nome = info["nome"]
        if nome in saida:                 # o arquivo repete nomes (outros personagens têm 35 ossos? não)
            continue
        # +0x38 é a VELOCIDADE (ciclos por segundo), não a duração: Idle_Combat = 0,51 -> 1,96 s = 60 quadros a 30/s
        dur = 1.0 / info["duracao"]
        tempos = [t * dur for t in info["tempos"]]
        saida[nome] = (dur, tempos, D.poses(p))
    return saida


def eventos_poe(b):
    """{nome: [(evento, tempo normalizado 0..1)]} das animações do XLR8.
    Cabeçalho da animação: +0x4c = quantidade, +0x74 = lista de 12 bytes (ponteiro do nome, f32 tempo, 0).
    Ex.: atk_l = swish 0.03, FX_Trail_On_L 0.03, Impact_L 0.10, FX_Trail_Off_L 0.17, Combo_On 0.21, Combo_Off 0.69."""
    D = cd_poe.Dados(b)
    u = lambda o: struct.unpack_from("<I", b, o)[0]
    saida = {}
    for p in D.animacoes():
        info = D.info(p)
        if info["ossos"] != 35 or info["nome"] in saida:
            continue
        lista = []
        for k in range(u(p + 0x4C)):
            r = u(p + 0x74) + 12 * k
            lista.append((b[u(r):u(r) + 40].split(b"\0")[0].decode(), struct.unpack_from("<f", b, r + 4)[0]))
        saida[info["nome"]] = lista
    return saida


# ---------- conversão ----------

def ordem_pais_primeiro(ossos):
    filhos = {}
    raizes = []
    for k, o in enumerate(ossos):
        if o["pai"] is None:
            raizes.append(k)
        else:
            filhos.setdefault(o["pai"], []).append(k)
    ordem = []

    def visita(k):
        ordem.append(k)
        for c in filhos.get(k, []):
            visita(c)
    for r in raizes:
        visita(r)
    exigir(len(ordem) == len(ossos), "Esqueleto com ciclo")
    return ordem


class Conversao:
    """Mapa PoE -> Cosmic: ordem dos ossos, números, giro e escala."""

    def __init__(self, ossos_poe, escala):
        self.poe = ossos_poe
        self.ordem = ordem_pais_primeiro(ossos_poe)                 # posição Cosmic -> osso PoE
        self.novo = {k: i for i, k in enumerate(self.ordem)}        # osso PoE -> posição Cosmic
        self.escala = escala
        livres = iter(n for n in range(240, 1000) if n not in NUMEROS.values())
        self.numero = [NUMEROS.get(ossos_poe[k]["nome"]) if ossos_poe[k]["nome"] in NUMEROS else next(livres)
                       for k in self.ordem]
        exigir(len(set(self.numero)) == len(self.numero), "Números de osso repetidos")

    def local(self, k_poe, q, t):
        """Rotação e posição locais do PoE -> Cosmic (mundo Cosmic = GIRO x mundo PoE, escalado).
        O giro NÃO fica na rotação da raiz: o Cosmic guarda o w com 8 bits, e os golpes de supervelocidade
        deslocam o D_ROOT 120 unidades; passando por uma raiz girada, o erro chegava a 0,34. Então a raiz recebe
        GIRO q GIRO^-1 (a identidade, quando q é a identidade) e os filhos dela recebem GIRO q e GIRO t."""
        t = tuple(x * self.escala for x in t)
        pai = self.poe[k_poe]["pai"]
        if pai is None:
            q = qmul(qmul(GIRO, q), conj(GIRO))
            t = qrot(GIRO, t)
        elif self.poe[pai]["pai"] is None:
            q = qmul(GIRO, q)
            t = qrot(GIRO, t)
        return qnorm(q), t

    def ossos_cosmic(self):
        saida = []
        for i, k in enumerate(self.ordem):
            o = self.poe[k]
            q, t = self.local(k, o["q"], o["t"])
            pai = 255 if o["pai"] is None else self.novo[o["pai"]]
            c = conj(q)
            saida.append(dict(q=(c[1], c[2], c[3], c[0]), t=t, e=(1.0, 1.0, 1.0), pai=pai, x=0,
                              num=self.numero[i]))
        return saida


def _quadro(t):
    return int(round(t * QUADROS_POR_SEGUNDO))


def _q_perto(a, b, tol):
    d = sum(x * y for x, y in zip(a, b))
    return 1 - abs(d) < tol


def _reduzir(chaves, perto):
    """Tira as chaves que a interpolação linear entre as vizinhas reproduz (mantém a primeira e a última)."""
    if len(chaves) <= 2:
        if len(chaves) == 2 and perto(chaves[0][1], chaves[1][1]):
            return chaves[:1]
        return chaves
    saida = [chaves[0]]
    for i in range(1, len(chaves) - 1):
        a, b, c = saida[-1], chaves[i], chaves[i + 1]
        f = (b[0] - a[0]) / ((c[0] - a[0]) or 1)
        meio = tuple(x + (y - x) * f for x, y in zip(a[1], c[1]))
        if not perto(meio, b[1]):
            saida.append(b)
    saida.append(chaves[-1])
    if all(perto(saida[0][1], s[1]) for s in saida):
        return saida[:1]
    return saida


class Trilhas:
    """Lista do bloco 9 com as trilhas repetidas reaproveitadas."""

    def __init__(self):
        self.lista, self.indice = [], {}

    def add(self, dados):
        if dados not in self.indice:
            self.indice[dados] = len(self.lista)
            self.lista.append(dados)
        return self.indice[dados]


ESCALA_FIXA = ac.gravar_vetor([(0, (1.0, 1.0, 1.0))], eh_escala=True)


def converter_animacao(conv, anim, trilhas, tol_rot=2e-5, tol_pos=1e-3):
    """Trilhas Cosmic (posição, rotação, escala) de cada canal (na ordem Cosmic) de uma animação do PoE."""
    dur, tempos, quadros = anim
    canais = []
    esc = trilhas.add(ESCALA_FIXA)
    for i, k in enumerate(conv.ordem):
        o = conv.poe[k]
        rot, pos = [], []
        anterior = None
        for t, (r, p) in zip(tempos, quadros):
            # a posição animada do PoE é um DESLOCAMENTO sobre a de repouso (D_ROOT parado: (0, -0.06, 0) sobre
            # (0, 0.09, 1.137)); usada como absoluta, o quadril ia para o chão e o XLR8 afundava 0,9 no jogo
            pos_poe = tuple(a + c for a, c in zip(o["t"], p[k])) if k in p else o["t"]
            q, tt = conv.local(k, r.get(k, o["q"]), pos_poe)
            if anterior is not None and sum(x * y for x, y in zip(anterior, q)) < 0:
                q = tuple(-x for x in q)                       # mesmo hemisfério (interpolação curta)
            anterior = q
            c = conj(q)
            rot.append((_quadro(t), (c[1], c[2], c[3], c[0])))
            pos.append((_quadro(t), tt))
        # quadros repetidos (tempos muito próximos): fica a última chave de cada quadro
        rot = list({f: (f, v) for f, v in rot}.values())
        pos = list({f: (f, v) for f, v in pos}.values())
        rot = _reduzir(rot, lambda a, b: _q_perto(a, b, tol_rot))
        pos = _reduzir(pos, lambda a, b: max(abs(x - y) for x, y in zip(a, b)) < tol_pos)
        canais.append((trilhas.add(ac.gravar_vetor(pos)), trilhas.add(ac.gravar_rotacao(rot)), esc))
    return canais


# ---------- avaliação (para conferir) ----------

def pose_cosmic(ossos, rots, poss):
    """Posições no mundo dos ossos Cosmic: rots/poss {posição: valor guardado (x,y,z,w) / (x,y,z)}."""
    M = []
    for k, o in enumerate(ossos):
        x, y, z, w = rots.get(k, o["q"])
        q = conj((w, x, y, z))
        t = poss.get(k, o["t"])
        if o["pai"] == 255:
            M.append((q, t))
        else:
            qp, pp = M[o["pai"]]
            M.append((qmul(qp, q), tuple(a + b for a, b in zip(pp, qrot(qp, t)))))
    return [m[1] for m in M]


def amostra(chaves, f):
    """Valor da trilha no quadro f (interpolação linear, como o jogo deve fazer)."""
    if f <= chaves[0][0]:
        return chaves[0][1]
    for (fa, va), (fb, vb) in zip(chaves, chaves[1:]):
        if fa <= f <= fb:
            u = (f - fa) / ((fb - fa) or 1)
            return tuple(x + (y - x) * u for x, y in zip(va, vb))
    return chaves[-1][1]


def conferir(poe_iso, cosmic_iso):
    import cd_chama
    import cd_iso
    import cd_rath as ra
    b = cd_poe.bloco_herois(poe_iso)
    ossos_poe, mundo_ligacao = esqueleto_poe(b)
    with open(cosmic_iso, "rb") as f:
        sm = cd_chama.pacote.ler(ra.ler_arquivo(f, cd_iso.listar(f), "g_sm.psp"))
    altura_sm = max(p[1] for p, _ in cd_chama.corpo_psp(sm))
    altura_poe = max(p[1] for p in mundo_ligacao)
    conv = Conversao(ossos_poe, altura_sm / altura_poe)
    ossos = conv.ossos_cosmic()
    print("Esqueleto: %d ossos, escala %.3f (altura do Macaco-Aranha %.2f, do XLR8 do PoE %.2f)"
          % (len(ossos), conv.escala, altura_sm, altura_poe))
    # 1) pose de ligação: Cosmic x PoE (girado e escalado)
    J = pose_cosmic(ossos, {}, {})
    esperado = [qrot(GIRO, tuple(x * conv.escala for x in mundo_ligacao[k])) for k in conv.ordem]
    print("Pose de ligação: erro máximo %.6f" % max(math.dist(a, b) for a, b in zip(J, esperado)))
    anims = animacoes_poe(b)
    trilhas = Trilhas()
    pior = 0.0
    total_chaves = 0
    for nome, anim in sorted(anims.items()):
        canais = converter_animacao(conv, anim, trilhas)
        dur, tempos, quadros = anim
        lidas = [(ac.ler_vetor(trilhas.lista[ip]), ac.ler_rotacao(trilhas.lista[ir])) for ip, ir, _ in canais]
        erro = 0.0
        for t, (r, p) in zip(tempos, quadros):
            f = _quadro(t)
            rots = {i: amostra(lr, f) for i, (lp, lr) in enumerate(lidas)}
            poss = {i: amostra(lp, f) for i, (lp, lr) in enumerate(lidas)}
            J = pose_cosmic(ossos, rots, poss)
            ref = cd_poe.mundo([dict(nome=x["nome"], pai=x["pai"] if x["pai"] is not None else 0, pos=x["t"])
                                for x in ossos_poe], r, p)
            esperado = [qrot(GIRO, tuple(x * conv.escala for x in ref[k])) for k in conv.ordem]
            erro = max(erro, max(math.dist(a, b) for a, b in zip(J, esperado)))
        pior = max(pior, erro)
        total_chaves += sum(len(lr) for _, lr in lidas)
    tam = sum(len(x) for x in trilhas.lista)
    print("Animações: %d convertidas; erro máximo de posição de osso %.4f (altura %.2f)"
          % (len(anims), pior, altura_sm))
    print("Trilhas: %d (repetidas reaproveitadas), %d bytes; chaves de rotação: %d" % (len(trilhas.lista), tam,
                                                                                       total_chaves))
    return conv, anims, trilhas


# ---------- golpes: nome do Cosmic (Macaco-Aranha) -> animação do PoE ----------
# Os golpes do Cosmic (atk_sm.ddf) chamam as animações por crc32("spidermonkey_" + nome).
# Golpes: o tempo do movimento do PoE é refeito para o IMPACTO dele cair no quadro em que o Macaco-Aranha acerta
# (o jogo dá o dano pelos eventos do Macaco-Aranha, que ficam como estão). No Macaco-Aranha, o acerto é a marca
# 0x80000/0x100000 do evento (mão direita/esquerda; cai no quadro do braço mais esticado: atk_close_fwd_02 q8,
# atk_close_fwd_03 q6, atk_ground_fwd_01 q10, atk_far_bwd_01 q15). Os especiais dão dano numa janela (marca
# 0x100 ligando e desligando): a 1ª e a última pancada do PoE vão para o começo e o fim dela.
# Âncoras: [(marca no PoE, quadro do Macaco-Aranha)]; "impacto" = 1º Impact_*, "ultimo" = último Impact_*.
TEMPOS = {
    "atk_close_fwd_02": ("atk_l", [("impacto", 8)]),         # 1º do combo: garra esquerda
    "atk_close_fwd_03": ("atk_ll", [("impacto", 6)]),        # 2º: chute duplo
    "atk_fin_fwd_02": ("atk_lll", [("impacto", 10)]),        # final: cabeçada
    "atk_far_bwd_01": ("atk_lh", [("impacto", 15)]),         # investida (o Macaco-Aranha acerta com a cauda)
    "counter_atk_01": ("atk_hl", [("impacto", 8)]),          # contra-ataque com a cauda
    "atk_ground_fwd_01": ("atk_h", [("impacto", 10)]),       # no inimigo caído: chute
    "airattack_01": ("atk_jump_l", [("impacto", 23)]),
    "monkeykick_01": ("Atk_SS1", [("impacto", 15)]),         # especial: chute
    "monkeykick_out_01": ("Atk_SS2", [("impacto", 9)]),      # continuação: cauda (janela 0x100 de 2 a 18)
    "machinegunpunch_01": ("atk_hhs", [("impacto", 10), ("ultimo", 80)]),   # 19 garradas (janela 10 a 80)
    # R + X: o combo longo do XLR8 (atk_coop, 80 quadros, sem marcas Impact_*): FX_Special1 (0,23) no começo da
    # janela de dano da fúria (0x100 no q11) e FX_Special (0,67) no começo da zona de dano (0x40000 no q53).
    # (No teste 7 era o tornado, Atk_SH_Stop; o usuário escolheu este.)
    "frenzy_01": ("atk_coop", [(0.23, 11), (0.67, 53)]),
    "spidershot_01": ("Atk_SL", [("impacto", 8)]),             # (o registro do tiro de teia virou o chute)
}
# animações do Macaco-Aranha refeitas inteiras com outro movimento do PoE (no comprimento dele)
ESTICADAS = {}
# Variantes: os golpes do Macaco-Aranha têm vários registros no atk_sm.ddf com a mesma animação (o jogo escolhe pelo
# contexto do combo). Cada variante ganha uma animação NOVA com outro golpe do PoE, no tempo do golpe-base (eventos
# do golpe-base, impacto no quadro do acerto); se o golpe-base tem volta (_out), a variante ganha a dela.
# registro (posição no atk_sm.ddf) -> (animação nova, golpe-base, movimento do PoE, âncoras)
VARIANTES = {
    # atk_llh: chutes girando de baixo para cima; no PoE o XLR8 sobe junto com o inimigo lançado (quadril até 4,9
    # de altura), no Cosmic o inimigo fica no chão e os chutes passavam por cima: o quadril fica no chão (TETO)
    14: ("xlr8_llh", "atk_close_fwd_03", "atk_llh", [("impacto", 6)]),
    21: ("xlr8_lls", "atk_close_fwd_03", "atk_lls", [("impacto", 6)]),
    11: ("xlr8_hh", "atk_fin_fwd_02", "atk_hh", [("impacto", 10)]),
    18: ("xlr8_ss3", "atk_far_bwd_01", "Atk_SS3", [("impacto", 15)]),
    19: ("xlr8_hhh", "atk_far_bwd_01", "atk_hhh", [("impacto", 15)]),
    7: ("xlr8_jump_s", "atk_ground_fwd_01", "atk_jump_s_hit", [("impacto", 10)]),
    10: ("xlr8_sl", "counter_atk_01", "Atk_SL", [("impacto", 8)]),
}
# movimentos do PoE em que o quadril (D_ROOT) não pode subir mais que isto (deslocamento vertical do PoE, Z)
TETO = {"atk_llh": 0.1}


def achatar(anim, teto, osso=8):
    """A animação com a subida do osso (D_ROOT = 8 no PoE) limitada a `teto` (o resto do corpo acompanha)."""
    dur, tempos, quadros = anim
    novos = []
    for r, p in quadros:
        if osso in p:
            p = dict(p)
            p[osso] = (p[osso][0], p[osso][1], min(p[osso][2], teto))
        novos.append((r, p))
    return dur, tempos, novos


# R + triângulo: o tiro de teia (projétil de teia) vira o chute especial do XLR8: cada registro do tiro recebe a
# cópia do registro do chute do mesmo nível (golpe corpo a corpo; animações monkeykick_01/_out_01 = Atk_SS1/SS2),
# mantendo o id, o botão (special3) e a melhoria que libera. O chute em si saiu do R + bolinha (cd_xlr8_turbo.py).
# (testes 6 a 8; no teste 9 voltou o golpe de cabeça no registro original do tiro, que é um golpe À DISTÂNCIA,
# alcance 15: o usuário pediu um golpe melhor)
TIRO_PARA_CHUTE = {}
# R + triângulo (teste 10): o TORNADO do XLR8 (Atk_SH_Start girando até o alvo, Atk_SH_Stop com o impacto e o
# tremor da câmera), num registro corpo a corpo: cada nível do tiro de teia recebe a cópia do registro da fúria do
# mesmo nível (aproximação, janela de dano 0x100 e zona; som de giro), mantendo id, botão (special3) e melhoria,
# com as animações próprias abaixo.
# (Teste 35, usuário: o R + X "não existe" e o R + triângulo deve ser outro golpe. Desde o teste 10 os registros do
# tiro eram CÓPIAS dos da fúria, inclusive o atributo exclusivo da fúria nível 1 (campo 44, 0x305f6472, que só a
# fúria tem no original): os dois especiais ficavam quase idênticos para o jogo. O tornado saiu.)
TIRO_PARA_TORNADO = {}
TORNADO = {}
# R + triângulo (teste 36): FURACÃO DE CHUTES (atk_jump_s_land do PoE: giros, chutes dos dois pés e rabadas, 11
# impactos). Cada nível do tiro de teia recebe os campos de golpe corpo a corpo do CHUTE DO MACACO do mesmo nível
# (o especial 4, que não é mais registrado em botão nenhum: sem conflito), mantendo o id, o endereço, as colisões
# 36/37, o botão (special3) e os ATRIBUTOS do próprio tiro (campos 44..55), sem aproximação e sem volta.
TIRO_PARA_FURACAO = {0x6103C3C2: 0x2E425505, 0xF80A9278: 0xB74B04BF, 0x8F0DA2EE: 0xC04C3429}
CAMPOS_DO_TIRO = (0, 4, 36, 37, 40)      # id, endereço, colisões (2 campos), botão
ATRIBUTOS = range(44, 56)
# animação nova: (golpe-base do cabeçalho, movimento do PoE, quadros, 1º impacto -> quadro, último -> quadro).
# No ritmo natural do PoE (do 1º ao último impacto: 45 quadros); eventos próprios: janela de dano dos especiais
# (0x100), zona de dano em volta (0x40000/0x8000) e os dois pés como armas, do 1º ao último impacto.
FURACAO = {"xlr8_furacao": ("machinegunpunch_01", "atk_jump_s_land", 64, 10, 55)}
# volta à guarda depois do golpe: o resto do MESMO movimento do PoE (antes era outro ataque do PoE, e o XLR8
# parecia dar dois golpes seguidos)
VOLTAS = {"atk_close_fwd_out_02": "atk_close_fwd_02", "atk_close_fwd_out_03": "atk_close_fwd_03",
          "atk_far_bwd_out_01": "atk_far_bwd_01", "counter_atk_out_01": "counter_atk_01"}
# aproximação do alvo antes do golpe e esquiva: a corrida do PoE no tempo do Macaco-Aranha
CORRIDAS = {"atk_close_fwd_travel_03", "atk_far_bwd_travel_01", "counter_atk_travel_01",
            "machinegunpunch_travel_01", "frenzy_travel_01", "dodge_fwd_01"}
GOLPES = {
    "idle_01": "Idle_Combat", "walk_01": "walk", "run_01": "run",
    "jump_01": "jump_takeoff_idle", "jumpdouble_01": "jump_double", "land_01": "jump_land_idle",
    "fall_01": "jump_idle_d",
    "counter_01": "block_hit", "counter_stunned_01": "hit_heavy", "block_01": "block_idle",
    "gethit_fwd_01": "hit_light1", "gethit_fwd_fall_01": "hit_knocked_down", "knockback_01": "hit_knock_back_fall",
    "stun_01": "electrocute", "defeated_01": "ground_idle",
    "ult_formchange_in_01": "Idle_Combat", "spidermonkey_01_lod0": "Idle_Combat",
}
# Exploração (o PoE não tem: teia das fases, beiradas, interagir): os movimentos do Macaco-Aranha redirecionados
# para o esqueleto do XLR8 (`redirecionar`). Até o teste 8 eram o movimento do PoE mais parecido (beirada =
# Teeter, andar de lado = walk, interagir = parado). A teia fica: as fases pedem (gancho, alavanca, andaime).
EXPLORACAO = {"grapple_01", "grapple_air_in_01", "grapple_ground_idle_01", "grapple_ground_in_01", "grapple_pull_01",
              "grapple_swing_01", "ledge_idle_01", "ledge_in_01", "ledge_left_01", "ledge_right_01",
              "ledge_pullup_01", "interact_01", "interact_in_01", "interact_out_01"}
# animações a mais no pacote (nome no Cosmic, sem o "spidermonkey_" -> animação do PoE)
ANIMS_NOVAS = {}      # (a corrida da supervelocidade Atk_S_Idle, um ciclo de 4 quadros, ficou estranha no jogo)
# Alcance dos golpes (campo 17 do registro de 224 bytes do atk_sm.ddf). Os golpes do PoE avançam mais que os do
# Macaco-Aranha (no quadro do acerto, o ponto mais à frente do XLR8 fica em z=1,32 no 1º golpe do combo, contra
# 0,67; na cabeçada final 0,96 contra 0,28, e esse golpe tinha alcance 0: só pegava encostado).
ALCANCE = {"atk_fin_fwd_02": 1.0, "atk_close_fwd_02": 1.3, "atk_close_fwd_03": 1.5, "counter_atk_01": 1.2}
# pontos de encaixe do Macaco-Aranha (posição do osso no esqueleto dele) -> osso do XLR8
# O número do encaixe (byte 29) é a "arma" do golpe (campos lefthandweapon... do EBOOT): 97 = mão esquerda,
# 98 = mão direita, 65 = pé esquerdo, 66 = pé direito (o Fogo Fátuo tem 65/66 nos pés; o Humungossauro na cabeça
# e na cauda). No Macaco-Aranha o 65 fica na cauda (osso 14) e o 66 no pé (osso 10); 39/40 (osso 44/54, o 2º
# par de mãos) não são armas. O XLR8 chuta com os dois pés: o 65 vai para o pé esquerdo (no teste 7 estava na
# cauda, e os chutes de pé esquerdo não davam dano).
ENCAIXES = {0: "Scene Root", 10: "D_R_foot", 14: "D_L_foot", 24: "D_L_hand", 34: "D_R_hand",
            44: "D_L_hand", 54: "D_R_hand"}
# Marcas dos eventos que ligam cada arma (a que desliga é a mesma >> 3): no Macaco-Aranha, atk_close_fwd_02 (mão
# esquerda) liga 0x100000 e desliga 0x20000; atk_close_fwd_03 (direita) 0x80000/0x10000; a pisada atk_fin_fwd_02
# (pé direito) 0x2000/0x400; o ataque no ar (cauda = arma 65) 0x4000/0x800; a volta da investida desliga 0x30400.
ARMA_LIGA = {"L": 0x100000, "R": 0x80000, "LF": 0x4000, "RF": 0x2000}
TODAS_LIGA = sum(ARMA_LIGA.values())
TODAS_DESLIGA = TODAS_LIGA >> 3


def membros(eventos_anim):
    """Membros que batem num movimento do PoE (pelas marcas Impact_*): {"L", "R", "LF", "RF"}."""
    saida = set()
    for nome, _ in eventos_anim:
        n = nome.lower()
        if not n.startswith("impact"):
            continue
        if "foot" in n:
            saida.add("LF" if "_l_" in n else "RF")
        elif n in ("impact_l", "impact_r"):
            saida.add(n[-1].upper())
        elif n == "impact_both":
            saida |= {"L", "R"}
    return saida


ZONA_LIGA, ZONA_DESLIGA = 0x40000, 0x8000
SEM_ZONA = {"spidershot_01"}      # golpe à distância (alcance 15): zona de dano pegaria tudo em volta
MEMBRO_NUM = {"L": 40, "R": 59, "LF": 78, "RF": 96}     # número do osso do XLR8 de cada arma


def alcances(pac):
    """{código da animação: distância à frente (z) do membro que acerta, no quadro em que a arma/zona liga}."""
    import cd_chama
    P = cd_chama.pacote.ler(pac)
    ossos = ac.ler_esqueleto(bytes(P[12][0][1]))["ossos"]
    por_num = {o["num"]: k for k, o in enumerate(ossos)}
    tr = [bytes(z) for _, z in P[9]]
    saida = {}
    for h, c in P[13]:
        cab = ac.ler_cabecalho(bytes(c))
        if cab["eventos"] < 0:
            continue
        ev = tr[cab["eventos"]]
        chaves = [(struct.unpack_from("<f", ev, 8 + 36 * k)[0], struct.unpack_from("<I", ev, 8 + 36 * k + 16)[0])
                  for k in range(struct.unpack_from("<H", ev, 4)[0])]
        # quadro do acerto: quando a arma liga (a zona herdada às vezes liga antes do golpe); sem arma, a zona
        liga = next((t for t, fl in chaves if fl & TODAS_LIGA), next((t for t, fl in chaves if fl & ZONA_LIGA), None))
        if liga is None:
            continue
        q = round(liga / 160)
        lidas = [(ac.ler_vetor(tr[ip]), ac.ler_rotacao(tr[ir])) for ip, ir, _ in cab["canais"]]
        J = pose_cosmic(ossos, {k: amostra(lr, q) for k, (lp, lr) in enumerate(lidas)},
                        {k: amostra(lp, q) for k, (lp, lr) in enumerate(lidas)})
        saida[h] = max(p[2] for p in J)      # o ponto mais à frente (garra, pé, cauda ou cabeça)
    return saida


def com_zona(ev):
    """Eventos com a zona de dano (0x40000 ... 0x8000) do quadro em que a arma liga até o quadro em que desliga
    (ou +4), se o golpe ainda não tem. Os golpes do XLR8 com zona (cauda, cabeçada) sempre acertaram; os de arma
    (mão/pé) às vezes passavam longe da área de acerto do inimigo (os golpes do PoE avançam mais)."""
    n = struct.unpack_from("<H", ev, 4)[0]
    chaves = [list(struct.unpack_from("<f8I", ev, 8 + 36 * k)) for k in range(n)]
    if any(c[4] & ZONA_LIGA for c in chaves):
        return ev
    liga = [c[0] for c in chaves if c[4] & TODAS_LIGA]
    if not liga:
        return ev
    desliga = [c[0] for c in chaves if c[4] & TODAS_DESLIGA and c[0] > liga[0]]
    fim = desliga[0] if desliga else liga[0] + 4 * 160
    chaves += [[liga[0], 0, 0, 0, ZONA_LIGA, 0, 0, 0, 0], [fim, 0, 0, 0, ZONA_DESLIGA, 0, 0, 0, 0]]
    chaves.sort(key=lambda c: c[0])
    out = bytearray(ev[:8])
    struct.pack_into("<HH", out, 4, len(chaves), len(chaves))
    for c in chaves:
        out += struct.pack("<f8I", *c)
    return bytes(out) + ev[8 + 36 * n:]


def eventos_furacao(modelo, liga, desliga, fim, quais):
    """Trilha de eventos nova (cabeçalho e cauda da `modelo`): janela dos especiais, zona de dano e armas dos
    membros `quais` de `liga` a `desliga` (quadros), e o fim do golpe (0x1000) no último quadro."""
    arma = sum(ARMA_LIGA[m] for m in quais)
    n = struct.unpack_from("<H", modelo, 4)[0]
    chaves = [(liga, 0x100), (liga, ZONA_LIGA | arma), (desliga, ZONA_DESLIGA | arma >> 3), (desliga, 0x100),
              (fim, 0x1000)]
    out = bytearray(modelo[:8])
    struct.pack_into("<HH", out, 4, len(chaves), len(chaves))
    for q, fl in chaves:
        out += struct.pack("<f8I", q * 160.0, 0, 0, 0, fl, 0, 0, 0, 0)
    return bytes(out) + modelo[8 + 36 * n:]


def eventos_armas(ev, quais):
    """Eventos do Macaco-Aranha com as armas trocadas pelos membros do XLR8 (as janelas ficam nos mesmos quadros).
    Sem membros de mão/pé (golpes de cauda, cabeça), fica como está: esses usam a zona de dano (0x40000/0x8000)."""
    if not quais:
        return ev
    liga = sum(ARMA_LIGA[m] for m in quais)
    out = bytearray(ev)
    for k in range(struct.unpack_from("<H", ev, 4)[0]):
        o = 8 + 36 * k + 16
        fl = struct.unpack_from("<I", ev, o)[0]
        if fl & TODAS_LIGA:
            fl = fl & ~TODAS_LIGA | liga
        if fl & TODAS_DESLIGA:
            fl = fl & ~TODAS_DESLIGA | liga >> 3
        struct.pack_into("<I", out, o, fl)
    return bytes(out)
PREFIXO = "spidermonkey_"
ESCALA_UV = 8.0


def _banco(tipo, itens, exp):
    """Bloco spav (como cd_rath.banco, com o alinhamento dado: 9 -> 3, 12 e 13 -> 4)."""
    n = len(itens)
    cap = (n + 3) & ~3
    al = 1 << exp
    inicio = 64 + 4 * cap + 12 * n
    inicio += -inicio % al
    cab = bytearray(inicio)
    dados = bytearray()
    offsets = {}
    for j in reversed(range(n)):
        offsets[j] = len(dados)
        dados.extend(itens[j][1])
        dados.extend(bytes(-len(dados) % al))
    i = 0
    for balde in range(cap):
        struct.pack_into("<I", cab, 64 + 4 * balde, i)
        for j, (chave, valor) in enumerate(itens):
            if chave % cap == balde:
                struct.pack_into("<III", cab, 64 + 4 * cap + i * 12, chave, len(valor), offsets[j])
                i += 1
    struct.pack_into("<13I", cab, 0, 0x76617073, 0x10003, n, 0x40000 + exp, len(dados), tipo, 0, inicio, cap, n,
                     32, 32 + 4 * cap, 12)
    return bytes(cab + dados)


def malha_poe(b, conv):
    """Triângulos [(pos, uv)] por malha com a textura, e {pos arredondada: {osso Cosmic: peso}}."""
    import cd_chama
    import cd_cipo
    u = lambda o: struct.unpack_from("<I", b, o)[0]
    k = b.find(b"M_mask\0", 0x270000)
    exigir(k > 0, "Modelo do XLR8 (M_mask) não encontrado")
    regs, n = u(k + 0x10), u(k + 0x30)
    obj = b.find(struct.pack("<I", 0x623A54), k)          # as paletas vêm DEPOIS do modelo (0x2992e0)
    exigir(obj > 0 and u(obj + 4) == 7, "Paletas de ossos do XLR8 não encontradas")
    paletas = [struct.unpack_from("<%dH" % u(u(obj + 8) + 8 * j), b, u(u(obj + 8) + 8 * j + 4))
               for j in range(u(obj + 4))]
    pesos_de, malhas = {}, []
    for j in range(n):
        r = regs + j * 0x34
        material, malha, vt = u(r), u(r + 0x20), u(r + 0x30)
        nv = u(malha + 4)
        tam, (ow, ot, _, on, op), tc, wt, nw = cd_chama.formato(vt)
        vs = []
        for q in range(nv):
            o = malha + 0x40 + q * tam
            pos = espelho(struct.unpack_from("<3f", b, o + op))
            pos = qrot(GIRO, tuple(x * conv.escala for x in pos))
            uv = tuple(x / 32768 * ESCALA_UV for x in struct.unpack_from("<2H", b, o + ot))
            if wt:
                # pesos de 16 bits (tipo de peso 2 no formato 0x1C5A2): 8 x u16, 1.0 = 0x8000
                ossos = paletas[u(r + 0x2C)]
                tam_p = [0, 1, 2, 4][wt]
                ws = struct.unpack_from("<%d%s" % (nw, {1: "B", 2: "H"}[tam_p]), b, o + ow)
                exigir(all(w == 0 for w in ws[len(ossos):]), "Peso fora da paleta de ossos")
                pw = {}
                for kk, w in enumerate(ws):
                    if w:
                        pw[conv.novo[ossos[kk]]] = pw.get(conv.novo[ossos[kk]], 0) + w
            else:
                pw = {conv.novo[(u(r + 8) >> 16) & 0xFF]: 1.0}
            maiores = sorted(pw.items(), key=lambda x: -x[1])[:3]
            s = sum(w for _, w in maiores) or 1
            pesos_de[tuple(round(c, 4) for c in pos)] = {o_: w / s for o_, w in maiores}
            vs.append((pos, uv, {}))
        tris = [[(p, uv) for p, uv, _ in t] for t in cd_chama.triangulos({"prim": 4, "n": nv}, vs)]
        malhas.append((tris, cd_cipo.textura(b, material)))
    return malhas, pesos_de


def atlas(malhas, larg=64, alt=128):
    """Junta as texturas (no tamanho original, prateleiras da maior para a menor) numa de 64x128.
    XLR8: corpo 64x64 em cima; 32x64 e 32x32 embaixo, lado a lado. Recorta a área usada como o cd_cipo.atlas."""
    texs = {}
    for _, t in malhas:
        texs.setdefault(t[0], t[1:])
    ordem = sorted(texs, key=lambda m: (-texs[m][1], -texs[m][0]))
    celulas, x, y, h_prat = {}, 0, 0, 0
    for m in ordem:
        w, h = texs[m][0], texs[m][1]
        if x + w > larg:
            x, y, h_prat = 0, y + h_prat, 0
        exigir(y + h <= alt, "As texturas não cabem em 64x128")
        celulas[m] = (x, y, w, h)
        x += w
        h_prat = max(h_prat, h)

    def dentro(vs):
        desloca = [math.floor(sum(uv[i] for _, uv in vs) / 3) for i in range(2)]
        return [(p, tuple(min(1.0, max(0.0, uv[i] - desloca[i])) for i in range(2))) for p, uv in vs]
    pixels = bytearray(larg * alt * 4)
    for m, (x0, y0, cw, ch) in celulas.items():
        w, h, px = texs[m]
        for yy in range(ch):
            for xx in range(cw):
                cor = px[min(h - 1, yy * h // ch) * w + min(w - 1, xx * w // cw)][:3]
                o = 4 * ((y0 + yy) * larg + x0 + xx)
                pixels[o:o + 4] = bytes(cor) + b"\xff"
    saida = []
    for tris, t in malhas:
        x0, y0, cw, ch = celulas[t[0]]
        for vs in tris:
            saida.append([(p, ((x0 + 0.5 + a * (cw - 1)) / larg, (y0 + 0.5 + c * (ch - 1)) / alt))
                          for p, (a, c) in dentro(vs)])
    return saida, bytes(pixels)


# ---------- gorro de Papai Noel (pedido do usuário no Natal) ----------
# Malha simples presa 100% ao osso da cabeça (D_head): faixa branca em volta do capacete, cone vermelho caído para
# trás e pompom branco na ponta. Medidas no espaço do Cosmic, pose de ligação: o capacete vai de y 1,35 a 1,86,
# x -0,10..0,10 e z 0,26..0,73 (o topo, ~1,80, fica em z 0,35..0,55; a crista alta fica atrás, em z 0,26).
# As cores vão no bloco livre de 32x32 do atlas (x 32..63, y 96..127).
GORRO = False      # (teste 15; desde o teste 16 o gorro de todos os aliens, ajustado, vem do cd_gorro.py)
GORRO_CENTRO = (0.0, 1.735, 0.465)     # centro da base da faixa
GORRO_RAIO = (0.125, 0.165)            # raio da faixa em x e em z (o capacete é comprido)
GORRO_SEGMENTOS = 12
COR_VERMELHA, COR_BRANCA = (200, 24, 30), (245, 245, 245)
UV_VERMELHO, UV_BRANCO = ((48 + 0.5) / 64, (103 + 0.5) / 128), ((48 + 0.5) / 64, (119 + 0.5) / 128)


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _tri_para_fora(a, b, c, ref, uv):
    """Triângulo [(pos, uv)] virado para fora (cruz(b - a, c - a) apontando para longe de ref), como os do XLR8."""
    meio = tuple((x + y + z) / 3 for x, y, z in zip(a, b, c))
    if sum(n * d for n, d in zip(_cruz(_sub(b, a), _sub(c, a)), _sub(meio, ref))) < 0:
        b, c = c, b
    return [(a, uv), (b, uv), (c, uv)]


def gorro():
    """Triângulos [(pos, uv)] do gorro, no espaço do Cosmic (pose de ligação)."""
    cx, cy, cz = GORRO_CENTRO
    rx, rz = GORRO_RAIO
    n = GORRO_SEGMENTOS
    ang = [2 * math.pi * k / n for k in range(n)]

    def anel(y, s, zc=cz, xc=cx):
        return [(xc + rx * s * math.cos(a), y, zc + rz * s * math.sin(a)) for a in ang]
    tris = []
    # faixa branca: parede de fora e o topo (a parte de baixo fica dentro da cabeça)
    y0, y1 = cy, cy + 0.06
    baixo, cima, dentro = anel(y0, 1.0), anel(y1, 1.0), anel(y1, 0.82)
    for k in range(n):
        j = (k + 1) % n
        ref = (cx, (y0 + y1) / 2, cz)
        tris.append(_tri_para_fora(baixo[k], baixo[j], cima[j], ref, UV_BRANCO))
        tris.append(_tri_para_fora(baixo[k], cima[j], cima[k], ref, UV_BRANCO))
        abaixo = (cx, y1 - 1.0, cz)
        tris.append(_tri_para_fora(dentro[k], cima[k], cima[j], abaixo, UV_BRANCO))
        tris.append(_tri_para_fora(dentro[k], cima[j], dentro[j], abaixo, UV_BRANCO))

    # cone vermelho: sobe 0,30 e cai para trás (a ponta vai 0,26 para -z e desce no fim)
    def eixo(t):
        return (cx, y1 + 0.30 * t - 0.10 * t ** 3, cz - 0.26 * t * t)
    passos = 5
    aneis = []
    for k in range(passos + 1):
        t = k / passos
        c = eixo(t)
        aneis.append((c, anel(c[1], 0.82 * (1 - t) + 0.10 * t, c[2], c[0])))
    for k in range(passos):
        (ca, a), (cb, b) = aneis[k], aneis[k + 1]
        ref = tuple((x + y) / 2 for x, y in zip(ca, cb))
        for i in range(n):
            j = (i + 1) % n
            tris.append(_tri_para_fora(a[i], a[j], b[j], ref, UV_VERMELHO))
            tris.append(_tri_para_fora(a[i], b[j], b[i], ref, UV_VERMELHO))
    # pompom branco na ponta: octaedro subdividido uma vez (32 triângulos)
    pc, r = eixo(1.0), 0.045
    v = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]

    def no_pompom(p):
        m = math.sqrt(sum(x * x for x in p)) or 1
        return tuple(c + r * x / m for c, x in zip(pc, p))
    for a, b, c in faces:
        A, B, C = v[a], v[b], v[c]
        ab, bc, ca = [tuple((x + y) / 2 for x, y in zip(p, q)) for p, q in ((A, B), (B, C), (C, A))]
        for t in ((A, ab, ca), (ab, B, bc), (ca, bc, C), (ab, bc, ca)):
            tris.append(_tri_para_fora(*[no_pompom(p) for p in t], pc, UV_BRANCO))
    return tris


def com_gorro(tris, pixels, pesos_de, osso_cabeca):
    """Acrescenta o gorro: cores no bloco livre do atlas, triângulos e pesos (100% na cabeça)."""
    px = bytearray(pixels)
    for y in range(96, 128):
        for x in range(32, 64):
            o = 4 * (y * 64 + x)
            exigir(px[o + 3] == 0, "O canto do atlas reservado ao gorro não está livre")
            px[o:o + 4] = bytes(COR_VERMELHA if y < 112 else COR_BRANCA) + b"\xff"
    novos = gorro()
    for t in novos:
        for p, _ in t:
            pesos_de[tuple(round(c, 4) for c in p)] = {osso_cabeca: 1.0}
    return tris + novos, bytes(px), len(novos)


def encaixe_nativo(pesos_de):
    """Para cd_chama.montar: vértices, pesos (nos ossos do esqueleto novo) e faces, sem reposicionar nada."""
    def encaixar(tris):
        pontos, vid, faces, pesos = [], {}, [], []
        for vs in tris:
            f = []
            for p, uv in vs:
                chave = tuple(round(c, 4) for c in p) + tuple(round(c, 4) for c in uv)
                if chave not in vid:
                    vid[chave] = len(pontos)
                    pontos.append((p, uv))
                    pesos.append(pesos_de.get(tuple(round(c, 4) for c in p)) or {0: 1.0})
                f.append(vid[chave])
            # (0, 1, 2): desfazer o espelho da raiz inverte o sentido dos triângulos. Com o (0, 2, 1) do Cipó,
            # só 0,2% concordavam com as normais no espaço do Cosmic: o XLR8 saía do avesso (o rosto sumia de
            # frente e aparecia por dentro da cabeça de costas). Com (0, 1, 2), 99,8%.
            faces.append((f[0], f[1], f[2]))
        v = [(p[0], p[1], p[2], 0, 0, 0, 0, 0, 0, uv[0], uv[1]) for p, uv in pontos]
        return v, pesos, faces
    return encaixar


def _ultimo_quadro(trilhas, canais):
    return max((max(k[0] for k in ac.ler_rotacao(trilhas[ir])) for _, ir, _ in canais if ir >= 0), default=0)


def _eventos_escalados(ev, fator):
    n = struct.unpack_from("<H", ev, 4)[0]
    out = bytearray(ev)
    for k in range(n):
        t = struct.unpack_from("<f", ev, 8 + 36 * k)[0]
        struct.pack_into("<f", out, 8 + 36 * k, t * fator)
    return bytes(out)


def _mundo_rot(ossos, rots, poss):
    """[(rotação no mundo (w,x,y,z), posição)] dos ossos Cosmic (rots/poss: {índice: valor guardado})."""
    M = []
    for k, o in enumerate(ossos):
        x, y, z, w = rots.get(k, o["q"])
        q = conj((w, x, y, z))
        t = poss.get(k, o["t"])
        if o["pai"] == 255:
            M.append((q, t))
        else:
            qp, pp = M[o["pai"]]
            M.append((qmul(qp, q), tuple(a + b for a, b in zip(pp, qrot(qp, t)))))
    return M


def redirecionar(sm_ossos, cab_sm, trilhas_sm, x_ossos, trilhas):
    """Animação do Macaco-Aranha no esqueleto do XLR8 (canais Cosmic, na ordem dos ossos do XLR8).
    Os ossos equivalentes têm o MESMO número (NUMEROS); cada um recebe a rotação do par no mundo, relativa à pose
    de ligação (Wx = Ws . Ws_lig^-1 . Wx_lig). O quadril anda o mesmo que o do Macaco-Aranha (na proporção da
    altura dele) e a raiz copia a do Macaco-Aranha; os ossos sem par ficam na pose de ligação."""
    por_num = {o["num"]: k for k, o in enumerate(sm_ossos)}
    lidas = {}
    for num, (ip, ir, _) in zip(cab_sm["ossos"], cab_sm["canais"]):
        if num in por_num:
            lidas[por_num[num]] = (ac.ler_vetor(trilhas_sm[ip]) if ip >= 0 else None,
                                   ac.ler_rotacao(trilhas_sm[ir]) if ir >= 0 else None)
    total = max((max(k[0] for k in lr) for lp, lr in lidas.values() if lr), default=0)
    Ws_lig, Wx_lig = _mundo_rot(sm_ossos, {}, {}), _mundo_rot(x_ossos, {}, {})
    par = {j: por_num.get(o["num"]) for j, o in enumerate(x_ossos)}
    quadril_sm, quadril_x = por_num.get(31), next(j for j, o in enumerate(x_ossos) if o["num"] == 31)
    razao = Wx_lig[quadril_x][1][1] / (Ws_lig[quadril_sm][1][1] or 1)
    rot_k = [[] for _ in x_ossos]
    pos_k = [[] for _ in x_ossos]
    for f in range(total + 1):
        rots = {k: amostra(lr, f) for k, (lp, lr) in lidas.items() if lr}
        poss = {k: amostra(lp, f) for k, (lp, lr) in lidas.items() if lp}
        Ws = _mundo_rot(sm_ossos, rots, poss)
        Wx = []
        for j, o in enumerate(x_ossos):
            qp = Wx[o["pai"]] if o["pai"] != 255 else (1.0, 0.0, 0.0, 0.0)
            x, y, z, w = o["q"]
            q_lig = conj((w, x, y, z))
            s = par[j]
            if s is not None and s in lidas and j != 0:
                qw = qnorm(qmul(Ws[s][0], qmul(conj(Ws_lig[s][0]), Wx_lig[j][0])))
                q_loc = qnorm(qmul(conj(qp), qw))
            else:
                q_loc = q_lig
                qw = qmul(qp, q_loc)
            Wx.append(qw)
            t = o["t"]
            if j == quadril_x and quadril_sm in poss:
                t = tuple(a + (b - c) * razao for a, b, c in zip(o["t"], poss[quadril_sm], sm_ossos[quadril_sm]["t"]))
            elif j == 0 and 0 in poss:
                t = poss[0]
            if rot_k[j] and sum(a * b for a, b in zip(rot_k[j][-1][2], q_loc)) < 0:
                q_loc = tuple(-v for v in q_loc)
            c = conj(q_loc)
            rot_k[j].append((f, (c[1], c[2], c[3], c[0]), q_loc))
            pos_k[j].append((f, t))
    esc = trilhas.add(ESCALA_FIXA)
    canais = []
    for j in range(len(x_ossos)):
        rot = _reduzir([(f, v) for f, v, _ in rot_k[j]], lambda a, b: _q_perto(a, b, 5e-6))
        pos = _reduzir(pos_k[j], lambda a, b: max(abs(x - y) for x, y in zip(a, b)) < 5e-4)
        canais.append((trilhas.add(ac.gravar_vetor(pos)), trilhas.add(ac.gravar_rotacao(rot)), esc))
    return canais


def _pose_em(anim, s):
    """Pose do PoE no instante s (segundos): rotações por nlerp, posições por interpolação linear."""
    dur, tempos, quadros = anim
    if s <= tempos[0]:
        return quadros[0]
    if s >= tempos[-1]:
        return quadros[-1]
    j = bisect.bisect_right(tempos, s) - 1
    u = (s - tempos[j]) / ((tempos[j + 1] - tempos[j]) or 1)
    (ra_, pa), (rb, pb) = quadros[j], quadros[j + 1]
    rot = {}
    for k, qa in ra_.items():
        qb = rb.get(k, qa)
        sinal = -1.0 if sum(x * y for x, y in zip(qa, qb)) < 0 else 1.0
        rot[k] = qnorm(tuple(x + (sinal * y - x) * u for x, y in zip(qa, qb)))
    pos = {k: tuple(x + (y - x) * u for x, y in zip(ta, pb.get(k, ta))) for k, ta in pa.items()}
    return rot, pos


def reamostrar(anim, u0, ancoras, total, u1=1.0):
    """A animação do PoE refeita nos quadros 0..total do Cosmic, do tempo normalizado u0 a u1.
    ancoras [(u, quadro)]: o instante u do PoE cai naquele quadro (entre âncoras, tempo esticado por igual).
    Depois da última âncora segue na velocidade natural; se sobrar tempo, fica parada na última pose, e se
    faltar, o resto é comprimido."""
    dur = anim[0]
    pts = [(0.0, u0)] + [(float(f), u) for u, f in ancoras]
    exigir(all(a[0] < c[0] and a[1] <= c[1] for a, c in zip(pts, pts[1:])), "Âncoras fora de ordem")
    f_a, u_a = pts[-1]
    natural = f_a + (u1 - u_a) * dur * QUADROS_POR_SEGUNDO
    pts += [(natural, u1), (float(total), u1)] if natural < total else [(float(total), u1)]
    tempos, quadros = [], []
    for f in range(total + 1):
        u = pts[-1][1]
        for (fa, ua), (fb, ub) in zip(pts, pts[1:]):
            if fa <= f <= fb:
                u = ua + (ub - ua) * (f - fa) / ((fb - fa) or 1)
                break
        tempos.append(f / QUADROS_POR_SEGUNDO)
        quadros.append(_pose_em(anim, u * dur))
    return total / QUADROS_POR_SEGUNDO, tempos, quadros


def _marca(eventos, marca):
    if not isinstance(marca, str):
        return marca
    impactos = [t for nome, t in eventos if nome.lower().startswith("impact")]
    exigir(impactos, "Movimento do PoE sem impacto")
    return {"impacto": impactos[0], "ultimo": impactos[-1]}[marca]


def volta_de(golpe):
    """Nome da volta (_out) do golpe-base, ou None."""
    return next((v for v, g in VOLTAS.items() if g == golpe), None)


def golpe_refeito(anims, eventos, nome_poe, anc, total, com_volta):
    """(animação refeita no comprimento `total`, corte): impacto nas âncoras; com volta, o golpe termina depois
    do impacto, no ritmo natural do PoE, no último quadro (o resto do movimento fica para a volta)."""
    ancoras = [(_marca(eventos[nome_poe], m), f) for m, f in anc]
    fim = 1.0
    if com_volta:
        u, f = ancoras[-1]
        fim = min(1.0, u + (total - f) / (anims[nome_poe][0] * QUADROS_POR_SEGUNDO))
    return reamostrar(anims[nome_poe], 0.0, ancoras, total, fim), fim


def golpe_no_tempo(nome_sm, total, anims, eventos, totais_sm):
    """(animação refeita, nome do PoE) para os golpes de TEMPOS, VOLTAS, ESTICADAS e CORRIDAS (ou None)."""
    if nome_sm in TEMPOS:
        nome_poe, anc = TEMPOS[nome_sm]
        return golpe_refeito(anims, eventos, nome_poe, anc, total, volta_de(nome_sm) is not None)[0], nome_poe
    if nome_sm in VOLTAS:
        golpe = VOLTAS[nome_sm]
        nome_poe, anc = TEMPOS[golpe]
        _, corte = golpe_refeito(anims, eventos, nome_poe, anc, totais_sm[golpe], True)
        return reamostrar(anims[nome_poe], corte, [], total), nome_poe
    if nome_sm in ESTICADAS:
        return reamostrar(anims[ESTICADAS[nome_sm]], 0.0, [(1.0, total)], total), ESTICADAS[nome_sm]
    if nome_sm in CORRIDAS:
        return reamostrar(anims["run"], 0.0, [(1.0, total)], total), "run"
    return None


def montar_pacote(b, base_pac, cabecalho_textura, max_triangulos=2000, sons=None):
    """g_sm.psp com o XLR8 do PoE: malha com os pesos originais, esqueleto e animações do PoE."""
    import cd_chama
    import cd_cipo
    import cd_rath as ra
    pacote = cd_chama.pacote
    P = pacote.ler(base_pac)
    sm_esq = ac.ler_esqueleto(bytes(P[12][0][1]))
    altura_base = max(p[1] for p, _ in cd_chama.corpo_psp(P))
    ossos_poe, mundo_ligacao = esqueleto_poe(b)
    conv = Conversao(ossos_poe, altura_base / max(p[1] for p in mundo_ligacao))
    # malha
    malhas, pesos_de = malha_poe(b, conv)
    tris, pixels = atlas(malhas)
    limite = max_triangulos
    if GORRO:
        # o corpo é reduzido ANTES (o redutor junta vértices pela menor perda de forma, e o pompom, pequeno e
        # fechado, sumiria primeiro); depois entra o gorro inteiro, sem outra redução
        import cd_reduzir
        v, _, faces = encaixe_nativo(pesos_de)(tris)
        faces = cd_reduzir.reduzir([r[:3] for r in v], faces, max_triangulos)
        tris = [[(v[i][:3], (v[i][9], v[i][10])) for i in f] for f in faces]
        cabeca = conv.novo[next(k for k, o in enumerate(ossos_poe) if o["nome"] == "D_head")]
        tris, pixels, n_gorro = com_gorro(tris, pixels, pesos_de, cabeca)
        limite = len(tris)
        print("Gorro de Papai Noel: %d triângulos na cabeça (corpo %d)" % (n_gorro, len(faces)))
    pac = cd_chama.montar(base_pac, tris, pixels, nome="xlr8_poe", cabecalho=cabecalho_textura,
                          encaixe=encaixe_nativo(pesos_de), max_triangulos=limite)
    # esqueleto
    por_nome = {ossos_poe[k]["nome"]: i for i, k in enumerate(conv.ordem)}
    encaixes = []
    for enc in sm_esq["encaixes"]:
        e = bytearray(enc)
        exigir(e[28] in ENCAIXES, "Ponto de encaixe desconhecido no Macaco-Aranha")
        e[28] = por_nome[ENCAIXES[e[28]]]
        encaixes.append(bytes(e))
    esq = ac.gravar_esqueleto(sm_esq["codigo"], conv.ossos_cosmic(), encaixes, sm_esq["b4"], sm_esq["extra"])
    # animações
    anims = animacoes_poe(b)
    for nome_poe, teto in TETO.items():
        anims[nome_poe] = achatar(anims[nome_poe], teto)
    trilhas_sm = [bytes(z) for _, z in P[9]]
    cab_sm = {ac.ler_cabecalho(bytes(c))["nome"]: bytes(c) for _, c in P[13]}
    codigo_sm = {ac.ler_cabecalho(bytes(c))["nome"]: h for h, c in P[13]}
    todas = set(GOLPES) | set(TEMPOS) | set(VOLTAS) | set(ESTICADAS) | CORRIDAS | EXPLORACAO
    x_ossos = conv.ossos_cosmic()
    exigir(set(cab_sm) <= todas, "Animação do Macaco-Aranha sem equivalente: %s" % (set(cab_sm) - todas))
    eventos = eventos_poe(b)
    totais_sm = {n: _ultimo_quadro(trilhas_sm, ac.ler_cabecalho(c)["canais"]) for n, c in cab_sm.items()}
    tr = Trilhas()
    cabecalhos = []
    convertidas = {}
    usadas = set()
    for nome_sm, c_sm in sorted(cab_sm.items()):
        x = ac.ler_cabecalho(c_sm)
        no_tempo = golpe_no_tempo(nome_sm, totais_sm[nome_sm], anims, eventos, totais_sm)
        if nome_sm in EXPLORACAO:
            # mesmo comprimento: os eventos (sons de agarrar, momento da teia) ficam como estão
            canais = redirecionar(sm_esq["ossos"], x, trilhas_sm, x_ossos, tr)
            nome_poe, fator = "(Macaco-Aranha)", 1.0
        elif no_tempo:
            # mesmo comprimento do Macaco-Aranha: os eventos (acerto, janelas do combo) ficam nos quadros dele
            anim, nome_poe = no_tempo
            canais = converter_animacao(conv, anim, tr, 5e-6, 5e-4)
            fator = 1.0
        else:
            nome_poe = GOLPES[nome_sm]
            exigir(nome_poe in anims, "Animação do PoE ausente: " + nome_poe)
            if nome_poe not in convertidas:
                convertidas[nome_poe] = converter_animacao(conv, anims[nome_poe], tr, 5e-6, 5e-4)
            canais = convertidas[nome_poe]
            fator = None
        usadas.add(nome_poe)
        ev = -1
        if x["eventos"] >= 0:
            if fator is None:
                fator = (_ultimo_quadro(tr.lista, canais) or 1) / (totais_sm[nome_sm] or 1)
            golpe = VOLTAS.get(nome_sm, nome_sm)
            quais = membros(eventos[TEMPOS[golpe][0]]) if golpe in TEMPOS else set()
            evb = eventos_armas(_eventos_escalados(trilhas_sm[x["eventos"]], fator), quais)
            ev = tr.add(com_zona(evb) if nome_sm in TEMPOS and nome_sm not in SEM_ZONA else evb)
        cab = ac.gravar_cabecalho(x["nome"], sm_esq["codigo"], conv.numero, canais, ev, base=c_sm)
        # o código vem do próprio Macaco-Aranha: quase todos são crc32("spidermonkey_" + nome), mas o
        # "spidermonkey_01_lod0" usa o código do esqueleto (0x70810b48)
        cabecalhos.append((codigo_sm[x["nome"]], cab))
    # animação nova, só do XLR8: a corrida da supervelocidade do PoE (Atk_S_Idle, 4 quadros, corpo inclinado),
    # tocada pela tabela de animações da supervelocidade (cd_xlr8_turbo.py)
    def nova(nome_novo, anim, modelo, eventos_de=None, quais=(), zona=False):
        canais = converter_animacao(conv, anim, tr, 5e-6, 5e-4)
        ev = -1
        if eventos_de is not None and ac.ler_cabecalho(cab_sm[eventos_de])["eventos"] >= 0:
            evb = eventos_armas(trilhas_sm[ac.ler_cabecalho(cab_sm[eventos_de])["eventos"]], set(quais))
            ev = tr.add(com_zona(evb) if zona else evb)
        base = bytes(0x48) + cab_sm[modelo][0x48:]
        cabecalhos.append((zlib.crc32((PREFIXO + nome_novo).encode()),
                           ac.gravar_cabecalho(nome_novo, sm_esq["codigo"], conv.numero, canais, ev, base=base)))
    for nome_novo, nome_poe in ANIMS_NOVAS.items():
        nova(nome_novo, anims[nome_poe], "run_01")
        usadas.add(nome_poe)
    # tornado do R + triângulo: no comprimento e com os eventos das animações da fúria
    for nome_novo, (base, nome_poe, anc) in TORNADO.items():
        if anc is None:
            anim = reamostrar(anims[nome_poe], 0.0, [(1.0, totais_sm[base])], totais_sm[base])
        else:
            anim = golpe_refeito(anims, eventos, nome_poe, anc, totais_sm[base], False)[0]
        nova(nome_novo, anim, base, base)
        usadas.add(nome_poe)
    # furacão de chutes do R + triângulo: ritmo natural do PoE, eventos próprios (eventos_furacao)
    for nome_novo, (base, nome_poe, total, q_liga, q_desliga) in FURACAO.items():
        anc = [(_marca(eventos[nome_poe], "impacto"), q_liga), (_marca(eventos[nome_poe], "ultimo"), q_desliga)]
        canais = converter_animacao(conv, reamostrar(anims[nome_poe], 0.0, anc, total), tr, 5e-6, 5e-4)
        modelo_ev = trilhas_sm[ac.ler_cabecalho(cab_sm[base])["eventos"]]
        ev = tr.add(eventos_furacao(modelo_ev, q_liga, q_desliga, total, membros(eventos[nome_poe])))
        cabecalhos.append((zlib.crc32((PREFIXO + nome_novo).encode()),
                           ac.gravar_cabecalho(nome_novo, sm_esq["codigo"], conv.numero, canais, ev,
                                               base=bytes(0x48) + cab_sm[base][0x48:])))
        usadas.add(nome_poe)
    # variantes dos golpes: animação nova com outro golpe do PoE, nos eventos do golpe-base (e a volta dela)
    for nome_novo, golpe, nome_poe, anc in VARIANTES.values():
        volta = volta_de(golpe)
        anim, corte = golpe_refeito(anims, eventos, nome_poe, anc, totais_sm[golpe], volta is not None)
        quais = membros(eventos[nome_poe])
        nova(nome_novo, anim, golpe, golpe, quais, zona=True)
        if volta:
            nova(nome_novo + "_out", reamostrar(anims[nome_poe], corte, [], totais_sm[volta]), volta, volta, quais)
        usadas.add(nome_poe)
    exigir(sum(h == zlib.crc32((PREFIXO + ac.ler_cabecalho(c)["nome"]).encode()) for h, c in cabecalhos)
           >= len(cabecalhos) - 1, "Códigos de animação inesperados")
    trilhas9 = [(i, z) for i, z in enumerate(tr.lista)]
    novos = {12: _banco(12, [(P[12][0][0], esq)], 4), 13: _banco(13, cabecalhos, 4), 9: _banco(9, trilhas9, 3)}
    if sons is not None:
        import cd_sons_poe
        novos[24] = ra.banco(24, cd_sons_poe.bloco_sons(P[24], sons, cd_sons_poe.MAPAS["xlr8"]))
    subs = [(k, novos[k] if k in novos else pac[q:q + n]) for k, q, n in pacote.subpacotes(pac, "<")[1]]
    saida = ra.fechar(subs, pac)
    R = pacote.ler(saida)
    ra.conferir_pacote(R, P)
    exigir([h for h, _ in R[9]] == list(range(len(tr.lista))), "Ordem das trilhas mudou")
    print("XLR8 do PoE: %d ossos, %d animações (de %d do PoE), %d trilhas (%d bytes), pacote %d bytes (antes %d)"
          % (len(conv.ordem), len(cabecalhos), len(usadas), len(tr.lista), sum(len(z) for z in tr.lista),
             len(saida), len(base_pac)))
    return saida


def com_alcance(atk):
    """atk_sm.ddf com o alcance (campo 17) dos golpes de ALCANCE; só aumenta, nunca diminui."""
    novo = bytearray(atk)
    exigir(struct.unpack_from("<I", atk, 0)[0] == 0x1BADBABE and (len(atk) - 4) % 224 == 0, "atk_sm.ddf inesperado")
    mudados = 0
    for k in range((len(atk) - 4) // 224):
        o = 4 + 224 * k
        anim = struct.unpack_from("<I", atk, o + 4 * 8)[0]
        for nome, alcance in ALCANCE.items():
            if anim == zlib.crc32((PREFIXO + nome).encode()):
                antes = struct.unpack_from("<f", atk, o + 4 * 17)[0]
                struct.pack_into("<f", novo, o + 4 * 17, max(antes, alcance))
                mudados += 1
    exigir(mudados >= len(ALCANCE), "Golpes do Macaco-Aranha não encontrados no atk_sm.ddf")
    return bytes(novo), mudados


# campos do registro de golpe (tabela do EBOOT, ver docs/formatos.md): campo = posição/4 + 6
CAMPO_ATTACKDIST = 13
APROXIMACAO = 1.0           # travelAnimSpeed e travelSpeed (campos 20 e 21); 2,5 no teste 13 não mudou nada
# (teste 11: os campos 26..33 são só EFEITOS das armas; o preenchimento não ajudou e saiu no teste 13)
CAMPO_ARMA = {"L": 26, "R": 28, "LF": 30, "RF": 32}
ARMA_PADRAO = (0x8D0FBAAB, 0xFFF06ADF)
GIRATORIOS = {"atk_coop", "Atk_SH_Stop", "Atk_SH_Start"}     # especiais girando: mãos e pés


def membros_das_animacoes(b):
    """{código da animação do Cosmic: membros do XLR8 que batem} para os golpes refeitos com o PoE."""
    eventos = eventos_poe(b)
    crc = lambda nome: zlib.crc32((PREFIXO + nome).encode())

    def de(nome_poe):
        return {"L", "R", "LF", "RF"} if nome_poe in GIRATORIOS else membros(eventos[nome_poe])
    saida = {crc(n): de(p) for n, (p, _) in TEMPOS.items()}
    saida.update({crc(n): de(p) for n, _, p, _ in VARIANTES.values()})
    saida.update({crc(n): de(p) for n, (_, p, _) in TORNADO.items()})
    saida.update({crc(n): {"L", "R", "LF", "RF"} for n in FURACAO})      # gira: chutes, rabadas e mãos
    return saida


def golpes_ddf(atk, pac=None, membros_anim=None):
    """atk_sm.ddf do XLR8: variantes com animações novas (VARIANTES), o tiro de teia trocado pelo chute
    (TIRO_PARA_CHUTE, hoje vazio) e o alcance (campo 17 = attackdist) de cada golpe corpo a corpo igual à
    distância à frente do membro do XLR8 no quadro do acerto (no Macaco-Aranha o campo bate com a distância
    do membro dele: 0,8 x 0,67, 1,0 x 0,65, 1,8 x 2,13). Sem o pacote, usa a tabela fixa ALCANCE.
    Devolve (arquivo, texto do que mudou)."""
    novo = bytearray(atk)
    mudados = 0
    if pac is None:
        novo, mudados = com_alcance(atk)
        novo = bytearray(novo)
    regs = [struct.unpack_from("<56I", novo, 4 + 224 * k) for k in range((len(novo) - 4) // 224)]
    crc = lambda nome: zlib.crc32((PREFIXO + nome).encode())
    for k, (nome_novo, golpe, _, _) in VARIANTES.items():
        exigir(regs[k][8] == crc(golpe), "Registro %d do atk_sm.ddf não é do golpe %s" % (k, golpe))
        struct.pack_into("<I", novo, 4 + 224 * k + 4 * 8, crc(nome_novo))
        volta = volta_de(golpe)
        if volta:
            exigir(regs[k][9] == crc(volta), "Registro %d sem a volta %s" % (k, volta))
            struct.pack_into("<I", novo, 4 + 224 * k + 4 * 9, crc(nome_novo + "_out"))
    por_id = {r[0]: k for k, r in enumerate(regs)}
    for tiro, chute in TIRO_PARA_CHUTE.items():
        exigir(tiro in por_id and chute in por_id, "Registros do tiro de teia/chute não encontrados")
        t, c = regs[por_id[tiro]], list(struct.unpack_from("<56I", novo, 4 + 224 * por_id[chute]))
        exigir(t[8] == crc("spidershot_01") and c[8] == crc("monkeykick_01"), "Tiro de teia/chute inesperados")
        for campo in CAMPOS_DO_TIRO:
            c[campo] = t[campo]
        struct.pack_into("<56I", novo, 4 + 224 * por_id[tiro], *c)
    for tiro, furia in TIRO_PARA_TORNADO.items():
        exigir(tiro in por_id and furia in por_id, "Registros do tiro de teia/fúria não encontrados")
        t, c = regs[por_id[tiro]], list(struct.unpack_from("<56I", novo, 4 + 224 * por_id[furia]))
        exigir(t[8] == crc("spidershot_01") and c[8] == crc("frenzy_01") and c[7] == crc("frenzy_travel_01"),
               "Tiro de teia/fúria inesperados")
        for campo in CAMPOS_DO_TIRO:
            c[campo] = t[campo]
        c[7], c[8] = crc("xlr8_tornado_trav"), crc("xlr8_tornado")
        struct.pack_into("<56I", novo, 4 + 224 * por_id[tiro], *c)
    for tiro, chute in TIRO_PARA_FURACAO.items():
        exigir(tiro in por_id and chute in por_id, "Registros do tiro de teia/chute não encontrados")
        t, c = regs[por_id[tiro]], list(struct.unpack_from("<56I", novo, 4 + 224 * por_id[chute]))
        exigir(t[8] == crc("spidershot_01") and c[8] == crc("monkeykick_01") and t[40] == zlib.crc32(b"special3")
               and c[40] == zlib.crc32(b"special4"), "Tiro de teia/chute inesperados")
        for campo in (*CAMPOS_DO_TIRO, *ATRIBUTOS):
            c[campo] = t[campo]
        c[7], c[8], c[9] = 0, crc(next(iter(FURACAO))), 0          # sem aproximação, sem volta
        struct.pack_into("<56I", novo, 4 + 224 * por_id[tiro], *c)
    # Armas do registro (campos 26/27 mão esquerda, 28/29 direita, 30/31 pé esquerdo, 32/33 pé direito; cada um =
    # efeito ao ligar/desligar): os golpes normais do Macaco-Aranha deixam tudo vazio e acertam com as MÃOS; o único
    # que acerta com o pé, o chute do macaco, preenche o pé direito com (0x8d0fbaab, 0xfff06adf). Sem isso os
    # chutes do XLR8 só pegavam quando ele chegava tão perto que as mãos encostavam (teste 10).
    feitos = 0
    if membros_anim:
        for k in range(len(regs)):
            o = 4 + 224 * k
            anim = struct.unpack_from("<I", novo, o + 4 * 8)[0]
            for m in sorted(membros_anim.get(anim, ())):
                campo = CAMPO_ARMA[m]
                if struct.unpack_from("<2I", novo, o + 4 * campo) == (0, 0):
                    struct.pack_into("<2I", novo, o + 4 * campo, *ARMA_PADRAO)
                    feitos += 1
    if pac is not None:
        # attackdist (campo 13) = distância em que o personagem para para golpear: no Macaco-Aranha bate com a
        # distância do membro dele no acerto (1,0 x 0,67, 2,0 x 2,13, 0,4 x 0,28); no XLR8, a medida nele.
        # (Os golpes com 0, como a investida e o contra-ataque, que vão até o alvo, ficam com 0.)
        dist = alcances(pac)
        for k in range(len(regs)):
            o = 4 + 224 * k
            anim = struct.unpack_from("<I", novo, o + 4 * 8)[0]
            antes = struct.unpack_from("<f", novo, o + 4 * CAMPO_ATTACKDIST)[0]
            normal = struct.unpack_from("<I", novo, o + 4 * 40)[0] == zlib.crc32(b"attack")
            if anim in dist and normal and antes > 0:
                struct.pack_into("<f", novo, o + 4 * CAMPO_ATTACKDIST, round(max(0.4, dist[anim]), 2))
                mudados += 1
    # aproximação até o alvo (travelAnimSpeed 20 e travelSpeed 21, 1,0 em todos): como na supervelocidade, em que o
    # XLR8 "acertava bem mais" (testes 9 a 12)
    for k in range(len(regs)):
        o = 4 + 224 * k
        exigir(struct.unpack_from("<2f", novo, o + 4 * 20) == (1.0, 1.0), "Velocidade de aproximação inesperada")
        struct.pack_into("<2f", novo, o + 4 * 20, APROXIMACAO, APROXIMACAO)
    texto = ("%d distâncias de golpe, aproximação x%.1f, %d armas ligadas, %d variantes com golpes do PoE, "
             "tiro de teia -> furacão de chutes (%d níveis)") % (mudados, APROXIMACAO, feitos, len(VARIANTES),
                                                                len(TIRO_PARA_FURACAO))
    return bytes(novo), texto


SONS_OUTROS = ("chama", "quatro")      # outros heróis que ganham os sons do PoE (cd_sons_poe.py)


NATAL = True        # gorro de Papai Noel em todos os personagens e presentes (cd_gorro.py)
QUATRO_MELHOR = True   # Quatro Braços mais nítido e mais leve (cd_quatro.saidas_melhor, precisa do g_fa.ps3)


def gerar(poe_iso, base_iso, destino, turbo=True, natal=NATAL, natal_pacotes=None):
    """Copia a ISO e troca todas as cópias do g_sm.psp (global e fases) pelo XLR8 do PoE.
    turbo: também põe a supervelocidade no R + bolinha (cd_xlr8_turbo.py)."""
    import cd_chama
    import cd_iso
    import cd_rath as ra
    from pathlib import Path
    b = cd_poe.bloco_herois(poe_iso)
    with open(base_iso, "rb") as f:
        indice = cd_iso.listar(f)
        copias = sorted(n for n in indice if n.endswith("/g_sm.psp"))
        base_pac = ra.ler_arquivo(f, indice, copias[0])
        exigir(all(ra.ler_arquivo(f, indice, n) == base_pac for n in copias), "Cópias do g_sm.psp diferentes")
        sf = cd_chama.pacote.ler(ra.ler_arquivo(f, indice, "g_sf.psp"))
        tex_sf, = struct.unpack_from("<I", dict(sf[4])[sf[22][0][0]], 176)
        cabecalho = dict(sf[0])[tex_sf]
        nome_atk = next(n for n in indice if n.endswith("global/scripts/atk_sm.ddf"))
        atk_base = ra.ler_arquivo(f, indice, nome_atk)
        novos = {}
        # sons do PoE: XLR8 (banco no pacote dele, montado abaixo), Chama e Quatro Braços; falas do Macaco-Aranha
        # e do Fogo Fátuo caladas
        import cd_r4s
        import cd_sons_poe
        with open(poe_iso, "rb") as fp:
            ip = cd_iso.listar(fp)
            n4 = next(n for n in ip if n.endswith("/" + cd_poe.ARQUIVO_HEROIS))
            fp.seek(ip[n4][1] * 2048)
            blocos_poe = cd_r4s.abrir(fp.read(ip[n4][2]))
        sons = cd_sons_poe.sons_heroi(blocos_poe, "xlr8")
        outros, resumo = cd_sons_poe.saidas(f, indice, blocos_poe, SONS_OUTROS)
        novos.update(outros)
        caladas = cd_sons_poe.falas_caladas(f, indice, ("xlr8",) + SONS_OUTROS, novos)
        print("Sons do PoE: xlr8: %d sons; %s; falas caladas em %d fases"
              % (len(cd_sons_poe.MAPAS["xlr8"]), "; ".join(resumo), caladas))
        if turbo:
            import cd_xlr8_turbo
            novos.update(cd_xlr8_turbo.saidas(f, indice))
            print("Velocidade %.1f; supervelocidade x%.1f no R + bolinha (sem o chute do macaco); raio de acerto %.1f"
                  % (cd_xlr8_turbo.VELOCIDADE, cd_xlr8_turbo.FATOR, cd_xlr8_turbo.RAIO_ALVO))
    novo = montar_pacote(b, base_pac, cabecalho, sons=sons)
    novos.update({n: novo for n in copias})
    novos[nome_atk], texto = golpes_ddf(atk_base, novo)
    print("Golpes (atk_sm.ddf): " + texto)
    if QUATRO_MELHOR:
        import cd_quatro                        # Quatro Braços: textura 128x256 e animações enxugadas (antes do gorro)
        with open(base_iso, "rb") as f:
            melhor = cd_quatro.saidas_melhor(f, indice, novos)
        novos.update(melhor)
        print("Quatro Braços: " + ("textura %dx%d, animações enxugadas, %d bytes" % (*cd_quatro.TEXTURA,
              len(next(iter(melhor.values())))) if melhor else "sem mudança (sem g_fa.ps3 ou sem o modelo do PS3)"))
    if natal:
        import cd_gorro
        with open(base_iso, "rb") as f:
            gorros, resumo = cd_gorro.saidas(f, indice, novos, natal_pacotes)
            novos.update(gorros)
            if natal_pacotes is None:          # Ben, inimigos, chefes e civis (fases e cenas especiais)
                outros, resumo2 = cd_gorro.saidas_fases(f, indice, novos)
                novos.update(outros)
                resumo += resumo2
                import cd_textos_natal                # história de Natal nas legendas (se houver o arquivo)
                legendas, texto = cd_textos_natal.saidas(f, indice)
                novos.update(legendas)
                resumo.append(texto)
                import cd_legendas                    # legendas maiores e nítidas (fonte grande)
                novos.update(cd_legendas.saidas(f, indice, novos))
                resumo.append("legendas com a fonte \"%s\"" % cd_legendas.TAMANHO)
                import cd_neve                        # neve em Paris (no lugar da chuva) e na luta final
                novos.update(cd_neve.saidas(f, indice, novos))
                resumo.append("neve em Paris e na luta contra o Gigante")
                import cd_fonte                       # fonte legível no lugar da ben10.ttf (se houver a Roboto)
                fonte, texto = cd_fonte.saidas(f, indice, novos=novos)
                novos.update(fonte)
                resumo.append(texto)
        print("Natal (cd_gorro.py):\n  " + "\n  ".join(resumo))
    ra.gravar(Path(base_iso), Path(destino), indice, novos, ())


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "conferir":
        conferir(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 5 and sys.argv[1] == "gerar":
        gerar(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print(__doc__)
