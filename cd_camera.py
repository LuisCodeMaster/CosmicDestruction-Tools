"""Muda a distância da câmera na própria ISO (sem copiar), em global/scripts/player.ddf.

Uso: python cd_camera.py jogo.iso 9                afasta a câmera
     python cd_camera.py jogo.iso 6.25             volta ao original
     python cd_camera.py jogo.iso 9.5 --altura 1.5  também sobe a câmera (multiplica a altura por 1,5)

Ao afastar a câmera sem subi-la, ela fica mais "de lado" (o ângulo cai de uns 18 para uns 12 graus).
--altura multiplica o 2º número do registro (2,0 e 2,25 no original), que parece ser a altura da câmera;
com 1,5 o ângulo volta a ser parecido com o original. O fator é relativo ao valor ATUAL da ISO.

Só altera quatro bytes em cada um dos dois ajustes de câmera em terceira pessoa. As câmeras
de trilho e fixas das fases não mudam.
"""
import struct
import sys

import cd_iso

ARQUIVO = "psp_game/usrdir/global/scripts/player.ddf"
POSICOES = (45272, 45344)          # distância; depois dela vêm 2 ou 2,25, a altura e 3,1416


def mudar(iso, distancia, altura=None):
    if not 3 <= distancia <= 20:
        raise SystemExit("Use uma distância entre 3 e 20 (original: 6.25)")
    with open(iso, "r+b") as f:
        _, setor, tam = cd_iso.listar(f)[ARQUIVO]
        base = setor * 2048
        for p in POSICOES:
            f.seek(base + p)
            atual, depois, _, meia_volta = struct.unpack("<4f", f.read(16))
            if not 1 <= depois <= 12 or abs(meia_volta - 3.1416) > 0.01 or not 3 <= atual <= 20:
                raise SystemExit("player.ddf diferente do esperado; nada foi alterado")
        for p in POSICOES:
            f.seek(base + p)
            antigo, = struct.unpack("<f", f.read(4))
            f.seek(base + p)
            f.write(struct.pack("<f", distancia))
            print("distância: %g -> %g" % (antigo, distancia))
            if altura:
                f.seek(base + p + 4)
                velha, = struct.unpack("<f", f.read(4))
                f.seek(base + p + 4)
                f.write(struct.pack("<f", velha * altura))
                print("altura: %g -> %g" % (velha, velha * altura))


if __name__ == "__main__":
    args = sys.argv[1:]
    altura = None
    if "--altura" in args:
        k = args.index("--altura")
        altura = float(args[k + 1])
        del args[k:k + 2]
        if not 0.5 <= altura <= 3:
            raise SystemExit("--altura: use um fator entre 0.5 e 3")
    if len(args) != 2:
        raise SystemExit(__doc__)
    mudar(args[0], float(args[1]), altura)
