"""Neve de Natal: o sistema de chuva do jogo (usado só em Paris) passa a fazer neve.

Uso: python cd_neve.py entrada.iso saida.iso

Onde neva:
  - Paris: onde chovia (as ruas do começo da fase; o script da fase desliga ao entrar nos prédios e religa ao
    voltar de alguns checkpoints). O registro da chuva de Paris vira neve.
  - Luta final contra o Gigante (checkpoint 12 da l_tokd, que recarrega a fase): nevasca a luta inteira (o
    Gigante veio numa nevasca cósmica). Uma cópia da função do checkpoint 12 (a última definição vale) liga a neve.

Como a chuva funciona (EBOOT 0x0884d7a4..0x0884f0c8, objeto global 0xbe50e28c nos scripts):
  - rain.ddf, tipo "rain" (0xb7528aad), 88 bytes: +0 falltexture, +4 hittexture (crc da textura), +8/+12
    largura/altura da gota, +16 startheight, +20 alphafactor, +24/+28 largura/altura do respingo, +32
    planeheight (altura do chão: gota abaixo dela vira respingo), +36 life (respingo), +40 falldir (vec3), +52
    maxpersec, +56 falldir_rand (vec3), +68 speed, +72/+76 innerradius/outerradius, +80 máx. de respingos
    (int, até 40), +84 máx. de gotas (int, até 92 no original; ver TROCAS_EBOOT).
  - As gotas nascem num anel (inner..outer) em volta de um ponto à frente da câmera (câmera + frente x outer),
    startheight acima dela, e caem por falldir x speed (+ falldir_rand sorteado) durante max/maxpersec segundos.
    Não há teste de teto: é o script que habilita nas áreas abertas.
  - Scripts: rain:change(registro) recria o gerenciador com o registro; enable/disable (atualiza ou não);
    turnon/turnoff (aparece/some com fade). O gerenciador é criado no começo de cada fase (registro padrão,
    desligado) e destruído no fim (0x0886e6bc / 0x0886e7c4): a neve não passa para outra fase.
  - Texturas pelo crc, de qualquer pacote carregado: as da chuva ficam no l_pari/g_pari.psp (16x8, 8 bits). O
    floco de neve (FLOCO) vai no g_pari.psp e no g_tokd.psp.
"""
import math
import struct
import sys
import zlib
from pathlib import Path

import cd_rath as ra

exigir = ra.exigir

U = "psp_game/usrdir/"
CHUVA = U + "global/scripts/rain.ddf"
TIPO_CHUVA = 0xB7528AAD
REGISTRO = 0x265D7F45            # registro da chuva de Paris (vira neve; a luta final usa o mesmo)
TEXTURA_GOTA = 0x0E391B35        # textura da gota (g_pari.psp): o cabeçalho do floco é copiado dela
FLOCO = zlib.crc32(b"neve_floco")
PACOTES = [U + "l_pari/g_pari.psp", U + "l_tokd/g_tokd.psp"]
GERENTE = 0xBE50E28C             # objeto global da chuva nos scripts
FASE_FINAL = U + "l_tokd/scripts/l_tokd.ds"
CHECKPOINT_LUTA = 0x92FD3EFB     # função do checkpoint 12 da l_tokd (luta do Ultimate Way Big contra o Gigante)

MAX_FLOCOS = 200
NEVE = {                         # (posição, formato, valor)
    "falltexture": (0, "<I", FLOCO), "hittexture": (4, "<I", FLOCO),
    "width": (8, "<f", 0.07), "height": (12, "<f", 0.07),
    "startheight": (16, "<f", 4.0), "alphafactor": (20, "<f", 1.0),
    "splash_width": (24, "<f", 0.01), "splash_height": (28, "<f", 0.01),
    "planeheight": (32, "<f", -100000.0),          # nunca há respingo
    "life": (36, "<f", 0.04),
    "falldir": (40, "<3f", (0.2, 1.0, 0.1)),
    "maxpersec": (52, "<f", MAX_FLOCOS / 4.0),     # cada floco vive 4 s
    "falldir_rand": (56, "<3f", (0.6, 0.0, 0.6)),
    "speed": (68, "<f", -2.0),                     # cai 8 unidades em 4 s (de +4 a -4 em volta da câmera)
    "innerradius": (72, "<f", 0.5), "outerradius": (76, "<f", 6.0),
    "splash_max": (80, "<I", 40), "max": (84, "<I", MAX_FLOCOS),
}
# Limite de gotas no EBOOT (0x0884e220 slti a2,a1,93 / 0x0884e230 ori a1,zero,92): as gotas são alocadas com o
# tamanho do máximo (32 bytes cada), então subir o limite só gasta memória (200 x 32 = 6,4 KB).
TROCAS_EBOOT = [
    (0x0884E220, 0x28A6005D, 0x28A60000 | (MAX_FLOCOS + 1)),
    (0x0884E230, 0x3405005C, 0x34050000 | MAX_FLOCOS),
]


def novo_rain_ddf(d):
    novo, achou = bytearray(d), False
    q = 4
    while q + 24 <= len(d):
        h, tipo = struct.unpack_from("<2I", d, q)
        tam = struct.unpack_from("<I", d, q + 20)[0]
        if h == REGISTRO:
            exigir(tipo == TIPO_CHUVA and tam == 88, "Registro da chuva de Paris inesperado")
            for pos, fmt, valor in NEVE.values():
                struct.pack_into(fmt, novo, q + 24 + pos, *(valor if isinstance(valor, tuple) else (valor,)))
            achou = True
        q += 24 + tam
    exigir(achou and q == len(d), "Registro da chuva de Paris não encontrado no rain.ddf")
    return bytes(novo)


def textura_floco(cabecalho):
    """Floco 16x8, 8 bits: disco suave branco (a textura é esticada num quadrado: elipse 2:1 vira círculo)."""
    import cd_texturas as tx
    w, h = 16, 8
    idx = bytearray()
    for y in range(h):
        for x in range(w):
            r = math.hypot((x + 0.5 - w / 2) / (w / 2), (y + 0.5 - h / 2) / (h / 2))
            t = min(1.0, max(0.0, (1.0 - r) / 0.55))           # cheio no miolo, suave na borda
            idx.append(round(255 * t * t * (3 - 2 * t)))
    pal = b"".join(bytes((255, 255, 255, k)) for k in range(256))
    exigir(struct.unpack_from("<HH", cabecalho, 6) == (w, h), "Cabeçalho da textura da gota inesperado")
    return bytes(cabecalho[:128]) + tx.embaralhar(bytes(idx), w, h) + pal


def com_floco(d, floco):
    import cd_anims  # noqa: F401  (registra o módulo spav)
    import spav
    b = spav.ler(d)
    tex = [e for e in b.entradas if e[0] == 0 and isinstance(e[2], spav.Bloco)]
    exigir(len(tex) == 1, "Pacote sem bloco de texturas")
    t = tex[0][2]
    if any(e[0] == FLOCO for e in t.entradas):
        return d
    flags = t.entradas[0][1]
    t.entradas.append([FLOCO, flags, floco, 0, len(floco)])
    t.ordem.append(len(t.entradas) - 1)
    t.mudou = True
    b.mudou = True
    novo = spav.escrever(b)
    import cd_texturas as tx
    achadas = {h: (p, n) for p, n, h in tx.achar_texturas(novo)}
    exigir(FLOCO in achadas and novo[achadas[FLOCO][0]:achadas[FLOCO][0] + len(floco)] == floco,
           "Floco não ficou no pacote")
    antes = {h: d[p:p + n] for p, n, h in tx.achar_texturas(d)}
    exigir(all(novo[achadas[h][0]:achadas[h][0] + len(v)] == v for h, v in antes.items()),
           "Texturas do pacote mudaram")
    return novo


def chamar(metodo, args):
    """rain:metodo(args...) no formato dos scripts (r9 = objeto, r10 = argumento, r0/r1/r6 de passagem)."""
    import cd_scripts as vm
    c = vm.instr(0x07, 9, 0, 0, GERENTE)
    for k, a in enumerate(args):
        c += vm.instr(0x05, 10 + k, 0, 0, a)
    return (c + vm.instr(0x07, 6, 0, 0, GERENTE) + vm.instr(0x17, 6, 0, 0, zlib.crc32(metodo.encode())) +
            vm.instr(0x20, 0, 9, 1 + len(args), 1))


def novo_tokd(d):
    import cd_scripts as vm
    _, funcs = vm.ler(d)
    defs = [x for x in funcs if x[1] == CHECKPOINT_LUTA]
    exigir(defs, "Função do checkpoint 12 da fase final não encontrada")
    p, h, npar, fim = defs[-1]
    corpo = d[p + 16:fim]
    neve = chamar("change", [REGISTRO]) + chamar("enable", []) + chamar("turnon", [])
    if corpo.endswith(neve):
        return d
    ops = vm.ops_de(corpo)
    exigir(npar == 0 and len(ops) == 3 and all(o[1] not in (0x1D, 0x1E, 0x1F) for o in ops),
           "Função do checkpoint 12 inesperada")
    saida = bytearray(d) + vm.registro(CHECKPOINT_LUTA, 0, corpo + neve)
    struct.pack_into("<I", saida, 4, struct.unpack_from("<I", d, 4)[0] + 1)
    _, funcs2 = vm.ler(bytes(saida))
    exigir(len(funcs2) == len(funcs) + 1 and funcs2[-1][1] == CHECKPOINT_LUTA, "l_tokd.ds inválido")
    return bytes(saida)


def saidas(f, indice, novos=None):
    """{caminho: arquivo novo}: rain.ddf, os dois pacotes com o floco e a l_tokd.ds."""
    import cd_texturas as tx
    novos = novos or {}

    def ler(nome):
        c = ra.caminho(nome)
        return novos.get(c) or ra.ler_arquivo(f, indice, nome)

    saida = {ra.caminho(CHUVA): novo_rain_ddf(ler(CHUVA))}
    pari = ler(PACOTES[0])
    gota = [(p, n) for p, n, h in tx.achar_texturas(pari) if h == TEXTURA_GOTA]
    exigir(len(gota) == 1, "Textura da gota não encontrada no g_pari.psp")
    floco = textura_floco(pari[gota[0][0]:gota[0][0] + 128])
    for nome in PACOTES:
        saida[ra.caminho(nome)] = com_floco(ler(nome), floco)
    saida[ra.caminho(FASE_FINAL)] = novo_tokd(ler(FASE_FINAL))
    return saida


def main():
    import cd_iso
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    with open(sys.argv[1], "rb") as f:
        indice = cd_iso.listar(f)
        novos = saidas(f, indice)
    for n, d in novos.items():
        print("%s %d bytes" % (n, len(d)))
    ra.gravar(Path(sys.argv[1]), Path(sys.argv[2]), indice, novos, ())
    print("ISO experimental: %s" % sys.argv[2])


if __name__ == "__main__":
    main()
