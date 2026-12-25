# Pendências, em ordem

Cada item tem o que já se sabe e o **próximo passo concreto**. Ao terminar um, mova o resultado
para `docs/estado.md` (e para `docs/historico.md`, se houve uma lição).

## Confirmar no jogo (correções já feitas, só falta testar)

1. **Gritos das Ultimates.** O mod chama `player:playvo_ex(player, global 0xE8C0396D, crc("<alien>_name_callout"), global 0xDA9FD054, 0)`
   0,5 s depois da troca. Se não tocar: testar outra prioridade (as fases usam também `0x3240F64B`,
   `0xF62DCABA`, `0x2A9E34CC`) ou chamar do mesmo jeito que as fases, no callback da animação.
2. **Ben gigante (R + SELECT).** Agora o tamanho é reaplicado a cada quadro. Se falhar, descobrir com o
   Luis: não acontece nada, abre a tela de troca, ou cresce e volta?
3. **Pose curta da transformação** (trava de 1,5 s).
4. **Gigante em qualquer fase** com o `g_wayb.psp` completo.

## Humungossauro Supremo

5. **Quebrar parede.** A investida do Humungossauro normal (`shoulder_charge`, marcas `0x55EB4`) tem a
   mesma marca que o varal da Ultimate (`clothesline`). Próximo passo: pedir para o Luis usar o varal
   numa parede rachada (Roma de dia tem `#unique_evtbx_tut_humo_breakable_wall_01`). Se não quebrar,
   passar o `shoulder_charge` do `atk_hm.ddf` para a Ultimate (animações + golpe + registro).
6. **Alavanca.** A animação `pry_01` já foi copiada. Suspeita: o objeto checa o personagem ou uma
   habilidade. Próximo passo: perguntar a fase e procurar o objeto da alavanca no `l_<fase>.ds` e no `archetyp.at`.

## Ferramentas para quem não programa

7. **Tradução para português (feita em 22/11/2026).** As 1.277 frases do `psp_us.txt` foram traduzidas
   (`traducao_pt.txt`, fica só com o Luis: deriva do texto do jogo, não vai para o GitHub). Teste de acentos
   confirmado no jogo. Falta: conferir no jogo textos cortados nos menus e o tempo das legendas.
   Nomes usados: Humungossauro, Friagem, Fogo Fátuo, Eco Eco, Macaco-Aranha, Tartagira, Quatro Braços,
   Gigante, Supremo; Water Hazard, Armodrillo, AmpFibian, NRG e Rath sem mudança. `trocar_nome.py` troca um nome.
8. **Editor de golpes** (`atk_*.ddf` ↔ texto legível).
9. **Descompilador de scripts** (`.ds` → pseudo-Python e de volta).
10. **Configuração em texto** (`mod.ini`) lida pelo `cd_kit.py`.
11. **Exemplos sem arquivos do jogo** (pacote, golpe e banco de voz falsos) para testar as ferramentas sem a ISO.

## Quatro Braços (experimental)

`python cd_quatro.py xbox.iso ps3.iso psp_ptbr_com_gigante.iso saida.iso` cria uma ISO com o
Rath e o Quatro Braços. Do PS3 vêm modelo, textura, esqueleto e animações (`g_fa.ps3`); o
cadastro, a transformação e os golpes já estavam no PSP (`gld_w32.ds`, `atk_fa.ddf`), assim como
os sons (`snd_psp/fourarm`). Atalho: Humungossauro + R + SELECT. `python testes/quatro.py saida.iso`
confere os atalhos no simulador (testado no PPSSPP: funciona).

**V2, falta testar no PPSSPP:**
- Caixas: os dois recebem a máscara de habilidades do Humungossauro (`global 0x2110921C`).
- Paredes (hipótese): especiais de força 4 passam a ter marca `|0x14000` e força 5 (campos 25 e 45
  do `atk_*.ddf`), como o `shoulder_charge`. Se a parede não quebrar, o critério é outro (nativo).
  Se um especial ficar estranho (avançar, travar), tirar a marca e deixar só a força.
- Eventos de Ultimate (`cd_eventos.py`): a fase trava os botões (`0xC16EF1C4`); `F_QUADRO` agora
  recebe o controle e o SELECT volta para o Ben; no alien do evento, SELECT vira a Ultimate de novo.
  Não testado: áreas de câmera fixa e o fim do evento com outro alien ativo.

**V3 (Roma, luta do Vulkanus), falta testar:** a V2 falhou nas caixas não, mas no SELECT e nas
paredes. A arena usa câmera em trilho (o controle vira `F_ZONA`); agora o SELECT do evento vale
também ali, desliga `ZONA_ATIVA` e devolve `switch_form_update`. Um clarão na tela indica que o
botão chegou ao mod. O experimento das paredes foi retirado; falta saber com que golpe o
Humungossauro normal quebra a parede.

**V4: travou na parte do Vulkanus** (PPSSPP, "Invalid Memory Access", muitas chamadas aninhadas;
causa não confirmada). V5: `setinputcb` deixou de ser chamado de dentro do controle (só `F_ZONA`
religa, por timer). Se ainda travar, comparar com a ISO sem `cd_eventos` para isolar.

**V5 (PPSSPP):** as paredes quebram (tipo de corpo do Humungossauro). A cena da Ultimate em Roma
(`l_romd.ds`, `0x11152a3b`) derruba o jogo se começar com outro alien; a causa não é conhecida.
**V6, falta testar:** `cd_eventos.romd` transforma o jogador no Humungossauro 2 s antes da cena.
Depois dela, testar o SELECT.

**V6 (PPSSPP):** a cena funciona com a transformação antes dela; o SELECT na Ultimate volta para o
Ben, mas o Ben não conseguiu virar outros aliens.
**V7, falta testar:** com outro alien a cena não acontece (`cd_eventos.romd`; no fim da luta só se
chama `loadpreultimateform` para a fase seguir); Ben num evento usa o direcional mesmo com
`isabletotransform` falso (hipótese). Se Vulkanus não tomar dano sem a Ultimate, rever.

**V7 (PPSSPP):** a cena foi pulada, mas a troca de alien ficou travada na arena e o jogo caiu no
fim (ponteiro nulo): o golpe final (`l_romd.ds`, `0x66d364a3`) anima o Humungossauro e chama
`switch_to_ultimate`.
**V8, falta testar:** sem a cena, SELECT/direcional liberados (também na câmera em trilho); o golpe
final prepara o Humungossauro Supremo antes (3 s + 2 s) e só então roda.

**V8 (PPSSPP): caiu na entrada da cena** com o Quatro Braços. A diferença para a V7 eram os
`setinputcb` automáticos (timers na cena pulada e em `F_ZONA`). **V9** os retira; o controle só
volta quando se aperta SELECT. Regra: não religar o controle sozinho durante cena.

**V9 (PPSSPP): caiu no mesmo lugar**, agora com ponteiro nulo (`0x0000000c`, igual ao fim da V7).
Tirar os `setinputcb` automáticos não bastou. Fazer a cena do Vulkanus sem o Humungossauro (V7 a
V9) não funcionou; só a V6 (transformar antes da cena) passou por ela. Falta saber se `0x66d364a3`
é o golpe final ou a própria cena de entrada.

**Decisão (21/12):** ficar com a versão normal (só Rath e Quatro Braços). `cd_quatro.py` voltou a
gerar essa versão (arquivos iguais aos da ISO testada); `--caixas` acrescenta empurrar caixas.
`cd_eventos.py` fica no projeto como experimento, **não é usado**: derruba o jogo na luta do Vulkanus.

**Mudanças da V4, ainda por testar (na V6):**
- SELECT: causa achada. A luta chama `switch_to_ultimate` sem travar os botões; na Ultimate
  (id > 10) o SELECT passa por `F_RODA`, que ignorava a Ultimate da fase. `testes/quatro.py`
  reproduz o caso.
- Paredes: o Humungossauro normal quebra com um soco, então a parede olha quem bate. Rath e
  Quatro Braços passam a registrar o tipo de corpo dele (`settype`, `0xe201c289`). Hipótese.

## Slots novos na roda (experimental)

`python cd_quatro.py ... saida.iso --slots` (`cd_slots.py`): Ben + R + SELECT troca cima/direita da
roda por Quatro Braços e Rath (`PRECARREGAR`, que descarrega os anteriores) e volta. Os dois contam
como aliens comuns no `switch_form_update`; SELECT com eles volta para o Ben. Substitui o "Ben
gigante" do R + SELECT. Testes: `testes/slots.py`. Testado no PPSSPP: funciona. Ainda não se sabe
o que acontece ao carregar um save gravado com a página 2 aberta.

## Aliens do Protector of Earth (PSP): compressão decifrada (23/12)

ISO `Ben 10 - Protector of Earth (USA).iso`. Recursos em `usrdir/*.r4s` / `*.r4m` (assinatura `BIGB`, versão `0xA3`).
**`cd_r4s.py` descomprime os 352 arquivos** exatamente nos tamanhos do cabeçalho (decifrado comparando o arquivo com
a memória do save state). Cabeçalho em `0x7C`: tamanho sem compressão, 0, bloco 1 descomprimido, bloco 2
descomprimido, bloco 1 comprimido, bloco 2 comprimido; dados a partir de `0x1FC`. Controle `c`: `0x00-0x3F` = `c+1`
literais; `0x40-0x7F` = repete o byte seguinte `(c&0x3F)+2` vezes; `0x80-0xFF` = cópia de `(b2&0x0F)+2` bytes a
`0x801 - (((c&0x7F)<<4)|(b2>>4))` bytes atrás.

O bloco descomprimido é uma imagem da memória com deslocamentos no lugar dos ponteiros (o jogo só corrige os
ponteiros ao carregar). Malhas: cabeçalho de 0x40 bytes (`u32` posição dos vértices = cabeçalho + 0x40, `u32`
quantidade, 0, limites em float) seguido dos vértices, tipo `0x1C5A2` (36 bytes: 8 pesos de 8 bits, UV de 16 bits,
normal de 8 bits, posição float), anotado na tabela de cada modelo. `05_10.r4s` ("Hero Viewer") tem 23 grupos de
malhas: grupo 16 = XLR8 e 17 = Chama (conferidos com os save states), bola = Bala de Canhão, ombros largos =
Quatro Braços, 6/21/22 parecem o Ben. Parte das malhas está no espaço do osso: falta o esqueleto para montá-las.
**Lobisben (Wildmutt) não existe no PoE**: só aparece como nome de vídeo dos extras e numa fala. Cipó Selvagem
(Wildvine) é jogável (`99_99.r4s` etc.); falta identificar o grupo dele.

**Heróis jogáveis: `99_95.r4s`** (bloco 1, 6,2 MB) tem malhas, esqueletos, animações e efeitos dos seis heróis.
- **Objetos** começam com uma etiqueta de tipo `0x62xxxx` (`0x623a54` = paletas de ossos, `0x62387c`/`0x623800` =
  texturas). Cada malha tem um registro de 52 bytes no modelo: `?, 0, 0xff0003, limites, malha, 0, 1, índice, 0x1C5A2`.
  Paletas de ossos: listas de 8 `u16` (os 8 ossos de cada desenho).
- **Esqueleto**: cabeçalho `[... u16 n-1, u16 n, ptr+8, ptr ossos, ptr matrizes (logo depois dos ossos), identidade]`.
  Osso = 64 bytes: nome (até 40 bytes), `u32` pai, primeiro filho, próximo irmão, posição local (3 floats).
  Matrizes 4x4 (64 bytes) depois dos ossos (pose de ligação ou inversa: a conferir).
  Esqueletos: `0x1cbc10` 43 ossos = **Cipó Selvagem** (o script de `walk` aponta para ele e os eventos são `WV_step`);
  `0x1cdff0` 23 + `DBALL` 9 = Bala de Canhão; `0x1d0010` 35 (`D_tail1..5`, `M_mask`) = XLR8; `0x1d2290` 36 (`D_Fire`)
  = Chama; `0x1d46b0` 40 = Quatro Braços; `0x1d7c70` 36 (`M omni display`) = Ben. Efeitos com malha e ossos próprios:
  `XLR8Tornado`, `HBInfernoTornado`, `FireTendrils`, `HBcrescent`, `FATornado`, `Rock0..9`, `Cyclone`, `CBspinmesh`.
- **Animação** (ex.: `walk` do Cipó Selvagem em `0x75260`): nome (32 bytes), `+0x20` máscara de ossos (64 bits),
  `+0x38` duração, `+0x3c` 0.01, `+0x40` 0.1, `+0x44` `0x26002605`, `+0x4c` 3, `+0x50` ptr de 41 bytes por osso,
  `+0x54` quantidade de chaves, `+0x58` ptr dos tempos (float, 0..1 normalizado, passo 0,025), `+0x5c..` ptrs dos
  dados. **Decifrado (23/12), ferramenta `cd_poe.py`** (listar esqueletos/animações e desenhar quadros):
  `+0x44` b1 = canais animados, b0 = parados. Lista de canais (int8): `v<0` = só rotação do osso `~v`; `v>=0` =
  rotação e posição do osso `v`; animados primeiro. `+0x68`: rotações animadas, quadro a quadro, 32 bits por canal,
  "três menores" (bits 0-1 índice do maior entre x,y,z,w; componentes de 10 bits nos bits 2-11, 12-21, 22-31,
  `(v-512)/512/sqrt2`). `+0x6c`: rotações paradas (6 bytes, mesmo esquema com 15 bits nos bits 2-16, 17-31, 32-46,
  `(v-16384)/16384/sqrt2`), alinhado a 4; quadro 0 com uma posição (3 floats) por canal na ordem da lista; depois,
  por quadro, uma posição por canal com `v>=0`. `+0x70` (opcional): posição de cada quadro nesse trecho.
  Conferências: 100% das chaves válidas e 99,9% com o maior componente omitido; ordem dos componentes pela
  continuidade nas trocas de índice (0,969 contra <=0,73); rotações paradas = animadas em repouso (mediana 0,99998);
  desenhos: caminhada do Ben e do Chama, corrida do XLR8 (cauda para trás), vinha do Cipó Selvagem esticando o braço.
- Nomes: `walk`, `run`, `Idle_Combat`, `jump_*`, `block_*`, `hit_*`, combos `atk_l/ll/lll/h/hh/...`; do Cipó Selvagem
  também `atk_s_swing_forward/backward` e `atk_s_hand_stretch_forward`. `99_99.r4s`: depois dos blocos, ~52 MB de áudio.

## Bala de Canhão (e outros) do Vilgax Attacks: em estudo

ISO `Ben 10 - Alien Force - Vilgax Attacks (USA).iso` (abre com `cd_arcv.py`). Aliens novos para o
Cosmic: Cannonbolt (`cb`), Chromastone (`cs`), Brainstorm (`bs`), Goop (`gp`), Jetray (`jr`).
- `global/a_cb.psp`: só animações (blocos 13 e 9, 38 animações), mesmo contêiner `spav`.
- Modelo e textura não estão em pacote próprio: parecem vir do streaming das fases
  (`l_*/l_*_s.psp`: cabeçalho com contagem e tabela de (hash, posição, tamanho)). Esqueletos nos
  `l_*.psp` (bloco 12). `l_null/l_null_s.psp` cita `cannonbolt` a partir da posição 480304.
- Não há `atk_*.ddf`: os golpes precisam ser remontados no formato do Cosmic com as animações dele.
- 21/12: a malha não foi achada no streaming (as citações de `cannonbolt` perto de 480304 são
  registros de propriedades, não geometria; o `_s.psp` tem vários blocos com tabela própria e só
  três foram lidos).
- Próximo passo: ler a malha da memória, por um *save state* do PPSSPP no Vilgax com o
  Cannonbolt na tela (precisa do módulo `zstandard`).

O `.ppst` do Protector of Earth (`ULUS10307_1.01_0.ppst`) é comprimido com zstd; falta o módulo
`zstandard` para abrir.

## Especial do Alien X (V1, falta testar no PPSSPP)

`python cd_alienx.py vilgax.iso jogo_com_mod.iso saida.iso`: corta 98–118 s de `fmv/l_belr/l_07_d.pmf`
(sem recomprimir), cria `fmv/alienx.pmf` e o comando Ben + R + baixo. No fim chama um laço sobre os
objetos da fase e elimina só os tipos de capanga (`person:gettype`). `testes/alienx.py` confere no
simulador. Não se sabe ainda: se o motor toca o trecho e chama o retorno, e se os inimigos das
ondas estão na lista de objetos da fase.
V1 no PPSSPP: o comando funciona, mas fica tela preta. Teste em curso: `... Alien X teste.iso`, com
`fmv/alienx.pmf` apontando para `papaya.pmf` (vídeo original). Tocou (o erro era o corte), mas
ninguém sumiu: `mission.0x095191e5` só tem os personagens nomeados.
V3, falta testar: áudio anterior à imagem removido, dois pacotes de som no começo e relógio (SCR)
igual ao original; as 27 funções de nascimento de capanga (e as redefinições em `l_mili`,
`l_pari`, `l_romd`) anotam cada um, e o especial elimina os anotados.
V3 no PPSSPP: o vídeo do Alien X toca; os capangas continuam. V4 (diagnóstico): elimina no aperto
do botão e toca `papaya` se a lista estiver vazia.

**Câmera (pedido):** `global/scripts/player.ddf` tem dois blocos `camera3rdperson` (hash em ~45172):
ângulo 30, distância 6,25, altura 1,5/1,43, limites de inclinação 1,222 e -0,436. Significados
inferidos pelos valores; confirmar mudando um por vez. `cd_camera.py jogo.iso 9.5` muda só a
distância (no lugar); aplicado na V4, falta testar.

**Resolvido na V8 (PPSSPP):** sem anotar/eliminar capangas a onda termina. `--eliminar` fica como
experimento; para religar, achar um jeito de eliminar sem embrulhar as funções de nascimento.

**V7 também não termina** (não há barra de chefe nessa onda: a hipótese estava errada). V8 teste:
só o vídeo, sem funções de capanga embrulhadas e com as fases da `Slots novos`; a câmera fica.
Se a onda terminar, a causa é a anotação/eliminação.

**V6 (PPSSPP): a luta do Vulkanus não termina** (o jogo roda, o Supremo se mexe); na `Slots novos`
termina. V7, falta testar (hipótese): com a barra de chefe na tela (`0xFB9CBBEE`) o especial toca o
vídeo sem eliminar capangas. Se ainda falhar sem usar o especial, suspeitar das funções de
nascimento embrulhadas (`l_romd`) e da câmera.

**PoE, segunda tentativa:** o `.ppst` abre sem instalar nada: o zstd começa no byte 176; `7z x` do
7-Zip 26 extrai 40 MB com a memória (dados já descomprimidos, com XLR8 e Heatblast). Compressão
do `.r4s`: `c<0x20` = c+1 literais; `0x40–0x7F` = repetir o byte seguinte `(c&0x3F)+2` vezes;
`c>=0x80` = cópia de 2 bytes, tamanho `(b2&0x0F)+2`, posição ainda desconhecida (não é distância
direta; parece índice de tabela hash). Alternativa sem decifrar: ler os modelos direto da memória.

**Modelo do Chama extraído (imagem em `cd_trabalho/chama/chama.png`).** Da memória do *save state*
(RAM do PSP a partir do byte 72 do arquivo descomprimido): listas de desenho do GE; personagem =
34 pedaços (`vtype 0x01C5A2` com 8 pesos e `0x1A2` rígidos, posições em float), matrizes de mundo
(`0x3A/0x3B`) e de ossos (`0x2A/0x2B`) na própria lista; texturas de 4/8 bits com paleta. Scripts de
pesquisa (não são ferramenta): `ler_desenhos.py`, `desenhar.py`. Faltam: textura da cabeça e de
alguns pedaços, o fogo (efeito à parte), esqueleto e animações. Caminho provável: vestir o modelo no
esqueleto de um alien do Cosmic.

**Chama no jogo, etapa 1:** `python cd_chama.py estado.ppst jogo.iso saida.iso` veste o modelo no
esqueleto do Fogo Fátuo (pesos do vértice mais próximo) e troca o `g_sf.psp`. As coordenadas de
textura do PoE usam escala e deslocamento (`0x48–0x4B`). **Cada fase tem sua cópia do `g_sf.psp`**
(9 ao todo, `l_romd/g_sf.psp` etc.): a primeira tentativa trocou só a global e nada mudou no jogo.
"Chama teste 2" troca as 9. No PPSSPP o Chama apareceu e se mexeu com o esqueleto do Fogo
Fátuo. "Chama teste 3" acrescenta labaredas na cabeça (geometria nossa) e rachaduras
amarelo-alaranjadas. No PPSSPP o rosto e o símbolo quase sumiam (a textura do rosto é uma folha
de expressões). "Chama teste 4" recorta só a área usada de cada textura e clareia o vermelho.
Ainda sem rosto: **o modelo estava do avesso** (o PSP só desenha a frente; nos aliens do Cosmic o
volume com sinal de `cd_rath.faces` é positivo). "Chama teste 5" corrige; falta testar. Ao
conferir modelos, desenhar descartando as faces de trás. Testado: "agora sim".
**Fogo animado (experimento, `cd_chama.fogo`)**: "Chama fogo teste" reveza a cada 5 s, via
`person:setbreath`, os efeitos `0xD29E8DBD`, `0x0A3418EC`, `0xBC373C9F` enquanto o Fogo Fátuo
está ativo. **Resultado: o jogo fecha ao virar o alien.** Removido do código; a ISO voltou a
`Chama.iso` com o `globals.ds` anterior. Não usar `setbreath` com efeito de outro tipo. Outras
ideias, não testadas: labaredas presas a ossos que já se movem, ou ossos e trilhas novos.
**Etapa 2 (depois do teste):** slot próprio na segunda página, sem substituir o Fogo Fátuo
(`g_ht.psp` + forma 20 copiando o cadastro dele).

## Chama e XLR8 na segunda página (V2, falta testar no PPSSPP)

**V3** (atual): na V2 o XLR8 saía estraçalhado e afundado. `corpo_psp` usava o centro da caixa da
descrição (no `g_sm` difere da matriz dos vértices, que é a que vale) e ignorava a segunda parte da
malha (a cabeça); e a pose do XLR8 não batia com a do esqueleto. Agora `cd_xlr8.py` dobra o corpo
para a pose do Macaco-Aranha, trecho a trecho (articulações escritas à mão). Conferido só a pose
parada, em desenho; animações e golpes ainda não.

**V3 confirmada pelo usuário** no PPSSPP ("funcionou tudo"). **V4** (falta testar): braços e pernas
mais grossos (`MAIS_GROSSOS` em `cd_xlr8.py`) e XLR8 mais rápido. A velocidade máxima é o float no
byte 24 da ficha `person` no `psp.ddf`; o XLR8 ganhou uma ficha própria (10.0 contra 5.5), escolhida
pela transformação `0x91B89FFB` quando a página 2 está na roda.

**V4 testada pelo usuário**: XLR8/Chama ok. Relato: em alguns pontos dos mapas (viram na luta contra
os capangas do Vulkanus) os inimigos congelam e o jogo segue normal. Não reproduzido. Análise
estática (comparando funções e arquivos): a V4 difere da V8 teste só em `globals.ds` (carregamento
dos aliens da roda `0xAAC6A726`, transformação do Macaco-Aranha `0x91B89FFB`, SELECT `0x85F1B043`,
função nova `0x54261a88`) e `psp.ddf` (ficha acrescentada); nada toca em inimigos, IA ou fases. Contra
o `Ben 10UA (Mod) PT-BR.iso` anterior, as mudanças são Rath/Quatro Braços, Alien X e câmera. Causa
desconhecida; precisa de save state com os inimigos parados, ou de teste na V8 e na `(Mod) PT-BR`.

**Bisseção (21/12):** V8 e V9 também congelam. `Teste S2` (original + `globals.ds` do mod antigo, com os 3
registros de especiais do Gigante desligados por `cd_semplyr.sem_golpes_do_gigante`) NÃO congela; a
`Teste S` original+script puro cai no `atk_bn.ddf` (acesso inválido em 0x34 ao entrar na fase). Logo o
mod antigo (script, a_plyr, g_u*, atk_bn, g_wayb) está inocente; a causa está no que foi acrescentado
depois (Rath, Quatro Braços, Alien X, câmera, Chama, XLR8, `psp.ddf`, `gld_psp.ds`) ou na tradução.
Escada de teste sobre a S2: `Escada A` = + Rath e Quatro Braços (`cd_quatro.py xbox ps3 S2 saida --slots`,
depois `cd_semgigante.py`). Próximas: B = A + Alien X (`cd_alienx.py`); D = B + câmera + `cd_novos.py`.
(`cd_quatro.py` já monta o Rath; `cd_rath.py` antes dele faz a ISO ser recusada.)

**Escada A (S2 + Rath + Quatro Braços): NÃO congela** (usuário). Rath e Quatro Braços exonerados.
`Escada B` = A + Alien X (`cd_alienx.py vilgax.iso A.iso B.iso`), A apagada para liberar disco.

**CHEATS (22/12):** no jogo original `primus` (Rath) e `classic` (Quatro Braços) só agem em Xbox/PS3 e ligam `postmission.unlocked[9]` (uma fase). `cd_cheats.py` copia `cheatentered` (frontend.ds) tirando a checagem de plataforma e gravando `unlocked[18]`/`[19]`; `cd_slots.aplicar(..., cheats=True)` só mostra cada um na roda se o respectivo `unlocked` estiver ligado. A conferir no jogo: persistência no save (criptografado, não dá para ver daqui) e a tela de digitação do menu CHEATS.

**CÂMERA (22/12):** `cd_camera.py ... 9.5 --altura 1.5` também sobe a câmera (multiplica o 2º número do registro, 2,0 e 2,25, hipótese: altura). Ao afastar de 6,25 para 9,5 sem subir, o ângulo cai de ~18° para ~12°. ISO de teste: `V11 (camera mais alta)`. Falta o usuário testar; a semântica do campo não foi confirmada.

**KIT ATUALIZADO (22/12):** `cd_kit.py` ganhou a opção 8 (Rath e Quatro Braços: `cd_quatro.py --slots` sobre o mod; acha as ISOs do Xbox 360 e do PS3 na pasta pelo conteúdo) e a 9 (`cd_camera.py` 9,5). A 8 liga o Gigante e o Ben com golpes e desliga a intro da 1ª Ultimate (a configuração aprovada). `--tudo --sem=vozes` monta direto. `testes/rath.py` e `testes/quatro.py` reconhecem ISO com e sem os atalhos antigos. Defeito conhecido: abrir a página antes do evento de Ultimate de Roma pode prender a Ultimate.

**DECISÃO DO USUÁRIO (22/12): manter a V15 (Rath e Quatro Braços na página 2, `Ben 10UA PT-BR - Chama, XLR8, Rath e Quatro Bracos.iso`) mesmo com o defeito: a Ultimate do Humungossauro Supremo em Roma não termina se a página foi aberta; a V15 também não resolveu. Pediu câmera melhorada (a definir). V11 segue como a versão estável sem Rath/Quatro Braços.**`n`n**V14 (fecha a página antes do evento) NÃO bastou (usuário abriu a página e a Ultimate não terminou).** Nova hipótese:
`g_ra.psp` e `g_fa.psp` foram montados sobre o pacote do Humungossauro e têm 36 recursos (tipos 0, 3, 4 e 14: efeitos,
materiais, partes da malha, texturas) IDÊNTICOS aos de `g_hm.psp`, com o mesmo hash. Com a troca sem descarregar os dois
ficam carregados junto do `g_hm` (o alien do evento de Roma), e o recurso é registrado duas vezes. **V15** = V14 +
`cd_dedup.py` (tira as 36 cópias dos dois pacotes; ficam com a malha, textura, esqueleto, animações e sons próprios;
usam as cópias do `g_hm`, que fica carregado). Risco: se o jogo não resolver recursos entre pacotes, o Rath/Quatro Braços
aparecem sem os efeitos de golpe. Se V15 também travar o evento: a troca sem descarregar é inviável com Rath/Quatro Braços;
ficar na V11 ou trocar aliens de forma fixa.

**CAUSA DA ULTIMATE PRESA ACHADA (22/12; INSUFICIENTE, ver acima):** a V12 passa o evento normalmente quando a página não foi aberta. No
começo do evento, o callback `0xd4786a27` (l_romd) chama `0x9a9fabac` (guarda a roda) e depois PROCURA nos slots 1..4 aquele
cujo `formid` == `T.0xe201c289` (o alien do evento), gravando o índice em `0xbf7142ce`. Com a página 2 aberta, os slots 1 e 2
mostram Quatro Braços e Rath e o slot do alien do evento pode ficar escondido: o jogo não o acha e o evento nunca termina.
**V14** (falta testar) = V12 + `cd_paginas.fechar_pagina` embrulhando `0x9a9fabac`: se a página 2 estiver aberta, devolve os
slots 1 e 2 antes da guarda e da busca. Teste: `testes/paginas.py` ("evento de Ultimate fecha a página...").

**V13 (diagnóstico) e V12:** testes antigos, ISOs apagadas.

**V12 testada (usuário): jogo normal (sem congelar), MAS a Ultimate do Humungossauro Supremo em Roma não termina (o
Ben continua transformado depois da luta).** Causa não achada. A rotina do jogo de voltar a Ben (`0xf02a2526`) está
idêntica à original na V12; o simulador não cobre o evento. **V13 diagnóstico** = V12 sem o código da troca
(`cd_paginas.py --so-bloquear`: Ben + R + SELECT não faz nada; sem gancho em `global_mission_unload`), mantendo
os registros do Rath/Quatro Braços de `cd_quatro --slots`, Chama/XLR8 no lugar de Fogo Fátuo/Macaco-Aranha e
a câmera. Se a Ultimate TERMINAR na V13: o culpado é o código de `cd_paginas.py` (gancho de fim de fase, guarda
de `TRAVA_INPUT`, ou a carga sem descarga). Se NÃO terminar: é `cd_quatro --slots` (patch de `switch_form_update`
ou registros) ou algo mais antigo; comparar com a V11 (sem `cd_quatro`). Pedido pendente: save state com a
Ultimate presa (variáveis do mod/evento) e confirmar se a V11 termina a Ultimate.

**V11 CONFIRMADA ESTÁVEL pelo usuário (sem troca de página): não congela.** A troca de página (descarregar + carregar
aliens no meio da fase) é o gatilho. **V12** (falta testar) = V11 + `cd_paginas.py`: Ben + R + SELECT troca só os slots 1
e 2 (Quatro Braços e Rath); a 1ª vez carrega só `g_fa`/`g_ra` com a rotina de carga do jogo (`0xaac6a726`, lista em
`0xc0e4d100`, callback em `0xc26104d1`) SEM a de descarga; depois só muda os `formid`. Ao fim da fase
(`global_mission_unload`, embrulhada) a roda volta ao normal. Cadeia: (Mod) -> `cd_quatro --slots` -> `cd_semgigante` ->
`cd_paginas` -> `cd_substituir` -> `cd_camera 9.5`. Testes: `testes/paginas.py`. Risco: não se sabe se o carregar sozinho
(sem descarregar) já basta para quebrar os inimigos; se V12 congelar, é o carregar. Descartar e ficar na V11.

**Resultados finais da bisseção (usuário): X1 (base + só g_ht/g_xl) e X2 (base + só o código das páginas) NÃO
congelam; D e V10 (os dois juntos) congelam.** Só a troca de página em jogo (descarregar/carregar 4 aliens no meio da
fase) explica. Verificado: os pacotes de aliens quase não compartilham recursos com os dos inimigos de Roma (0 a 5
hashes), então a causa não é recurso compartilhado; mecanismo exato desconhecido.
**V11** (`cd_substituir.py`): sem troca de página; Chama substitui os 9 `g_sf.psp` e o XLR8 os 9 `g_sm.psp` (nenhum
arquivo novo, 18 fichas, mod antigo + tradução + golpes do Gigante no Ben mantidos; Gigante Tartagira, Alien X e
Rath/Quatro Braços fora). Cadeia: (Mod) PT-BR -> `cd_semgigante` -> `cd_substituir` -> `cd_camera 9.5`.
Alternativa a estudar para voltar com Rath/Quatro Braços sem congelar: carregar sem descarregar (só mudar os
`formid` da roda, memória livre no BlockHeap ~6,6 MB).

**V10 (sem a 21ª ficha) TAMBÉM CONGELOU: a hipótese da ficha está REFUTADA.** Próxima divisão (base = (Mod) PT-BR
-> `cd_quatro --slots` -> `cd_semgigante`, sem Alien X): `Teste X1` = base + só `g_ht.psp`/`g_xl.psp` (e as
entradas no diretório da ISO); `Teste X2` = base + só o script de `cd_novos` (páginas, `CARREGA`, SELECT, sem
ficha; não abrir a página 2, faltam os pacotes). Se X1 congelar: pacotes/diretório. Se X2: script.

**(refutada) CAUSA PROVÁVEL ACHADA (21/12): a 21ª ficha `person` do `psp.ddf`.** Resultados do usuário: S2 (original + script do mod
antigo) ok; Escada A (S2 + Rath + Quatro Braços, 20 fichas) ok; B (A + Alien X) ok; C (B + Chama/XLR8) congelou;
D (A + Chama/XLR8, sem Alien X) congelou. A única coisa em C/D que ultrapassa A em dados é a ficha de velocidade
do XLR8 (`ficha_rapida`), que leva o psp.ddf a 21 fichas de 1684 bytes (original: 18; com Rath e Quatro Braços:
20). Hipótese: o jogo reserva espaço para 20 fichas e a 21ª sobrescreve memória vizinha. `cd_novos.py` agora NÃO
acrescenta a ficha (opção `--com-ficha` religa; não usar). XLR8 volta à velocidade do Macaco-Aranha.
**V10** = (Mod) PT-BR -> `cd_quatro --slots` -> `cd_semgigante` -> `cd_novos` -> `cd_camera 9.5`. Sem Alien X (pedido do
usuário; está inocente). Mantém tradução e golpes do Gigante no Ben (o mod antigo também está inocente).
Se V10 ainda congelar: o resto de novos (código das páginas, `g_ht`/`g_xl`, diretório da ISO).

**Escada B (A + Alien X): NÃO congelou** (usuário, depois de testar de fato). Pedido do usuário: deixar o Alien X
desativado por enquanto. Como A e B são normais e C (B + Chama/XLR8) congelou, a suspeita passa ao
Chama/XLR8 (ficha no `psp.ddf`, código das páginas, `g_ht`/`g_xl`). `Escada D` = A + `cd_novos.py`, sem Alien X
(sem `fmv/alienx.pmf`, sem o código dele). Se D congelar: dividir (`--sem-ficha`, sem páginas, sem pacotes).
Para a versão final sem Alien X: partir de S2 -> `cd_quatro --slots` -> `cd_semgigante` -> `cd_novos` (+ câmera,
tradução, se for o caso).

**CORREÇÃO (usuário): a B nunca foi testada; só A (ok) e C (congelou).** C = A + Alien X + Chama/XLR8, então o
culpado é o Alien X ou o Chama/XLR8. `Escada B` (A + Alien X) refeita para decidir: congelou -> Alien X;
não congelou -> Chama/XLR8 (ou a interação). A linha abaixo sobre B estava errada:
**Escada B (A + Alien X): NÃO congela** (usuário). Alien X exonerado. `Escada C` = B + `cd_novos.py` (Chama,
XLR8, ficha de velocidade no `psp.ddf`, páginas) SEM a câmera afastada nem a tradução; B apagada. Se C congelar:
separar a ficha (`VELOCIDADE`/`virar_com_ficha`/`ficha_rapida` em `cd_novos.py`), o código das páginas e os
pacotes `g_ht`/`g_xl`. Se não: câmera (`cd_camera.py`) e depois a tradução (`psp_us.txt`).

**V9** (falta testar) = V8 + `python cd_semultimates.py original.iso V8.iso V9.iso`: `g_ubc/uec/uhm/usf/usm.psp`
voltam aos da original. No `g_uhm` o mod acrescentou 372 trilhas e 8 animações (empurrar caixa, beirada) e
alterou 35 das 36 animações originais; na cena de Roma do print (evento do Humungossauro Supremo, variáveis
do mod todas nulas) é o único pedaço do mod antigo em uso. As funções do jogo que o mod substitui em
`globals.ds` (10) são inofensivas para inimigos. Custo: Ultimates sem animação de empurrar/beirada.

**V8 testada: NÃO resolveu** (inimigos seguem deslizando na pose de corrida). `a_plyr`, `atk_bn.ddf` e
`g_wayb` do mod antigo estão exonerados como causa única. Restam: `g_ubc/uec/uhm/usf/usm.psp` (testar com
`Teste U - so pacotes das Ultimates.iso`, original + só esses 5), `globals.ds` (`Teste S`) e a tradução.

**V8** (resultado acima) = V7 + `python cd_semplyr.py original.iso V7.iso V8.iso`: os 9 `a_plyr.psp`, `atk_bn.ddf`
e `g_wayb.psp` voltam a ser os da original, e o script deixa de registrar os 3 especiais do Gigante
no Ben (`ben_elbow_smash`, `ben_fistpummel`, `ben_flying_heel`) e de mostrar os golpes dele na roda (segurar
R). Aposta, não provada: `a_plyr.psp` é o único arquivo alterado comum a todos os cenários de
congelamento (XLR8, Quatro Braços e Ultimate do evento). Se V8 ainda congelar: usar os `Teste P`/`Teste S`
abaixo e depois suspeitar de `g_u*.psp`.

**Congelamento de inimigos: o usuário confirmou que a ISO original NÃO congela** (ponto de Roma, Ultimate
do Humungossauro). Diferença do mod antigo para a original (`Ben 10 - ... (USA).iso`, md5 por arquivo):
só 18 arquivos: 9 `a_plyr.psp` (178176 -> 215040), `g_ubc/uec/uhm/usf/usm.psp` (maiores), `g_wayb.psp`,
`atk_bn.ddf`, `globals.ds`, `psp_us.txt` (tradução). Bisseção em andamento com ISOs feitas a partir da
original: `Teste P - so pacotes do mod.iso` (os 16 pacotes + atk_bn.ddf, script original) e
`Teste S - so script do mod.iso` (só `globals.ds` do mod antigo). Próximo: separar a_plyr de g_u*.

**Congelamento de inimigos, hipótese da câmera: REFUTADA** (o usuário testou a V7 com câmera 6,25 e congelou igual; a ISO de teste foi apagada): `V7 camera normal.iso` = V7 com a câmera em
6,25 (`cd_camera.py iso 6.25`). Se não congelar nela e congelar na V7 (9,5), a IA só atualiza perto do
jogador e a câmera afastada mostra inimigos "dormindo"; aí a saída é uma câmera intermediária.
Não achei no jogo nenhum parâmetro de distância de ativação da IA para mexer.

**V7** = V6 + recomposição da roda: se aparecer alien repetido (visto na V6: Tartagira duas vezes, com o
Big Chill e o Tartagira do padrão misturados a slots do usuário), o próximo Ben + R + SELECT
recompõe com a roda padrão [Big Chill, Tartagira, Fogo Fátuo, Macaco-Aranha] em vez de guardar/devolver
a roda corrompida (também no retorno da página 2). Causa de a guarda falhar: não achada (hipóteses:
`PAGINA[k]` nulo na volta, ou roda salva com a página 2 aberta). Gerar: `cd_novos.py` na
`Alien X V8 teste`, depois `cd_semgigante.py`. Atenção: o disco enche; apague ISOs intermediárias.

**V6** (substituída pela V7; falta testar; `python cd_semgigante.py V5.iso V6.iso`): tira o Gigante (Tartagira + SELECT) e,
junto, os atalhos antigos do Rath e do Quatro Braços (alien + R + SELECT), porque eles rodam na
máquina da sessão do Gigante (`F_GIG_ENTRAR`/`F_GIG_CARREGAR`), que deixa `luis_ativa`,
`luis_pendente` e `luis_gigante` ligadas o tempo todo em que o Rath/Quatro Braços está em campo.
Era exatamente o estado visto no save state de Roma (Quatro Braços, `PAGINA2` desligada). Rath e
Quatro Braços ficam só na página 2 (Ben + R + SELECT). Suspeita principal do congelamento, não
confirmada no jogo. Ainda sobra: roda do Ben com golpes do Gigante (segurar R).

**V5** (substituída pela V6): causa do congelamento de inimigos NÃO provada. Investigação no save state de
Roma (`ULUS10542_1.00_4.ppst`): os heaps de arquivos e de blocos têm espaço de sobra (fragmentação
descartada; "Volatile File Heap" em 0x08566000, "core1 Heap" em 0x08d29c00). As variáveis do mod
`luis_ativa`/`luis_pendente`/`luis_gigante` estavam ligadas com o Quatro Braços em campo, e
`PAGINA2` desligada: estado incoerente, sem explicação. Endurecimento da V5: (1) a página 2 não
abre, nem a antiga de `cd_slots`, com Ultimate do mod ativa ou Gigante; (2) com a página 2 aberta,
SELECT como Chama/XLR8 só volta ao Ben (antes entrava na Ultimate do Fogo Fátuo/Macaco-Aranha com
os corpos trocados). Variáveis do jogo no save state: entradas da tabela global = [hash, ponteiro
para objeto]; objeto = [tipo (0 nil, 1 bool, 2 número float, 4 tabela), valor].

**V1 não funcionou** (o Ben não se transformava): as formas novas 20 e 21 copiadas em `gformdata`
não bastam no jogo, e o simulador não pega isso. **V2** não cria formas: na página 2 usa os ids do
Fogo Fátuo e do Macaco-Aranha e troca o `characterfile` (`g_ht`/`g_xl`) embrulhando `0xAAC6A726`.
O texto abaixo descreve a V1.

### V1 (abandonada)

`python cd_novos.py chama.ppst xlr8.ppst jogo_com_slots.iso saida.iso`. Formas 20 (Chama, base
Fogo Fátuo) e 21 (XLR8, base Macaco-Aranha; braços baixados 35°), pacotes `g_ht.psp`/`g_xl.psp` com
o mesmo hash de malha do base (não podem estar na roda junto com ele; a página 2 só tem os novos).
Página 2: Quatro Braços, Rath, Chama, XLR8. `testes/novos.py` confere no simulador. Não conferido:
animações no XLR8 (Macaco-Aranha tem quatro braços), ícones (são os do base), save na página 2.

## Para estudar

12. **`archetyp.at`** (246 KB): provavelmente as definições de inimigos e objetos (paredes, alavancas).
13. **`gtex_s.psp`:** texturas globais, provavelmente o HUD e os ícones.
14. **Rath (experimental)**: `python cd_rath.py xbox.iso psp_ptbr_com_gigante.iso teste.iso`
    cria uma cópia com `global/g_ra.psp` e acrescenta funções a `gld_psp.ds` e `globals.ds`.
    Requer a edição PT-BR com o Gigante e o atalho R + SELECT do Ben. A forma 18 usa o
    `character_rath` e os 29 registros de `atk_ra.ddf` da própria ISO de PSP. A malha,
    os pesos, a textura principal, o esqueleto e as animações vêm do Xbox 360. Efeitos
    e banco sonoro provisórios do Humungossauro. Sem ícone novo no seletor.
    `python testes/rath.py teste.iso` verifica o atalho do Rath e o do Gigante no simulador.
    Crash corrigido (Bad Execution Address ao transformar): o efeito `0x2bbbc7af` só existe no
    `xbx.ddf`; agora usa o do Humungossauro (`0x010f22c4`, do `psp.ddf`). Todo efeito trazido do
    Xbox precisa existir no `psp.ddf`. Segundo crash corrigido (Invalid Memory Access): o
    conversor invertia os bytes dos pontos de encaixe do esqueleto (V5). Terceiro (o Rath travava
    ao levar golpe): o `psp.ddf` diz quais animações de reação cada corpo toca; o Rath usava o
    registro do Humungossauro. Agora o registro dele (`0x2bbbc7af`) é convertido do `xbx.ddf` e
    acrescentado ao `psp.ddf` (V7, testada: funciona). V8: malha reduzida para 1.700 triângulos
    (`cd_reduzir.py`), voz do próprio Rath (falante `0x378f70d1`) e banco de sons dele
    convertido de XMA para VAG (`cd_som.py`; precisa do `ffmpeg`, único programa de fora do
    projeto — sem ele ficam os sons do Humungossauro). Falta testar no PPSSPP: carregar um save do jogo, virar Tartagira, segurar R por
    um instante e apertar SELECT. Conferir modelo, textura, movimento, golpes e saída
    com SELECT. Verificar também Tartagira + SELECT sem R (Gigante).
15. **Eco Eco para o Ben:** os clones são criados por `spawn_echo_clone` pedindo a um objeto da fase
    (`world:obj(0x0F485776)`); seriam clones do Eco Eco, não do Ben. Conferir antes se o objeto existe.
16. **Vídeos** (25 PMF) e **músicas** (26 AT3).

## Vilgax Attacks (ULUS-10488)

16. **Mesmo motor do Cosmic.** Pacote ARCV decifrado (`cd_arcv.py`), scripts no mesmo formato, CARC entendido
    (pedaços LZSS que sobrescrevem partes de outros arquivos). Detalhes em `docs/formatos.md`.
17. **Alien X:** não existe jogável no jogo (só nas legendas da cena final, que é vídeo). Caminho possível:
    montar um a partir de outro alien (falta trocar textura nos `.psp`).
18. **Tradução do Vilgax (feita e testada no jogo em 24/11/2026).** `cd_arcv.py --colocar` grava arquivos numa
    cópia da ISO, no espaço que cada um já ocupa no pacote. As 599 frases foram traduzidas
    (`traducao_vilgax_pt.txt`, fica só com o Luis) e vão no arquivo do espanhol (`_sem_nome/7ceedc78.bin`).
    O jogo escolhe o idioma pelo sistema: no PPSSPP, Configurações > Sistema > Idioma do jogo = Español.
    Falta: conferir acentos (ã õ ç â ê ô) e textos cortados; opção de tradução num kit do Vilgax; talvez
    colocar também no lugar do inglês (cuidado com a cópia comprimida do inglês no CARC 66a3111e).
19. Notas antigas sobre o reempacotador: reempacotador do ARCV + teste simples (trocar uma legenda). As legendas são 4 arquivos sem
    nome, um por idioma (inglês `817ba211`, francês `d89cdc3b`, italiano `c14a1a6d`, espanhol `7ceedc78`), e há uma
    cópia comprimida do inglês dentro de um CARC (`66a3111e`) que pode sobrepor a tradução.



## Tela de escolha dos aliens da roda (24/12, protótipo `cd_tela_aliens.py`)

`formassignmentselectionscreen_enter` (circdisp.ds) troca UM slot: lista `0x4C9C726B` = formas 1..10 fora dos outros
slots (`0x2828F242`), menu circular com (10 - 3) opções; o 10 é o campo `0x39A39C8C` da tabela de aliens (o mesmo que
separa as Ultimates 11..17), então não se mexe nele. O protótipo acrescenta formas já cadastradas (18 Rath, 19 Quatro
Braços) e conta as opções pelo tamanho da lista. A testar: se a tela comporta mais opções, se o jogo aceita a escolha e
se o save guarda formas acima de 10. Se der certo: aliens do Omniverse como formas 20+ com cadastro próprio e os 10
originais de volta. Histórico: `cd_novos.py` (troca por página própria no meio da fase) congelava inimigos.
**Resultado (usuário, 24/12): deu certo** — a tela mostra 9 opções, o Rath/Quatro Braços entram na roda, a fase segue
normal e o save guarda a escolha. Ícones e holograma da tela são figuras prontas (mostram os aliens originais).

**Formas novas (`cd_formas_novas.py`, em teste):** cadastro de um alien = bloco em `gformdata[forma]` (no `globals.ds`,
função `0xBA0E7CA4`, um bloco por alien): `0x937AB034` = definição de personagem, `characterfile` = pacote, golpes
(`atk_xx.ddf`), `0x89D9800B` = função de transformação, `0x1F380178` = nome (texto), ícone, melhorias, 4 especiais.
`char.ddf` usa o formato de registros do `psp.ddf`: 73 definições de personagem de 460 bytes, nome no início e
código da malha no byte 36. A transformação grava `gcurrentcharacter = tabela.<campo>` e passa o campo a uma função
nativa: é clonada com o campo e o personagem novos. Pacote novo = pacote do alien-base com a malha do Omniverse e
**código de malha próprio** (`cd_chama.montar(raiz_nova=...)`; o código aparece só nas chaves dos blocos 3, 4 e 22 e
nos dados do bloco 3), para o alien-base e o novo poderem estar na roda juntos. Formas 20-25 = Fera, Feedback,
Diamante, Gravattack, Arctiguana, Bloxx. A regra "18/19 = alien comum" do cd_slots foi ampliada por igualdades
(não por "maior que", que falharia com nil). Habilidades de exploração do alien-base não passam para o clone.
**Travamento ao abrir a lista (1º protótipo):** o `psp_us.txt` está ordenado por (código % 400) — 400 "baldes";
textos novos acrescentados no fim quebram o índice e a tela travava ao buscar o nome dos aliens novos (as opções
depois da 8ª mostram o nome). Agora os textos novos entram no balde certo (`cd_formas_novas.textos`).
**Mais testes (usuário, 24/12):** A (Fera forma 20 na lista) trava; B (novos só cadastrados) abre; C (Fera forma 16)
trava; D (sem personagem e sem texto novos) abre, e os dois "Terraspin" viram Fera (mesma malha); E (só texto novo)
trava; F (só personagem novo) abre; G/H/I (nomes em textos reaproveitados) travam. **Causa real:** o campo
`0x1F380178` não é nome: a tela (`0xa95e2870`) usa o código como **textura** (a figura do alien) e a carrega sob
demanda; um código que não é de textura existente trava a tela esperando a imagem (o B abriu com 1283 textos, então
o número de textos não importa). A v4 (figura do alien-base) funcionou: 15 opções na lista (usuário, 24/12).
**Figuras próprias (v5, não testada):** figura 64x64 (`0x1F380178`) e holograma 128x128 (`0xBDAA86C4`) ficam no
`gtex_s.psp` (global + 8 cópias l_*, todas iguais): spav com tabela de 168 baldes (`código % 168`, início de cada
balde em 0x40), entradas de 12 B a partir de 0x2E0, dados alinhados em 128 a partir de `w[7]`; textura de 8 bits com
paleta e cabeçalho de 128 B (código em +44). O holograma vem de `0xB09930D3(índice)` no cadastro (chamada `op 0x20`,
destino no imediato); no clone a chamada vira uma constante. `cd_figuras.py` desenha as duas do modelo do Omniverse
e as acrescenta (remontar sem novas reproduz o arquivo byte a byte). `--sem-figuras` regera a v4.
v5 testada (usuário): figuras certas na tela de escolha, mas a **roda dentro da fase** usa outro campo, o ícone
32x32 `0x51495193`, que fica no `global/global.psp` (contêiner spav com 5 pacotes; as texturas estão no pacote de
código 0, 208 baldes). v6: ícone próprio (`cd_figuras.icone`, `acrescentar_no_conteiner`). Testada: ok.
**Crash ao carregar a fase com Fera+Feedback+Diamante+Gravattack** (PPSSPP: Invalid Memory Access em 0x0000000c).
Não é memória (a combinação original mais pesada, ts+bc+sm+wh, tem 2,33 MB; esta tem 2,18 MB). O Feedback e o
Diamante herdavam o Ultimate do Gelo/Humungossauro (`0x461241eb` = TABELA().`0xbce02525` = 15/12). v7: o clone
fica sem Ultimate (a leitura vira `nil`). Atenção: em `op 0x17` ("rB = rA.campo") o destino é B.
**v7 travou igual** (mesmo PC 08940a4c): o Ultimate não era a causa. Análise do executável descriptografado
(PPSSPP `memstick/PSP/SYSTEM/DUMP/ULUS10542_EBOOT.BIN`, PRX carregado em 0x08804000; capstone):
`0x08927a90` percorre 5 códigos do registro do personagem (+0x48), acha o esqueleto (recurso tipo 12) com
`0x088acf60`, e o copia com `0x0893c1d4` -> `0x0893c170` -> reserva `0x089449fc` (área de memória atual; devolve 0
se não cabe). O resultado vai para +0x340 sem conferência, e `0x089409bc` (matrizes dos ossos: ossos de 44 B a
partir de +0xc, pai em +0x28) lê o nulo. **É falta de memória.** As malhas do Omniverse (~62 KB, 2000 triângulos)
eram maiores que as dos aliens-base (25-51 KB). v8: nível de detalhe 2 do Omniverse e limite de triângulos até a
malha e o pacote ficarem <= os do alien-base (`cd_chama.montar(max_triangulos=)`). O `gtex_s.psp` é lido sob
demanda (`global/gtex_s` no executável), então as figuras quase não pesam.
**v8 travou no carregamento do Coliseu; v9 (= v8 com tutorial intacto) carregou:** a 1ª retirada do tutorial chamava
o callback na hora, durante o carregamento. Agora (`cd_sem_tutorial`) a fala vira `createtimer(callback, 1, 1)`.
**v10 quebrou na 1ª transformação** (0x08928d84, acesso a 0xffffffff): passei o nome do alien-base a
`person.0xb91d451b`; o executável (0x08823f78 -> 0x08837794 -> cache de 8 personagens 0x08837fa0) acha o personagem
e o pacote por esse nome. O alien novo tem de passar o próprio campo (no Eco Eco o nome é outro, 0x8ef2a54b).
**Estado salvo da v11 (23/12, Coliseu, antes de transformar, roda Fera/Bloxx/Gravattack/Feedback):** 820 KB livres;
g_fe, g_bx e g_gv na memória e **nenhum sinal do g_fb** (nem na tabela de arquivos). A roda é carregada por
`0xc61ae271` (descarrega tudo e carrega até 4; chamada por misscr premission, circdisp, Ultimate e pelo mod). O
Feedback (base Gelo, 633 KB, o maior) era o último e não entrava; o jogo o carregava na transformação e a memória
acabava na troca seguinte. v12: Feedback sobre o Eco Eco (476 KB). Os 6 novos agora têm 446-504 KB.
**XLR8 com os golpes do PoE (pedido 23/12):** g_sm tem 53 animações num esqueleto de 61 ossos; o XLR8 do PoE tem 57
num de 35 (combos l/h, pulo, especiais S/SS, defesa, reações). Sem equivalente no PoE: teia/agarrar, beiradas,
interagir, troca para Ultimate. O modelo do XLR8 veio da RAM de um estado do PoE com pesos nativos (até 8 por vértice).
**Formato do esqueleto do Cosmic (recurso 12, ex. g_sm 2920 B):** u16 capacidade, u16 nº de ossos, u8 7, u8 nº de
encaixes (7), u32 código do esqueleto (0x69e2a214 = o +0x54 dos cabeçalhos de animação); ossos de 44 B a partir de
+0xc: quatérnio (x,y,z,w), posição (3f), escala (3f), u8 pai (0xff = raiz), u8 ?, **u16 número do osso**; depois
nº de encaixes × 32 B. **Animação:** código = crc32(nome nativo + "_" + nome), ex. "spidermonkey_idle_01"; a lista de
64 u16 em +0x58 são NÚMEROS DE OSSO (não posições); +0xd8 = por canal (translação, rotação, escala) = índice na
lista do bloco 9 (-1 = sem trilha). Trilha de rotação: u16 0x0210, u16 0x0210, u16 n, u16 n, n × 8 B (a decifrar).
**v12, Bloxx -> Fera:** quebrou em 0x08928d84 (esqueleto d8a466cb do Fera não achado na tabela global 0x088acf60).
Suspeita: os aliens novos usam os MESMOS códigos de recurso do alien-base (esqueleto, animações, materiais); se o
pacote do alien-base entra e sai da memória, os códigos somem da tabela. Falta um estado salvo depois do Bloxx.
**Teste ao vivo no PPSSPP (depurador remoto, 23/12; desfeito a pedido do usuário):** os aliens da roda ficam na
"Volatile File Heap" (0x08566000, 0x29a000 = 2,7 MB, na memória extra de 4 MB) quando a fase começa pelo START da
pré-missão: os 4 couberam. Trocando a roda pela bolinha e entrando direto, a Volatile ficou VAZIA e os pacotes foram
para a memória principal: g_fe, g_ag e g_bx couberam, o g_fb não, e transformar nele quebrou na hora (0x08940a4c).
O START liga `0x122e3b4c` (misscr 9542c42d) e o `premission_exit` -> `d842f5e1` recarrega a lista `0xd02e0098`; a
tela da roda (circdisp c2be66ae) só copia a escolha para essa lista. v13: `characterpresetscreen_exit` liga a marca
(`cd_formas_novas.recarregar_na_pre_missao`). O `gtex_s.psp` fica inteiro na memória principal (0x08fefe80): os
hologramas novos (105 KB) saíram (opção `--hologramas`); figuras e ícones próprios ficam.
**`cd_anim_cosmic.py`:** lê e grava trilhas, cabeçalhos e esqueletos; refaz byte a byte 44.686 trilhas de 15
pacotes, 487 cabeçalhos e 10 esqueletos. **PoE XLR8 ("M_mask", 25 malhas):** o registro da malha tem em +0x2C o
ÍNDICE da paleta (não ponteiro); paletas no objeto `0x623a54` logo antes do modelo (7 listas de índices de osso do
esqueleto 0x1d0010); malhas rígidas: osso em `(w2 >> 16) & 0xff`. As matrizes depois dos ossos são a INVERSA da pose
de ligação (posições locais conferem com erro 0); pose de ligação com Y para cima, XLR8 olhando para -z.
**XLR8 com o esqueleto e as animações do PoE (`cd_xlr8_poe.py`, teste 1 gerado em 23/12, falta testar):**
- Convenções conferidas: Cosmic guarda o CONJUGADO do quatérnio, mundo = pai x local (malha de 4 aliens; pés no
  chão no idle); cabeçalho de animação = 0xd8 + 12 x canais, cada canal 3 x i32 (posição, rotação, escala).
- A matriz da raiz do PoE é um ESPELHO (troca Y e Z): os ossos/animações vivem no espaço do esqueleto (Z para
  cima, olhando para -Y); para o Cosmic, -90 graus em X. A raiz do Cosmic fica sem rotação (w de 8 bits +
  deslocamento de 120 do D_ROOT na supervelocidade davam erro de 0,34) e o giro vai para os filhos dela.
- `+0x38` da animação do PoE é a VELOCIDADE (duração = 1/valor). Pesos do vértice `0x1C5A2` = 8 x u16.
- Paletas de ossos ficam DEPOIS do modelo (0x2992e0). 3 texturas (64x64, 32x64, 32x32) num atlas 64x128.
- Conferido: pose de ligação erro 1e-6; animações lidas do pacote final x PoE: erro máximo ~0,018 (altura 1,27);
  encaixes 134, 66, 65, 97, 98, 39, 40 mantidos; pacote 527 KB (antes 653 KB); desenho das poses coerente.
- Teste 1 (usuário): afundado ~0,9 no chão. A posição animada do PoE é DESLOCAMENTO sobre a de repouso
  (corrigido também em `cd_poe.mundo`). Teste 2: de pé, mas o rosto sumia de frente e aparecia de costas: desfazer
  o espelho da raiz inverte o sentido dos triângulos; com (0,2,1) só 0,2% concordavam com as normais, com (0,1,2)
  99,8%. Teste 3 gerado com as duas correções.
- Teste 3 (usuário): modelo certo; "dá um ataque e ele dá outro em seguida" (as voltas `_out` estavam com
  OUTROS ataques do PoE) e "às vezes não pega" (eventos só escalados pela duração: o impacto do PoE ficava
  longe do acerto). Teste 4: o PoE guarda eventos na animação (+0x4c quantidade, +0x74 lista de 12 bytes:
  nome, f32 tempo normalizado; `Impact_L`, `Impact_R_Foot`, `Impact_Tail`, `Combo_On/Off`...). O movimento do
  PoE é reamostrado no comprimento do Macaco-Aranha com o impacto no quadro do acerto (`TEMPOS`), a volta é o
  resto do mesmo movimento (`VOLTAS`, emenda com diferença 0) e os eventos do Macaco-Aranha ficam intactos.
  Conferido no pacote: membro mais esticado no quadro do acerto (±1-2) em todos os 12 golpes; 487 KB.
- Supervelocidade (pedido do usuário para os puzzles do Eco Eco): `cd_xlr8_turbo.py`, R + bolinha liga e
  desliga `person:setspeedfactor(2.0)` e `setanimationspeed(1.4)` (as fases usam o setspeedfactor no flash
  da granada). Conferido no simulador (testes/simulador.py) pelo caminho real switch_form_update ->
  luis_f_roda -> luis_f_turbo.
- Teste 4 (usuário): liga/desliga ok, mas o chute do macaco tocava junto; cabeçadas não acertavam; XLR8 lento
  nos dois modos; corrida da supervelocidade pouco natural; pediu as vozes do XLR8. Teste 5:
  - Botões dos especiais: psp.ddf 0x45bb6cdb = (botão, precisa de R, máscara): attack 0x200000, special1
    0x200000, special2 0x100000, special3 0x40000, special4 0x80000; máscara = botão do PSP << 6, ou seja
    quadrado (socos rápidos), X (fúria), triângulo (teia), BOLINHA (chute). O 0x8a6bfd0f (golpes do Macaco-Aranha,
    chamado pela transformação 0x91b89ffb) ganha uma cópia no fim sem o especial 4.
  - Tabela de animações (player.ddf 0x0c53101c, passada pela transformação a person:changeanimtable): entradas
    (estado, animação, 0, 0, referência, mistura, 0); a animação toca em velocidade/referência (conferido pelo pé
    apoiado do Macaco-Aranha). XLR8: corrida 6,5, andar x1,45; tabela nova luis_xlr8_turbo_anims com a corrida da
    supervelocidade do PoE (Atk_S_Idle -> spidermonkey_turbo_run_01, referência 30) trocada no R + bolinha.
  - Velocidade 13 (era 10), supervelocidade x2,5. Alcance (campo 17 do atk_sm.ddf): cabeçada 0 -> 1,0 etc.
- Vozes do XLR8 no PoE: só gemidos e efeitos no bloco dos heróis (99_95.r4s, cabeçalhos RIFF de 108 bytes com
  formato 0x0600 = VAG ADPCM, o mesmo codec dos bancos FSB4 do PSP; atk1-6, jumpxrt1-5, hitreact1-5, falls,
  speed1-4, whoosh_run, headbutt, spin). Falas ("XLR8!") não estão nos .r4s/.r4m; talvez só nos vídeos .pmf.
  Falta: achar onde ficam os dados das amostras e qual grupo é do XLR8.
- Teste 5 (usuário): sons ainda do Macaco-Aranha; quer só golpes do XLR8; corrida da supervelocidade bugava
  (Atk_S_Idle, 4 quadros); quer que ele patine rápido. Teste 6 (sons: hoje `cd_sons_poe.py`):
  - Dados dos sons do PoE: trecho sem compressão do .r4s (3º bloco do cd_r4s.abrir), na posição do "strm" + 3
    (blocos VAG em 3 + 16k). Grupo do XLR8: bancos exert (atk1-6, hitreact1-4, jump1-4), Speedspin, run, jet,
    energyexplo, portal, pummel, headbutt, smallspin (entre rock_shower do Bala de Canhão e firesurf do Chama).
  - Banco do personagem = g_sm.psp bloco 24 (FEV + FSB4 VAG, 31 amostras; os eventos apontam pela posição):
    23 amostras trocadas pelos sons do XLR8 (VAG copiado sem recodificar); passos/pousos ficam.
  - Falas do Macaco-Aranha (vo_<fase>.ds 0x9d7f743d: name_callout e defeat) caladas (o PoE não tem falas do XLR8).
  - Golpes: R + X = tornado (Atk_SH_Start/Stop); R + triângulo = registros do tiro de teia com a cópia do chute
    (Atk_SS1/SS2); 7 variantes do atk_sm.ddf com animações novas (atk_llh, atk_lls, atk_hh, Atk_SS3, atk_hhh,
    atk_jump_s_hit, Atk_SL). Supervelocidade: tabela com a corrida normal (patinada) e referência 26.
  - A habilidade de teia (balançar/puxar) continua: as fases do Macaco-Aranha dependem dela.
- Teste 6 (usuário): R + X não fazia nada; o chute "de baixo para cima" não pegava; pediu as vozes do Quatro Braços
  e do Chama. Teste 7:
  - 0x8a6bfd0f só registra um especial se o nível da melhoria (upgrades.spidermonkey.0x4c6b3fe3[n]) for 0/1/2;
    sem a melhoria, nada. A cópia do mod registra o nível 1 dos especiais 1 a 3 nesse caso (conferido no
    simulador com -1, nil, 0/1 e 2: sem repetição e sem o chute do macaco).
  - atk_llh (variante do 2º golpe): no PoE o XLR8 sobe com o inimigo lançado (quadril até 4,9); quadril limitado.
  - `cd_sons_poe.py` (no lugar do cd_xlr8_sons.py): grupos do PoE Chama (firesurf..S) e Quatro Braços
    (4armsgrunt..rockbreak) nos bancos do g_sf.psp (Fogo Fátuo, 21 amostras) e g_fa.psp (10); falas do Fogo Fátuo
    (vo 0x2b2ac5c8) caladas; as do Quatro Braços (0x6b894905, "fourarms_name_callout_01") ficam. Sons acima de
    11025 Hz reamostrados (Chama: 8000) para nenhum pacote crescer.
- Teste 7 (usuário): só os pés do XLR8 não davam dano; quer o combo longo (atk_coop) no R + X. Teste 8:
  as "armas" dos golpes são pontos de encaixe (97/98 mãos, 65/66 pés; ver formatos.md) ligados por marcas dos
  eventos. Os chutes herdavam os eventos de golpes de mão do Macaco-Aranha e o 65 estava na cauda do XLR8: o 65
  foi para o pé esquerdo e cada golpe liga o membro das marcas Impact_* do PoE (`eventos_armas`).
- Teste 8 (usuário): "às vezes o golpe não atinge a área de acerto do inimigo"; quer o R + triângulo de volta como
  até o teste 5 (golpe de cabeça); quer o XLR8 "como original": golpes funcionando, nada do Macaco-Aranha,
  movimentos naturais. Teste 9:
  - R + triângulo: registros originais do tiro de teia com Atk_SL (TIRO_PARA_CHUTE vazio).
  - Zona de dano (0x40000..0x8000) acrescentada nos golpes corpo a corpo que não tinham (`com_zona`), do quadro
    em que a arma liga até o que desliga: os golpes com zona (cauda, cabeçada) sempre acertaram.
  - Alcance (campo 17) dos golpes normais = ponto mais à frente do XLR8 no quadro em que a arma liga (`alcances`),
    mínimo 0,8, só aumentando; os especiais ficam.
  - Exploração (beiradas, teia, interagir): animações do Macaco-Aranha redirecionadas para o esqueleto do XLR8
    (`redirecionar`: rotação no mundo relativa à pose de ligação, pelos números de osso iguais).
  - A teia continua: as dicas das fases pedem a teia do XLR8 (gancho, alavanca, andaime, corrimão).
  - Teste 9 (usuário): "acerta bem mais a área de acerto quando está mais rápido"; quer um golpe melhor no
    R + triângulo. Teste 10: nenhuma animação de golpe do Cosmic tem avanço na raiz (conferido no Macaco-Aranha,
    Humungossauro e Fogo Fátuo): o jogo aproxima o personagem pela velocidade dele. luis_f_turbo agora aplica
    setspeedfactor(2,5) enquanto person:isattacking() (e volta a 1 depois). R + triângulo = tornado do XLR8
    (Atk_SH_Start/Stop) em cópias dos registros da fúria (TIRO_PARA_TORNADO).
  - Teste 10 (usuário): chutes ainda sem dano na velocidade normal; R + X e R + triângulo "não modificados".
    Teste 11: as armas do REGISTRO (campos 26..33: mão E, mão D, pé E, pé D; cada uma = efeito liga/desliga)
    decidem o que acerta: os golpes normais do Macaco-Aranha deixam vazio (= mãos) e o único com pé, o chute do
    macaco, preenche o pé direito com (0x8d0fbaab, 0xfff06adf). Cada golpe do XLR8 recebe as armas dos membros das
    marcas Impact_* do PoE (`membros_das_animacoes`); especiais giratórios (tornado, combo longo): mãos e pés.
    Lembrete ao usuário: o atk_sm.ddf e os scripts são lidos ao ligar o jogo; um estado salvo (save state) de
    versão anterior traz os golpes antigos.
  - Teste 11 (usuário): "às vezes o golpe não pega; melhor uma hit box maior". Teste 12: tabela dos campos da ficha
    person achada no EBOOT (formatos.md); melee.targetradius (byte 728) do XLR8 = 2,0 (era 1,0 em todos).
  - Teste 12 (usuário): ainda acerta melhor na supervelocidade. Tabela dos campos de golpe achada no EBOOT
    (formatos.md): 13 attackdist, 17 attackRange, 20/21 travelAnimSpeed/travelSpeed, 26..35 só efeitos das armas,
    36/37 activatecollision/deactivatecollision. Teste 13 (o usuário escolheu 1 + 2 + 4): aproximação 2,5 em todos
    os golpes; attackdist dos golpes normais = distância medida no XLR8; sem o preenchimento das armas, attackRange
    original e sem o fator por person:isattacking. Ficam: raio de acerto 2,0, eventos por membro, zona de dano.
    Plano B: fator de velocidade sempre ligado com a velocidade-base dividida pelo mesmo fator.
  - Teste 13 (usuário): o mesmo problema. Teste 14 = plano B: ficha com velocidade 5,2 e luis_f_turbo aplicando
    setspeedfactor 2,5 a cada quadro no XLR8 (corrida continua a 13; supervelocidade 6,25 = 32,5); aproximação dos
    golpes de volta a 1,0. Se ainda não resolver, a diferença do modo rápido não é o fator: falta comparar a tabela
    de animações da supervelocidade (referência da corrida 26) e o que mais muda ao ligar.
  - Teste 15 (= teste 14 + pedido de Natal): gorro de Papai Noel (`gorro`, GORRO = True): faixa, cone caído para
    trás e pompom, 200 triângulos 100% no osso D_head, cores no bloco livre 32x32 do atlas. O corpo é reduzido a
    2000 triângulos ANTES de o gorro entrar (o redutor apagaria o pompom primeiro). Pacote 640 KB.
  - Teste 16 (Natal, pedido: sacola de presentes no XLR8, gorro mais ajustado, gorro em todos os aliens):
    `cd_gorro.py` acrescenta uma PARTE nova ao modelo de cada alien (parte = 36 bytes em 148: +6 1º vértice,
    +8 vértices, +16 lotes, +28 textura), com uma textura 16x16 própria (vermelho/branco/marrom) e os lotes do
    gorro presos 100% ao osso da cabeça (número 1) ou, sem ele, ao osso que mais move a parte mais alta do corpo.
    Faixa no corte da cabeça a 72% da altura dela (raios + 4%, mínimo 60% do maior, até 45% da altura do alien).
    XLR8: + sacola na mão esquerda (número 40), na direção do antebraço. 22 aliens; o Echo Echo ficou sem (malha
    com largura zero na leitura: formato diferente) e o Gigante não tem modelo nos pacotes globais.
  - Teste 16 (usuário): ao virar o XLR8 (e outros aliens) a cena sumia, só o HUD. A diferença para o teste 15
    (XLR8 com gorro funcionando) era a PARTE NOVA com textura própria. Teste 17: o gorro entra em lotes novos no
    fim da parte de maior textura (as partes seguintes têm o 1º vértice, +6, deslocado) e as cores vão na textura
    do próprio alien (entrada de paleta livre ou a menos usada + bloco 3x3 livre; sem bloco livre, a cor mais
    próxima existente). 17A: só no XLR8; 17B: em todos (para separar o problema se ele continuar).
  - Teste 17B (usuário): gostou. Teste 18: `EXTRAS` no cd_gorro.py: Quatro Braços com um presente (caixa com
    fitas cruzadas e laço) em cada mão (l/r hand 40/59 e l/r frontleg03 227/212, na direção do antebraço);
    Fera (Wildmutt, g_fe) com a sacola pendurada da boca (ponta da frente do focinho, osso 8; o esqueleto
    emprestado não tem osso de boca com vértices).
  - Teste 19 (pedido: gorro em todos os personagens e inimigos): `cd_gorro.saidas_fases` põe o gorro (mais leve,
    8 lados, +2,5 KB por modelo) nos 72 modelos das 10 pastas de fase (Ben, inimigos, chefes, civis, Gigante e
    Gigante do mal; pulados os 3 braços soltos do Cooper) e nos aliens/civis das cenas g_usndr/g_uterr/g_uzom.
    Modelos das fases: ver formatos.md §5 (pacotes das fases). Malhas que dividem uma textura usam o mesmo
    cantinho dela. Echo Echo resolvido: a matriz da malha dele é girada 90° (o Malha lia só a diagonal); o
    Ultimate Big Chill tem uma inclinação pequena na matriz que antes era ignorada (agora fica exata).
    Os pacotes _kv das fases crescem de 2,5 a 33 KB (l_pari): conferir se alguma fase deixa de carregar.
  - Teste 20 (pedido: legendas com uma história de Natal): `cd_textos_natal.py` aplica o
    `traducao_natal_pt.txt` (fica só com o Luis, como a tradução; `traducao_*.txt` está no .gitignore) sobre
    o psp_us.txt: 153 textos (todas as cenas, chefes, Vreedle, aliados, civis, descrição e "Salvando o
    Natal"). Potis Altiare -> Estrela do Natal (pedaços = pontas), tempestade -> nevasca cósmica, o Gigante
    do Mal quer acabar com o Natal. Confere que as marcas {n}/[n] e os símbolos de botão ficam iguais e na
    mesma ordem (senão a legenda sai fora de tempo). Menus, golpes e instruções das dicas não mudam.
    O `cd_xlr8_poe.gerar` aplica sozinho se o arquivo existir. Falta ver no jogo se alguma legenda longa
    passa do tempo da fala.
  - Teste 21 (pedidos: história claramente de Natal, escolhida "Papai Noel"; todos os gorros vermelho e
    branco; gorro nas cenas):
    - legendas (177): o Jimmy segue o trenó do Papai Noel no radar e uma nevasca cósmica o engole; o Gigante
      do Mal (nunca ganhou presente) prendeu o Papai Noel; a Estrela do Natal foi presente dos Antigos Galvan
      ao Papai Noel (faz o trenó entregar tudo numa noite); no epílogo o trenó volta ao radar e o vilão leva
      coice das renas. Legendas de lugar com "Véspera de Natal"; "A Batalha Final" -> "A Batalha pelo Natal".
    - cores: `cores_na_textura` agora procura, em etapas, 3x3 com margem (igual antes), 3x3/2x2 sem margem,
      2x2 de texels que só encostam num triângulo e 2x2 sem área de triângulo (16 amostras por texel, o de
      menos área em volta). Resultado: 207 cores, todas em bloco próprio (antes 9 aliens e 43 cores das fases
      ficavam com a cor mais próxima). Aumentar a textura foi testado e DESCARTADO: o u/v tem 128 passos e,
      com o dobro do tamanho, ~50% dos vértices (bordas das ilhas) pegariam o texel vizinho (diferença de cor
      de até 80/255).
    - cenas: são vídeos PMF pré-renderizados (fmv/*.pmf, H.264 480x272 + áudio ATRAC3plus); não há modelo
      para pôr gorro. Só daria para redesenhar o vídeo (ex.: neve/moldura por cima) e remontar o PMF.
  - Teste 22 (pedido: legendas maiores e mais nítidas): `cd_legendas.py`. A fonte é a global/ben10.ttf
    desenhada pela FreeType. psp.ddf registro 0xb9ff3cbe (tela; campos pela tabela do EBOOT em ~0x407464):
    subtitles y +28 (0,21), x +2c (0,245), width +30 (0,65), align +34, spacing +38 (0,04), scale +3c (1,0),
    fontsize +40 ("small"), moviefontsize +44 ("normal"); registro 0xba54d88d (font): bigsize +10 = 20,
    normalsize +14 = 16, smallsize +18 = 16, capslock +1c, widescreenincrease +20. As duas legendas agora
    usam "big" (20 px, 25% maior, nítida); scale (esticar) e os tamanhos dos menus não mudam. A cor do texto
    não tem campo. Se ainda ficar pequeno: subir bigsize (muda também os títulos dos menus) ou alargar a
    caixa (width/x, sem saber ainda se x é a borda ou o centro).
  - Teste 22 (usuário): as legendas ficaram em CAIXA ALTA. Teste 23: capslock do registro font (+0x1c) = 0
    (o "big" só aparece em 3 lugares dos scripts: globals.ds 2, menu.ds 1). Se continuar em caixa alta, a
    caixa alta é fixa para o "big" no código: aí o plano B é voltar ao "small" e subir o smallsize para 20
    (o small é usado por muitas telas: circdisp.ds, frontend.ds...).
  - Teste 24 (pedido: trocar a fonte por uma legível): `cd_fonte.py` monta, só com a biblioteca padrão, uma
    fonte TrueType nova no lugar da global/ben10.ttf ("Ellipsoideogram", 208 glifos, 1000 unidades/em):
    Roboto Condensed Bold (Apache 2.0, da pasta assets do PPSSPP; a tabela name com os direitos e a
    licença vai junto) com só os 213 códigos da original, sem hinting (glyf sem instruções, sem fpgm/prep/cvt)
    nem GDEF/GPOS/GSUB/STAT, loca longa, post 3.0. Códigos sem glifo na Roboto (0x19-0x1f, 0x7f, 0x201f,
    0x2219) levam o desenho da original escalado; 0x99 (o jogo usa como ™) leva o ™. Ascendente/descendente
    na proporção da original. 21.136 bytes (original 21.808). `amostra` desenha as duas fontes num PNG.
    Os ícones de botão NÃO estão na fonte (0x1c etc. vazios na original). Tamanho e caixa alta continuam
    os do teste 23 (legenda no "big", capslock 0).
  - Teste 25 (pedido: fonte nova principalmente nas cenas; tutoriais de Natal, Gwen falando e Kevin
    brincando): o jogo só tem UM arquivo de fonte (registro font do psp.ddf), então a fonte nova vale para
    tudo, cenas incluídas (as legendas das cenas usam o moviefontsize, já no "big"). Falantes pelo
    sounds.ddf (formatos.md §10): +110 textos (tutoriais/dicas da Gwen com clima de Natal e instruções e
    botões iguais, todas as falas do Kevin viram piadas de Natal, reações do Ben). Total 287.
  - Teste 25 (usuário): TRAVOU ao escolher o perfil ("Bad Execution Address", PC 0, RA 08964cf0). Única
    mudança desde o 24: o psp_us.txt cresceu de 90.099 (0x15ff3) para 92.015 bytes (0x1676f). LIMITE DO
    TEXTO: ~0x16000 = 90.112 bytes (o jogo guarda o arquivo num espaço fixo). Teste 26: `cd_textos_natal`
    enxuga os textos repetidos do menu de melhorias ("Já está no nível máximo" x48 -> "Nível máximo",
    "melhora ao máximo o dano e o alcance" -> "dano e alcance máximos"...), alguns enfeites mais longos
    foram encurtados, e ele recusa texto acima de LIMITE = 90.000. Resultado: 89.753 bytes.
  - CORREÇÃO (usuário): o teste 24 JÁ travava no mesmo ponto, então o tamanho do texto NÃO era a causa (o
    limite de 0x16000 fica como hipótese não confirmada; o LIMITE de 90.000 continua por segurança).
    Causa real, achada no EBOOT: a FreeType do jogo NÃO carrega glifos COMPOSTOS. RA 08964cf0 está em
    load_truetype_glyph (função em 0x08964990): depois de testar n_contours == -1, ela chama
    lw a1,524(s4) / jalr a1 = TT_Face->read_composite_glyph, que é ZERO nessa versão. A Ellipsoideogram não
    tem nenhum composto; na Roboto, 63 dos caracteres usados (todas as letras acentuadas) são compostos, então
    o jogo travava no primeiro acento (menu depois da tela de perfil).
    Teste 27 = 26 com a fonte refeita: compostos achatados em glifos simples (contornos copiados e
    deslocados), maxp recalculado (pontos 111, contornos 7, sem compostos), grade de 1000 unidades como a
    original (coordenadas em 1 byte), loca curta, nomes só os essenciais (a Roboto Condensed desta versão é
    SIL Open Font License 1.1, não Apache), pontos redundantes tirados, e os 62 códigos que nenhum texto usa
    (em nenhum idioma) apontam para o glifo 0. 17.520 bytes (original 21.808). Espaços de memória da fonte no
    EBOOT (0x088f0958): "Font Texture Heap" 0x9858, "Font Heap 2" 0x12c0 e mais 0x10000 antes de ler o .ttf.
  - Teste 27 (usuário): não trava mais; legenda das CENAS ainda pequena (a do jogo, boa). Causa: antes de cada
    cena os scripts das fases chamam a função 0xedeaaae0 do globals.ds = overlay(0xb9ff3cbe):
    setsubtitlepositioning(0.125, 0.15, 0.75, 0x66d24070) com 5 argumentos. A nativa (EBOOT 0x08902be8; tabela
    de registro em 0x08906eb8) só pega fontsize/moviefontsize como 6º/7º argumentos; sem eles usa "normal"
    (16 px) e ignora o psp.ddf; depois da cena, resetsubtitles volta ao psp.ddf. O tamanho é escolhido por
    0x088f0550 (só aceita small/normal/big; tamanhos nos bytes 1240/1239/1238 do gerenciador de fontes).
    Teste 28: `cd_legendas.novo_globals` acrescenta uma nova 0xedeaaae0 (a última vale) com
    (..., "big", "big"): legenda das cenas em 20 px, como a do jogo. Para as cenas ficarem MAIORES que a do
    jogo seria preciso subir o bigsize (muda também a do jogo e 3 títulos de menu).
  - Teste 28 (usuário): nada mudou. Os VÍDEOS (FMV) não passam por 0xedeaaae0 (essa é das cenas do motor):
    a fase chama 0x4b7e7ca5("fmv/l_pari/pari_b", código da legenda inteira) e overlay:playmovie (nativa
    0x0890222c -> 0x088fe868). A legenda é desenhada por 0x0890aa5c (registrada em 0x0890a62c): usa o
    tamanho guardado no objeto de tela (lw -26904 de 0x410000 relativo) em +336 se a marca de vídeo tocando
    (-20284 de 0x410000) estiver ligada, senão +332; espaçamento/escala lidos do psp.ddf (+0x38/+0x3c).
    +332/+336 são gravados só por 0x088ff198, chamada por: resetsubtitles (psp.ddf), setsubtitlepositioning
    (padrão "normal") e DUAS partes do próprio programa com "normal" fixo (0x0887459c e 0x088763f8;
    posição 0,2/0,2, largura 0,6; funções numa tabela em 0x3ca37c). O EBOOT.BIN da ISO é criptografado
    (~PSP); boot.bin é vazio. Teste 29: `cd_legendas.novo_eboot` troca o EBOOT.BIN pelo descriptografado do
    PPSSPP (mesmo tamanho) com 6 instruções mudadas (normal -> big nos 3 pontos). Primeira mudança no EBOOT
    do projeto: se o jogo não abrir, é isso. (Aplicado direto na ISO do teste 27 por falta de espaço.)
  - Teste 29 (usuário): FUNCIONOU, legendas dos vídeos maiores e o jogo abre normalmente com o EBOOT
    descriptografado e alterado.
  - Teste 30 (pedido: legenda dos vídeos "só um pouquinho maior", a do jogo igual): o jogo só tem 3 tamanhos,
    então os vídeos usam a ESCALA de um campo livre do registro da tela (psp.ddf +0xe8, no meio de zeros sem
    campo; 1,2) e o jogo a de sempre (+0x3c, 1,0). EBOOT: trecho 0x0890aad4..0x0890aaf0 da rotina de desenho
    reescrito (8 instruções; a fonte passa a vir sempre de +332, igual a +336, os dois "big"). Total de 14
    instruções mudadas no EBOOT (cd_legendas.TROCAS_EBOOT). cd_cenas.py usa a mesma escala nas prévias.
  - Teste 30 (usuário): tamanho das legendas aprovado.
  - Teste 31 (pedido: mais história de Natal, adaptada ao jogo): +190 textos pelo falante (sounds.ddf): todos
    os vilões (Vreedle querem a estrela para o presente da Mãe, Zombozo com circo de Natal, Nêmesis com inveja
    das cartinhas de fã, Enoch, Sunder, Vulkanus, Psyphon, Gigante "ninguém nunca me deu um presente"),
    Cooper, civis, cientista, Ben e mais dicas da Gwen; o computador da base militar passa a mirar o míssil
    no trenó do Papai Noel. Total 477 textos, psp_us.txt com 93.223 bytes: LIMITE subiu para 100.000 (o de
    0x16000 não se confirmou: no teste 25 o texto de 92.015 bytes carregou e apareceu). Se travar ao carregar
    textos, a causa é o tamanho: baixar LIMITE e encurtar.
  - Teste 31 (usuário): a legenda dos vídeos (escala 1,2) não se encaixava na tela. Causa no EBOOT: a medida
    da largura da linha para alinhar (0x088f2924) usa avanço x int(escala), e o desenho (0x088f2b18) usa
    int(avanço x escala); com escala quebrada, a centralização usa uma largura menor que a desenhada.
  - Teste 32: trecho 0x088f29dc..0x088f2a44 reescrito no mesmo espaço. Com vídeo tocando, a medida passa a usar
    int(avanço x escala), igual ao desenho. Sem vídeo, o cálculo é o original, para os menus não mudarem.
    EBOOT com 31 instruções trocadas.
  - Teste 32 (usuário): os textos dos MENUS foram para a direita. Causa: o EBOOT é um PRX RELOCÁVEL, e o
    carregador soma o endereço de carga às instruções da tabela de relocação (seção 0x700000a0, 132.276
    entradas). Troquei instruções em 3 posições relocadas: 0x088f29f0 (lui a0,0x4 virou um sltiu; o
    carregador mudou o 14 para 0x88e e quase toda letra passou a ser medida como ícone) e 0x0890aad8/dc
    (o par lui/lw da marca de vídeo, que também era corrompido e estragava a largura da legenda dos vídeos:
    é provavelmente o que fazia a legenda sair da tela nos testes 30/31).
  - Teste 33: os dois trechos foram refeitos com as instruções relocadas intactas. A instrução nova que lê a
    marca de vídeo usa o endereço já relocado (0x08c0f0c4 = 0x0040b0c4 + base 0x08804000). Agora
    cd_legendas.novo_eboot recusa qualquer troca em posição relocada (relocados()). EBOOT com 27 instruções
    trocadas.
  - Teste 33 (usuário): menus e legenda dos vídeos certos ("do jeito que eu queria").
  - Teste 34 (pedido: versão sem o limite de tamanho, com mais história): cd_textos_natal sem LIMITE e sem
    ENXUGAR (os textos do menu de melhorias voltam inteiros; o tamanho só é impresso). +169 falas: TODAS as
    que têm falante conhecido (sounds.ddf) agora são de Natal. As 145 dicas da Gwen são o texto ORIGINAL +
    um complemento no fim, antes da marca [n] (instruções, botões e marcas intactos por construção); gritos
    de vilões e reações do Ben são falas inteiras. 646 textos, psp_us.txt com 100.060 bytes (o maior já
    testado). Todos os 108 caracteres usados têm glifo na fonte. Atenção: aplicar o cd_textos_natal sobre
    uma ISO que já tinha o texto encurtado não desfaz o encurtamento; o teste 34 foi montado a partir do
    texto da v13 (o gerar completo já parte da v13). Ainda não jogado: se travar ao carregar os textos ou na
    tela de perfil, a causa é o tamanho.
  - Teste 35 (pedido: "nevando em momentos que combina"): cd_neve.py usa o sistema de chuva do jogo
    (formatos.md §11, "Chuva"). (1) Paris: o registro da chuva vira neve (flocos 0,07, caem a 2/s, 4 s de vida,
    deriva lateral, sem respingo: planeheight -100000), nos mesmos lugares em que chovia (o script da fase liga
    nas ruas do começo e desliga ao entrar nos prédios). (2) Luta final contra o Gigante: cópia da função do
    checkpoint 12 da l_tokd (0x92fd3efb; a fase recarrega para a luta) com rain:change/enable/turnon.
    Textura nova do floco (disco suave 16x8, crc "neve_floco") no g_pari.psp e no g_tokd.psp (spav do
    cd_anims, entrada acrescentada). EBOOT: limite de gotas 92 -> 200 (0x0884e220/30; +2 trocas, 29 no
    total). O gerenciador é destruído no fim de cada fase: a neve não vaza. Ainda não jogado.
    Outras fases ficaram de fora de propósito: a neve acompanha a câmera e não tem teste de teto, e as fases
    não têm as funções de "entrou/saiu de área coberta" que Paris tem (cair neve dentro de sala ficaria feio).
  - Pedido (25/12): R + X do XLR8 "não existe" (nada acontece, nem com inimigo perto, barra cheia); R + triângulo:
    "quero outro golpe" (escolhido: furacão de chutes); Quatro Braços mais perto do PS3 sem travar (escolhido:
    textura mais nítida).
  - R + X: registro (0x8a6bfd0f usa upgrades.spidermonkey.special[1..4] = quadrado, X, triângulo, bolinha; a
    reserva do cd_xlr8_turbo bate), animações e botões conferidos; nada do mod usa o X. Diferença achada: desde o
    teste 10 os registros do tiro eram CÓPIAS dos da fúria, inclusive o atributo exclusivo da fúria nível 1
    (campo 44/45 = attackattribute (0x305f6472, 2), que só ela tem no original; 46/47 = ("special", 1), 48/49 =
    ("unblockable", 1)). Causa provável, não provada: os dois especiais ficavam quase idênticos para o jogo.
  - Teste 36 (geração completa a partir da v13; diferente do 35 SÓ no g_fa.psp, nas 9 cópias do g_sm.psp e no
    atk_sm.ddf: a geração do zero reproduz tudo o que foi feito em etapas):
    - R + triângulo = FURACÃO DE CHUTES (atk_jump_s_land do PoE, 11 impactos com os pés): os registros do tiro de
      teia recebem os campos corpo a corpo do CHUTE DO MACACO do mesmo nível (especial 4, não registrado: sem
      conflito), mantendo id, endereço, colisões 36/37, botão e os ATRIBUTOS do próprio tiro (44..55); sem
      aproximação e sem volta. Animação nova xlr8_furacao no ritmo natural do PoE (1º impacto no quadro 10,
      último no 55, 64 quadros) com eventos próprios (cd_xlr8_poe.eventos_furacao): janela 0x100, zona de dano e
      os dois pés como armas de 10 a 55, fim (0x1000) no 64. O tornado saiu (TIRO_PARA_TORNADO vazio).
    - Quatro Braços (cd_quatro.melhorar/saidas_melhor, antes do gorro na geração; precisa do
      cd_trabalho/fa/g_fa.ps3): textura 128x256 (o nível 256x512 do PS3 decodificado inteiro e reduzido 2x2;
      antes 64x128) e animações enxugadas (chaves que a interpolação reproduz: <= 0,72 grau e 0,001 de
      posição, conferido trilha a trilha). Pacote 611 KB -> 512 KB, com o gorro.
    - Achado: o redutor de chaves antigo (cd_xlr8_poe._reduzir) só olha as vizinhas e acumula erro em
      movimentos curvos (88 graus nas trilhas do PS3 do Quatro Braços). O cd_quatro usa um redutor correto.
      No XLR8 (trilhas amostradas a 30 quadros/s) o erro medido é pequeno (até 2,8 graus); o redutor correto
      daria até menos chaves (5.726 contra 8.027 em 7 animações). Não trocado ainda.
    - Ainda não jogado.
  - Falta: nomes/descrições dos especiais nos menus (ainda "Chute de macaco", "bola de teia"...): ficam ligados a
    ícones comuns (0xd44b7a60...) e o texto vem por outro caminho.
- Falta: adaptar as animações de exploração do Macaco-Aranha (teia, beiradas, interagir; hoje usam a mais
  parecida do PoE) e conferir no jogo o mapa de golpes (`GOLPES`).
**Tutorial (v7, `cd_sem_tutorial.py`):** no PSP as caixas de botão (globals `0x48ca0034`) já vêm desligadas
(`se 0 == 1`); o tutorial são falas com legenda tocadas por `player.0xa461848c(player, busca, evento, callback, 0)`
seguidas do retrato `0x7a9b229f(#quem)`; o callback (`0xda9fd054`) tira o retrato, devolve o controle e roda a
continuação `0xea4e6c86`. As buscas ficam nos `vo_xxx.ds`; os nomes das falas, no `global/scripts/sounds.ddf`.
81 falas (Gwen 72, Kevin 5, cientista 4) com "tutorial"/"_hint": a fala vira nil e o retrato vira o callback.
Não há fase de tutorial separada: o treino fica dentro da 1ª fase (l_romd, Coliseu de dia).

## Omniverse 1 e 2 (Wii): compressão, malha e textura decifradas (23/12)

`.rvz` -> `DolphinTool extract -i jogo.rvz -o pasta -g`. Contêiner próprio (assinatura `2F A9 C0 56 CD 33 2E 57`, big
endian): tamanho, n blocos de até 32 KB, bit 31 = sem compressão; compressão **LZF** (`cd_omni.py`; 2384 arquivos dos
dois jogos conferidos). Por dentro: árvore de blocos `BB BB BB BB`, fim, tipo; dados **desalinhados em 1 byte**.
Wildmutt = **Fera** em PT-BR (não é o Lobisben, que não existe no Omniverse; Omniverse 1, `CHAR_Wildmutt`, modelo `c_wildmutt`); 15 aliens jogáveis com modelo próprio nos dois jogos.
**Malha (`cd_omni_alien.py`)**: UVs u16/4096 (um vetor por malha, depois 8 bytes); vértices de 16 bytes (posição s16/4096,
osso 1, osso 2, normal s8, 0, peso 1, peso 2, 0, 0; `FF FF FF FF` ou pesos 0 = um osso); cor RGB565 por vértice; listas
de desenho do Wii (`0x98|fmt` faixa, `0x90|fmt` triângulos, u16 n, por vértice u16 pos=nrm=cor e u16 uv). Cada malha tem
4 níveis de detalhe. Lobisben: 3 malhas (2356+177+152 vértices; 2692+208+178 triângulos). Eixos: Z para cima, +Y frente.
**Textura**: template `c_wildmutt_d` (+ `_equip_d` da coleira/Omnitrix), CMPR 256x256 com 6 níveis.
`cd_omni_alien.py fera|feedback|diamante`: Fera no lugar do Terraspin (`g_ts`), Feedback no do Gelo (`g_bc`), Diamante (textura teen) no do Humungossauro (`g_hm`), Gravattack no do NRG (`g_nr`), Arctiguana no do Anfíbio
(`g_af`), Bloxx no do Armadilo (`g_ad`); os níveis de detalhe de uma malha se agrupam pela faixa de índices (90% ou
até 8 a menos); partes = ossos do Omniverse (`cd_cipo.encaixe_por_partes`). Vértices podem ter **3 ossos** (bytes 6, 7 e 11; pesos nos bytes 12-14). O vetor de vértices começa logo depois de 8 bytes `00 00 00 00 00 00 XX XX`. Listas de desenho longe do modelo são outros objetos (efeitos). Centro pela mediana (caudas). **Ordem dos vértices (24/12):** o Omniverse usa a convenção oposta à do PoE
(medido pelas normais do arquivo: 99% contra 2% de concordância); o montador inverte os triângulos na convenção do
PoE, então o `cd_omni_alien` os inverte antes. Sem isso o modelo fica do avesso e parece andar de costas (visto no jogo).
**Direção (24/12):** todos os aliens do Cosmic olham para +z (peito/cabeça à frente), mas `cd_chama.frente()` dá -1 no
Gelo, no Humungossauro e no Eco Eco; o Omniverse girado já olha para +z e o Cipó do arquivo do PoE para -z. Agora:
Omniverse sem giro extra, Cipó com 180° fixo (`cd_cipo.alinhar_virado`). **Braços:** o Gelo (braços abaixados e asas
abertas) e o Anfíbio têm os braços para baixo na pose de base; os braços em T do Feedback ficam presos às asas do Gelo
(ossos 39/42) e não se mexem. Falta: baixar os braços do modelo novo até a pose do alien-base antes do encaixe.
**Animações: falta.** Ex.: `c_wildmutt_walk` ~2,3 KB: 60 quadros, 0x27 canais, dados de 8 bits em torno de 0x80
(diferenças), provavelmente com quadros-chave reduzidos. Esqueleto: nomes `bone_*` padronizados, matrizes em float.
