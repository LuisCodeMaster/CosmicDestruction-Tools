"""Rath e Quatro Braços só aparecem na roda depois dos cheats primus e classic (cd_quatro.py --slots --cheats)."""
import struct
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import testes as t
import cd_cheats
import cd_rath as ra
import cd_scripts as vm


def frontend_ok(f, indice):
    """Só quatro instruções do cheatentered mudam: as condições de plataforma e os índices 9 -> 18 e 19."""
    original = ra.funcoes(ra.ler_arquivo(f, indice, "scripts/frontend.ds"))[cd_cheats.CHEATENTERED][0]
    # a ISO de entrada do teste já tem o frontend novo: confere o que o código faz, instrução por instrução
    ops = vm.ops_de(original)
    for codigo, forma in cd_cheats.FORMAS:
        k = next(j for j, o in enumerate(ops) if o[1] == 0x04 and o[3].split(b"\0")[0] == codigo.encode())
        trecho = ops[k:k + 34]
        ou = [o for o in trecho if o[1] == 0x15 and o[2] == (14, 16, 17)]
        sempre = [o for o in trecho if o[1] == 0x02 and o[2] == (17, 1, 0)]
        indice_f = [o for o in trecho if o[1] == 0x03 and o[3] == (struct.unpack("<I", struct.pack("<f", float(forma)))[0],)]
        assert not ou and sempre and indice_f, (codigo, "o código não foi liberado para o PSP")
    print("primus e classic: sem checar a plataforma, ligam unlocked[18] e unlocked[19]: ok")


def verificar(ds):
    m = t.novo_mundo(ds, "terraspin")
    v, g = m.vm, m.vm.globais
    unlocked = {}
    g[t.h("postmission")] = {t.h("unlocked"): unlocked}

    def apertar():
        v.chamar(v.funcs[ra.vm.F_RODA], [t.Obj("input", btn_r1_cur=True), None, None])
        m.botao(select=True)
        m.quadros(120)
        assert not v.erros, v.erros
        assert not m.travado(), m.log[-6:]

    v.chamar(v.funcs[ra.REGISTRO], [])
    m.gcur = m.id["ben"]
    original = m.hotkeys()

    apertar()                                              # nenhum cheat: nada muda
    assert m.hotkeys() == original and not any("carrega" in x for x in m.log), (m.hotkeys(), m.log)
    print("sem cheat: R + SELECT não abre a página: ok")

    unlocked[18] = 1                                       # primus (Rath)
    apertar()
    assert m.hotkeys() == [original[0], 18, original[2], original[3]], m.hotkeys()
    apertar()
    assert m.hotkeys() == original, m.hotkeys()
    print("só o Rath liberado: slot 2 = Rath, o resto como estava, e volta: ok")

    unlocked.clear()
    unlocked[19] = 1                                       # classic (Quatro Braços)
    apertar()
    assert m.hotkeys() == [19, original[1], original[2], original[3]], m.hotkeys()
    apertar()
    assert m.hotkeys() == original, m.hotkeys()
    print("só o Quatro Braços liberado: slot 1 = Quatro Braços, o resto como estava, e volta: ok")

    unlocked[18] = 1
    apertar()
    assert m.hotkeys()[:2] == [19, 18], m.hotkeys()
    apertar()
    assert m.hotkeys() == original, m.hotkeys()
    print("os dois liberados: os dois na roda, e volta: ok")

    # o atalho antigo (alien + R + SELECT) não pode furar o cheat
    unlocked.clear()
    antes = list(m.log)
    m.gcur = m.id["terraspin"]
    v.chamar(v.funcs[ra.vm.F_RODA], [t.Obj("input", btn_r1_cur=True), None, None])
    m.botao(select=True)
    m.quadros(40)
    assert not v.erros and m.gcur == m.id["terraspin"], (m.gcur, m.log[len(antes):])
    print("Tartagira + R + SELECT sem cheat não vira Rath: ok")


if __name__ == "__main__":
    iso = Path(sys.argv[1])
    with TemporaryDirectory(dir=iso.parent) as tmp, iso.open("rb") as f:
        indice = ra.cd_iso.listar(f)
        for nome in ("globals.ds", "gld_psp.ds"):
            (Path(tmp)/nome).write_bytes(ra.ler_arquivo(f, indice, "scripts/"+nome))
        t.BASE = tmp + t.os.sep
        frontend_ok(f, indice)
        verificar(str(Path(tmp)/"globals.ds"))
