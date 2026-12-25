"""Protótipo local: Xbox 360 -> PSP, para a ISO PT-BR com o mod Gigante."""
import argparse
from collections import defaultdict, Counter
import os
from pathlib import Path
import shutil
import struct

import cd_iso
import cd_ps3 as pacote
import cd_reduzir
import cd_som
import cd_scripts as vm
import cd_texturas
import cd_xiso


# Pasta do PPSSPP (o EBOOT descriptografado fica em memstick/PSP/SYSTEM/DUMP, a fonte Roboto em assets): a da
# variável de ambiente CD_PPSSPP ou, sem ela, <pasta do usuário>/Desktop/Jogos/ppsspp_win.
PPSSPP = Path(os.environ.get("CD_PPSSPP") or Path.home() / "Desktop" / "Jogos" / "ppsspp_win")


def exigir(ok, motivo):
    if not ok:
        raise ValueError(motivo)


def banco(tipo, itens):
    """Tabela spav. Preserva as duas entradas de áudio com a mesma chave."""
    exp = {0: 7, 3: 7, 4: 7, 22: 5, 24: 5}[tipo]
    n = len(itens)
    cap = (n + 3) & ~3
    alinhamento = 1 << exp
    inicio = 64 + 4 * cap + 12 * n
    inicio += -inicio % alinhamento
    cab = bytearray(inicio)
    dados = bytearray()
    # O carregador nativo encontra FSB4 antes de FEV1 nos dados, mas na
    # tabela a ordem é inversa (as duas entradas têm o mesmo hash).
    offsets = {}
    for j in reversed(range(n)):
        offsets[j] = len(dados)
        dados.extend(itens[j][1])
        dados.extend(bytes(-len(dados) % alinhamento))
    i = 0
    for balde in range(cap):
        struct.pack_into("<I", cab, 64 + 4 * balde, i)
        for j, (chave, valor) in enumerate(itens):
            if chave % cap != balde:
                continue
            flags = 4 if tipo == 0 else 0
            struct.pack_into("<III", cab, 64 + 4 * cap + i * 12,
                             chave, len(valor) | flags << 24, offsets[j])
            i += 1
    struct.pack_into("<13I", cab, 0, 0x76617073, 0x10003, n, 0x40000 + exp,
                     len(dados), tipo, 0, inicio, cap, n, 32, 32 + 4 * cap, 12)
    return bytes(cab + dados)


def bloco_360(x, y):
    # Endereço Xenos em bytes, para 32 blocos BC1 por linha.
    macro = (y >> 5) << 10
    micro = (x & 7) + ((y & 6) << 2)
    off = macro + ((micro & ~1) << 4) + ((micro & 1) << 3)
    off += ((y & 8) << 6) + ((y & 1) << 4)
    return ((off & ~511) << 3) + ((off & 448) << 2) + (off & 63) + (
        (y & 16) << 7) + ((((y & 8) >> 2) + (x >> 3)) % 4 << 6)


def rgb565(c):
    return ((c >> 11) * 255 // 31, ((c >> 5) & 63) * 255 // 63, (c & 31) * 255 // 31)


def textura(src, referencia, chave):
    exigir(struct.unpack_from(">3H", src, 4) == (0x11c, 512, 1024), "Textura inesperada")
    # Mip 128x256: ainda não está no agrupamento de mips pequenos.
    mip = 128 + 512 * 1024 // 2 + 256 * 512 // 2
    def bloco(x, y):
        inicio = mip + bloco_360(x, y)
        return pacote.u16s(src[inicio:inicio+8])
    return reduzir_textura(bloco, referencia, chave)


def reduzir_textura(bloco, referencia, chave):
    """Imagem BC1 de 128x256 (bloco(x, y) = 8 bytes) -> textura PSP de 64x128 com paleta."""
    pixels = bytearray(64 * 128 * 4)
    for y in range(64):
        for x in range(32):
            a, b, bits = struct.unpack("<HHI", bloco(x, y))
            u, v = rgb565(a), rgb565(b)
            cores = [u, v]
            if a > b:
                cores += [tuple((k * i + (3-k) * j) // 3 for i, j in zip(u, v)) for k in (2, 1)]
            else:
                cores += [tuple((i+j)//2 for i, j in zip(u, v)), (0, 0, 0)]
            for dy in range(2):
                for dx in range(2):
                    pos = 4 * ((2*y+dy)*64 + 2*x+dx)
                    amostras = [cores[(bits >> (16*dy + 4*dx + k)) & 3] for k in (0, 2, 8, 10)]
                    pixels[pos:pos+4] = bytes(sum(c)//4 for c in zip(*amostras)) + b"\xff"
    cab = bytearray(referencia[:128])
    struct.pack_into("<I", cab, 44, chave)
    return bytes(cab) + cd_texturas.codificar(64, 128, pixels, 8, True, bytes(1024))


def tiras(triangulos, ossos):
    """Agrupa triângulos orientados em tiras com até seis ossos por lote."""
    vizinhos = defaultdict(list)
    for i, (a, b, c) in enumerate(triangulos):
        for x, y, z in ((a, b, c), (b, c, a), (c, a, b)):
            vizinhos[x, y].append((i, z))
    usados = set()
    lotes = []
    for i, tri in enumerate(triangulos):
        if i in usados:
            continue
        opcoes = []
        for j in range(3):
            tira = list(tri[j:] + tri[:j])
            grupo = {i}
            paleta = set().union(*(ossos[t] for t in tira))
            while True:
                x, y = tira[-2:]
                if len(tira) % 2:
                    x, y = y, x
                candidato = next(((k, z) for k, z in vizinhos[x, y]
                                  if k not in usados and k not in grupo and
                                  len(paleta | ossos[z]) <= 6), None)
                if candidato is None:
                    break
                k, z = candidato
                grupo.add(k)
                tira.append(z)
                paleta.update(ossos[z])
            opcoes.append((tira, grupo, paleta))
        tira, grupo, paleta = max(opcoes, key=lambda v: len(v[0]))
        usados.update(grupo)
        lote = next((v for v in lotes if len(v[0] | paleta) <= 6), None)
        if lote is None:
            lote = (set(), [])
            lotes.append(lote)
        lote[0].update(paleta)
        lote[1].append(tira)
    # Repete as pontas para unir tiras sem criar faces entre elas.
    saida = []
    for paleta, partes in lotes:
        seq = []
        for tira in partes:
            if seq:
                seq += [seq[-1], tira[0]]
                if len(seq) % 2:
                    seq.append(tira[0])
            seq.extend(tira)
        # Termina e começa em pares degenerados mesmo se o motor concatenar os lotes.
        seq = [seq[0], seq[0]] + seq + [seq[-1]] * (2 - len(seq) % 2)
        saida.append((sorted(paleta), seq))
    return saida


def faces(seq):
    for i in range(2, len(seq)):
        a, b, c = seq[i-2:i+1]
        if len({a, b, c}) == 3:
            yield (b, a, c) if i % 2 else (a, b, c)


def canonico(t):
    return min(t, t[1:] + t[:1], t[2:] + t[:2])


TRIANGULOS = 1700    # o modelo do Xbox tem 3332; os do PSP s?o bem mais leves


def modelo(malha, pele, base, tex):
    n, = struct.unpack_from(">I", malha, 4)
    exigir(n == 2178 and len(pele) == 80 + 52*n, "Malha de Rath desconhecida")
    v = list(struct.iter_unpack(">11f8B", pele[80:]))
    exigir(all(malha[480+44*i:504+44*i] == pele[80+52*i:104+52*i] for i in range(n)),
           "A ordem dos vértices e a dos pesos não coincidem")
    ni, = struct.unpack_from(">I", malha, 16)
    tris = list(struct.iter_unpack(">3H", malha[-2*ni:]))
    pesos = [{b: w for w, b in zip(r[11:15], r[15:]) if w} for r in v]
    exigir(all(p and max(p) < 51 and len(p) <= 2 for p in pesos), "Pesos inválidos")
    return empacotar(v, pesos, tris, base, tex, TRIANGULOS)


def empacotar(v, pesos, tris, base, tex, alvo):
    """Vértices (pos 0-2, textura 9-10), pesos por osso e triângulos -> descrição e vértices PSP."""
    n, originais = len(v), len(tris)
    tris = cd_reduzir.reduzir([r[:3] for r in v], tris, alvo)
    exigir(len(tris) <= originais and tris, "Redu??o da malha falhou")
    lotes = tiras(tris, [set(p) for p in pesos])
    exigir(Counter(canonico(t) for t in tris if len(set(t)) == 3) ==
           Counter(canonico(t) for t in faces([i for _, seq in lotes for i in seq])),
           "Faces divergentes")
    eixos = list(zip(*(r[:3] for r in v)))
    centro = [(min(a)+max(a))/2 for a in eixos]
    escala = [(max(a)-min(a))/2 for a in eixos]
    dados = bytearray(80)
    desc = bytearray(base[:184])
    desc[7] = 1
    struct.pack_into("<10f", desc, 20, 0, 0, 1, 1, *centro, *escala)
    struct.pack_into("<I4f", desc, 64, 36, *centro, sum(x*x for x in escala)**0.5)
    for j in range(3):
        struct.pack_into("<f", dados, 20*j, escala[j])
        struct.pack_into("<f", desc, 96+16*j, escala[j])
    struct.pack_into("<4f", dados, 48, *centro, 1)
    struct.pack_into("<3f", desc, 132, *centro)
    for paleta, seq in lotes:
        desc.extend(bytes(paleta).ljust(6, b"\xff") + struct.pack("<H", len(seq)))
        for i in seq:
            r = v[i]
            w = [round(128 * pesos[i].get(b, 0) / sum(pesos[i].values())) for b in paleta]
            w[0] += 128 - sum(w)
            xyz = [round(32767 * (r[j]-centro[j])/escala[j]) for j in range(3)]
            dados.extend(bytes(w).ljust(6, b"\0"))
            dados.extend(struct.pack("<2B3h", round(127*r[9]), round(127*r[10]), *xyz))
    total = (len(dados)-80)//14
    struct.pack_into("<H", desc, 4, total)
    struct.pack_into("<H", desc, 156, total)
    struct.pack_into("<I", desc, 164, len(lotes))
    struct.pack_into("<I", desc, 176, tex)
    struct.pack_into("<III", dados, 68, 11, total, total)
    print("Malha:", n, "vértices de origem,", len(tris), "triângulos,", len(lotes), "lotes,", total, "vértices PSP")
    return bytes(desc), bytes(dados)


RATH = vm.crc("rath")
TABELA = 0xe1003dc4
REGISTRO = 0x4b5b4447
VIRAR = 0xa4abaca7
GOLPES = 0xf2411d6e
MELHORIAS = 0x8ad6c479
ATALHO = vm.crc("cd_rath_atalho")
SINAL = vm.crc("cd_rath_sinal")
CONTINUAR = vm.crc("cd_rath_continuar")
FIM_VIRAR = vm.crc("cd_rath_fim_virar")
CORPO = 0x2bbbc7af      # registro do corpo do Rath no xbx.ddf
HM_CORPO = 0x010f22c4   # registro do Humungossauro, nos dois ddf
PASTA = "psp_game/usrdir/global/"


def malha_controle(p, x):
    """Isola a geometria: usa a pele de PSP com os índices do esqueleto de Rath."""
    antigo, dados = p[22][0]
    desc = bytearray(dict(p[4])[antigo])
    origem = p[12][0][1]
    destino = pacote.esqueleto(x[12][0][1])
    def ossos(b):
        return [struct.unpack_from("<BxH", b, 52 + 44*i)
                for i in range(struct.unpack_from("<H", b)[0])]
    pais = ossos(origem)
    indices = {osso: i for i, (_, osso) in enumerate(ossos(destino))}
    inicio = 148 + 36*desc[7]
    lotes = sum(struct.unpack_from("<I", desc, 164+36*i)[0] for i in range(desc[7]))
    exigir(inicio + 8*lotes == len(desc), "Lotes da malha de controle inválidos")
    total = 0
    for q in range(inicio, len(desc), 8):
        total += struct.unpack_from("<H", desc, q+6)[0]
        for j in range(q, q+6):
            i = desc[j]
            if i == 255:
                continue
            # Cauda e ossos exclusivos acompanham o ancestral comum mais próximo.
            while pais[i][1] not in indices:
                pai = pais[i][0]
                exigir(pai < i, "Hierarquia de ossos inválida")
                i = pai
            desc[j] = indices[pais[i][1]]
    exigir(80 + 14*total == len(dados), "Vértices de controle incompatíveis")
    return bytes(desc), dados


def sons(xbox, hm):
    """Bloco 24 do Rath (lista de eventos FEV e banco FSB), com o cabe?alho do PSP."""
    fev, fsb = xbox[0][1][32:], xbox[1][1][32:]
    exigir(fev[:4] == b"FEV1" and fsb[:4] == b"FSB4" and hm[1][1][32:36] == b"FSB4", "Sons inesperados")
    if shutil.which("ffmpeg"):
        cargas = [fev, cd_som.banco_psp(fsb, hm[1][1][32:])]
    else:
        print("AVISO: sem o ffmpeg, o Rath fica com os sons do Humungossauro.")
        return [(RATH, z[:20] + z[20:28].replace(struct.pack("<I", h), struct.pack("<I", RATH))
                 + z[28:]) for h, z in hm]
    saida = []
    for (h, modelo_psp), carga in zip(hm, cargas):
        cab = bytearray(modelo_psp[:32])
        struct.pack_into("<I", cab, 4, len(carga))
        cab[20:28] = cab[20:28].replace(struct.pack("<I", h), struct.pack("<I", RATH))
        saida.append((RATH, bytes(cab) + carga))
    return saida


def fechar(subs, hm):
    """Monta o pacote com os mesmos blocos e a mesma ordem da tabela externa do pacote nativo."""
    resultado = bytearray(pacote.montar(subs))
    w, registros = pacote.entradas(resultado, 0, "<")
    orig, ordem = pacote.entradas(hm, 0, "<")
    exigir(w[8] == orig[8] and len(registros) == len(ordem), "Tabela externa incompatível")
    local = {h: (t, q-w[7]) for h, t, q, _ in registros}
    for i, (h, _, _, _) in enumerate(ordem):
        struct.pack_into("<III", resultado, 32+w[11]+12*i, h, *local[h])
    return bytes(resultado)


def conferir_pacote(r, hm):
    # O jogo procura os pontos de encaixe pelo número e trava se faltar um.
    def encaixes(sk):
        return {sk[q+29] for q in range(12 + 44*struct.unpack_from("<H", sk)[0], len(sk)-31, 32)}
    exigir(encaixes(hm[12][0][1]) <= encaixes(r[12][0][1]), "Ponto de encaixe ausente no esqueleto")
    for _, cab in r[13]:
        indices = [struct.unpack_from("<I", cab, 80)[0]]
        indices.extend(i for i, in struct.iter_unpack("<I", cab[216:]))
        exigir(all(i == 0xffffffff or i < len(r[9]) for i in indices), "Trilha fora da tabela")


def montar_pacote(xbox, hm, ataques, personagem, controle=False):
    exigir(xbox[:4] == b"vaps" and hm[:4] == b"spav", "Plataformas incorretas")
    x = pacote.ler(xbox)
    p = pacote.ler(hm)
    raiz, pele = x[22][0]
    antigo = p[22][0][0]
    textura_id = 0x2af6d111
    exigir(raiz == 0x78fd2616 and antigo == 0xd766c92c, "Pacotes incompatíveis")
    pos = personagem.index(b"character_rath\0")
    exigir(struct.unpack_from("<I", personagem, pos+36)[0] == raiz and
           struct.pack("<I", x[12][0][0]) in personagem[pos+40:pos+120], "char.ddf incompatível")
    anims = dict(x[13])
    for golpe in struct.iter_unpack("<56I", ataques[4:]):
        exigir(golpe[8] in anims and (not golpe[9] or golpe[9] in anims), "Animação ausente")
    if controle:
        desc, dados = malha_controle(p, x)
    else:
        desc, dados = modelo(dict(x[4])[raiz], pele, dict(p[4])[antigo], textura_id)
    cor = textura(dict(x[0])[textura_id], dict(p[0])[0x2370b0d], textura_id)
    # Efeitos e sons provisórios nativos de PSP. Só a malha principal é portada.
    itens = {k: [(h, z) for h, z in p[k] if h != antigo] for k in (0, 3, 4)}
    itens[0].append((textura_id, cor))
    itens[3].append((raiz, struct.pack("<4I", 0xff0000, 0xffffffff, raiz, 0)))
    itens[4].append((raiz, desc))
    itens[22] = [(raiz, dados)]
    itens[24] = sons(x[24], p[24])
    subs = [(k, banco(k, registros)) for k, registros in itens.items()]
    subs += [(k, hm[q:q+n]) for k, q, n in pacote.subpacotes(hm, "<")[1] if k == 14]
    subs += [(k, pacote.converter_sub(xbox, q, n, k))
             for k, q, n in pacote.subpacotes(xbox, ">")[1] if k in pacote.MANTER]
    resultado = fechar(subs, hm)
    r = pacote.ler(resultado)
    exigir(len(r[13]) == 49 and len(r[9]) == 2969, "Animações incompletas")
    conferir_pacote(r, p)
    return resultado


def registros_ddf(d, e):
    """psp.ddf / xbx.ddf: assinatura e registros [id, tipo, plataforma, marcas, ptr, tamanho] + dados."""
    q, saida = 4, {}
    while q + 24 <= len(d):
        cab = struct.unpack_from(e + "6I", d, q)
        saida[cab[0]] = (cab, d[q+24:q+24+cab[5]])
        q += 24 + cab[5]
    exigir(q == len(d), "ddf com formato inesperado")
    return saida


def corpo_ddf(psp_ddf, xbx_ddf, anims, corpo=CORPO):
    """Acrescenta no psp.ddf o registro do Rath, que diz quais animacoes tocar ao levar golpe."""
    p, x = registros_ddf(psp_ddf, "<"), registros_ddf(xbx_ddf, ">")
    exigir(corpo not in p and corpo in x, "Registro do corpo inesperado no ddf")
    (cab, hm), (_, hm_x), (_, ra) = p[HM_CORPO], x[HM_CORPO], x[corpo]
    exigir(len(hm) == len(hm_x) == len(ra), "Registros de tamanhos diferentes")
    dados = bytearray()
    for j in range(0, len(ra), 4):
        v = ra[j:j+4]
        # textos (ex.: "head") ficam na mesma ordem nas duas versoes
        texto = hm[j:j+4] == hm_x[j:j+4] and v[0:1].isalpha()
        dados += v if texto else v[::-1]
    # tipo de reacao que so existe no Xbox -> o usado pelo PSP
    for j in range(0, len(dados), 4):
        if struct.unpack_from("<I", dados, j)[0] == 0xad193be4:
            struct.pack_into("<I", dados, j, 0xfefb62f6)
    reacoes = struct.unpack_from("<I", dados, 756)[0]
    exigir(0 < reacoes <= 9, "Tabela de reacoes inesperada")
    for k in range(reacoes):
        exigir(struct.unpack_from("<I", dados, 776 + 24*k)[0] in anims, "Reacao sem animacao no pacote")
    return psp_ddf + struct.pack("<6I", corpo, cab[1], cab[2], cab[3], cab[4], len(dados)) + dados


def acrescentar(d, novos):
    out = bytearray(d)
    struct.pack_into("<I", out, 4, struct.unpack_from("<I", d, 4)[0] + len(novos))
    for h, (corpo, n) in novos.items():
        out.extend(vm.registro(h, n, corpo))
    ops, fs = vm.ler(bytes(out))
    exigir(len(fs) == len(vm.ler(d)[1]) + len(novos) and fs[-1][3]+4 == len(out),
           "Script remontado inválido")
    return bytes(out)


def funcoes(d):
    return {h: (d[pos+16:fim], n) for pos, h, n, fim in vm.ler(d)[1]}


def plataforma(psp, xbx, ataques):
    x = funcoes(vm.trocar_ordem(xbx))
    p = funcoes(psp)
    exigir(p[REGISTRO] == (b"", 0) and VIRAR not in p, "Registro PSP não está vazio")
    ids = {g[0] for g in struct.iter_unpack("<56I", ataques[4:])}
    exigidos = {i[0] for _, op, _, i, _ in vm.ops_de(x[GOLPES][0]) if op == 5}
    exigir(ids == exigidos and len(ids) == 29, "Golpes diferentes dos do Xbox")
    corpo, n = p[TABELA]
    exigir(corpo.endswith(vm.instr(0x22, 1)) and vm.num(2, 18) not in corpo, "Tabela incompatível")
    # O salto da tabela já inicializada chega ao carregamento de r1 antes do retorno.
    tabela = corpo[:-4] + vm.num(2, 18) + vm.instr(0x19, 1, 2, 0, RATH) + corpo[-4:]
    novos = {TABELA: (tabela, n), REGISTRO: x[REGISTRO], MELHORIAS: x[MELHORIAS],
             0x0fa12932: x[0x0fa12932], GOLPES: x[GOLPES]}
    # O callback do mod libera o movimento ao final da transformação.
    virar = x[VIRAR][0]
    # Fim da transformação: o encerramento normal do jogo (como nos outros aliens) e depois o
    # do mod, que solta a trava.
    novos[FIM_VIRAR] = (b"".join(vm.chamar0(0x8b8035f5) + vm.chamar0(vm.F_GIG_CB)), 0)
    for a, b in [(0x8b8035f5, FIM_VIRAR), (0x6722b526, 0xd9ab274e), (0x098b0404, 0xb702966c)]:
        virar = virar.replace(struct.pack("<I", a), struct.pack("<I", b))
    # Um save de PSP ainda não tem o campo de melhorias do Rath.
    init = b"".join(vm.montar([vm.instr(7, 5, 0, 0, 0xe6db5005), vm.num(3, 18),
                               vm.instr(0x18, 5, 3, 4), ("se_nao", 4, "criar"),
                               ("vai", "fim"), ("rotulo", "criar"), *vm.chamar0(MELHORIAS),
                               vm.instr(0x17, 5, 4, 0, RATH), vm.instr(0x1a, 5, 3, 4),
                               ("rotulo", "fim")]))
    novos[VIRAR] = (init + vm.realocar(virar, len(init)//4), 0)
    return acrescentar(psp, novos)


def controles(d, diagnostico=False):
    f = funcoes(d)
    exigir(vm.F_GIG_ENTRAR in f and vm.F_GIG_PRONTO in f and
           struct.pack("<I", ATALHO) not in d, "É necessário o mod com Gigante e R + SELECT")
    entrada, n = f[vm.F_GIG_ENTRAR]
    prefixo = vm.instr(7, 6, 0, 0, vm.R_SEGURO) + vm.instr(8, 6, 0, 0, ATALHO)
    novos = {vm.F_GIG_ENTRAR: (prefixo + vm.realocar(entrada, 4), n)}
    if diagnostico:
        def escala(valor):
            return b"".join([
                vm.instr(7, 28, 0, 0, vm.crc("player")), vm.instr(7, 25, 0, 0, vm.crc("player")),
                vm.instr(0x17, 25, 3, 0, vm.crc("person")), vm.instr(0x20, 3, 28, 1, 20),
                vm.num(21, valor), vm.instr(0x17, 20, 22, 0, vm.crc("setscale")),
                vm.instr(6, 20, 26), vm.instr(6, 21, 27), vm.instr(0x20, 22, 26, 2, 23)])
        novos[SINAL] = (escala(1.8) + vm.instr(7, 8, 0, 0, CONTINUAR) +
                        vm.num(9, 3) + vm.num(10, 1) + vm.instr(7, 6, 0, 0, vm.crc("createtimer")) +
                        vm.instr(0x20, 6, 8, 3, 7), 1)
        novos[CONTINUAR] = (escala(1) + vm.instr(7, 8, 0, 0, vm.ALIEN_MOD) +
                            vm.instr(7, 6, 0, 0, vm.F_GIG_PRONTO) + vm.instr(0x20, 6, 8, 1, 7), 0)
    for h in vm.FUNCOES_MOD:
        if h not in f:
            continue
        corpo, n = f[h]
        variante = bytearray(corpo)
        for pos, op, (a, b, _), i, _ in vm.ops_de(corpo):
            if diagnostico and h == vm.F_GIG_MODELO and op == 7 and i[0] == vm.F_GIG_PRONTO:
                struct.pack_into("<I", variante, pos+4, SINAL)
            if op == 0x17 and i[0] == vm.crc("waybig") and b != 17:
                # r17 é a prévia do HUD do Ben, independente do atalho.
                struct.pack_into("<I", variante, pos+4, RATH)
            if h == vm.F_GIG_PRONTO and op == 7 and i[0] == vm.TRANSF_GIGANTE:
                struct.pack_into("<I", variante, pos+4, VIRAR)
                exigir(corpo[pos+8:pos+16] == vm.instr(0x20, 6, 8, 1, 7), "Callback inesperado")
                variante[pos+8:pos+16] = vm.instr(0x20, 6, 8, 0, 7)
            if h == vm.F_GIG_PRONTO and corpo[pos:pos+8] == vm.num(21, 1.6):
                variante[pos:pos+8] = vm.num(21, 1.2)
        if variante == corpo:
            continue
        # Executa a cópia do Rath só quando o R estava pressionado na entrada.
        alvo = 3 + len(corpo)//4 + 1
        teste = vm.instr(7, 30, 0, 0, ATALHO) + vm.instr(0x1f, 30, alvo & 255, alvo >> 8)
        novos[h] = (teste + vm.realocar(variante, 3) + vm.RETORNA + vm.realocar(corpo, alvo), n)
    exigir(vm.F_GIG_CARREGAR in novos and vm.F_GIG_PRONTO in novos and
           struct.pack("<I", vm.R_SEGURO) in f[vm.F_RODA][0], "Atalho incompatível")
    return acrescentar(d, novos)


def caminho(nome):
    """Nomes são relativos à pasta global, exceto os caminhos completos."""
    return nome if nome.startswith("psp_game/") else PASTA + nome


def ler_arquivo(f, indice, nome):
    _, lba, n = indice[caminho(nome)]
    f.seek(lba * 2048)
    return f.read(n)


def inserir_registro(f, indice, nome="g_ra.psp"):
    """Insere um pacote novo em ordem, usando somente a folga da pasta global."""
    setor = 2048
    inicio = indice[PASTA + "g_hm.psp"][0] // setor * setor
    f.seek(inicio)
    cab = f.read(48)
    tamanho = struct.unpack_from("<I", cab, 10)[0]
    exigir(cab[33] == 0 and struct.unpack_from("<I", cab, 2)[0]*setor == inicio
           and tamanho == 3*setor, "Diretório global diferente da edição suportada")
    f.seek(inicio)
    buf = f.read(tamanho)
    novo = bytearray(tamanho)
    pos = destino = 0
    registros = []
    while pos < tamanho:
        n = buf[pos]
        if not n:
            pos += setor - pos % setor
            continue
        reg = buf[pos:pos+n]
        if reg[33:33+reg[32]] == b"g_hm.psp":
            modelo_reg = reg
        registros.append(reg)
        pos += n
    novo_nome = nome.encode()
    exigir(len(novo_nome) == len(b"g_hm.psp"), "Nome de pacote deve ter o tamanho de g_hm.psp")
    nomes = [reg[33:33+reg[32]] for reg in registros]
    onde = next(i for i, x in enumerate(nomes) if x.startswith(b"g_") and x > novo_nome)
    registros.insert(onde, modelo_reg[:33] + novo_nome + modelo_reg[41:])
    for reg in registros:
        if destino % setor + len(reg) > setor:
            destino += setor - destino % setor
        exigir(destino + len(reg) <= tamanho, "Sem espaço no diretório")
        novo[destino:destino+len(reg)] = reg
        destino += len(reg)
    f.seek(inicio)
    f.write(novo)
    atual = cd_iso.listar(f)
    exigir(set(atual) == set(indice) | {PASTA+nome} and
           all(atual[k][1:] == v[1:] for k, v in indice.items()), "Falha ao inserir o pacote")
    return atual


def gerar(xbox, psp, destino, diagnostico=False, controle=False):
    disco = cd_xiso.Disco(xbox)
    try:
        arquivos = {c.lower(): (s, n) for c, s, n in disco.arquivos()}
        def ler_x(c):
            s, n = arquivos["global/" + c]
            return disco.ler(s, 0, n)
        ra = ler_x("g_ra.xbx")
        xds = ler_x("scripts/gld_xbx.ds")
        xddf = ler_x("scripts/xbx.ddf")
    finally:
        disco.f.close()
    with psp.open("rb") as f:
        indice = cd_iso.listar(f)
        exigir(PASTA+"g_ra.psp" not in indice, "Use a ISO PT-BR de entrada, sem Rath")
        def ler_p(nome):
            return ler_arquivo(f, indice, nome)
        golpes = ler_p("scripts/atk_ra.ddf")
        saidas = {
            "scripts/gld_psp.ds": plataforma(ler_p("scripts/gld_psp.ds"), xds, golpes),
            "scripts/globals.ds": controles(ler_p("scripts/globals.ds"), diagnostico or controle),
            "g_ra.psp": montar_pacote(ra, ler_p("g_hm.psp"), golpes, ler_p("scripts/char.ddf"), controle),
        }
        anims = dict(pacote.ler(saidas["g_ra.psp"])[13])
        saidas["scripts/psp.ddf"] = corpo_ddf(ler_p("scripts/psp.ddf"), xddf, anims)
    gravar(psp, destino, indice, saidas)


def gravar(psp, destino, indice, saidas, novos=("g_ra.psp",)):
    """Copia a ISO, cria os pacotes novos na pasta global e grava os arquivos no fim."""
    with destino.open("xb+") as out:
        with psp.open("rb") as origem:
            shutil.copyfileobj(origem, out, 4 << 20)
        atual = indice
        for nome in novos:
            atual = inserir_registro(out, atual, nome)
        for nome, dados in saidas.items():
            pos = atual[caminho(nome)][0]
            fim = out.seek(0, 2)
            exigir(fim % 2048 == 0, "ISO desalinhada")
            out.write(dados)
            out.write(bytes(-len(dados) % 2048))
            cd_iso.escrever_u32_ambos(out, pos+2, fim//2048)
            cd_iso.escrever_u32_ambos(out, pos+10, len(dados))
        cd_iso.escrever_u32_ambos(out, 16*2048+80, out.seek(0, 2)//2048)
        novo = cd_iso.listar(out)
        for nome, dados in saidas.items():
            exigir(ler_arquivo(out, novo, nome) == dados, "Erro de leitura: " + nome)
            print(nome, len(dados), "bytes")
    print("ISO experimental:", destino)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnostico", action="store_true", help="Ben cresce por 3 s após o carregamento")
    parser.add_argument("--controle", action="store_true", help="Diagnóstico com a malha do Humungossauro do PSP")
    for arg in ("xbox", "psp", "destino"):
        parser.add_argument(arg, type=Path)
    gerar(**vars(parser.parse_args()))
