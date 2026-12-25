#!/usr/bin/env python3
"""
cd_kit - menu do kit de modding do Ben 10 Ultimate Alien: Cosmic Destruction (PSP, ULUS-10542)

Junta todas as ferramentas num menu: você escolhe o que quer no mod e o kit
extrai da SUA ISO só os arquivos necessários, monta tudo e gera a ISO nova.

USO
  python cd_kit.py                 abre o menu (acha a ISO/CSO na pasta)
  python cd_kit.py jogo.iso        abre o menu com essa ISO
  python cd_kit.py jogo.iso saida.iso --tudo --com=cheats      idem, trancando o Rath e o Quatro Braços até os cheats
  python cd_kit.py jogo.iso saida.iso --tudo --sem=vozes,intro   idem, sem as opções citadas
  python cd_kit.py jogo.iso --tudo monta direto com todas as opções ligadas

Precisa, na mesma pasta: cd_analisador.py, cd_iso.py, cd_scripts.py, cd_anims.py, cd_vozes.py
(e cd_tool.py para a tradução). A ISO original nunca é alterada. Arquivos de trabalho ficam em cd_trabalho/.

Tradução: deixe o traducao_pt.txt na pasta onde você roda o kit; a opção 7 coloca o
português no lugar do inglês (psp_us.txt).

Rath e Quatro Braços (opção 8): além da ISO do PSP, o kit precisa da ISO do Xbox 360 e da ISO do PS3
(descriptografada) do mesmo jogo, na mesma pasta. Delas vêm os modelos e as animações. Cada pessoa usa as suas.
Precisa também de cd_quatro.py, cd_rath.py, cd_slots.py, cd_xiso.py, cd_ps3.py, cd_reduzir.py, cd_som.py,
cd_texturas.py e cd_camera.py; o ffmpeg (opcional) dá ao Rath os gritos dele.
"""
import glob
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
TRABALHO = "cd_trabalho"
EXTRAIDO = os.path.join(TRABALHO, "extraido")
MOD = os.path.join(TRABALHO, "mod")
USRDIR = os.path.join(EXTRAIDO, "PSP_GAME", "USRDIR")
FERRAMENTAS = ["cd_analisador.py", "cd_iso.py", "cd_scripts.py", "cd_anims.py", "cd_vozes.py"]

# o que cada opção precisa extrair da ISO
PADROES = [
    "*global/scripts/globals.ds",       # script principal (mod Ultimate)
    "*global/scripts/gld_psp.ds",       # botões do PSP (usado pelos testes do simulador)
    "*global/g_*.psp",                  # pacotes dos aliens e das Ultimates
    "*l_tokd/g_wayb.psp",               # modelo do Gigante
    "*l_tokd/l_tokd.psp",               # esqueletos do Gigante e do Ben
    "*l_tokd/scripts/atk_wb.ddf",
    "*global/a_plyr.psp",               # animações do Ben
    "*global/scripts/atk_*.ddf",        # golpes
    "*vo/vo_eng.psp",                   # bancos de voz das fases
    "*scripts/vo_*.ds",                 # scripts de voz das fases
    "*global/scripts/psp_us.txt",       # textos em inglês (tradução)
]
TRADUCAO = "traducao_pt.txt"

OPCOES = [  # (chave, nome no menu, ligada por padrão)
    ("ultimate", "Ultimate a qualquer momento (SELECT)", True),
    ("interacoes", "Ultimates interagindo com o cenário (caixas, beiradas...)", True),
    ("intro", "Animação de transformação na 1ª Ultimate de cada fase", True),
    ("vozes", "Ultimates gritando o nome em todas as fases", True),
    ("gigante", "Tartagira + SELECT vira o Gigante (experimental)", False),
    ("ben", "Ben com os golpes do Gigante (R = roda de especiais, R + SELECT = Ben gigante)", False),
    ("traducao", "Jogo em português (usa o %s desta pasta)" % TRADUCAO, False),
    ("rath_fa", "Rath e Quatro Braços na roda (Ben + R + SELECT; precisa das ISOs do Xbox 360 e do PS3)", False),
    ("camera", "Câmera mais afastada (9,5; a original é 6,25)", False),
    ("cheats", "Rath e Quatro Braços só depois dos cheats primus (Rath) e classic (Quatro Braços)", False),
]
EXTRAS = ["cd_quatro.py", "cd_rath.py", "cd_slots.py", "cd_xiso.py", "cd_ps3.py", "cd_reduzir.py",
          "cd_som.py", "cd_texturas.py", "cd_camera.py", "cd_cheats.py", "cd_semgigante.py"]       # usados pelo Rath e Quatro Braços
DISTANCIA_CAMERA = "9.5"


def rodar(*args):
    cmd = [sys.executable, os.path.join(AQUI, args[0])] + list(args[1:])
    print("  > " + " ".join(os.path.basename(a) if i == 0 else a for i, a in enumerate(cmd[1:])))
    r = subprocess.run(cmd)
    if r.returncode != 0:
        raise SystemExit("\nErro no passo acima (%s). Nada foi colocado na ISO." % args[0])


def tipo_de_iso(caminho):
    """'xbox', 'ps3' ou 'psp' (ou '?' se não der para saber): o kit usa as três, de jogos diferentes."""
    sys.path.insert(0, AQUI)
    try:
        import cd_xiso
        disco = cd_xiso.Disco(caminho)
        try:
            if any(c.lower().startswith("global/g_") for c, _, _ in disco.arquivos()):
                return "xbox"
        finally:
            disco.f.close()
    except (Exception, SystemExit):
        pass
    try:
        import cd_iso
        with open(caminho, "rb") as f:
            nomes = [n.lower() for n in cd_iso.listar(f)]
        if any(n.startswith("ps3_game/") for n in nomes):
            return "ps3"
        if any(n.startswith("psp_game/") for n in nomes):
            return "psp"
    except (Exception, SystemExit):
        pass
    return "?"


def isos_da_pasta():
    return sorted(set(glob.glob("*.iso") + glob.glob("*.cso") + glob.glob("*.ISO") + glob.glob("*.CSO")))


def achar_extras():
    """(xbox, ps3) da pasta atual, ou None se faltar uma."""
    achadas = {}
    for i in isos_da_pasta():
        if "(Mod" in i:
            continue
        tipo = tipo_de_iso(i)
        if tipo in ("xbox", "ps3") and tipo not in achadas:
            achadas[tipo] = i
    if len(achadas) == 2:
        return achadas["xbox"], achadas["ps3"]
    falta = [n for t, n in (("xbox", "Xbox 360"), ("ps3", "PS3")) if t not in achadas]
    print("\n  Para o Rath e o Quatro Braços faltam na pasta: ISO do " + " e ISO do ".join(falta) + ".")
    print("  (Ben 10 Ultimate Alien: Cosmic Destruction. A do PS3 precisa estar descriptografada.)")
    return None


def achar_iso(args):
    if args:
        return args[0]
    isos = [i for i in isos_da_pasta() if "(Mod" not in i and tipo_de_iso(i) not in ("xbox", "ps3")]
    if not isos:
        raise SystemExit("Nenhuma .iso/.cso nesta pasta. Use: python cd_kit.py \"jogo.iso\"")
    if len(isos) == 1:
        return isos[0]
    for i, p in enumerate(isos, 1):
        print("  %d) %s" % (i, p))
    while True:
        r = input("Qual é o Cosmic Destruction? ").strip()
        if r.isdigit() and 1 <= int(r) <= len(isos):
            return isos[int(r) - 1]


def menu(escolha):
    while True:
        print("\n=== O que vai no mod? ===")
        for i, (k, nome, _) in enumerate(OPCOES, 1):
            print("  %d) [%s] %s" % (i, "x" if escolha[k] else " ", nome))
        print("  M) montar a ISO   L) limpar arquivos de trabalho   S) sair")
        r = input("Número para ligar/desligar, ou M/L/S: ").strip().upper()
        if r == "M":
            return True
        if r == "S":
            return False
        if r == "L":
            shutil.rmtree(TRABALHO, ignore_errors=True)
            print("  cd_trabalho/ apagado (será extraído de novo).")
        elif r.isdigit() and 1 <= int(r) <= len(OPCOES):
            k = OPCOES[int(r) - 1][0]
            escolha[k] = not escolha[k]
            if k in ("gigante", "ben", "intro", "interacoes", "rath_fa") and escolha[k]:
                escolha["ultimate"] = True          # essas dependem do script do mod
            if k == "rath_fa" and escolha[k]:
                escolha["gigante"] = escolha["ben"] = True    # o Rath usa o atalho e o R do Ben do mod
                if achar_extras() is None:
                    escolha[k] = False
            if k == "cheats" and escolha[k]:
                escolha["rath_fa"] = escolha["gigante"] = escolha["ben"] = escolha["ultimate"] = True
                if achar_extras() is None:
                    escolha[k] = False
                else:
                    print("  Com os cheats, o atalho antigo (alien + R + SELECT) e o Tartagira virar Gigante saem do ar.")
            if k == "rath_fa" and not escolha[k]:
                escolha["cheats"] = False
            if k in ("gigante", "ben") and not escolha[k] and escolha["rath_fa"]:
                escolha["rath_fa"] = False
                print("  O Rath e o Quatro Braços precisam do Gigante e do Ben com golpes: foram desligados.")
            if k == "traducao" and escolha[k] and not os.path.exists(TRADUCAO):
                print("  Não achei o %s nesta pasta. Coloque ele aqui antes de montar." % TRADUCAO)
                escolha[k] = False


def extrair(iso):
    if os.path.exists(os.path.join(USRDIR, "global", "scripts", "globals.ds")):
        print("[1] Arquivos do jogo já extraídos (L no menu para extrair de novo).")
        return
    print("[1] Extraindo da ISO só o que o mod usa...")
    rodar("cd_analisador.py", iso, "--extrair", EXTRAIDO, "--so", *PADROES)
    minusculas(EXTRAIDO)


def garantir(iso, padrao, caminho):
    """Extrai um arquivo que faltou (por exemplo, de um cd_trabalho feito por uma versão antiga)."""
    if not os.path.exists(caminho):
        print("    extraindo %s..." % os.path.basename(caminho))
        rodar("cd_analisador.py", iso, "--extrair", EXTRAIDO, "--so", padrao)
        minusculas(EXTRAIDO)
    if not os.path.exists(caminho):
        raise SystemExit("Não consegui extrair %s da ISO." % caminho)


def juntar(origem, destino):
    """Renomeia; se o destino já existe (extração feita em duas vezes), junta o conteúdo."""
    if not os.path.exists(destino):
        os.rename(origem, destino)
    elif os.path.isdir(origem):
        for n in os.listdir(origem):
            juntar(os.path.join(origem, n), os.path.join(destino, n))
        os.rmdir(origem)
    else:
        os.replace(origem, destino)


def minusculas(raiz):
    """Algumas ISOs guardam os nomes em MAIÚSCULAS; as ferramentas usam minúsculas."""
    for pasta, dirs, arqs in os.walk(raiz, topdown=False):
        for n in arqs + dirs:
            if n != n.lower() and not (n.startswith("PSP_GAME") or n == "USRDIR"):
                juntar(os.path.join(pasta, n), os.path.join(pasta, n.lower()))
    for n in ("psp_game", "usrdir"):           # a raiz fica PSP_GAME/USRDIR, como sempre
        for pasta, dirs, _ in os.walk(raiz):
            for d in dirs:
                if d == n:
                    juntar(os.path.join(pasta, d), os.path.join(pasta, d.upper()))


def montar(iso, escolha, destino):
    shutil.rmtree(MOD, ignore_errors=True)
    glob_mod = os.path.join(MOD, "global")
    os.makedirs(os.path.join(glob_mod, "scripts"), exist_ok=True)
    g = os.path.join(USRDIR, "global")
    tokd = os.path.join(USRDIR, "l_tokd")
    passo = 2
    if escolha["interacoes"]:
        print("[%d] Animações de interação nas Ultimates..." % passo); passo += 1
        rodar("cd_anims.py", "--pasta", g, "--saida", glob_mod)
    if escolha["gigante"]:
        print("[%d] Pacote completo do Gigante..." % passo); passo += 1
        rodar("cd_anims.py", "--gigante", tokd, g, "--saida", glob_mod)
    if escolha["ben"]:
        print("[%d] Ben com os golpes do Gigante..." % passo); passo += 1
        rodar("cd_anims.py", "--ben-gigante", os.path.join(g, "a_plyr.psp"), tokd, g, "--saida", MOD)
    if escolha["ultimate"]:
        print("[%d] Script do mod (globals.ds)..." % passo); passo += 1
        opc = []
        if escolha["gigante"]:
            opc.append("--gigante")
        if escolha["ben"]:
            opc.append("--ben-gigante")
        if not escolha["intro"]:
            opc.append("--sem-intro")
        rodar("cd_scripts.py", "ultimate-livre", os.path.join(g, "scripts", "globals.ds"),
              os.path.join(glob_mod, "scripts", "globals.ds"), *opc)
    if escolha["vozes"]:
        print("[%d] Gritos das Ultimates nas fases..." % passo); passo += 1
        rodar("cd_vozes.py", EXTRAIDO, EXTRAIDO, MOD)
    if escolha["traducao"]:
        print("[%d] Tradução para português..." % passo); passo += 1
        if not os.path.exists(os.path.join(AQUI, "cd_tool.py")):
            raise SystemExit("Falta o cd_tool.py na pasta do kit.")
        original = os.path.join(g, "scripts", "psp_us.txt")
        garantir(iso, "*global/scripts/psp_us.txt", original)
        rodar("cd_tool.py", "texto-importar", original, TRADUCAO, os.path.join(glob_mod, "scripts", "psp_us.txt"))
    n = sum(len(f) for _, _, f in os.walk(MOD))
    if not n:
        raise SystemExit("Nenhuma opção ligada: nada para colocar na ISO.")
    print("[%d] Montando a ISO nova (%d arquivos trocados)..." % (passo, n))
    passo += 1
    extras = achar_extras() if escolha["rath_fa"] else None
    parcial = destino
    if escolha["rath_fa"]:
        parcial = os.path.splitext(destino)[0] + ".sem_rath.tmp.iso"
    rodar("cd_iso.py", iso, parcial, MOD)
    if escolha["rath_fa"]:
        print("[%d] Rath e Quatro Braços (pode levar alguns minutos)..." % passo); passo += 1
        try:
            rodar("cd_quatro.py", extras[0], extras[1], parcial, destino, "--slots",
                  *(["--cheats"] if escolha["cheats"] else []))
        finally:
            if os.path.exists(parcial):
                os.remove(parcial)
    if escolha["camera"]:
        print("[%d] Câmera afastada..." % passo); passo += 1
        rodar("cd_camera.py", destino, DISTANCIA_CAMERA)
    print("\nPronto! Abra no PPSSPP: %s" % destino)
    if escolha["rath_fa"]:
        print("Rath e Quatro Braços: como Ben, Ben + R + SELECT troca a roda; de novo, volta.")
        print("Antes do evento de Ultimate de uma fase (por exemplo, em Roma), feche a página.")
        if escolha["cheats"]:
            print("No menu de pausa, CHEATS: digite primus (Rath) e classic (Quatro Braços) para desbloquear.")
    print("(carregue o save do próprio jogo, não um save state)")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    faltam = [f for f in FERRAMENTAS if not os.path.exists(os.path.join(AQUI, f))]
    if faltam:
        raise SystemExit("Faltam na pasta do kit: " + ", ".join(faltam))
    print(__doc__.split("USO")[0].strip())
    iso = achar_iso(args)
    if not os.path.isfile(iso):
        raise SystemExit("Arquivo não encontrado: " + iso)
    escolha = {k: padrao for k, _, padrao in OPCOES}
    escolha["traducao"] = os.path.exists(TRADUCAO)      # ligada se a tradução estiver na pasta
    if "--tudo" in sys.argv:
        escolha = {k: True for k in escolha}
        escolha["traducao"] = os.path.exists(TRADUCAO)
        escolha["cheats"] = False                      # trancar o Rath e o Quatro Braços só se a pessoa pedir
        if achar_extras() is None:
            print("  O Rath e o Quatro Braços ficam de fora desta vez.")
            escolha["rath_fa"] = False
    elif not menu(escolha):
        return
    for arg in sys.argv:                                # --sem=vozes,intro desliga opções (com --tudo)
        if arg.startswith("--sem="):
            for k in arg[6:].split(","):
                if k not in escolha:
                    raise SystemExit("Opção desconhecida em --sem: %s (use: %s)" % (k, ", ".join(escolha)))
                escolha[k] = False
    for arg in sys.argv:                                # --com=cheats liga opções (junto com --tudo)
        if arg.startswith("--com="):
            for k in arg[6:].split(","):
                if k not in escolha:
                    raise SystemExit("Opção desconhecida em --com: %s (use: %s)" % (k, ", ".join(escolha)))
                escolha[k] = True
    if escolha["cheats"]:
        escolha["rath_fa"] = escolha["gigante"] = escolha["ben"] = escolha["ultimate"] = True
    if escolha["cheats"] and not escolha["rath_fa"]:
        print("  Os cheats só valem com o Rath e o Quatro Braços: foram desligados.")
        escolha["cheats"] = False
    if escolha["rath_fa"] and escolha["intro"]:
        print("  Rath e Quatro Braços: a animação de transformação da 1ª Ultimate foi desligada (não testada junto).")
        escolha["intro"] = False
    if escolha["rath_fa"] and not (escolha["gigante"] and escolha["ben"] and escolha["ultimate"]):
        print("  Rath e Quatro Braços precisam do Gigante e do Ben com golpes: ligados.")
        escolha["gigante"] = escolha["ben"] = escolha["ultimate"] = True
    if escolha["rath_fa"]:
        sem = [f for f in EXTRAS if not os.path.exists(os.path.join(AQUI, f))]
        if sem:
            raise SystemExit("Faltam na pasta do kit (Rath e Quatro Braços): " + ", ".join(sem))
    if escolha["camera"] and not os.path.exists(os.path.join(AQUI, "cd_camera.py")):
        raise SystemExit("Falta o cd_camera.py na pasta do kit.")
    destino = args[1] if len(args) > 1 else os.path.splitext(iso)[0] + " (Mod).iso"
    extrair(iso)
    montar(iso, escolha, destino)


if __name__ == "__main__":
    main()
