# Pendências do Protector of Earth

Nada deste projeto foi testado no jogo ainda: até agora o PoE só foi **lido** (para levar personagens ao Cosmic).

## 1. Montar o ciclo de modificação (o primeiro passo de tudo)
Para mudar qualquer coisa no PoE é preciso **regravar** um pacote `.r4s` e devolvê-lo à ISO:
- escrever o compressor do formato (o inverso do `cd_r4s.py`) e conferir que um pacote recomprimido volta
  ao mesmo bloco descomprimido;
- trocar um arquivo dentro da ISO (o `cd_iso.py` do Cosmic deve servir, pois é ISO 9660 comum);
- teste de diagnóstico: mudar uma cor de textura de um herói e ver no PPSSPP.

## 2. Tradução para o português
Achar onde ficam os textos do jogo (menus, legendas, dicas): provavelmente dentro dos `.r4s` (`99_96` = "common
game ui") ou no executável. Depois, ferramenta de exportar/importar textos, como a do Cosmic.

## 3. Estudar o executável
`boot.bin` é um ELF sem criptografia: dá para desmontar direto (capstone, fora do kit) para achar a lógica de
troca de heróis, de câmera e de golpes.

## 4. Ideias de mod (a combinar com o Luis)
- Heróis do Cosmic ou do Omniverse no PoE (o caminho inverso do que já foi feito).
- Desbloquear os extras e os visualizadores (`05_05` a `05_12`).
- Câmera mais afastada, como no Cosmic.
