"""Põe o texto em português numa ISO e troca os nomes dos aliens substituídos pelos novos.

Uso: python cd_textos_aliens.py iso_com_traducao.iso iso_alvo.iso saida.iso [--sem-nomes]

O texto (global/scripts/psp_us.txt) é uma lista de registros [u32 código][u32 tamanho][texto Latin-1 + 0],
depois de 4 bytes de cabeçalho. A tradução vem de uma ISO já traduzida (por exemplo a V11) e os nomes
usados por ela são: Ernomossauro (Humungossauro), Friagem (Gelo), Tartagira (Terraspin), Anfibio,
Armodrillo, NRG, Fogo Fátuo, Macaco-Aranha, Ameaça aquática. As formas Supremas não aparecem nos textos.
As dicas continuam certas com os nomes novos: cada alien novo tem os poderes do que ele substituiu.
"""
import argparse
import re
import struct
from pathlib import Path

import cd_iso
import cd_rath as ra

exigir = ra.exigir
ARQUIVO = "scripts/psp_us.txt"
# nome na tradução -> nome novo (o alien que entrou no lugar)
NOMES = [
    ("Ameaça aquática", "Cipó Selvagem"), ("Ameaça Aquática", "Cipó Selvagem"),
    ("Ernomossauro", "Diamante"), ("Friagem", "Feedback"), ("Tartagira", "Fera"),
    ("Anfíbio", "Arctiguana"), ("Anfibio", "Arctiguana"), ("Armodrillo", "Bloxx"), ("NRG", "Gravattack"),
    ("Fogo Fátuo", "Chama"), ("Macaco-Aranha", "XLR8"),
]


def registros(t):
    q, saida = 4, []
    while q < len(t):
        h, n = struct.unpack_from("<2I", t, q)
        exigir(0 < n < 5000 and t[q + 8 + n - 1] == 0, "Texto em formato inesperado em %d" % q)
        saida.append((h, t[q + 8:q + 8 + n - 1].decode("latin-1")))
        q += 8 + n
    exigir(q == len(t), "Texto com sobra no fim")
    return saida


def montar(cabecalho, regs):
    out = bytearray(cabecalho)
    for h, s in regs:
        b = s.encode("latin-1") + b"\0"
        out += struct.pack("<2I", h, len(b)) + b
    return bytes(out)


def trocar_nomes(s):
    for velho, novo in NOMES:
        s = re.sub(r"(?<![\w-])%s(?![\w-])" % re.escape(velho), novo, s)
        s = re.sub(r"(?<![\w-])%s(?![\w-])" % re.escape(velho.upper()), novo.upper(), s)
    return s


def ler(iso):
    with Path(iso).open("rb") as f:
        indice = cd_iso.listar(f)
        return indice, ra.ler_arquivo(f, indice, ARQUIVO)


def gerar(traducao, alvo, saida, sem_nomes=False):
    _, pt = ler(traducao)
    indice, original = ler(alvo)
    a, b = registros(pt), registros(original)
    exigir([h for h, _ in a] == [h for h, _ in b], "A tradução não corresponde ao texto deste jogo")
    exigir(sum(x != y for (_, x), (_, y) in zip(a, b)) > 500, "A ISO de origem não parece traduzida")
    trocados = 0
    if not sem_nomes:
        novos = []
        for h, s in a:
            n = trocar_nomes(s)
            trocados += n != s
            novos.append((h, n))
        a = novos
    novo = montar(pt[:4], a)
    exigir(registros(novo) == a, "Texto remontado inválido")
    print("Textos em português: %d registros, %d com nomes de aliens trocados" % (len(a), trocados))
    ra.gravar(Path(alvo), Path(saida), indice, {ARQUIVO: novo}, ())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("traducao", type=Path)
    parser.add_argument("alvo", type=Path)
    parser.add_argument("saida", type=Path)
    parser.add_argument("--sem-nomes", action="store_true", help="só a tradução, sem trocar os nomes")
    gerar(**vars(parser.parse_args()))
