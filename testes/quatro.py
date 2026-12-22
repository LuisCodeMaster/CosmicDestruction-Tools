"""Entrada, golpes e saída do Rath, do Quatro Braços, do Gigante e da Suprema, no simulador."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import testes as t
from simulador import VM
t.VM = VM
import cd_rath as ra
import cd_quatro as fa


def atalhos_antigos(ds):
    """A ISO ainda tem o atalho antigo (alien + R + SELECT vira Rath/Quatro Braços e Tartagira + SELECT vira o Gigante)?
    O cd_semgigante.py desliga os dois; o kit (cd_kit.py) mantém."""
    funcoes = ra.funcoes(Path(ds).read_bytes())
    chamada = ra.vm.instr(0x07, 6, 0, 0, ra.vm.F_GIG_ENTRAR) + ra.vm.instr(0x20, 6, 8, 0, 7)
    return any(chamada in corpo for corpo, _ in funcoes.values())


def verificar(ds, alien, segurar, efeitos):
    m = t.novo_mundo(ds, "terraspin")
    v, g = m.vm, m.vm.globais
    m.redemoinho = alien == "terraspin"
    hm = m.T[fa.CAMPO_HM]
    m.gcur = m.id["terraspin"] if alien == "terraspin" else hm
    original = m.hotkeys()
    assert m.T[ra.RATH] == 18 and m.T[fa.FA] == fa.NUMERO
    v.chamar(v.funcs[ra.REGISTRO], [])
    dados = g[t.h("gformdata")]
    assert dados[18][0x8a5ef474] == "g_ra" and dados[19][0x8a5ef474] == "g_fa"
    assert dados[19][0x7fb535f8] == "atk_fa.ddf"
    g[0xe6db5005] = {}
    jogador = g[t.h("player")]
    jogador[0x098c5946] = t.Nativa("limpar", lambda p: m.ataques.clear())
    jogador[0xa461848c] = t.Nativa("voz", lambda *a: None)
    g[0x65661824] = t.Nativa("habilidades", lambda *a: None)
    g[0xb73871bc] = t.Nativa("efeitos", lambda *a: None)

    esperado = {("terraspin", True): (18, "character_rath"), ("hm", True): (19, "character_fourarms")}

    def transformar(*args):
        numero, personagem = esperado[alien, segurar]
        assert args[2] == t.h(personagem) and numero in m.hotkeys()
        assert args[0].to_bytes(4, "little") in efeitos, hex(args[0])
        v.agendar(1.0, args[-1])
    g[0x326f91f9] = t.Nativa("transformacao", transformar)

    v.chamar(v.funcs[ra.vm.F_RODA], [t.Obj("input", btn_r1_cur=segurar), None, None])
    m.botao(select=True)
    m.quadros(10)
    assert not v.erros, v.erros
    assert not m.travado()
    antigos = atalhos_antigos(ds)
    if (alien, segurar) in esperado:
        if antigos:
            assert m.gcur == esperado[alien, segurar][0], (m.gcur, m.log)
            assert len(m.ataques) >= 15, m.ataques
        else:                                   # cd_semgigante.py: os atalhos antigos não existem mais
            assert m.gcur not in (17, 18, 19) and not m.ataques, (m.gcur, m.log)
    elif alien == "terraspin":
        assert m.gcur == (m.id["waybig"] if antigos else m.id["terraspin"]), m.gcur
    else:
        assert m.gcur not in (17, 18, 19, hm), m.gcur          # a Suprema do Humungossauro
    m.botao(select=True)
    m.quadros(60)
    assert not v.erros, v.erros
    assert m.hotkeys() == original and m.gcur not in (18, 19) and not m.travado()
    print(alien, "+ R" if segurar else "sem R", "ok")


def evento(ds):
    """Evento de Ultimate da fase: bot?es travados pelo jogo."""
    m = t.novo_mundo(ds, "terraspin")
    v, g = m.vm, m.vm.globais
    hm = m.T[fa.CAMPO_HM]
    ult = g[t.h("gformdata")][hm][t.C.CAMPO_ULT]
    virou = []
    def virar_ult(*a):
        virou.append(1)
        m.gcur = ult
    g[t.h("switch_to_ultimate")] = t.Nativa("switch_to_ultimate", virar_ult)

    def preparar(atual):
        g[t.C.FORMA_ULT], g[t.C.EVENTO_ULT], g[t.C.TRAVA_INPUT] = hm, 1, 1
        m.gcur = atual

    def apertar():
        m.botao(select=True)
        m.quadros(30)
        assert not v.erros, v.erros

    preparar(ult)                       # na Ultimate, travado -> Ben
    apertar()
    assert m.gcur == m.id["ben"] and not g.get(t.C.TRAVA_INPUT), (m.gcur, m.log)
    g[t.C.TRAVA_INPUT] = None           # outro alien -> Ben
    m.gcur = m.id["spidermonkey"]
    apertar()
    assert m.gcur == m.id["ben"], (m.gcur, m.log)
    m.gcur = hm                         # alien do evento -> Ultimate de novo
    apertar()
    assert virou and m.gcur == ult, (m.gcur, m.log)
    # arena com câmera presa: o controle é o F_ZONA
    for atual, esperado in ((ult, m.id["ben"]), (m.id["spidermonkey"], m.id["ben"])):
        preparar(atual)
        g[t.C.TRAVA_INPUT] = None
        g[t.C.ZONA_ATIVA] = True
        m.cb_atual = v.funcs[t.C.F_ZONA]
        apertar()
        assert m.gcur == esperado and not g.get(t.C.ZONA_ATIVA), (m.gcur, m.log)
        assert m.cb_atual is v.funcs[t.h("switch_form_update")], m.cb_atual
    abertas = m.preset_aberto           # Ben consegue abrir a tela de troca durante o evento
    apertar()
    assert m.preset_aberto == abertas + 1, (m.preset_aberto, m.log)
    # a fase chama switch_to_ultimate sem travar nada (luta do Vulkanus, em Roma)
    for forma in (hm, None):
        g[t.C.FORMA_ULT], g[t.C.TRAVA_INPUT], g[t.C.ZONA_ATIVA], g[t.C.EVENTO_ULT] = forma, None, None, None
        m.cb_atual = v.funcs[t.h("switch_form_update")]
        m.gcur = ult
        apertar()
        assert m.gcur == m.id["ben"], (forma, m.gcur, m.log)
        if forma:                       # o alien do evento vira a Ultimate de novo
            m.gcur = hm
            apertar()
            assert m.gcur == ult, (m.gcur, m.log)
    print("evento de Ultimate ok")


def cena_de_roma(tmp):
    """Só o Humungossauro (ou o Ben) começa a cena; com outro alien a luta segue e a fase termina."""
    import cd_eventos as ev
    for atual in ("hm", "ben", "rath"):
        m = t.novo_mundo(str(Path(tmp)/"globals.ds"), "terraspin")
        v, g = m.vm, m.vm.globais
        fase = t.VM([str(Path(tmp)/"globals.ds"), t.BASE + "gld_psp.ds", str(Path(tmp)/"l_romd.ds")])
        hm = m.T[fa.CAMPO_HM]
        m.gcur = {"hm": hm, "ben": m.id["ben"], "rath": 18}[atual]
        vistos, seguiu = [], []
        v.funcs[ev.CENA_ORIG] = g[ev.CENA_ORIG] = t.Nativa("cena", lambda *a: vistos.append(m.gcur))
        v.chamar(fase.funcs[ev.CENA], [])
        assert not v.erros, v.erros
        assert vistos == ([] if atual == "rath" else [m.gcur]), (atual, vistos)
        if atual == "rath":
            assert m.gcur == 18 and g.get(t.C.FORMA_ULT) is None
            g[ev.CONTINUAR_FASE] = t.Nativa("continuar", lambda *a: seguiu.append(1))
            v.chamar(v.funcs[ev.FIM_LUTA], [])
            assert seguiu and not g.get(ev.PULOU) and not v.erros, (seguiu, v.erros)
        print("cena de Roma a partir de", atual, "ok")


def golpe_final(tmp):
    """O golpe final começa sempre com o Humungossauro Supremo."""
    import cd_eventos as ev
    for caso in ("cena pulada", "outro alien no evento", "já na Ultimate"):
        m = t.novo_mundo(str(Path(tmp)/"globals.ds"), "terraspin")
        v, g = m.vm, m.vm.globais
        fase = t.VM([str(Path(tmp)/"globals.ds"), t.BASE + "gld_psp.ds", str(Path(tmp)/"l_romd.ds")])
        for h in (ev.FIM_CENA, ev.FIM_VIRAR_HM, ev.FIM_ULT, ev.FIM_SEGUIR):
            v.funcs[h] = g[h] = fase.funcs[h]
        hm = m.T[fa.CAMPO_HM]
        ult = m.T[ev.CAMPO_ULT_HM]
        vistos = []
        g[ev.FIM_ORIG] = t.Nativa("final", lambda *a: vistos.append(m.gcur))

        def preparo(*a):
            g[t.C.FORMA_ULT], m.gcur = hm, hm
        g[ev.CENA_ORIG] = t.Nativa("preparo", preparo)
        g[t.h("switch_to_ultimate")] = t.Nativa("ult", lambda *a: setattr(m, "gcur", ult))
        g[t.C.FORMA_ULT] = None if caso == "cena pulada" else hm
        g[ev.PULOU] = True if caso == "cena pulada" else None
        m.gcur = ult if caso == "já na Ultimate" else 18
        v.chamar(fase.funcs[ev.FIM_CENA], [None] * fase.npar(ev.FIM_CENA) if hasattr(fase, "npar") else [])
        m.quadros(400)
        assert not v.erros, v.erros
        assert vistos == [ult] and not g.get(ev.PULOU), (caso, vistos, m.gcur, m.log)
        print("golpe final,", caso, "ok")


def cena_pulada(ds):
    """Sem a cena inicial, o SELECT volta para o Ben, até na arena de câmera presa."""
    import cd_eventos as ev
    for zona in (False, True):
        m = t.novo_mundo(ds, "terraspin")
        v, g = m.vm, m.vm.globais
        g[ev.PULOU], g[t.C.FORMA_ULT], m.gcur = True, None, m.id["spidermonkey"]
        if zona:
            g[t.C.ZONA_ATIVA] = True
            m.cb_atual = v.funcs[t.C.F_ZONA]
            m.quadros(10)                               # sem apertar nada, não mexe no controle
            assert m.cb_atual is v.funcs[t.C.F_ZONA], m.cb_atual
        m.botao(select=True)
        m.quadros(30)
        assert not v.erros and m.gcur == m.id["ben"], (zona, m.gcur, v.erros, m.log)
    print("cena pulada: troca de alien ok")


def direcional(ds):
    """Ben num evento em que o jogo não deixa transformar."""
    import cd_eventos as ev
    m = t.novo_mundo(ds, "terraspin")
    v, g = m.vm, m.vm.globais
    g[t.C.FORMA_ULT], m.gcur = m.T[fa.CAMPO_HM], m.id["ben"]
    jogador = g[t.h("player")]
    jogador[t.h("isabletotransform")] = t.Nativa("nao", lambda *a: False)
    virou = []
    g[ev.TRANSFORMAR] = t.Nativa("transformar", lambda x, *a: virou.append(x))
    v.chamar(v.funcs[t.C.F_RODA], [t.Obj("input", **{"btn_r1_cur": False}), None, None])
    controle = t.Obj("input")
    controle[ev.DIRECOES[1]] = True
    v.chamar(v.funcs[t.C.F_RODA], [controle, None, None])
    assert not v.erros and virou == [g[t.h("gformhotkey")][2][t.h("formid")]], (virou, v.erros)
    print("direcional no evento ok")


if __name__ == "__main__":
    iso = Path(sys.argv[1])
    with TemporaryDirectory(dir=iso.parent) as tmp, iso.open("rb") as f:
        indice = ra.cd_iso.listar(f)
        for nome in ("globals.ds", "gld_psp.ds"):
            (Path(tmp)/nome).write_bytes(ra.ler_arquivo(f, indice, "scripts/"+nome))
        t.BASE = tmp + t.os.sep
        efeitos = ra.ler_arquivo(f, indice, "scripts/psp.ddf")
        for alien in ("terraspin", "hm"):
            for segurar in (True, False):
                if alien == 'hm' and segurar and not atalhos_antigos(str(Path(tmp)/"globals.ds")):
                    continue                      # sem o atalho antigo é a Ultimate normal (testes.py cobre)
                verificar(str(Path(tmp)/"globals.ds"), alien, segurar, efeitos)
        import cd_eventos                      # só em ISOs com o experimento dos eventos
        if t.h("cd_romd_pulou_cena").to_bytes(4, "little") not in (Path(tmp)/"globals.ds").read_bytes():
            sys.exit(0)
        evento(str(Path(tmp)/"globals.ds"))
        (Path(tmp)/"l_romd.ds").write_bytes(ra.ler_arquivo(f, indice, fa.FASE_ROMA))
        cena_de_roma(tmp)
        direcional(str(Path(tmp)/"globals.ds"))
        golpe_final(tmp)
        cena_pulada(str(Path(tmp)/"globals.ds"))


