"""Banco de sons de um personagem: Xbox 360 (FSB4 com XMA) -> PSP (FSB4 com VAG).

O XMA é lido pelo ffmpeg (programa à parte, precisa estar instalado); o VAG é gerado aqui.
"""
import array
import struct
import subprocess
import sys

FILTROS = ((0, 0), (60, 0), (115, -52), (98, -55), (122, -60))


def amostras(banco):
    """[(cabeçalho da amostra, dados)] de um FSB4."""
    n, tam_cab, tam_dados = struct.unpack_from("<3I", banco, 4)
    q, d, saida = 48, 48 + tam_cab, []
    for _ in range(n):
        cab = banco[q:q + struct.unpack_from("<H", banco, q)[0]]
        tam = struct.unpack_from("<I", cab, 36)[0]
        saida.append((cab, banco[d:d + tam]))
        q += len(cab)
        d += tam + (-tam % 32)
    return saida


def decodificar(dados, freq, canais, hz, total):
    """XMA (pacotes de 2048 bytes) -> PCM de 16 bits, mono, na frequência pedida."""
    fmt = struct.pack("<HHIIHHHHIIIIIIIBBH", 0x166, canais, freq, 0, 2048, 16, 34, 1, 0,
                      total, 65536, 0, total, 0, 0, 0, 4, max(1, len(dados) // 65536))
    corpo = b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", len(dados)) + dados
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-ac", "1", "-ar", str(hz), "-f", "s16le", "pipe:1"],
                       input=b"RIFF" + struct.pack("<I", len(corpo)) + corpo, capture_output=True)
    if r.returncode or not r.stdout:
        raise ValueError("ffmpeg não leu o XMA: " + r.stderr.decode("latin-1")[:300])
    pcm = array.array("h", r.stdout)
    if sys.byteorder == "big":
        pcm.byteswap()
    return pcm


def vag(pcm):
    """PCM -> blocos VAG de 16 bytes (28 amostras cada), escolhendo o melhor filtro e passo."""
    saida = bytearray()
    h1 = h2 = 0
    for i in range(0, len(pcm), 28):
        bloco = list(pcm[i:i + 28])
        bloco += [0] * (28 - len(bloco))
        melhor = None
        for f, (a, b) in enumerate(FILTROS):
            # passo mínimo que cabe o maior resíduo deste filtro
            x1, x2, pico = h1, h2, 0
            for s in bloco:
                pico = max(pico, abs(s - ((x1 * a + x2 * b) >> 6)))
                x1, x2 = s, x1
            desl = 12
            while desl > 0 and pico > (7 << (12 - desl)):
                desl -= 1
            x1, x2, erro, nib = h1, h2, 0, []
            for s in bloco:
                prev = (x1 * a + x2 * b) >> 6
                passo = 1 << (12 - desl)
                q = max(-8, min(7, (s - prev + passo // 2) // passo))
                y = max(-32768, min(32767, prev + q * passo))
                erro += (s - y) * (s - y)
                nib.append(q & 15)
                x1, x2 = y, x1
            if melhor is None or erro < melhor[0]:
                melhor = (erro, f, desl, nib, x1, x2)
        _, f, desl, nib, h1, h2 = melhor
        saida += bytes((f << 4 | desl, 0))
        saida += bytes(nib[k] | nib[k + 1] << 4 for k in range(0, 28, 2))
    return bytes(saida)


def banco_psp(xbox, psp):
    """Banco de Rath para PSP: nomes, ordem e assinatura do Xbox; codec e marcas do PSP."""
    modo = struct.unpack_from("<I", amostras(psp)[0][0], 48)[0]
    cabs, dados = bytearray(), bytearray()
    for cab, som in amostras(xbox):
        freq = struct.unpack_from("<I", cab, 52)[0]
        canais = struct.unpack_from("<H", cab, 62)[0]
        hz = 6000 if b"_heel" in cab[2:32] else 8000      # passos com menos qualidade: menos memória
        total = struct.unpack_from("<I", cab, 32)[0]
        pcm = decodificar(som, freq, canais, hz, total)
        if len(pcm) < total * hz // freq * 9 // 10:
            raise ValueError("amostra incompleta: %s" % cab[2:32])
        novo = vag(pcm)
        novo += bytes(-len(novo) % 32)
        c = bytearray(cab[:80])
        n = len(novo) // 16 * 28
        struct.pack_into("<H", c, 0, 80)
        struct.pack_into("<6I", c, 32, n, len(novo), 0, n - 1, modo, hz)
        struct.pack_into("<H", c, 62, 1)
        cabs += c
        dados += novo
    cab = bytearray(psp[:48])
    cab[4:16] = struct.pack("<3I", len(cabs) // 80, len(cabs), len(dados))
    cab[24:48] = xbox[24:48]
    return bytes(cab + cabs + dados)
