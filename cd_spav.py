"""Leitura e regravação de pacotes spav (.psp) genéricos, mantendo tudo igual menos os dados trocados.

Cabeçalho (u32): 0 'spav', 1 0x10003, 2 n, 3 0x4000A (alinhamento 2^A; 0x80000 em +0xC = contêiner),
4 tamanho dos dados, 5 tipo, 6 (0 ou 0x486c33c9 nos pacotes das fases), 7 início dos dados, 8 baldes, 9 n,
10 0x20, 11 posição da tabela - 0x20, 12 12, 13 0, 14/15 livres. Tabela: n x [hash][tamanho | flags << 24][offset].

Nos pacotes das fases (l_<fase>/) cada tipo de bloco fica num arquivo próprio:
  l_<fase>_kv.psp  contêiner com um bloco 22 (malhas, chave = código do personagem, campo 36 da char.ddf)
  l_<fase>_d.psp   descrições das malhas (bloco 4, mesma chave)
  l_<fase>_t.psp   texturas (bloco 0)
  l_<fase>.psp     contêiner com os blocos 12 (esqueletos, chave = campo 72 da char.ddf), 9 e 5

`regravar(d, trocas)` refaz o pacote com os dados novos (trocas = {hash: bytes}, ou {hash: função(bytes)}),
na mesma ordem dos dados e com o mesmo alinhamento; a tabela de hashes e os baldes não mudam.
"""
import struct

MAGIC = b"spav"


def cabecalho(d, base=0):
    return list(struct.unpack_from("<16I", d, base))


def eh_spav(d, base=0):
    return d[base:base + 4] == MAGIC


def entradas(d, base=0):
    """[(hash, flags, início absoluto, tamanho)] na ordem da tabela."""
    w = cabecalho(d, base)
    t0 = base + 0x20 + w[11]
    saida = []
    for k in range(w[2]):
        h, fl, o = struct.unpack_from("<III", d, t0 + 12 * k)
        saida.append((h, fl >> 24, base + w[7] + o, fl & 0xFFFFFF))
    return saida


def itens(d, base=0):
    """{hash: [bytes, ...]} (a mesma chave pode aparecer mais de uma vez)."""
    saida = {}
    for h, _, ini, n in entradas(d, base):
        saida.setdefault(h, []).append(d[ini:ini + n])
    return saida


def blocos(d):
    """{tipo: bytes do sub-pacote} de um contêiner."""
    return {h: d[ini:ini + n] for h, _, ini, n in entradas(d) if eh_spav(d, ini)}


def regravar(d, trocas):
    """Pacote com os dados das chaves em `trocas` substituídos (ver o topo do arquivo)."""
    w = cabecalho(d)
    alinh = 1 << (w[3] & 0xFFFF)
    ents = entradas(d)
    t0 = 0x20 + w[11]
    ordem = sorted(range(len(ents)), key=lambda k: ents[k][2])
    fim_dados = max(ini + n for _, _, ini, n in ents) if ents else w[7]
    cab = bytearray(d[:w[7]])
    dados = bytearray()
    for k in ordem:
        h, fl, ini, n = ents[k]
        bruto = d[ini:ini + n]
        if h in trocas:
            t = trocas[h]
            bruto = t(bruto) if callable(t) else t
        # mantém a distância original entre o começo dos dados e o primeiro item
        if not dados and ini - w[7] > 0:
            dados += d[w[7]:ini]
        dados += bytes(-len(dados) % alinh)
        o = len(dados)
        dados += bruto
        exigir(len(bruto) < 1 << 24, "Item grande demais")
        struct.pack_into("<III", cab, t0 + 12 * k, h, len(bruto) | fl << 24, o)
    dados += d[fim_dados:w[7] + w[4]] if not trocas else bytes(-len(dados) % alinh)
    struct.pack_into("<I", cab, 16, len(dados))
    saida = bytes(cab) + bytes(dados)
    if len(d) > w[7] + w[4]:               # enchimento final do arquivo (até 2048 bytes), como no original
        saida += bytes(-len(saida) % 2048)
    return saida


def exigir(ok, motivo):
    if not ok:
        raise ValueError(motivo)
