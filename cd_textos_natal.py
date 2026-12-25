"""Legendas de Natal: troca textos do global/scripts/psp_us.txt por outros, a partir de um arquivo de textos.

Uso:
  python cd_textos_natal.py entrada.iso saida.iso [traducao_natal_pt.txt]
  python cd_textos_natal.py conferir entrada.iso [traducao_natal_pt.txt]     (só confere, não grava)

O arquivo de textos (traducao_natal_pt.txt, fica fora do GitHub como a tradução: deriva do texto do jogo) tem
uma linha por texto: código (8 dígitos hex, o mesmo do psp_us.txt) | texto novo. Linhas com # são comentários.
Símbolos de botão são escritos como \\xNN. As marcas de tempo das legendas ({3.5} = tempo de cada trecho,
[5] = duração total) e os símbolos de botão têm que ser os mesmos do texto original, na mesma ordem: senão a
legenda sai fora de sincronia com a fala (que continua em inglês) ou o botão some da dica.
"""
import re
import sys
from pathlib import Path

import cd_rath as ra
import cd_textos_aliens as T

exigir = ra.exigir
ARQUIVO_PADRAO = "traducao_natal_pt.txt"
MARCAS = re.compile(r"\{[^}]*\}|\[[^\]]*\]|[\x00-\x1f\x7f-\x9f]")
# Tamanho do psp_us.txt: SEM limite. A hipótese de um espaço fixo de ~0x16000 bytes nunca se confirmou (o
# travamento dos testes 24/25 era a fonte, ver cd_fonte.py; no teste 25 um texto de 92.015 bytes carregou e
# apareceu, e o teste 31 roda com 93.223). Os textos que o arquivo de Natal não troca ficam como na tradução
# (os do menu de melhorias não são mais encurtados). Se um dia o jogo travar ao carregar os textos, o tamanho
# (impresso ao gerar) é o primeiro suspeito.


def ler_textos(caminho):
    """{código: texto} do arquivo de textos."""
    saida = {}
    for n, linha in enumerate(Path(caminho).read_text(encoding="utf-8").splitlines(), 1):
        if not linha.strip() or linha.startswith("#"):
            continue
        cod, sep, texto = linha.partition("|")
        exigir(sep and re.fullmatch(r"[0-9a-f]{8}", cod) and texto.strip(), "Linha %d sem 'código|texto'" % n)
        texto = re.sub(r"\\x([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), texto)
        exigir(int(cod, 16) not in saida, "Código %s repetido (linha %d)" % (cod, n))
        saida[int(cod, 16)] = texto
    return saida


def aplicar(original, textos):
    """(psp_us.txt novo, problemas). Problemas = [(código, motivo)]; com algum problema, nada é trocado."""
    regs = T.registros(original)
    codigos = {h for h, _ in regs}
    problemas = []
    for h, novo in textos.items():
        if h not in codigos:
            problemas.append((h, "código não existe no texto do jogo"))
            continue
        velho = next(s for c, s in regs if c == h)
        if MARCAS.findall(velho) != MARCAS.findall(novo):
            problemas.append((h, "marcas diferentes: %s -> %s" % (MARCAS.findall(velho), MARCAS.findall(novo))))
        try:
            novo.encode("latin-1")
        except UnicodeEncodeError as e:
            problemas.append((h, "caractere fora do Latin-1: %r" % novo[e.start:e.end]))
    if problemas:
        return None, problemas
    novos = [(h, textos.get(h, s)) for h, s in regs]
    saida = T.montar(original[:4], novos)
    exigir(T.registros(saida) == novos, "Texto remontado inválido")
    return saida, []


def saidas(f, indice, caminho=ARQUIVO_PADRAO):
    """{caminho na ISO: psp_us.txt novo} (para o cd_xlr8_poe.gerar). Sem o arquivo de textos, nada."""
    if not Path(caminho).exists():
        return {}, "sem %s (legendas de Natal não aplicadas)" % caminho
    textos = ler_textos(caminho)
    novo, problemas = aplicar(ra.ler_arquivo(f, indice, T.ARQUIVO), textos)
    exigir(not problemas, "Legendas de Natal com problemas: %s" % "; ".join("%08x %s" % p for p in problemas))
    return {ra.caminho(T.ARQUIVO): novo}, "%d legendas de Natal (texto com %d bytes)" % (len(textos), len(novo))


def main():
    import cd_iso
    args = sys.argv[1:]
    if len(args) in (2, 3) and args[0] == "conferir":
        indice, original = T.ler(args[1])
        textos = ler_textos(args[2] if len(args) == 3 else ARQUIVO_PADRAO)
        _, problemas = aplicar(original, textos)
        for h, motivo in problemas:
            print("%08x: %s" % (h, motivo))
        print("%d textos, %d com problema" % (len(textos), len(problemas)))
        sys.exit(1 if problemas else 0)
    if len(args) not in (2, 3):
        print(__doc__)
        sys.exit(1)
    with open(args[0], "rb") as f:
        indice = cd_iso.listar(f)
        novos, texto = saidas(f, indice, args[2] if len(args) == 3 else ARQUIVO_PADRAO)
    print(texto)
    ra.gravar(Path(args[0]), Path(args[1]), indice, novos, ())


if __name__ == "__main__":
    main()
