# Formatos do Ben 10: Protector of Earth (PSP)

Tudo aqui foi decifrado comparando os arquivos do disco com a memória de save states do PPSSPP.
Os detalhes de cada descoberta estão em `../../docs/pendencias.md` (seções do PoE).

## Disco

- `PSP_GAME/USRDIR/`: 352 pacotes `NN_MM.r4s` (dados) e `NN_MM.r4m`, um par por fase ou tela
  (veja `fases.md`), mais `levels.txt` (lista das fases), `game.txt`/`cdgame.txt` (tipos de colisão e
  configurações), `movies/` (181 MB de vídeos).
- `PSP_GAME/SYSDIR/boot.bin` é um **ELF sem criptografia** (o executável pode ser estudado direto).
  O PPSSPP também grava o executável descriptografado em `memstick/PSP/SYSTEM/DUMP/ULUS10307_EBOOT.BIN`.
- `99_95.r4s` = "Player Wad": malhas, esqueletos, animações e efeitos dos seis heróis.
  `99_99.r4s`: depois dos blocos, cerca de 52 MB de áudio.

## Pacote `.r4s` (`../cd_r4s.py`)

Cabeçalho em `0x7C`: tamanho sem compressão, 0, bloco 1 descomprimido, bloco 2 descomprimido, bloco 1
comprimido, bloco 2 comprimido; dados a partir de `0x1FC`. Byte de controle `c`:
- `0x00-0x3F`: `c+1` bytes literais;
- `0x40-0x7F`: repete o byte seguinte `(c & 0x3F) + 2` vezes;
- `0x80-0xFF`: copia `(b2 & 0x0F) + 2` bytes de `0x801 - (((c & 0x7F) << 4) | (b2 >> 4))` bytes atrás.

O bloco descomprimido é uma imagem da memória com **deslocamentos no lugar dos ponteiros** (o jogo corrige
os ponteiros ao carregar). Os objetos começam com uma etiqueta de tipo `0x62xxxx`
(`0x623a54` = paletas de ossos, `0x62387c`/`0x623800` = texturas).

## Modelo

Cabeçalho do modelo (com o nome, por exemplo `M_mask` = XLR8, `M Arms` = Cipó Selvagem): `+0x10` ponteiro dos
registros, `+0x30` número de malhas. Registro de malha (52 bytes):

| Offset | Conteúdo |
|---|---|
| `+0x00` | material (textura em `material + 8`) |
| `+0x08` | `0x00ff0003` = malha com pesos; `0x00XX0202` = peça rígida presa ao osso `XX` |
| `+0x20` | malha (cabeçalho de 0x40 bytes: vértices em `+0x40`, número de vértices em `+4`, limites) |
| `+0x2C` | **índice** da paleta de ossos (não é ponteiro) |
| `+0x30` | formato dos vértices: `0x1C5A2` (com pesos) ou `0x1A2` (rígido) |

Vértice `0x1C5A2` (36 bytes): **8 pesos de 16 bits** (tipo de peso 2; 0x8000 = 1,0), UV de 16 bits
(valor/4096), normal de 8 bits, posição em float. (Lidos como bytes, os pesos parecem cair em posições ímpares:
são os bytes altos.) O peso `k` vale para o osso `paleta[k]`; nenhum peso cai fora da paleta. As malhas estão na **pose de ligação**, no espaço do personagem (Y para cima; os heróis
olham para -z). Cada malha é desenhada como uma faixa de triângulos.

**Paletas de ossos:** objeto `0x623a54` logo antes do modelo: `+4` número de paletas, `+8` ponteiro da tabela;
cada entrada = (`u32` quantidade, ponteiro para os índices `u16` de osso). O peso `k` do vértice vale para o
osso `paleta[índice da malha][k]`. Exemplo (XLR8): paleta 3 = raiz, coxas, canelas e pés.

## Esqueleto

Ossos de 64 bytes: nome (até 40 bytes), `u32` **índice do pai**, primeiro filho, próximo irmão, posição local
(3 floats; não há rotação). Logo depois dos ossos, uma matriz 4x4 por osso: a **inversa da pose de ligação**
(vetor-linha, `v' = v @ M`). Invertendo-as, a posição local de cada osso confere com a guardada (erro 0).

| Posição em `99_95` | Ossos | Personagem |
|---|---|---|
| `0x1cbc10` | 43 | Cipó Selvagem |
| `0x1cdff0` (+ `DBALL` 9) | 23 | Bala de Canhão |
| `0x1d0010` | 35 | XLR8 (`D_tail1..5`, `M_mask`) |
| `0x1d2290` | 36 | Chama (`D_Fire`) |
| `0x1d46b0` | 40 | Quatro Braços |
| `0x1d7c70` | 36 | Ben (`M omni display`) |

## Animação

Registro com nome (32 bytes); `+0x20` máscara de ossos (64 bits), `+0x38` duração (s), `+0x44` b1 = canais
animados, b0 = canais parados, `+0x50` lista de canais (int8: `v < 0` = só rotação do osso `~v`, `v >= 0` =
rotação e posição do osso `v`; animados primeiro), `+0x54` número de quadros, `+0x58` tempos (float, 0 a 1).
- `+0x68`: rotações animadas, quadro a quadro, 32 bits por canal, "três menores": bits 0-1 = índice do maior
  componente (x, y, z, w), três componentes de 10 bits, `(v - 512) / 512 / sqrt(2)`.
- `+0x6c`: rotações paradas (6 bytes, componentes de 15 bits, `(v - 16384) / 16384 / sqrt(2)`); depois o quadro 0
  com uma posição (3 floats) por canal; depois, por quadro, uma posição por canal com `v >= 0`.

Nomes: `walk`, `run`, `Idle_Combat`, `jump_*`, `block_*`, `hit_*`, combos `atk_l/ll/lll/h/hh/hhh/lh/llh/hhs`,
pulo `atk_jump_*`, especiais `Atk_S*`/`Atk_SS1-3`, `atk_coop`. O XLR8 tem 57 animações; o Chama, 36 ossos e
o conjunto completo; o Cipó também tem `atk_s_swing_*` e `atk_s_hand_stretch_forward`.

## Textura

Objeto `0x623800`: largura, altura, paleta de 256 cores RGBA, 8 bits por pixel, embaralhada no padrão do PSP;
os pixels começam 16 bytes depois do ponteiro.
