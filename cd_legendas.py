"""Legendas maiores e nítidas: as legendas do jogo, das cenas e dos vídeos passam a usar a fonte grande.
(psp.ddf + uma função nova no globals.ds + 27 instruções do EBOOT descriptografado do PPSSPP: ver TROCAS_EBOOT.)

Uso: python cd_legendas.py entrada.iso saida.iso

Onde fica (psp.ddf, campos pela tabela do EBOOT):
  - registro 0xb9ff3cbe (configuração da tela): grupo "subtitles" = y +0x28, x +0x2c, width +0x30, align +0x34,
    spacing +0x38, scale +0x3c (float), fontsize +0x40 e moviefontsize +0x44 (crc32 do nome do tamanho).
    Original: fontsize = "small" (legenda durante o jogo), moviefontsize = "normal" (legenda dos vídeos).
  - registro 0xba54d88d ("font"): bigsize +0x10 = 20, normalsize +0x14 = 16, smallsize +0x18 = 16 (pixels),
    capslock +0x1c = 1 (põe em maiúsculas o texto no tamanho "big"): desligado aqui, para a legenda ficar com
    maiúsculas e minúsculas como antes.
A fonte (global/ben10.ttf) é desenhada pela FreeType no tamanho pedido: trocar para "big" deixa a letra 25%
maior e nítida (o campo scale só estica a letra já desenhada, que borra). Os tamanhos em si não mudam, então os
menus continuam iguais. A cor do texto das legendas não tem campo no ddf (é fixa no jogo).
"""
import struct
import sys
import zlib
from pathlib import Path

import cd_rath as ra

exigir = ra.exigir
TELA = 0xB9FF3CBE
POS_FONTE, POS_FONTE_VIDEO = 0x40, 0x44
TAMANHO = "big"
# registro "font" (36 bytes): +0 nome do arquivo ("global/ben10"), +0x10/+0x14/+0x18 tamanhos big/normal/small,
# +0x1c capslock, +0x20 widescreenincrease. O capslock (1) deixa em MAIÚSCULAS o texto no tamanho "big" (teste 22:
# as legendas saíram em caixa alta; antes, no "small", não). O "big" só aparece em 3 lugares dos scripts.
FONTE = 0xBA54D88D
POS_CAPSLOCK = 0x1C
# Legenda das CENAS: antes de cada cena, os scripts das fases chamam a função 0xedeaaae0 do globals.ds, que faz
# overlay:setsubtitlepositioning(0.125, 0.15, 0.75, alinhamento) com 5 argumentos. A função nativa (EBOOT
# 0x08902be8) só usa fontsize/moviefontsize se vierem como 6º/7º argumentos; sem eles usa "normal" (16 px),
# ignorando o psp.ddf (depois da cena, resetsubtitles volta ao psp.ddf: por isso só a do jogo ficou grande).
# Aqui uma nova 0xedeaaae0 (a última definição vale) passa os dois tamanhos.
CENA = 0xEDEAAAE0
METODO_POSICAO = 0xEC4C8575
TAMANHO_CENAS = "big"


def crc(s):
    return zlib.crc32(s.encode())


def novo_psp_ddf(d, tamanho=TAMANHO):
    novo, achados = bytearray(d), set()
    q = 4
    while q + 24 <= len(d):
        h, tam = struct.unpack_from("<I", d, q)[0], struct.unpack_from("<I", d, q + 20)[0]
        if h == TELA:
            exigir(tam == 368, "Registro da tela com tamanho inesperado")
            fonte, video = struct.unpack_from("<2I", d, q + 24 + POS_FONTE)
            exigir(fonte in (crc("small"), crc(tamanho)) and video in (crc("normal"), crc(tamanho)),
                   "Tamanhos de fonte das legendas inesperados: %08x %08x" % (fonte, video))
            struct.pack_into("<2I", novo, q + 24 + POS_FONTE, crc(tamanho), crc(tamanho))
            # escala só dos vídeos (lida pelo EBOOT alterado, ver ESCALA_VIDEOS): campo livre, zerado no original
            atual = struct.unpack_from("<f", d, q + 24 + POS_ESCALA_VIDEOS)[0]
            exigir(atual == 0.0 or abs(atual - ESCALA_VIDEOS) < 1e-6 or 0.5 < atual < 3,
                   "Campo da escala dos vídeos não está livre")
            struct.pack_into("<f", novo, q + 24 + POS_ESCALA_VIDEOS, ESCALA_VIDEOS)
            achados.add(h)
        elif h == FONTE:
            exigir(tam == 36 and d[q + 24:q + 36] == b"global/ben10", "Registro da fonte inesperado")
            exigir(struct.unpack_from("<I", d, q + 24 + POS_CAPSLOCK)[0] in (0, 1), "capslock inesperado")
            struct.pack_into("<I", novo, q + 24 + POS_CAPSLOCK, 0)          # sem caixa alta
            achados.add(h)
        q += 24 + tam
    exigir(achados == {TELA, FONTE}, "Registros da tela/fonte não encontrados no psp.ddf")
    exigir(len(ra.registros_ddf(bytes(novo), "<")) == len(ra.registros_ddf(d, "<")), "psp.ddf inválido")
    return bytes(novo)


def novo_globals(d, tamanho=None):
    """globals.ds com uma nova 0xedeaaae0 que também passa o tamanho da fonte das legendas das cenas."""
    import cd_scripts as vm
    tamanho = tamanho or TAMANHO_CENAS
    _, funcs = vm.ler(d)
    defs = [x for x in funcs if x[1] == CENA]
    exigir(defs, "Função das legendas das cenas (0xedeaaae0) não encontrada")
    p, h, npar, fim = defs[-1]
    corpo = d[p + 16:fim]
    ops = vm.ops_de(corpo)
    if ops[-1][1] == 0x20 and ops[-1][2] == (0, 5, 7):
        return d                                   # (já tem os tamanhos)
    exigir(len(ops) == 8 and npar == 0 and ops[-1][1] == 0x20 and ops[-1][2] == (0, 5, 5) and
           ops[-2][1] == 0x17 and ops[-2][3] == (METODO_POSICAO,), "Função das legendas das cenas inesperada")
    novo = (corpo[:40] + vm.instr(0x05, 10, 0, 0, crc(tamanho)) + vm.instr(0x05, 11, 0, 0, crc(tamanho)) +
            corpo[40:56] + vm.instr(0x20, 0, 5, 7, 1))
    saida = bytearray(d) + vm.registro(CENA, 0, novo)
    struct.pack_into("<I", saida, 4, struct.unpack_from("<I", d, 4)[0] + 1)
    _, funcs2 = vm.ler(bytes(saida))
    exigir(len(funcs2) == len(funcs) + 1 and funcs2[-1][1] == CENA, "globals.ds inválido")
    o2 = vm.ops_de(bytes(saida)[funcs2[-1][0] + 16:funcs2[-1][3]])
    exigir(o2[-1][2] == (0, 5, 7) and [o[3] for o in o2[5:7]] == [(crc(tamanho),)] * 2, "Função nova inválida")
    return bytes(saida)


# Legenda dos VÍDEOS (FMV): o tocador desenha com a rotina 0x0890aa5c, que usa o tamanho guardado no objeto de
# tela (ponteiro em 0x0890-...: lw -26904 de 0x410000 relativo): +332 (jogo) ou +336 (vídeos, quando a marca
# de vídeo tocando está ligada). Quem grava esses campos é 0x088ff198, e duas partes do PRÓPRIO PROGRAMA a
# chamam com "normal" fixo nos dois tamanhos (posição 0,2/0,2, largura 0,6), além do valor padrão do
# setsubtitlepositioning. Só dá para mudar no EBOOT: o EBOOT.BIN da ISO é criptografado (~PSP), mas o PPSSPP
# aceita o EBOOT descriptografado (o que ele mesmo salva em PSP/SYSTEM/DUMP), do mesmo tamanho.
EBOOT_DUMP = str(ra.PPSSPP / "memstick" / "PSP" / "SYSTEM" / "DUMP" / "ULUS10542_EBOOT.BIN")
BASE_PRX, DESL_ARQ = 0x08804000, 0xA0
# (endereço, instrução original, instrução nova): crc32("normal") 0x218568e4 -> crc32("big") 0xd3fbe249
TROCAS_EBOOT = [
    (0x0887457C, 0x3C052185, 0x3C05D3FC), (0x08874590, 0x24A568E4, 0x24A5E249),   # lui/addiu a1 (a2 = a1)
    (0x088763D8, 0x3C052185, 0x3C05D3FC), (0x088763EC, 0x24A568E4, 0x24A5E249),
    (0x08902BEC, 0x3C072185, 0x3C07D3FC), (0x08902BF8, 0x24E768E4, 0x24E7E249),   # padrão do setsubtitlepositioning
]
# Legenda dos vídeos um pouco MAIOR que a do jogo: o jogo só tem 3 tamanhos (small/normal/big), então os vídeos
# usam a escala (que estica a letra) de um campo livre do registro da tela no psp.ddf (+0xe8, no meio de zeros
# sem campo nenhum), e o jogo continua com a de sempre (+0x3c). Rotina de desenho 0x0890aa5c, trecho
# 0x0890aad4..0x0890aaf0. ATENÇÃO: o EBOOT é um PRX relocável. O carregador soma o endereço de carga aos lui/lw
# de dados listados na tabela de relocação, e uma instrução trocada nessas posições é corrompida ao carregar
# (testes 30/31: a legenda dos vídeos saía da tela; teste 32: os menus foram para a direita). Por isso o par
# relocado lui a1,0x41 / lw a1,-20284(a1) (marca de vídeo tocando) fica como está, e só o resto muda:
#   lwc1 f12,60(a1) (escala do jogo) / lui a1 / lw a1 (marca) / lwc1 f20,328(a0) / beq a1,zero,+2 /
#   lw a1,152(a0) (registro da tela de novo) / lwc1 f12,0xe8(a1) (escala dos vídeos, só com vídeo) /
#   lw a1,332(a0) (fonte: +332 e +336 são os dois "big")
ESCALA_VIDEOS = 1.2
POS_ESCALA_VIDEOS = 0xE8
TROCAS_EBOOT += [
    (0x0890AAE0, 0x10A00003, 0xC4940148), (0x0890AAE4, 0xC4940148, 0x10A00002),
    (0x0890AAE8, 0x10000002, 0x8C850098), (0x0890AAEC, 0x8C850150, 0xC4AC0000 | POS_ESCALA_VIDEOS),
]
# Centralização com escala quebrada. A rotina que mede a largura da linha para alinhar (0x088f2924) soma
# avanço x int(escala) (1,2 vira 1), mas a que desenha (0x088f2b18) soma int(avanço x escala): com 1,2 a linha
# era centralizada como se fosse 20% mais estreita. Trecho 0x088f29dc..0x088f2a48 reescrito no mesmo espaço
# (a escolha entre caractere normal e de controle ficou mais curta; o lui a0,0x4 relocado de 0x088f29f0 fica):
#   controle (1..4, 16..29): igual ao original;  normal: t0 = avanço, t1 = marca de vídeo tocando;
#   com vídeo: int(avanço x escala) (o mesmo do desenho);  sem vídeo: int(avanço x int(escala)) = o original,
#   então menus e jogo (que podem usar escalas quebradas) ficam exatamente como antes.
# A marca é lida pelo endereço JÁ relocado (instrução nova não é relocada): 0x0040b0c4 + base 0x08804000.
END_MARCA_VIDEO = 0x0040B0C4 + BASE_PRX
_hi, _lo = (END_MARCA_VIDEO + 0x8000) >> 16, END_MARCA_VIDEO & 0xFFFF
TROCAS_EBOOT += [
    (0x088F29DC, 0x2E050001, 0x2605FFFF), (0x088F29E0, 0x14A00004, 0x2CA50004),   # addiu a1,s0,-1 / sltiu a1,4
    (0x088F29E4, 0x00402025, 0x14A00008), (0x088F29E8, 0x2E050005, 0xC6CC0010),   # bne -> controle / lwc1 f12
    (0x088F29EC, 0x54A00007, 0x2605FFF0),                                         # addiu a1,s0,-16 (29f0 fica)
    (0x088F29F4, 0x2E050010, 0x2CA5000E), (0x088F29F8, 0x14A0000D, 0x14A00003),   # sltiu a1,14 / bne -> controle
    (0x088F29FC, 0x2E05001E, 0x3C090000 | _hi), (0x088F2A00, 0x50A0000C, 0x8D290000 | _lo),   # t1 = marca
    (0x088F2A04, 0xC6CC0010, 0x1000000A),                                         # b 0x088f2a30
    (0x088F2A30, 0xC6CC0010, 0x90480008), (0x088F2A34, 0x90840008, 0x44880000),   # lbu t0,8(v0) / mtc1 t0,f0
    (0x088F2A38, 0x4600630D, 0x1520FFF8), (0x088F2A3C, 0x44056000, 0x46800020),   # bnez t1 -> 2a1c / cvt f0
    (0x088F2A40, 0x00850018, 0x4600630D), (0x088F2A44, 0x00002012, 0x1000FFF5),   # trunc f12 / b 2a1c
    (0x088F2A48, 0x02642021, 0x46806320),                                         # cvt.s.w f12
]


import cd_neve  # noqa: E402  (limite de flocos da neve: o EBOOT é um só, montado aqui)
TROCAS_EBOOT += cd_neve.TROCAS_EBOOT


def relocados(dump):
    """Endereços (já com a base) das instruções que o carregador altera (tabela de relocação do PRX)."""
    phoff, shoff = struct.unpack_from("<2I", dump, 0x1C)
    phnum, = struct.unpack_from("<H", dump, 0x2C)
    shnum, = struct.unpack_from("<H", dump, 0x30)
    segs = [struct.unpack_from("<I", dump, phoff + 32 * i + 8)[0] for i in range(phnum)]   # p_vaddr
    saida = set()
    for i in range(shnum):
        tipo, _, _, off, tam = struct.unpack_from("<5I", dump, shoff + 40 * i + 4)
        if tipo == 0x700000A0:
            for k in range(off, off + tam, 8):
                o, info = struct.unpack_from("<2I", dump, k)
                saida.add(BASE_PRX + segs[(info >> 8) & 0xFF] + o)     # segmento da instrução + deslocamento
    return saida


def novo_eboot(dump):
    exigir(dump[:4] == b"\x7fELF", "O EBOOT de referência tem que ser o descriptografado (dump do PPSSPP)")
    rel = relocados(dump)
    ruins = ["%08x" % end for end, antes, depois in TROCAS_EBOOT if end in rel and antes != depois]
    exigir(not ruins, "Troca em instrução relocada (seria corrompida ao carregar): " + ", ".join(ruins))
    novo = bytearray(dump)
    for end, antes, depois in TROCAS_EBOOT:
        p = end - BASE_PRX + DESL_ARQ
        atual = struct.unpack_from("<I", novo, p)[0]
        exigir(atual in (antes, depois), "Instrução inesperada no EBOOT em %08x: %08x" % (end, atual))
        struct.pack_into("<I", novo, p, depois)
    return bytes(novo)


def saidas(f, indice, novos=None, eboot=EBOOT_DUMP):
    """{caminho: arquivo novo} para o psp.ddf, o globals.ds e (se houver o dump) o EBOOT.BIN."""
    novos = novos or {}
    saida = {}
    for fim, funcao in (("global/scripts/psp.ddf", novo_psp_ddf), ("global/scripts/globals.ds", novo_globals)):
        nome = next(n for n in indice if n.endswith(fim))
        saida[nome] = funcao(novos.get(nome) or ra.ler_arquivo(f, indice, nome))
    if eboot and Path(eboot).exists():
        nome = "psp_game/sysdir/eboot.bin"
        exigir(len(Path(eboot).read_bytes()) <= indice[nome][2] + 2048 * 64, "EBOOT grande demais")
        saida[nome] = novo_eboot(Path(eboot).read_bytes())
    return saida


if __name__ == "__main__":
    import cd_iso
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    with open(sys.argv[1], "rb") as f:
        indice = cd_iso.listar(f)
        novos = saidas(f, indice)
    print("Legendas com a fonte \"%s\"" % TAMANHO)
    ra.gravar(Path(sys.argv[1]), Path(sys.argv[2]), indice, novos, ())
