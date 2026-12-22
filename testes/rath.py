"""Teste de entrada, ataques e saída com os scripts lidos da ISO experimental."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import testes as t
import cd_rath as ra


def atalhos_antigos(ds):
    """A ISO ainda tem o atalho antigo (alien + R + SELECT vira Rath/Quatro Braços e Tartagira + SELECT vira o Gigante)?
    O cd_semgigante.py desliga os dois; o kit (cd_kit.py) mantém."""
    funcoes = ra.funcoes(Path(ds).read_bytes())
    chamada = ra.vm.instr(0x07, 6, 0, 0, ra.vm.F_GIG_ENTRAR) + ra.vm.instr(0x20, 6, 8, 0, 7)
    return any(chamada in corpo for corpo, _ in funcoes.values())


def verificar(ds, segurar, efeitos=None):
    m = t.novo_mundo(ds, "terraspin")
    v = m.vm
    g = v.globais
    original = m.hotkeys()
    assert m.T[ra.RATH] == 18 and m.id["waybig"] == 17
    v.chamar(v.funcs[ra.REGISTRO], [])
    forma = g[t.h("gformdata")][18]
    assert forma[0x8a5ef474] == "g_ra" and forma[0x7fb535f8] == "atk_ra.ddf"
    g[0xe6db5005] = {}
    jogador = g[t.h("player")]
    jogador[0x098c5946] = t.Nativa("limpar", lambda p: m.ataques.clear())
    jogador[0xa461848c] = t.Nativa("voz", lambda *a: None)
    g[0x65661824] = t.Nativa("habilidades", lambda *a: None)
    g[0xb73871bc] = t.Nativa("efeitos", lambda *a: None)
    def transformar(*args):
        assert args[2] == t.h("character_rath") and 18 in m.hotkeys()
        # efeito ausente do psp.ddf trava o jogo de verdade
        assert efeitos is None or args[0].to_bytes(4, "little") in efeitos, hex(args[0])
        v.agendar(1.0, args[-1])
    g[0x326f91f9] = t.Nativa("transformacao", transformar)
    v.chamar(v.funcs[ra.vm.F_RODA], [t.Obj("input", btn_r1_cur=segurar), None, None])
    m.botao(select=True)
    m.quadros(2.5)
    antigos = atalhos_antigos(ds)
    if antigos and segurar and ra.SINAL in v.funcs:
        assert m.gcur == m.id["ben"] and m.escala == 1.8, (m.gcur, m.escala, v.erros)
        print("Sinal após carregar: ok")
    m.quadros(7)
    assert not v.erros, v.erros
    if antigos:
        assert m.gcur == (18 if segurar else 17), (m.gcur, m.log)
        assert not m.travado()
        if segurar:
            assert len(m.ataques) == 21, m.ataques
    else:            # cd_semgigante.py: nem o atalho do Rath nem o Gigante existem mais
        assert m.gcur == m.id["terraspin"] and not m.travado() and not m.ataques, (m.gcur, m.log)
    m.botao(select=True)
    m.quadros(8)
    assert not v.erros, v.erros
    assert m.hotkeys() == original and m.gcur != 18 and not m.travado()
    print("Rath" if segurar else "Gigante", "ok")


if __name__ == "__main__":
    iso = Path(sys.argv[1])
    with TemporaryDirectory(dir=iso.parent) as tmp, iso.open("rb") as f:
        indice = ra.cd_iso.listar(f)
        for nome in ("globals.ds", "gld_psp.ds"):
            (Path(tmp)/nome).write_bytes(ra.ler_arquivo(f, indice, "scripts/"+nome))
        t.BASE = tmp + t.os.sep
        efeitos = ra.ler_arquivo(f, indice, "scripts/psp.ddf")
        for segurar in (True, False):
            verificar(str(Path(tmp)/"globals.ds"), segurar, efeitos)
