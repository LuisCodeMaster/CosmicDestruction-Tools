"""Quatro Braços e Rath nos slots 1 e 2, sem descarregar: carga só na 1ª vez, depois só troca quem aparece."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import testes as t
import cd_rath as ra
import cd_paginas as pg


def verificar(ds):
    m = t.novo_mundo(ds, "terraspin")
    v, g = m.vm, m.vm.globais
    cargas = []

    def carregar(*args):                  # a rotina de carga do jogo: formids da lista, avisa no fim
        lista = g[pg.LISTA]
        hk = g[t.h("gformhotkey")]
        cargas.append([lista.get(i) for i in range(1, 5)])
        for i in range(1, 5):
            hk[i][t.h("formid")] = lista.get(i)
        v.agendar(1.0, g[pg.CALLBACK])
    g[pg.CARREGA] = v.funcs[pg.CARREGA] = t.Nativa("carregar", carregar)

    def apertar():
        v.chamar(v.funcs[ra.vm.F_RODA], [t.Obj("input", btn_r1_cur=True), None, None])
        m.botao(select=True)
        m.quadros(12)
        assert not v.erros and not m.travado(), (v.erros, m.log[-6:])

    m.gcur = m.id["ben"]
    original = m.hotkeys()
    apertar()
    assert m.hotkeys() == [19, 18, original[2], original[3]], m.hotkeys()
    assert cargas == [[19, 18, None, None]], cargas
    apertar()
    assert m.hotkeys() == original and len(cargas) == 1, (m.hotkeys(), cargas)
    apertar()
    assert m.hotkeys() == [19, 18, original[2], original[3]] and len(cargas) == 1, (m.hotkeys(), cargas)
    print("1ª vez carrega só os dois pacotes; depois só troca quem aparece: ok")

    # Ultimate do mod em andamento: não abre
    apertar()
    assert m.hotkeys() == original
    g[ra.vm.ATIVA] = True
    apertar()
    assert m.hotkeys() == original, m.hotkeys()
    g[ra.vm.ATIVA] = None
    print("não abre com a Ultimate do mod em andamento: ok")

    # fim da fase com a página 2 aberta: a roda volta ao normal e as marcas são limpas
    apertar()
    assert m.hotkeys()[:2] == [19, 18]
    original_fim = ra.vm.crc("cd_ax_paginas_%08x" % pg.FIM_DA_FASE)
    g[original_fim] = v.funcs[original_fim] = t.Nativa("fim original", lambda *a: None)
    v.chamar(v.funcs[pg.FIM_DA_FASE], [])
    assert not v.erros, v.erros
    assert m.hotkeys() == original, m.hotkeys()
    assert g.get(pg.ATIVA2) is None and g.get(pg.CARREGADA) is None
    print("fim da fase devolve a roda e limpa as marcas: ok")

    # começo de um evento de Ultimate com a página 2 aberta: a página fecha antes de o jogo guardar/procurar na roda
    g[pg.ATIVA2] = None
    m.gcur = m.id["ben"]
    antes_evento = m.hotkeys()
    apertar()
    assert m.hotkeys()[:2] == [19, 18], m.hotkeys()
    n_cargas = len(cargas)
    copia = ra.vm.crc("cd_ax_evento_%08x" % pg.GUARDA_DA_RODA)
    vistos = []
    g[copia] = v.funcs[copia] = t.Nativa("guarda original", lambda *a: vistos.append(m.hotkeys()))
    v.chamar(v.funcs[pg.GUARDA_DA_RODA], [])
    assert not v.erros, v.erros
    assert vistos == [antes_evento], (vistos, antes_evento)   # a guarda original já viu a roda normal
    assert m.hotkeys() == antes_evento and g.get(pg.ATIVA2) is None, m.hotkeys()
    apertar()                                            # e a página abre de novo depois, sem carregar outra vez
    assert m.hotkeys()[:2] == [19, 18] and len(cargas) == n_cargas, (m.hotkeys(), cargas)
    apertar()
    print("evento de Ultimate fecha a página antes de guardar a roda: ok")

    # roda incompleta (slot vazio) ou repetida: não troca
    hk = g[t.h("gformhotkey")]
    hk[2][t.h("formid")] = None
    apertar()
    assert hk[1][t.h("formid")] == original[0], "trocou com a roda incompleta"
    hk[2][t.h("formid")] = original[0]
    apertar()
    assert hk[1][t.h("formid")] == original[0] and hk[2][t.h("formid")] == original[0]
    print("roda incompleta ou repetida: nada acontece: ok")


if __name__ == "__main__":
    iso = Path(sys.argv[1])
    with TemporaryDirectory(dir=iso.parent) as tmp, iso.open("rb") as f:
        indice = ra.cd_iso.listar(f)
        for nome in ("globals.ds", "gld_psp.ds"):
            (Path(tmp)/nome).write_bytes(ra.ler_arquivo(f, indice, "scripts/"+nome))
        t.BASE = tmp + t.os.sep
        verificar(str(Path(tmp)/"globals.ds"))
