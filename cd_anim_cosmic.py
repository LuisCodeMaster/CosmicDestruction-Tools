"""Trilhas e cabeçalhos de animação dos pacotes do Cosmic Destruction (PSP): leitura e gravação.

Formato (decifrado em 23/12, conferido em 57.849 chaves de 4 aliens; veja docs/pendencias.md):
  bloco 9 (trilhas), cada uma: u16 tipo, u16 subtipo, u16 n, u16 n, n chaves
    0x0210/0x0210 rotação: 8 bytes por chave = s16 x, s16 y, s16 z (/32767), s8 w (/127), u8 quadro
    0x0401/0x0110 posição: 16 bytes por chave = f32 tempo (160 por quadro), f32 x, y, z
    0x040c/0x0310 escala:  16 bytes por chave (mesmo esquema)
    0x090a/0x0010 eventos: 36 bytes por chave (momentos de impacto, sons...)
  bloco 13 (cabeçalhos), código = crc32(nome nativo + "_" + nome):
    +0x00 nome (0x48 bytes), +0x48 u32 nº de canais, +0x4c u32 nº de canais, +0x50 i32 trilha de eventos (-1),
    +0x54 u32 código do esqueleto (o u32 em +8 do recurso de esqueleto), +0x58 64 x u16 número do osso de cada
    canal, +0xd8 por canal 3 x i32 (posição 0x0401, rotação 0x0210, escala 0x040c) = índice na lista do bloco 9
    (-1 = sem trilha); o cabeçalho termina aí (0xd8 + 12 x nº de canais).
  Convenção (conferida com a malha na pose de repouso de 4 aliens): o quatérnio guardado (x, y, z, w) é o
  CONJUGADO da rotação; mundo = mundo do pai x local; posição = posição do pai + (rotação do pai)(posição local).
  bloco 12 (esqueleto): u16 capacidade, u16 nº de ossos, u8 7, u8 nº de encaixes, u32 código do esqueleto;
    ossos de 44 bytes a partir de +0xc: quatérnio (x, y, z, w), posição, escala (3f cada), u8 pai (0xff = raiz),
    u8 ?, u16 número do osso; depois nº de encaixes x 32 bytes. (Os bytes 6-7 do cabeçalho variam: são guardados.)
"""
import math
import struct

ROTACAO, POSICAO, ESCALA, EVENTOS = 0x0210, 0x0401, 0x040C, 0x090A
SUBTIPO = {ROTACAO: 0x0210, POSICAO: 0x0110, ESCALA: 0x0310, EVENTOS: 0x0010}
TICKS_POR_QUADRO = 160.0


def tipo(trilha):
    return struct.unpack_from("<H", trilha, 0)[0]


def ler_rotacao(trilha):
    """[(quadro, (x, y, z, w))]"""
    n = struct.unpack_from("<H", trilha, 4)[0]
    saida = []
    for k in range(n):
        x, y, z, w, q = struct.unpack_from("<3hbB", trilha, 8 + 8 * k)
        saida.append((q, (x / 32767, y / 32767, z / 32767, w / 127)))
    return saida


def ler_vetor(trilha):
    """[(quadro, (x, y, z))] de uma trilha de posição ou escala."""
    n = struct.unpack_from("<H", trilha, 4)[0]
    saida = []
    for k in range(n):
        t, x, y, z = struct.unpack_from("<4f", trilha, 8 + 16 * k)
        saida.append((t / TICKS_POR_QUADRO, (x, y, z)))
    return saida


def _s16(v):
    return max(-32768, min(32767, int(round(v * 32767))))


def gravar_rotacao(chaves):
    """chaves: [(quadro inteiro 0..255, (x, y, z, w))] em ordem crescente de quadro."""
    out = bytearray(struct.pack("<4H", ROTACAO, SUBTIPO[ROTACAO], len(chaves), len(chaves)))
    for q, (x, y, z, w) in chaves:
        n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
        if abs(n - 1) > 0.02:                 # só normaliza o que não é unitário (o w do jogo tem 8 bits)
            x, y, z, w = x / n, y / n, z / n, w / n
        out += struct.pack("<3hbB", _s16(x), _s16(y), _s16(z), max(-128, min(127, int(round(w * 127)))), q)
    return bytes(out)


def gravar_vetor(chaves, eh_escala=False):
    """chaves: [(quadro, (x, y, z))]"""
    t = ESCALA if eh_escala else POSICAO
    out = bytearray(struct.pack("<4H", t, SUBTIPO[t], len(chaves), len(chaves)))
    for q, v in chaves:
        out += struct.pack("<4f", q * TICKS_POR_QUADRO, *v)
    return bytes(out)


# ---------- cabeçalho ----------

def ler_cabecalho(c):
    nome = c[:0x48].split(b"\0")[0].decode("latin1")
    n, n2, ev, esq = struct.unpack_from("<IIiI", c, 0x48)
    ossos = struct.unpack_from("<64H", c, 0x58)[:n]
    canais = [struct.unpack_from("<3i", c, 0xD8 + 12 * k) for k in range(n)]
    return dict(nome=nome, nome_bruto=c[:0x48], bruto=c, eventos=ev, esqueleto=esq, ossos=list(ossos), canais=canais,
                resto=c[0xD8 + 12 * n:])


def gravar_cabecalho(nome, esqueleto, ossos, canais, eventos=-1, modelo=None, nome_bruto=None, base=None):
    """base: cabeçalho original; os bytes que este formato não descreve (restos no nome e nos números de osso
    não usados) são copiados dele."""
    """ossos: números de osso por canal; canais: [(i_pos, i_rot, i_esc)] (índices no bloco 9 ou -1)."""
    exigir_ = len(ossos) == len(canais) <= 64
    if not exigir_:
        raise ValueError("Canais demais ou listas de tamanhos diferentes")
    c = bytearray(0xD8 + 12 * len(canais))
    if base is not None:
        c[:0xD8] = base[:0xD8]
        nome_bruto = base[:0x48]
    if nome_bruto is not None and nome_bruto.split(b"\0")[0] == nome.encode("latin1"):
        c[:0x48] = nome_bruto                # o jogo deixa restos de texto depois do terminador
    else:
        c[:len(nome)] = nome.encode("latin1")
    struct.pack_into("<IIiI", c, 0x48, len(canais), len(canais), eventos, esqueleto)
    struct.pack_into("<%dH" % len(ossos), c, 0x58, *ossos)
    for k, ch in enumerate(canais):
        struct.pack_into("<3i", c, 0xD8 + 12 * k, *ch)
    if modelo is not None:                       # alinhamento/cauda como no original
        c += bytes(-len(c) % 4)
    return bytes(c)


# ---------- esqueleto ----------

def ler_esqueleto(s):
    cap, n, b4, nenc, extra, cod = struct.unpack_from("<HHBBHI", s, 0)
    ossos = []
    for k in range(n):
        o = 12 + 44 * k
        q = struct.unpack_from("<4f", s, o)
        t = struct.unpack_from("<3f", s, o + 16)
        e = struct.unpack_from("<3f", s, o + 28)
        pai, x, num = struct.unpack_from("<BBH", s, o + 40)
        ossos.append(dict(q=q, t=t, e=e, pai=pai, x=x, num=num))
    encaixes = [s[12 + 44 * n + 32 * k:12 + 44 * n + 32 * (k + 1)] for k in range(nenc)]
    return dict(capacidade=cap, b4=b4, extra=extra, codigo=cod, ossos=ossos, encaixes=encaixes)


def gravar_esqueleto(codigo, ossos, encaixes, b4=7, extra=0):
    s = bytearray(struct.pack("<HHBBHI", len(ossos), len(ossos), b4, len(encaixes), extra, codigo))
    for o in ossos:
        s += struct.pack("<4f3f3fBBH", *o["q"], *o["t"], *o["e"], o["pai"], o.get("x", 0), o["num"])
    for e in encaixes:
        s += e
    return bytes(s)
