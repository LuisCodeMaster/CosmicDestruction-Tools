"""Muda a distância da câmera na própria ISO (sem copiar), em global/scripts/player.ddf.

Uso: python cd_camera.py jogo.iso 9        afasta a câmera
     python cd_camera.py jogo.iso 6.25     volta ao original

Só altera quatro bytes em cada um dos dois ajustes de câmera em terceira pessoa. As câmeras
de trilho e fixas das fases não mudam.
"""
import struct
import sys

import cd_iso

ARQUIVO = "psp_game/usrdir/global/scripts/player.ddf"
POSICOES = (45272, 45344)          # distância; depois dela vêm 2 ou 2,25, a altura e 3,1416


def mudar(iso, distancia):
    if not 3 <= distancia <= 20:
        raise SystemExit("Use uma distância entre 3 e 20 (original: 6.25)")
    with open(iso, "r+b") as f:
        _, setor, tam = cd_iso.listar(f)[ARQUIVO]
        base = setor * 2048
        for p in POSICOES:
            f.seek(base + p)
            atual, depois, _, meia_volta = struct.unpack("<4f", f.read(16))
            if depois not in (2, 2.25) or abs(meia_volta - 3.1416) > 0.01 or not 3 <= atual <= 20:
                raise SystemExit("player.ddf diferente do esperado; nada foi alterado")
        for p in POSICOES:
            f.seek(base + p)
            antigo, = struct.unpack("<f", f.read(4))
            f.seek(base + p)
            f.write(struct.pack("<f", distancia))
            print("distância: %g -> %g" % (antigo, distancia))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    mudar(sys.argv[1], float(sys.argv[2]))
