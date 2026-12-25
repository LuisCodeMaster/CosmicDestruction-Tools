"""Sons dos heróis do Ben 10: Protector of Earth (gritos e efeitos) no lugar dos sons dos aliens do Cosmic.

Usado pelo cd_xlr8_poe.py gerar (não tem uso sozinho):
  - XLR8 (g_sm.psp, no lugar do Macaco-Aranha), Chama (g_sf.psp, no lugar do Fogo Fátuo) e Quatro Braços (g_fa.psp).

1. Banco de sons do personagem (bloco 24 do pacote: evento FEV + banco FSB4 com amostras VAG). Os eventos do FMOD
   apontam para as amostras pela POSIÇÃO, então cada posição de grito/golpe recebe um som do herói do PoE (MAPAS);
   passos (genéricos) ficam. Sons acima de 11025 Hz (os gritos do PoE têm ~21000) são reamostrados para 11025, a
   frequência dos sons do Cosmic, para o pacote não crescer (a memória da roda é curta).
2. Falas das fases (vo_<fase>.ds; a transformação liga a função de falas do alien com person:setvolookup): o nome
   do alien original ("spidermonkey_name_callout_01", "swampfire_name_callout_01") e a derrota. O PoE não tem
   falas dos heróis (só gemidos; o xlr8.pmf não tem áudio), então uma cópia da função no fim do arquivo (a última
   vence) devolve nil. O Quatro Braços tem falas próprias no Cosmic ("fourarms_name_callout_01"): ficam.

Sons do PoE (99_95.r4s, decifrado em 24/12):
  - bloco 1: para cada amostra, um RIFF/WAVE de ~108 bytes (só cabeçalho): "name" (nome do .wav), "fmt " (formato
    0x0600 = VAG ADPCM, 1 canal, frequência), "fact" (amostras), "strm" (u32 posição, u32 tamanho);
    depois de cada grupo, um RIFF/AMPC com o nome do banco ("exert.amp.psp.amc", "Speedspin.amp.psp.amc"...).
  - os dados ficam no trecho sem compressão do .r4s (o 3º bloco do cd_r4s.abrir), na posição do "strm" + 3
    (o trecho não começa alinhado: os blocos VAG de 16 bytes caem em 3 + 16k).
  - cada herói tem o próprio grupo de bancos, em ordem: Cipó, Bala de Canhão, XLR8 (de "exert" a "smallspin"),
    Chama (de "firesurf" a "S"), Quatro Braços (de "4armsgrunt" a "rockbreak"), Ben.
"""
import array
import re
import struct

import cd_r4s
import cd_rath as ra
import cd_scripts as vm
import cd_som

exigir = ra.exigir
HZ_MAX = 11025
# por herói: o pacote do Chama crescia 8,7 KB a 11025 Hz (a memória da roda é curta); a 8000 ele não cresce
HZ_HEROI = {"chama": 8000}
FILTROS = ((0, 0), (60, 0), (115, -52), (98, -55), (122, -60))
# herói -> (banco do PoE logo antes do grupo, 1º banco, último banco)
GRUPOS = {"xlr8": ("rock_shower", "exert", "smallspin"),
          "chama": ("smallspin", "firesurf", "S"),
          "quatro": ("S", "4armsgrunt", "rockbreak")}
# amostra do Cosmic (nome cortado em 30 bytes, como no FSB4) -> som do herói do PoE (nome do .wav sem extensão)
MAPAS = {
    "xlr8": {
        "spdr_grapple_big_fast_02_lowqu": "whoosh_run_02", "spdr_grapple_big_fast_lowqual.": "whoosh_run_01",
        "spdr_grapple_shot_lowqual.wav": "speed4", "spdr_web_pull_shot_lowqual.wav": "speed4",
        "spdr_hurt_07.wav": "hitreact1", "spdr_hurt_08.wav": "hitreact3",
        "spdr_jump_02.wav": "jump1", "spdr_jump_double_03.wav": "jump3", "spdr_jump_attack.wav": "atk3",
        "spdr_light.wav": "atk1", "spdr_light_06.wav": "atk2", "spdr_light_07.wav": "atk4",
        "spdr_lunge.wav": "speed1",
        "spdr_machine_gun_punch_lowqual": "pummel", "spdr_machine_gun_punch_trav_lo": "whoosh_run_01",
        "spdr_monkey_aoe_3_lowqual.wav": "headbutt02",
        "spdr_monkey_frenzy_lowqual.wav": "spinmove", "spdr_monkey_frenzy_trav_lowqua": "speed2",
        "spdr_monkey_kick_lowqual.wav": "spin5",
        "spdr_spidershot_fire_caught_02": "spin7", "spdr_spidershot_fire_caught_lo": "spin6",
        "spdr_spidershot_fire_lowqual.w": "headbutt02", "spdr_spidershot_lowqual.wav": "atk6",
    },
    "chama": {
        "swmpfire_feet_of_fury_aoe_lowq": "SSblast", "swmpfire_feet_of_fury_lowqual.": "HHS",
        "swmpfire_feet_of_fury_trav_low": "swish3",
        "swmpfire_fireball_2_lowqual.wa": "fireballthrow1", "swmpfire_fireball_hit_lowqual.": "laserhit2",
        "swmpfire_flaming_fist_aoe_lowq": "LLS", "swmpfire_flaming_fist_lowqual.": "HHH",
        "swmpfire_flaming_fist_trav_low": "swish4",
        "swmpfire_hurt.wav": "hitreact1", "swmpfire_hurt_04.wav": "hitreact3",
        "swmpfire_jump.wav": "jumpxrt1", "swmpfire_jump_attack.wav": "atk3", "swmpfire_jump_double_04.wav": "jumpxrt3",
        "swmpfire_land_02.wav": "land1",
        "swmpfire_light.wav": "atk1", "swmpfire_light_03.wav": "atk2", "swmpfire_light_04.wav": "atk4",
        "swmpfire_vine_snare_aoe_lowqua": "fireslide", "swmpfire_vine_snare_gas_lowqua": "firesurfstart",
        "swmpfire_vine_snare_lowqual.wa": "SL", "swmpfire_vine_snare_recede_low": "S_new",
    },
    "quatro": {
        "four_aftershock.wav": "slam2", "four_aoe.wav": "rockbreak", "four_concussion_clap.wav": "shieldblast",
        "four_hurt.wav": "hitreact1", "four_jump.wav": "jump1",
        "four_light.wav": "atkexrt1", "four_light_03.wav": "atkexrt2", "four_light_04.wav": "atkexrt3",
        "four_seismic_upper.wav": "HHHhit", "spinning crusher.wav": "bigswish1",
    },
}
PACOTES = {"xlr8": "g_sm.psp", "chama": "g_sf.psp", "quatro": "g_fa.psp"}
# função de falas do alien original (vo_<fase>.ds) que fica muda
FALAS = {"xlr8": 0x9D7F743D, "chama": 0x2B2AC5C8}


def _vag_valido(d):
    return sum(1 for k in range(0, len(d) - 15, 16) if d[k] >> 4 <= 4 and d[k] & 15 <= 12) / max(1, len(d) // 16)


def decodificar_vag(d):
    out = array.array("h")
    s1 = s2 = 0
    for k in range(0, len(d) - 15, 16):
        filtro, passo = d[k] >> 4, d[k] & 15
        if filtro > 4 or passo > 12:
            filtro, passo = 0, 12
        a, b = FILTROS[filtro]
        for j in range(2, 16):
            for nib in (d[k + j] & 15, d[k + j] >> 4):
                v = ((nib - 16 if nib > 7 else nib) << 12) >> passo
                v = max(-32768, min(32767, v + ((s1 * a + s2 * b) >> 6)))
                out.append(v)
                s2, s1 = s1, v
    return out


def reamostrar(pcm, de, para):
    n = int(len(pcm) * para / de)
    saida = array.array("h")
    for i in range(n):
        x = i * de / para
        j = int(x)
        u = x - j
        a = pcm[j] if j < len(pcm) else 0
        b = pcm[j + 1] if j + 1 < len(pcm) else a
        saida.append(int(a + (b - a) * u))
    return saida


def sons_heroi(r4s, heroi):
    """{nome sem .wav: (frequência, dados VAG)} do grupo do herói, a partir do 99_95.r4s (arquivo inteiro).
    Aceita também o resultado de cd_r4s.abrir já pronto (lista de blocos)."""
    antes, primeiro, ultimo = GRUPOS[heroi]
    blocos = cd_r4s.abrir(r4s) if isinstance(r4s, (bytes, bytearray)) else r4s
    b, cru = blocos[0], blocos[2]
    grupo, saida, estado, bancos = [], {}, 0, []
    for m in re.finditer(rb"RIFF.{4}(WAVEguid|AMPC)", b, re.S):
        o = m.start()
        if m.group(1) == b"WAVEguid":
            grupo.append(o)
            continue
        banco = re.search(rb"name.{4}([\x20-\x7e]+?)\.amp", b[o:o + 96], re.S).group(1).decode()
        if estado == 1:
            bancos.append(banco)
            for w in grupo:
                n = struct.unpack_from("<I", b, w + 40)[0]
                nome = b[w + 44:w + 44 + n].split(b"\0")[0].decode()
                k = b.find(b"fmt ", w, w + 140)
                s = b.find(b"strm", w, w + 140)
                exigir(k > 0 and s > 0 and struct.unpack_from("<H", b, k + 8)[0] == 0x600,
                       "Som do PoE inesperado: " + nome)
                hz = struct.unpack_from("<I", b, k + 12)[0]
                pos, tam = struct.unpack_from("<II", b, s + 8)
                dados = cru[pos + 3:pos + 3 + tam]
                exigir(_vag_valido(dados) > 0.95, "Dados do som %s não são VAG" % nome)
                saida[nome[:-4] if nome.lower().endswith(".wav") else nome] = (hz, dados)
            if banco == ultimo:
                estado = 2
        elif estado == 0 and banco == antes:
            estado = 1
        grupo = []
    exigir(estado == 2 and bancos and bancos[0] == primeiro, "Sons do herói %s não encontrados no PoE" % heroi)
    return saida


def amostra_cosmic(hz, dados, hz_max=HZ_MAX):
    """(frequência, VAG) no padrão dos sons do Cosmic: no máximo hz_max (reamostra e recodifica)."""
    if hz <= hz_max:
        return hz, bytes(dados)
    return hz_max, cd_som.vag(reamostrar(decodificar_vag(dados), hz, hz_max))


def banco_novo(fsb, sons, mapa, hz_max=HZ_MAX):
    """FSB4 com as amostras de `mapa` trocadas pelos sons do PoE (mesma ordem e mesmos nomes)."""
    exigir(fsb[:4] == b"FSB4", "Banco de sons inesperado")
    cabs, dados, trocadas = bytearray(), bytearray(), 0
    amostras = cd_som.amostras(fsb)
    for cab, som in amostras:
        nome = cab[2:32].split(b"\0")[0].decode()
        c = bytearray(cab)
        if nome in mapa:
            hz, som = amostra_cosmic(*sons[mapa[nome]], hz_max=hz_max)
            som = som + bytes(-len(som) % 32)
            n = len(som) // 16 * 28
            modo = struct.unpack_from("<I", cab, 48)[0]
            struct.pack_into("<6I", c, 32, n, len(som), 0, n - 1, modo, hz)
            struct.pack_into("<H", c, 62, 1)
            trocadas += 1
        cabs += c
        dados += som + bytes(-len(som) % 32)
    exigir(trocadas == len(mapa), "Amostras não encontradas no banco: %d de %d" % (trocadas, len(mapa)))
    novo = bytearray(fsb[:48])
    novo[4:16] = struct.pack("<3I", len(amostras), len(cabs), len(dados))
    saida = bytes(novo + cabs + dados)
    exigir([c[2:32] for c, _ in cd_som.amostras(saida)] == [c[2:32] for c, _ in amostras], "Banco remontado inválido")
    return saida


def bloco_sons(itens, sons, mapa, hz_max=HZ_MAX):
    """Itens do bloco 24 ([(hash, FEV com cabeçalho de 32 bytes), (hash, FSB com cabeçalho)]) com o FSB novo."""
    saida = []
    for h, z in itens:
        z = bytes(z)
        if z[32:36] == b"FSB4":
            carga = banco_novo(z[32:], sons, mapa, hz_max)
            cab = bytearray(z[:32])
            struct.pack_into("<I", cab, 4, len(carga))
            z = bytes(cab) + carga
        saida.append((h, z))
    exigir(sum(z[32:36] == b"FSB4" for _, z in saida) == 1, "Bloco de sons sem FSB4")
    return saida


def pacote_com_sons(pac, sons, mapa, hz_max=HZ_MAX):
    """Pacote do personagem (g_xx.psp) só com o bloco 24 trocado."""
    import cd_chama
    pacote = cd_chama.pacote
    P = pacote.ler(pac)
    novo24 = ra.banco(24, bloco_sons(P[24], sons, mapa, hz_max))
    subs = [(k, novo24 if k == 24 else pac[q:q + n]) for k, q, n in pacote.subpacotes(pac, "<")[1]]
    saida = ra.fechar(subs, pac)
    R = pacote.ler(saida)
    exigir(sorted(R) == sorted(P) and all(len(R[k]) == len(P[k]) for k in P), "Pacote remontado inválido")
    return saida


def sem_falas(ds, funcao):
    """vo_<fase>.ds com a função de falas devolvendo nil (cópia no fim; a última vence), ou None se não tem."""
    funcs = ra.funcoes(ds)
    if funcao not in funcs:
        return None
    npar = funcs[funcao][1]
    corpo = vm.instr(0x01, 4) + vm.instr(0x22, 4, 0, 0)       # r4 = nil; devolve r4
    return ra.acrescentar(ds, {funcao: (corpo, npar)})


def saidas(f, indice, blocos_poe, herois=("chama", "quatro")):
    """{caminho na ISO: dados} com os pacotes de `herois` com os sons do PoE e as falas caladas.
    (O do XLR8 é montado junto com o resto do pacote dele, em cd_xlr8_poe.montar_pacote.)"""
    novos, resumo = {}, []
    for heroi in herois:
        sons = sons_heroi(blocos_poe, heroi)
        copias = sorted(n for n in indice if n.endswith("/" + PACOTES[heroi]))
        exigir(copias, "Pacote %s não encontrado" % PACOTES[heroi])
        base = ra.ler_arquivo(f, indice, copias[0])
        exigir(all(ra.ler_arquivo(f, indice, n) == base for n in copias), "Cópias de %s diferentes" % PACOTES[heroi])
        novo = pacote_com_sons(base, sons, MAPAS[heroi], HZ_HEROI.get(heroi, HZ_MAX))
        exigir(len(novo) <= len(base), "O pacote %s cresceu com os sons" % PACOTES[heroi])
        novos.update({n: novo for n in copias})
        resumo.append("%s: %d sons (%s %d -> %d bytes)" % (heroi, len(MAPAS[heroi]), PACOTES[heroi], len(base),
                                                           len(novo)))
    return novos, resumo


def falas_caladas(f, indice, herois, novos):
    """Cala as falas do alien original de cada herói em todas as fases (atualiza `novos`)."""
    caladas = 0
    for n in sorted(indice):
        if "/vo_" in n and n.endswith(".ds"):
            ds = novos.get(n) or ra.ler_arquivo(f, indice, n)
            mudou = False
            for heroi in herois:
                if heroi in FALAS:
                    r = sem_falas(ds, FALAS[heroi])
                    if r:
                        ds, mudou = r, True
            if mudou:
                novos[n] = ds
                caladas += 1
    return caladas
