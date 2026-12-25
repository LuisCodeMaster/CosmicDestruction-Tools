"""Troca a fonte do jogo (global/ben10.ttf, "Ellipsoideogram") por uma fonte legível, enxuta.

Uso:
  python cd_fonte.py entrada.iso saida.iso [fonte.ttf]
  python cd_fonte.py amostra entrada.iso imagem.png [fonte.ttf]     (desenha um texto com a fonte velha e a nova)

Padrão: Roboto Condensed Bold (licença SIL Open Font License 1.1; os nomes com os direitos e a licença vão
junto na tabela name) da pasta assets do PPSSPP. A fonte de referência tem que ser a ORIGINAL do jogo
(Ellipsoideogram), lida da ISO base. O jogo desenha o texto com a
FreeType a partir desse arquivo (tamanhos em pixels no psp.ddf, ver cd_legendas.py), num espaço de memória
pequeno: a fonte nova leva só os caracteres que a original tem (213, com todos os acentos), sem as instruções
de hinting nem as tabelas de kerning/ligaduras (de 146 KB para algumas dezenas).
IMPORTANTE: a FreeType do jogo não carrega glifos COMPOSTOS (o "Á" montado com "A" + acento): o ponteiro da
função de compostos é zero e o jogo trava no primeiro acento (teste 24). A fonte original não tem nenhum; aqui
os compostos da fonte nova viram glifos simples (contornos copiados e deslocados) e maxp é recalculado. Os códigos que a fonte nova
não tem (0x19-0x1f, 0x7f, 0x201f, 0x2219) recebem o desenho da fonte original (escalado) e o 0x99, que o jogo
usa como ™ ("UMD™"), recebe o ™ da fonte nova. Ascendente e descendente (altura da linha) ficam na mesma
proporção da original, para as legendas e os menus ocuparem o mesmo espaço.
"""
import struct
import sys
from pathlib import Path

import cd_rath as ra

exigir = ra.exigir
FONTE_PADRAO = str(ra.PPSSPP / "assets" / "Roboto_Condensed-Bold.ttf")
ARQUIVO = "ben10.ttf"
TABELAS = ("OS/2", "cmap", "gasp", "glyf", "head", "hhea", "hmtx", "loca", "maxp", "name", "post")
EXTRAS = {0x99: 0x2122}           # código usado pelo jogo -> caractere da fonte nova


# ---------- leitura ----------

class Fonte:
    def __init__(self, d):
        self.d = d
        n = struct.unpack_from(">H", d, 4)[0]
        self.t = {}
        for k in range(n):
            tag, _, off, ln = struct.unpack_from(">4sIII", d, 12 + 16 * k)
            self.t[tag.decode("latin-1")] = d[off:off + ln]
        self.upem = struct.unpack_from(">H", self.t["head"], 18)[0]
        self.nglifos = struct.unpack_from(">H", self.t["maxp"], 4)[0]
        longo = struct.unpack_from(">h", self.t["head"], 50)[0]
        loca = self.t["loca"]
        if longo:
            self.loca = struct.unpack_from(">%dI" % (self.nglifos + 1), loca)
        else:
            self.loca = [2 * x for x in struct.unpack_from(">%dH" % (self.nglifos + 1), loca)]
        nm = struct.unpack_from(">H", self.t["hhea"], 34)[0]
        h = self.t["hmtx"]
        self.metricas = [struct.unpack_from(">Hh", h, 4 * min(g, nm - 1)) for g in range(self.nglifos)]
        for g in range(nm, self.nglifos):       # (depois de numberOfHMetrics só vem o lsb)
            self.metricas[g] = (self.metricas[nm - 1][0], struct.unpack_from(">h", h, 4 * nm + 2 * (g - nm))[0])
        self.cmap = self._cmap()

    def glifo(self, g):
        return self.t["glyf"][self.loca[g]:self.loca[g + 1]]

    def _cmap(self):
        c = self.t["cmap"]
        m = {}
        for k in range(struct.unpack_from(">H", c, 2)[0]):
            pid, eid, so = struct.unpack_from(">HHI", c, 4 + 8 * k)
            if pid != 3 or eid not in (1, 10) or struct.unpack_from(">H", c, so)[0] != 4:
                continue
            seg = struct.unpack_from(">H", c, so + 6)[0] // 2
            fins = struct.unpack_from(">%dH" % seg, c, so + 14)
            inis = struct.unpack_from(">%dH" % seg, c, so + 16 + 2 * seg)
            deltas = struct.unpack_from(">%dh" % seg, c, so + 16 + 4 * seg)
            r = so + 16 + 6 * seg
            offs = struct.unpack_from(">%dH" % seg, c, r)
            for j in range(seg):
                for ch in range(inis[j], fins[j] + 1):
                    if ch == 0xFFFF:
                        continue
                    if offs[j] == 0:
                        g = (ch + deltas[j]) & 0xFFFF
                    else:
                        g = struct.unpack_from(">H", c, r + 2 * j + offs[j] + 2 * (ch - inis[j]))[0]
                        g = (g + deltas[j]) & 0xFFFF if g else 0
                    m[ch] = g
        return m


# ---------- glifos ----------

def componentes(gl):
    """[(posição do índice no glifo, índice)] de um glifo composto; e onde terminam os componentes."""
    saida, p = [], 10
    while True:
        flags, g = struct.unpack_from(">HH", gl, p)
        saida.append((p + 2, g))
        p += 4 + (4 if flags & 1 else 2)
        p += 2 if flags & 8 else 4 if flags & 0x40 else 8 if flags & 0x80 else 0
        if not flags & 0x20:
            return saida, p, flags


def sem_instrucoes(gl, novo_indice=None):
    """Glifo sem as instruções de hinting (e com os componentes renumerados)."""
    if not gl:
        return b""
    n = struct.unpack_from(">h", gl, 0)[0]
    if n >= 0:
        p = 10 + 2 * n
        tam = struct.unpack_from(">H", gl, p)[0]
        return gl[:p] + b"\0\0" + gl[p + 2 + tam:]
    comps, fim, _ = componentes(gl)
    out = bytearray(gl[:fim])
    for pos, g in comps:
        struct.pack_into(">H", out, pos, novo_indice[g])
    # tira a marca WE_HAVE_INSTRUCTIONS (0x100) de todos os componentes
    p = 10
    while True:
        flags = struct.unpack_from(">H", out, p)[0]
        struct.pack_into(">H", out, p, flags & ~0x100)
        p += 4 + (4 if flags & 1 else 2)
        p += 2 if flags & 8 else 4 if flags & 0x40 else 8 if flags & 0x80 else 0
        if not flags & 0x20:
            break
    return bytes(out)


def pontos(gl):
    """(fins dos contornos, [(x, y, na curva)]) de um glifo simples."""
    n = struct.unpack_from(">h", gl, 0)[0]
    fins = struct.unpack_from(">%dH" % n, gl, 10)
    npts = fins[-1] + 1 if n else 0
    p = 10 + 2 * n
    p += 2 + struct.unpack_from(">H", gl, p)[0]
    flags = []
    while len(flags) < npts:
        f = gl[p]
        p += 1
        flags.append(f)
        if f & 8:
            flags += [f] * gl[p]
            p += 1
    coords = []
    for eixo, curto, mesmo in ((0, 2, 16), (1, 4, 32)):
        v, lista = 0, []
        for f in flags:
            if f & curto:
                dv = gl[p]
                p += 1
                v += dv if f & mesmo else -dv
            elif not f & mesmo:
                v += struct.unpack_from(">h", gl, p)[0]
                p += 2
            lista.append(v)
        coords.append(lista)
    return list(fins), [(x, y, f & 1) for x, y, f in zip(coords[0], coords[1], flags)]


def simples(fins, pts):
    """Glifo simples (sem instruções) com codificação compacta: delta de 1 byte quando cabe, nada quando é 0."""
    if not fins:
        return b""
    xs, ys = [x for x, _, _ in pts], [y for _, y, _ in pts]
    out = struct.pack(">hhhhh", len(fins), min(xs), min(ys), max(xs), max(ys))
    out += struct.pack(">%dH" % len(fins), *fins) + b"\0\0"
    flags, bx, by = [], b"", b""
    flags_rep = bytearray()
    ax = ay = 0
    for x, y, c in pts:
        f = 1 if c else 0
        for d, curto, mesmo, eixo in ((x - ax, 2, 16, "x"), (y - ay, 4, 32, "y")):
            if d == 0:
                f |= mesmo
            elif -255 <= d <= 255:
                f |= curto | (mesmo if d > 0 else 0)
                b = bytes((abs(d),))
                if eixo == "x":
                    bx += b
                else:
                    by += b
            elif eixo == "x":
                bx += struct.pack(">h", d)
            else:
                by += struct.pack(">h", d)
        flags.append(f)
        ax, ay = x, y
    # marcas iguais seguidas: marca com o bit 8 (repetir) + quantas vezes a mais
    k = 0
    while k < len(flags):
        j = k
        while j + 1 < len(flags) and flags[j + 1] == flags[k] and j - k < 255:
            j += 1
        if j - k >= 2:
            flags_rep += bytes((flags[k] | 8, j - k))
        else:
            flags_rep += bytes(flags[k:j + 1])
        k = j + 1
    return out + bytes(flags_rep) + bx + by


def contorno(fo, g):
    """(fins dos contornos, pontos) de um glifo, com os COMPOSTOS achatados num glifo simples (contornos dos
    componentes copiados e deslocados). A FreeType do jogo NÃO carrega glifos compostos: o ponteiro
    read_composite_glyph do TT_Face (+0x20c) é zero e o jogo trava no primeiro acento (teste 24: "Bad Execution
    Address", RA 08964cf0, logo depois de testar n_contours == -1)."""
    gl = fo.glifo(g)
    if not gl:
        return [], []
    if struct.unpack_from(">h", gl, 0)[0] >= 0:
        return pontos(gl)
    fins, pts = [], []
    p = 10
    while True:
        flags, cg = struct.unpack_from(">HH", gl, p)
        exigir(flags & 2, "Componente encaixado por ponto (não suportado)")
        exigir(not flags & (8 | 0x40 | 0x80), "Componente com escala (não suportado)")
        if flags & 1:
            dx, dy = struct.unpack_from(">hh", gl, p + 4)
            p += 8
        else:
            dx, dy = struct.unpack_from(">bb", gl, p + 4)
            p += 6
        f2, p2 = contorno(fo, cg)
        fins += [len(pts) + f for f in f2]
        pts += [(x + dx, y + dy, c) for x, y, c in p2]
        if not flags & 0x20:
            return fins, pts


def enxugar_pontos(fins, pts):
    """Tira pontos que não mudam o desenho: na curva exatamente no meio de dois pontos de controle (o TrueType
    já subentende esse ponto) e na curva sobre a reta exata entre dois vizinhos na curva."""
    nfins, npts, ini = [], [], 0
    for fim in fins:
        c = pts[ini:fim + 1]
        ini = fim + 1
        mudou = True
        while mudou and len(c) > 3:
            mudou = False
            for k in range(len(c)):
                a, p, b = c[k - 1], c[k], c[(k + 1) % len(c)]
                if not p[2]:
                    continue
                meio = not a[2] and not b[2] and 2 * p[0] == a[0] + b[0] and 2 * p[1] == a[1] + b[1]
                reta = (a[2] and b[2] and (b[0] - a[0]) * (p[1] - a[1]) == (b[1] - a[1]) * (p[0] - a[0]) and
                        min(a[0], b[0]) <= p[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))
                # (num contorno só com pontos de controle não sobra ponto na curva: deixa pelo menos um)
                if (meio or reta) and sum(1 for q in c if q[2]) > 1:
                    del c[k]
                    mudou = True
                    break
        npts += c
        nfins.append(len(npts) - 1)
    return nfins, npts


def tabela_nome(name, ids=(0, 1, 2, 4, 5, 6, 13, 14)):
    """Só os nomes essenciais (direitos, família, estilo, nome completo, versão, licença) da plataforma 3."""
    cnt, ini = struct.unpack_from(">HH", name, 2)
    regs = []
    for k in range(cnt):
        pid, eid, lid, nid, ln, off = struct.unpack_from(">6H", name, 6 + 12 * k)
        if pid == 3 and lid == 0x409 and nid in ids:
            regs.append((pid, eid, lid, nid, name[ini + off:ini + off + ln]))
    cab = struct.pack(">HHH", 0, len(regs), 6 + 12 * len(regs))
    dados, tab = b"", b""
    for pid, eid, lid, nid, s in regs:
        tab += struct.pack(">6H", pid, eid, lid, nid, len(s), len(dados))
        dados += s
    return cab + tab + dados


# ---------- escrita ----------

def cmap4(mapa):
    """Tabela cmap com um subconjunto formato 4 (plataforma 3, Unicode BMP)."""
    cods = sorted(mapa)
    segs = []
    for c in cods:
        if segs and c == segs[-1][1] + 1:
            segs[-1][1] = c
        else:
            segs.append([c, c])
    segs.append([0xFFFF, 0xFFFF])
    n = len(segs)
    inis, fins, deltas, offs, arr = [], [], [], [], []
    for k, (a, b) in enumerate(segs):
        inis.append(a)
        fins.append(b)
        if a == 0xFFFF:
            deltas.append(1)
            offs.append(0)
            continue
        deltas.append(0)
        offs.append(2 * (n - k) + 2 * len(arr))
        arr += [mapa[c] for c in range(a, b + 1)]
    busca = 2 * 2 ** (n.bit_length() - 1)
    corpo = struct.pack(">HHHH", 2 * n, busca, busca.bit_length() - 2, 2 * n - busca)
    corpo += struct.pack(">%dH" % n, *fins) + b"\0\0" + struct.pack(">%dH" % n, *inis)
    corpo += struct.pack(">%dh" % n, *deltas) + struct.pack(">%dH" % n, *offs) + struct.pack(">%dH" % len(arr), *arr)
    sub = struct.pack(">HHH", 4, 6 + len(corpo), 0) + corpo
    return struct.pack(">HHHHI", 0, 1, 3, 1, 12) + sub


def soma(dados):
    dados += bytes(-len(dados) % 4)
    return sum(struct.unpack(">%dI" % (len(dados) // 4), dados)) & 0xFFFFFFFF


def juntar(tabelas):
    tags = sorted(tabelas)
    n = len(tags)
    busca = 16 * 2 ** (n.bit_length() - 1)
    cab = struct.pack(">IHHHH", 0x10000, n, busca, (busca // 16).bit_length() - 1, 16 * n - busca)
    pos = 12 + 16 * n
    dirs, corpo = b"", b""
    for t in tags:
        dados = tabelas[t]
        dirs += struct.pack(">4sIII", t.encode("latin-1"), soma(dados), pos + len(corpo), len(dados))
        corpo += dados + bytes(-len(dados) % 4)
    fonte = bytearray(cab + dirs + corpo)
    # checkSumAdjustment do head
    p = struct.unpack_from(">I", fonte, 12 + 16 * tags.index("head") + 8)[0]
    struct.pack_into(">I", fonte, p + 8, (0xB1B0AFBA - soma(bytes(fonte))) & 0xFFFFFFFF)
    return bytes(fonte)


def usados_nos_textos(f, indice, novos=None):
    """Caracteres que aparecem em algum texto do jogo (todos os idiomas) + ASCII (nomes digitados)."""
    import re
    import cd_textos_aliens as T
    novos = novos or {}
    usados = set(range(0x20, 0x7F))
    for n in indice:
        if re.search(r"global/scripts/(psp|xbx)_\w\w\.txt$", n):
            for _, s in T.registros(novos.get(n) or ra.ler_arquivo(f, indice, n)):
                usados |= {ord(c) for c in s}
    return usados


def montar(original, nova, usados=None):
    """Fonte com os caracteres da `original` desenhados com a `nova`. Códigos fora de `usados` (nenhum texto
    do jogo usa) continuam na tabela, mas apontam para o glifo 0 (arquivo menor)."""
    o, s = Fonte(original), Fonte(nova)
    exigir("Ellipsoideogram".encode("utf-16-be") in o.t["name"] or b"Ellipsoideogram" in o.t["name"],
           "A fonte de referência tem que ser a ORIGINAL do jogo (Ellipsoideogram): use a ISO base")
    # glifos: .notdef + os de cada código + componentes (recursivo)
    origem = {}                                    # código -> ("s", glifo) ou ("o", glifo)
    for c, g in sorted(o.cmap.items()):
        if usados is not None and c not in usados:
            origem[c] = ("s", 0)
        elif c in s.cmap:
            origem[c] = ("s", s.cmap[c])
        elif EXTRAS.get(c) in s.cmap:
            origem[c] = ("s", s.cmap[EXTRAS[c]])
        else:
            origem[c] = ("o", g)
    lista = [("s", 0)]
    for c in sorted(origem):
        if origem[c] not in lista:
            lista.append(origem[c])
    # tudo na grade da original (1000 unidades): coordenadas menores cabem em 1 byte (arquivo menor)
    U = o.upem
    q = U / s.upem
    glifos, metricas = [], []
    for f, g in lista:
        fo, k = (s, q) if f == "s" else (o, 1.0)
        fins, pts = contorno(fo, g)
        fins, pts = enxugar_pontos(fins, [(round(x * k), round(y * k), c) for x, y, c in pts])
        gl = simples(fins, pts)
        glifos.append(gl + bytes(len(gl) % 2))       # (loca curta: tamanhos pares)
        aw, lsb = fo.metricas[g]
        metricas.append((round(aw * k), round(lsb * k)))
    glyf, loca = b"", []
    for gl in glifos:
        loca.append(len(glyf) // 2)
        glyf += gl
    loca.append(len(glyf) // 2)
    exigir(len(glyf) < 0x20000, "glyf grande demais para loca curta")
    mapa = {c: lista.index(origem[c]) for c in origem}
    t = {}
    t["glyf"] = glyf
    t["loca"] = struct.pack(">%dH" % len(loca), *loca)
    t["hmtx"] = b"".join(struct.pack(">Hh", aw, lsb) for aw, lsb in metricas)
    head = bytearray(s.t["head"])
    struct.pack_into(">I", head, 8, 0)
    struct.pack_into(">H", head, 18, U)
    struct.pack_into(">4h", head, 36, *(round(v * q) for v in struct.unpack_from(">4h", head, 36)))
    struct.pack_into(">h", head, 50, 0)            # loca curta (como a original)
    t["head"] = bytes(head)
    # altura da linha igual à da original
    asc, desc, gap = struct.unpack_from(">hhh", o.t["hhea"], 4)
    hhea = bytearray(s.t["hhea"])
    struct.pack_into(">hhh", hhea, 4, asc, desc, gap)
    struct.pack_into(">Hhhh", hhea, 10, *(round(v * q) for v in struct.unpack_from(">Hhhh", hhea, 10)))
    struct.pack_into(">H", hhea, 34, len(lista))
    t["hhea"] = bytes(hhea)
    maxp = bytearray(s.t["maxp"])
    struct.pack_into(">H", maxp, 4, len(lista))
    if len(maxp) >= 32:
        # maxPoints/maxContours de verdade (os compostos achatados têm mais pontos) e nada de compostos
        npts = [struct.unpack_from(">H", gl, 10 + 2 * (struct.unpack_from(">h", gl, 0)[0] - 1))[0] + 1
                for gl in glifos if gl]
        ncont = [struct.unpack_from(">h", gl, 0)[0] for gl in glifos if gl]
        struct.pack_into(">HHHH", maxp, 6, max(npts), max(ncont), 0, 0)
        struct.pack_into(">H", maxp, 26, 0)        # maxSizeOfInstructions
        struct.pack_into(">HH", maxp, 28, 0, 0)    # maxComponentElements, maxComponentDepth
    t["maxp"] = bytes(maxp)
    os2 = bytearray(s.t["OS/2"])
    struct.pack_into(">h", os2, 2, round(struct.unpack_from(">h", os2, 2)[0] * q))
    struct.pack_into(">10h", os2, 10, *(round(v * q) for v in struct.unpack_from(">10h", os2, 10)))
    struct.pack_into(">HH", os2, 74, *(round(v * q) for v in struct.unpack_from(">HH", os2, 74)))
    if len(os2) >= 90:
        struct.pack_into(">hh", os2, 86, *(round(v * q) for v in struct.unpack_from(">hh", os2, 86)))
    struct.pack_into(">HH", os2, 64, min(mapa), min(max(mapa), 0xFFFF))
    struct.pack_into(">hhh", os2, 68, asc, desc, gap)
    t["OS/2"] = bytes(os2)
    t["cmap"] = cmap4(mapa)
    t["post"] = struct.pack(">I", 0x30000) + s.t["post"][4:16] + bytes(16)
    t["name"] = tabela_nome(s.t["name"])           # (direitos e licença da fonte nova)
    t["gasp"] = s.t.get("gasp", o.t["gasp"])
    fonte = juntar(t)
    # confere: relê e compara os códigos
    r = Fonte(fonte)
    exigir(set(r.cmap) == set(o.cmap) and r.nglifos == len(lista) and r.upem == U, "Fonte nova inválida")
    exigir(all(not r.glifo(g) or struct.unpack_from(">h", r.glifo(g), 0)[0] >= 0 for g in range(r.nglifos)),
           "Fonte nova com glifo composto (o jogo trava)")
    for g in range(r.nglifos):                     # cada glifo simples relê sem erro e no mesmo número de pontos
        if r.glifo(g):
            pontos(r.glifo(g))
    return fonte


def saidas(f, indice, caminho=FONTE_PADRAO, novos=None):
    nome = ra.caminho(ARQUIVO)
    if not Path(caminho).exists():
        return {}, "sem %s (fonte não trocada)" % caminho
    original = ra.ler_arquivo(f, indice, nome)
    nova = montar(original, Path(caminho).read_bytes(), usados_nos_textos(f, indice, novos))
    exigir(len(nova) <= len(original) + 512, "Fonte nova maior que a original (%d > %d)" % (len(nova), len(original)))
    return {nome: nova}, "fonte %s (%d -> %d bytes)" % (Path(caminho).stem, len(original), len(nova))


# ---------- amostra (para conferir sem o jogo) ----------

def contornos(fo, g, dx=0, dy=0):
    gl = fo.glifo(g)
    if not gl:
        return []
    if struct.unpack_from(">h", gl, 0)[0] >= 0:
        fins, pts = pontos(gl)
        saida, ini = [], 0
        for fim in fins:
            saida.append([(x + dx, y + dy, c) for x, y, c in pts[ini:fim + 1]])
            ini = fim + 1
        return saida
    saida, p = [], 10
    while True:
        flags, cg = struct.unpack_from(">HH", gl, p)
        if flags & 1:
            a, b = struct.unpack_from(">hh", gl, p + 4)
            p += 8
        else:
            a, b = struct.unpack_from(">bb", gl, p + 4)
            p += 6
        p += 2 if flags & 8 else 4 if flags & 0x40 else 8 if flags & 0x80 else 0
        saida += contornos(fo, cg, dx + a, dy + b)
        if not flags & 0x20:
            return saida


def _curvas(cont):
    """Contorno quadrático -> polilinha."""
    if not cont:
        return []
    # pontos na curva implícitos entre dois pontos fora da curva
    pts = []
    for k, p in enumerate(cont):
        q = cont[k - 1]
        if not p[2] and not q[2]:
            pts.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 1))
        pts.append(p)
    ini = next(k for k, p in enumerate(pts) if p[2])
    pts = pts[ini:] + pts[:ini] + [pts[ini]]
    saida, k = [pts[0][:2]], 1
    while k < len(pts):
        if pts[k][2]:
            saida.append(pts[k][:2])
            k += 1
            continue
        a, c, b = pts[k - 1], pts[k], pts[k + 1]
        for s in range(1, 5):
            t = s / 4
            saida.append(((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * c[0] + t * t * b[0],
                          (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * c[1] + t * t * b[1]))
        k += 2
    return saida


def desenhar(fonte, texto, px, larg, alt, img, ox, oy):
    """Desenha `texto` (branco, 4x4 amostras por pixel) em img RGBA (larg x alt), linha de base em oy."""
    fo = Fonte(fonte)
    esc = px / fo.upem
    x = ox
    for ch in texto:
        g = fo.cmap.get(ord(ch), 0)
        linhas = []
        for cont in contornos(fo, g):
            pl = _curvas(cont)
            linhas += [((a[0] * esc + x, oy - a[1] * esc), (b[0] * esc + x, oy - b[1] * esc)) for a, b in zip(pl, pl[1:])]
        if linhas:
            y0 = int(min(min(a[1], b[1]) for a, b in linhas))
            y1 = int(max(max(a[1], b[1]) for a, b in linhas)) + 1
            x0 = int(min(min(a[0], b[0]) for a, b in linhas))
            x1 = int(max(max(a[0], b[0]) for a, b in linhas)) + 1
            for py in range(max(0, y0), min(alt, y1)):
                for pxx in range(max(0, x0), min(larg, x1)):
                    cob = 0
                    for sy in range(4):
                        yy = py + (sy + 0.5) / 4
                        for sx in range(4):
                            xx = pxx + (sx + 0.5) / 4
                            w = 0
                            for (ax, ay), (bx, by) in linhas:
                                if (ay <= yy < by or by <= yy < ay) and xx < ax + (yy - ay) * (bx - ax) / (by - ay):
                                    w += 1 if by > ay else -1
                            cob += w != 0
                    if cob:
                        o = 4 * (py * larg + pxx)
                        v = min(255, img[o] + cob * 16)
                        img[o:o + 3] = bytes((v, v, v))
        x += fo.metricas[g][0] * esc


def main():
    import cd_iso
    a = sys.argv[1:]
    if len(a) in (3, 4) and a[0] == "amostra":
        import cd_texturas as tx
        with open(a[1], "rb") as f:
            indice = cd_iso.listar(f)
            original = ra.ler_arquivo(f, indice, ra.caminho(ARQUIVO))
            usados = usados_nos_textos(f, indice)
        nova = montar(original, Path(a[3] if len(a) == 4 else FONTE_PADRAO).read_bytes(), usados)
        larg, alt = 480, 140
        img = bytearray(b"\x20\x30\x50\xff" * larg * alt)
        frase = "Feliz Natal, Ben Tennyson! Ação, ÉÇÃ"
        desenhar(original, frase, 20, larg, alt, img, 8, 40)
        desenhar(nova, frase, 20, larg, alt, img, 8, 80)
        desenhar(nova, "Salve o Papai Noel (16 px): áéíóú ãõ ç", 16, larg, alt, img, 8, 115)
        tx.png_salvar(a[2], larg, alt, bytes(img))
        print("fonte nova: %d bytes (original %d)" % (len(nova), len(original)))
        return
    if len(a) not in (2, 3):
        print(__doc__)
        sys.exit(1)
    with open(a[0], "rb") as f:
        indice = cd_iso.listar(f)
        novos, texto = saidas(f, indice, a[2] if len(a) == 3 else FONTE_PADRAO)
    print(texto)
    ra.gravar(Path(a[0]), Path(a[1]), indice, novos, ())


if __name__ == "__main__":
    main()
