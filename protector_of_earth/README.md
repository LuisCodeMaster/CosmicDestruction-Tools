# Ben 10: Protector of Earth (PSP): projeto de modding

Projeto irmão do kit do **Cosmic Destruction**, para estudar e modificar o **Ben 10: Protector of Earth**
(PSP, **ULUS-10307**, versão 1.01). As regras são as mesmas do projeto principal (veja `../CLAUDE.md`):

- **Nunca publicar arquivos do jogo** (ISO, `.r4s`, `.r4m`, `eboot.bin`, `boot.bin`, vídeos, saves, save states).
  As ferramentas sempre leem a cópia de quem está usando.
- **Sempre partir dos arquivos originais.**
- **Só a biblioteca padrão do Python 3.8+** (as ferramentas rodam no Termux, no celular).
- Documentação e respostas **em português do Brasil**.

## O que já existe

A pasta `ferramentas/` tem **cópias** das ferramentas do Cosmic que servem para o PoE. Elas são
independentes: mudar uma delas aqui não afeta o Cosmic (e vice-versa).

| Arquivo | Papel |
|---|---|
| `ferramentas/cd_r4s.py` | Descomprime os 352 pacotes `.r4s`/`.r4m` (direto da ISO ou de um arquivo extraído) |
| `ferramentas/cd_poe.py` | Lista esqueletos e animações dos heróis (`99_95.r4s`) e desenha quadros de animação |
| `ferramentas/cd_cipo.py` | Lê os modelos e texturas dos heróis |
| `ferramentas/cd_iso.py` | Troca arquivos numa cópia da ISO |
| `ferramentas/cd_texturas.py` | Texturas do PSP (paleta, embaralhamento, PNG) |
| demais `ferramentas/cd_*.py` | Dependências do `cd_cipo.py` (não precisa usá-las diretamente) |

Rodando de dentro desta pasta:

```
python ferramentas/cd_r4s.py --iso "../Ben 10 - Protector of Earth (USA).iso" ../cd_trabalho/poe          # tudo
python ferramentas/cd_r4s.py --iso "../Ben 10 - Protector of Earth (USA).iso" ../cd_trabalho/poe 99_95.r4s   # heróis
python ferramentas/cd_poe.py listar "../Ben 10 - Protector of Earth (USA).iso"                             # esqueletos
```

## Organização desta pasta

| Caminho | Conteúdo |
|---|---|
| `docs/formatos.md` | Tudo o que já foi decifrado: pacotes `.r4s`, modelos, paletas de ossos, esqueletos, animações, texturas |
| `docs/fases.md` | Que fase ou tela cada pacote é (vem do `levels.txt` do disco) |
| `docs/pendencias.md` | Próximos passos e ideias de mod, em ordem |

As ferramentas novas que forem só do PoE entram em `ferramentas/`, com o prefixo `poe_` (por exemplo
`poe_textos.py`).
Os arquivos de trabalho vão para `../cd_trabalho/poe/` (já fica fora do Git).
