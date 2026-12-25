"""Gorro de Papai Noel em todos os personagens (e os presentes de EXTRAS).

  - aliens: direto nos pacotes g_xx.psp (`saidas`);
  - Ben, inimigos, chefes e civis: nos pacotes das fases (l_<fase>_kv/_d/_t.psp) e nas cenas especiais
    g_usndr/g_uterr/g_uzom (`saidas_fases`), com um gorro mais leve (8 lados).

Usado pelo cd_xlr8_poe.py gerar (função `saidas`), ou sozinho:
  python cd_gorro.py entrada.iso saida.iso

Como funciona (o modelo e as texturas do alien ficam intactos):
  - malha (bloco 22 + descrição no bloco 4): cabeçalho de 80 bytes (escala e centro da caixa) e vértices de 14 bytes
    (6 pesos u8, u/v u8 = valor x 127, posição 3 x i16 normalizada pela caixa) em tiras, por lotes de até 6 ossos.
    A descrição tem as PARTES (36 bytes cada, em 148: +4 u16 marcas e u16 1º vértice, +8 u16 vértices, +16 lotes,
    +28 textura) e depois os lotes (8 bytes: 6 ossos + quantidade). O gorro (e a sacola) entram em lotes novos no
    FIM DA PARTE de maior textura (uma parte nova, com textura própria, apagava a cena no jogo: teste 16). A caixa
    cresce para caber o gorro e as posições de todos os vértices são regravadas nela.
  - cores: na textura do próprio alien (mesmo tamanho): uma entrada da paleta por cor (livre, ou a menos usada, com
    os pixels dela passados para a cor mais próxima) e um bloco 3x3 que nenhum triângulo usa; sem bloco livre, a cor
    mais próxima que já existe num trecho uniforme da textura.
  - o gorro é ajustado à cabeça: vértices com peso >= 0,5 no osso "head" (número 1 na tabela de nomes do EBOOT);
    sem ele, a parte mais alta do corpo e o osso que mais a move. A faixa fica no corte da cabeça a 72% da altura
    dela, colada (raios do corte + 4%); cone com 1,25 x a largura, caído para trás (-z), pompom na ponta.
"""
import math
import struct
import sys
from pathlib import Path

import cd_anim_cosmic as ac
import cd_rath as ra

exigir = ra.exigir
VERMELHO, BRANCO, MARROM = (205, 25, 30), (245, 245, 245), (125, 78, 38)
# centro de cada quadrante 8x8 da textura 16x16 (o filtro da textura não mistura as cores)
UV = {"vermelho": (0.25, 0.25), "branco": (0.75, 0.25), "marrom": (0.25, 0.75)}
SEGMENTOS = 12
# aliens que ganham o gorro (pacote -> nome); o Gigante tem o modelo no pacote da fase final, fora daqui
ALIENS = {"g_sm.psp": "XLR8", "g_sf.psp": "Chama (Heatblast)", "g_fa.psp": "Quatro Braços",
          "g_hm.psp": "Humungousaur", "g_ec.psp": "Echo Echo", "g_bc.psp": "Big Chill", "g_ts.psp": "Terraspin",
          "g_wh.psp": "Water Hazard", "g_nr.psp": "NRG", "g_ad.psp": "Armodrillo", "g_af.psp": "Ampfibian",
          "g_ra.psp": "Rath", "g_uhm.psp": "Ultimate Humungousaur", "g_uec.psp": "Ultimate Echo Echo",
          "g_ubc.psp": "Ultimate Big Chill", "g_usm.psp": "Ultimate Spidermonkey", "g_usf.psp": "Ultimate Swampfire",
          "g_ag.psp": "Arctiguana", "g_bx.psp": "Bloxx", "g_di.psp": "Diamante", "g_fb.psp": "Feedback",
          "g_fe.psp": "Fera", "g_gv.psp": "Gravattack"}
VERDE = (30, 150, 60)
NUM_CABECA = 1
# acessórios além do gorro (números de osso da tabela de nomes do EBOOT):
#   ("sacola", mão, antebraço, tamanho): saco de presentes saindo da mão na direção do antebraço -> mão
#   ("presente", mão, antebraço, tamanho, cor): caixa com fita e laço segura na mão
#   ("sacola_boca", tamanho): saco pendurado da boca (a ponta da frente do focinho, sem o osso da boca)
# Quatro Braços: mãos de cima l/r hand (40/59, antebraços 39/58) e de baixo l/r frontleg03 (227/212, 226/211).
EXTRAS = {"g_sm.psp": [("sacola", 40, 39, 0.55)],
          "g_fa.psp": [("presente", 40, 39, 0.36, "vermelho"), ("presente", 59, 58, 0.36, "verde"),
                       ("presente", 227, 226, 0.32, "verde"), ("presente", 212, 211, 0.32, "vermelho")],
          "g_fe.psp": [("sacola_boca", 0.62)]}       # Fera (Wildmutt)
SACOLA = {p for p, ex in EXTRAS.items() if any(e[0].startswith("sacola") for e in ex)}


# ---------- malha ----------

class Malha:
    def __init__(self, P):
        self.raiz, dados = P[22][0]
        self.dados = bytes(dados)
        self.desc = bytes(dict(P[4])[self.raiz])
        d, desc = self.dados, self.desc
        m = struct.unpack_from("<16f", d, 0)
        # matriz 4x4 (linhas: eixos x, y, z dos valores i16; linha 4: centro). Quase sempre diagonal, mas a do
        # Echo Echo vem girada 90° (x <- z); ao regravar fica diagonal, numa caixa nova alinhada aos eixos.
        self.eixos = (m[0:3], m[4:7], m[8:11])
        self.centro = m[12:15]
        self.meia = tuple(sum(abs(e[j]) for e in self.eixos) for j in range(3))
        self.npartes = desc[7]
        self.partes = [desc[148 + 36 * k:148 + 36 * (k + 1)] for k in range(self.npartes)]
        ini = 148 + 36 * self.npartes
        nlotes = sum(struct.unpack_from("<I", p, 16)[0] for p in self.partes)
        self.lotes = [(desc[ini + 8 * l:ini + 8 * l + 6], struct.unpack_from("<H", desc, ini + 8 * l + 6)[0])
                      for l in range(nlotes)]
        total = sum(n for _, n in self.lotes)
        exigir(len(d) == 80 + 14 * total and struct.unpack_from("<H", desc, 4)[0] == total,
               "Malha em formato inesperado")
        exigir(sum(struct.unpack_from("<H", p, 8)[0] for p in self.partes) == total, "Partes da malha inesperadas")
        exigir(len(desc) == ini + 8 * nlotes, "Descrição da malha com sobra")
        self.verts = [d[80 + 14 * k:80 + 14 * (k + 1)] for k in range(total)]

    def posicao(self, v):
        q = [c / 32767 for c in struct.unpack_from("<3h", v, 8)]
        e = self.eixos
        return tuple(self.centro[j] + q[0] * e[0][j] + q[1] * e[1][j] + q[2] * e[2][j] for j in range(3))

    def corpo(self):
        """[(posição, {osso: peso})] de todos os vértices."""
        saida, k = [], 0
        for paleta, n in self.lotes:
            for _ in range(n):
                v = self.verts[k]
                saida.append((self.posicao(v), {paleta[j]: v[j] / 128 for j in range(6) if v[j] and paleta[j] != 255}))
                k += 1
        return saida

    def lote_parte(self):
        saida = []
        for k, p in enumerate(self.partes):
            saida += [k] * struct.unpack_from("<I", p, 16)[0]
        return saida

    def textura(self, parte):
        return struct.unpack_from("<I", self.partes[parte], 28)[0]

    def faces_uv(self, parte):
        """Triângulos em coordenadas de textura (u, v) da parte (para achar a área livre da textura)."""
        saida, k = [], 0
        for l, (_, n) in zip(self.lote_parte(), self.lotes):
            if l == parte:
                for a, b, c in ra.faces(list(range(k, k + n))):
                    saida.append([(self.verts[i][6] / 127, self.verts[i][7] / 127) for i in (a, b, c)])
            k += n
        return saida

    def na_parte(self, grupos, parte):
        """(descrição, dados, triângulos) com os grupos [(triângulos [(pos, uv)], osso)] em lotes novos no FIM DA
        PARTE (como o modelo do teste 15, que funcionou; uma parte nova apagava a cena no teste 16)."""
        pontos, ids, faces, ossos = [], {}, [], []
        for tris, osso in grupos:
            for t in tris:
                f = []
                for p, uv in t:
                    chave = (tuple(round(c, 5) for c in p), uv, osso)
                    if chave not in ids:
                        ids[chave] = len(pontos)
                        pontos.append((p, uv))
                        ossos.append({osso})
                    f.append(ids[chave])
                faces.append(tuple(f))
        novos_lotes = ra.tiras(faces, ossos)
        todas = [self.posicao(v) for v in self.verts] + [p for p, _ in pontos]
        lo = [min(p[i] for p in todas) for i in range(3)]
        hi = [max(p[i] for p in todas) for i in range(3)]
        centro = [(a + b) / 2 for a, b in zip(lo, hi)]
        meia = [max((b - a) / 2, 1e-4) for a, b in zip(lo, hi)]

        def xyz(p):
            return struct.pack("<3h", *[max(-32767, min(32767, round(32767 * (p[i] - centro[i]) / meia[i])))
                                        for i in range(3)])
        antigos = [v[:8] + xyz(self.posicao(v)) for v in self.verts]
        extra, lotes_extra = [], []
        for paleta, seq in novos_lotes:
            lotes_extra.append((bytes(paleta).ljust(6, b"\xff"), len(seq)))
            for i in seq:
                p, (u, v) = pontos[i]
                w = bytes((128 if paleta[j] in ossos[i] else 0 for j in range(len(paleta)))).ljust(6, b"\0")
                extra.append(w + bytes((round(127 * u), round(127 * v))) + xyz(p))
        fim_lote = sum(struct.unpack_from("<I", self.partes[k], 16)[0] for k in range(parte + 1))
        corte = sum(n for _, n in self.lotes[:fim_lote])
        verts = antigos[:corte] + extra + antigos[corte:]
        lotes = self.lotes[:fim_lote] + lotes_extra + self.lotes[fim_lote:]
        dados = bytearray(self.dados[:80])
        for j in range(3):
            struct.pack_into("<3f", dados, 16 * j, *[meia[j] if i == j else 0.0 for i in range(3)])
        struct.pack_into("<3f", dados, 48, *centro)
        struct.pack_into("<II", dados, 72, len(verts), len(verts))
        dados += b"".join(verts)
        partes = [bytearray(p) for p in self.partes]
        struct.pack_into("<H", partes[parte], 8, struct.unpack_from("<H", partes[parte], 8)[0] + len(extra))
        struct.pack_into("<I", partes[parte], 16, struct.unpack_from("<I", partes[parte], 16)[0] + len(lotes_extra))
        for p in partes[parte + 1:]:                       # as partes seguintes começam mais adiante
            struct.pack_into("<H", p, 6, struct.unpack_from("<H", p, 6)[0] + len(extra))
        desc = bytearray(self.desc[:148]) + b"".join(partes)
        struct.pack_into("<H", desc, 4, len(verts))
        struct.pack_into("<3f", desc, 36, *centro)        # (como o ra.empacotar: 20 = 0, 0, 1, 1, centro, meia)
        struct.pack_into("<3f", desc, 48, *meia)
        struct.pack_into("<3f", desc, 68, *centro)
        struct.pack_into("<f", desc, 80, sum(x * x for x in meia) ** 0.5)
        for j in range(3):
            struct.pack_into("<f", desc, 96 + 16 * j, meia[j])
        struct.pack_into("<3f", desc, 132, *centro)
        for paleta, n in lotes:
            desc += bytes(paleta) + struct.pack("<H", n)
        return bytes(desc), bytes(dados), len(faces)


# ---------- geometria ----------

def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _tri(a, b, c, ref, uv):
    """Triângulo virado para fora (cruz(b - a, c - a) apontando para longe de ref), como no resto do jogo."""
    meio = tuple((x + y + z) / 3 for x, y, z in zip(a, b, c))
    if sum(n * d for n, d in zip(_cruz(_sub(b, a), _sub(c, a)), _sub(meio, ref))) < 0:
        b, c = c, b
    return [(a, uv), (b, uv), (c, uv)]


def _esfera(centro, raios, uv, eixos=None, n_sub=1):
    """Elipsoide (octaedro subdividido); eixos: os três vetores dos raios (padrão x, y, z)."""
    ex, ey, ez = eixos or ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    v = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    faces = [[v[a], v[b], v[c]] for a, b, c in
             ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
    for _ in range(n_sub):
        novas = []
        for A, B, C in faces:
            ab, bc, ca = [tuple((x + y) / 2 for x, y in zip(p, q)) for p, q in ((A, B), (B, C), (C, A))]
            novas += [[A, ab, ca], [ab, B, bc], [ca, bc, C], [ab, bc, ca]]
        faces = novas

    def no(p):
        m = math.sqrt(sum(x * x for x in p)) or 1
        p = [x / m for x in p]
        return tuple(c + raios[0] * p[0] * ex[i] + raios[1] * p[1] * ey[i] + raios[2] * p[2] * ez[i]
                     for i, c in enumerate(centro))
    return [_tri(*[no(p) for p in t], centro, uv) for t in faces]


def gorro(cx, cy, cz, rx, rz, altura, uv_v=UV["vermelho"], uv_b=UV["branco"], n=SEGMENTOS, passos=5):
    """Faixa branca (base em cy), cone vermelho caído para trás e pompom branco (n lados, cone em `passos`)."""
    ang = [2 * math.pi * k / n for k in range(n)]
    faixa = 0.22 * altura

    def anel(y, s, zc=cz, xc=cx):
        return [(xc + rx * s * math.cos(a), y, zc + rz * s * math.sin(a)) for a in ang]
    tris = []
    y0, y1 = cy, cy + faixa
    baixo, cima, dentro = anel(y0, 1.0), anel(y1, 1.0), anel(y1, 0.86)
    for k in range(n):
        j = (k + 1) % n
        ref, abaixo = (cx, (y0 + y1) / 2, cz), (cx, y1 - 10 * altura, cz)
        tris += [_tri(baixo[k], baixo[j], cima[j], ref, uv_b), _tri(baixo[k], cima[j], cima[k], ref, uv_b),
                 _tri(dentro[k], cima[k], cima[j], abaixo, uv_b), _tri(dentro[k], cima[j], dentro[j], abaixo, uv_b)]

    def eixo(t):
        return (cx, y1 + altura * (0.78 * t - 0.18 * t ** 3), cz - altura * 0.75 * t * t)
    aneis = [(eixo(k / passos), k / passos) for k in range(passos + 1)]
    aneis = [(c, anel(c[1], 0.86 * (1 - t) + 0.08 * t, c[2], c[0])) for c, t in aneis]
    for k in range(passos):
        (ca, a), (cb, b) = aneis[k], aneis[k + 1]
        ref = tuple((x + y) / 2 for x, y in zip(ca, cb))
        for i in range(n):
            j = (i + 1) % n
            tris += [_tri(a[i], a[j], b[j], ref, uv_v), _tri(a[i], b[j], b[i], ref, uv_v)]
    r = 0.14 * altura
    return tris + _esfera(eixo(1.0), (r, r, r), uv_b)


def sacola(mao, direcao, tamanho, uv_m=UV["marrom"], uv_v=UV["vermelho"]):
    """Saco de presentes saindo da mão na direção do braço (fica pendurado quando o braço desce)."""
    d = direcao
    a = (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)
    e1 = _cruz(d, a)
    m = math.sqrt(sum(x * x for x in e1))
    e1 = tuple(x / m for x in e1)
    e2 = _cruz(d, e1)
    pescoco = tuple(h + 0.12 * tamanho * x for h, x in zip(mao, d))
    centro = tuple(h + 0.58 * tamanho * x for h, x in zip(mao, d))
    corpo = _esfera(centro, (0.40 * tamanho, 0.46 * tamanho, 0.40 * tamanho), uv_m, (e1, d, e2), 2)
    amarra = _esfera(pescoco, (0.11 * tamanho, 0.08 * tamanho, 0.11 * tamanho), uv_v, (e1, d, e2), 1)
    return corpo + amarra


def _caixa(centro, eixos, meias, uv):
    """Caixa (6 faces) com os eixos e as meias medidas dados."""
    cantos = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                cantos[sx, sy, sz] = tuple(c + sx * meias[0] * eixos[0][i] + sy * meias[1] * eixos[1][i] +
                                           sz * meias[2] * eixos[2][i] for i, c in enumerate(centro))
    faces = [((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)),
             ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)), ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)),
             ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1))]
    tris = []
    for a, b, c, d in faces:
        A, B, C, D = cantos[a], cantos[b], cantos[c], cantos[d]
        tris += [_tri(A, B, C, centro, uv), _tri(A, C, D, centro, uv)]
    return tris


def _base(direcao):
    d = direcao
    a = (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)
    e1 = _cruz(d, a)
    m = math.sqrt(sum(x * x for x in e1))
    e1 = tuple(x / m for x in e1)
    return e1, d, _cruz(d, e1)


def presente(mao, direcao, tamanho, uv_caixa, uv_fita):
    """Caixa de presente segura na mão (meio para dentro da palma), com duas fitas cruzadas e o laço."""
    e1, d, e2 = _base(direcao)
    h = tamanho / 2
    centro = tuple(m + 0.25 * tamanho * x for m, x in zip(mao, d))
    tris = _caixa(centro, (e1, d, e2), (h, h, h), uv_caixa)
    tris += _caixa(centro, (e1, d, e2), (1.04 * h, 1.04 * h, 0.18 * h), uv_fita)
    tris += _caixa(centro, (e1, d, e2), (0.18 * h, 1.04 * h, 1.04 * h), uv_fita)
    laco = tuple(c + 1.12 * h * x for c, x in zip(centro, d))          # do lado de fora da mão
    return tris + _esfera(laco, (0.35 * h, 0.16 * h, 0.35 * h), uv_fita, (e1, d, e2), 1)


def boca(corpo):
    """(osso, ponto da boca): a frente do focinho (os vértices mais à frente, sem pontas soltas), na parte de baixo."""
    zs = sorted(p[2] for p, _ in corpo)
    zmax = zs[int(0.998 * (len(zs) - 1))]
    frente = [(p, w) for p, w in corpo if zmax - 0.25 < p[2] <= zmax]
    exigir(len(frente) >= 10, "Focinho não encontrado")
    soma = {}
    for _, w in frente:
        for k, v in w.items():
            soma[k] = soma.get(k, 0) + v
    ys = sorted(p[1] for p, _ in frente)
    xs = [p[0] for p, _ in frente]
    y = ys[0] + 0.3 * (ys[-1] - ys[0])
    return max(soma, key=soma.get), ((min(xs) + max(xs)) / 2, y, zmax - 0.06)


# ---------- textura ----------

RELATORIO = []      # como cada cor entrou na textura ("bloco 3x3", "bloco 2x2", "cor mais próxima")


def _rgb(pal, k):
    return tuple(pal[4 * k:4 * k + 3])


def cores_na_textura(z, faces, cores):
    """(textura nova, [uv de cada cor]) na textura do próprio alien (mesmo tamanho e formato).
    Cada cor ganha uma entrada da paleta (livre, ou a menos usada, com os pixels dela passados para a cor mais
    próxima) e um bloco de texels que nenhum triângulo usa: 3x3 com margem; senão 3x3 ou 2x2 sem margem; senão
    2x2 de texels que só encostam num triângulo; senão 2x2 sem área de triângulo nenhuma (16 amostras por texel),
    o de menos triângulos em volta. Sem nada disso, a cor mais próxima que já existe num trecho uniforme da
    textura (a textura fica como está). Aumentar a textura NÃO serve: o u/v tem só 128 passos e, com o dobro
    do tamanho, quase metade dos vértices (os das bordas das ilhas) pegaria o texel vizinho."""
    import cd_texturas as tx
    w, h, bpp, sw = tx.info_textura(z, 0, len(z))
    exigir(bpp in (4, 8), "Textura em formato desconhecido")
    # 4 bits (16 cores): só usa entradas da paleta sem nenhum pixel (juntar cores ali apareceria)
    npal, nbytes, larg = (256, w * h, w) if bpp == 8 else (16, w * h // 2, w // 2)
    bruto = z[128:128 + nbytes]
    if sw:
        bruto = tx.desembaralhar(bruto, larg, h)
    if bpp == 8:
        px = bytearray(bruto)
    else:
        px = bytearray(v for b in bruto for v in (b & 15, b >> 4))
    pal = bytearray(z[128 + nbytes:128 + nbytes + 4 * npal])
    # texels usados: centro ou canto dentro de algum triângulo; `centro`: só os com o centro dentro (mais folgado)
    usado = bytearray(w * h)
    centro = bytearray(w * h)
    for t in faces:
        P = [(u * w, v * h) for u, v in t]
        (ax, ay), (bx, by), (cx, cy) = P
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        x0, x1 = max(0, int(min(p[0] for p in P)) - 1), min(w - 1, int(max(p[0] for p in P)) + 1)
        y0, y1 = max(0, int(min(p[1] for p in P)) - 1), min(h - 1, int(max(p[1] for p in P)) + 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if abs(den) < 1e-9:
                    usado[y * w + x] = centro[y * w + x] = 1
                    continue
                best = 99.0
                for n_q, (qx, qy) in enumerate(((x + 0.5, y + 0.5), (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1))):
                    l1 = ((by - cy) * (qx - cx) + (cx - bx) * (qy - cy)) / den
                    l2 = ((cy - ay) * (qx - cx) + (ax - cx) * (qy - cy)) / den
                    best = min(best, -min(l1, l2, 1 - l1 - l2))
                    if n_q == 0 and best <= 0.0:
                        centro[y * w + x] = 1
                if best <= 0.02:
                    usado[y * w + x] = 1
    livre = [[not any(usado[(y + j) * w + x + i] for j in (-1, 0, 1, 2, 3) for i in (-1, 0, 1, 2, 3)
                      if 0 <= y + j < h and 0 <= x + i < w) for x in range(w - 2)] for y in range(h - 2)]
    blocos = []
    for y in range(0, h - 2, 4):
        for x in range(0, w - 2, 4):
            if livre[y][x]:
                blocos.append((x, y, 3))
    # sem bloco com folga: blocos menores, sem margem (2x2 basta até 128 texels: o passo do u/v, 1/127, é no
    # máximo meio texel e a amostra cai dentro do bloco); por último, texels que só encostam num triângulo
    n2 = 2 if max(w, h) <= 128 else 3
    etapas = [(usado, 3), (usado, n2), (centro, n2), ("área", n2)]

    def blocos_soltos(mascara, n):
        if mascara == "área":
            return blocos_sem_area(n)
        return [(x, y, n) for y in range(h - n + 1) for x in range(w - n + 1)
                if not any(mascara[(y + j) * w + x + i] for j in range(n) for i in range(n))]

    def blocos_sem_area(n):
        """Blocos onde nenhum triângulo tem área (16 amostras por texel), do que tem menos área em volta (menos
        cor vazando nas bordas pelo filtro da textura) para o que tem mais. Os já pintados contam como usados."""
        area = [0.0] * (w * h)
        for t in faces:
            P = [(u * w, v * h) for u, v in t]
            (ax, ay), (bx, by), (cx, cy) = P
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9:
                continue
            for y in range(max(0, int(min(p[1] for p in P))), min(h - 1, int(max(p[1] for p in P))) + 1):
                for x in range(max(0, int(min(p[0] for p in P))), min(w - 1, int(max(p[0] for p in P))) + 1):
                    for s in range(16):
                        qx, qy = x + (s % 4 + 0.5) / 4, y + (s // 4 + 0.5) / 4
                        l1 = ((by - cy) * (qx - cx) + (cx - bx) * (qy - cy)) / den
                        l2 = ((cy - ay) * (qx - cx) + (ax - cx) * (qy - cy)) / den
                        if min(l1, l2, 1 - l1 - l2) >= 0:
                            area[y * w + x] += 1 / 16
        for k in pintados:
            area[k] += 99                          # pintado por uma cor anterior

        def soma(x0, y0, x1, y1):
            return sum(area[y * w + x] for y in range(max(0, y0), min(h, y1)) for x in range(max(0, x0), min(w, x1)))
        saida = [(soma(x - 1, y - 1, x + n + 1, y + n + 1), x, y) for y in range(h - n + 1) for x in range(w - n + 1)
                 if soma(x, y, x + n, y + n) == 0]
        return [(x, y, n) for _, x, y in sorted(saida)[:1]]           # só o melhor (refeito a cada cor)
    pintados = set()
    contagem = [0] * npal
    for k in px:
        contagem[k] += 1
    uvs, reservadas = [], set()
    for cor in cores:
        candidatas = [i for i in range(npal) if i not in reservadas and (bpp == 8 or not contagem[i])]
        if bpp == 4 and not candidatas:
            # 16 cores sem entrada livre: a de menor estrago (poucos pixels, cor parecida com outra)
            def estrago(i):
                return contagem[i] * min(sum((a - b) ** 2 for a, b in zip(_rgb(pal, i), _rgb(pal, j)))
                                         for j in range(npal) if j != i and j not in reservadas)
            k = min((i for i in range(npal) if i not in reservadas), key=estrago)
            if contagem[k] <= 0.01 * len(px):
                candidatas = [k]
        while not blocos and etapas:
            blocos = blocos_soltos(*etapas[0])
            if etapas[0][0] != "área" or not blocos:         # (a etapa da área é refeita a cada cor)
                etapas.pop(0)
        if blocos and candidatas:
            x, y, n = blocos.pop(len(blocos) // 2)
            blocos = [b for b in blocos if abs(b[0] - x) > n + 1 or abs(b[1] - y) > n + 1]
            # entrada da paleta: livre ou a menos usada (pixels dela -> a cor mais próxima)
            k = min(candidatas, key=lambda i: contagem[i])
            if contagem[k]:
                alvo = min((i for i in range(npal) if i != k and i not in reservadas and contagem[i]),
                           key=lambda i: sum((a - b) ** 2 for a, b in zip(_rgb(pal, i), _rgb(pal, k))))
                for j in range(len(px)):
                    if px[j] == k:
                        px[j] = alvo
                contagem[alvo] += contagem[k]
            reservadas.add(k)
            alfa = max(set(pal[3::4]), key=list(pal[3::4]).count)
            pal[4 * k:4 * k + 4] = bytes(cor) + bytes((alfa,))
            for j in range(n):
                for i in range(n):
                    px[(y + j) * w + x + i] = k
                    usado[(y + j) * w + x + i] = centro[(y + j) * w + x + i] = 1     # (para as etapas seguintes)
                    pintados.add((y + j) * w + x + i)
            contagem[k] = n * n
            uvs.append(((x + n / 2) / w, (y + n / 2) / h))
            RELATORIO.append("bloco %dx%d" % (n, n))
            continue
        RELATORIO.append("cor mais próxima (%dx%d, %d bits, %s)" % (w, h, bpp, "sem paleta" if blocos else "sem bloco"))
        # sem área livre: o trecho 3x3 uniforme de cor mais próxima
        melhor = None
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                k = px[y * w + x]
                if all(px[(y + j) * w + x + i] == k for j in (-1, 0, 1) for i in (-1, 0, 1)):
                    d = sum((a - b) ** 2 for a, b in zip(_rgb(pal, k), cor))
                    if melhor is None or d < melhor[0]:
                        melhor = (d, x, y)
        if melhor is None:
            # nem trecho uniforme: o texel cujo 3x3 tem a pior cor mais perto da pedida
            dist = [sum((a - b) ** 2 for a, b in zip(_rgb(pal, k), cor)) for k in range(npal)]
            melhor = min((max(dist[px[(y + j) * w + x + i]] for j in (-1, 0, 1) for i in (-1, 0, 1)), x, y)
                         for y in range(1, h - 1) for x in range(1, w - 1))
        uvs.append(((melhor[1] + 0.5) / w, (melhor[2] + 0.5) / h))
    out = bytes(px) if bpp == 8 else bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2))
    if sw:
        out = tx.embaralhar(out, larg, h)
    return z[:128] + out + bytes(pal) + z[128 + nbytes + 4 * npal:], uvs


def cores_da_textura(z, cod, malhas, cores):
    """cores_na_textura com as faces de todas as partes das `malhas` que usam a textura `cod`."""
    return cores_na_textura(z, [t for m in malhas for k in range(m.npartes) if m.textura(k) == cod
                                for t in m.faces_uv(k)], cores)


# ---------- alien ----------

def _espalhado(pts):
    return len(pts) >= 20 and min(max(p[i] for p in pts) - min(p[i] for p in pts) for i in (0, 2)) > 0.03


def cabeca(P, corpo):
    """(osso, pontos da cabeça) pelo osso "head"; sem ele, a parte mais alta do corpo (sem os 0,5% de vértices
    mais altos, que às vezes são pontas soltas)."""
    ossos = ac.ler_esqueleto(bytes(P[12][0][1]))["ossos"] if 12 in P else []
    cab = [k for k, o in enumerate(ossos) if o["num"] == NUM_CABECA]
    if cab:
        pts = [p for p, w in corpo if w.get(cab[0], 0) >= 0.5]
        if _espalhado(pts):
            return cab[0], pts
    ys = sorted(p[1] for p, _ in corpo)
    topo, base = ys[int(0.995 * (len(ys) - 1))], ys[0]
    alto = [(p, w) for p, w in corpo if topo - 0.12 * (topo - base) < p[1] <= topo]
    soma = {}
    for _, w in alto:
        for k, x in w.items():
            soma[k] = soma.get(k, 0) + x
    exigir(soma, "Cabeça não encontrada")
    osso = max(soma, key=soma.get)
    pts = [p for p, w in alto if w.get(osso, 0) >= 0.5] or [p for p, _ in alto]
    exigir(_espalhado(pts), "Cabeça não encontrada (malha sem largura: formato diferente)")
    return osso, pts


def ajuste(pts, altura_total):
    """(cx, cy, cz, rx, rz, altura do cone) do gorro colado na cabeça. A faixa não fica achatada (o raio menor
    é pelo menos 60% do maior) nem maior que 45% da altura do alien."""
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    alt = y1 - y0
    yb = y0 + 0.72 * alt
    corte = [p for p in pts if abs(p[1] - yb) < 0.12 * alt] or pts
    lo = [min(p[i] for p in corte) for i in (0, 2)]
    hi = [max(p[i] for p in corte) for i in (0, 2)]
    cx, cz = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    rx, rz = (hi[0] - lo[0]) / 2 * 1.04, (hi[1] - lo[1]) / 2 * 1.04
    maior = min(max(rx, rz), 0.225 * altura_total)
    rx, rz = max(min(rx, maior), 0.6 * maior), max(min(rz, maior), 0.6 * maior)
    return cx, yb, cz, rx, rz, 1.15 * (rx + rz)        # cone: 1,15 x a largura média da faixa


def com_gorro(pac, nome_pacote):
    """Pacote com o gorro (e os acessórios de EXTRAS). Devolve (pacote, texto)."""
    import cd_chama
    pacote = cd_chama.pacote
    P = pacote.ler(pac)
    m = Malha(P)
    corpo = m.corpo()
    osso, pts = cabeca(P, corpo)
    ys = [p[1] for p, _ in corpo]
    cx, cy, cz, rx, rz, alt = ajuste(pts, max(ys) - min(ys))
    # cores na textura da parte de maior textura (o gorro entra nos lotes dela)
    texs = dict(P[0])
    parte = max(range(m.npartes), key=lambda k: len(texs.get(struct.unpack_from("<I", m.partes[k], 28)[0], b"")))
    cod_tex = struct.unpack_from("<I", m.partes[parte], 28)[0]
    extras = EXTRAS.get(nome_pacote, [])
    nomes_cores = ["vermelho", "branco"]
    if any(e[0].startswith("sacola") for e in extras):
        nomes_cores.append("marrom")
    if any(e[0] == "presente" and e[4] == "verde" for e in extras):
        nomes_cores.append("verde")
    valor = {"vermelho": VERMELHO, "branco": BRANCO, "marrom": MARROM, "verde": VERDE}
    z_novo, lista_uv = cores_da_textura(bytes(texs[cod_tex]), cod_tex, [m], [valor[c] for c in nomes_cores])
    uv = dict(zip(nomes_cores, lista_uv))
    grupos = [(gorro(cx, cy, cz, rx, rz, alt, uv["vermelho"], uv["branco"]), osso)]
    texto = "gorro na cabeça (osso %d, faixa %.2f x %.2f a %.2f de altura)" % (osso, rx * 2, rz * 2, cy)
    if extras:
        ossos = ac.ler_esqueleto(bytes(P[12][0][1]))["ossos"]
        por_num = {o["num"]: k for k, o in enumerate(ossos)}
        import cd_xlr8_poe as x
        J = x.pose_cosmic(ossos, {}, {})

        def na_mao(num_mao, num_antebraco):
            mao = J[por_num[num_mao]]
            d = _sub(mao, J[por_num[num_antebraco]])
            dn = math.sqrt(sum(v * v for v in d))
            return mao, tuple(v / dn for v in d)
        feitos = []
        for e in extras:
            if e[0] == "sacola":
                mao, d = na_mao(e[1], e[2])
                grupos.append((sacola(mao, d, e[3], uv["marrom"], uv["vermelho"]), por_num[e[1]]))
                feitos.append("sacola na mão")
            elif e[0] == "presente":
                mao, d = na_mao(e[1], e[2])
                grupos.append((presente(mao, d, e[3], uv[e[4]], uv["branco"]), por_num[e[1]]))
                feitos.append("presente %s" % e[4])
            elif e[0] == "sacola_boca":
                osso_boca, ponto = boca(corpo)
                d = (0.0, -0.99, 0.12)
                grupos.append((sacola(ponto, d, e[1], uv["marrom"], uv["vermelho"]), osso_boca))
                feitos.append("sacola na boca (osso %d)" % osso_boca)
        texto += " + " + ", ".join(feitos)
    desc, dados, n = m.na_parte(grupos, parte)
    itens = {k: list(P[k]) for k in (0, 4, 22)}
    itens[0] = [(h, z_novo if h == cod_tex else d_) for h, d_ in itens[0]]
    itens[4] = [(h, desc if h == m.raiz else d_) for h, d_ in itens[4]]
    itens[22] = [(m.raiz, dados)]
    subs = [(k, ra.banco(k, itens[k])) if k in itens else (k, pac[q:q + n_]) for k, q, n_ in
            pacote.subpacotes(pac, "<")[1]]
    saida = ra.fechar(subs, pac)
    R = pacote.ler(saida)
    ra.conferir_pacote(R, P)
    conferir_malha(m, corpo, Malha(R))
    return saida, "%s, %d triângulos" % (texto, n)


def conferir_malha(m, corpo, m2):
    """A malha original continua no mesmo lugar (posições regravadas na caixa nova; o gorro entra no meio da lista,
    no fim da parte), com as mesmas partes e a mesma quantidade de partes."""
    antes = [p for p, _ in corpo]
    depois = [p for p, _ in m2.corpo()]
    extra = len(depois) - len(antes)
    tol = 2e-3 * max(max(m.meia), 1.0)
    k = next((j for j, (a, b) in enumerate(zip(antes, depois)) if math.dist(a, b) > tol), len(antes))
    exigir(extra > 0 and m2.npartes == m.npartes and
           all(math.dist(a, b) <= tol for a, b in zip(antes[k:], depois[k + extra:])), "A malha original mudou")


def saidas(f, indice, novos=None, pacotes=None):
    """{caminho: pacote com gorro} para os aliens de ALIENS (lendo de `novos` o que já foi mudado)."""
    novos = novos or {}
    saida, resumo = {}, []
    for nome in sorted(pacotes or ALIENS):
        copias = sorted(n for n in indice if n.endswith("/" + nome))
        if not copias:
            continue
        base = novos.get(copias[0]) or ra.ler_arquivo(f, indice, copias[0])
        try:
            novo, texto = com_gorro(base, nome)
        except (ValueError, KeyError, IndexError) as e:
            resumo.append("%s (%s): sem gorro (%s)" % (ALIENS.get(nome, nome), nome, e))
            continue
        for n in copias:
            saida[n] = novo
        resumo.append("%s: %s, %d -> %d bytes" % (ALIENS.get(nome, nome), texto, len(base), len(novo)))
    return saida, resumo


# ---------- personagens das fases (Ben, inimigos, chefes, civis) e cenas especiais ----------
#
# Nas fases, os modelos ficam separados por tipo (ver cd_spav.py): malhas em l_<fase>_kv.psp, descrições em
# l_<fase>_d.psp, texturas em l_<fase>_t.psp e esqueletos no l_<fase>.psp. A chave da malha e da descrição é o
# campo 36 do personagem na char.ddf; a do esqueleto, o campo 72. Os pacotes g_usndr/g_uterr/g_uzom (cenas
# especiais contra os chefes) têm vários modelos (aliens e civis), cada um com o seu esqueleto dentro.

PULAR = {"cooper_center_arm", "cooper_left_arm", "cooper_right_arm"}     # braços soltos do chefe, sem cabeça
CENAS = ("g_usndr.psp", "g_uterr.psp", "g_uzom.psp")


def personagens(f, indice):
    """({código da malha: nome}, {código da malha: código do esqueleto}) pela char.ddf."""
    regs = ra.registros_ddf(ra.ler_arquivo(f, indice, "scripts/char.ddf"), "<")
    nomes, esqs = {}, {}
    for _, d in regs.values():
        if len(d) == 460 and d[:10] == b"character_":
            h = struct.unpack_from("<I", d, 36)[0]
            nomes[h] = d[10:36].split(b"\0")[0].decode()
            esqs[h] = struct.unpack_from("<I", d, 72)[0]
    return nomes, esqs


def vestir(malhas, descs, texs, esqueletos, nomes):
    """Gorro em cada malha (menos PULAR). malhas/descs {código: bytes}, texs {código: textura},
    esqueletos {código da malha: esqueleto ou None}. As malhas que dividem uma textura usam o mesmo cantinho dela
    (livre = que nenhuma malha usa). Devolve ({código: malha}, {código: descrição}, {textura: nova}, resumo)."""
    todas, resumo = {}, []
    for h, dados in malhas.items():
        if h in descs:
            try:
                todas[h] = Malha({22: [(h, dados)], 4: [(h, descs[h])]})
            except ValueError as e:
                resumo.append("%s: sem gorro (%s)" % (nomes.get(h, "%08x" % h), e))

    def cod(m, k):
        return struct.unpack_from("<I", m.partes[k], 28)[0]
    escolha = {}
    for h, m in todas.items():
        com_tex = [k for k in range(m.npartes) if cod(m, k) in texs]
        if nomes.get(h) not in PULAR and com_tex:
            parte = max(com_tex, key=lambda k: len(texs[cod(m, k)]))
            escolha[h] = (parte, cod(m, parte))
    novas_tex, uv_tex = {}, {}
    for c in sorted({c for _, c in escolha.values()}):
        try:                                       # todas as partes de todas as malhas (até as sem gorro)
            novas_tex[c], uv_tex[c] = cores_da_textura(texs[c], c, list(todas.values()), [VERMELHO, BRANCO])
        except ValueError as e:
            resumo.append("textura %08x: %s" % (c, e))
    novas_m, novas_d, usadas = {}, {}, set()
    for h, (parte, c) in escolha.items():
        nome, m = nomes.get(h, "%08x" % h), todas[h]
        if c not in uv_tex:
            continue
        try:
            corpo = m.corpo()
            sk = esqueletos.get(h)
            osso, pts = cabeca({12: [(0, sk)]} if sk else {}, corpo)
            ys = [p[1] for p, _ in corpo]
            cx, cy, cz, rx, rz, alt = ajuste(pts, max(ys) - min(ys))
            desc, dados, _ = m.na_parte([(gorro(cx, cy, cz, rx, rz, alt, *uv_tex[c], n=8, passos=4), osso)], parte)
            conferir_malha(m, corpo, Malha({22: [(h, dados)], 4: [(h, desc)]}))
        except ValueError as e:
            resumo.append("%s: sem gorro (%s)" % (nome, e))
            continue
        novas_m[h], novas_d[h] = dados, desc
        usadas.add(c)
        resumo.append("%s (+%d)" % (nome, len(dados) - len(m.dados) + len(desc) - len(m.desc)))
    return novas_m, novas_d, {c: novas_tex[c] for c in usadas}, resumo


def _unicos(itens, chaves):
    """{chave: bytes} conferindo que as chaves que vão mudar não têm cópias diferentes (cópias iguais, como a
    descrição repetida do criminalalien_sniper em l_pari, são trocadas juntas pelo cd_spav.regravar)."""
    exigir(all(len(set(itens[h])) == 1 for h in chaves if h in itens), "Chave repetida no pacote")
    return {h: v[0] for h, v in itens.items()}


def saidas_fases(f, indice, novos=None):
    """{caminho: arquivo novo} com o gorro nos personagens das fases e das cenas especiais."""
    import cd_spav as S
    novos = novos or {}
    nomes, esqs = personagens(f, indice)

    def ler(n):
        return novos.get(n) or ra.ler_arquivo(f, indice, n)
    saida, resumo = {}, []
    pastas = sorted({n.split("/")[2] for n in indice if n.startswith("psp_game/usrdir/l_") and n.endswith("_kv.psp")})
    for p in pastas:
        base = "psp_game/usrdir/%s/%s" % (p, p)
        kv, dd, tt, lp = (ler(base + s) for s in ("_kv.psp", "_d.psp", "_t.psp", ".psp"))
        sub = S.blocos(kv)
        malhas = _unicos(S.itens(sub[22]), ())
        descs, texs = _unicos(S.itens(dd), malhas), S.itens(tt)
        sks = {h: v[0] for h, v in S.itens(S.blocos(lp)[12]).items()} if 12 in S.blocos(lp) else {}
        nm, nd, nt, r = vestir(malhas, descs, {h: v[0] for h, v in texs.items()},
                               {h: sks.get(esqs.get(h)) for h in malhas}, nomes)
        _unicos(texs, nt)
        if nm:
            saida[base + "_kv.psp"] = S.regravar(kv, {22: S.regravar(sub[22], nm)})
            saida[base + "_d.psp"] = S.regravar(dd, nd)
            saida[base + "_t.psp"] = S.regravar(tt, nt)
            # relê e confere
            exigir({h: v[0] for h, v in S.itens(S.blocos(saida[base + "_kv.psp"])[22]).items()} ==
                   {**malhas, **nm}, "Malhas regravadas erradas")
            exigir({h: v[0] for h, v in S.itens(saida[base + "_d.psp"]).items()} == {**descs, **nd},
                   "Descrições regravadas erradas")
            exigir({h: v[0] for h, v in S.itens(saida[base + "_t.psp"]).items()} ==
                   {**{h: v[0] for h, v in texs.items()}, **nt}, "Texturas regravadas erradas")
        resumo.append("%s: %s" % (p, ", ".join(r)))
    for nome in CENAS:
        for n in sorted(x for x in indice if x.endswith("/" + nome)):
            pac = ler(n)
            b = S.blocos(pac)
            malhas = _unicos(S.itens(b[22]), ())
            descs, texs = _unicos(S.itens(b[4]), malhas), S.itens(b[0])
            sks = {h: v[0] for h, v in S.itens(b[12]).items()} if 12 in b else {}
            nm, nd, nt, r = vestir(malhas, descs, {h: v[0] for h, v in texs.items()},
                                   {h: sks.get(esqs.get(h)) for h in malhas}, nomes)
            _unicos(texs, nt)
            if nm:
                novo = S.regravar(pac, {22: S.regravar(b[22], nm), 4: S.regravar(b[4], nd),
                                        0: S.regravar(b[0], nt)})
                b2 = S.blocos(novo)
                exigir(all(b2[k] == b[k] for k in b if k not in (0, 4, 22)), "Outros blocos mudaram")
                exigir({h: v[0] for h, v in S.itens(b2[22]).items()} == {**malhas, **nm}, "Malhas erradas")
                saida[n] = novo
            resumo.append("%s: %s" % (n.split("usrdir/")[-1], ", ".join(r)))
    return saida, resumo


if __name__ == "__main__":
    import cd_iso
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    with open(sys.argv[1], "rb") as f:
        indice = cd_iso.listar(f)
        novos, resumo = saidas(f, indice)
        outros, resumo2 = saidas_fases(f, indice, novos)
        novos.update(outros)
    print("\n".join(resumo + resumo2))
    ra.gravar(Path(sys.argv[1]), Path(sys.argv[2]), indice, novos, ())
