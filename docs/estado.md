# Estado do mod: o que foi testado no jogo

Atualize esta tabela **só com o que o Luis testou no PPSSPP**. O que só passou no simulador
fica como 🧪.

Legenda: ✅ funciona no jogo · ⚠️ funciona com ressalva · ❌ não funcionou · 🧪 só testado no simulador

| Recurso | Opção | Estado | Última notícia |
|---|---|---|---|
| Ultimate a qualquer momento (SELECT) | padrão | ✅ | 18/11: "Deu super certo" |
| HUD com os golpes da Ultimate | padrão | ✅ | 18/11 |
| Direcional devolvido ao sair | padrão | ✅ | 18/11 |
| Habilidades do alien normal na Ultimate (caixa, teia, planar) | padrão | ✅ | 22/11: empurrar caixa ok |
| Animações de interação nas Ultimates | `cd_anims --pasta` | ✅ | 22/11: caixa ok |
| Humungossauro Supremo quebrar parede | — | ❓ | não testado; ver pendências |
| Humungossauro Supremo alavanca | — | ❌ | 22/11: não gira |
| Animação de transformação (1ª vez na fase) | padrão (`--sem-intro` tira) | ⚠️ | 22/11: aparece; pose estava lenta, trava encurtada para 1,5 s (🧪) |
| Gritos das Ultimates em todas as fases | `cd_vozes` + script | 🧪 | 22/11: não tocou; agora o mod manda tocar (🧪) |
| Gigante (Tartagira + SELECT) só na fase final | `--gigante` (antigo) | ⚠️ | 19/11: funcionava só em l_tokd |
| Gigante em qualquer fase | `cd_anims --gigante` + `--gigante` | 🧪 | pacote com esqueleto montado; não confirmado |
| Ben com os golpes do Gigante (combo) | `cd_anims --ben-gigante` | ✅ | 22/11: "funcionou boa parte"; ataques um pouco lentos → acelerados |
| Roda de especiais do Ben (segurar R) | `--ben-gigante` | ✅ | 22/11 |
| Especiais do Gigante no Ben (R + botão) | `--ben-gigante` | ✅ | 22/11: "tá ok" |
| Ben gigante (R + SELECT) | `--ben-gigante` | ❌→🧪 | 22/11: não funcionou; correção (tamanho reaplicado a cada quadro) |
| `cd_kit.py` com a ISO real | — | ✅ | 22/11: "Deu certo" |
| Instalador `instalar_mod.py` | — | 🧪 | testado com ISO falsa |
| Quatro Braços jogável (Humungossauro + R + SELECT), modelo do PS3 | `cd_quatro.py` | ✅ | 21/12 (PPSSPP): "Deu tudo certo" |
| Rath e Quatro Braços empurram caixas | `cd_quatro.py` | ✅ | V2 (PPSSPP): "a parte de mover caixas deu certo" |
| Rath e Quatro Braços quebram paredes (tipo de corpo do Humungossauro) | — | 🧪 | V5 quebrou; retirado porque leva à cena de Roma com outro alien, que trava |
| SELECT nos eventos de Ultimate das fases | `cd_eventos.py` | ❌ | V2: não funcionou no jogo. Pista: as fases chamam `setinputcb(1, nil)` e `switch_to_ultimate` direto |
| Slots novos: Ben + R + SELECT troca a roda para Quatro Braços e Rath | `cd_quatro.py --slots` | ✅ | 21/12 (PPSSPP): "Deu tudo certo" |
| **Kit: opções 8 (Rath e Quatro Braços) e 9 (câmera 9,5)** no `cd_kit.py`, a partir da ISO ORIGINAL do PSP + ISOs do Xbox 360 e do PS3 | `cd_kit.py` | ✅ (montagem) | 22/12: gerou, da ISO original, uma ISO igual à `Slots novos (camera afastada)` aprovada (só a tradução e uma função não usada no script diferem). Simulador ok. Ainda não jogada |
| **Kit: opção 10, Rath e Quatro Braços só depois dos cheats `primus` e `classic`** (`cd_quatro.py --slots --cheats`, `cd_cheats.py`) | `cd_kit.py` | 🧪 | 22/12: gerada do zero da ISO original; simulador ok (`testes/cheats.py`). Não jogada. Desconhecido: se o save guarda `unlocked[18]` e `[19]`, e como o menu CHEATS pede os códigos |
| Especial do Alien X (Ben + R + baixo): vídeo do Vilgax e elimina os capangas | `cd_alienx.py` | ✅ | 21/12 (V4, PPSSPP): vídeo e eliminação certos; V5 tira o vídeo de diagnóstico; V6 junta só os trechos sem vilões (101–106 e 113–116 s), "deu tudo certo". **Porém** com a eliminação a onda do Vulkanus não termina (V6 e V7). V8, sem eliminação (padrão do `cd_alienx.py`): "o jogo ficou certinho" |
| Câmera mais afastada (9,5 no lugar de 6,25) | `cd_camera.py` | ✅ | 21/12 (PPSSPP): "Agora deu tudo certo" |
| Modelo do Chama (Protector of Earth) no lugar do Fogo Fátuo | `cd_chama.py` | ✅ | 21/12 (teste 5, PPSSPP): "agora sim, acho que falta só a animação da cabeça pegando fogo" |
| Rath jogável (Tartagira + R + SELECT), trazido do Xbox 360 | `cd_rath.py` | ✅ | 21/12 (V8, ISO PT-BR no PPSSPP do Windows): "Deu certinho" |

## Xbox 360 (Xenia Canary, scripts abertos e big-endian)

| O quê | Como | Estado | Teste |
|---|---|---|---|
| Tradução PT-BR completa (1292 frases) | `cd_ps3.py texto-importar` em `global/scripts/xbx_us.txt` | ✅ | 26/11: "tá funcionando"; acentos ok |
| Ultimate a qualquer momento (botão R3) | `cd_scripts ultimate-livre` (detecta o 360 sozinho) | 🧪 | 26/11: carregando só a Ultimate parou de travar; às vezes ela se desfaz sozinha |
| Trocar o direcional no meio da fase (jeito do PSP) | — | ❌ | 26/11: crashes em lugares diferentes (memória corrompida); por isso o 360 carrega só a Ultimate |
| Animação longa de transformação | — | ❌ | 26/11: travava; desligada no 360 |
| Habilidades extras das Ultimates | `ultimate-livre` sem `--sem-habilidades` | ❓ | não testado no 360 |
