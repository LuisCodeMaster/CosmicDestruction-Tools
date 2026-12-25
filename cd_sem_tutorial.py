"""Tira as falas de tutorial e de dica (Gwen, Kevin, cientista) de todas as fases.

No PSP os tutoriais são falas com legenda: as caixas de texto de botão (globals.ds 0x48ca0034) já vêm
desligadas no jogo (`se 0 == 1`). Cada fala é tocada assim, na fase (l_xxx.ds):

    player.0xa461848c(player, busca, evento, callback, 0)   -- toca a fala; ao terminar chama o callback
    [global 0xea4e6c86 = continuação]                          -- (opcional) o que fazer depois da fala
    0x7a9b229f(#gwen)                                          -- mostra o retrato de quem fala

`busca` (vo_xxx.ds) traduz o evento no nome da fala. O callback (quase sempre 0xda9fd054) tira o retrato,
devolve o controle e roda a continuação; ela costuma ativar objetos da fase (world.obj(...).message), então
não pode ser pulada. Para tirar a fala sem quebrar a fase, a chamada vira um temporizador, sem mudar tamanhos:
    player.0xa461848c(player, busca, evento, callback, 0)  ->  createtimer(callback, ESPERA, 1)
    0x7a9b229f(#gwen)                                      ->  nil
(Chamar o callback na hora, como na 1ª versão, travava o carregamento do Coliseu: várias falas tocam já no
começo da fase, antes de os objetos dela existirem.)
Só entram as falas cujo nome tem "tutorial" ou "_hint" e que seguem exatamente esse formato.

Uso: python cd_sem_tutorial.py entrada.iso saida.iso
"""
import argparse
import re
import struct
from pathlib import Path

import cd_iso
import cd_rath as ra
import cd_scripts as vm

exigir = ra.exigir
TOCAR = 0xA461848C
RETRATO = 0x7A9B229F
SALTOS = {0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x21, 0x22}
CRIAR_TEMPORIZADOR = vm.crc("createtimer")
ESPERA = 1.0             # segundos até rodar o callback (o fim da fala que não toca mais)


def eh_ajuda(nome):
    return bool(re.search(r"tutorial|_hint", nome))


def falas_de_ajuda(vo, nomes_conhecidos):
    """{função de busca: {evento: True se todas as falas do evento são de ajuda}} do vo_xxx.ds."""
    saida = {}
    for h, (c, _) in ra.funcoes(vo).items():
        ops = vm.ops_de(c)
        pos = {o[0] // 4: j for j, o in enumerate(ops)}
        m = {}
        for k in range(len(ops) - 3):
            a, salto = ops[k], ops[k + 2]
            if a[1] == 0x05 and a[3] and salto[1] in (0x1E, 0x1F) and a[3][0] not in m:
                fim = pos.get(salto[2][1] | salto[2][2] << 8, len(ops))
                falas = [nomes_conhecidos.get(x[3][0]) for x in ops[k + 3:fim] if x[1] == 0x05 and x[3]]
                if falas:
                    m[a[3][0]] = all(f and eh_ajuda(f) for f in falas)
        saida[h] = m
    return saida


def nomes_das_falas(sons):
    """{código: nome} das falas: o vo_xxx.ds só tem os códigos; os nomes estão no global/scripts/sounds.ddf."""
    return {vm.crc(s.lower()): s.lower() for s in (x.decode() for x in re.findall(rb"[A-Za-z0-9_]{6,80}", sons))}


def sem_ajuda(ds, vo, globais, nomes):
    """(ds alterado, nº de falas tiradas)."""
    buscas = falas_de_ajuda(vo, nomes)
    funcoes = set(ra.funcoes(ds)) | set(globais)
    novo = bytearray(ds)
    tiradas = 0
    for h, (c, _) in ra.funcoes(ds).items():
        ops = vm.ops_de(c)
        corpo = bytearray(c)
        mudou = False
        for k, o in enumerate(ops):
            if not (o[1] == 0x17 and o[3] == (TOCAR,)):
                continue
            cham = next((j for j in range(k + 1, min(k + 4, len(ops)))
                         if ops[j][1] == 0x20 and ops[j][2][0] == o[2][1]), None)
            if cham is None:
                continue
            _, b, nargs = ops[cham][2]

            def ultima_escrita(reg):
                for j in range(cham - 1, max(-1, cham - 16), -1):
                    if ops[j][1] in SALTOS:
                        return None
                    if ops[j][2][0] == reg and ops[j][1] not in (0x19, 0x1A):
                        return ops[j]
            busca, evento, cb = ultima_escrita(b + 1), ultima_escrita(b + 2), ultima_escrita(b + 3)
            if not (nargs == 5 and busca and busca[1] == 0x07 and evento and evento[1] == 0x05 and evento[3]
                    and cb and cb[1] == 0x07 and cb[3][0] in funcoes):
                continue
            if not buscas.get(busca[3][0], {}).get(evento[3][0]):
                continue
            # o retrato, logo depois e sem saltos no caminho
            ret = None
            for j in range(cham + 1, min(cham + 14, len(ops))):
                if ops[j][1] in SALTOS:
                    break
                if ops[j][1] == 0x07 and ops[j][3] == (RETRATO,):
                    r = next((x for x in range(j + 1, min(j + 4, len(ops)))
                              if ops[x][1] == 0x20 and ops[x][2][0] == ops[j][2][0]), None)
                    ret = (j, r) if r is not None else None
                    break
            if ret is None:
                continue
            tam = lambda o: ops[ops.index(o) + 1][0] - o[0] if ops.index(o) + 1 < len(ops) else len(c) - o[0]
            if not all(tam(o) == 8 for o in (busca, evento, cb, o, ops[cham], ops[ret[1]])):
                continue
            fa = o[2][1]                                     # registrador da função (destino do op 0x17)
            # argumentos: (b+1, b+2, b+3) = (callback, ESPERA, 1)
            corpo[busca[0]:busca[0] + 8] = vm.instr(0x07, b + 1, 0, 0, cb[3][0])
            corpo[evento[0]:evento[0] + 8] = vm.num(b + 2, ESPERA)
            corpo[cb[0]:cb[0] + 8] = vm.num(b + 3, 1)
            corpo[o[0]:o[0] + 8] = vm.instr(0x07, fa, 0, 0, CRIAR_TEMPORIZADOR)
            corpo[ops[cham][0]:ops[cham][0] + 8] = vm.instr(0x20, fa, b + 1, 3, ops[cham][3][0])
            corpo[ops[ret[1]][0]:ops[ret[1]][0] + 8] = vm.instr(0x01, ops[ret[1]][3][0]) * 2   # sem retrato
            tiradas += 1
            mudou = True
        if mudou:
            # funções com código idêntico aparecem mais de uma vez: todas recebem a mesma troca
            exigir(len(corpo) == len(c) and (novo.count(c) >= 1 or novo.count(corpo) >= 1), "Função não encontrada")
            p = novo.find(c)
            while p >= 0:
                exigir(p % 4 == 0, "Função desalinhada")
                novo[p:p + len(c)] = corpo
                p = novo.find(c, p + len(c))
    return bytes(novo), tiradas


def saidas(f, indice, ler=None):
    """{caminho: dados} com os scripts das fases sem as falas de ajuda (lidos de `ler`, se dado)."""
    ler = ler or (lambda n: ra.ler_arquivo(f, indice, n))
    globais = ra.funcoes(ler("scripts/globals.ds"))
    nomes = nomes_das_falas(ler("scripts/sounds.ddf"))
    out, total = {}, 0
    for n in sorted(indice):
        m = re.search(r"usrdir/l_(\w+)/scripts/l_\w+\.ds$", n)
        vo = m and n.rsplit("/", 1)[0] + "/vo_%s.ds" % m.group(1)
        if not m or vo not in indice:
            continue
        novo, k = sem_ajuda(ler(n), ler(vo), globais, nomes)
        if k:
            out[n] = novo
            total += k
            print("%-8s %2d falas de tutorial/dica tiradas" % ("l_" + m.group(1), k))
    print("Total:", total)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("entrada", type=Path)
    parser.add_argument("saida", type=Path)
    a = parser.parse_args()
    with a.entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        s = saidas(f, indice)
    ra.gravar(a.entrada, a.saida, indice, s, ())
