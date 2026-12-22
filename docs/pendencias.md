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

## Aliens do Protector of Earth (PSP): parado na descompressão

ISO `Ben 10 - Protector of Earth (USA).iso`. Recursos em `usrdir/*.r4s` (assinatura `BIGB`,
versão `0xA3`); `99_99.r4s` e `99_93.r4s` citam Heatblast, XLR8, Cannonbolt, Wildvine e Four Arms.
Os dados são comprimidos por método próprio: byte de controle `< 0x20` = `controle+1` literais;
`>= 0x20` = repetição (codificação ainda desconhecida; não é LZO, LZF/FastLZ puro nem deflate).
`sysdir/boot.bin` é um ELF sem cifra (o cabeçalho `BIGB` é conferido em `0x822AC`), mas a rotina de
descompressão ainda não foi achada. Depois dela ainda faltam os formatos de modelo, esqueleto,
animação e efeitos.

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


