"""Cipó Selvagem (do Protector of Earth) no lugar do Ameaça Aquática, direto das duas ISOs, sem save state.

Uso: python cd_cipo.py poe.iso jogo_com_mod.iso saida.iso [--previa imagem.png]

De onde vem cada coisa (veja docs/pendencias.md):
  - modelo: 99_95.r4s do PoE (cd_r4s.py descomprime), modelo "M Arms" = Cipó Selvagem, 20 malhas;
    cada malha é desenhada como uma faixa de triângulos, na pose neutra, no espaço do personagem;
  - textura: objeto 0x623800 do PoE (largura, altura, paleta de 256 cores RGBA, 8 bits por pixel,
    embaralhada; os pixels começam 16 bytes depois do ponteiro); UV = valor / 4096.
Como no Chama e no XLR8 (cd_chama.py): o corpo é ajustado à altura do Ameaça Aquática e cada vértice
herda os ossos do ponto mais próximo dele. O Cipó usa os golpes, as animações e os sons do Ameaça.
"""
import argparse
import math
import struct
from pathlib import Path

import cd_chama
import cd_iso
import cd_poe
import cd_rath as ra
import cd_texturas

exigir = ra.exigir
NOME_MODELO = b"M Arms"
TIPO_TEXTURA = 0x623800
ESCALA_UV = 8.0                      # UV de 16 bits / 32768 * 8 = valor / 4096


PESOS_POE = {}                       # posição (arredondada) -> {parte do PoE: peso}


def alinhar_virado(tris, alvo):
    """Como cd_chama.alinhar, mas com o giro fixo de 180°: o Cipó do arquivo do PoE olha para -z e os aliens do
    Cosmic para +z. A heurística cd_chama.frente() não percebe isso (as quatro pernas de raiz a confundem) e o
    Cipó andava de costas no jogo."""
    pontos = [(-p[0], p[1], -p[2]) for vs in tris for p, _ in vs]
    a = [p for p, _ in alvo]
    (lo, hi), (alo, ahi) = cd_chama.limites(pontos), cd_chama.limites(a)
    s = (ahi[1] - alo[1]) / (hi[1] - lo[1])

    def mover(p):
        p = (-p[0], p[1], -p[2])
        return ((p[0] - (lo[0] + hi[0]) / 2) * s + (alo[0] + ahi[0]) / 2,
                (p[1] - lo[1]) * s + alo[1],
                (p[2] - (lo[2] + hi[2]) / 2) * s + (alo[2] + ahi[2]) / 2)
    return [[(mover(p), uv) for p, uv in vs] for vs in tris]


def chave(p):
    return tuple(round(x, 4) for x in p)


def encaixe_por_partes(alvo, alinhar=cd_chama.alinhar):  # o Cipó passa alinhar_virado
    """Como cd_chama.vestir, mas cada parte do PoE (osso) segue UM conjunto de ossos do alien-base,
    decidido pela maioria dos vértices dessa parte. Sem isso, vértices vizinhos do mesmo braço iam para
    ossos diferentes e se separavam com a animação (o corpo virava pontas)."""
    def encaixar(tris):
        alinhados = alinhar(tris, alvo) if alinhar else tris
        pontos, vid, faces, origem = [], {}, [], []
        for vs, vs0 in zip(alinhados, tris):
            f = []
            for (p, uv), (p0, _) in zip(vs, vs0):
                k = chave(p) + chave(uv)
                if k not in vid:
                    vid[k] = len(pontos)
                    pontos.append((p, uv))
                    origem.append(PESOS_POE.get(chave(p0), {}))
                f.append(vid[k])
            faces.append((f[0], f[2], f[1]))
        perto, memo = [], {}
        for p, _ in pontos:
            k = chave(p)
            if k not in memo:
                memo[k] = min(alvo, key=lambda a: (a[0][0]-p[0])**2 + (a[0][1]-p[1])**2 + (a[0][2]-p[2])**2)[1]
            perto.append(memo[k])
        votos = {}
        for pesos_poe, viz in zip(origem, perto):
            if pesos_poe:
                dono = max(pesos_poe, key=pesos_poe.get)
                acc = votos.setdefault(dono, {})
                for osso, w in viz.items():
                    acc[osso] = acc.get(osso, 0) + w

        def dois_maiores(d):
            m = sorted(d.items(), key=lambda x: -x[1])[:2]
            s = sum(w for _, w in m) or 1
            return {o: w / s for o, w in m}
        mapa = {parte: dois_maiores(acc) for parte, acc in votos.items()}
        v, pesos = [], []
        for (p, uv), pesos_poe, viz in zip(pontos, origem, perto):
            final = {}
            for parte, w in pesos_poe.items():
                for osso, w2 in mapa.get(parte, viz).items():
                    final[osso] = final.get(osso, 0) + w * w2
            pesos.append(dois_maiores(final if sum(final.values()) > 0 else viz))
            v.append((p[0], p[1], p[2], 0, 0, 0, 0, 0, 0, uv[0], uv[1]))
        return v, pesos, faces
    return encaixar


def malhas_do_modelo(b, nome=NOME_MODELO):
    """[(vértices [(pos, uv)], textura)] de cada malha do modelo."""
    u = lambda o: struct.unpack_from("<I", b, o)[0]
    k = b.find(nome + b"\0")
    exigir(k >= 0, "Modelo %s não encontrado no PoE" % nome.decode())
    registros, n = u(k + 0x10), u(k + 0x30)
    exigir(0 < n < 64, "Modelo com número de malhas inesperado")
    saida = []
    PESOS_POE.clear()
    for j in range(n):
        r = registros + j * 0x34
        material, malha, vt = u(r), u(r + 0x20), u(r + 0x30)
        exigir(u(malha) == malha + 0x40 and vt in (0x1C5A2, 0x1A2), "Malha %d em formato inesperado" % j)
        nv = u(malha + 4)
        tam, (ow, ot, _, on, op), tc, wt, nw = cd_chama.formato(vt)
        exigir(tc == 2, "UV em formato inesperado")
        paleta, osso_fixo = u(r + 0x2C), (u(r + 8) >> 16) & 0xFF
        vs = []
        for q in range(nv):
            o = malha + 0x40 + q * tam
            pos = struct.unpack_from("<3f", b, o + op)
            uv = tuple(x / 32768 * ESCALA_UV for x in struct.unpack_from("<2H", b, o + ot))
            # "parte" do PoE que move este vértice: (paleta, posição na paleta) ou o osso da peça rígida
            if wt:
                pesos = {(paleta, k): w / 128 for k, w in enumerate(b[o + ow:o + ow + nw]) if w}
            else:
                pesos = {("rigida", osso_fixo): 1.0}
            PESOS_POE.setdefault(chave(pos), pesos or {("rigida", osso_fixo): 1.0})
            vs.append((pos, uv, {}))
        tris = list(cd_chama.triangulos({"prim": 4, "n": nv}, vs))
        saida.append(([[(p, uv) for p, uv, _ in t] for t in tris], textura(b, material)))
    return saida


def textura(b, material):
    """(largura, altura, pixels RGBA) da textura de um material."""
    u = lambda o: struct.unpack_from("<I", b, o)[0]
    t = u(material + 8)
    exigir(u(t) == TIPO_TEXTURA and u(t + 0x18) == 5, "Textura em formato inesperado")
    w, h, paleta, pixels = u(t + 4), u(t + 8), u(t + 0x14), u(t + 0x20)
    tamanho = int(math.log2(w)) | int(math.log2(h)) << 8
    im = cd_chama.textura(b, (pixels + 16 + 0x08000000, w, tamanho, 5, 1, paleta + 0x08000000, 3))
    exigir(im, "Textura não lida")
    return (material,) + im


def atlas(malhas, larg=64, alt=128):
    """Junta as texturas numa só de 64x128 (a maior em cima), recortando só a parte usada."""
    texs = {}
    for _, t in malhas:
        texs.setdefault(t[0], t[1:])
    ordem = sorted(texs, key=lambda m: -texs[m][0] * texs[m][1])
    exigir(len(ordem) <= 2, "Mais de duas texturas no modelo")
    celulas = {ordem[0]: (0, 0, 64, 88 if len(ordem) > 1 else 128)}
    if len(ordem) > 1:
        celulas[ordem[1]] = (0, 88, 64, 40)

    def dentro(vs):
        desloca = [math.floor(sum(uv[i] for _, uv in vs) / 3) for i in range(2)]
        return [(p, tuple(min(1.0, max(0.0, uv[i] - desloca[i])) for i in range(2))) for p, uv in vs]
    caixas = {}
    for tris, t in malhas:
        for vs in tris:
            for _, (x, y) in dentro(vs):
                c = caixas.setdefault(t[0], [x, y, x, y])
                c[0], c[1], c[2], c[3] = min(c[0], x), min(c[1], y), max(c[2], x), max(c[3], y)
    pixels = bytearray(larg * alt * 4)
    for m, (x0, y0, cw, ch) in celulas.items():
        w, h, px = texs[m]
        u0, v0, u1, v1 = caixas[m]
        for y in range(ch):
            for x in range(cw):
                uu = u0 + (x + 0.5) / cw * (u1 - u0)
                vv = v0 + (y + 0.5) / ch * (v1 - v0)
                cor = px[min(h - 1, int(vv * h)) * w + min(w - 1, int(uu * w))][:3]
                o = 4 * ((y0 + y) * larg + x0 + x)
                pixels[o:o + 4] = bytes(cor) + b"\xff"
    saida = []
    for tris, t in malhas:
        x0, y0, cw, ch = celulas[t[0]]
        u0, v0, u1, v1 = caixas[t[0]]
        for vs in tris:
            novos = []
            for p, (x, y) in dentro(vs):
                x = (x - u0) / max(1e-6, u1 - u0)
                y = (y - v0) / max(1e-6, v1 - v0)
                novos.append((p, ((x0 + 0.5 + x * (cw - 1)) / larg, (y0 + 0.5 + y * (ch - 1)) / alt)))
            saida.append(novos)
    return saida, bytes(pixels)


def modelo_cipo(poe_iso):
    return atlas(malhas_do_modelo(cd_poe.bloco_herois(poe_iso)))


def previa(tris, alvo, caminho, alinhar=True):
    """Desenho de frente e de lado: o personagem ajustado (verde) sobre o corpo do alien-base (cinza)."""
    postos = cd_chama.alinhar(tris, alvo) if alinhar else tris
    L, A = 360, 400
    img = bytearray(b"\xff" * (L * 2 * A * 4))

    def ponto(x, y, cor):
        x, y = int(x), int(y)
        if 0 <= x < L * 2 and 0 <= y < A:
            o = (y * L * 2 + x) * 4
            img[o:o + 4] = bytes(cor)
    for pontos, cor in (([p for p, _ in alvo], (170, 170, 170, 255)), ([p for vs in postos for p, _ in vs], (0, 120, 0, 255))):
        for p in pontos:
            ponto(L / 2 + p[0] * 150, A - 20 - p[1] * 190, cor)
            ponto(L + L / 2 + p[2] * 150, A - 20 - p[1] * 190, cor)
    cd_texturas.png_salvar(str(caminho), L * 2, A, bytes(img))
    print("Prévia:", caminho)


def gerar(poe, entrada, destino, previa_png=None):
    tris, pixels = modelo_cipo(poe)
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        copias = [n for n in indice if n.endswith("/g_wh.psp")]
        exigir(copias, "Pacote do Ameaça Aquática (g_wh.psp) não encontrado")

        def ler(n):
            f.seek(indice[n][1] * 2048)
            return f.read(indice[n][2])
        base = ler(copias[0])
        for n in copias:
            exigir(ler(n) == base, "Cópias do g_wh diferentes: " + n)
        # a textura do Ameaça é 64x64: usa o cabeçalho 64x128 do Fogo Fátuo (como o XLR8)
        sf_nome = next(n for n in indice if n.endswith("/g_sf.psp"))
        sf = cd_chama.pacote.ler(ler(sf_nome))
        tex_sf, = struct.unpack_from("<I", dict(sf[4])[sf[22][0][0]], 176)
        cabecalho = dict(sf[0])[tex_sf]
        if previa_png:
            previa(alinhar_virado(tris, cd_chama.corpo_psp(cd_chama.pacote.ler(base))),
                   cd_chama.corpo_psp(cd_chama.pacote.ler(base)), previa_png, alinhar=False)
        alvo = cd_chama.corpo_psp(cd_chama.pacote.ler(base))
        novo = cd_chama.montar(base, tris, pixels, nome="cipo", cabecalho=cabecalho,
                               encaixe=encaixe_por_partes(alvo, alinhar=alinhar_virado))
    ra.gravar(entrada, destino, indice, {n: novo for n in copias}, ())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("poe", "entrada", "destino"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--previa", dest="previa_png", type=Path)
    gerar(**vars(parser.parse_args()))
