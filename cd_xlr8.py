"""Encaixa o XLR8 (pose neutra do Protector of Earth) no esqueleto do Macaco-Aranha.

As duas poses são muito diferentes (braços abertos contra braços em A, tamanhos diferentes), e
a malha do PSP precisa estar na pose do esqueleto. Cada trecho do corpo (coxa, canela, braço...)
é girado, movido e esticado até o osso correspondente, e passa a segui-lo.
"""
import math

import cd_chama

GROSSURA = 0.62          # o Macaco-Aranha é bem mais miúdo que o XLR8
# trechos que ficariam finos demais no jogo
MAIS_GROSSOS = {"clavicula": 0.85, "braço": 1.2, "antebraço": 1.2, "mão": 0.8, "coxa": 0.75,
                "canela": 0.8, "metatarso": 0.8}

# (nome, osso, início e fim no XLR8, início e fim no Macaco-Aranha, raio no XLR8)
# coordenadas: x para o lado, y para cima, z para a frente
CENTRO = (
    ("quadril", 1, (0, 1.02, -0.02), (0, 1.14, 0.06), (0, 0.52, -0.04), (0, 0.61, -0.02), 0.20),
    ("barriga", 15, (0, 1.14, 0.06), (0, 1.27, 0.17), (0, 0.61, -0.02), (0, 0.70, 0.0), 0.19),
    ("torso", 16, (0, 1.27, 0.17), (0, 1.39, 0.28), (0, 0.70, 0.0), (0, 0.80, 0.02), 0.21),
    ("peito", 17, (0, 1.39, 0.28), (0, 1.54, 0.40), (0, 0.80, 0.02), (0, 0.96, 0.03), 0.22),
    ("pescoço", 18, (0, 1.54, 0.40), (0, 1.66, 0.48), (0, 0.96, 0.03), (0, 1.06, 0.07), 0.13),
    ("cabeça", 19, (0, 1.66, 0.48), (0, 1.95, 0.55), (0, 1.06, 0.07), (0, 1.25, 0.11), 0.22),
    ("cauda1", 12, (0, 1.10, -0.08), (0, 1.07, -0.45), (0, 0.55, -0.10), (0, 0.60, -0.38), 0.12),
    ("cauda2", 13, (0, 1.07, -0.45), (0, 1.08, -0.95), (0, 0.60, -0.38), (0, 0.65, -0.68), 0.11),
    ("cauda3", 14, (0, 1.08, -0.95), (0, 1.12, -1.62), (0, 0.65, -0.68), (0, 0.69, -0.95), 0.09),
)
# lado +x; o lado -x é o espelho (os ossos do outro lado)
LADOS = (
    ("clavicula", (21, 31), (0.05, 1.43, 0), (0.23, 1.45, 0), (0.04, 0.87, 0.02), (0.15, 0.87, 0.01), 0.12),
    ("braço", (22, 32), (0.23, 1.45, 0), (0.56, 1.45, 0), (0.15, 0.87, 0.01), (0.36, 0.76, 0.0), 0.09),
    ("antebraço", (23, 33), (0.56, 1.45, 0), (0.90, 1.45, 0), (0.36, 0.76, 0.0), (0.57, 0.60, 0.02), 0.08),
    ("mão", (24, 34), (0.90, 1.45, 0), (1.10, 1.45, 0), (0.57, 0.60, 0.02), (0.69, 0.50, 0.04), 0.13),
    ("coxa", (2, 7), (0.14, 1.07, 0.0), (0.29, 0.66, 0.26), (0.06, 0.52, -0.02), (0.09, 0.30, 0.03), 0.14),
    ("canela", (3, 8), (0.29, 0.66, 0.26), (0.31, 0.49, -0.18), (0.09, 0.30, 0.03), (0.11, 0.17, -0.10), 0.09),
    ("metatarso", (4, 9), (0.31, 0.49, -0.18), (0.43, 0.17, 0.0), (0.11, 0.17, -0.10), (0.11, 0.06, -0.02), 0.07),
    ("pé", (5, 10), (0.43, 0.17, 0.0), (0.44, 0.04, 0.10), (0.11, 0.06, -0.02), (0.11, 0.03, 0.09), 0.13),
)
BRACOS = {"clavicula", "braço", "antebraço", "mão"}
VIZINHOS = {frozenset(p) for p in (
    ("quadril", "barriga"), ("barriga", "torso"), ("torso", "peito"), ("peito", "pescoço"),
    ("pescoço", "cabeça"), ("quadril", "cauda1"), ("cauda1", "cauda2"), ("cauda2", "cauda3"),
    ("peito", "clavicula"), ("clavicula", "braço"), ("braço", "antebraço"), ("antebraço", "mão"),
    ("quadril", "coxa"), ("coxa", "canela"), ("canela", "metatarso"), ("metatarso", "pé"))}


def menos(a, b):
    return tuple(x - y for x, y in zip(a, b))


def escalar(a, b):
    return sum(x * y for x, y in zip(a, b))


def vetorial(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def unitario(a):
    n = math.sqrt(escalar(a, a))
    return tuple(x / n for x in a)


def girar(p, de, para):
    """A menor rotação que leva a direção `de` até a direção `para`, aplicada a p."""
    eixo, c = vetorial(de, para), escalar(de, para)
    a, b = vetorial(eixo, p), escalar(eixo, p) / (1 + c)
    return tuple(c*p[i] + a[i] + b*eixo[i] for i in range(3))


def mover(p, seg):
    nome, _, a, b, c, d, _ = seg
    grossura = MAIS_GROSSOS.get(nome, GROSSURA)
    de, para = unitario(menos(b, a)), unitario(menos(d, c))
    estica = math.dist(c, d) / math.dist(a, b)
    rel = menos(p, a)
    ao_longo = escalar(rel, de)
    # ao longo do osso estica até o comprimento novo; para os lados, afina
    base = min(max(ao_longo, 0), math.dist(a, b))
    fora = ao_longo - base
    lado = tuple(rel[i] - ao_longo * de[i] for i in range(3))
    novo = tuple(grossura * lado[i] + (base * estica + fora * grossura) * de[i] for i in range(3))
    return tuple(c[i] + x for i, x in enumerate(girar(novo, de, para)))


def segmentos(x, z_braco):
    """Os trechos que podem puxar um vértice do lado de x."""
    lado = 0 if x >= 0 else 1
    s = 1 if x >= 0 else -1
    saida = list(CENTRO)
    for nome, ossos, a, b, c, d, raio in LADOS:
        if nome in BRACOS:
            a, b = (a[0], a[1], z_braco), (b[0], b[1], z_braco)
        a, b, c, d = ((s * q[0], q[1], q[2]) for q in (a, b, c, d))
        saida.append((nome, ossos[lado], a, b, c, d, raio))
    return saida


def pode(nome, p):
    x, y, z = abs(p[0]), p[1], p[2]
    if nome in BRACOS:
        return y > 1.2 and x > (0.05 if nome == "clavicula" else 0.2)
    if nome in ("coxa", "canela", "metatarso", "pé"):
        return y < 1.17 and x > 0.03 and (nome != "coxa" or z > -0.2)
    if nome.startswith("cauda"):
        return z < -0.1 and 0.8 < y < 1.4 and x < 0.2
    if nome == "cabeça":
        return y > 1.5
    return x < 0.4


def distancia(p, a, b):
    ab, ap = menos(b, a), menos(p, a)
    t = min(1, max(0, escalar(ap, ab) / escalar(ab, ab)))
    return math.dist(p, tuple(a[i] + t * ab[i] for i in range(3)))


def encaixar(p, z_braco):
    """(posição nova, {osso: peso}) de um ponto do XLR8."""
    notas = sorted((distancia(p, s[2], s[3]) / s[6], k, s)
                   for k, s in enumerate(segmentos(p[0], z_braco)) if pode(s[0], p))
    melhor = notas[0]
    usados = [melhor]
    for outro in notas[1:]:                      # nas juntas, divide com o trecho vizinho
        if frozenset((melhor[2][0], outro[2][0])) in VIZINHOS:
            usados.append(outro)
            break
    forca = [(max(n, 1e-3)) ** -6 for n, _, _ in usados]
    total = sum(forca)
    pos = [0.0, 0.0, 0.0]
    pesos = {}
    for f, (_, _, seg) in zip(forca, usados):
        q = mover(p, seg)
        for i in range(3):
            pos[i] += f / total * q[i]
        if f / total > 0.02:
            pesos[seg[1]] = pesos.get(seg[1], 0) + f / total
    return tuple(pos), pesos


def vestir(tris):
    """Do mesmo jeito que cd_chama.vestir: vértices, pesos e faces prontos para empacotar."""
    pontos = [p for vs in tris for p, _ in vs]
    giro = cd_chama.frente(pontos)               # no save state ele olha para -z
    tris = [[((p[0]*giro, p[1], p[2]*giro), uv) for p, uv in vs] for vs in tris]
    pontos = [p for vs in tris for p, _ in vs]
    chao = min(p[1] for p in pontos)
    tris = [[((p[0], p[1] - chao, p[2]), uv) for p, uv in vs] for vs in tris]
    maos = sorted(p[2] for vs in tris for p, _ in vs if abs(p[0]) > 0.5 and p[1] > 1.2)
    z_braco = maos[len(maos) // 2]

    vid, feitos, v, pesos, faces = {}, {}, [], [], []
    for vs in tris:
        face = []
        for p, uv in vs:
            onde = tuple(round(x, 4) for x in p)
            chave = onde + tuple(round(x, 4) for x in uv)
            if chave not in vid:
                if onde not in feitos:
                    feitos[onde] = encaixar(p, z_braco)
                q, w = feitos[onde]
                vid[chave] = len(v)
                v.append((*q, 0, 0, 0, 0, 0, 0, uv[0], uv[1]))
                pesos.append(w)
            face.append(vid[chave])
        faces.append((face[0], face[2], face[1]))
    return v, pesos, faces
