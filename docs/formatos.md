# Formatos do Ben 10 Ultimate Alien: Cosmic Destruction (PSP, ULUS-10542)

Este documento reúne tudo o que foi descoberto sobre os arquivos do jogo durante o
desenvolvimento do mod. A ideia é que qualquer pessoa (inclusive você daqui a um ano)
consiga entender, corrigir e continuar o projeto sem precisar redescobrir nada.

Convenções usadas aqui:

- Todos os números do jogo são **little-endian** (o byte menos significativo vem primeiro).
- `u8`, `u16`, `u32` = inteiros sem sinal de 1, 2 e 4 bytes; `f32` = número de ponto flutuante de 4 bytes.
- "+0x48" = posição (deslocamento) em bytes a partir do começo do bloco.
- Hashes são sempre **CRC32 do nome em minúsculas** (`zlib.crc32(b"nome")` no Python),
  a menos que o texto diga outra coisa.

---

## Sumário

1. [Ferramentas do kit](#1-ferramentas-do-kit)
2. [A ISO](#2-a-iso)
3. [Hashes e nomes](#3-hashes-e-nomes)
4. [Scripts compilados (.ds)](#4-scripts-compilados-ds)
5. [Pacotes (.psp, formato "spav")](#5-pacotes-psp-formato-spav)
6. [Animações (blocos 13 e 9)](#6-animações-blocos-13-e-9)
7. [Esqueleto (bloco 12)](#7-esqueleto-bloco-12)
8. [Redirecionar animação entre esqueletos](#8-redirecionar-animação-entre-esqueletos)
9. [Golpes (atk_*.ddf)](#9-golpes-atk_ddf)
10. [Vozes (vo_eng.psp e vo_*.ds)](#10-vozes-vo_engpsp-e-vo_ds)
11. [Coisas do jogo usadas pelo mod](#11-coisas-do-jogo-usadas-pelo-mod)
12. [Como testar e não se perder](#12-como-testar-e-não-se-perder)
13. [Armadilhas conhecidas](#13-armadilhas-conhecidas)

---

## 1. Ferramentas do kit

| Arquivo | O que faz |
|---|---|
| `cd_kit.py` | Menu que junta tudo: extrai da ISO, monta cada parte do mod e gera a ISO nova |
| `instalar_mod.py` | Instalador simples só do mod Ultimate (ISO/CSO → ISO nova) |
| `cd_analisador.py` | Lista e extrai arquivos da ISO/CSO (`--extrair PASTA --so "padrão" ...`) |
| `cd_iso.py` | Coloca arquivos modificados numa cópia da ISO (no lugar ou no fim) |
| `cd_scripts.py` | Desmonta scripts `.ds` em texto e aplica o mod Ultimate no `globals.ds` |
| `cd_anims.py` | Lê/grava pacotes, copia animações entre personagens, monta o Gigante e o Ben |
| `cd_vozes.py` | Junta os gritos das Ultimates nos bancos de voz e scripts de voz das fases |

Nenhuma ferramenta precisa de bibliotecas de fora: só Python 3.8+.

---

## 2. A ISO

- Formato ISO 9660 comum, setores de **2048 bytes**.
- O CSO é a mesma ISO comprimida em blocos (zlib/deflate cru); o `cd_iso.py` descomprime.
- Estrutura que importa:

```
PSP_GAME/USRDIR/
  global/            coisas que todas as fases usam
    scripts/         globals.ds (cérebro do jogo), atk_*.ddf (golpes), char.ddf...
    g_*.psp          um pacote por alien (g_hm = Humungossauro, g_uhm = Ultimate...)
    a_plyr.psp       animações do Ben humano
    vo/vo_eng.psp    vozes dos menus
  l_<fase>/          uma pasta por fase (romd, romn, chin, mili, pari, rush, tokd, tokn)
    scripts/         l_<fase>.ds (eventos), vo_<fase>.ds (falas)
    vo/vo_eng.psp    banco de vozes da fase
    a_plyr.psp       cópia das animações do Ben (idêntica à global)
    l_<fase>.psp     pacote da fase (cenário, e na tokd os esqueletos do Gigante e do Ben)
```

**Trocar um arquivo na ISO** (`cd_iso.py`): no registro de diretório de cada arquivo há
o setor inicial (+2) e o tamanho (+10), cada um gravado duas vezes (little e big-endian).
Se o arquivo novo couber no espaço do antigo, vai no mesmo lugar; senão vai para o fim da
ISO, e o tamanho total do volume (setor 16, +80) é atualizado.

---

## 3. Hashes e nomes

Quase tudo é identificado por `crc32(nome)`:

| Onde | Como o hash é formado | Exemplo |
|---|---|---|
| Nomes nos scripts (globais, campos) | `crc32("gcurrentcharacter")` | |
| Animação num pacote | `crc32(prefixo + "_" + nome)` | `crc32("humongousaur_interact_01")` |
| Golpe → animação | o mesmo hash da animação | campo 8 do golpe |
| Fala | `crc32(nome da amostra sem .wav)` | `crc32("ult_humongousaur_name_callout_01")` |
| Tipo de fala | `crc32(alien + "_name_callout")` | |

**Prefixos de animação:** humongousaur, ulthumong, spidermonkey, ultspidermonkey, bigchill,
ultbigchill, echo, ultechoecho, swampfire, ultswampfire, waybig, ben.

**Tabela de personagens** (`0xE1003DC4()` devolve uma tabela cujos campos são os ids):
`ben`, `spidermonkey`, `echo`, `swampfire`, `terraspin`, `humongousaur` (0xE201C289),
`bigchill` (0x1679657D), `ult_humongousaur` (0x0AA213A1)...

> Cuidado: o nome do campo nem sempre é o que parece. Confira no `globals.ds` desmontado
> qual campo cada `gformdata[...]` usa antes de confiar.

O `cd_scripts.py gerar-nomes` cria `cd_nomes.txt` a partir do EBOOT e dos arquivos do jogo,
para a desmontagem mostrar nomes em vez de números.

---

## 4. Scripts compilados (.ds)

Uma máquina virtual de registradores (`r0`, `r1`...). Cada função tem seus próprios registradores.

### Estrutura do arquivo

```
+0x00  u32  magic 0x1BADBABE (bytes BE BA AD 1B)
+0x04  u32  número de funções (+1 para a inicialização)
+0x10  u32  tamanho, em palavras, do código de inicialização
+0x14       código de inicialização
...         funções, uma atrás da outra:
            u32 0x21 | u32 hash do nome | u32 nº de parâmetros | u32 nº de palavras | código
```

Ao carregar, o jogo registra cada função pelo hash. **Se duas funções tiverem o mesmo
hash, a última vence.** É assim que o mod funciona: ele não altera nada do original, só
acrescenta funções no fim (as novas, mais cópias modificadas de algumas do jogo) e soma
o contador em +0x04.

### Instruções

Cada instrução tem 4 bytes `[op][a][b][c]`, às vezes seguidos de palavras extras
(o `imm`, valores de 4 bytes embutidos).

| op | Efeito | Extras |
|---|---|---|
| 01 | `r[a] = nil` | |
| 02 | `r[a] = falso/verdadeiro (b)` (booleano: **não serve para contas**) | |
| 03 | `r[a] = número` (float; o único tipo usado em contas e comparações) | 1 (float) |
| 04 | `r[a] = "texto"` (texto embutido, completado até múltiplo de 4) | texto |
| 05 | `r[a] = constante` (hash) | 1 |
| 06 | `r[b] = r[a]` | |
| 07 | `r[a] = global[h]` | 1 (hash) |
| 08 | `global[h] = r[a]` | 1 (hash) |
| 0A / 0B | `r[c] = r[a] + r[b]` / `r[a] - r[b]` | |
| 0F | `r[b] = not r[a]` | |
| 10 / 11 | `r[c] = (r[a] == r[b])` / `!=` | |
| 12 / 13 | `r[c] = r[a] < r[b]` / `>` | |
| 14 / 15 | `and` / `or` | |
| 16 | `r[a] = {}` (tabela nova) | |
| 17 | `r[b] = r[a].campo` | 1 (hash) |
| 18 | `r[c] = r[a][r[b]]` | |
| 19 | `r[a].campo = r[b]` | 1 (hash) |
| 1A | `r[a][r[b]] = r[c]` | |
| 1D | pula para a palavra `a + b*256` | |
| 1E | se `r[a]` verdadeiro, pula para `b + c*256` | |
| 1F | se `r[a]` falso, pula para `b + c*256` | |
| 20 | `r[imm] = r[a](r[b], r[b+1], ... c argumentos)` | 1 (registrador de retorno) |
| 21 | fim da função (retorna nada) | |
| 22 | retorna `r[a]` | |

Os destinos dos saltos contam **palavras de 4 bytes desde o começo da função**. Ao
copiar código para dentro de outra função, some o deslocamento a todos os saltos
(`cd_scripts.realocar`).

**Métodos de objetos** são chamados como `obj.metodo(obj, ...)`: pega o campo (17) e
chama passando o próprio objeto como primeiro argumento. Exemplo, `player:person()`:

```
r28 = global player ; r25 = global player ; r3 = r25.person ; r20 = r3(r28)
```

### Desmontar para estudar

```
python cd_scripts.py desmontar globals.ds globals.txt --nomes cd_nomes.txt
```

---

## 5. Pacotes (.psp, formato "spav")

Contêineres com tabela de hash. Um bloco pode conter outros blocos (a mesma estrutura dentro).

### Cabeçalho (16 palavras u32)

| Palavra | Conteúdo |
|---|---|
| 0 | `"spav"` |
| 3 | `0x4000A`: o **A** é o alinhamento dos dados (2^A bytes) |
| 4 | tamanho dos dados |
| 7 | tamanho do cabeçalho + tabela |
| 8 | **cap** = número de "baldes" da tabela de hash |
| 11 | posição da tabela − 0x20 |

A tabela começa em +0x40. Cada entrada tem `[hash][tamanho | flags<<24][posição]`.
As entradas ficam **ordenadas por `hash % cap`** (os "baldes").

> Ao acrescentar entradas, a ordem da tabela muda. Se outra coisa aponta para
> entradas **pelo número da posição** (como as animações apontam para as trilhas),
> tudo precisa ser renumerado. O `spav.py`/`cd_anims.py` faz isso.

### Tipos de bloco (a "chave" de cada entrada no nível de cima)

| Tipo | Conteúdo |
|---|---|
| 0 | texturas |
| 3, 4 | malha (modelo 3D) |
| 9 | trilhas de animação (as curvas de cada osso) |
| 12 | esqueleto(s) |
| 13 | cabeçalhos de animação |
| 14, 22, 24 | outros (anexos, colisão, efeitos; pouco estudados) |

**Ler e regravar sem estragar:** o `spav.py` (embutido no `cd_anims.py`) lê e grava de
volta **byte a byte igual** em todos os 68 pacotes testados. Blocos não alterados são
copiados como estavam; só os alterados são remontados.

### Pacotes das fases (modelos do Ben, inimigos, chefes e civis)

Os modelos dos personagens das fases **não** ficam nos `g_*.psp` (esses só têm animações: blocos 9, 13
e 14). Em cada pasta `l_<fase>/` cada tipo de bloco fica num arquivo próprio, com a chave do personagem:

| Arquivo | Conteúdo | Chave |
|---|---|---|
| `l_<fase>_kv.psp` | contêiner com um bloco 22 (as malhas) | campo 36 do personagem na `char.ddf` |
| `l_<fase>_d.psp` | descrições das malhas (como o bloco 4) | a mesma |
| `l_<fase>_t.psp` | texturas (bloco 0) | a do campo +28 de cada parte da descrição |
| `l_<fase>.psp` | contêiner com os blocos 12 (esqueletos), 9 e 5 | campo 72 do personagem na `char.ddf` |

A palavra 6 do cabeçalho desses arquivos é `0x486c33c9`. O `cd_spav.py` regrava qualquer um deles com
dados novos (mesma tabela e mesmos baldes; só tamanhos e posições mudam) e, sem mudanças, devolve o arquivo
byte a byte igual (testado em 300 pacotes). Os `g_usndr`, `g_uterr` e `g_uzom` (cenas especiais contra os
chefes) são contêineres comuns com vários modelos (aliens e civis) e os esqueletos deles.

**Fonte (global/ben10.ttf):** TrueType desenhada por uma FreeType embutida no EBOOT que **não carrega glifos
compostos** (TT_Face->read_composite_glyph, +0x20c, é zero: o jogo trava com "Bad Execution Address" no
primeiro caractere composto). Uma fonte de troca precisa ter só glifos simples (o `cd_fonte.py` achata os
compostos). Tamanhos em pixels e caixa alta no psp.ddf (ver `cd_legendas.py`).

**Malha (bloco 22):** os 64 primeiros bytes são uma matriz 4x4: as linhas 1 a 3 multiplicam os valores
i16 dos vértices e a linha 4 é o centro. Quase sempre é diagonal, mas a do Echo Echo é girada 90° e a do
Ultimate Big Chill tem uma inclinação pequena: leia a matriz inteira (`cd_gorro.Malha`).

---

## 6. Animações (blocos 13 e 9)

### Cabeçalho da animação (entrada do bloco 13)

O hash da entrada é `crc32(prefixo + "_" + nome)`.

| Posição | Conteúdo |
|---|---|
| +0x00 | nome (texto, até 0x48 bytes) |
| +0x48, +0x4C | número de ossos (repetido) |
| +0x50 | índice da trilha de **eventos** no bloco 9 (−1 = nenhuma) |
| +0x54 | hash do esqueleto |
| +0x58 | 64 × u16: ids dos ossos, na ordem do esqueleto |
| +0xD8 | para cada osso: 3 × u32 = índices no bloco 9 de **translação, rotação, escala** (−1 = sem trilha) |

Tamanho total = 0x58 + 128 + 12 × nº de ossos. Os índices são **a posição na tabela do bloco 9**,
não a ordem dos dados.

### Trilhas (entradas do bloco 9)

Começam com `u16 tipo, u16 tipo/variante, u16 n, u16 n` e depois `n` chaves:

| Tipo | Uso | Chave |
|---|---|---|
| 0x0401 | translação | 16 bytes: `f32 tempo, f32 x, y, z` |
| 0x0210 | rotação | 8 bytes: `i16 x, y, z (/32767), i8 w (/127), u8 quadro` |
| 0x040C | escala | 16 bytes: `f32 tempo, f32 x, y, z` |
| 0x090A | eventos | 36 bytes: `f32 tempo` + 32 bytes de marcas (que parte do corpo acerta, passos, sons...) |
| 0x030B | rotação em outro formato (algumas Ultimates; não decodificado) | |

- **Tempo:** 1 quadro = **160 tiques**. As rotações guardam o número do quadro num byte.
- **Tempos absolutos:** os tempos são do clipe original. Por exemplo, a cotovelada do
  Gigante vai do quadro 30 ao 38 e a volta (`_out`) do 39 ao 60. Ao copiar, é bom
  "puxar" para começar no zero (`deslocar`).
- **Quaternião:** x, y, z guardam a precisão; o `w` do byte é só aproximado. Na leitura,
  `w = ±sqrt(1 − x² − y² − z²)` com o sinal do byte. **Os quatérnios estão guardados
  conjugados** (inversos): desconjugue para fazer contas e conjugue de volta para gravar.
- Trilhas iguais são reaproveitadas (por exemplo, "escala 1,1,1" é uma trilha só, usada por vários ossos).

### Duração e velocidade

Para acelerar uma animação, divida todos os tempos (rotação: o byte do quadro; translação,
escala e eventos: o float). Veja `acelerar_trilha` no `cd_anims.py`.

---

## 7. Esqueleto (bloco 12)

```
+0x00  u16 n ossos, u16 n, u8, u8, u16
+0x08  u32 hash do esqueleto (o mesmo de +0x54 das animações)
+0x0C  n registros de 44 bytes:
         f32 quaternião x, y, z, w   (pose de montagem, conjugado)
         f32 translação x, y, z
         f32 escala x, y, z
         u8 pai (0xFF = raiz), u8, u16 id do osso
```

Depois dos ossos vêm os **pontos de encaixe**, de 32 bytes: 7 floats, `u8` osso, `u8` número
do ponto, `u16`. O jogo os procura pelo número (`0x41`, `0x42`, `0x61`, `0x62`, `0x86`) e
trava com *Invalid Memory Access* se não achar. Ao converter do 360/PS3, **não inverta o par
de `u8`**.

- **Ids de osso são globais:** 0 é a raiz, 31 o quadril, 32/33 a coluna, e assim por diante.
  Personagens diferentes compartilham ids para as partes iguais. É isso que permite
  copiar animações entre eles (o Humungossauro e o Ben têm 47 ossos em comum).
- **Pose de montagem:** o Ben é montado em pose de "T" (braços abertos); o Gigante, com os braços para baixo.
- **Onde ficam os esqueletos:** cada alien tem o seu no próprio `g_*.psp`. Os do **Gigante**
  e do **Ben** ficam no pacote da **fase final** (`l_tokd/l_tokd.psp`). Por isso o Gigante
  travava fora dessa fase: o modelo carregava sem esqueleto.

---

## 8. Redirecionar animação entre esqueletos

Copiar as rotações cruas não funciona: cada osso tem os eixos virados para um lado em cada
personagem. Foi por isso que, no primeiro teste, o Ben ficou deitado no chão.

O método (`redirecionar.py`, embutido no `cd_anims.py`):

1. Para cada quadro, monta a orientação **no mundo** de cada osso da origem (multiplicando pelos pais).
2. Calcula o quanto cada osso girou em relação à pose de montagem da origem.
3. Aplica esse giro sobre a pose de montagem do destino, com uma correção (`arco`) que
   alinha a direção do osso entre as duas poses (T × braços para baixo).
4. Volta para rotação **local** (dividindo pelo pai) e grava.
5. **Translação:** ossos parados usam a medida do destino; ossos que se movem (quadril)
   têm o deslocamento convertido para o espaço do pai do destino e reescalado pela
   proporção de tamanho entre os personagens.
6. Ossos sem par no destino (por exemplo, dedos) ficam parados na primeira pose do `idle_01`.
7. Remove chaves que a interpolação já reproduz (erro < ~0,6°) para economizar memória.

**Teste de controle:** redirecionar uma animação de um personagem para ele mesmo tem que
devolver a mesma animação (erro máximo 0,3°). Se isso falhar, o problema está no método.

---

## 9. Golpes (atk_*.ddf)

```
+0x00  u32 magic 0x1BADBABE
+0x04  registros de 224 bytes, um atrás do outro (a quantidade vem do tamanho do arquivo)
```

Um arquivo por personagem: `atk_bn` (Ben), `atk_hm` (Humungossauro), `atk_uh` (Ultimate
Humungossauro), `atk_wb` (Gigante), `atk_fa` (**Quatro Braços**) e `atk_ra` (**Rath**).
Os dois últimos são restos de personagens cortados da versão de PSP.

### Campos conhecidos (cada um com 4 bytes; o número é o índice do campo)

| Campo | Conteúdo |
|---|---|
| 0 | id do golpe (hash) |
| 1 | tipo do registro (`attackdefinition`) |
| 2 | dono (o mesmo para todos os golpes de um arquivo) |
| 4 | parece um endereço de memória (não copiar entre arquivos) |
| 8 | animação do golpe (hash) |
| 9 | animação de volta (`_out`, ou 0) |
| 12–23 | floats: dano, alcance, tempos (o 13 parece ser o dano) |
| 25 | marcas. `0x40000` = especial; `0x10000`/`0x4000` aparecem nas investidas |
| 36, 37 | **qual melhoria (upgrade) libera o golpe**. Golpes normais usam `0x8D0FBAAB, 0xFFF06ADF` ("sempre liberado") |
| 38 | grupo/tipo |
| 40 | **botão do especial**: crc32 de `special1`..`special4` (o mesmo nos 18 personagens); `attack` nos golpes normais |
| 41 | tipo/direção do golpe (crc32 de `tail`, `head`, `air`, `back`, `down`, `butt`...; não é um osso) |
| 44+ | lista de efeitos (atordoar, derrubar, empurrar) |

- **Três níveis por especial:** cada especial aparece três vezes no arquivo, com campos
  36/37 diferentes, um por nível de melhoria. Copiar um especial com os 36/37 de outro
  personagem deixa o golpe bloqueado, porque a melhoria nunca é comprada.
- **Campos (tabela do EBOOT em 0x3fa5e8..0x3fb4ac: tipo, posição, nome; campo = posição/4 + 6)**:
  6 inanim, 7 travelanim, 8 attackanim, 9 outanim, 10 aimanim, 11 animmask, 12 blendtime, 13 **attackdist**,
  14 attackoutdist, 15 dmgmultiplier, 16 turnspeed, 17 **attackRange**, 18 mindist, 19 maxdist,
  20 travelAnimSpeed, 21 **travelSpeed**, 22 targettype, 23 hitType, 24 hitDir, 25 flags, 26..35 armas (mão E,
  mão D, pé E, pé D, cabeça: activateeffect/deactivateeffect = EFEITOS), 36/37 **activatecollision /
  deactivatecollision** (golpes normais: 0x8d0fbaab / 0xfff06adf), 38 soundeffect, 39 insoundeffect,
  40 buttonid, 41 attackRange.type, 42 energycost, 43 energycostpersec, 44.. attackattribute (nome, fator), em
  pares: ex. Macaco-Aranha (0x305f6472, 2) só na fúria nível 1, ("special", 1), ("unblockable", 1). Ao copiar
  um registro sobre outro, mantenha os atributos do destino (dois especiais com o mesmo atributo exclusivo
  foi a provável causa do R + X do XLR8 sumir, testes 10 a 35).
- **Textura (cabeçalho de 128 bytes):** +6/+8 largura/altura (u16), +10/+11 log2 delas, +40/+42 largura/altura
  de novo, +44 hash. O jogo aceita até 512x512 (gtex_s.psp). UV da malha: byte 0..127 com deslocamento e escala
  na descrição (+20: u0, v0, escala u, escala v; as malhas do jogo usam a faixa real do UV), ou seja, 128 passos.
  (Até o teste 12 o mod tratava o 17 como "alcance" e o 13 como "dano"; 36/37 como "melhoria".)
- **Ficha "person" (psp.ddf, 1684 bytes)**: o EBOOT tem a tabela dos campos (0x3f3b00 em diante; entrada =
  u32 tipo, u32 posição nos dados da ficha, ponteiro para o nome sem a base de carga, +0xa0 = posição no
  arquivo). Ex.: speed.max 24, melee.damagemultiplier 252, melee.targetradius 728 (raio da área de acerto dos
  golpes corpo a corpo, 1,0 em todos), block.dodgeDist 300, specialeffects handleft/handright/footleft/footright
  208..220, ledge.hangtime 472, webshot.webspeed 676.
- **Armas = pontos de encaixe do esqueleto** (byte 29 do encaixe): 97 mão esquerda, 98 mão direita, 65 pé
  esquerdo, 66 pé direito (Fogo Fátuo: 65/66 nos pés; Humungossauro: na cabeça e na cauda; Macaco-Aranha: 65 na
  cauda, 66 no pé; 134 = raiz).
- **Eventos das animações de golpe** (chaves de 36 bytes: f32 tempo em 1/160 de quadro, marcas no u32 em
  +16): ligam e desligam as armas, desligar = ligar >> 3: mão esquerda `0x100000`/`0x20000`, mão direita
  `0x80000`/`0x10000`, pé esquerdo `0x4000`/`0x800`, pé direito `0x2000`/`0x400` (a volta da investida do
  Macaco-Aranha desliga `0x30400` = as duas mãos e o pé direito). `0x40000`..`0x8000` = zona de dano em volta
  (golpes de cauda e pisadas); os especiais têm uma janela ligada e desligada por `0x100`; `0x2` = som (hash
  do som no u32 seguinte).
- **Número do osso** (esqueleto e cabeçalho das animações) = índice na tabela de nomes do EBOOT
  (0x3d3868 no EBOOT decifrado): 0 unknown, 1 head, 2 neck, ..., 30 root, 31 pelvis, 32 spine, 37 l clavicle,
  40 l hand, 56 r clavicle, 59 r hand, 75 l thigh, 93 r thigh, 111 tail ... 115 tail4.
- **Registro dos golpes:** o jogo registra os golpes com `player:addstartattack(player, id)`
  toda vez que troca de forma (o script do Ben e de cada alien faz isso). Golpes novos
  precisam ser registrados do mesmo jeito.

---

## 10. Vozes (vo_eng.psp e vo_*.ds)

### Banco de vozes: FMOD FSB4

```
+0x00  "FSB4", u32 nº de amostras, u32 tamanho dos cabeçalhos, u32 tamanho dos dados,
       u32 versão (0x40000), u32 modo, 8 bytes zero, 16 bytes de hash
+0x30  cabeçalhos das amostras (80 bytes cada): u16 tamanho, nome (30 bytes, CORTADO),
       u32 amostras, u32 tamanho comprimido (+36), laços, modo, frequência, canais...
       depois os dados de cada amostra, cada um alinhado em 32 bytes
```

- **Nomes não são únicos nem ordenados:** como o campo do nome tem 30 bytes, nomes longos
  são cortados e alguns se repetem. Por isso amostras novas vão **sempre no fim**, para
  não mudar a posição das que já existem.

### Script de vozes da fase (vo_<fase>.ds)

Cada "falante" é uma função que recebe o tipo de fala e devolve qual amostra tocar:

```
função 0xe8c0396d (Ultimates):
  se tipo == crc32("humongousaur_name_callout") devolve crc32("ult_humongousaur_name_callout_01")
  se tipo == ... (derrota) devolve uma de duas, ao acaso
```

Na transformação, o jogo liga a Ultimate a essa função (`person:setvolookup`). Uma fala é
tocada com `player:playvo_ex(player, falante, tipo, prioridade, 0)`.

**Como o jogo acha a amostra (descoberto em 26/11, ainda sem solução):** o script devolve o
crc32 do nome COMPLETO (`ult_humongousaur_name_callout_01`), mas no banco o nome está cortado
em 30 bytes (`ult_humongousaur_name_callout_`) e alguns nomes cortados se repetem (três
`gwen_romd_timer_puzzle_hint_01`). Ou seja, o jogo NÃO acha a amostra pelo nome do banco: o
nome completo não aparece em nenhum arquivo extraído (só scripts e vo). O banco tem dois
grupos em ordem alfabética (falas comuns, depois as da fase). Por isso o grito copiado para
o fim do banco não toca (testado no 360 em 26/11: só a Ultimate da própria fase grita).
**Achado (26/11):** a lista é o `global/scripts/sounds.ddf`, um XML de texto:
`<sound name="ult_humongousaur_name_callout_01" id="181" bank="voice" .../>` no grupo
`dialog`. `id` = posição no banco de vozes DA FASE ATUAL, e cada nome tem um id só para o
jogo inteiro (o 181 só é o grito em Roma de dia). Por isso o `cd_vozes.py` (com o sounds.ddf)
põe os 5 gritos com nomes novos (`luis_ult_<alien>_grito`) nas MESMAS posições em todos os
bancos (enchendo com cópias da menor fala até lá) e acrescenta essas 5 linhas no sounds.ddf.

**Vídeos das cenas (fmv/*.pmf):** PSMF (cabeçalho de 2048 bytes; +8 = início dos dados) com MPEG-PS: vídeo
H.264 480x272 (0xE0, o ffmpeg lê direto) e áudio ATRAC3+ em pacotes privados 0xBD (o ffmpeg não acha): carga =
1 byte de canal (0) + 3 bytes, depois quadros com 8 bytes de cabeçalho `0f d0 HH HH` (HH: bits 13-15 taxa,
10-12 canais, 0-9 = (tamanho - 8) / 8; aqui 744 bytes, estéreo, 44,1 kHz) + dados. Num .at3 (WAV com o GUID
do ATRAC3+) o ffmpeg decodifica, mas com `-max_size <tamanho do quadro>` (senão sai com metade do tempo).
Legenda de cada vídeo: missions.ddf (+240/+304/+384/+448 nomes "fmv\\l_xxx\\yyy"; +368/+372, +380,
+512/+516, +520/+524 códigos de texto, tocados em sequência) ou script 0x4b7e7ca5("fmv/...", código).
Marcas: texto seguido de {n} = aparece por n s; {n} sem texto = pausa (a soma bate com a duração do vídeo).
O tocador desenha a legenda com o tamanho do objeto de tela +336 (ver cd_legendas.py). `cd_cenas.py` gera MP4.

**Quem fala cada legenda:** cada `<sound>` de voz do `sounds.ddf` tem `subtitle="SUB_GWEN_..."`, e o
código do texto no `psp_us.txt` é o crc32 desse nome de legenda. Assim 606 textos têm falante conhecido
(Gwen 253, Ben 67, Kevin 47, Octagon 27, Sunder 26...). Os tutoriais são quase todos da Gwen
(`gwen_*_tutorial_*`); as piadas, do Kevin (`kevin_*_humor_*`).

**Gritos das Ultimates:** cada fase só tinha o da Ultimate do evento dela. O `cd_vozes.py`
põe as cinco amostras em todos os bancos e acrescenta os cinco casos na função 0xe8c0396d
(como uma função nova no fim do script: a última vence).

---

## 11. Coisas do jogo usadas pelo mod

| Nome / hash | O que é |
|---|---|
| `gcurrentcharacter` | id do personagem atual |
| `gformdata[id]` | dados de cada forma (pacote, golpes, especiais da roda, Ultimate) |
| `switch_form_update` | lê os botões e troca de forma a cada quadro (o mod troca o SELECT e a roda) |
| `0x8F436AD3` | desenha a roda do canto (aliens ou especiais) |
| `btn_r1_cur` (0x643CCFE7) | R segurado (mostra os especiais na roda) |
| `switch_to_ultimate` | troca para a Ultimate (o mod chama a mesma coisa que os eventos) |
| `0x65661824(player, máscara)` | habilidades: 1 pular, 32 empurrar caixa, 64 correr, 128 planar, 1024 atacar, 2048 defender, 4096 teia |
| `playermgr:lockmovement/unlockmovement` | trava e destrava o movimento (usado na pose) |
| `person:playanim(person, hash, voltas, ?, callback)` | toca uma animação, com aviso no fim |
| `person:setscale(person, valor)` | tamanho do personagem |
| `overlay:setgloweffect(3, 1, 0)` | brilho da tela na transformação |
| `missionmgr:getcurrentmission()` | fase atual (usado para "1ª vez nesta fase") |

### Chuva (e neve): `rain.ddf` e o objeto global `0xbe50e28c`

O jogo tem um sistema de chuva (EBOOT 0x0884d7a4..0x0884f0c8), usado só em Paris. `rain.ddf` (tipo "rain",
0xb7528aad) tem registros de 88 bytes (nomes dos campos na tabela do EBOOT em 0x3f9144):

| Pos. | Campo | Paris (0x265d7f45) |
|---|---|---|
| +0 / +4 | `falltexture` / `hittexture` (crc da textura, de qualquer pacote carregado) | 0x0e391b35 / 0x0334267f (16x8, `l_pari/g_pari.psp`) |
| +8 / +12 | largura / altura da gota | 0,025 / 1,0 |
| +16 | `startheight` (acima da câmera) | 15 |
| +20 | `alphafactor` | 0,6 |
| +24 / +28 | largura / altura do respingo | 0,125 / 0,09 |
| +32 | `planeheight` (gota abaixo dela vira respingo; é a altura do chão) | 24,16 |
| +36 | `life` (do respingo) | 0,04 |
| +40 | `falldir` (vec3) | (0,05; 1; 0) |
| +52 | `maxpersec` | 250 |
| +56 | `falldir_rand` (vec3, sorteado de -1 a 1 vezes isto) | (0,09; 0; 0,09) |
| +68 | `speed` | -15 |
| +72 / +76 | `innerradius` / `outerradius` | 3 / 9 |
| +80 / +84 | máx. de respingos / de gotas (int; o EBOOT corta em 40 / 92) | 40 / 600 |

- As gotas nascem num anel (inner..outer) em volta de um ponto à frente da câmera (câmera + frente × outer) e
  caem durante `max / maxpersec` segundos (o maxpersec é reescalado se o máximo for cortado). Não há teste de
  teto: o script da fase habilita só nas áreas abertas.
- Scripts: `rain:change(registro)` recria o gerenciador com o registro, `enable`/`disable` (atualiza ou não),
  `turnon`/`turnoff` (aparece/some com fade de ±0,25/s até 0,5), `israincell`, `israining`, `setfog`.
- O gerenciador é criado no começo de cada fase (registro padrão, desligado) e destruído no fim
  (0x0886e6bc / 0x0886e7c4). O `cd_neve.py` usa tudo isso para fazer neve.

---

## 12. Como testar e não se perder

1. **Uma mudança por vez.** Se mudar três coisas e travar, você não sabe qual foi.
2. **Testes de diagnóstico:** quando não souber a causa, monte uma versão em que cada
   parte testa uma hipótese (como o combo do Ben com um golpe diferente em cada parte).
3. **Compare com o original:** confira byte a byte que o que você não quis mexer
   continua igual. As ferramentas fazem isso sozinhas sempre que podem.
4. **Simulador:** o simulador da máquina dos scripts (`simulador.py` + `testes.py`) roda
   o `globals.ds` com o mod fora do jogo. Ele pega muito erro antes de você abrir o PPSSPP.
5. **Desenhe:** para animações, desenhar o esqueleto em "bonecos de palito" (matplotlib)
   mostra na hora se a pose está certa.
6. **Anote no GitHub:** cada descoberta nova vai para este arquivo, e cada versão do mod ganha uma linha no changelog.

---

## 13. Armadilhas conhecidas

- **Arquivo baixado de novo vira `nome(1).py`:** o comando continua usando o antigo. Apague
  o velho antes de baixar, ou renomeie.
- **Save state do PPSSPP** guarda a memória inteira, incluindo os scripts antigos. Teste
  sempre carregando o save do próprio jogo.
- **Nunca altere funções que o jogo usa em outros lugares** (callbacks de IA, de fase, as
  do EBOOT): faça uma cópia modificada com um nome novo, ou só acrescente.
- **Booleano não é número:** contas com o valor da instrução 02 dão erro silencioso. Use números (03).
- **Os nomes dos campos da tabela de personagens** podem enganar. Confira no script desmontado.
- **Não publique arquivos do jogo** no GitHub (ISO, EBOOT, `.ds`, `.psp`, `.ddf`, saves, `cd_nomes.txt`).
  As ferramentas sempre trabalham com a cópia de quem está usando.

## Ben 10 Alien Force: Vilgax Attacks (PSP, ULUS-10488)

Mesmo motor do Cosmic Destruction (Papaya Studio). Os scripts `.ds` têm a mesma assinatura
0x1BADBABE e o desmontador lê o `globals.ds` inteiro (315 funções) sem erro. Parte dos nativos
mudou entre os dois jogos: compare antes de reaproveitar código.

### ARCV (`PSP_GAME/USRDIR/psp_ben10.bin`)

Quase todo o jogo fica num pacote só.

| Posição | Conteúdo |
|---|---|
| 0x00 | `ARCV` |
| 0x04 | u32 quantidade de arquivos (721) |
| 0x08 | u32 tamanho total do pacote |
| 0x0C | registros de 12 bytes, ordenados pelo hash: u32 posição (múltiplo de 0x800), u32 tamanho, u32 `crc32(caminho em minúsculas)` |

Os caminhos são do mesmo tipo do Cosmic (`global/scripts/globals.ds`). Aliens: `global/a_XX.psp`
(modelo/animações), `global/e_XX.psp` (efeitos), `global/snd_psp/swpXXX.fsb` (sons), com
bc Big Chill, bs Brainstorm, cb Cannonbolt, cs Chromastone, ec Echo Echo, gp Goop,
hm Humungousaur, jr Jetray, sf Swampfire, sm Spidermonkey. `cd_arcv.py` lista e extrai.

### CARC (314 arquivos dentro do ARCV)

Pedaços comprimidos que **sobrescrevem partes de outros arquivos do pacote** (por exemplo
trechos de `l_ence/l_ence_t.psp`). Cuidado: mudar um `.psp` de fase pode ser desfeito por um CARC.

- Cabeçalho: `CARC`, u32 grupos, u32 registros, u32 tamanho total.
- Registros de 24 bytes: u32 hash, u32 tipo, u32 posição, u32 tamanho guardado, u32 destino, u32 tamanho final.
  - tipo 2 = grupo: o hash é o arquivo alvo; posição = onde começa a tabela dos pedaços; o 4º campo é a quantidade.
  - tipo 0x80000001 = pedaço comprimido que vai para o `destino` dentro do arquivo alvo.
  - tipo 0 = guardado sem compressão; tipo 1 = comprimido.
- Compressão: bloco `SSZL`, u32 0, u32 tamanho comprimido, u32 tamanho final, depois LZSS clássico
  (byte de flags lido do bit menos significativo, 1 = literal; referência de 2 bytes:
  posição = b0 | (b1 & 0xF0) << 4, tamanho = (b1 & 0x0F) + 3; anel de 4096 bytes cheio de zeros,
  começando em 4096 - 18). Conferido: a amostra descomprime consumindo exatamente os bytes guardados.

## Pacotes do PS3 (`.ps3`, assinatura `vaps`) comparados com o PSP

Diagnóstico de 23/11/2026 com `g_hm.ps3`, `g_fa.ps3` (PS3) e `g_hm.psp` (PSP). O contêiner é o mesmo
`spav` em big-endian; os 9 subpacotes têm os mesmos tipos. Ao converter, troque a ordem dos bytes
**campo a campo** (u32, u16, i16), não palavra a palavra.

| Tipo | Conteúdo | PS3 vs PSP (Humungossauro) | Conversão |
|---|---|---|---|
| 12 | esqueleto | mesmo hash e mesmo tamanho (2.504 bytes); mesmos registros de 44 bytes | fácil (só bytes) |
| 13 | cabeçalhos de animação | mesmos nomes e layout (852 bytes); PS3 tem 54, PSP 43 | fácil |
| 9 | trilhas | mesmos tipos (bytes `10 02` rotação, `04 01` translação, `0c 04` escala, `0a 09` eventos); chave de rotação de 8 bytes igual (i16 x,y,z + i8 w + u8 quadro). O PS3 guarda bem mais chaves (o PSP foi enxugado) e usa o 2º byte 0x50 em vez de 0x10 | média (trocar bytes + enxugar) |
| 0 | texturas | PS3 até 1024x1024 em formato próprio (cabeçalho `90 43 40 00`); PSP 32x32 a 128x128, 8 bits com paleta | trabalhosa (decodificar, reduzir, criar paleta) |
| 3 | materiais | estruturas diferentes | a estudar |
| 4 e 22 | malha (descrições e vértices) | PS3 muito maior e com outro formato de vértice | **difícil: é o bloqueio** |
| 24 | sons (FEV1 + FSB4) | PS3 1,5 MB, PSP 100 KB | trabalhosa (outro codec); dá para usar sons de outro alien |
