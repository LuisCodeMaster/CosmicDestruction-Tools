"""Chama e XLR8 na segunda página da roda: aliens carregados e qual corpo cada cadastro usa."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import testes as t
import cd_rath as ra
import cd_novos as nv
t_Nativa = t.Nativa
t_h = t.h


def verificar(ds):
    m = t.novo_mundo(ds, "terraspin")
    v, g = m.vm, m.vm.globais
    gform = g[t.h("gformdata")]
    sf, sm = m.T[nv.NOVOS[0][1]], m.T[nv.NOVOS[1][1]]
    usados = []
    g[nv.ORIGINAL] = v.funcs[nv.ORIGINAL] = t.Nativa(
        "carregar", lambda *a: usados.append((gform[sf].get(nv.ARQUIVO), gform[sm].get(nv.ARQUIVO))))

    def apertar():
        v.chamar(v.funcs[ra.vm.F_RODA], [t.Obj("input", btn_r1_cur=True), None, None])
        m.botao(select=True)
        m.quadros(120)
        assert not v.erros and not m.travado(), (v.erros, m.log[-6:])
        v.chamar(v.funcs[nv.CARREGA], [])            # o motor chama depois de descarregar
        assert not v.erros, v.erros
        return usados[-1]

    m.gcur = m.id["ben"]
    original = m.hotkeys()
    assert apertar() == ("g_ht", "g_xl")
    assert m.hotkeys() == [19, 18, sf, sm], m.hotkeys()
    assert apertar() == ("g_sf", "g_sm")
    assert m.hotkeys() == original, m.hotkeys()
    print("página 2 com os corpos novos, página 1 com os originais: ok")

    # a página só abre sem Ultimate do mod em andamento
    m.gcur = m.id["ben"]
    antes = m.hotkeys()
    g[ra.vm.ATIVA] = True
    apertar()
    assert m.hotkeys() == antes, "abriu a página com Ultimate do mod ativa"
    g[ra.vm.ATIVA] = None
    print("página não abre durante a Ultimate do mod: ok")

    # na página 2, SELECT com Chama ou XLR8 só volta ao Ben
    apertar()
    chamadas = []
    g[ra.vm.FUNC_DESTRANSF] = t_Nativa("volta", lambda *a: chamadas.append(a))
    for nome in ("swampfire", "spidermonkey"):
        m.gcur = m.id[nome]
        chamadas.clear()
        m.botao(select=True)
        m.quadros(30)
        assert chamadas and not v.erros, (nome, chamadas, v.erros)
    m.gcur = m.id["ben"]
    apertar()                                  # fecha a página de novo
    g[ra.vm.FUNC_DESTRANSF] = None
    for trava in (ra.vm.TRAVA_INPUT, ra.vm.TRAVA_MOD, t.C.TRANSF_EM_CURSO):
        g[trava] = None
    print("SELECT na página 2 só volta ao Ben: ok")

    # roda corrompida (alien repetido): é recomposta com a padrão, e nada é guardado
    m.gcur = m.id["ben"]
    hk = g[t_h("gformhotkey")]
    for n, alien in enumerate((5, 9, 4, 9), 1):
        hk[n][t_h("formid")] = alien
    apertar()
    assert m.hotkeys() == [m.id["bigchill"], 9, 4, 1], m.hotkeys()
    for n, alien in enumerate((5, 9, None, None), 1):        # slots vazios não são "repetidos"
        hk[n][t_h("formid")] = alien
    apertar()
    assert m.hotkeys()[:2] == [19, 18], m.hotkeys()
    m.gcur = m.id["ben"]
    apertar()
    assert m.hotkeys()[:2] == [5, 9], m.hotkeys()
    print("roda com alien repetido é recomposta: ok")

    if t.os.environ.get("COM_FICHA") != "1":
        print("ficha rápida: desligada de propósito (a 21ª ficha do psp.ddf trava os inimigos)")
        return
    fichas = []
    g[0x326f91f9] = t.Nativa("trocar", lambda *a: fichas.append(a[0]))
    for nativa in (0xb73871bc, 0x65661824, 0xe09ac1dd, 0x8a6bfd0f):
        g[nativa] = t.Nativa("nada", lambda *a: None)
    for metodo in (0x098c5946, 0xa461848c, 0xf65d9a9d, 0x9af0572e):
        g[t.h("player")][metodo] = t.Nativa("nada", lambda *a: None)
    for esperada, pagina in ((nv.FICHA_SM, 0), (nv.FICHA_XLR8, 1), (nv.FICHA_SM, 2)):
        if pagina:
            m.gcur = m.id["ben"]
            apertar()
        v.chamar(v.funcs[nv.VIRAR_SM], [])
        assert not v.erros and fichas[-1] == esperada, (v.erros, fichas)
    print("ficha rápida só na página 2: ok")


if __name__ == "__main__":
    iso = Path(sys.argv[1])
    with TemporaryDirectory(dir=iso.parent) as tmp, iso.open("rb") as f:
        indice = ra.cd_iso.listar(f)
        for nome in ("globals.ds", "gld_psp.ds"):
            (Path(tmp)/nome).write_bytes(ra.ler_arquivo(f, indice, "scripts/"+nome))
        t.BASE = tmp + t.os.sep
        verificar(str(Path(tmp)/"globals.ds"))




