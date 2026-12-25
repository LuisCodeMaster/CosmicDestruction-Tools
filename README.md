# CosmicDestruction-Tools

Kit de modding do **Ben 10 Ultimate Alien: Cosmic Destruction para PSP** (versão americana, ULUS-10542),
feito em Python puro. Roda no **PC** (Windows, Linux, Mac) e no **celular Android** (Termux), e o jogo
modificado roda no **PPSSPP**.

**O que o mod faz no PSP:**

- vira a **forma Ultimate a qualquer momento**, e não só nos eventos das fases;
- põe o **Rath** (do Xbox 360) e o **Quatro Braços** (do PS3) na roda de aliens;
- dá ao **Ben os golpes do Gigante (Way Big)** e deixa o **Tartagira virar o Gigante**;
- deixa o **jogo em português** e faz as Ultimates **gritarem o próprio nome** em qualquer fase;
- afasta a **câmera**, para ver mais do cenário;
- troca o Macaco-Aranha pelo **XLR8 do Ben 10: Protector of Earth**, com os golpes e a supervelocidade dele;
- tem uma **edição de Natal**: gorro de Papai Noel em todos os personagens, história de Natal nas legendas, neve
  e legendas maiores, com uma fonte mais legível.

> **Projeto de fã, não oficial.** Este repositório **não contém nenhum arquivo do jogo nem as
> traduções prontas**. As ferramentas trabalham sobre a **sua própria cópia** do jogo, e a sua
> ISO original **nunca é alterada**: o kit sempre cria uma cópia nova.
>
> As versões de **Xbox 360, PS3 e Vilgax Attacks** têm suporte secundário, reunido na
> [última seção](#10-outras-versões-do-jogo-suporte-secundário).

**Começo rápido (PSP):** instale o Python, baixe este repositório, coloque a ISO do seu jogo na pasta e rode
`python cd_kit.py`. O [passo a passo](#3-psp-no-pc) explica cada etapa.

---

## Índice

1. [O que o kit faz no PSP](#1-o-que-o-kit-faz-no-psp)
2. [Antes de começar (só uma vez)](#2-antes-de-começar-só-uma-vez)
3. [PSP no PC](#3-psp-no-pc)
4. [PSP no celular (Termux)](#4-psp-no-celular-termux)
5. [Jogo em português](#5-jogo-em-português)
6. [Como usar o mod no jogo](#6-como-usar-o-mod-no-jogo)
7. [Problemas comuns](#7-problemas-comuns)
8. [Todas as ferramentas](#8-todas-as-ferramentas)
9. [Para quem quer mexer no código](#9-para-quem-quer-mexer-no-código)
10. [Outras versões do jogo (suporte secundário)](#10-outras-versões-do-jogo-suporte-secundário)

---

## 1. O que o kit faz no PSP

O programa principal é o **`cd_kit.py`**: um menu que extrai da sua ISO só o que precisa, monta as partes do
mod que você escolher e gera uma ISO nova.

| Opção do menu | O que muda no jogo | Precisa de mais alguma coisa? |
|---|---|---|
| Ultimate a qualquer momento | SELECT como um alien com Ultimate vira a Ultimate | não |
| Interações das Ultimates | caixas, beiradas... | não |
| Animação de transformação | na 1ª Ultimate de cada fase | não |
| Gritos das Ultimates | cada Ultimate grita o nome | não |
| Tartagira vira o Gigante | Tartagira + SELECT (experimental) | não |
| Ben com golpes do Gigante | roda de especiais e golpes novos | não |
| Jogo em português | textos traduzidos | o seu `traducao_pt.txt` |
| **Rath e Quatro Braços** | Ben + R + SELECT troca a roda | ISOs do **Xbox 360** e do **PS3** do mesmo jogo |
| **Câmera afastada** | distância 9,5 (a original é 6,25) | não |

Depois do `cd_kit.py`, o **`cd_xlr8_poe.py`** acrescenta o XLR8 e a edição de Natal sobre a ISO com o mod
(veja [XLR8 e edição de Natal](#xlr8-do-protector-of-earth-e-edição-de-natal)).

O que já foi testado no jogo, e o que ainda não, está em [docs/estado.md](docs/estado.md).

---

## 2. Antes de começar (só uma vez)

### 2.1 Instalar o Python

- **Windows:** baixe em [python.org/downloads](https://www.python.org/downloads/) e, na
  instalação, **marque a caixa "Add Python to PATH"**. Para conferir, abra o PowerShell e digite
  `python --version`: deve aparecer `Python 3.x`.
- **Android:** veja o [passo 4](#4-psp-no-celular-termux).
- **Linux/Mac:** normalmente já vem instalado (use `python3` no lugar de `python`).

O kit precisa só do Python 3.8 ou mais novo. **Não precisa instalar mais nada.**

### 2.2 Baixar o kit

1. No topo desta página, clique no botão verde **Code** e depois em **Download ZIP**.
2. Extraia o ZIP numa pasta. Exemplo: `C:\Ben10Mod`.
3. Coloque a **ISO do seu jogo** dentro dessa mesma pasta.

A pasta deve ficar mais ou menos assim:

```
C:\Ben10Mod\
    cd_kit.py
    cd_kit360.py
    cd_scripts.py
    ... (os outros .py)
    Ben 10 - Ultimate Alien - Cosmic Destruction (USA).iso
```

### 2.3 Abrir o terminal na pasta

- **Windows:** abra a pasta no Explorador, clique na barra de endereço, digite `powershell` e
  aperte Enter. O PowerShell abre já dentro da pasta.
- **Linux/Mac:** abra o terminal e use `cd` até a pasta.

---

## 3. PSP no PC

### Passo a passo

1. Abra o terminal na pasta do kit (passo 2.3).
2. Rode:

   ```
   python cd_kit.py
   ```

   O kit acha a ISO na pasta sozinho. Se tiver mais de uma, ele pergunta qual usar.
   Também dá para passar o nome: `python cd_kit.py "Ben 10 - Ultimate Alien - Cosmic Destruction (USA).iso"`.

3. Aparece o menu:

   ```
   === O que vai no mod? ===
     1) [x] Ultimate a qualquer momento (SELECT)
     2) [x] Ultimates interagindo com o cenário (caixas, beiradas...)
     3) [x] Animação de transformação na 1ª Ultimate de cada fase
     4) [x] Ultimates gritando o nome em todas as fases
     5) [ ] Tartagira + SELECT vira o Gigante (experimental)
     6) [ ] Ben com os golpes do Gigante (...)
     7) [ ] Jogo em português (...)
     8) [ ] Rath e Quatro Braços na roda (Ben + R + SELECT; precisa das ISOs do Xbox 360 e do PS3)
     9) [ ] Câmera mais afastada (9,5; a original é 6,25)
     10) [ ] Rath e Quatro Braços só depois dos cheats primus (Rath) e classic (Quatro Braços)
     M) montar a ISO   L) limpar arquivos de trabalho   S) sair
   ```

   - Digite o **número** de uma opção e aperte Enter para ligar `[x]` ou desligar `[ ]`.
   - Digite **M** para montar.

4. O kit extrai da sua ISO só o que precisa (para a pasta `cd_trabalho/`), monta o mod e cria
   uma ISO nova: **`nome do jogo (Mod).iso`**.
5. Abra a ISO nova no **PPSSPP**.

### Só quero o mod da Ultimate, do jeito mais simples

```
python instalar_mod.py
```

Ele acha o jogo, confere se é a versão americana (ULUS-10542) e cria
`nome do jogo (Ultimate Mod).iso`.

### Rath e Quatro Braços na sua ISO do PSP

O Rath (do Xbox 360) e o Quatro Braços (do PS3) não existem no jogo do PSP. O kit leva os dois para a
**sua** ISO do PSP, usando os modelos, as texturas e as animações das **suas** ISOs desses jogos.
Nenhum arquivo do jogo vem no kit.

**O que você precisa, na mesma pasta do kit:**

1. A ISO do **PSP** (a americana, ULUS-10542).
2. A ISO do **Xbox 360** do mesmo jogo (Ben 10: Ultimate Alien – Cosmic Destruction).
3. A ISO do **PS3** do mesmo jogo, **descriptografada** (o kit confere: se ela estiver criptografada, avisa).
4. (Opcional) o **ffmpeg** instalado, para o Rath gritar com a voz dele. Sem ele, o Rath usa os sons do Humungossauro.

O kit reconhece qual é cada ISO pelo conteúdo, não pelo nome.

**Como aplicar:** rode `python cd_kit.py`, ligue as opções **8** (Rath e Quatro Braços) e, se quiser, **9** (câmera
afastada), e aperte **M**. Ligar a 8 liga sozinho o Gigante e o Ben com golpes (o Rath depende deles) e desliga a
animação de transformação da 1ª Ultimate (não foi testada junto). O kit cria a ISO e apaga o arquivo temporário.

Direto, sem menu, com tudo menos os gritos das Ultimates:

```
python cd_kit.py "Ben 10 - Ultimate Alien - Cosmic Destruction (USA).iso" "saida.iso" --tudo --sem=vozes
```

**No jogo:** como **Ben**, **R + SELECT** troca os aliens de **cima** e da **direita** da roda por **Quatro Braços** e
**Rath**; apertar **R + SELECT** de novo desfaz. Também funciona o atalho antigo: **Tartagira + R + SELECT** = Rath e
**Humungossauro + R + SELECT** = Quatro Braços. **SELECT** como Rath ou Quatro Braços volta ao Ben (eles não têm Ultimate).

**Opcional: trancar os dois até digitar os cheats.** O jogo tem um menu **CHEATS** no menu de pausa. Com a opção **10**
(ou `--com=cheats`), o código **`primus`** desbloqueia o **Rath** e o **`classic`** o **Quatro Braços**, cada um
separado; antes disso, Ben + R + SELECT não mostra o que ainda está trancado. No jogo original esses dois códigos só
agem no Xbox 360 e no PS3 (e liberam uma fase), e o kit os faz valerem no PSP. Nesse modo, o atalho antigo (alien + R + SELECT)
e o Tartagira virar Gigante saem do ar, para não furarem o cheat. Ainda não conferido: se o jogo guarda o desbloqueio no
save (se não, é preciso digitar os códigos de novo cada vez que o jogo abre) e como o menu CHEATS pede a digitação.

```
python cd_kit.py "Ben 10 - Ultimate Alien - Cosmic Destruction (USA).iso" "saida.iso" --tudo --sem=vozes --com=cheats
```

**Cuidados (testados no PPSSPP):**
- Abra o jogo pelo **save do próprio jogo**, não por save state.
- **Feche a página (R + SELECT) antes de um evento de Ultimate**, como o do Humungossauro Supremo em Roma. Em versões de
  teste, abrir a página antes desse evento fez a Ultimate não terminar.
- Não salve o jogo com a página aberta: o Rath e o Quatro Braços ficariam na roda do save.
- Gera um arquivo grande (~1,3 GB) e leva alguns minutos; precisa de espaço livre para a ISO e para uma cópia temporária.

### XLR8 do Protector of Earth e edição de Natal

Este passo vem **depois** do `cd_kit.py`: ele parte da ISO que o kit gerou (com o mod da Ultimate) e cria outra.

```
python cd_xlr8_poe.py gerar "Ben 10 - Protector of Earth (USA).iso" "sua ISO com o mod.iso" "saida.iso"
```

**O que entra:**

| Parte | O que muda no jogo | Precisa de |
|---|---|---|
| **XLR8** no lugar do Macaco-Aranha | modelo, esqueleto, animações, golpes e sons do XLR8 do Protector of Earth | a ISO do **Ben 10: Protector of Earth** (PSP) |
| Supervelocidade | **R + bolinha** liga e desliga | — |
| Especiais do XLR8 | **R + quadrado** socos rápidos, **R + X** combo longo, **R + triângulo** furacão de chutes | — |
| **Gorro de Papai Noel** | em todos os aliens, no Ben, nos inimigos, chefes e civis; presentes e sacos de presente em alguns aliens | — |
| **Neve** | nas ruas do começo de Paris (no lugar da chuva) e na luta final contra o Gigante | — |
| **Legendas maiores** | fonte maior no jogo, nas cenas e nos vídeos | o **EBOOT descriptografado** pelo PPSSPP (veja abaixo) |
| **Fonte legível** | troca a fonte do jogo pela Roboto Condensed (licença SIL OFL) | a pasta do **PPSSPP** (a fonte vem nos `assets` dele) |
| **História de Natal** nas legendas | falas do Papai Noel e do Natal no lugar das originais (instruções e botões iguais) | o **seu** `traducao_natal_pt.txt` (não vem no repositório) |
| **Quatro Braços** mais nítido | textura 4 vezes maior e animações mais leves | ter feito a opção **8** do `cd_kit.py` (usa o pacote do PS3 que ela deixa em `cd_trabalho/fa/`) |

Cada parte que depende de um arquivo seu é pulada, com aviso, se o arquivo não estiver lá; o resto entra igual.

**Onde o kit procura o PPSSPP:** na pasta da variável de ambiente `CD_PPSSPP`; sem ela, em
`<sua pasta de usuário>/Desktop/Jogos/ppsspp_win`. No Windows (PowerShell), por exemplo:

```
$env:CD_PPSSPP = "C:\Jogos\ppsspp"
```

**EBOOT descriptografado:** no PPSSPP, ligue *Ferramentas → Ferramentas de desenvolvedor → Dump Decrypted
EBOOT.BIN on game boot* e abra o jogo uma vez. O arquivo vai para `memstick/PSP/SYSTEM/DUMP/ULUS10542_EBOOT.BIN`.
O kit grava na ISO nova esse EBOOT com poucas instruções trocadas (as legendas e a quantidade de flocos de neve).
Testado só no PPSSPP.

**História de Natal:** o `traducao_natal_pt.txt` segue o mesmo formato da tradução (`CÓDIGO|texto`, veja o
[passo 5](#5-jogo-em-português)), só com as falas que mudam. O kit confere se cada fala mantém as marcas de tempo
e os botões da original:

```
python cd_textos_natal.py conferir "sua ISO com o mod.iso"
```

**Ver as cenas sem abrir o jogo:** `python cd_cenas.py saida.iso` converte os vídeos das cenas para MP4 na
pasta `cenas/`, com o áudio e as legendas atuais desenhadas por cima (precisa do **ffmpeg**).

---

## 4. PSP no celular (Termux)

1. Instale o **Termux** pelo [F-Droid](https://f-droid.org/packages/com.termux/). A versão da
   Play Store é antiga.
2. Abra o Termux e rode, uma linha de cada vez:

   ```
   pkg install python
   termux-setup-storage
   ```

   O segundo comando pede permissão para acessar os arquivos: aceite.
3. Coloque os arquivos do kit e a ISO numa pasta do celular. Exemplo: `Ben 10 Mod`.
4. No Termux, entre na pasta e rode o kit:

   ```
   cd "/sdcard/Ben 10 Mod"
   python cd_kit.py
   ```

5. Use o menu igual ao do [passo 3](#3-psp-no-pc). A ISO nova aparece na mesma pasta; abra no PPSSPP.

---

## 5. Jogo em português

A tradução **não vem no repositório**: o texto é do jogo, então cada um tem a sua.

| Versão | Arquivo de tradução | Onde colocar | Como aplicar |
|---|---|---|---|
| PSP | `traducao_pt.txt` | pasta do kit | opção **7** do `cd_kit.py` |
| Xbox 360 | `traducao_x360_pt.txt` | pasta do kit | opção **1** do `cd_kit360.py` |
| PS3 | `traducao_ps3_pt.txt` | pasta do kit | `cd_ps3.py texto-importar` |

### Fazer a sua própria tradução

O arquivo de tradução é um texto simples, uma frase por linha, no formato `CÓDIGO|texto`:

```
9337f49a|NOVO JOGO
1443aa7d|OPÇÕES
```

1. **Exporte** os textos em inglês da sua cópia:

   ```
   python cd_tool.py texto-exportar psp_us.txt textos.txt      (PSP)
   python cd_ps3.py texto-exportar xbx_us.txt textos.txt       (Xbox 360)
   python cd_ps3.py texto-exportar ps3_us.txt textos.txt       (PS3)
   ```

   O arquivo de textos fica em `global/scripts/` dentro do jogo extraído.
2. Abra o `textos.txt`, traduza **só o que vem depois do `|`** e salve com o nome da tabela acima.
3. Não apague os códigos entre chaves e colchetes (`{2.5}`, `[4]`): são os tempos das
   legendas. Os símbolos estranhos no meio das frases são os ícones dos botões: deixe-os no lugar.

### Trocar um nome em toda a tradução (PSP)

```
python trocar_nome.py
```

Ele pergunta o nome antigo e o novo (ex.: "Ernomossauro" → "Humungossauro"), troca em todas as
frases do `traducao_pt.txt` e gera a ISO traduzida.

---

## 6. Como usar o mod no jogo

### Ultimate a qualquer momento

Aliens com forma Ultimate: **Humungossauro, Aranha Macaca, Gelo (Big Chill), Eco Eco e Fogo-Fátuo**.

| Situação | SELECT faz (no Xbox 360, R3) |
|---|---|
| Como **Ben** | o mesmo do jogo original (tela de troca de aliens) |
| Como **alien que tem Ultimate** | vira a **Ultimate** |
| Na **Ultimate** | volta ao normal |

Na Ultimate, a roda do canto mostra os golpes especiais, como nos eventos do jogo.
Os eventos de Ultimate das fases continuam funcionando como no original.

### Dicas

- **PPSSPP: não use save state** (F2/F4) para testar o mod. O save state guarda o script antigo
  na memória. Abra o jogo e carregue o **save do próprio jogo**.
- A transformação só acontece quando o personagem não está atacando, agarrado ou com o
  movimento travado.
- Tartagira e aliens sem forma Ultimate: o botão não faz nada.

---

## 7. Problemas comuns

| Problema | Solução |
|---|---|
| `python` não é reconhecido | Reinstale o Python marcando **"Add Python to PATH"** (passo 2.1). No Linux/Mac, use `python3`. |
| "Nada mudou" depois de baixar uma versão nova de um `.py` | O navegador salvou como `nome (1).py` e o comando rodou o antigo. Apague o antigo e renomeie o novo. |
| "Não achei a ISO" | A ISO tem de estar na **mesma pasta** dos `.py`, ou passe o caminho completo entre aspas. |
| O mod não aparece no PPSSPP | Você carregou um save state. Feche o jogo, abra a ISO nova e carregue o save do jogo. |
| Comando com espaços no nome falha | Coloque o caminho **entre aspas**: `"Ben 10 - ... (USA).iso"`. |
| Quero desfazer tudo | PSP: use a ISO original (ela nunca é alterada). Xbox 360: opção **R** do `cd_kit360.py`. |
| O jogo travou | Anote **onde** e **o que estava fazendo** e abra uma *issue* aqui no GitHub. No Xenia, mande também o log (abra o jogo com `--log_file=log.txt`). |
| Edição de Natal sem legendas maiores ou sem a fonte nova | O kit não achou o EBOOT descriptografado ou a pasta do PPSSPP. Veja a variável `CD_PPSSPP` em [XLR8 e edição de Natal](#xlr8-do-protector-of-earth-e-edição-de-natal). |

---

## 8. Todas as ferramentas

Todas usam só a biblioteca padrão do Python 3.8+. Rode qualquer uma **sem argumentos** para ver a ajuda.

### Menus (comece por aqui)

| Ferramenta | Para quê |
|---|---|
| `cd_kit.py` | **PSP:** menu que extrai, monta cada parte do mod e gera a ISO nova |
| `cd_kit360.py` | **Xbox 360:** menu que aplica tradução, Ultimate no R3, habilidades e gritos na pasta do jogo |
| `instalar_mod.py` | **PSP:** só o mod Ultimate, do jeito mais simples |
| `trocar_nome.py` | **PSP:** troca um nome em toda a tradução e gera a ISO traduzida |
| `cd_xlr8_poe.py` | **PSP:** XLR8 do Protector of Earth e edição de Natal sobre a ISO com o mod (`gerar`) |

### Edição de Natal e XLR8

O `cd_xlr8_poe.py gerar` chama todas. O gorro, os textos, as legendas, a fonte, a neve e a supervelocidade também
rodam sozinhos: `python cd_gorro.py entrada.iso saida.iso` (e o mesmo para os outros).

| Ferramenta | Para quê |
|---|---|
| `cd_gorro.py` | gorro de Papai Noel e presentes nos personagens (aliens, fases e cenas especiais) |
| `cd_textos_natal.py` | aplica e confere (`conferir`) o `traducao_natal_pt.txt` nas legendas |
| `cd_legendas.py` | legendas maiores e sem caixa alta (psp.ddf, globals.ds e o EBOOT descriptografado) |
| `cd_fonte.py` | fonte legível no lugar da do jogo, sem glifos compostos (a FreeType do jogo não carrega) |
| `cd_neve.py` | neve em Paris e na luta final, com o sistema de chuva do próprio jogo |
| `cd_cenas.py` | converte os vídeos das cenas para MP4 com áudio e legendas, para conferir no PC |
| `cd_xlr8_turbo.py` | velocidade e supervelocidade do XLR8 (chamado pelo `cd_xlr8_poe.py`) |
| `cd_sons_poe.py` | sons do Protector of Earth no XLR8, no Chama e no Quatro Braços |
| `cd_quatro.py` | Rath e Quatro Braços (usado pela opção 8 do `cd_kit.py`); textura e animações do Quatro Braços |

### Ferramentas avançadas

| Ferramenta | Para quê |
|---|---|
| `cd_analisador.py` | **PSP:** lista e identifica os arquivos da ISO/CSO e extrai os escolhidos (`--extrair`, `--so`) |
| `cd_iso.py` | **PSP:** coloca arquivos modificados numa cópia da ISO |
| `cd_xiso.py` | **Xbox 360:** lista e extrai a ISO (sistema de arquivos XDVDFS) |
| `cd_scripts.py` | Desmonta os scripts `.ds`, aplica o mod `ultimate-livre` (PSP e 360) e gera a lista de nomes |
| `cd_anims.py` | **PSP:** copia e redireciona animações entre personagens, monta o Gigante e o Ben com golpes |
| `cd_vozes.py` | Gritos das Ultimates nos bancos de voz e scripts de voz de todas as fases (PSP e 360) |
| `cd_tool.py` | Exporta/importa os textos (`psp_*.txt`) e os dados `.ddf` (golpes, missões, personagens) |
| `cd_texturas.py` | **PSP:** exporta as texturas dos personagens para PNG e importa de volta |
| `cd_ps3.py` | **PS3/360:** pacotes `vaps` (esqueleto e animações) e textos (`texto-exportar`, `texto-importar`) |
| `cd_arcv.py` | **Vilgax Attacks:** lista, procura (`--procurar`), extrai e recoloca (`--colocar`) os arquivos do `psp_ben10.bin` |
| `cd_spav.py` | **PSP:** lê e regrava pacotes `.psp` sem mudar a tabela (troca só os dados) |
| `cd_anim_cosmic.py` | **PSP:** lê e grava trilhas, cabeçalhos de animação e esqueletos |
| `cd_poe.py` / `cd_r4s.py` | **Protector of Earth:** lê o pacote dos heróis (esqueletos, animações, modelos) |

### Exemplo: aplicar o mod da Ultimate à mão (PSP)

```
# 1. extrair o script global do jogo
python cd_analisador.py jogo.iso --extrair extraido --so "*scripts/globals.ds"

# 2. aplicar o mod (sempre a partir do globals.ds ORIGINAL)
python cd_scripts.py ultimate-livre extraido/PSP_GAME/USRDIR/global/scripts/globals.ds globals_mod.ds

# 3. montar a pasta do mod e gerar a ISO nova
mkdir -p mod/global/scripts
cp globals_mod.ds mod/global/scripts/globals.ds
python cd_iso.py jogo.iso jogo_ultimate.iso mod
```

---

## 9. Para quem quer mexer no código

### Documentação

| Arquivo | Conteúdo |
|---|---|
| [docs/estado.md](docs/estado.md) | o que já foi testado no jogo, em cada versão |
| [docs/pendencias.md](docs/pendencias.md) | o que falta e o próximo passo de cada item |
| [docs/formatos.md](docs/formatos.md) | manual de todos os formatos do jogo |
| [docs/historico.md](docs/historico.md) | por que as coisas são como são (lições que custaram caro) |
| [docs/como_pedir.md](docs/como_pedir.md) | como pedir mudanças para uma IA sem perder o que já foi feito |
| [CLAUDE.md](CLAUDE.md) | regras do projeto para quem (pessoa ou IA) vai continuar |

### Como o mod da Ultimate funciona

O mod **não altera nenhuma função do jogo**. Ele acrescenta funções novas no fim do
`globals.ds` (nomes `luis_f_...`) e cópias ajustadas de 4 funções do jogo. O jogo registra as
funções em ordem, e a última com o mesmo nome vence:

- `switch_form_update`: o botão chama o mod e a roda do canto passa pelo mod;
- a função que guarda o direcional: se uma fase começar um evento de Ultimate durante a Ultimate
  do mod, ela recebe os aliens verdadeiros;
- as 2 funções das áreas de câmera fixa: o botão ainda sai da Ultimate do mod.

### Desmontar os scripts com nomes legíveis

Os nomes internos do jogo são hashes CRC32. Para ver os nomes, gere a lista a partir da sua cópia:

```
python cd_scripts.py gerar-nomes ULUS10542_EBOOT.BIN extraido cd_nomes.txt
python cd_scripts.py desmontar globals.ds globals.txt --nomes cd_nomes.txt
```

O EBOOT descriptografado sai do PPSSPP: *Ferramentas → Ferramentas de desenvolvedor →
Dump Decrypted EBOOT.BIN on game boot* (vai para `PSP/SYSTEM/DUMP/`).

### Formatos descobertos (resumo)

- **Dados e textos:** começam com `0x1BADBABE`. Os nomes são CRC32 do texto em minúsculas.
- **`.ddf`:** registros `[hash nome][hash tipo][hash desc][qtd][ptr][tamanho][dados]`.
- **`psp_*.txt`:** `[hash][tamanho][texto\0]` repetido.
- **`.psp` (spav):** contêiner com blocos tipados; bloco 0 = texturas de 8 bits com paleta e swizzle do PSP.
- **`.ds`:** bytecode de uma máquina virtual de registradores (detalhes em `cd_scripts.py`).
- **PS3 e Xbox 360:** os mesmos formatos com a ordem dos bytes invertida (big-endian). Os pacotes
  viram `vaps`. As animações do PS3 e do 360 são idênticas byte a byte; texturas e modelos mudam.
- **Vozes:** bancos FMOD FSB4 por fase. Quem diz a posição de cada fala no banco é o
  `global/scripts/sounds.ddf` (um XML de texto).

Tudo em detalhe: [docs/formatos.md](docs/formatos.md).

### Testes

```
python testes/testes.py      # o mod rodando num simulador da máquina dos scripts
python testes/mutantes.py    # versões quebradas de propósito: os testes têm de pegar todas
```

Os testes usam o `globals.ds` e o `gld_psp.ds` originais extraídos pelo `cd_kit.py` (ou a pasta
da variável `CD_SCRIPTS`).

### O que nunca colocar no repositório

ISO, EBOOT, `default.xex`, arquivos extraídos do jogo (`.ds`, `.ddf`, `.psp`, `.xbx`, `.ps3`,
`.txt`), scripts modificados, as traduções (`traducao_*.txt`) e a lista de nomes gerada.
O `.gitignore` já bloqueia esses arquivos.


---

## 10. Outras versões do jogo (suporte secundário)

O foco deste kit é o **PSP**. As outras versões têm suporte menor: menos opções, menos testes e, em alguns
casos, só análise dos arquivos. O que foi testado em cada uma está em [docs/estado.md](docs/estado.md).

| Versão | O que o kit faz | Programa principal | Emulador |
|---|---|---|---|
| **Xbox 360** | tradução, Ultimate no R3, gritos (experimental) | `cd_kit360.py` | Xenia Canary |
| **PS3** | só tradução e análise (os scripts do PS3 são criptografados) | `cd_ps3.py` | RPCS3 |
| **Ben 10 Alien Force: Vilgax Attacks** (PSP) | tradução | `cd_arcv.py` | PPSSPP |

As ISOs do **Xbox 360** e do **PS3** também servem de fonte para o **Rath** e o **Quatro Braços** no PSP
(veja o [passo 3](#3-psp-no-pc)).


### Xbox 360 (Xenia)


No Xbox 360 o emulador **Xenia** roda o jogo direto de uma **pasta extraída** (o arquivo
`default.xex` dentro dela). Por isso o kit do 360 **aplica o mod na pasta**, em vez de criar outra ISO.

#### Passo a passo

1. Coloque a ISO do 360 na pasta do kit e abra o terminal nela (passo 2.3).
2. Rode, trocando `C:\Ben10_360` pelo lugar onde o jogo vai ficar:

   ```
   python cd_kit360.py "Ben 10 - Ultimate Alien - Cosmic Destruction (USA).iso" "C:\Ben10_360"
   ```

3. Na primeira vez:
   - o kit guarda os **arquivos originais** que ele mexe em `cd_trabalho360/originais`;
   - se a pasta do jogo ainda não existir, ele pergunta se pode **extrair a ISO inteira** para
     ela (uns 7 GB; demora alguns minutos).
4. Aparece o menu:

   ```
   1 [X] Jogo em português                      (testado: funciona)
   2 [X] Ultimate a qualquer momento (R3)       (em teste)
   3 [ ] Ultimates com as habilidades do alien normal
   4 [ ] Ultimates gritando o nome em todas as fases   (experimental)
   A  aplicar    R  restaurar o original    S  sair
   ```

   - Número = liga/desliga. **A** = aplicar. **R** = volta o jogo ao original. **S** = sair.
   - O kit lembra as suas escolhas para a próxima vez.
5. No **Xenia Canary**, abra o `default.xex` da pasta do jogo.

Toda vez que você aplica, o kit parte dos arquivos **originais**. Então dá para ligar e
desligar opções à vontade, sem acumular um mod em cima do outro.

#### Diferenças do 360 em relação ao PSP

| | PSP | Xbox 360 |
|---|---|---|
| Botão da Ultimate | SELECT | **R3** (apertar o analógico direito) |
| Animação longa de transformação | sim | não (ela travava no 360) |
| Aliens do direcional na Ultimate | trocados e devolvidos | **não mudam** (trocar travava o 360) |
| Rede de segurança contra quedas | sim | não |
