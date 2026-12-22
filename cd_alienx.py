"""Especial do Alien X: Ben + segurar R + baixo toca o vídeo do Alien X (do final do Vilgax
Attacks), só com os trechos em que ele aparece.

Uso: python cd_alienx.py vilgax.iso jogo_com_mod.iso saida.iso [--eliminar]

Com --eliminar, os capangas somem ao fim do vídeo, mas a onda de inimigos do Vulkanus (em Roma)
não termina. Por isso vem desligado.
"""
import argparse
from pathlib import Path
import shutil
import struct

import cd_iso
import cd_rath as ra
import cd_scripts as vm

FILME = "fmv/l_belr/l_07_d.pmf"
# trechos (segundos do vídeo original) só com o Alien X: surgindo, e o gesto com o redemoinho
TRECHOS = ((101.0, 106.0), (113.0, 116.25))
NOVO = "alienx.pmf"
PASTA_FMV = "psp_game/usrdir/fmv/"
exigir = ra.exigir

PLAYMOVIE = vm.crc("playmovie")       # função do jogo: playmovie(caminho, nome_do_callback)
EM_CURSO = vm.crc("cd_alienx_em_curso")
ACABOU = vm.crc("cd_alienx_acabou")
VERIFICA = vm.crc("cd_alienx_verifica")
ELIMINA = vm.crc("cd_alienx_elimina")
LISTA = vm.crc("cd_alienx_capangas")     # capangas nascidos na fase
TOTAL = vm.crc("cd_alienx_total")
BARRA_DO_CHEFE = 0xfb9cbbee             # barra de vida na tela: não eliminar ninguém (a luta trava)
FIM_DE_FASE = 0x05d2b8d0                 # global_mission_destroy: esquece a lista
BOTAO_R, BOTAO_BAIXO = 0x643ccfe7, 0xeebfc3e9
CAPANGAS = ("pickaxeminion", "pickaxemelee", "criminalalien_melee", "criminalalien_sniper",
            "criminalalien_lieutenant", "orfbeast", "havocbeast", "reds_lieutenant", "reds_elite",
            "reds_grunt", "reds_sniper", "reds_melee", "reds_ranged", "spartan_ranged",
            "spartan_melee", "terracotta_lieutenant", "terracotta_melee", "terracotta_ranged",
            "terracotta_elite", "samurai", "fknight", "fknight_ranged", "fknight_sniper", "fninja",
            "fninja_ranged")


# ---------- vídeo ----------

# Um PSMF é uma sequência de pacotes de 2048 bytes, cada um só de imagem ou só de som.
# O som (quadros ATRAC3+) vem atrasado no arquivo em relação à imagem, e um quadro pode
# continuar no pacote seguinte. Por isso o corte junta os pacotes de imagem dos trechos e
# monta os pacotes de som de novo, na mesma disposição dos vídeos originais.

INICIO_IMAGEM = 90000       # PTS do primeiro quadro nos vídeos originais
INICIO_SOM = 85069          # PTS do primeiro som
INICIO_SCR = 30147          # relógio do primeiro pacote
QUADRO_SOM = 4180           # duração de um quadro de som (2048 amostras a 44,1 kHz)
ATRASO_SOM = 75000          # quanto a imagem anda antes de o som de um instante aparecer
CARGA_SOM = 2016            # bytes de som por pacote


def ler_relogio(b):
    return (b[0] >> 1 & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | b[4] >> 1


def relogio(prefixo, v):
    """PTS/DTS de 5 bytes."""
    return bytes((prefixo << 4 | (v >> 30 & 7) << 1 | 1, v >> 22 & 255, (v >> 15 & 127) << 1 | 1,
                  v >> 7 & 255, (v & 127) << 1 | 1))


def ler_scr(pk):
    v = int.from_bytes(pk[4:10], "big")
    return (v >> 43 & 7) << 30 | (v >> 27 & 0x7fff) << 15 | (v >> 11 & 0x7fff)


def por_scr(pk, base):
    v = int.from_bytes(pk[4:10], "big")
    v = (v & ~((7 << 43) | (0x7fff << 27) | (0x7fff << 11))
         | (base >> 30 & 7) << 43 | (base >> 15 & 0x7fff) << 27 | (base & 0x7fff) << 11)
    pk[4:10] = v.to_bytes(6, "big")


def pes(pk):
    """(posição, fluxo, tamanho) de cada bloco dentro de um pacote."""
    q = 14 + (pk[13] & 7)
    while q + 6 <= len(pk) and pk[q:q+3] == b"\0\0\1":
        tam = struct.unpack_from(">H", pk, q+4)[0]
        yield q, pk[q+3], tam
        q += 6 + tam


def quadros_de_som(pacotes):
    """[(PTS, bytes)] de todos os quadros ATRAC3+ do vídeo."""
    fluxo, marcas = bytearray(), []
    for pk in pacotes:
        for q, sid, tam in pes(pk):
            if sid != 0xbd:
                continue
            dados = q + 9 + pk[q+8]
            primeiro, = struct.unpack_from(">H", pk, dados+2)
            if pk[q+7] & 0x80:
                marcas.append((len(fluxo) + primeiro, ler_relogio(pk[q+9:q+14])))
            fluxo += pk[dados+4:q+6+tam]
    quadros, pos, pts, k = [], marcas[0][0], marcas[0][1], 0
    while pos + 8 <= len(fluxo):
        exigir(fluxo[pos:pos+2] == b"\x0f\xd0", "Quadro de som inesperado")
        tam = ((fluxo[pos+2] << 8 | fluxo[pos+3]) & 0x3ff) * 8 + 16
        while k < len(marcas) and marcas[k][0] <= pos:
            if marcas[k][0] == pos:
                pts = marcas[k][1]
            k += 1
        quadros.append((pts, bytes(fluxo[pos:pos+tam])))
        pos, pts = pos + tam, pts + QUADRO_SOM
    return quadros


def pacotes_de_som(modelo, quadros):
    """Monta [(PTS, pacote)] a partir dos quadros."""
    fluxo, inicios = bytearray(), []
    for n, (_, q) in enumerate(quadros):
        inicios.append((len(fluxo), INICIO_SOM + n * QUADRO_SOM))
        fluxo += q
    saida, pos, pts_anterior = [], 0, INICIO_SOM
    while pos < len(fluxo):
        extra = b"\x1e\x60\x04" if not saida else b""           # tamanho do buffer (1º pacote)
        carga = CARGA_SOM - len(extra)
        aqui = next(((p - pos, v) for p, v in inicios if pos <= p < pos + carga), (0, pts_anterior))
        pedaco = bytes(fluxo[pos:pos+carga])
        corpo = (bytes((0x81, 0x81 if extra else 0x80, 5 + len(extra))) + relogio(2, aqui[1]) + extra
                 + b"\0\0" + struct.pack(">H", aqui[0]) + pedaco)
        pk = bytearray(modelo[:14]) + b"\0\0\1\xbd" + struct.pack(">H", len(corpo)) + corpo
        sobra = 2048 - len(pk)
        if sobra >= 6:
            pk += b"\0\0\1\xbe" + struct.pack(">H", sobra - 6) + b"\xff" * (sobra - 6)
        pk += b"\xff" * (2048 - len(pk))
        saida.append((aqui[1], pk))
        pos, pts_anterior = pos + carga, aqui[1]
    return saida


def cortar(pmf, trechos):
    """Junta trechos de um PSMF, cada um começando e terminando num quadro-chave."""
    exigir(pmf[:8] == b"PSMF0015", "Vídeo em formato inesperado")
    dados, = struct.unpack_from(">I", pmf, 8)
    mapa, n = struct.unpack_from(">II", pmf, 0x86)
    entradas = [struct.unpack_from(">BBII", pmf, mapa + 10*k) for k in range(n)]
    pacotes = [bytearray(pmf[p:p+2048]) for p in range(dados, len(pmf), 2048)]
    perto = lambda s: min(range(n), key=lambda k: abs(entradas[k][2] - INICIO_IMAGEM - s*90000))

    imagem, chaves, sons, duracao = [], [], [], 0
    todos = quadros_de_som(pacotes)
    for inicio, fim in trechos:
        a, b = perto(inicio), perto(fim)
        pts_a, pts_b = entradas[a][2], entradas[b][2]
        soma = INICIO_IMAGEM + duracao - pts_a
        for i in range(entradas[a][3], entradas[b][3]):
            pk = bytearray(pacotes[i])
            blocos = list(pes(pk))
            if any(sid == 0xbd for _, sid, _ in blocos):
                continue
            for q, sid, _ in blocos:
                if sid == 0xe0 and pk[q+7] & 0x80:
                    com_dts = pk[q+7] & 0x40
                    pk[q+9:q+14] = relogio(3 if com_dts else 2, ler_relogio(pk[q+9:q+14]) + soma)
                    if com_dts:
                        pk[q+14:q+19] = relogio(1, ler_relogio(pk[q+14:q+19]) + soma)
            for k in range(a, b):
                if entradas[k][3] == i:
                    chaves.append((len(imagem), entradas[k][0], entradas[k][1], entradas[k][2] + soma))
            imagem.append((ler_scr(pk) + soma, pk))
        folga = INICIO_IMAGEM - INICIO_SOM
        sons += [q for q in todos if pts_a - folga <= q[0] < pts_b - folga]
        duracao += pts_b - pts_a

    som = pacotes_de_som(next(p for p in pacotes if any(s == 0xbd for _, s, _ in pes(p))), sons)
    # intercala: dois pacotes de som logo no começo, os outros atrasados como nos originais
    saida, nova_posicao, visto, proximo = [], {}, INICIO_IMAGEM, 0
    for k, (scr_, pk) in enumerate(imagem):
        for q, sid, _ in pes(pk):
            if sid == 0xe0 and pk[q+7] & 0x80:
                visto = ler_relogio(pk[q+9:q+14])
        while k and proximo < len(som) and (proximo < 2 or visto >= som[proximo][0] + ATRASO_SOM):
            saida.append((None, som[proximo][1]))
            proximo += 1
        nova_posicao[k] = len(saida)
        saida.append((scr_, pk))
    saida += [(None, pk) for _, pk in som[proximo:]]

    anterior = INICIO_SCR - 147
    for scr_, pk in saida:                                   # o relógio só anda para a frente
        anterior = max(anterior + 49, scr_) if scr_ is not None else anterior + 147
        if scr_ is not None and len(saida) and anterior < INICIO_SCR:
            anterior = INICIO_SCR
        por_scr(pk, anterior)
    corpo = b"".join(bytes(pk) for _, pk in saida)

    cab = bytearray(pmf[:dados])
    struct.pack_into(">I", cab, 12, len(corpo))
    final_antigo = bytes(cab[0x5a:0x60])
    cab[:mapa] = cab[:mapa].replace(final_antigo, (INICIO_IMAGEM + duracao).to_bytes(6, "big"))
    novo_mapa = b"".join(struct.pack(">BBII", x, y, v, nova_posicao[k]) for k, x, y, v in chaves)
    struct.pack_into(">I", cab, 0x8a, len(chaves))
    cab[mapa:mapa + 10*n] = novo_mapa.ljust(10*n, b"\0")
    return bytes(cab) + corpo


# ---------- scripts ----------

def g(r, h):
    return vm.instr(0x07, r, 0, 0, h)


def s(r, h):
    return vm.instr(0x08, r, 0, 0, h)


def embrulhar(funcoes, h, antes, marca):
    """Nova função com o mesmo nome: faz "antes" e chama a original (guardada com outro nome)."""
    corpo, npar = funcoes[h]
    copia = vm.crc("cd_ax_%s_%08x" % (marca, h))
    chama = [g(6, copia), vm.instr(0x06, 0, 8, 0), vm.instr(0x20, 6, 8, npar, 7), vm.RETORNA]
    return {copia: (corpo, npar), h: (b"".join(vm.montar([*antes, *chama])), npar)}


def nascimentos(arquivo, marca):
    """As funções de nascimento de capangas deste script passam a anotar quem nasceu."""
    f = ra.funcoes(arquivo)
    tipos = {vm.crc(n) for n in CAPANGAS}
    anota = [
        g(20, LISTA), ("se_nao", 20, "nova"), ("vai", "tem"), ("rotulo", "nova"),
        vm.instr(0x16, 20), s(20, LISTA), vm.instr(0x01, 21), s(21, TOTAL), ("rotulo", "tem"),
        g(21, TOTAL), ("se_nao", 21, "zero"), ("vai", "soma"), ("rotulo", "zero"), vm.num(21, 0),
        ("rotulo", "soma"), vm.num(22, 1), vm.instr(0x0a, 21, 22, 21), s(21, TOTAL),
        vm.instr(0x1a, 20, 21, 0),                           # lista[total] = o capanga
    ]
    novos = {}
    for h, (corpo, npar) in f.items():
        ops = vm.ops_de(corpo)
        if (npar == 1 and any(o[1] == 0x17 and o[3] == (vm.crc("settype"),) for o in ops)
                and any(o[1] == 0x05 and o[3] and o[3][0] in tipos for o in ops)):
            novos.update(embrulhar(f, h, anota, marca))
    exigir(novos, "Nenhum capanga em " + marca)
    return novos


def eliminar():
    """Elimina os capangas anotados que ainda existem e esvazia a lista."""
    def atual(r):                                             # r = lista[i]
        return [g(4, LISTA), vm.instr(0x18, 4, 1, r)]
    return [
        g(1, TOTAL), ("se_nao", 1, "fim"), g(4, LISTA), ("se_nao", 4, "fim"),
        ("rotulo", "laco"), vm.num(2, 0), vm.instr(0x13, 1, 2, 3), ("se_nao", 3, "fim"),
        *atual(11), ("se_nao", 11, "proximo"),
        g(8, vm.crc("iscreated")), vm.instr(0x20, 8, 11, 1, 2), ("se_nao", 2, "proximo"),
        *atual(11), vm.instr(0x17, 11, 5, 0, vm.crc("person")), *atual(11),
        vm.instr(0x20, 5, 11, 1, 6),                          # r6 = person
        vm.instr(0x06, 6, 11, 0), vm.instr(0x17, 6, 7, 0, vm.crc("isdead")),
        vm.instr(0x20, 7, 11, 1, 9), ("se_nao", 9, "vivo"), ("vai", "proximo"), ("rotulo", "vivo"),
        vm.instr(0x06, 6, 11, 0), vm.instr(0x17, 6, 7, 0, vm.crc("kill")),
        vm.instr(0x20, 7, 11, 1, 9),
        ("rotulo", "proximo"), vm.num(2, 1), vm.instr(0x0b, 1, 2, 1), ("vai", "laco"),
        ("rotulo", "fim"), vm.instr(0x01, 6), s(6, LISTA), s(6, TOTAL), vm.RETORNA,
    ]


def scripts(globais, elimina=True):
    f = ra.funcoes(globais)
    exigir(FIM_DE_FASE in f and PLAYMOVIE in f and EM_CURSO not in f, "globals.ds inesperado")
    solta = [vm.instr(0x01, 6), s(6, EM_CURSO), s(6, vm.TRAVA_INPUT), s(6, vm.TRAVA_MOD)]
    relogio_ = lambda seg: [g(8, VERIFICA), vm.num(9, seg), vm.num(10, 1),
                            g(6, vm.crc("createtimer")), vm.instr(0x20, 6, 8, 3, 7)]
    novos = nascimentos(globais, "global")
    novos.update(embrulhar(f, FIM_DE_FASE,
                           [vm.instr(0x01, 6), s(6, LISTA), s(6, TOTAL), s(6, EM_CURSO)], "fase"))
    # o vídeo acabou (avisado pelo jogo ou percebido pelo relógio): elimina uma vez só
    novos[ACABOU] = (b"".join(vm.montar([
        g(1, EM_CURSO), ("se_nao", 1, "nada"), *solta,
        g(1, BARRA_DO_CHEFE), ("se_nao", 1, "sem_chefe"), ("vai", "nada"), ("rotulo", "sem_chefe"),
        *eliminar(),
        ("rotulo", "nada"), vm.RETORNA])), 0)
    novos[ELIMINA] = (b"".join(vm.montar(eliminar())), 0)
    novos[VERIFICA] = (b"".join(vm.montar([
        g(1, EM_CURSO), ("se_nao", 1, "fim"),
        g(28, vm.crc("overlay")), g(25, vm.crc("overlay")),
        vm.instr(0x17, 25, 3, 0, vm.crc("ismovieplaying")), vm.instr(0x20, 3, 28, 1, 20),
        ("se_nao", 20, "parou"), *relogio_(1), vm.RETORNA,
        ("rotulo", "parou"), g(6, ACABOU), vm.instr(0x20, 6, 8, 0, 7),
        ("rotulo", "fim"), vm.RETORNA])), 0)
    corpo, n = f[vm.H_UPD]
    nao = lambda r: ("se_nao", r, "normal")
    sim = lambda r, k: [("se_nao", r, k), ("vai", "normal"), ("rotulo", k)]     # sai se r for verdade
    prefixo = b"".join(vm.montar([
        nao(0), vm.instr(0x17, 0, 20, 0, BOTAO_R), nao(20),
        vm.instr(0x17, 0, 20, 0, BOTAO_BAIXO), nao(20),
        g(20, EM_CURSO), *sim(20, "a"), g(20, vm.TRAVA_INPUT), *sim(20, "b"),
        g(20, vm.TRANSF_EM_CURSO), *sim(20, "c"), g(20, vm.MORTO), *sim(20, "d"),
        g(28, vm.crc("cutscene")), g(25, vm.crc("cutscene")),
        vm.instr(0x17, 25, 3, 0, vm.crc("isplaying")), vm.instr(0x20, 3, 28, 1, 20), *sim(20, "e"),
        g(20, vm.TABELA_ALIENS), vm.instr(0x20, 20, 21, 0, 22), vm.instr(0x17, 22, 21, 0, vm.crc("ben")),
        g(20, vm.crc("gcurrentcharacter")), vm.instr(0x10, 20, 21, 23), nao(23),
        vm.instr(0x02, 6, 1, 0), s(6, EM_CURSO), s(6, vm.TRAVA_INPUT), s(6, vm.TRAVA_MOD),
        *relogio_(3),
        g(20, BARRA_DO_CHEFE), ("se_nao", 20, "sem_chefe"), ("vai", "video"), ("rotulo", "sem_chefe"),
        g(6, ELIMINA), vm.instr(0x20, 6, 8, 0, 7),           # elimina já no aperto do botão
        ("rotulo", "video"),
        g(24, PLAYMOVIE), vm.texto(25, "fmv/" + NOVO[:-4]),
        vm.instr(0x05, 26, 0, 0, ACABOU), vm.instr(0x20, 24, 25, 2, 27),
        vm.RETORNA,
        ("rotulo", "normal"),
    ]))
    novos[vm.H_UPD] = (prefixo + vm.realocar(corpo, len(prefixo) // 4), n)
    if not elimina:                 # só o vídeo: nada de anotar nem eliminar capangas
        novos = {h: v for h, v in novos.items() if h in (VERIFICA, vm.H_UPD)}
        novos[ACABOU] = (b"".join(solta) + vm.RETORNA, 0)
        chamada = g(6, ELIMINA) + vm.instr(0x20, 6, 8, 0, 7)
        corpo_upd, n = novos[vm.H_UPD]
        exigir(corpo_upd.count(chamada) == 1, "Comando inesperado")
        novos[vm.H_UPD] = (corpo_upd.replace(chamada, vm.NOP * (len(chamada) // 4)), n)
    return ra.acrescentar(globais, novos)


FASES = ("l_mili", "l_pari", "l_romd")    # fases que redefinem capangas


# ---------- ISO ----------

def inserir_filme(f):
    """Cria fmv/alienx.pmf (em ordem) usando a folga do diretório fmv."""
    indice = cd_iso.listar(f)
    inicio = indice[PASTA_FMV + "bonus.pmf"][0] // 2048 * 2048
    f.seek(inicio)
    cab = f.read(48)
    tamanho = struct.unpack_from("<I", cab, 10)[0]
    f.seek(inicio)
    buf = f.read(tamanho)
    registros, pos = [], 0
    while pos < tamanho:
        n = buf[pos]
        if not n:
            pos += 2048 - pos % 2048
            continue
        registros.append(buf[pos:pos+n])
        pos += n
    modelo = next(r for r in registros if r[33:33+r[32]] == b"bonus.pmf")
    nome = NOVO.encode()
    resto = modelo[33 + 9:]                                   # "bonus.pmf" tem tamanho ímpar
    reg = bytearray(modelo[:33] + nome + bytes(1 - len(nome) % 2) + resto)
    reg[0], reg[32] = len(reg), len(nome)
    onde = next(k for k, r in enumerate(registros) if k >= 2 and r[33:33+r[32]] > nome)
    registros.insert(onde, bytes(reg))
    novo, destino = bytearray(tamanho), 0
    for r in registros:
        if destino % 2048 + len(r) > 2048:
            destino += 2048 - destino % 2048
        exigir(destino + len(r) <= tamanho, "Sem espaço no diretório fmv")
        novo[destino:destino+len(r)] = r
        destino += len(r)
    f.seek(inicio)
    f.write(novo)
    atual = cd_iso.listar(f)
    exigir(set(atual) == set(indice) | {PASTA_FMV + NOVO} and
           all(atual[k][1:] == v[1:] for k, v in indice.items()), "Falha ao criar o vídeo")
    return atual


def gerar(vilgax, entrada, destino, eliminar=False):
    with vilgax.open("rb") as f:
        indice = cd_iso.listar(f)
        _, setor, tam = indice["psp_game/usrdir/" + FILME]
        f.seek(setor * 2048)
        video = cortar(f.read(tam), TRECHOS)
    with entrada.open("rb") as f:
        indice = cd_iso.listar(f)
        exigir(PASTA_FMV + NOVO not in indice, "Esta ISO já tem o Alien X")
        saidas = {"scripts/globals.ds": scripts(ra.ler_arquivo(f, indice, "scripts/globals.ds"), eliminar),
                  PASTA_FMV + NOVO: video}
        for fase in FASES if eliminar else ():
            nome = "psp_game/usrdir/%s/scripts/%s.ds" % (fase, fase)
            d = ra.ler_arquivo(f, indice, nome)
            saidas[nome] = ra.acrescentar(d, nascimentos(d, fase))
    with destino.open("xb+") as out:
        with entrada.open("rb") as origem:
            shutil.copyfileobj(origem, out, 4 << 20)
        inserir_filme(out)
        for nome, dados in saidas.items():
            atual = cd_iso.listar(out)
            pos = atual[ra.caminho(nome)][0]
            fim = out.seek(0, 2)
            exigir(fim % 2048 == 0, "ISO desalinhada")
            out.write(dados + bytes(-len(dados) % 2048))
            cd_iso.escrever_u32_ambos(out, pos+2, fim//2048)
            cd_iso.escrever_u32_ambos(out, pos+10, len(dados))
        cd_iso.escrever_u32_ambos(out, 16*2048+80, out.seek(0, 2)//2048)
        novo = cd_iso.listar(out)
        for nome, dados in saidas.items():
            exigir(ra.ler_arquivo(out, novo, nome) == dados, "Erro de leitura: " + nome)
            print(nome, len(dados), "bytes")
    print("ISO:", destino)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("vilgax", "entrada", "destino"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--eliminar", action="store_true",
                        help="elimina os capangas (a onda do Vulkanus deixa de terminar)")
    gerar(**vars(parser.parse_args()))
