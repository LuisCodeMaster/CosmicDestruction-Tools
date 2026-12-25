"""Aliens do Omniverse como formas próprias (20 a 25), sem substituir ninguém, escolhidos na tela do jogo.

Uso: python cd_formas_novas.py pasta_omniverse1 base.iso traduzida.iso saida.iso

base.iso: ISO com o mod, o Rath e o Quatro Braços (cd_quatro.py --slots) e os 10 aliens originais
          (por exemplo a "Chama, XLR8, Rath e Quatro Bracos (completa, XLR8 rapido)").
traduzida.iso: de onde vem o texto em português (por exemplo a V11).

Para cada alien novo (veja cd_omni_alien.ALIENS: personagem do Omniverse e alien do Cosmic de base):
  - pacote próprio g_xx.psp = pacote do alien-base com a malha e a textura do Omniverse e a malha com
    outro código (o alien-base pode estar na roda ao mesmo tempo);
  - definição de personagem nova no char.ddf (cópia da do alien-base, com nome e malha novos);
  - forma nova na tabela de aliens (gld_psp.ds) e cadastro em gformdata copiado do alien-base
    (golpes, transformação, melhorias e especiais do alien-base; pacote, personagem e nome novos);
  - função de transformação clonada (a original grava "o personagem atual é o alien-base");
  - figura (64x64) e holograma (128x128) próprios na tela de escolha, desenhados do modelo (cd_figuras) e
    acrescentados aos gtex_s.psp (global e cópias das fases); ícone (32x32) da roda da fase no global.psp;
  - sem Ultimate (o do alien-base travava a fase ao carregar).
Também tira as falas de tutorial e de dica das fases (cd_sem_tutorial), a menos que se peça --com-tutorial.
O jogo trata toda forma acima de 10 como Ultimate: a regra que o cd_slots criou para o Rath e o Quatro
Braços (formas 18 e 19 = aliens comuns) passa a valer também para as novas. A tela de escolha dos aliens
(cd_tela_aliens) recebe as formas 18 a 25. Ficam de fora as habilidades de exploração específicas do
alien-base (o jogo as liga pelo campo dele na tabela); o combate é o do alien-base.
"""
import argparse
import struct
import zlib
from pathlib import Path

import cd_chama
import cd_cipo
import cd_figuras
import cd_iso
import cd_omni_alien as oa
import cd_sem_tutorial
import cd_rath as ra
import cd_scripts as vm
import cd_slots
import cd_tela_aliens
import cd_textos_aliens

exigir = ra.exigir
crc = vm.crc
CADASTROS = 0xBA0E7CA4          # função do globals.ds que cadastra os 10 aliens
CAMPO_PERSONAGEM = 0x937AB034
CAMPO_ARQUIVO = vm.crc("characterfile")
CAMPO_VIRAR = 0x89D9800B
# Era tido como "nome", mas a tela usa este código como TEXTURA (a figura do alien: 0xa95e2870 a carrega
# sob demanda). Um código que não é de uma textura existente faz a tela de escolha travar esperando a imagem
# (testes A, C, E, G, H, I). Por isso a figura nova tem de estar nos gtex_s.psp.
CAMPO_NOME = 0x1F380178
CAMPO_HOLOGRAMA = 0xBDAA86C4     # o cadastro grava aqui o resultado de HOLOGRAMA_DE(índice)
HOLOGRAMA_DE = 0xB09930D3
CAMPO_ICONE = 0x51495193
NOME_NATIVO = 0xB91D451B         # person.<este>(person, nome): o executável troca o personagem pelo nome
# Memória: com os 4 aliens novos na roda a fase travava (PPSSPP: acesso a 0x0000000c). No executável, ao preparar
# cada personagem (0x08927a90), o jogo copia os esqueletos para memória nova (0x0893c1d4 -> reserva 0x089449fc);
# se a reserva falha, o esqueleto fica nulo e 0x089409bc o lê. As malhas do Omniverse (~62 KB, 2000 triângulos)
# eram bem maiores que as dos aliens-base (25-51 KB). Agora cada alien novo sai do nível de detalhe 2 do Omniverse
# e com triângulos limitados até a malha e o pacote não passarem dos do alien-base.
NIVEL_OMNI = 2
# gformdata[forma].0x461241eb = TABELA().<campo do Ultimate>. O clone do Gelo/Humungossauro herdava o Ultimate dele,
# e a fase travava ao carregar (acesso a 0x0000000c) com o Feedback e o Diamante na roda: o Ultimate depende do
# personagem do alien-base. O clone fica sem Ultimate (o campo recebe nil).
CAMPO_ULTIMATE = 0x461241EB         # ícone 32x32 da roda dentro da fase (textura do global.psp)
PERSONAGEM_BASE = {"/g_ts.psp": "character_terraspin", "/g_bc.psp": "character_bigchill",
                   "/g_hm.psp": "character_humongousaur", "/g_nr.psp": "character_nrg",
                   "/g_af.psp": "character_ampfibean", "/g_ad.psp": "character_armadrillo",
                   "/g_ec.psp": "character_echo"}
# O Feedback usava o Gelo (g_bc, 645 KB, o maior pacote): com 4 aliens novos na roda ele era o último a carregar
# na entrada da fase e não cabia (o estado salvo mostrou g_fe, g_bx e g_gv na memória e nenhum sinal do g_fb);
# o jogo o carregava na transformação e a memória acabava na troca seguinte. Agora usa o Eco Eco (490 KB).
# alien: (forma, pacote de 4 letras, nome no jogo)
NOVOS = {"fera": (20, "g_fe", "Fera"), "feedback": (21, "g_fb", "Feedback"), "diamante": (22, "g_di", "Diamante"),
         "gravattack": (23, "g_gv", "Gravattack"), "arctiguana": (24, "g_ag", "Arctiguana"),
         "bloxx": (25, "g_bx", "Bloxx")}
NOMES_PT = [("Fogo Fátuo", "Chama"), ("Macaco-Aranha", "XLR8")]   # continuam substituídos nesta versão
BALDES = 400                     # o psp_us.txt está ordenado por (código % 400)


def campo_da_forma(alien):
    return crc("cd_forma_" + alien)


# ---------- char.ddf ----------

def personagem_novo(char_ddf, base, nome, malha):
    regs = ra.registros_ddf(char_ddf, "<")
    cab, dados = regs[zlib.crc32(base.encode())]
    exigir(len(dados) == 460 and dados[:len(base)] == base.encode(), "Definição de personagem inesperada")
    novo = bytearray(dados)
    exigir(len(nome) < 36, "Nome de personagem longo demais")
    novo[:36] = nome.encode().ljust(36, b"\0")
    struct.pack_into("<I", novo, 36, malha)
    h = zlib.crc32(nome.encode())
    exigir(h not in regs, "Personagem já existe: " + nome)
    return char_ddf + struct.pack("<6I", h, *cab[1:5], len(novo)) + bytes(novo)


# ---------- scripts ----------

def bloco_de_cadastro(globais, personagem):
    """Bytes do bloco do globals.ds que cadastra o alien-base (do op16 que cria gformdata[x] até o próximo)."""
    corpo, _ = ra.funcoes(globais)[CADASTROS]
    ops = vm.ops_de(corpo)
    inicios = [k for k in range(len(ops) - 5) if ops[k][1] == 0x16 and ops[k + 5][1] == 0x1A]
    alvo = zlib.crc32(personagem.encode())
    k = next(j for j, o in enumerate(ops) if o[1] == 0x05 and o[3] == (alvo,))
    ini = max(i for i in inicios if i < k)
    fim = min([i for i in inicios if i > k] + [len(ops)])
    trecho = ops[ini:fim]
    # o bloco termina nos 4 especiais: corta o que vier depois do 4º "op1a" de especiais
    especiais = [j for j, o in enumerate(trecho) if o[1] == 0x1A and o[2][0] == 3]
    exigir(len(especiais) == 4, "Cadastro de %s com estrutura inesperada" % personagem)
    trecho = trecho[:especiais[-1] + 1]
    exigir(all(o[1] not in (0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x21) for o in trecho), "Cadastro com saltos")
    campo = next(o[3][0] for o in trecho if o[1] == 0x17)          # r2 = r1.<campo do alien-base>
    return corpo[trecho[0][0]:trecho[-1][0] + 4], campo


def clonar_cadastro(bloco, campo_base, campo_novo, personagem_novo_h, arquivo, virar_novo, nome_h, holograma_h, icone_h=None):
    novo = bytearray(bloco)
    ops = vm.ops_de(bloco)
    trocas = {"campo": 0, "personagem": 0, "arquivo": 0, "virar": 0, "nome": 0, "holograma": 0, "icone": 0, "ultimate": 0}
    for k, (p, op, abc, imm, _) in enumerate(ops):
        # rX = global HOLOGRAMA_DE ; rY = rX(índice)  ->  rY = holograma_h (mesmo tamanho: 2 palavras)
        if op == 0x07 and imm == (HOLOGRAMA_DE,) and holograma_h is not None:
            q = ops[k + 1]
            # chamada: op 0x20 (reg da função, 1º argumento, nº de argumentos), destino no imediato
            exigir(q[1] == 0x20 and q[2][0] == abc[0] and ops[k + 2][0] - q[0] == 8, "Chamada do holograma inesperada")
            novo[q[0]:q[0] + 8] = vm.instr(0x05, q[3][0], 0, 0, holograma_h)
            trocas["holograma"] += 1
        # rY = rT.<Ultimate> ... rZ.0x461241eb = rY   ->   rY = nil (duas vezes: mesmo tamanho)
        # (op 0x17 = "rB = rA.campo": destino em B; op 0x19 = "rA.campo = rB": valor em B)
        if op == 0x17 and any(o[1] == 0x19 and o[3] == (CAMPO_ULTIMATE,) and o[2][1] == abc[1] for o in ops[k + 1:k + 8]):
            exigir(ops[k + 1][0] - p == 8, "Leitura do Ultimate inesperada")
            novo[p:p + 8] = vm.instr(0x01, abc[1]) * 2
            trocas["ultimate"] += 1
        if op == 0x17 and imm == (campo_base,):
            struct.pack_into("<I", novo, p + 4, campo_novo)
            trocas["campo"] += 1
        prox = ops[k + 1] if k + 1 < len(ops) else None
        if prox and prox[1] == 0x19:
            if prox[3] == (CAMPO_PERSONAGEM,) and op == 0x05:
                struct.pack_into("<I", novo, p + 4, personagem_novo_h)
                trocas["personagem"] += 1
            elif prox[3] == (CAMPO_ARQUIVO,) and op == 0x04:
                texto = imm.split(b"\0")[0]
                exigir(len(texto) == len(arquivo), "Nome de pacote com outro tamanho")
                novo[p + 4:p + 4 + len(texto)] = arquivo.encode()
                trocas["arquivo"] += 1
            elif prox[3] == (CAMPO_VIRAR,) and op == 0x07:
                virar_base = imm[0]
                struct.pack_into("<I", novo, p + 4, virar_novo)
                trocas["virar"] += 1
            elif prox[3] == (CAMPO_ICONE,) and op == 0x05 and icone_h is not None:
                struct.pack_into("<I", novo, p + 4, icone_h)
                trocas["icone"] += 1
            elif prox[3] == (CAMPO_NOME,) and op == 0x05:
                struct.pack_into("<I", novo, p + 4, nome_h)
                trocas["nome"] += 1
    exigir(trocas["personagem"] == trocas["arquivo"] == trocas["virar"] == trocas["nome"] == 1
           and trocas["holograma"] == (holograma_h is not None) and trocas["icone"] == (icone_h is not None)
           and trocas["ultimate"] <= 1
           and trocas["campo"] >= 8,
           "Clonagem do cadastro incompleta: %s" % trocas)
    return bytes(novo), virar_base


def clonar_virar(corpo, campo_base, campo_novo, personagem_base_h, personagem_novo_h):
    """A transformação do alien-base com o campo da forma nova e o personagem novo.
    O campo também vai para person.0xb91d451b (op 0x05): o executável converte esse nome no personagem e no
    pacote do alien. Passar o nome do alien-base (teste da v10) fazia a 1ª transformação quebrar: o jogo
    procurava o esqueleto no pacote do alien-base, que não está carregado (0x08928d84, acesso a 0xffffffff)."""
    novo = bytearray(corpo)
    n = 0
    ops = vm.ops_de(corpo)
    # o nome passado a person.0xb91d451b: em quase todos é o próprio campo; no Eco Eco é outro (0x8ef2a54b)
    for k, (p, op, abc, imm, _) in enumerate(ops):
        if op == 0x17 and imm == (NOME_NATIVO,):
            cham = next(j for j in range(k + 1, k + 4) if ops[j][1] == 0x20 and ops[j][2][0] == abc[1])
            arg = ops[cham][2][1] + 1                     # (person, nome)
            esc = next(o for o in reversed(ops[:cham]) if o[2][0] == arg and o[1] not in (0x19, 0x1A))
            exigir(esc[1] == 0x05, "Nome da transformação inesperado")
            if esc[3][0] != campo_base:
                struct.pack_into("<I", novo, esc[0] + 4, campo_novo)
                n += 1
    for p, op, abc, imm, _ in ops:
        if op in (0x05, 0x17) and imm == (campo_base,):
            struct.pack_into("<I", novo, p + 4, campo_novo)
            n += 1
        elif op == 0x05 and imm == (personagem_base_h,):
            struct.pack_into("<I", novo, p + 4, personagem_novo_h)
            n += 1
    exigir(n >= 3, "Transformação com estrutura inesperada")
    return bytes(novo)


def tabela_com_formas(gld, formas):
    f = ra.funcoes(gld)
    corpo, n = f[ra.TABELA]
    exigir(corpo.endswith(vm.instr(0x22, 1)), "Tabela de aliens inesperada")
    extra = b"".join(vm.num(2, forma) + vm.instr(0x19, 1, 2, 0, campo) for campo, forma in formas)
    return corpo[:-4] + extra + corpo[-4:], n


def substituir_trecho(corpo, velho, novo):
    """Troca todas as ocorrências (alinhadas) de `velho` por `novo` e corrige os saltos.
    As posições são achadas uma vez só e trocadas da última para a primeira (o `novo` pode conter o
    `velho`, e procurar de novo a cada troca repetiria a mesma posição para sempre)."""
    posicoes = [p for p, *_ in vm.ops_de(corpo) if corpo[p:p + len(velho)] == velho]
    for pos in reversed(posicoes):
        w, delta = pos // 4, (len(novo) - len(velho)) // 4
        ops = vm.ops_de(corpo)
        saida = bytearray(corpo[:pos] + vm.realocar(novo, w) + corpo[pos + len(velho):])
        for p0, op, (a, b, c), _, _ in ops:
            if w * 4 <= p0 < pos + len(velho):
                continue
            p = p0 + (delta * 4 if p0 >= pos + len(velho) else 0)
            if op == 0x1D and (a | b << 8) > w:
                t = (a | b << 8) + delta
                saida[p + 1], saida[p + 2] = t & 0xFF, t >> 8
            elif op in (0x1E, 0x1F) and (b | c << 8) > w:
                t = (b | c << 8) + delta
                saida[p + 2], saida[p + 3] = t & 0xFF, t >> 8
        corpo = bytes(saida)
    return corpo


def comuns_ampliado(globais, formas):
    """O 'é o Rath ou o Quatro Braços' do cd_slots passa a incluir as formas novas."""
    velho = b"".join(cd_slots.e_novo(22))
    exigir(globais.count(velho) >= 2, "Regra das formas novas do cd_slots não encontrada")
    itens = list(cd_slots.e_novo(22))
    for forma in formas:
        itens += [vm.num(21, forma), vm.instr(0x10, 20, 21, 23), vm.instr(0x15, 22, 23, 22)]
    novo = b"".join(itens)
    f = ra.funcoes(globais)
    alterados = {h: (substituir_trecho(c, velho, novo), n) for h, (c, n) in f.items() if velho in c}
    return ra.acrescentar(globais, alterados)


# ---------- roda trocada na pré-missão ----------

RECARREGAR_RODA = 0x122E3B4C      # misscr: premission_exit -> d842f5e1 recarrega a roda (0xd02e0098) se ligado
SAIDA_TELA_RODA = vm.crc("characterpresetscreen_exit")


def recarregar_na_pre_missao(circdisp):
    """Ao sair da tela de montar a roda, liga a marca que faz a saída da pré-missão recarregar a roda.
    Testado ao vivo (23/12): entrando com START, os 4 aliens ficam na "Volatile File Heap" (2,7 MB, 0x08566000);
    trocando a roda pela bolinha e entrando direto, eles foram para a memória principal, só 3 couberam, e
    transformar no 4º quebrava o jogo (0x08940a4c). A pré-missão desliga a marca ao começar (premission_enter)."""
    f = ra.funcoes(circdisp)
    corpo, n = f[SAIDA_TELA_RODA]
    prefixo = vm.num(5, 1) + vm.instr(0x08, 5, 0, 0, RECARREGAR_RODA)
    return ra.acrescentar(circdisp, {SAIDA_TELA_RODA: (prefixo + vm.realocar(corpo, len(prefixo) // 4), n)})


# ---------- texto ----------

def textos(traduzido, original, nomes):
    """Tradução (com o Chama e o XLR8) + os nomes das formas novas."""
    a, b = cd_textos_aliens.registros(traduzido), cd_textos_aliens.registros(original)
    exigir([h for h, _ in a] == [h for h, _ in b], "A tradução não corresponde a este jogo")
    regs = []
    for h, s in a:
        for velho, novo in NOMES_PT:
            s = s.replace(velho, novo).replace(velho.upper(), novo.upper())
        regs.append((h, s))
    livres = dict(nomes)
    exigir(set(livres) <= {h for h, _ in regs}, "Texto livre ausente")
    regs = [(h, livres[h].upper() if h in livres else s) for h, s in regs]
    # O jogo espera os textos em ordem de "balde" (código % 400): um texto fora de ordem quebra o índice
    # e a tela de escolha dos aliens travava ao buscar o nome de um alien novo. sorted() é estável:
    # os textos originais ficam na mesma ordem e cada novo vai para o fim do seu balde.
    exigir(all(a[0] % BALDES <= b[0] % BALDES for a, b in zip(a, a[1:])), "Ordem dos textos inesperada")
    regs.sort(key=lambda r: r[0] % BALDES)
    novo = cd_textos_aliens.montar(traduzido[:4], regs)
    exigir(cd_textos_aliens.registros(novo) == regs and len(regs) == len(a), "Texto remontado inválido")
    return novo


# ---------- ISO ----------

def gerar(pasta, base, traduzida, destino, tela=None, so=None, minimo=False, sem_personagem=False, sem_texto=False, sem_figuras=False, com_tutorial=False, hologramas=False):
    """so: {alien: forma} para gerar só esses aliens, com essas formas (testes).
    minimo: (diagnóstico) sem personagem novo no char.ddf e sem texto novo: usa os do alien-base."""
    global NOVOS
    sem_personagem, sem_texto = sem_personagem or minimo, sem_texto or minimo
    if so:
        NOVOS = {a: (forma,) + NOVOS[a][1:] for a, forma in so.items()}
    with traduzida.open("rb") as f:
        pt = ra.ler_arquivo(f, cd_iso.listar(f), "scripts/psp_us.txt")
    with base.open("rb") as f:
        indice = cd_iso.listar(f)
        ler = lambda n: ra.ler_arquivo(f, indice, n)
        exigir(ra.PASTA + "g_ra.psp" in indice, "A ISO de base precisa ter o Rath e o Quatro Braços")
        globais, gld, char_ddf = ler("scripts/globals.ds"), ler("scripts/gld_psp.ds"), ler("scripts/char.ddf")
        circ, texto = ler("scripts/circdisp.ds"), ler("scripts/psp_us.txt")
        gtex_nomes = sorted(n for n in indice if n.endswith("/gtex_s.psp"))
        gtex = ler(gtex_nomes[0])
        exigir(all(ler(n) == gtex for n in gtex_nomes), "As cópias do gtex_s.psp diferem")
        figuras, icones = {}, {}
        global_psp = ler("global.psp")
        sf = cd_chama.pacote.ler(ler("g_sf.psp"))
        tex_sf, = struct.unpack_from("<I", dict(sf[4])[sf[22][0][0]], 176)
        cabecalho = dict(sf[0])[tex_sf]
        saidas, pacotes, formas, nomes = {}, [], [], []
        g_funcs = ra.funcoes(globais)
        cadastros, virares = b"", {}
        for alien, (forma, arq, nome) in NOVOS.items():
            pacote_base = oa.ALIENS[alien][2]
            personagem = PERSONAGEM_BASE[pacote_base]
            base_pac = ler(pacote_base[1:])
            # pacote
            ms, tex = oa.carregar(alien, pasta, NIVEL_OMNI)
            pac_base = cd_chama.pacote.ler(base_pac)
            alvo = cd_chama.corpo_psp(pac_base)
            tris, pixels = cd_cipo.atlas(oa.preparar(ms, tex, alvo))
            malha = crc("cd_malha_" + alien)
            limite_malha = len(pac_base[22][0][1])
            max_tri = 2000
            while True:
                pac = cd_chama.montar(base_pac, tris, pixels, nome="omni_" + alien, cabecalho=cabecalho,
                                      encaixe=cd_cipo.encaixe_por_partes(alvo, alinhar=None),
                                      raiz_nova=None if sem_personagem else malha, max_triangulos=max_tri)
                tam_malha = len(cd_chama.pacote.ler(pac)[22][0][1])
                if tam_malha <= limite_malha and len(pac) <= len(base_pac):
                    break
                exigir(max_tri > 400, "Não deu para deixar a malha do %s do tamanho da do alien-base" % alien)
                max_tri = int(max_tri * min(0.92, limite_malha / tam_malha))
            print("%-11s malha %d bytes (alien-base %d), pacote %d (alien-base %d), até %d triângulos"
                  % (alien, tam_malha, limite_malha, len(pac), len(base_pac), max_tri))
            saidas[arq + ".psp"] = pac
            pacotes.append(arq + ".psp")
            # personagem
            nome_personagem = "character_cd_" + alien
            if sem_personagem:
                nome_personagem = personagem
            else:
                char_ddf = personagem_novo(char_ddf, personagem, nome_personagem, malha)
            # cadastro e transformação
            campo = campo_da_forma(alien)
            bloco, campo_base = bloco_de_cadastro(globais, personagem)
            virar_novo = crc("cd_virar_" + alien)
            if sem_figuras:   # (como a v4) figura e holograma do alien-base
                ops_b = vm.ops_de(bloco)
                fig_h = next(o[3][0] for k, o in enumerate(ops_b[:-1]) if ops_b[k + 1][1] == 0x19
                             and ops_b[k + 1][3] == (CAMPO_NOME,) and o[1] == 0x05)
                holo_h = icone_h = None
            else:
                figuras.update(cd_figuras.figuras(alien, pasta, gtex, com_holograma=hologramas))
                icones.update(cd_figuras.icone(alien, pasta, global_psp))
                fig_h = cd_figuras.codigo_figura(alien)
                holo_h = cd_figuras.codigo_holograma(alien) if hologramas else None
                icone_h = cd_figuras.codigo_icone(alien)
            clone, virar_base = clonar_cadastro(bloco, campo_base, campo, zlib.crc32(nome_personagem.encode()),
                                                arq, virar_novo, fig_h, holo_h, icone_h)
            cadastros += clone
            virares[virar_novo] = (clonar_virar(g_funcs[virar_base][0], campo_base, campo,
                                                zlib.crc32(personagem.encode()), zlib.crc32(nome_personagem.encode())),
                                   g_funcs[virar_base][1])
            formas.append((campo, forma))
            # (os nomes dos aliens novos não aparecem na tela: ela mostra a figura)
            print("%-11s forma %d, pacote %s, base %s" % (alien, forma, arq, personagem))
        # tabela + cadastros (antes do cadastro do Rath e do Quatro Braços) + transformações
        g = ra.funcoes(gld)
        registro, nreg = g[ra.REGISTRO]
        novos_gld = {ra.TABELA: tabela_com_formas(gld, formas),
                     ra.REGISTRO: (cadastros + vm.realocar(registro, len(cadastros) // 4), nreg)}
        novos_gld.update(virares)
        saidas["scripts/gld_psp.ds"] = ra.acrescentar(gld, novos_gld)
        saidas["scripts/globals.ds"] = comuns_ampliado(globais, [x for _, x in formas])
        saidas["scripts/char.ddf"] = char_ddf
        lista = tela if tela is not None else [18, 19] + [x for _, x in formas]
        saidas["scripts/circdisp.ds"] = recarregar_na_pre_missao(cd_tela_aliens.com_extras(circ, lista))
        saidas["scripts/psp_us.txt"] = textos(pt, texto, nomes)
        if figuras:
            novo_gtex = cd_figuras.acrescentar(gtex, figuras)
            for n in gtex_nomes:
                saidas[n] = novo_gtex
        if icones:
            saidas["global.psp"] = cd_figuras.acrescentar_no_conteiner(global_psp, icones)
        if not com_tutorial:
            saidas.update(cd_sem_tutorial.saidas(f, indice))
    ra.gravar(base, destino, indice, saidas, tuple(pacotes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta")
    for arg in ("base", "traduzida", "destino"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--tela", type=lambda s: [int(x) for x in s.split(",") if x],
                        help="formas extras na tela de escolha (padrão: 18,19 e as novas)")
    parser.add_argument("--so", type=lambda s: {a: int(f) for a, f in (x.split("=") for x in s.split(","))},
                        help="só estes aliens, com estas formas (ex.: fera=16)")
    parser.add_argument("--minimo", action="store_true",
                        help="diagnóstico: sem personagem novo no char.ddf e sem texto novo")
    parser.add_argument("--sem-personagem", action="store_true", help="diagnóstico: sem personagem novo")
    parser.add_argument("--sem-texto", action="store_true", help="diagnóstico: sem texto novo")
    parser.add_argument("--sem-figuras", action="store_true",
                        help="figura e holograma do alien-base (sem mexer nos gtex_s.psp)")
    parser.add_argument("--com-tutorial", action="store_true", help="mantém as falas de tutorial e de dica")
    parser.add_argument("--hologramas", action="store_true",
                        help="hologramas próprios na tela de escolha (+105 KB de memória durante a fase)")
    gerar(**vars(parser.parse_args()))
