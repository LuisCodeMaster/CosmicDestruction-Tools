"""Rath (do Xbox 360) e Quatro Braços (do PS3) na ISO PT-BR com o mod Gigante.

Uso: python cd_quatro.py xbox.iso ps3.iso psp_ptbr.iso saida.iso [--caixas] [--slots]

No jogo: Tartagira + R + SELECT = Rath; Humungossauro + R + SELECT = Quatro Braços.
O cadastro, a transformação e os golpes do Quatro Braços estão no próprio disco do PSP
(gld_w32.ds, atk_fa.ddf, char.ddf, snd_psp/fourarm); do PS3 vêm o modelo, a textura,
o esqueleto e as animações.
"""
import argparse
from pathlib import Path
import struct
import zlib

import cd_analisador
import cd_iso
import cd_ps3 as pacote
import cd_rath as ra
import cd_cheats
import cd_scripts as vm
import cd_semgigante
import cd_slots
import cd_xiso

FA = vm.crc("fourarms")          # campo da tabela de personagens
NUMERO = 19                      # o Rath é a forma 18
VIRAR = 0x39a05949
GOLPES = 0x2c00026b
CORPO = 0x8f53d987               # registro do corpo no xbx.ddf
CAMPO_HM = 0xe201c289            # campo do Humungossauro (o que carrega g_hm)
CAMPO_TS = vm.crc("terraspin")
HABILIDADES_HM = 0x2110921c      # inclui empurrar caixa (32), que Rath e Quatro Bra?os n?o t?m
ATALHO = vm.crc("cd_fa_atalho")
TRIANGULOS = 1900                # o do PS3 tem quase 6000
exigir = ra.exigir


# ---------- modelo do PS3 ----------

def malha_ps3(registro):
    """Vértices (11 floats: posição, normal, ?, textura) e triângulos de um registro de malha."""
    layout, n = struct.unpack_from(">II", registro)
    ni, = struct.unpack_from(">I", registro, 12)
    end_v, end_i, origem = (struct.unpack_from("<I", registro, p)[0] for p in (8, 16, 24))
    iv, ii = end_v - origem + 372, end_i - origem + 372
    exigir(layout & 15 == 11 and iv + 44*n <= ii and ii + 2*ni == len(registro), "Malha do PS3 inesperada")
    brutos = [registro[iv+44*k:iv+44*k+44] for k in range(n)]
    tris = list(struct.iter_unpack(">3H", registro[ii:]))
    exigir(max(max(t) for t in tris) < n, "Triângulo fora da malha")
    return brutos, tris


def pesos_ps3(pele, brutos, ossos):
    """A pele do PS3 é uma lista (posição+normal, influências) em outra ordem que a da malha."""
    chaves = {b[:24] for b in brutos}
    achados = {}
    q = 96
    while q + 28 <= len(pele):
        chave = pele[q:q+24]
        if chave not in chaves:
            exigir(pele[q:q+4] == bytes(4), "Pele do PS3 inesperada")
            q += 4
            continue
        primeiro, = struct.unpack_from(">I", pele, q+24)
        if primeiro < ossos:                                   # um osso só
            inf, tam = {primeiro: 1.0}, 28
        else:
            w = struct.unpack_from(">2f", pele, q+24)
            if abs(sum(w) - 1) < 0.02:                         # dois ossos
                inf, tam = dict(zip(struct.unpack_from(">2H", pele, q+32), w)), 36
            else:                                              # quatro ossos
                inf, tam = dict(zip(pele[q+40:q+44], struct.unpack_from(">4f", pele, q+24))), 44
        maiores = sorted((p for p in inf.items() if p[1] > 0), key=lambda p: -p[1])[:2]
        exigir(maiores and all(b < ossos for b, _ in maiores), "Peso com osso inválido")
        achados[chave] = dict(maiores)
        q += tam
    exigir(len(achados) == len(chaves), "A pele não cobre a malha")
    return [achados[b[:24]] for b in brutos]


# Textura do Quatro Braços: até o teste 35, 64x128 (cada bloco de 4x4 do nível 256x512 do PS3 virava um ponto).
# Agora 128x256 (o nível 256x512 decodificado inteiro e reduzido 2x2), 4 vezes mais pontos. O UV da malha tem 128
# passos (byte 0..127, como nas malhas do jogo), ou seja, 1 ponto na largura e 2 na altura; a textura do PS3 tem
# margem em volta das partes. O jogo aceita texturas de até 512x512 (gtex_s.psp). Custa ~24 KB, pagos com folga
# pelas animações enxugadas (enxugar_animacoes).
TEXTURA = (128, 256)


def textura_ps3(src, referencia, chave, larg=TEXTURA[0], alt=TEXTURA[1]):
    exigir(struct.unpack_from(">3H", src, 4) == (0x11c, 512, 1024), "Textura inesperada")
    mip = 128 + 512*1024//2            # o nível de 256x512, sem embaralhamento
    exigir(len(src) == mip + 256*512//2, "Textura incompleta")
    exigir(256 % larg == 0 and 512 % alt == 0 and 256 // larg == 512 // alt, "Tamanho de textura inválido")
    W, H = 256, 512
    cheia = [None] * (W * H)
    for k in range(W // 4 * H // 4):   # blocos DXT1 de 4x4, em linhas
        a, b, bits = struct.unpack_from("<HHI", src, mip + 8*k)
        u, v = ra.rgb565(a), ra.rgb565(b)
        if a > b:
            cores = [u, v] + [tuple((m*i + (3-m)*j)//3 for i, j in zip(u, v)) for m in (2, 1)]
        else:
            cores = [u, v, tuple((i+j)//2 for i, j in zip(u, v)), (0, 0, 0)]
        bx, by = k % (W // 4), k // (W // 4)
        for n in range(16):
            cheia[(4*by + n // 4) * W + 4*bx + n % 4] = cores[(bits >> (2*n)) & 3]
    f = W // larg                      # média de f x f pontos
    pixels = bytearray()
    for y in range(alt):
        for x in range(larg):
            amostras = [cheia[(f*y + j) * W + f*x + i] for j in range(f) for i in range(f)]
            pixels += bytes(sum(c) // len(amostras) for c in zip(*amostras)) + b"\xff"
    cab = bytearray(referencia[:128])
    struct.pack_into("<HH", cab, 6, larg, alt)
    cab[10], cab[11] = larg.bit_length() - 1, alt.bit_length() - 1
    struct.pack_into("<HHI", cab, 40, larg, alt, chave)
    return bytes(cab) + ra.cd_texturas.codificar(larg, alt, pixels, 8, True, bytes(1024))


# Animações: o PS3 guarda bem mais chaves que o PSP (o bloco 9 do Quatro Braços tinha 315 KB de trilhas, contra
# 220 KB do pacote inteiro de animações do Humungossauro). Tira as chaves que a interpolação entre as vizinhas
# reproduz (rotação: 1 - |q1.q2| < TOL_ROT, ~0,7 grau; posição/escala: TOL_POS), como no XLR8 do PoE. A tabela, a
# ordem e o número de trilhas ficam iguais (os cabeçalhos apontam pela posição); eventos ficam como estão.
TOL_ROT, TOL_POS = 2e-5, 1e-3


def _lerp(a, b, u, rot):
    if rot and sum(x * y for x, y in zip(a, b)) < 0:
        b = tuple(-y for y in b)                     # mesmo hemisfério (o caminho curto)
    v = tuple(x + (y - x) * u for x, y in zip(a, b))
    if rot:
        n = sum(x * x for x in v) ** 0.5 or 1.0
        v = tuple(x / n for x in v)
    return v


def _perto(a, b, rot):
    if rot:
        na = sum(x * x for x in a) ** 0.5 or 1.0
        nb = sum(x * x for x in b) ** 0.5 or 1.0
        return 1 - abs(sum(x * y for x, y in zip(a, b))) / (na * nb) < TOL_ROT
    return max(abs(x - y) for x, y in zip(a, b)) < TOL_POS


def _reduzir(chaves, rot):
    """Tira chaves sem perder forma: um trecho i..j só é aceito se TODAS as chaves do meio ficam dentro da
    tolerância da interpolação entre i e j. (A versão que só olhava as vizinhas acumulava erro em movimentos
    curvos: até 88 graus no Quatro Braços.)"""
    n = len(chaves)
    if n <= 1 or all(_perto(chaves[0][1], c[1], rot) for c in chaves):
        return chaves[:1]
    saida, i = [chaves[0]], 0
    while i < n - 1:
        j = i + 1
        while j + 1 < n:
            (fa, a), (fb, b) = chaves[i], chaves[j + 1]
            if not all(_perto(_lerp(a, b, (chaves[m][0] - fa) / ((fb - fa) or 1), rot), chaves[m][1], rot)
                       for m in range(i + 1, j + 1)):
                break
            j += 1
        saida.append(chaves[j])
        i = j
    return saida


def trilha_enxuta(z):
    import cd_anim_cosmic as ac
    t = ac.tipo(z)
    if t == ac.ROTACAO:
        k = ac.ler_rotacao(z)
        exigir(ac.gravar_rotacao(k) == z, "Trilha de rotação que não se regrava igual")
        return ac.gravar_rotacao(_reduzir(k, True))
    if t in (ac.POSICAO, ac.ESCALA):
        k = ac.ler_vetor(z)
        exigir(ac.gravar_vetor(k, t == ac.ESCALA) == z, "Trilha de posição que não se regrava igual")
        return ac.gravar_vetor(_reduzir(k, False), t == ac.ESCALA)
    return z


def enxugar_animacoes(pac):
    import cd_spav
    b9 = cd_spav.blocos(pac)[9]
    novo9 = cd_spav.regravar(b9, {h: trilha_enxuta for h, _, _, _ in cd_spav.entradas(b9)})
    exigir([(h, fl) for h, fl, _, _ in cd_spav.entradas(novo9)] == [(h, fl) for h, fl, _, _ in cd_spav.entradas(b9)],
           "A tabela das trilhas mudou")
    return cd_spav.regravar(pac, {9: novo9})


G_FA_PS3 = "cd_trabalho/fa/g_fa.ps3"     # o pacote do Quatro Braços do PS3, extraído (fora do GitHub)


def saidas_melhor(f, indice, novos=None, caminho_ps3=G_FA_PS3):
    """{caminho: g_fa.psp melhorado} para todas as cópias (vazio se a ISO não tem o Quatro Braços ou se falta o
    pacote do PS3). Tem de vir ANTES do gorro (cd_gorro põe as cores do gorro na textura)."""
    novos = novos or {}
    copias = sorted(n for n in indice if n.endswith("/g_fa.psp"))
    if not copias or not Path(caminho_ps3).exists():
        return {}
    pac = novos.get(copias[0]) or ra.ler_arquivo(f, indice, copias[0])
    if 0xDC07749A not in dict(pacote.ler(pac)[0]):
        return {}                                   # o g_fa.psp original do PSP (sem o modelo do PS3)
    novo = melhorar(pac, Path(caminho_ps3).read_bytes())
    return {n: novo for n in copias}


def melhorar(pac, ps3, textura_id=0xDC07749A):
    """g_fa.psp já montado (de qualquer versão) com a textura em TEXTURA e as animações enxugadas."""
    import cd_spav
    x = pacote.ler(ps3)
    b0 = cd_spav.blocos(pac)[0]
    antiga = cd_spav.itens(b0)[textura_id][0]
    cor = textura_ps3(dict(x[0])[textura_id], antiga, textura_id)
    pac = cd_spav.regravar(pac, {0: cd_spav.regravar(b0, {textura_id: cor})})
    return enxugar_animacoes(pac)


def montar_pacote(ps3, hm, ataques, personagem, fev, fsb):
    exigir(ps3[:4] == b"vaps" and hm[:4] == b"spav", "Plataformas incorretas")
    x, p = pacote.ler(ps3), pacote.ler(hm)
    raiz, pele = x[22][0]
    antigo = p[22][0][0]
    textura_id = 0xdc07749a
    pos = personagem.index(b"character_fourarms\0")
    exigir(struct.unpack_from("<I", personagem, pos+36)[0] == raiz and
           struct.pack("<I", x[12][0][0]) in personagem[pos+40:pos+120], "char.ddf incompatível")
    anims = dict(x[13])
    for golpe in struct.iter_unpack("<56I", ataques[4:]):
        exigir(golpe[8] in anims and (not golpe[9] or golpe[9] in anims), "Animação ausente")

    brutos, tris = malha_ps3(dict(x[4])[raiz])
    ossos, = struct.unpack_from(">H", x[12][0][1])
    v = [struct.unpack(">11f", b) for b in brutos]
    exigir(all(0 <= r[9] <= 2 and 0 <= r[10] <= 2 for r in v), "Coordenadas de textura fora da faixa")
    desc, dados = ra.empacotar(v, pesos_ps3(pele, brutos, ossos), tris, dict(p[4])[antigo],
                               textura_id, TRIANGULOS)
    cor = textura_ps3(dict(x[0])[textura_id], dict(p[0])[0x2370b0d], textura_id)

    itens = {k: [(h, z) for h, z in p[k] if h != antigo] for k in (0, 3, 4)}
    itens[0].append((textura_id, cor))
    itens[3].append((raiz, struct.pack("<4I", 0xff0000, 0xffffffff, raiz, 0)))
    itens[4].append((raiz, desc))
    itens[22] = [(raiz, dados)]
    # sons do próprio disco do PSP, com o cabeçalho do bloco 24 nativo
    chave = zlib.crc32(b"fourarm")
    exigir(x[24][0][0] == chave and fev[:4] == b"FEV1" and fsb[:4] == b"FSB4", "Sons inesperados")
    itens[24] = []
    for (h, modelo), carga in zip(p[24], (fev, fsb)):
        cab = bytearray(modelo[:32])
        struct.pack_into("<I", cab, 4, len(carga))
        cab[20:28] = cab[20:28].replace(struct.pack("<I", h), struct.pack("<I", chave))
        itens[24].append((chave, bytes(cab) + carga))

    subs = [(k, ra.banco(k, registros)) for k, registros in itens.items()]
    subs += [(k, hm[q:q+n]) for k, q, n in pacote.subpacotes(hm, "<")[1] if k == 14]
    subs += [(k, pacote.converter_sub(ps3, q, n, k))
             for k, q, n in pacote.subpacotes(ps3, ">")[1] if k in pacote.MANTER]
    resultado = enxugar_animacoes(ra.fechar(subs, hm))
    r = pacote.ler(resultado)
    exigir(len(r[13]) == len(x[13]) and len(r[9]) == len(x[9]), "Animações incompletas")
    ra.conferir_pacote(r, p)
    return resultado


# ---------- scripts ----------

def plataforma(psp, w32, ataques, arquivos_ddf):
    """Acrescenta o Quatro Braços ao gld_psp.ds que já tem o Rath."""
    w, p = ra.funcoes(w32), ra.funcoes(psp)
    ids = {g[0] for g in struct.iter_unpack("<56I", ataques[4:])}
    exigir(ids == {i[0] for _, op, _, i, _ in vm.ops_de(w[GOLPES][0]) if op == 5}, "Golpes diferentes")
    corpo, n = p[ra.TABELA]
    exigir(corpo.endswith(vm.instr(0x22, 1)) and vm.num(2, NUMERO) not in corpo, "Tabela incompatível")
    tabela = corpo[:-4] + vm.num(2, NUMERO) + vm.instr(0x19, 1, 2, 0, FA) + corpo[-4:]
    # as versões do gld_w32 cadastram o Rath e o Quatro Braços juntos
    novos = {ra.TABELA: (tabela, n), ra.REGISTRO: w[ra.REGISTRO], ra.MELHORIAS: w[ra.MELHORIAS],
             0x0fa12932: w[0x0fa12932], GOLPES: w[GOLPES]}
    virar = w[VIRAR][0]
    for a in (0x5d5a8175, 0xb1a243f0):
        exigir(struct.pack("<I", a) in virar and struct.pack("<I", a) in arquivos_ddf,
               "Definição ausente nos ddf do PSP")
    for a, b in [(0x8b8035f5, ra.FIM_VIRAR), (0x52725e1f, 0xd9ab274e), (0x3cdbef3d, 0xb702966c)]:
        exigir(struct.pack("<I", a) in virar, "Transformação diferente")
        virar = virar.replace(struct.pack("<I", a), struct.pack("<I", b))
    init = b"".join(vm.montar([vm.instr(7, 5, 0, 0, 0xe6db5005), vm.num(3, NUMERO),
                               vm.instr(0x18, 5, 3, 4), ("se_nao", 4, "criar"),
                               ("vai", "fim"), ("rotulo", "criar"), *vm.chamar0(ra.MELHORIAS),
                               vm.instr(0x17, 5, 4, 0, FA), vm.instr(0x1a, 5, 3, 4),
                               ("rotulo", "fim")]))
    novos[VIRAR] = (init + vm.realocar(virar, len(init)//4), 0)
    return ra.acrescentar(psp, novos)


def variante(corpo, h, campo, virar, tamanho):
    """Cópia de uma função do Gigante trocada para outro personagem."""
    novo = bytearray(corpo)
    for pos, op, (_, b, _), i, _ in vm.ops_de(corpo):
        if op == 0x17 and i[0] == vm.crc("waybig") and b != 17:      # r17: prévia do HUD do Ben
            struct.pack_into("<I", novo, pos+4, campo)
        if h == vm.F_GIG_PRONTO and op == 7 and i[0] == vm.TRANSF_GIGANTE:
            struct.pack_into("<I", novo, pos+4, virar)
            exigir(corpo[pos+8:pos+16] == vm.instr(0x20, 6, 8, 1, 7), "Callback inesperado")
            novo[pos+8:pos+16] = vm.instr(0x20, 6, 8, 0, 7)
        if h == vm.F_GIG_PRONTO and corpo[pos:pos+8] == vm.num(21, 1.6):
            novo[pos:pos+8] = vm.num(21, tamanho)
    return bytes(novo)


def controles(d):
    f = ra.funcoes(d)
    exigir(vm.F_GIG_ENTRAR in f and vm.F_GIG_PRONTO in f and vm.F_SELECT in f and
           struct.pack("<I", ra.ATALHO) not in d, "É necessário o mod com Gigante")
    personagens = ((ra.ATALHO, ra.RATH, ra.VIRAR, 1.2), (ATALHO, FA, VIRAR, 1.0))
    novos = {}
    for h in vm.FUNCOES_MOD:
        if h not in f:
            continue
        corpo, n = f[h]
        copias = [(marca, variante(corpo, h, campo, virar, tam)) for marca, campo, virar, tam in personagens]
        if all(c == corpo for _, c in copias):
            continue
        saida, base = b"", 0
        for marca, copia in copias:                      # se a marca estiver ligada, roda a cópia
            fim = base + 3 + len(copia)//4 + 1
            saida += vm.instr(7, 30, 0, 0, marca) + vm.instr(0x1f, 30, fim & 255, fim >> 8)
            saida += vm.realocar(copia, base + 3) + vm.RETORNA
            base = fim
        novos[h] = (saida + vm.realocar(corpo, base), n)
    exigir(vm.F_GIG_CARREGAR in novos and vm.F_GIG_PRONTO in novos, "Atalho incompatível")

    def com_prefixo(h, itens):
        corpo, n = novos.get(h, f[h])
        prefixo = b"".join(vm.montar(itens))
        novos[h] = (prefixo + vm.realocar(corpo, len(prefixo)//4), n)

    tabela = [vm.instr(7, 6, 0, 0, ra.TABELA), vm.instr(0x20, 6, 8, 0, 11),
              vm.instr(7, 6, 0, 0, vm.R_SEGURO), vm.instr(7, 12, 0, 0, vm.crc("gcurrentcharacter"))]

    def e_o(campo):                                      # r15 = R segurado e é esse alien
        return [vm.instr(0x17, 11, 13, 0, campo), vm.instr(0x10, 12, 13, 14), vm.instr(0x14, 6, 14, 15)]

    # entrada: decide o personagem pelo alien em que o Ben está
    com_prefixo(vm.F_GIG_ENTRAR, tabela + e_o(CAMPO_TS) + [vm.instr(8, 15, 0, 0, ra.ATALHO)]
                + e_o(CAMPO_HM) + [vm.instr(8, 15, 0, 0, ATALHO)])
    # R + SELECT como Humungossauro usa a mesma entrada (sem R continua indo para a Suprema)
    com_prefixo(vm.F_SELECT, tabela + e_o(CAMPO_HM) + [
        ("se_nao", 15, "normal"), *vm.chamar0(vm.F_GIG_ENTRAR), vm.RETORNA, ("rotulo", "normal")])
    return ra.acrescentar(d, novos)


# ---------- ISO ----------

def gerar(xbox, ps3, psp, destino, caixas=False, slots=False, cheats=False):
    disco = cd_xiso.Disco(xbox)
    try:
        arquivos = {c.lower(): (s, n) for c, s, n in disco.arquivos()}
        def ler_x(c):
            s, n = arquivos["global/" + c]
            return disco.ler(s, 0, n)
        g_ra, xds, xddf = ler_x("g_ra.xbx"), ler_x("scripts/gld_xbx.ds"), ler_x("scripts/xbx.ddf")
    finally:
        disco.f.close()
    leitor = cd_analisador.LeitorISO(str(ps3))
    lista = {c.lower(): (s, n) for c, s, n in cd_analisador.listar_iso(leitor)}
    s, n = lista["ps3_game/usrdir/global/g_fa.ps3"]
    g_fa = leitor.ler(s*2048, n)
    exigir(g_fa[:4] == b"vaps", "A ISO do PS3 precisa estar descriptografada")

    with psp.open("rb") as f:
        indice = cd_iso.listar(f)
        exigir(ra.PASTA+"g_ra.psp" not in indice, "Use a ISO PT-BR de entrada, sem personagens novos")
        def ler_p(nome):
            return ra.ler_arquivo(f, indice, nome)
        golpes_ra, golpes_fa = ler_p("scripts/atk_ra.ddf"), ler_p("scripts/atk_fa.ddf")
        hm, personagem = ler_p("g_hm.psp"), ler_p("scripts/char.ddf")
        gld = ra.plataforma(ler_p("scripts/gld_psp.ds"), xds, golpes_ra)
        pacote_ra = ra.montar_pacote(g_ra, hm, golpes_ra, personagem)
        pacote_fa = montar_pacote(g_fa, hm, golpes_fa, personagem,
                                  ler_p("snd_psp/fourarm.fev"), ler_p("snd_psp/fourarm.fsb"))
        corpos = ra.corpo_ddf(ler_p("scripts/psp.ddf"), xddf, dict(pacote.ler(pacote_ra)[13]))
        corpos = ra.corpo_ddf(corpos, xddf, dict(pacote.ler(pacote_fa)[13]), CORPO)
        saidas = {
            "scripts/gld_psp.ds": plataforma(gld, ler_p("scripts/gld_w32.ds"), golpes_fa,
                                             ler_p("scripts/player.ddf")),
            "scripts/globals.ds": controles(ler_p("scripts/globals.ds")),
            "scripts/psp.ddf": corpos,
            "g_ra.psp": pacote_ra,
            "g_fa.psp": pacote_fa,
        }
        if caixas:      # as habilidades do Humungossauro incluem empurrar caixa
            d = saidas["scripts/gld_psp.ds"]
            for h in (0xd2aa84cd, 0x3c47603a):
                exigir(d.count(struct.pack("<I", h)) == 1, "Habilidades não encontradas")
                d = d.replace(struct.pack("<I", h), struct.pack("<I", HABILIDADES_HM))
            saidas["scripts/gld_psp.ds"] = d
        if slots:       # Ben + R + SELECT: segunda página da roda com os dois
            saidas["scripts/globals.ds"] = cd_slots.aplicar(saidas["scripts/globals.ds"], cheats)
        if cheats:      # primus = Rath, classic = Quatro Braços; os atalhos antigos (alien + R + SELECT) saem do ar
            exigir(slots, "--cheats precisa de --slots")
            saidas["scripts/frontend.ds"] = cd_cheats.liberar_nos_cheats(ler_p("scripts/frontend.ds"))
            saidas["scripts/globals.ds"] = cd_semgigante.sem_gigante(saidas["scripts/globals.ds"])
    ra.gravar(psp, destino, indice, saidas, ("g_ra.psp", "g_fa.psp"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("xbox", "ps3", "psp", "destino"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--slots", action="store_true", help="Ben + R + SELECT troca a página da roda")
    parser.add_argument("--cheats", action="store_true",
                        help="Rath e Quatro Braços só depois dos cheats primus e classic (precisa de --slots)")
    parser.add_argument("--caixas", action="store_true", help="os dois também empurram caixas")
    gerar(**vars(parser.parse_args()))
