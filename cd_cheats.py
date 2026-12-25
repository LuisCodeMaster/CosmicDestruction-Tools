"""Faz os cheats "primus" e "classic" do PSP desbloquearem o Rath e o Quatro Braços de verdade.

Uso (normalmente chamado pelo cd_quatro.py --cheats): python cd_cheats.py frontend_original.ds saida.ds

No jogo original, os dois códigos só agem no Xbox 360 e no PS3, e o que fazem é ligar a fase 9
(postmission.unlocked[9]). Aqui, no PSP:
  primus  -> postmission.unlocked[18] = 1   (Rath)
  classic -> postmission.unlocked[19] = 1   (Quatro Braços)
e a troca de página da roda (cd_slots.py) só mostra cada um depois do código.

O jogo guarda a lista `unlocked` no save. Se ele guarda também os índices 18 e 19, o desbloqueio fica
para sempre; se não, é preciso digitar o código de novo a cada vez que o jogo abre (ainda não conferido).
"""
import argparse
import struct
from pathlib import Path

import cd_rath as ra
import cd_scripts as vm

exigir = ra.exigir

CHEATENTERED = vm.crc("cheatentered")
POSTMISSION = vm.crc("postmission")
UNLOCKED = vm.crc("unlocked")
FORMAS = (("primus", 18), ("classic", 19))        # código do jogo -> número da forma (Rath, Quatro Braços)
NOVE = struct.unpack("<I", struct.pack("<f", 9.0))[0]


def liberar_nos_cheats(frontend):
    """frontend.ds com uma cópia do `cheatentered` em que os dois códigos funcionam no PSP."""
    f = ra.funcoes(frontend)
    exigir(CHEATENTERED in f, "cheatentered não encontrado no frontend.ds")
    corpo, n = f[CHEATENTERED]
    ops = vm.ops_de(corpo)
    novo = bytearray(corpo)
    for codigo, forma in FORMAS:
        k = next((j for j, o in enumerate(ops) if o[1] == 0x04 and o[3].split(b"\0")[0] == codigo.encode()), None)
        exigir(k is not None, "Código %s não encontrado" % codigo)
        trecho = ops[k:k + 34]                   # só o trecho deste código (o seguinte começa depois)
        # 1) a condição "é Xbox/PS3" (r17 = r14 or r16) passa a ser sempre verdadeira
        ou = [o for o in trecho if o[1] == 0x15 and o[2] == (14, 16, 17)]
        exigir(len(ou) == 1, "Condição da plataforma inesperada em %s" % codigo)
        novo[ou[0][0]:ou[0][0] + 4] = vm.instr(0x02, 17, 1, 0)
        # 2) o índice 9 da lista de fases desbloqueadas vira o número da forma
        nove = [o for o in trecho if o[1] == 0x03 and o[3] == (NOVE,)]
        exigir(len(nove) == 1, "Índice 9 não encontrado em %s" % codigo)
        struct.pack_into("<f", novo, nove[0][0] + 4, float(forma))
    return ra.acrescentar(frontend, {CHEATENTERED: (bytes(novo), n)})


def gerar(entrada, saida):
    saida.write_bytes(liberar_nos_cheats(entrada.read_bytes()))
    print("frontend.ds com os cheats primus e classic funcionando:", saida)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("entrada", "saida"):
        parser.add_argument(arg, type=Path)
    gerar(**vars(parser.parse_args()))
