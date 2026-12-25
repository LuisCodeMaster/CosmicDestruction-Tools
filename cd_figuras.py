"""Figuras (64x64) e hologramas (128x128) dos aliens novos para a tela de escolha dos aliens.

A tela mostra, para cada alien, a textura cujo código está em gformdata[forma].0x1F380178 (a figura) e, no
centro, a de gformdata[forma].0xBDAA86C4 (o holograma). As duas ficam no global/gtex_s.psp e nas cópias de cada
fase (l_*/gtex_s.psp): um spav simples com texturas de 8 bits e paleta. Aqui as figuras são desenhadas a partir
do modelo e da textura do Omniverse (cd_omni_alien) e acrescentadas a esses pacotes.

Uso (prévia): python cd_figuras.py pasta_omniverse1 alien saida.png
"""
import math
import struct
import sys

import cd_omni_alien as oa
import cd_rath as ra
import cd_scripts as vm
import cd_texturas as tx

exigir = ra.exigir
FIGURA_BASE = 0xBFC6AA50        # figura do Terraspin (64x64): o cabeçalho serve de modelo
HOLOGRAMA_BASE = 0xB012B39D     # holograma do Terraspin (128x128)
ICONE_BASE = 0xC555CBD8         # ícone do Terraspin na roda da fase (32x32, no global.psp)


def codigo_figura(alien):
    return vm.crc("cd_figura_" + alien)


def codigo_icone(alien):
    return vm.crc("cd_icone_" + alien)


def codigo_holograma(alien):
    return vm.crc("cd_holograma_" + alien)


# ---------- desenho ----------

def desenhar(ms, tex, lado, giro=-0.45, margem=0.06):
    """RGBA (lado x lado) do alien em três quartos, fundo transparente. Desenha em dobro e reduz."""
    L = lado * 2
    c, s = math.cos(giro), math.sin(giro)

    def proj(p):                       # Omniverse: Z para cima, +Y frente. Gira em torno de Z.
        x, y, z = p
        return (x * c - y * s, z, x * s + y * c)
    pts = [proj(v[0]) for vs, _, _ in ms for v in vs]
    lo = [min(p[k] for p in pts) for k in range(2)]
    hi = [max(p[k] for p in pts) for k in range(2)]
    esc = L * (1 - 2 * margem) / max(hi[0] - lo[0], hi[1] - lo[1])
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    zb = [-1e9] * (L * L)
    img = [(0, 0, 0, 0)] * (L * L)
    luz = (0.35, 0.55, 0.75)
    for m, (vs, uvs, tris) in enumerate(ms):
        _, tw, th, px = tex[m]
        for t in tris:
            P = [proj(vs[i[0]][0]) for i in t]
            U = [uvs[i[3]] for i in t]
            a, b, d = P
            n = ((b[1]-a[1])*(d[2]-a[2]) - (b[2]-a[2])*(d[1]-a[1]),
                 (b[2]-a[2])*(d[0]-a[0]) - (b[0]-a[0])*(d[2]-a[2]),
                 (b[0]-a[0])*(d[1]-a[1]) - (b[1]-a[1])*(d[0]-a[0]))
            ln = math.sqrt(sum(x * x for x in n)) or 1
            brilho = 0.45 + 0.55 * abs(sum(x * y for x, y in zip(n, luz))) / ln
            S = [(L / 2 + (q[0] - cx) * esc, L / 2 - (q[1] - cy) * esc, q[2]) for q in P]
            (ax, ay, az), (bx, by, bz), (dx, dy, dz) = S
            den = (by - dy) * (ax - dx) + (dx - bx) * (ay - dy)
            if abs(den) < 1e-9:
                continue
            for y in range(max(0, int(min(ay, by, dy))), min(L - 1, int(max(ay, by, dy))) + 1):
                for x in range(max(0, int(min(ax, bx, dx))), min(L - 1, int(max(ax, bx, dx))) + 1):
                    l1 = ((by - dy) * (x - dx) + (dx - bx) * (y - dy)) / den
                    l2 = ((dy - ay) * (x - dx) + (ax - dx) * (y - dy)) / den
                    l3 = 1 - l1 - l2
                    if min(l1, l2, l3) < 0:
                        continue
                    z = l1 * az + l2 * bz + l3 * dz
                    if z > zb[y * L + x]:
                        zb[y * L + x] = z
                        u = l1 * U[0][0] + l2 * U[1][0] + l3 * U[2][0]
                        v = l1 * U[0][1] + l2 * U[1][1] + l3 * U[2][1]
                        cor = px[(int(v * th) % th) * tw + int(u * tw) % tw]
                        img[y * L + x] = tuple(min(255, int(k * brilho)) for k in cor[:3]) + (255,)
    # reduz 2x2 -> 1 (bordas suaves)
    saida = bytearray()
    for y in range(lado):
        for x in range(lado):
            q = [img[(2 * y + dy) * L + 2 * x + dx] for dy in (0, 1) for dx in (0, 1)]
            a = sum(p[3] for p in q)
            if a == 0:
                saida += bytes(4)
            else:
                saida += bytes(int(sum(p[k] * p[3] for p in q) / a) for k in range(3)) + bytes((a // 4,))
    return bytes(saida)


def holograma(rgba, lado):
    """Versão verde com linhas, como os hologramas do jogo (alfa ~230)."""
    saida = bytearray()
    for k in range(lado * lado):
        r, g, b, a = rgba[4 * k:4 * k + 4]
        if not a:
            saida += bytes(4)
            continue
        lum = (r * 30 + g * 59 + b * 11) // 100
        linha = 0.78 if (k // lado) % 3 == 0 else 1.0
        verde = min(255, int((90 + lum * 0.65) * linha))
        saida += bytes((int(verde * 0.25), verde, int(verde * 0.2), a * 230 // 255))
    return bytes(saida)


# ---------- textura e pacote ----------

def textura(modelo, codigo, lado, rgba):
    exigir(struct.unpack_from("<HH", modelo, 6) == (lado, lado), "Cabeçalho de textura de outro tamanho")
    cab = bytearray(modelo[:128])
    struct.pack_into("<I", cab, 44, codigo)
    return bytes(cab) + tx.codificar(lado, lado, bytearray(rgba), 8, True, bytes(1024))


def entradas(d):
    w = list(struct.unpack_from("<16I", d, 0))
    exigir(d[:4] == b"spav" and w[2] == w[9], "gtex_s.psp em formato inesperado")
    t0 = 0x20 + w[11]
    ents = [struct.unpack_from("<3I", d, t0 + 12 * k) for k in range(w[2])]
    return w, ents


def ler_textura(d, codigo):
    w, ents = entradas(d)
    for h, sz, off in ents:
        if h == codigo:
            return d[w[7] + off:w[7] + off + (sz & 0xFFFFFF)]
    raise ValueError("Textura %08x não encontrada" % codigo)


def acrescentar(d, novas):
    """gtex_s.psp com as texturas `novas` ({código: bytes}) acrescentadas no fim dos dados."""
    w, ents = entradas(d)
    cap, cab, alinh = w[8], w[7], 1 << (w[3] & 0xFFFF)
    exigir(not set(novas) & {e[0] for e in ents}, "Textura já existe")
    dados = bytearray(d[cab:cab + w[4]])
    flags = ents[0][1] >> 24
    lista = list(ents)
    for h, z in novas.items():
        dados += bytes(-len(dados) % alinh)
        lista.append((h, len(z) | flags << 24, len(dados)))
        dados += z
    dados += bytes(-len(dados) % alinh)
    lista.sort(key=lambda e: e[0] % cap)              # estável: as antigas mantêm a ordem
    n = len(lista)
    t0 = 0x40 + 4 * cap
    novo_cab = max(cab, (t0 + 12 * n + alinh - 1) // alinh * alinh)
    inicios, k = [], 0
    for b in range(cap):
        while k < n and lista[k][0] % cap < b:
            k += 1
        inicios.append(k)
    w[2] = w[9] = n
    w[4] = len(dados)
    w[7] = novo_cab
    saida = bytearray(novo_cab)
    struct.pack_into("<16I", saida, 0, *w)
    struct.pack_into("<%dI" % cap, saida, 0x40, *inicios)
    for i, e in enumerate(lista):
        struct.pack_into("<3I", saida, t0 + 12 * i, *e)
    saida += dados
    # confere: lê de volta cada textura
    for h, z in novas.items():
        exigir(ler_textura(bytes(saida), h) == z, "Textura nova não confere")
    for h, sz, off in ents[:5]:
        exigir(ler_textura(bytes(saida), h) == d[cab + off:cab + off + (sz & 0xFFFFFF)], "Textura antiga mudou")
    return bytes(saida)


def acrescentar_no_conteiner(d, novas):
    """global.psp: contêiner spav cujo 1º pacote interno (código 0) tem as texturas. Acrescenta `novas`
    nele e remonta o contêiner, com os outros pacotes deslocados (mesma ordem no arquivo)."""
    w = list(struct.unpack_from("<16I", d, 0))
    exigir(d[:4] == b"spav" and struct.unpack_from("<H", d, 0xC)[0] == 8, "global.psp em formato inesperado")
    cab, alinh = w[7], 1 << (w[3] & 0xFFFF)
    t0 = 0x20 + w[11]
    ents = [list(struct.unpack_from("<3I", d, t0 + 12 * k)) for k in range(w[2])]
    filhos = {}
    for e in ents:
        filhos[e[0]] = d[cab + e[2]:cab + e[2] + (e[1] & 0xFFFFFF)]
    if novas:
        filhos[0] = acrescentar(filhos[0], novas)
    dados = bytearray()
    for e in sorted(ents, key=lambda e: e[2]):        # mesma ordem física
        dados += bytes(-len(dados) % alinh)
        e[2] = len(dados)
        e[1] = (e[1] & 0xFF000000) | len(filhos[e[0]])
        dados += filhos[e[0]]
    dados += bytes(-len(dados) % alinh)
    saida = bytearray(d[:cab])
    w[4] = len(dados)
    struct.pack_into("<16I", saida, 0, *w)
    for k, e in enumerate(ents):
        struct.pack_into("<3I", saida, t0 + 12 * k, *e)
    saida += dados
    for h, z in novas.items():
        exigir(ler_textura(pacote_de_texturas(bytes(saida)), h) == z, "Ícone novo não confere")
    return bytes(saida)


def pacote_de_texturas(d):
    """O pacote interno de texturas (código 0) do contêiner."""
    w = struct.unpack_from("<16I", d, 0)
    t0 = 0x20 + w[11]
    for k in range(w[2]):
        h, tam, off = struct.unpack_from("<3I", d, t0 + 12 * k)
        if h == 0:
            return d[w[7] + off:w[7] + off + (tam & 0xFFFFFF)]
    raise ValueError("Pacote de texturas ausente")


def figuras(alien, pasta, gtex, com_holograma=True):
    """{código: textura} com a figura e (opcional) o holograma do alien.
    O gtex_s.psp fica INTEIRO na memória principal durante a fase (visto ao vivo em 0x08fefe80): cada holograma
    custa 17,5 KB dela, e com a roda trocada na pré-missão os aliens disputam essa memória."""
    ms, tex = oa.carregar(alien, pasta)
    fig = desenhar(ms, tex, 64)
    saida = {codigo_figura(alien): textura(ler_textura(gtex, FIGURA_BASE), codigo_figura(alien), 64, fig)}
    if com_holograma:
        holo = holograma(desenhar(ms, tex, 128), 128)
        saida[codigo_holograma(alien)] = textura(ler_textura(gtex, HOLOGRAMA_BASE), codigo_holograma(alien), 128, holo)
    return saida


def icone(alien, pasta, global_psp):
    """{código: textura} com o ícone 32x32 da roda dentro da fase (fica no global.psp)."""
    ms, tex = oa.carregar(alien, pasta)
    modelo = ler_textura(pacote_de_texturas(global_psp), ICONE_BASE)
    return {codigo_icone(alien): textura(modelo, codigo_icone(alien), 32, desenhar(ms, tex, 32))}


if __name__ == "__main__":
    pasta, alien, saida = sys.argv[1:4]
    ms, tex = oa.carregar(alien, pasta)
    fig = desenhar(ms, tex, 64)
    holo = holograma(desenhar(ms, tex, 128), 128)
    larga = bytearray(b"\0" * (192 * 128 * 4))
    for y in range(128):
        larga[y * 192 * 4:(y * 192 + 128) * 4] = holo[y * 128 * 4:(y + 1) * 128 * 4]
    for y in range(64):
        larga[(y * 192 + 128) * 4:(y * 192 + 192) * 4] = fig[y * 64 * 4:(y + 1) * 64 * 4]
    tx.png_salvar(saida, 192, 128, bytes(larga))
    print("Prévia:", saida)
