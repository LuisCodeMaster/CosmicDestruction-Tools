"""Leva o Chama do Ben 10: Protector of Earth (PSP) para o Cosmic Destruction.

O modelo vem da memória de um save state do PPSSPP (com o Chama na tela): as listas de
desenho do processador gráfico apontam vértices, pesos, ossos e texturas já descomprimidos.
Ele é vestido no esqueleto do Fogo Fátuo, que empresta movimentos, golpes e sons.

Uso: python cd_chama.py estado.ppst jogo_com_mod.iso saida.iso
Precisa do 7-Zip (7z) para descomprimir o save state.
"""
import argparse
import math
from pathlib import Path
import struct
import subprocess
import tempfile

import cd_iso
import cd_ps3 as pacote
import cd_rath as ra
import cd_texturas

exigir = ra.exigir


# ---------- memória do PSP ----------

def memoria(ppst):
    d = ppst.read_bytes()
    ini = d.find(bytes.fromhex("28b52ffd"))
    exigir(ini > 0, "Save state sem bloco zstd")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp)/"estado.zst").write_bytes(d[ini:])
        subprocess.run(["7z", "x", str(Path(tmp)/"estado.zst"), "-o" + tmp, "-y"],
                       check=True, capture_output=True, shell=False)
        estado = (Path(tmp)/"estado").read_bytes()
    return estado[72:72 + 0x2000000]                     # RAM a partir de 0x08000000


def f24(v):
    return struct.unpack("<f", (v << 8).to_bytes(4, "little"))[0]


def formato(vt):
    tc, cor, nr, pos, wt = vt & 3, (vt >> 2) & 7, (vt >> 5) & 3, (vt >> 7) & 3, (vt >> 9) & 3
    nw = ((vt >> 14) & 7) + 1
    off, al = 0, 1
    campos = []
    for tam, n in (([0, 1, 2, 4][wt], nw), ([0, 1, 2, 4][tc], 2), ([0, 0, 0, 0, 2, 2, 2, 4][cor], 1),
                   ([0, 1, 2, 4][nr], 3), ([0, 1, 2, 4][pos], 3)):
        if not tam:
            campos.append(None)
            continue
        off = (off + tam - 1) // tam * tam
        campos.append(off)
        off += tam * n
        al = max(al, tam)
    return (off + al - 1) // al * al, campos, tc, wt, nw


def desenhos(ram):
    """Percorre as listas de desenho: devolve cada chamada com o estado que valia nela."""
    palavras = struct.unpack("<%dI" % (len(ram) // 4), ram)
    mundo = [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]
    ossos, iw, ib = {}, 0, 0
    reg, saida = {}, []
    ignorar = {0x2a, 0x2b, 0x3a, 0x3b}
    for k, w in enumerate(palavras):
        c, v = w >> 24, w & 0xffffff
        if c == 0x3a:
            iw = v & 15
        elif c == 0x3b and iw < 12:
            mundo[iw] = f24(v)
            iw += 1
        elif c == 0x2a:
            ib = v & 127
        elif c == 0x2b and ib < 96:
            ossos[ib] = f24(v)
            ib += 1
        if c in ignorar or not w:
            continue
        if c == 0x10:
            reg["base"] = (v & 0x0f0000) << 8 if v & 0x0f0000 in (0x080000, 0x090000) else None
        elif c != 0x04:
            reg[c] = v
        elif reg.get("base") and 0x12 in reg and 0x01 in reg:
            vt, n, prim = reg[0x12], v & 0xffff, v >> 16
            if not (0 < n < 2000 and prim in (3, 4) and (vt >> 7) & 3 and not vt & 0x801800):
                continue
            tam = formato(vt)[0]
            va = reg["base"] | reg[0x01]
            if not 0x08800000 <= va < 0x0a000000 - n * tam:
                continue
            tex = None
            if reg.get(0xa0):
                tex = (reg[0xa0] | (reg.get(0xa8, 0) & 0x0f0000) << 8, reg.get(0xa8, 0) & 0x7ff,
                       reg.get(0xb8, 0), reg.get(0xc3, 0) & 15, reg.get(0xc2, 0) & 1,
                       reg.get(0xb0, 0) | (reg.get(0xb1, 0) & 0x0f0000) << 8, reg.get(0xc5, 3) & 3)
            esc = [f24(reg[c]) if c in reg else padrao for c, padrao in ((0x48, 1.0), (0x49, 1.0), (0x4a, 0.0), (0x4b, 0.0))]
            saida.append(dict(vt=vt, va=va, n=n, prim=prim, tex=tex, mundo=list(mundo),
                              ossos=dict(ossos), uv=esc))
            reg[0x01] += n * tam                          # o PSP continua do vértice seguinte
    return saida


def vertices(ram, d):
    """[(posição, uv, pesos)] sem matriz aplicada."""
    tam, (ow, ot, _, _, op), tc, wt, nw = formato(d["vt"])
    saida = []
    for k in range(d["n"]):
        o = d["va"] - 0x08000000 + k * tam
        b = ram[o:o + tam]
        pos = struct.unpack_from("<3f", b, op)
        uv = (0.0, 0.0)
        if tc == 2:
            uv = tuple(x / 32768 for x in struct.unpack_from("<2H", b, ot))
        elif tc == 3:
            uv = struct.unpack_from("<2f", b, ot)
        pesos = {}
        if wt:
            div = (0, 128, 32768, 1)[wt]
            for j, p in enumerate(struct.unpack_from("<%d%s" % (nw, " BHf"[wt]), b, ow)):
                if p:
                    pesos[j] = p / div
        su, sv, ou, ov = d["uv"]
        saida.append((pos, (uv[0]*su + ou, uv[1]*sv + ov), pesos))
    return saida


def triangulos(d, vs):
    passo = 3 if d["prim"] == 3 else 1
    for i in range(0, d["n"] - 2, passo):
        t = [vs[i], vs[i + 1], vs[i + 2]]
        if d["prim"] == 4 and i % 2:
            t[0], t[1] = t[1], t[0]
        if len({v[0] for v in t}) == 3 and all(math.isfinite(c) and abs(c) < 100 for v in t for c in v[0]):
            yield t


# matrizes 3x4 do PSP (colunas)
def aplicar(m, p):
    return tuple(m[i]*p[0] + m[3+i]*p[1] + m[6+i]*p[2] + m[9+i] for i in range(3))


def inversa(m):
    a, b, c, d, e, f, g, h, i = m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]
    det = a*(e*i - f*h) - b*(d*i - f*g) + c*(d*h - e*g)
    if abs(det) < 1e-9:
        return None
    r = [(e*i - f*h)/det, (f*g - d*i)/det, (d*h - e*g)/det,
         (c*h - b*i)/det, (a*i - c*g)/det, (b*g - a*h)/det,
         (b*f - c*e)/det, (c*d - a*f)/det, (a*e - b*d)/det]
    t = aplicar(r + [0, 0, 0], m[9:12])
    return r + [-x for x in t]


def chama_neutro(ram):
    """Triângulos do Chama na pose neutra: [(vértices [(pos, uv)], textura)]."""
    lista = desenhos(ram)
    com_ossos = [d for d in lista if d["vt"] == 0x01c5a2]
    exigir(com_ossos, "Nenhum personagem com esqueleto no save state (vire o Chama antes de salvar)")
    # o maior bloco contínuo de memória com esses desenhos é o personagem
    ordenados = sorted({d["va"]: d for d in com_ossos}.values(), key=lambda d: d["va"])
    blocos = [[ordenados[0]]]
    for d in ordenados[1:]:
        if d["va"] - blocos[-1][-1]["va"] < 0x10000:
            blocos[-1].append(d)
        else:
            blocos.append([d])
    bloco = max(blocos, key=lambda b: sum(d["n"] for d in b))
    ini, fim = bloco[0]["va"] - 0x1000, bloco[-1]["va"] + 0x20000
    partes = list({(d["va"], d["n"]): d for d in lista
                   if ini <= d["va"] < fim and d["vt"] in (0x01c5a2, 0x1a2)}.values())

    saida, pele, matrizes = [], [], {}
    for d in partes:
        if d["vt"] != 0x01c5a2:
            continue
        for t in triangulos(d, vertices(ram, d)):
            saida.append(([(p, uv) for p, uv, _ in t], d["tex"]))
            pele.extend(p for p, _, _ in t)
        for j in range(8):
            m = tuple(d["ossos"].get(12*j + e, 0.0) for e in range(12))
            if inversa(m):
                matrizes[tuple(round(x, 4) for x in m)] = m
        mundo = d["mundo"]
    # as peças rígidas (cabeça, mãos...) encaixam nas aberturas da pele: borda com borda
    aberturas = borda([[p for p, _ in vs] for vs, _ in saida])
    volta_mundo = inversa(mundo)
    for d in partes:
        if d["vt"] == 0x01c5a2:
            continue
        vs = vertices(ram, d)
        no_corpo = [aplicar(volta_mundo, aplicar(d["mundo"], p)) for p, _, _ in vs]
        locais = [[no_corpo[vs.index(v)] for v in tri] for tri in triangulos(d, vs)]
        pontas = borda(locais) or list(set(no_corpo))
        melhor = None
        for m in matrizes.values():
            inv = inversa(m)
            pontos = [aplicar(inv, p) for p in pontas[::max(1, len(pontas)//30)]]
            dist = sorted(math.dist(p, min(aberturas, key=lambda q: math.dist(p, q))) for p in pontos)
            perto = dist[:max(3, len(dist)//3)]
            nota = sum(perto) / len(perto)
            if melhor is None or nota < melhor[0]:
                melhor = (nota, inv)
        postos = [(aplicar(melhor[1], p), uv, w) for p, (_, uv, w) in zip(no_corpo, vs)]
        for tri in triangulos(d, postos):
            saida.append(([(p, uv) for p, uv, _ in tri], d["tex"]))
    return saida


def borda(tris):
    """Vértices nas arestas que só um triângulo usa (as aberturas da malha)."""
    usos = {}
    for tri in tris:
        r = [tuple(round(x, 3) for x in p) for p in tri]
        for a, b in ((r[0], r[1]), (r[1], r[2]), (r[2], r[0])):
            aresta = (a, b) if a < b else (b, a)
            usos[aresta] = usos.get(aresta, 0) + 1
    return list({p for aresta, n in usos.items() if n == 1 for p in aresta})


# ---------- texturas ----------

def textura(ram, tex):
    """(largura, altura, pixels RGBA) de uma textura de 4 ou 8 bits com paleta."""
    end, linha, tamanho, fmt, embaralhada, paleta, tipo = tex
    w, h = 1 << (tamanho & 15), 1 << ((tamanho >> 8) & 15)
    if fmt not in (4, 5) or w > 256 or h > 256:
        return None
    larg = max(linha, w)
    bytes_linha = max(16, larg // 2 if fmt == 4 else larg)
    ini = end - 0x08000000
    dados = ram[ini:ini + bytes_linha * ((h + 7) // 8 * 8)]
    if len(dados) < bytes_linha * h:
        return None
    if embaralhada:
        novo, q = bytearray(len(dados)), 0
        for by in range((h + 7) // 8):
            for bx in range(bytes_linha // 16):
                for y in range(8):
                    o = (by*8 + y) * bytes_linha + bx*16
                    novo[o:o+16] = dados[q:q+16]
                    q += 16
        dados = bytes(novo)
    pal = []
    p0 = paleta - 0x08000000
    for k in range(16 if fmt == 4 else 256):
        if tipo == 3:
            pal.append(tuple(ram[p0 + 4*k:p0 + 4*k + 4]))
        else:
            v, = struct.unpack_from("<H", ram, p0 + 2*k)
            if tipo == 0:
                pal.append(((v & 31)*255//31, (v >> 5 & 63)*255//63, (v >> 11)*255//31, 255))
            elif tipo == 1:
                pal.append(((v & 31)*255//31, (v >> 5 & 31)*255//31, (v >> 10 & 31)*255//31, 255))
            else:
                pal.append(((v & 15)*17, (v >> 4 & 15)*17, (v >> 8 & 15)*17, 255))
    px = []
    for y in range(h):
        for x in range(w):
            if fmt == 5:
                i = dados[y*bytes_linha + x]
            else:
                i = dados[y*bytes_linha + x//2]
                i = i >> 4 if x & 1 else i & 15
            px.append(pal[i])
    return w, h, px


CHAMAS = ((255, 242, 160), (255, 190, 40), (240, 90, 10))     # cabeça sem textura: fogo


def lava(cor):
    """Rachaduras amarelo-alaranjadas e vermelho mais vivo; o símbolo (branco e preto) não muda."""
    r, g, b = cor
    if 60 < r < 180 and g < 45 and b < 45:             # pedra vermelha: a luz do jogo escurece muito
        return (min(255, r * 3 // 2), g + 22, b + 4)
    if r < 150 or r - b < 18:
        return cor
    f = min(1.0, max(0.0, (g - 110) / 140))
    return (255, int(105 + 120 * f), int(10 + 50 * f))


def atlas(ram, tris, tinta=lambda c: c, larg=64, alt=128):
    """Junta as texturas do Chama numa só de 64x128, recortando apenas a parte que cada uma usa."""
    imagens = {}
    for _, tex in tris:
        if tex and tex not in imagens:
            im = textura(ram, tex)
            if im:
                imagens[tex] = im
    exigir(len(imagens) == 3, "Esperava três texturas no personagem")
    simbolo = max(imagens, key=lambda t: sum(
        min(c[:3]) > 215 and max(c[:3]) - min(c[:3]) < 12 for c in imagens[t][2]))
    rosto, maos = sorted((t for t in imagens if t != simbolo), key=lambda t: -imagens[t][0] * imagens[t][1])
    # célula de cada uma: (x, y, largura, altura). O símbolo e o rosto em resolução cheia.
    celulas = {simbolo: (0, 0, 64, 64), rosto: (0, 64, 32, 64), maos: (32, 64, 32, 40),
               "fogo": (32, 104, 32, 24)}

    def dentro(vs):                                    # coordenadas dentro de uma repetição
        desloca = [math.floor(sum(uv[i] for _, uv in vs) / 3) for i in range(2)]
        return [(p, tuple(min(1.0, max(0.0, uv[i] - desloca[i])) for i in range(2))) for p, uv in vs]

    caixas = {}
    for vs, tex in tris:
        if tex in imagens:
            for _, (u, v) in dentro(vs):
                c = caixas.setdefault(tex, [u, v, u, v])
                c[0], c[1], c[2], c[3] = min(c[0], u), min(c[1], v), max(c[2], u), max(c[3], v)

    pixels = bytearray(larg * alt * 4)
    for tex, (x0, y0, cw, ch) in celulas.items():
        for y in range(ch):
            for x in range(cw):
                if tex == "fogo":
                    f = y / (ch - 1) * 2
                    a, b = CHAMAS[min(1, int(f))], CHAMAS[min(1, int(f)) + 1]
                    m = f - min(1, int(f))
                    cor = tuple(int(i + (j - i) * m) for i, j in zip(a, b))
                else:
                    w, h, px = imagens[tex]
                    u0, v0, u1, v1 = caixas[tex]
                    u = u0 + (x + 0.5) / cw * (u1 - u0)
                    v = v0 + (y + 0.5) / ch * (v1 - v0)
                    cor = tinta(px[min(h - 1, int(v * h)) * w + min(w - 1, int(u * w))][:3])
                o = 4 * ((y0 + y) * larg + x0 + x)
                pixels[o:o+4] = bytes(cor) + b"\xff"
    saida = []
    alturas = [p[1] for vs, _ in tris for p, _ in vs]
    base, topo = min(alturas), max(alturas)
    for vs, tex in tris:
        x0, y0, cw, ch = celulas[tex if tex in imagens else "fogo"]
        novos = []
        for p, (u, v) in dentro(vs):
            if tex in imagens:
                u0, v0, u1, v1 = caixas[tex]
                u = (u - u0) / max(1e-6, u1 - u0)
                v = (v - v0) / max(1e-6, v1 - v0)
            else:
                u, v = 0.5, min(1, max(0, (1 - (p[1] - base) / (topo - base)) * 5))
            novos.append((p, ((x0 + 0.5 + u * (cw - 1)) / larg, (y0 + 0.5 + v * (ch - 1)) / alt)))
        saida.append(novos)
    x0, y0, cw, ch = celulas["fogo"]
    return saida, bytes(pixels), (x0 / larg, y0 / alt, cw / larg, ch / alt)


def labaredas(v, pesos, faces, celula):
    """Línguas de fogo no alto da cabeça (no original são um efeito à parte); seguem a cabeça."""
    topo = max(p[1] for p in v)
    cabeca = [k for k, p in enumerate(v) if p[1] > topo - 0.20 and abs(p[0]) < 0.25]
    exigir(cabeca, "Cabeça não encontrada")
    cx = sum(v[k][0] for k in cabeca) / len(cabeca)
    cz = sum(v[k][2] for k in cabeca) / len(cabeca)
    osso = pesos[max(cabeca, key=lambda k: v[k][1])]
    u0, v0, lu, lv = celula

    def ponto(p, altura):                       # amarelo na base, laranja forte na ponta
        v.append((p[0], p[1], p[2], 0, 0, 0, 0, 0, 0, u0 + lu * 0.5, v0 + lv * (0.05 + 0.9 * altura)))
        pesos.append(osso)
        return len(v) - 1

    # (deslocamento x, z, base abaixo do topo, altura, raio, inclinação x, z); frente = +z
    for dx, dz, desce, alto, raio, ix, iz in (
            (0.00, 0.02, 0.05, 0.34, 0.075, 0.00, -0.08), (-0.07, 0.00, 0.08, 0.27, 0.060, -0.09, -0.07),
            (0.07, 0.00, 0.08, 0.27, 0.060, 0.09, -0.07), (0.00, -0.06, 0.07, 0.30, 0.065, 0.00, -0.19),
            (-0.05, -0.06, 0.12, 0.22, 0.050, -0.08, -0.17), (0.05, -0.06, 0.12, 0.22, 0.050, 0.08, -0.17),
            (-0.10, -0.02, 0.15, 0.17, 0.042, -0.12, -0.08), (0.10, -0.02, 0.15, 0.17, 0.042, 0.12, -0.08),
            (0.00, 0.06, 0.07, 0.18, 0.045, 0.00, 0.01)):
        x, y, z = cx + dx, topo - desce, cz + dz
        pe = [ponto((x - raio, y, z), 0), ponto((x, y, z + raio), 0),
              ponto((x + raio, y, z), 0), ponto((x, y, z - raio), 0)]
        ponta = ponto((x + ix, y + alto, z + iz), 1)
        for i in range(4):
            a, b = pe[i], pe[(i + 1) % 4]
            faces.append((a, b, ponta))
            faces.append((b, a, ponta))         # vista dos dois lados


# ---------- o corpo do Fogo Fátuo ----------

def corpo_psp(p):
    """[(posição, {osso: peso})] da malha do PSP de um pacote já aberto."""
    raiz, dados = p[22][0]
    desc = dict(p[4])[raiz]
    # a posição vale a da matriz junto dos vértices; a caixa da descrição nem sempre coincide
    matriz = struct.unpack_from("<16f", dados, 0)
    meia, centro = (matriz[0], matriz[5], matriz[10]), matriz[12:15]
    exigir(len(dados) == 80 + 14 * struct.unpack_from("<H", desc, 4)[0],
           "Malha do alien em formato inesperado")
    saida, o = [], 80
    ini = 148 + 36 * desc[7]                      # cada parte (corpo, cabeça...) tem seus lotes
    lotes = sum(struct.unpack_from("<I", desc, 164 + 36*k)[0] for k in range(desc[7]))
    for l in range(lotes):
        paleta = desc[ini + 8*l:ini + 8*l + 6]
        n, = struct.unpack_from("<H", desc, ini + 8*l + 6)
        for _ in range(n):
            w = dados[o:o+6]
            xyz = struct.unpack_from("<3h", dados, o + 8)
            pos = tuple(centro[i] + xyz[i] / 32767 * meia[i] for i in range(3))
            saida.append((pos, {paleta[j]: w[j] / 128 for j in range(6) if w[j] and paleta[j] != 255}))
            o += 14
    exigir(o == len(dados), "Lotes da malha do alien inválidos")
    return saida


def limites(pontos):
    return [min(p[i] for p in pontos) for i in range(3)], [max(p[i] for p in pontos) for i in range(3)]


def frente(pontos):
    """Para que lado (z) apontam os pés."""
    lo, hi = limites(pontos)
    pes = [p[2] for p in pontos if p[1] < lo[1] + 0.06 * (hi[1] - lo[1])]
    pernas = [p[2] for p in pontos if lo[1] + 0.15*(hi[1]-lo[1]) < p[1] < lo[1] + 0.3*(hi[1]-lo[1])]
    return 1 if sum(pes)/len(pes) >= sum(pernas)/len(pernas) else -1


def alinhar(tris, alvo):
    """Poe o Chama na altura, posição e direção do Fogo Fátuo."""
    pontos = [p for vs in tris for p, _ in vs]
    a = [p for p, _ in alvo]
    giro = frente(pontos) * frente(a)
    pontos = [(p[0]*giro, p[1], p[2]*giro) for p in pontos]
    (lo, hi), (alo, ahi) = limites(pontos), limites(a)
    s = (ahi[1] - alo[1]) / (hi[1] - lo[1])
    def mover(p):
        p = (p[0]*giro, p[1], p[2]*giro)
        return ((p[0] - (lo[0]+hi[0])/2)*s + (alo[0]+ahi[0])/2,
                (p[1] - lo[1])*s + alo[1],
                (p[2] - (lo[2]+hi[2])/2)*s + (alo[2]+ahi[2])/2)
    return [[(mover(p), uv) for p, uv in vs] for vs in tris]


def vestir(tris, alvo):
    """Cada vértice do Chama herda os ossos do vértice mais próximo do Fogo Fátuo."""
    pontos, vid, faces = [], {}, []
    for vs in tris:
        f = []
        for p, uv in vs:
            chave = tuple(round(x, 4) for x in p) + tuple(round(x, 4) for x in uv)
            if chave not in vid:
                vid[chave] = len(pontos)
                pontos.append((p, uv))
            f.append(vid[chave])
        faces.append((f[0], f[2], f[1]))      # o PSP só desenha a frente: vira para fora, como nos aliens
    achados, v, pesos = {}, [], []
    for p, uv in pontos:
        chave = tuple(round(x, 4) for x in p)
        if chave not in achados:
            perto = min(alvo, key=lambda a: (a[0][0]-p[0])**2 + (a[0][1]-p[1])**2 + (a[0][2]-p[2])**2)[1]
            maiores = sorted(perto.items(), key=lambda x: -x[1])[:2]
            achados[chave] = dict(maiores)
        pesos.append(achados[chave])
        v.append((p[0], p[1], p[2], 0, 0, 0, 0, 0, 0, uv[0], uv[1]))
    return v, pesos, faces


# ---------- pacote ----------

def montar(base, tris, pixels, fogo=None, nome="chama", cabecalho=None, encaixe=None, raiz_nova=None,
           max_triangulos=2000):
    """O pacote do alien-base com o corpo e a textura do personagem."""
    p = pacote.ler(base)
    if encaixe:                                       # o personagem traz o próprio encaixe
        v, pesos, faces = encaixe(tris)
    else:
        alvo = corpo_psp(p)
        v, pesos, faces = vestir(alinhar(tris, alvo), alvo)
    if fogo:
        labaredas(v, pesos, faces, fogo)
    raiz = p[22][0][0]
    desc_base = dict(p[4])[raiz]
    antiga, = struct.unpack_from("<I", desc_base, 176)
    nova = ra.vm.crc("cd_%s_textura" % nome)
    desc, dados = ra.empacotar(v, pesos, faces, desc_base, nova, max_triangulos)
    cab = bytearray((cabecalho or dict(p[0])[antiga])[:128])
    exigir(cd_texturas.info_textura(bytes(cab) + bytes(9216), 0, 9344)[:2] == (64, 128),
           "Cabeçalho de textura de outro tamanho")
    struct.pack_into("<I", cab, 44, nova)
    imagem = bytes(cab) + cd_texturas.codificar(64, 128, bytearray(pixels), 8, True, bytes(1024))
    itens = {k: list(p[k]) for k in (0, 3, 4, 22)}
    itens[0] = [(h, z) for h, z in itens[0] if h != antiga] + [(nova, imagem)]
    # raiz_nova: a malha ganha outro código (alien novo com o alien-base carregado ao mesmo tempo)
    chave = raiz_nova or raiz
    itens[3] = [(h, z) for h, z in itens[3] if h != raiz] + [(chave, struct.pack("<4I", 0xff0000, 0xffffffff, chave, 0))]
    itens[4] = [(h, z) for h, z in itens[4] if h != raiz] + [(chave, desc)]
    itens[22] = [(chave, dados)]
    subs = [(k, ra.banco(k, registros)) for k, registros in itens.items()]
    subs += [(k, base[q:q+n]) for k, q, n in pacote.subpacotes(base, "<")[1] if k not in itens]
    saida = ra.fechar(subs, base)
    ra.conferir_pacote(pacote.ler(saida), p)
    return saida


def modelo_chama(ram):
    return atlas(ram, chama_neutro(ram), lava)


def modelo_xlr8(ram):
    tris, pixels, _ = atlas(ram, chama_neutro(ram))
    return tris, pixels, None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("estado", "entrada", "destino"):
        parser.add_argument(arg, type=Path)
    gerar(**vars(parser.parse_args()))
