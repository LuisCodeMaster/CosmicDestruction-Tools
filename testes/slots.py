"""Segunda página da roda (R + SELECT) e Rath / Quatro Braços como aliens comuns, no simulador."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import testes as t
import cd_rath as ra
import cd_slots


def verificar(ds):
    m = t.novo_mundo(ds, "terraspin")
    v, g = m.vm, m.vm.globais

    def apertar(r=False):
        v.chamar(v.funcs[ra.vm.F_RODA], [t.Obj("input", btn_r1_cur=r), None, None])
        m.botao(select=True)
        m.quadros(120)
        assert not v.erros, v.erros
        assert not m.travado()

    v.chamar(v.funcs[ra.REGISTRO], [])
    m.gcur = m.id["ben"]
    original = m.hotkeys()
    apertar(r=True)
    assert m.hotkeys()[:2] == [19, 18] and m.hotkeys()[2:] == original[2:], m.hotkeys()
    apertar(r=True)
    assert m.hotkeys() == original, m.hotkeys()
    print("troca de página ok")

    for alien in (18, 19):
        antes = m.dpad
        m.gcur = alien
        m.botao()                       # um quadro comum: o direcional tem de ser ouvido
        assert m.dpad > antes and not v.erros, (alien, m.dpad, v.erros)
        apertar()
        assert m.gcur == m.id["ben"], (alien, m.gcur, m.log)
        print("alien", alien, "direcional e SELECT ok")


if __name__ == "__main__":
    iso = Path(sys.argv[1])
    with TemporaryDirectory(dir=iso.parent) as tmp, iso.open("rb") as f:
        indice = ra.cd_iso.listar(f)
        for nome in ("globals.ds", "gld_psp.ds"):
            (Path(tmp)/nome).write_bytes(ra.ler_arquivo(f, indice, "scripts/"+nome))
        t.BASE = tmp + t.os.sep
        verificar(str(Path(tmp)/"globals.ds"))
