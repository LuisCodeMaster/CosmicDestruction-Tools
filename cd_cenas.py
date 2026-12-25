"""Converte os vídeos das cenas (fmv/*.pmf) para MP4, com áudio e com as legendas atuais desenhadas por cima,
para conferir como as falas estão ficando sem precisar jogar.

Uso:
  python cd_cenas.py ISO [--so-legendadas] [--video NOME] [--sem-arquivo-natal]

  --so-legendadas      só os vídeos que têm legenda (pula logotipos e vídeos bônus: mais rápido)
  --video NOME         só um vídeo (ex.: romd_a)
  --sem-arquivo-natal  usa só o texto da ISO (sem aplicar o traducao_natal_pt.txt por cima)

Saída: pasta cenas/ do projeto (fica fora do GitHub: são arquivos do jogo), um MP4 por vídeo (480x272, como no
PSP) e o cenas/LEIA.txt com a lista. O texto vem do psp_us.txt da ISO com o traducao_natal_pt.txt aplicado por
cima, então dá para ver uma fala nova ANTES de gerar a ISO.

Como as legendas dos vídeos funcionam no jogo:
  - cada fase (missions.ddf) diz o vídeo de abertura e o de encerramento (+240 premovie, +304 premovieb,
    +384 postmovie, +448 postmovieb: nomes "fmv\\l_xxx\\yyy") e até duas legendas por vídeo, tocadas uma depois
    da outra (+368/+372, +380, +512/+516, +520/+524: códigos de texto do psp_us.txt);
  - outros vídeos são tocados pelos scripts: 0x4b7e7ca5("fmv/l_pari/pari_b", código da legenda);
  - marcas de tempo: texto seguido de {n} = o texto aparece por n segundos; {n} sem texto antes = pausa.
O áudio (ATRAC3+, pacotes privados 0xBD do PSMF) é extraído aqui e posto num .at3 (WAV com ATRAC3+), porque o
ffmpeg não o acha sozinho dentro do .pmf.
"""
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import cd_iso
import cd_rath as ra
import cd_textos_aliens as T

AQUI = Path(__file__).resolve().parent
PASTA = AQUI / "cenas"
FONTE = ra.PPSSPP / "assets" / "Roboto_Condensed-Bold.ttf"
CAMPOS_MISSAO = [(240, (368, 372)), (304, (380,)), (384, (512, 516)), (448, (520, 524))]
import cd_legendas
TAMANHO_FONTE = round(20 * cd_legendas.ESCALA_VIDEOS)   # o "big" (20 px) x a escala só dos vídeos (cd_legendas.py)
FUNCAO_VIDEO = "4b7e7ca5"   # globals.ds: toca um vídeo com a legenda (caminho, código)


# ---------- áudio ----------

def audio_at3(pmf):
    """WAV com ATRAC3+ (.at3) a partir dos pacotes de áudio do PSMF, ou None se não houver áudio."""
    p = struct.unpack_from(">I", pmf, 8)[0]
    fluxo = bytearray()
    while p + 4 <= len(pmf):
        if pmf[p:p + 3] != b"\0\0\1":
            p += 1
            continue
        sid = pmf[p + 3]
        if sid == 0xBA:
            p += 14 + (pmf[p + 13] & 7)
            continue
        if sid == 0xB9:
            break
        n = struct.unpack_from(">H", pmf, p + 4)[0]
        if sid == 0xBD:
            carga = pmf[p + 9 + pmf[p + 8]:p + 6 + n]
            if carga and carga[0] == 0:            # canal de áudio 0: 4 bytes de cabeçalho + quadros
                fluxo += carga[4:]
        p += 6 + n
    if len(fluxo) < 8 or fluxo[:2] != b"\x0f\xd0":
        return None
    cab = struct.unpack_from(">H", fluxo, 2)[0]
    tam = (cab & 0x3FF) * 8 + 8
    canais = (cab >> 10) & 7
    taxa = {0: 32000, 1: 44100, 2: 48000}.get((cab >> 13) & 7, 44100)
    quadros, q = [], 0
    while q + 8 + tam <= len(fluxo) and fluxo[q:q + 2] == b"\x0f\xd0":
        quadros.append(bytes(fluxo[q + 8:q + 8 + tam]))
        q += 8 + tam
    dados = b"".join(quadros)
    guid = bytes.fromhex("bfaa23e958cb7144a119fffa01e4ce62")      # ATRAC3+
    fmt = (struct.pack("<HHIIHH", 0xFFFE, canais, taxa, tam * taxa // 2048, tam, 0) +
           struct.pack("<HHI", 34, 2048, 3 if canais == 2 else 4) + guid + struct.pack("<H", 1) +
           struct.pack(">H", cab) + bytes(8))
    return (b"RIFF" + struct.pack("<I", 4 + 8 + len(fmt) + 8 + len(dados)) + b"WAVE" +
            b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", len(dados)) + dados), tam


# ---------- legendas ----------

def trechos(texto, inicio=0.0):
    """([(início, fim, frase)], instante final) pelas marcas {n} (ver o topo do arquivo)."""
    saida, t, frase = [], inicio, None
    for parte in re.split(r"(\{[^}]*\}|\[[^\]]*\])", texto):
        if not parte:
            continue
        if parte.startswith("{"):
            try:
                d = float(parte[1:-1])
            except ValueError:
                continue
            if frase and frase.strip():
                saida.append((t, t + d, frase.strip()))
            frase = None
            t += d
        elif parte.startswith("["):
            continue
        else:
            frase = parte
    if frase and frase.strip():                    # frase sem duração no fim: 3 s
        saida.append((t, t + 3, frase.strip()))
        t += 3
    return saida, t


def videos_e_legendas(f, indice, textos):
    """{"l_pari/pari_c": [códigos das legendas]} pelo missions.ddf e pelos scripts."""
    mapa = {}
    regs = ra.registros_ddf(ra.ler_arquivo(f, indice, "scripts/missions.ddf"), "<")
    for _, r in regs.values():
        if len(r) < 600:
            continue
        for p_video, p_legs in CAMPOS_MISSAO:
            nome = r[p_video:p_video + 64].split(b"\0")[0]
            if nome.startswith(b"fmv\\"):
                v = nome.decode("latin-1")[4:].replace("\\", "/").lower()
                mapa[v] = [c for c in (struct.unpack_from("<I", r, p)[0] for p in p_legs) if c in textos]
    # vídeos tocados pelos scripts: "fmv/..." seguido do código da legenda na chamada 0x4b7e7ca5
    import tempfile
    for n, (_, lba, t) in sorted(indice.items()):
        if not n.endswith(".ds"):
            continue
        f.seek(lba * 2048)
        d = f.read(t)
        if b"fmv/" not in d:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "x.ds"
            arq.write_bytes(d)
            subprocess.run([sys.executable, str(AQUI / "cd_scripts.py"), "desmontar", str(arq),
                            str(Path(tmp) / "x.txt")], capture_output=True)
            linhas = (Path(tmp) / "x.txt").read_text(encoding="utf-8", errors="replace").splitlines()
        for k, lin in enumerate(linhas):
            m = re.search(r'"fmv/([^"]+)"', lin)
            if not m:
                continue
            for lin2 in linhas[k + 1:k + 6]:
                m2 = re.search(r"= 0x([0-9a-f]{8})\s*$", lin2)
                if m2 and int(m2.group(1), 16) in textos:
                    mapa.setdefault(m.group(1).lower(), []).append(int(m2.group(1), 16))
                    break
    return mapa


def tempo_ass(t):
    return "%d:%02d:%05.2f" % (t // 3600, t % 3600 // 60, t % 60)


def arquivo_ass(falas):
    linhas = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 480", "PlayResY: 272", "WrapStyle: 0", "",
              "[V4+ Styles]",
              "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Italic, "
              "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV",
              "Style: Jogo,Roboto Condensed,%d,&H00FFFFFF,&H00000000,&H80000000,-1,0,1,1.5,0,2,56,56,30"
              % TAMANHO_FONTE, "",
              "[Events]", "Format: Layer, Start, End, Style, Text"]
    for ini, fim, frase in falas:
        linhas.append("Dialogue: 0,%s,%s,Jogo,%s" % (tempo_ass(ini), tempo_ass(fim),
                                                     frase.replace("\n", "\\N").replace("{", "(").replace("}", ")")))
    return "\n".join(linhas) + "\n"


# ---------- principal ----------

def gerar(iso, so_legendadas=False, so_video=None, arquivo_natal=True):
    exigir = ra.exigir
    exigir(shutil.which("ffmpeg"), "ffmpeg não encontrado")
    PASTA.mkdir(exist_ok=True)
    tmp = PASTA / "_tmp"
    fontes = PASTA / "_fontes"
    tmp.mkdir(exist_ok=True)
    fontes.mkdir(exist_ok=True)
    if FONTE.exists():
        shutil.copy(FONTE, fontes / FONTE.name)
    with open(iso, "rb") as f:
        indice = cd_iso.listar(f)
        textos = dict(T.registros(ra.ler_arquivo(f, indice, "scripts/psp_us.txt")))
        origem = "texto da ISO"
        if arquivo_natal and (AQUI / "traducao_natal_pt.txt").exists():
            import cd_textos_natal as N
            textos.update(N.ler_textos(AQUI / "traducao_natal_pt.txt"))
            origem = "texto da ISO + traducao_natal_pt.txt"
        mapa = videos_e_legendas(f, indice, textos)
        videos = sorted(n for n in indice if n.endswith(".pmf"))
        leia = ["Cenas do jogo (gerado por cd_cenas.py a partir de %s; legendas: %s)" % (Path(iso).name, origem),
                "As legendas foram desenhadas com a fonte do jogo, no tamanho das legendas dos vídeos.", ""]
        for n in videos:
            rel = n.split("usrdir/fmv/")[-1][:-4]                  # ex.: l_pari/pari_c
            nome = rel.replace("/", "_")
            legs = mapa.get(rel, [])
            if so_video and so_video not in (nome, rel, rel.split("/")[-1]):
                continue
            if so_legendadas and not legs:
                continue
            pmf = ra.ler_arquivo(f, indice, n)
            (tmp / "v.pmf").write_bytes(pmf)
            at3 = audio_at3(pmf)
            if at3:
                at3, quadro = at3
                (tmp / "a.at3").write_bytes(at3)
            falas, t = [], 0.0
            for c in legs:
                tr, t = trechos(textos[c], t)
                falas += tr
            (tmp / "l.ass").write_text(arquivo_ass(falas), encoding="utf-8")
            cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", "_tmp/v.pmf"]
            if at3:
                # um quadro de ATRAC3+ por pacote: com pacotes maiores o decodificador só lê o 1º quadro de cada
                # um e o áudio sai com metade do tempo (e o vídeo, cortado pelo -shortest, também)
                cmd += ["-max_size", str(quadro), "-i", "_tmp/a.at3"]
            cmd += ["-map", "0:v:0"] + (["-map", "1:a:0"] if at3 else [])
            if falas:
                cmd += ["-vf", "subtitles=filename=_tmp/l.ass:fontsdir=_fontes"]
            cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p"]
            cmd += (["-c:a", "aac", "-b:a", "96k", "-shortest"] if at3 else []) + ["-movflags", "+faststart",
                                                                                 nome + ".mp4"]
            r = subprocess.run(cmd, cwd=PASTA, capture_output=True, text=True)
            ok = r.returncode == 0 and (PASTA / (nome + ".mp4")).exists()
            linha = "%-18s %s%s, %d falas%s" % (nome + ".mp4", "com áudio" if at3 else "SEM áudio",
                                               ", legendas " + ", ".join("%08x" % c for c in legs) if legs else
                                               ", sem legenda", len(falas), "" if ok else "  ERRO: " + r.stderr[-200:])
            print(linha)
            leia.append(linha)
        (PASTA / "LEIA.txt").write_text("\n".join(leia) + "\n", encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        print(__doc__)
        sys.exit(1)
    so_video = a[a.index("--video") + 1] if "--video" in a else None
    gerar(a[0], "--so-legendadas" in a, so_video, "--sem-arquivo-natal" not in a)
