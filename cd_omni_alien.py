"""Aliens do Ben 10: Omniverse (Wii) no lugar de aliens do Cosmic Destruction, direto dos arquivos do Omniverse.

Uso:
  python cd_omni_alien.py ALIEN pasta_omniverse1 jogo_com_mod.iso saida.iso [--previa imagem.png]
  ALIEN: fera (Terraspin), feedback (Gelo), diamante (Humungossauro), gravattack (NRG), arctiguana (Anfíbio), bloxx (Armadilo)

pasta_omniverse1 = arquivos extraídos do .rvz:  DolphinTool extract -i "Ben 10 - Omniverse (USA).rvz" -o pasta -g

Formato do modelo (decifrado comparando estruturas; veja docs/pendencias.md). Dentro do template
descomprimido (cd_omni.py), os dados ficam desalinhados em 1 byte e em big endian:
  coordenadas de textura: pares u16 (/4096), um vetor por malha, seguidos de 8 bytes;
  vértices: 16 bytes = posição s16 x,y,z (/4096), osso 1, osso 2, normal s8 x,y,z, 0, peso 1, peso 2, 0, 0
            (FF FF FF FF = só o osso 1), um vetor por malha, na mesma ordem;
  depois, uma cor RGB565 por vértice;
  listas de desenho do Wii: 0x98|formato = faixa de triângulos, 0x90|formato = triângulos, u16 quantidade,
            e por vértice u16 posição, normal, cor (iguais) e u16 coordenada de textura; cada malha tem
            4 níveis de detalhe e aqui se usa o mais detalhado;
  texturas (outro template, "c_<nome>_d"): bloco com largura, altura, níveis e tamanho (u32) e os dados em
            CMPR (DXT1 do Wii: ladrilhos 8x8 com 4 blocos 4x4, cores RGB565 big endian).
Eixos do Omniverse: Z para cima, +Y para a frente.
Cada alien novo usa os golpes, as animações e os sons do alien que substitui (as animações do Omniverse
ainda não foram convertidas).
"""
import argparse
import math
import os
import re
import struct
from pathlib import Path

import cd_chama
import cd_cipo
import cd_iso
import cd_omni
import cd_rath as ra

exigir = ra.exigir
# alien: (personagem no Omniverse, texturas por malha (a última vale para as seguintes), pacote substituído)
ALIENS = {
    "fera": ("Wildmutt", ["c_wildmutt_d", "c_wildmutt_equip_d"], "/g_ts.psp", "Terraspin"),
    "feedback": ("Feedback", ["c_feedback_d"], "/g_ec.psp", "Eco Eco"),   # o Gelo (645 KB) não cabia na roda
    "diamante": ("Diamondhead", ["c_diamondhead_teen_d"], "/g_hm.psp", "Humungossauro"),
    "gravattack": ("Gravattack", ["c_gravattack_d"], "/g_nr.psp", "NRG"),
    "arctiguana": ("Arctiguana", ["c_arctiguana_young_d"], "/g_af.psp", "Anfíbio"),
    "bloxx": ("Bloxx", ["c_blox_d"], "/g_ad.psp", "Armadilo"),
}


# ---------- leitura do Omniverse ----------

def _pasta_templates(pasta):
    d = os.path.join(pasta, "DATA", "files", "EntityTemplates")
    return d if os.path.isdir(d) else pasta


def _indice(pasta):
    """Índice guardado em disco: chave (personagem ou textura) -> arquivo. Evita descomprimir tudo de novo."""
    import json
    caminho = os.path.join(pasta, "cd_indice_omni.json")
    try:
        return caminho, json.load(open(caminho, encoding="utf-8"))
    except (OSError, ValueError):
        return caminho, {}


def _primeiro_bloco(b):
    """Só o primeiro bloco descomprimido (onde fica o CHAR_<nome>): bem mais rápido que o arquivo todo."""
    n = struct.unpack_from(">I", b, 12)[0]
    pos = struct.unpack_from(">%dI" % n, b, 0x10)
    ini, fim = pos[0] & 0x7FFFFFFF, (pos[1] & 0x7FFFFFFF) if n > 1 else len(b)
    return b[ini:fim] if pos[0] & 0x80000000 else cd_omni.lzf(b[ini:fim])


def achar_template(pasta, teste, chave=None, so_inicio=False):
    """Template descomprimido que passa no `teste`. Com `chave`, usa e atualiza o índice em disco;
    com `so_inicio`, filtra pelo primeiro bloco antes de descomprimir o arquivo inteiro."""
    import json
    d = _pasta_templates(pasta)
    caminho, indice = _indice(pasta) if chave else (None, {})
    if chave in indice and os.path.exists(os.path.join(d, indice[chave])):
        x = cd_omni.abrir(open(os.path.join(d, indice[chave]), "rb").read())
        if teste(x):
            return x
    for f in sorted(os.listdir(d)):
        if not f.endswith(".et"):
            continue
        b = open(os.path.join(d, f), "rb").read()
        if so_inicio and not teste(_primeiro_bloco(b)):
            continue
        x = cd_omni.abrir(b)
        if teste(x):
            if chave:
                indice[chave] = f
                try:
                    json.dump(indice, open(caminho, "w", encoding="utf-8"), indent=1)
                except OSError:
                    pass
            return x
    raise SystemExit("Template não encontrado em " + d)


def listas_de_desenho(d):
    """[(início, primitivas)] de cada lista com 3 ou mais primitivas."""
    def ler(p):
        prims = []
        while p < len(d) - 3:
            c = d[p]
            if c == 0:
                p += 1
                continue
            n = struct.unpack_from(">H", d, p + 1)[0]
            if c & 0xF8 not in (0x90, 0x98) or not 1 <= n <= 3000 or p + 3 + 8 * n > len(d):
                break
            prims.append((c & 0xF8, [struct.unpack_from(">4H", d, p + 3 + 8 * k) for k in range(n)]))
            p += 3 + 8 * n
        return prims, p
    saida, p = [], 0
    while p < len(d) - 3:
        if d[p] & 0xF8 in (0x90, 0x98) and 3 <= struct.unpack_from(">H", d, p + 1)[0] <= 3000:
            prims, q = ler(p)
            if len(prims) >= 3 and all(v[0] == v[1] == v[2] for _, vs in prims for v in vs):
                if saida and p - saida[-1][2] > 0x1000:     # longe do modelo: outro objeto (efeito)
                    break
                saida.append((p, prims, q))
                p = q
                continue
        p += 1
    return saida


def vertice_ok(d, o):
    n = struct.unpack_from("3b", d, o + 8)
    return 50 < math.sqrt(sum(x * x for x in n)) < 72 and d[o + 15] in (0, 0xFF) or \
        (50 < math.sqrt(sum(x * x for x in n)) < 72 and d[o + 12:o + 15] == b"\0\0\0")


def modelo(d, nivel=0):
    """[(vértices [(pos, {osso: peso})], uvs, triângulos [(i, i, i) com (pos, uv)])] do nível de detalhe
    `nivel` (0 = o mais detalhado; o Omniverse tem 4)."""
    listas = listas_de_desenho(d)
    exigir(listas, "Nenhuma lista de desenho encontrada")
    malhas, assinatura = [], None
    for p, prims, _ in listas:               # 4 níveis seguidos por malha, mesmos vetores
        todos = [v for _, vs in prims for v in vs]
        a = (max(v[0] for v in todos), max(v[3] for v in todos))
        if malhas and a[0] < malhas[-1][0] and a[1] < malhas[-1][1] and \
                (a[0] >= 0.9 * malhas[-1][0] or malhas[-1][0] - a[0] <= 8):
            malhas[-1][3].append(prims)
            continue
        malhas.append([a[0] + 1, a[1] + 1, p, [prims]])
    nv, nu = sum(m[0] for m in malhas), sum(m[1] for m in malhas)
    # o vetor de vértices: a posição em que (quase) todos os registros têm normal válida
    primeira = listas[0][0]
    passo = max(1, nv // 300)
    # o começo do vetor: 8 bytes antes dele = 6 zeros + u16 (em todos os personagens vistos)
    cands = [o for o in range(8 + 4 * nu, primeira - 16 * nv)
             if d[o - 8:o - 2] == b"\0" * 6 and vertice_ok(d, o) and vertice_ok(d, o + 16)]
    if not cands:
        cands = sorted(range(1, primeira - 16 * nv, 2),
                       key=lambda o: -sum(vertice_ok(d, o + 16 * k) for k in range(0, nv, passo)))[:12]
    def uv_ok(o):
        u0 = o - 8 - 4 * nu
        return u0 >= 0 and all(struct.unpack_from(">H", d, u0 + 2 * k)[0] <= 8192 for k in range(2 * nu))
    melhor = max(cands, key=lambda o: (uv_ok(o), sum(vertice_ok(d, o + 16 * k) for k in range(nv))))
    validos = sum(vertice_ok(d, melhor + 16 * k) for k in range(nv))
    exigir(validos > 0.9 * nv, "Vetor de vértices não encontrado (%d de %d)" % (validos, nv))
    uv0 = melhor - 8 - 4 * nu
    exigir(all(struct.unpack_from(">H", d, uv0 + 2 * k)[0] <= 8192 for k in range(2 * nu)),
           "Coordenadas de textura fora do esperado")
    saida, v0, u0 = [], melhor, uv0
    for nvm, num, _, niveis in malhas:
        vs = []
        for k in range(nvm):
            o = v0 + 16 * k
            pos = tuple(x / 4096 for x in struct.unpack_from(">3h", d, o))
            ossos = (d[o + 6], d[o + 7], d[o + 11])           # até três ossos
            ws = d[o + 12:o + 15]
            if d[o + 12:o + 16] == b"\xff" * 4 or sum(ws) == 0:
                pesos = {ossos[0]: 1.0}
            else:
                pesos = {}
                for osso, w in zip(ossos, ws):
                    if w:
                        pesos[osso] = pesos.get(osso, 0) + w / 255
            vs.append((pos, pesos, tuple(x / 64 for x in struct.unpack_from("3b", d, o + 8))))
        uvs = [tuple(x / 4096 for x in struct.unpack_from(">2H", d, u0 + 4 * k)) for k in range(num)]
        tris = []
        for tipo, lista in niveis[min(nivel, len(niveis) - 1)]:
            if tipo == 0x98:
                for i in range(len(lista) - 2):
                    t = [lista[i], lista[i + 1], lista[i + 2]]
                    if i % 2:
                        t[0], t[1] = t[1], t[0]
                    if len({x[0] for x in t}) == 3:
                        tris.append(t)
            else:
                tris += [lista[i:i + 3] for i in range(0, len(lista) - 2, 3)]
        saida.append((vs, uvs, tris))
        v0 += 16 * nvm
        u0 += 4 * num
    return saida


def rgb565(c):
    return ((c >> 11) * 255 // 31, ((c >> 5) & 63) * 255 // 63, (c & 31) * 255 // 31)


def cmpr(dados, w, h):
    px, q = [(0, 0, 0, 0)] * (w * h), 0
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            for sb in range(4):
                bx, by = tx + (sb % 2) * 4, ty + (sb // 2) * 4
                c0, c1 = struct.unpack_from(">2H", dados, q)
                idx = dados[q + 4:q + 8]
                q += 8
                a, b = rgb565(c0), rgb565(c1)
                if c0 > c1:
                    pal = [a, b, tuple((2*x + y) // 3 for x, y in zip(a, b)), tuple((x + 2*y) // 3 for x, y in zip(a, b))]
                else:
                    pal = [a, b, tuple((x + y) // 2 for x, y in zip(a, b)), (0, 0, 0)]
                for y in range(4):
                    for x in range(4):
                        if by + y < h and bx + x < w:
                            px[(by + y) * w + bx + x] = pal[(idx[y] >> (6 - 2 * x)) & 3] + (255,)
    return px


def textura(d, nome):
    p = d.find(nome.encode() + b"\0")
    exigir(p >= 0, "Textura %s não encontrada" % nome)
    h = d.index(b"\xbb\xbb\xbb\xbb", p)
    w, hh, _, tam = struct.unpack_from(">4I", d, h + 13)
    exigir(w * hh // 2 <= tam and w <= 1024 and hh <= 1024, "Textura em formato inesperado")
    return (nome, w, hh, cmpr(d[h + 29:h + 29 + tam], w, hh))


def tem_textura(x, nome):
    p = x.find(nome.encode() + b"\0")
    if p < 0:
        return False
    h = x.find(b"\xbb\xbb\xbb\xbb", p)
    if h < 0 or h - p > 0x60:
        return False
    w, hh, _, tam = struct.unpack_from(">4I", x, h + 13)
    return 8 <= w <= 1024 and 8 <= hh <= 1024 and w * hh // 2 <= tam <= w * hh


def carregar(alien, pasta, nivel=0):
    personagem, nomes, _, _ = ALIENS[alien]
    corpo = achar_template(pasta, lambda x: b"CHAR_%s\0" % personagem.encode() in x[:0x100],
                           chave="CHAR_" + personagem, so_inicio=True)
    ms = modelo(corpo, nivel)
    texs = {n: textura(achar_template(pasta, lambda x, n=n: tem_textura(x, n), chave="tex_" + n), n) for n in nomes}
    return ms, [texs[nomes[min(i, len(nomes) - 1)]] for i in range(len(ms))]


# ---------- para o Cosmic ----------

def girar(p):
    """Omniverse (Z para cima, +Y frente) -> Cosmic (Y para cima, +Z frente)."""
    return (-p[0], p[2], p[1])


def preparar(ms, tex, alvo):
    """Triângulos [(pos, uv)] já no lugar do alien-base, e as partes (ossos do Omniverse) de cada ponto."""
    pontos = [girar(v[0]) for vs, _, _ in ms for v in vs]
    a = [p for p, _ in alvo]
    lo, hi = cd_chama.limites(pontos)
    alo, ahi = cd_chama.limites(a)
    # Todos os aliens do Cosmic olham para +z (peito e cabeça à frente em todos), e o Omniverse girado também.
    # A heurística cd_chama.frente() erra no Gelo, no Humungossauro e no Eco Eco: não usar (virava o alien).
    giro = 1
    s = (ahi[1] - alo[1]) / (hi[1] - lo[1])

    # centro pela mediana: caudas e asas compridas não arrastam o corpo para fora do lugar
    def mediana(v):
        v = sorted(v)
        return v[len(v) // 2]
    mx, mz = mediana([p[0] for p in pontos]), mediana([p[2] for p in pontos])
    ax, az = mediana([p[0] for p in a]), mediana([p[2] for p in a])

    def mover(p):
        p = girar(p)
        x, z = (p[0] - mx, p[2] - mz) if giro > 0 else (mx - p[0], mz - p[2])
        return (x * s + ax, (p[1] - lo[1]) * s + alo[1], z * s + az)
    malhas = []
    cd_cipo.PESOS_POE.clear()
    for m, (vs, uvs, tris) in enumerate(ms):
        lista = []
        for t in tris:
            tri = []
            for i in t:
                pos = mover(vs[i[0]][0])
                cd_cipo.PESOS_POE.setdefault(cd_cipo.chave(pos), {("omni", o): w for o, w in vs[i[0]][1].items()})
                tri.append((pos, uvs[i[3]]))
            # O Omniverse ordena os vértices no sentido oposto ao do PoE (medido pelas normais do arquivo:
            # 99% contra 2%), e o montador (cd_chama/cd_cipo) inverte cada triângulo na convenção do PoE.
            # Sem esta troca o modelo fica do avesso: o PSP mostra o lado de dentro e o alien parece andar de costas.
            lista.append([tri[0], tri[2], tri[1]])
        malhas.append((lista, tex[m]))
    return malhas


def gerar(alien, pasta, entrada, destino, previa_png=None):
    ms, tex = carregar(alien, pasta)
    pacote_base, nome_base = ALIENS[alien][2], ALIENS[alien][3]
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        copias = [n for n in indice if n.endswith(pacote_base)]
        exigir(copias, "Pacote do %s (%s) não encontrado" % (nome_base, pacote_base[1:]))

        def ler(n):
            f.seek(indice[n][1] * 2048)
            return f.read(indice[n][2])
        base = ler(copias[0])
        for n in copias:
            exigir(ler(n) == base, "Cópias de %s diferentes: %s" % (pacote_base[1:], n))
        sf = cd_chama.pacote.ler(ler(next(n for n in indice if n.endswith("/g_sf.psp"))))
        tex_sf, = struct.unpack_from("<I", dict(sf[4])[sf[22][0][0]], 176)
        cabecalho = dict(sf[0])[tex_sf]                  # cabeçalho 64x128
        alvo = cd_chama.corpo_psp(cd_chama.pacote.ler(base))
        malhas = preparar(ms, tex, alvo)
        tris, pixels = cd_cipo.atlas(malhas)
        if previa_png:
            cd_cipo.previa(tris, alvo, previa_png, alinhar=False)
        novo = cd_chama.montar(base, tris, pixels, nome="omni_" + alien, cabecalho=cabecalho,
                               encaixe=cd_cipo.encaixe_por_partes(alvo, alinhar=None))
    ra.gravar(entrada, destino, indice, {n: novo for n in copias}, ())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("alien", choices=sorted(ALIENS))
    parser.add_argument("pasta")
    parser.add_argument("entrada", type=Path)
    parser.add_argument("destino", type=Path)
    parser.add_argument("--previa", dest="previa_png", type=Path)
    gerar(**vars(parser.parse_args()))
