"""Esqueletos e animações dos heróis do Ben 10: Protector of Earth (PSP), direto da ISO.

Uso:
  python cd_poe.py listar   poe.iso                      esqueletos e animações de 99_95.r4s
  python cd_poe.py desenhar poe.iso ESQUELETO ANIMACAO saida.png [N]
        desenha 8 quadros da animação (de frente e de lado) sobre o esqueleto;
        ESQUELETO = posição em hexadecimal (veja "listar"), ANIMACAO = nome (N = qual das que servem)

Tudo foi decifrado comparando dados (veja docs/pendencias.md). Resumo do formato, no bloco 1
descomprimido (cd_r4s.py), em que ponteiros são posições dentro do próprio bloco:

ESQUELETO: osso = 64 bytes: nome (até 40 bytes), u32 pai, u32 primeiro filho, u32 próximo irmão,
  posição local (3 floats). O cabeçalho do esqueleto aponta para o primeiro osso ("Scene Root").
  Eixo vertical: Z.

ANIMAÇÃO (registro com nome de 32 bytes):
  +0x20 u64  máscara de ossos            +0x38 f32  velocidade (ciclos/s; duração = 1/valor)
  +0x44 u32  (b1 = canais animados, b0 = canais parados)
  +0x50 ptr  lista de canais (int8): v < 0 = só rotação do osso ~v; v >= 0 = rotação e posição do osso v.
             Primeiro os animados, depois os parados.
  +0x54 u32  número de quadros           +0x58 ptr  tempos (float, 0..1)
  +0x68 ptr  rotações animadas: quadro a quadro, 32 bits por canal animado:
             "três menores": bits 0-1 = índice do maior componente (x,y,z,w), três componentes de
             10 bits (bits 2-11, 12-21, 22-31) = (v - 512) / 512 / sqrt(2); o maior = sqrt(1 - soma).
  +0x6c ptr  segundo trecho: rotações paradas (6 bytes cada: o mesmo esquema com componentes de 15 bits,
             bits 2-16, 17-31, 32-46, (v - 16384) / 16384 / sqrt(2)), alinhado a 4 bytes; depois o
             quadro 0 com uma posição (3 floats) por canal, na ordem da lista; depois, para cada quadro
             seguinte, uma posição por canal com v >= 0.
  +0x70 ptr  (opcional) tabela com a posição de cada quadro dentro do segundo trecho.

Conferência: as rotações paradas batem com as animadas do mesmo osso em repouso (mediana 0,99998), e as
caminhadas e corridas desenhadas têm pernas e braços alternando (Ben, Chama, XLR8, Cipó Selvagem).
"""
import argparse
import math
import re
import struct
import sys
from pathlib import Path

import cd_r4s

ARQUIVO_HEROIS = "99_95.r4s"
ESQUELETOS_CONHECIDOS = {0x1CBC10: "Cipó Selvagem", 0x1CDFF0: "Bala de Canhão (corpo)", 0x1CEDD0: "Bala de Canhão (bola)",
                         0x1D0010: "XLR8", 0x1D2290: "Chama", 0x1D46B0: "Quatro Braços", 0x1D7C70: "Ben"}


class Dados:
    def __init__(self, bloco):
        self.d = bloco

    def u(self, o):
        return struct.unpack_from("<I", self.d, o)[0]

    def f(self, o):
        return struct.unpack_from("<f", self.d, o)[0]

    # ---------- esqueletos
    def esqueleto(self, raiz):
        ossos, k = [], 0
        while re.match(rb"[A-Za-z_][A-Za-z0-9_ ]{1,38}\0", self.d[raiz + k * 64:raiz + k * 64 + 40]):
            o = raiz + k * 64
            nome = self.d[o:o + 40].split(b"\0")[0].decode()
            pai, filho, irmao = struct.unpack_from("<3I", self.d, o + 0x28)
            ossos.append(dict(nome=nome, pai=pai, filho=filho, irmao=irmao,
                              pos=struct.unpack_from("<3f", self.d, o + 0x34)))
            k += 1
        return ossos

    def esqueletos(self):
        return [(m.start(), self.esqueleto(m.start())) for m in re.finditer(rb"Scene Root\0", self.d)
                if m.start() % 16 == 0]

    # ---------- animações
    def animacoes(self):
        saida = []
        for m in re.finditer(rb"[A-Za-z][A-Za-z0-9_ ]{1,30}\x00", self.d):
            p = m.start()
            if p % 16 or self.d[m.end():p + 32].strip(b"\0"):
                continue
            n, t = self.u(p + 0x54), self.u(p + 0x58)
            if 0 < n < 2000 and t < len(self.d) - 4 * n and self.f(t) == 0 and abs(self.f(t + 4 * (n - 1)) - 1) < 1e-3:
                saida.append(p)
        return saida

    def info(self, p):
        n = self.u(p + 0x54)
        h = self.u(p + 0x44)
        an, es = (h >> 8) & 0xFF, h & 0xFF
        lista = list(struct.unpack_from("<%db" % (an + es), self.d, self.u(p + 0x50)))
        mascara = self.u(p + 0x20) | self.u(p + 0x24) << 32
        return dict(nome=self.d[p:p + 32].split(b"\0")[0].decode(), quadros=n, animados=an, parados=es,
                    canais=lista, ossos=bin(mascara).count("1"), duracao=self.f(p + 0x38),
                    tempos=struct.unpack_from("<%df" % n, self.d, self.u(p + 0x58)))

    def poses(self, p):
        """Lista de quadros: (rotações {osso: (w,x,y,z)}, posições {osso: (x,y,z)}), rotações locais."""
        i = self.info(p)
        n, an, es, lista = i["quadros"], i["animados"], i["parados"], i["canais"]
        A, B = self.u(p + 0x68), self.u(p + 0x6C)
        W = struct.unpack_from("<%dI" % (an * n), self.d, A)
        parados = {lista[an + k]: rot48(int.from_bytes(self.d[B + 6 * k:B + 6 * k + 6], "little")) for k in range(es)}
        com_pos = [v for v in lista if v >= 0]
        q0 = B + (6 * es + 3) // 4 * 4
        quadro0 = [struct.unpack_from("<3f", self.d, q0 + 12 * j) for j in range(an + es)]
        base, passo = q0 + 12 * (an + es), 12 * len(com_pos)
        saida = []
        for k in range(n):
            rot, pos = {}, {}
            for c in range(an):
                v = lista[c]
                rot[v if v >= 0 else ~v] = rot32(W[k * an + c])
            for v, q in parados.items():
                rot[v if v >= 0 else ~v] = q
            for j, v in enumerate(com_pos):
                pos[v] = quadro0[lista.index(v)] if k == 0 else struct.unpack_from("<3f", self.d, base + (k - 1) * passo + 12 * j)
            saida.append((rot, pos))
        return saida


def _tres_menores(indice, comp):
    m = math.sqrt(max(0.0, 1 - sum(x * x for x in comp)))
    c = list(comp)
    c.insert(indice, m)
    x, y, z, w = c
    return (w, x, y, z)


def rot32(w):
    return _tres_menores(w & 3, [(((w >> s) & 1023) - 512) / 512 / math.sqrt(2) for s in (2, 12, 22)])


def rot48(e):
    return _tres_menores(e & 3, [(((e >> s) & 0x7FFF) - 16384) / 16384 / math.sqrt(2) for s in (2, 17, 32)])


def qmul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw*bw - ax*bx - ay*by - az*bz, aw*bx + ax*bw + ay*bz - az*by,
            aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw)


def qrot(q, v):
    w, x, y, z = q
    return qmul(qmul(q, (0.0,) + tuple(v)), (w, -x, -y, -z))[1:]


def mundo(ossos, rot, pos):
    """Posição de cada osso no espaço do personagem.
    A posição animada é um DESLOCAMENTO somado à posição de repouso do osso (o D_ROOT parado do XLR8 tem
    (0, -0.06, 0) sobre (0, 0.09, 1.137)); usada sozinha, o quadril ia para o chão."""
    M = [None] * len(ossos)

    def calc(j):
        if M[j] is None:
            o = ossos[j]
            q = rot.get(j, (1.0, 0.0, 0.0, 0.0))
            t = tuple(a + b for a, b in zip(o["pos"], pos[j])) if j in pos else o["pos"]
            if j == 0 or o["pai"] == j or o["pai"] >= len(ossos):
                M[j] = (q, t)
            else:
                qp, pp = calc(o["pai"])
                M[j] = (qmul(qp, q), tuple(a + b for a, b in zip(pp, qrot(qp, t))))
        return M[j]
    return [calc(j)[1] for j in range(len(ossos))]


def bloco_herois(iso):
    import cd_iso
    with Path(iso).open("rb") as f:
        indice = cd_iso.listar(f)
        nome = [n for n in indice if n.endswith("/" + ARQUIVO_HEROIS)]
        if not nome:
            sys.exit("Esta ISO não tem %s: é a do Protector of Earth (PSP)?" % ARQUIVO_HEROIS)
        f.seek(indice[nome[0]][1] * 2048)
        return cd_r4s.abrir(f.read(indice[nome[0]][2]))[0]


def desenhar(dados, raiz, nome_anim, saida, qual=0):
    import cd_texturas
    ossos = dados.esqueleto(raiz)
    cands = [p for p in dados.animacoes() if dados.info(p)["nome"] == nome_anim and dados.info(p)["ossos"] == len(ossos)]
    if not cands:
        sys.exit("Nenhuma animação %r para um esqueleto de %d ossos" % (nome_anim, len(ossos)))
    poses = dados.poses(cands[min(qual, len(cands) - 1)])
    quadros = [int(i * (len(poses) - 1) / 7) for i in range(8)]
    L, A = 150, 190
    larg = L * len(quadros)
    img = bytearray(b"\xff" * (larg * A * 2 * 4))

    def ponto(x, y, cor):
        x, y = int(x), int(y)
        if 0 <= x < larg and 0 <= y < A * 2:
            o = (y * larg + x) * 4
            img[o:o + 4] = bytes(cor)
    for i, k in enumerate(quadros):
        P = mundo(ossos, *poses[k])
        for vista, (ex, ey) in enumerate(((0, 2), (1, 2))):
            ox, oy = i * L + L / 2, vista * A + A - 15
            for j, o in enumerate(ossos):
                pai = o["pai"]
                if j == 0 or pai in (j, 0) or pai >= len(ossos):
                    continue
                nm = o["nome"]
                cor = (210, 0, 0, 255) if re.search(r"(^| |_)R( |_)|DR ", nm) else \
                      (0, 0, 210, 255) if re.search(r"(^| |_)L( |_)|DL ", nm) else (0, 0, 0, 255)
                a, b = P[pai], P[j]
                for t in range(41):
                    ponto(ox + (a[ex] + (b[ex] - a[ex]) * t / 40) * 70, oy - (a[ey] + (b[ey] - a[ey]) * t / 40) * 70, cor)
    cd_texturas.png_salvar(saida, larg, A * 2, bytes(img))
    print("Desenho salvo:", saida, "(%d quadros, %d ossos)" % (len(poses), len(ossos)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("listar")
    s.add_argument("iso")
    s = sub.add_parser("desenhar")
    s.add_argument("iso")
    s.add_argument("esqueleto")
    s.add_argument("animacao")
    s.add_argument("saida")
    s.add_argument("qual", nargs="?", type=int, default=0)
    a = p.parse_args()
    dados = Dados(bloco_herois(a.iso))
    if a.cmd == "listar":
        for raiz, ossos in dados.esqueletos():
            print("esqueleto %06x  %2d ossos  %-24s %s" % (raiz, len(ossos), ESQUELETOS_CONHECIDOS.get(raiz, ""),
                                                          ", ".join(o["nome"] for o in ossos[1:6])))
        por_ossos = {}
        for q in dados.animacoes():
            i = dados.info(q)
            por_ossos.setdefault(i["ossos"], []).append(i["nome"])
        for n, nomes in sorted(por_ossos.items()):
            print("\nanimações para esqueletos de %d ossos (%d): %s" % (n, len(nomes), ", ".join(nomes)))
    else:
        desenhar(dados, int(a.esqueleto, 16), a.animacao, a.saida, a.qual)


if __name__ == "__main__":
    main()
