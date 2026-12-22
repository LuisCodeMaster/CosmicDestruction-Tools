"""Reduz os triângulos de uma malha juntando vértices vizinhos (métrica de erro quádrico).

Cada passo leva um vértice até um vizinho que já existe, então posição, textura e pesos dos
ossos que sobram são os originais. Emendas de textura e bordas são preservadas.
"""
import heapq


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _ponto(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _plano(q, n, p, peso):
    tam = _ponto(n, n) ** 0.5
    if not tam:
        return
    v = (n[0] / tam, n[1] / tam, n[2] / tam)
    v += (-_ponto(v, p),)
    k = 0
    for i in range(4):
        for j in range(i, 4):
            q[k] += peso * v[i] * v[j]
            k += 1


def _erro(q, p):
    v = (p[0], p[1], p[2], 1.0)
    k = total = 0
    for i in range(4):
        for j in range(i, 4):
            total += q[k] * v[i] * v[j] * (1 if i == j else 2)
            k += 1
    return total


def reduzir(posicoes, triangulos, alvo):
    """posicoes por vértice, triângulos (a, b, c) -> nova lista de triângulos com os mesmos índices."""
    ids, pos, de = {}, [], []
    for p in posicoes:
        chave = tuple(round(x, 5) for x in p)
        if chave not in ids:
            ids[chave] = len(pos)
            pos.append(p)
        de.append(ids[chave])
    faces = {i: list(t) for i, t in enumerate(triangulos) if len({de[v] for v in t}) == 3}
    em = [set() for _ in pos]
    for i, t in faces.items():
        for v in t:
            em[de[v]].add(i)

    def normal(t, troca=None):
        p = [pos[troca[1] if troca and de[v] == troca[0] else de[v]] for v in t]
        return _cruz(_sub(p[1], p[0]), _sub(p[2], p[0]))

    quad = [[0.0] * 10 for _ in pos]
    arestas = {}
    for i, t in faces.items():
        n = normal(t)
        area = _ponto(n, n) ** 0.5
        for v in t:
            _plano(quad[de[v]], n, pos[de[v]], area)
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            arestas.setdefault(tuple(sorted((de[a], de[b]))), []).append((tuple(sorted((a, b))), n))
    # bordas abertas e emendas de textura ganham um plano perpendicular, para não saírem do lugar
    for (a, b), lados in arestas.items():
        if len(lados) == 1 or len({k for k, _ in lados}) > 1:
            direcao = _sub(pos[b], pos[a])
            for _, n in lados:
                perp = _cruz(direcao, n)
                for p in (a, b):
                    _plano(quad[p], perp, pos[a], 10 * _ponto(direcao, direcao))

    def vizinhos(p):
        return {de[v] for i in em[p] for v in faces[i]} - {p}

    versao = [0] * len(pos)
    fila = []

    def propor(a, b):
        custo = _erro([x + y for x, y in zip(quad[a], quad[b])], pos[b])
        heapq.heappush(fila, (custo, a, b, versao[a], versao[b]))

    for a, b in arestas:
        propor(a, b)
        propor(b, a)

    while len(faces) > alvo and fila:
        _, a, b, va, vb = heapq.heappop(fila)
        if va != versao[a] or vb != versao[b] or not em[a] or not em[b]:
            continue
        comuns = em[a] & em[b]
        terceiros = {de[v] for i in comuns for v in faces[i]} - {a, b}
        if not comuns or vizinhos(a) & vizinhos(b) != terceiros:
            continue
        mapa = {}
        for i in comuns:
            va_ = next(v for v in faces[i] if de[v] == a)
            mapa[va_] = next(v for v in faces[i] if de[v] == b)
        resto = em[a] - comuns
        if any(v not in mapa for i in resto for v in faces[i] if de[v] == a):
            continue          # atravessaria uma emenda de textura
        viradas = False
        for i in resto:
            antes, depois = normal(faces[i]), normal(faces[i], (a, b))
            if _ponto(antes, depois) <= 0.2 * (_ponto(antes, antes) * _ponto(depois, depois)) ** 0.5:
                viradas = True
                break
        if viradas:
            continue
        for i in comuns:
            for v in faces[i]:
                em[de[v]].discard(i)
            del faces[i]
        for i in list(em[a]):
            faces[i] = [mapa.get(v, v) for v in faces[i]]
            em[b].add(i)
        em[a].clear()
        quad[b] = [x + y for x, y in zip(quad[a], quad[b])]
        versao[a] += 1
        versao[b] += 1
        for c in vizinhos(b):
            propor(b, c)
            propor(c, b)
    return [tuple(faces[i]) for i in sorted(faces)]
