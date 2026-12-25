"""Descomprime os arquivos .r4s / .r4m do Ben 10: Protector of Earth (PSP).

Uso:
  python cd_r4s.py arquivo.r4s pasta_saida          (um arquivo extraído da ISO)
  python cd_r4s.py --iso poe.iso pasta_saida [nome]  (direto da ISO; sem nome: todos)

Saída por arquivo: <nome>.b1 (bloco principal), <nome>.b2 (segundo bloco) e <nome>.raw (trecho sem
compressão, quando existe).

Formato (decifrado comparando o arquivo com a memória de um save state do PPSSPP; os 352 arquivos da
ISO descomprimem exatamente nos tamanhos declarados):
  cabeçalho "BIGB", versão 0xA3; em 0x7C seis u32 (little endian):
      tamanho sem compressão, 0, bloco 1 descomprimido, bloco 2 descomprimido,
      bloco 1 comprimido, bloco 2 comprimido
  os dados começam em 0x1FC: bloco 1, bloco 2 e o trecho sem compressão, nessa ordem.
  compressão (byte de controle c):
      0x00-0x3F  c+1 bytes literais
      0x40-0x7F  repete o byte seguinte (c & 0x3F) + 2 vezes
      0x80-0xFF  com o byte seguinte b2: copia (b2 & 0x0F) + 2 bytes que estão
                 0x801 - (((c & 0x7F) << 4) | (b2 >> 4)) bytes atrás
"""
import argparse
import struct
import sys
from pathlib import Path

INICIO = 0x1FC


class FormatoInvalido(ValueError):
    pass


def descomprimir(d, q, fim, esperado=None):
    out = bytearray()
    while q < fim:
        c = d[q]
        if c < 0x40:
            n = c + 1
            out += d[q + 1:q + 1 + n]
            q += 1 + n
        elif c < 0x80:
            out += bytes((d[q + 1],)) * ((c & 0x3F) + 2)
            q += 2
        else:
            b2 = d[q + 1]
            dist = 0x801 - (((c & 0x7F) << 4) | (b2 >> 4))
            if dist > len(out):
                raise FormatoInvalido("cópia antes do começo (posição 0x%x)" % q)
            for _ in range((b2 & 0x0F) + 2):
                out.append(out[-dist])
            q += 2
    if q != fim or (esperado is not None and len(out) != esperado):
        raise FormatoInvalido("tamanho descomprimido inesperado: %d (esperado %s)" % (len(out), esperado))
    return bytes(out)


def abrir(d):
    """Devolve (bloco1, bloco2, trecho_sem_compressao)."""
    if d[:4] != b"BIGB" or struct.unpack_from("<I", d, 8)[0] != 0xA3:
        raise FormatoInvalido("não é um arquivo BIGB versão 0xA3")
    raw, _, d1, d2, c1, c2 = struct.unpack_from("<6I", d, 0x7C)
    b1 = descomprimir(d, INICIO, INICIO + c1, d1)
    b2 = descomprimir(d, INICIO + c1, INICIO + c1 + c2, d2)
    p = INICIO + c1 + c2
    if p + raw > len(d):
        raise FormatoInvalido("trecho sem compressão passa do fim do arquivo")
    return b1, b2, d[p:p + raw]


def salvar(nome, d, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    partes = abrir(d)
    for ext, dados in zip(("b1", "b2", "raw"), partes):
        if dados:
            (pasta / ("%s.%s" % (nome, ext))).write_bytes(dados)
    print("%-12s bloco 1: %8d  bloco 2: %7d  sem compressão: %8d" % (nome, *map(len, partes)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--iso", action="store_true", help="ler da ISO do Protector of Earth")
    p.add_argument("entrada", type=Path)
    p.add_argument("saida", type=Path)
    p.add_argument("nome", nargs="?")
    a = p.parse_args()
    if not a.iso:
        salvar(a.entrada.name, a.entrada.read_bytes(), a.saida)
        return
    import cd_iso
    with a.entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        nomes = sorted(n for n in indice if n.endswith((".r4s", ".r4m")))
        if a.nome:
            nomes = [n for n in nomes if n.split("/")[-1] == a.nome]
            if not nomes:
                sys.exit("Arquivo não encontrado na ISO: " + a.nome)
        for n in nomes:
            f.seek(indice[n][1] * 2048)
            salvar(n.split("/")[-1], f.read(indice[n][2]), a.saida)


if __name__ == "__main__":
    main()
