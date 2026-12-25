"""Descomprime os arquivos de dados do Ben 10: Omniverse 1 e 2 (Nintendo Wii).

Uso:
  python cd_omni.py arquivo.et saida.bin          um arquivo (.et, .rgn, .map, .loc, .gam, .ls, .cfg, .cin, .rcfg)
  python cd_omni.py --lista pasta                 personagens (CHAR_*) de cada template da pasta

Os arquivos vêm de dentro do .rvz: DolphinTool extract -i jogo.rvz -o pasta -g

Contêiner (big endian): assinatura 2F A9 C0 56 CD 33 2E 57, u32 tamanho descomprimido, u32 n,
n posições de bloco (bit 31 ligado = bloco guardado sem compressão). Cada bloco vira até 32 KB.
Compressão LZF: controle c < 32 = c+1 bytes literais; senão tamanho (c >> 5) + 2 (7 = soma o próximo
byte) e distância ((c & 31) << 8 | próximo byte) + 1. Conferido: os 2384 contêineres dos dois jogos
saem exatamente no tamanho declarado.

Por dentro: árvore de blocos, cada um com o marcador BB BB BB BB, u32 posição do fim e u32 tipo.
Modelos de personagem: bloco tipo 12 com o nome do modelo (ex.: c_wildmutt) e o esqueleto com nomes
padronizados (bone_root, bone_legupperl, bone_armupperr, bone_spine1, bone_head...).
"""
import argparse
import os
import re
import struct
import sys

ASSINATURA = bytes.fromhex("2FA9C056CD332E57")


def lzf(d):
    out, q = bytearray(), 0
    while q < len(d):
        c = d[q]
        q += 1
        if c < 32:
            out += d[q:q + c + 1]
            q += c + 1
        else:
            n = c >> 5
            if n == 7:
                n += d[q]
                q += 1
            dist = ((c & 31) << 8 | d[q]) + 1
            q += 1
            if dist > len(out):
                raise ValueError("cópia antes do começo do bloco")
            n += 2
            if dist >= n:                              # sem sobreposição: copia o trecho de uma vez
                ini = len(out) - dist
                out += out[ini:ini + n]
            else:
                for _ in range(n):
                    out.append(out[-dist])
    return bytes(out)


def abrir(b):
    if b[:8] != ASSINATURA:
        raise ValueError("não é um contêiner do Omniverse")
    total, n = struct.unpack_from(">2I", b, 8)
    pos = struct.unpack_from(">%dI" % n, b, 0x10)
    fins = [p & 0x7FFFFFFF for p in pos[1:]] + [len(b)]
    out = bytearray()
    for p, fim in zip(pos, fins):
        bloco = b[p & 0x7FFFFFFF:fim]
        out += bloco if p & 0x80000000 else lzf(bloco)
    if len(out) != total:
        raise ValueError("tamanho descomprimido %d, esperado %d" % (len(out), total))
    return bytes(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--lista", action="store_true")
    p.add_argument("entrada")
    p.add_argument("saida", nargs="?")
    a = p.parse_args()
    if a.lista:
        for f in sorted(os.listdir(a.entrada)):
            caminho = os.path.join(a.entrada, f)
            with open(caminho, "rb") as arq:
                if arq.read(8) != ASSINATURA:
                    continue
            d = abrir(open(caminho, "rb").read())
            nomes = sorted(set(m.group(1).decode() for m in re.finditer(rb"CHAR_([A-Za-z0-9]+)\0", d[:0x200])))
            modelos = sorted(set(m.group(1).decode() for m in re.finditer(rb"Characters\\Wii\\([A-Za-z0-9_]+)\.max", d)))
            if nomes:
                print("%-22s %-28s %s" % (f, ", ".join(nomes), ", ".join(modelos)))
        return
    if not a.saida:
        sys.exit("Informe o arquivo de saída")
    d = abrir(open(a.entrada, "rb").read())
    open(a.saida, "wb").write(d)
    print("%s: %d bytes descomprimidos -> %s" % (a.entrada, len(d), a.saida))


if __name__ == "__main__":
    main()
