"""Especial do Alien X no simulador: comando, vídeo pedido e quem é eliminado ao final."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import zlib

import testes as t
import cd_rath as ra
import cd_alienx as ax


def t_h(s):
    return zlib.crc32(s.encode())


def crc(s):
    return zlib.crc32(s.encode())


def verificar(ds):
    m = t.novo_mundo(ds, "terraspin")
    v, g = m.vm, m.vm.globais
    pedidos, mortos = [], []
    g[ax.PLAYMOVIE] = t.Nativa("playmovie", lambda *a: pedidos.append(a[:2]))
    m.gcur = m.id["ben"]

    def quadro(**botoes):
        entrada = t.Obj("input")
        for campo, valor in botoes.items():
            entrada[{"r": ax.BOTAO_R, "baixo": ax.BOTAO_BAIXO}[campo]] = valor
        v.chamar(m.cb_atual, [entrada, None, None])
        assert not v.erros, v.erros

    quadro(baixo=True)                       # sem R: nada
    m.gcur = m.id["spidermonkey"]
    quadro(r=True, baixo=True)               # só como Ben
    assert not pedidos
    m.gcur = m.id["ben"]
    quadro(r=True, baixo=True)
    quadro(r=True, baixo=True)               # não repete com o vídeo tocando
    assert pedidos == [("fmv/alienx", ax.ACABOU)], pedidos

    mortos.clear()
    g[t_h("overlay")][crc("ismovieplaying")] = t.Nativa("tocando", lambda *a: tocando[0])
    tocando = [True]

    def personagem(nome, morto=False):
        pessoa = t.Obj(nome)
        pessoa[crc("isdead")] = t.Nativa("isdead", lambda *a: morto)
        pessoa[crc("kill")] = t.Nativa("kill", lambda *a: mortos.append(nome))
        obj = t.Obj("obj_" + nome)
        obj[crc("person")] = t.Nativa("person", lambda *a: pessoa)
        return obj

    # capangas nascem pelas funções do jogo (a parte original é trocada por um registro)
    nasceu = []
    funcoes = ra.funcoes(Path(ds).read_bytes())
    capangas = [h for h in funcoes if crc("cd_ax_global_%08x" % h) in funcoes]
    assert len(capangas) == 27, len(capangas)
    for k, h in enumerate(capangas[:3]):
        g[crc("cd_ax_global_%08x" % h)] = t.Nativa("original", lambda ai, *a: nasceu.append(ai))
        v.funcs[crc("cd_ax_global_%08x" % h)] = g[crc("cd_ax_global_%08x" % h)]
        v.chamar(v.funcs[h], [personagem("capanga%d" % k, morto=(k == 1))])
    assert not v.erros and len(nasceu) == 3, v.erros
    g[crc("iscreated")] = t.Nativa("iscreated", lambda *a: True)
    for _ in range(3):                      # enquanto o vídeo toca, ninguém morre
        m.vm.avancar(2)
    assert not mortos and not v.erros, (mortos, v.erros)
    tocando[0] = False                      # o jogo não avisou: o relógio percebe
    m.vm.avancar(3)
    assert not v.erros and sorted(mortos) == ["capanga0", "capanga2"], (mortos, v.erros)
    assert not m.travado()
    # com capanga anotado: toca o Alien X e elimina já no aperto do botão
    v.chamar(v.funcs[capangas[0]], [personagem("novo")])
    m.cb_atual = v.funcs[t_h("switch_form_update")]
    m.gcur = m.id["ben"]
    quadro(r=True, baixo=True)
    assert pedidos[-1] == ("fmv/alienx", ax.ACABOU) and mortos[-1] == "novo", (pedidos, mortos)
    mortos.pop()
    v.chamar(v.funcs[ax.ACABOU], [])
    # com chefe na tela o vídeo toca, mas ninguém é eliminado
    v.chamar(v.funcs[capangas[0]], [personagem("da_luta_do_chefe")])
    g[ax.BARRA_DO_CHEFE] = True
    antes = len(mortos)
    m.cb_atual, m.gcur = v.funcs[t_h("switch_form_update")], m.id["ben"]
    quadro(r=True, baixo=True)
    v.chamar(v.funcs[ax.ACABOU], [])
    assert len(mortos) == antes and pedidos[-1][0] == "fmv/alienx" and not m.travado(), mortos
    g[ax.BARRA_DO_CHEFE] = None
    pedidos.pop()
    quadro(r=True, baixo=True)               # de novo, sem ninguém: o mesmo vídeo
    assert pedidos[-1][0] == "fmv/alienx" and len(pedidos) == 3, pedidos
    v.chamar(v.funcs[ax.ACABOU], [])        # aviso atrasado do jogo não repete
    assert len(mortos) == 3 and mortos[-1] == "da_luta_do_chefe" and not v.erros, mortos
    print("Alien X ok: eliminados", mortos)


if __name__ == "__main__":
    iso = Path(sys.argv[1])
    with TemporaryDirectory(dir=iso.parent) as tmp, iso.open("rb") as f:
        indice = ra.cd_iso.listar(f)
        for nome in ("globals.ds", "gld_psp.ds"):
            (Path(tmp)/nome).write_bytes(ra.ler_arquivo(f, indice, "scripts/"+nome))
        t.BASE = tmp + t.os.sep
        if ax.ELIMINA not in ra.funcoes((Path(tmp)/"globals.ds").read_bytes()):
            print("Alien X só com o vídeo (sem eliminação): nada mais a conferir aqui")
            sys.exit(0)
        verificar(str(Path(tmp)/"globals.ds"))
