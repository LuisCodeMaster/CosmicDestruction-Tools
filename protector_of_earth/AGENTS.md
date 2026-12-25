# AGENTS.md (Protector of Earth)

Esta pasta é o projeto de modding do **Ben 10: Protector of Earth** (PSP, ULUS-10307), irmão do kit do
Cosmic Destruction que fica na pasta de cima. Leia, nesta ordem:

1. `README.md` (desta pasta): objetivo, ferramentas que já existem e organização.
2. `docs/formatos.md`: tudo o que já foi decifrado do PoE.
3. `docs/pendencias.md`: o próximo passo (o primeiro é o compressor de `.r4s` + teste de cor no PPSSPP).
4. `../CLAUDE.md`: as regras gerais do repositório (valem aqui também).

## Regras
- Responder e documentar em **português do Brasil**. O usuário é o Luis (GitHub LuisCodeMaster).
- **Nunca publicar arquivos do jogo** (ISO, `.r4s`, `.r4m`, `boot.bin`, `eboot.bin`, vídeos, saves, save states).
- **Só a biblioteca padrão do Python 3.8+** (as ferramentas também rodam no Termux, no celular).
- **Commit e push só quando o Luis pedir**, com o e-mail `LuisCodeMaster@users.noreply.github.com`.
- Uma mudança por vez; antes de pedir teste no jogo, dizer o que já foi conferido e o que só o jogo confirma.

## Caminhos
- A ISO do PoE fica na pasta de cima: `../Ben 10 - Protector of Earth (USA).iso`.
- **Use só as ferramentas de `ferramentas/`**: são CÓPIAS das do Cosmic, feitas para o PoE poder mudá-las à
  vontade sem quebrar o Cosmic. Rode-as daqui, por exemplo
  `python ferramentas/cd_poe.py listar "../Ben 10 - Protector of Earth (USA).iso"`.
  - `cd_r4s.py` (descomprime os `.r4s`), `cd_poe.py` (esqueletos e animações), `cd_cipo.py` (modelos e
    texturas dos heróis), `cd_iso.py` (troca arquivos numa cópia da ISO), `cd_texturas.py` (texturas do PSP);
  - os outros arquivos de `ferramentas/` estão lá só porque o `cd_cipo.py` depende deles.
- Ferramentas novas só do PoE: em `ferramentas/`, com o prefixo `poe_`. Arquivos de trabalho: `../cd_trabalho/poe/`.

## Convivência com a sessão do Cosmic
Outra sessão pode estar trabalhando no Cosmic ao mesmo tempo, no mesmo repositório. **Não editar nada fora
desta pasta** (`../*.py`, `../docs/`, `../testes/` são do Cosmic). Tudo o que o PoE precisar mudar, muda na
cópia em `ferramentas/`.
