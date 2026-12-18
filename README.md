# Figurinhas — criar figurinhas para WhatsApp + pacotes originais

Site estático em pt-BR (padrão da frota WebMint): gerador `build.py`, sem
servidor, sem cadastro. Cor dura: **fúcsia #D500F9** sobre branco puro
(distinta do verde do WhatsApp e das demais cores da frota).
Base assumida: `https://figurinhas-2yt.pages.dev` (confirmar na criação do
projeto no Cloudflare; se o nome sair diferente, ajustar `BASE` em
`build.py` e rodar de novo).

## O produto

1. **Criador de figurinhas** (`/criar/`) — 100% no navegador do visitante:
   foto própria → enquadramento (preencher / inteira com fundo
   transparente / inteira com fundo colorido / círculo), zoom, arrastar
   para reposicionar, texto em cima/embaixo com contorno de figurinha →
   saída WebP 512×512 com transparência e até 100 KB (a especificação
   real do WhatsApp) → montagem de pacote (3–30) e download em .zip com
   `tray.png` (96×96) e `pacote.json`. Nenhuma foto sai do aparelho —
   promessa pública verificável (a ferramenta funciona offline depois
   que a página carrega).
2. **7 pacotes prontos, 42 figurinhas** (`/pacotes/<slug>/`) — arte
   ORIGINAL gerada para o site: bom dia, boa noite, parabéns/aniversário,
   engraçadas, frases de carinho (conteúdo íntegro, familiar), animais
   fofos e profissões. Nenhum personagem protegido, marca ou pessoa real.
   Cada pacote: página própria listando todas as figurinhas, download
   individual em .webp e do pacote inteiro em .zip.
3. **Como adicionar** (`/como-adicionar/`) — o passo a passo verdadeiro:
   o WhatsApp NÃO tem importação oficial pelo navegador; baixa-se o .zip,
   descompacta e importa por um aplicativo de figurinhas gratuito.
   Nenhum botão falso de "adicionar direto".

## Como a arte vira figurinha

`art-raw/<pacote>/*.webp` (arte gerada, fundo branco, estilo die-cut) →
`tools/make_sticker.py` remove o fundo branco conectado às bordas por
flood-fill (a borda branca da figurinha fica, protegida pelo contorno
escuro), recorta ao conteúdo, centraliza e exporta WebP 512×512 com
qualidade adaptativa até caber em 100 KB. O `build.py` roda isso para as
42 figurinhas, monta os .zip dos pacotes (figurinhas numeradas +
tray.png + pacote.json) e gera todas as páginas, sitemap, robots,
manifesto e ícones.

## Testes

- `python3 tests/spec_check.py` — toda figurinha publicada é WebP
  512×512 com transparência e ≤100 KB; todo .zip tem o conteúdo exato
  esperado (figurinhas + tray 96×96 PNG + pacote.json).
- `node tests/zip.test.mjs` — o gravador de ZIP em JS puro do criador:
  CRC32 conferido contra valor conhecido e o zip lido de volta pelo
  `zipfile` do Python.
- `bash tests/run_e2e.sh` — o pipeline do criador de ponta a ponta no
  Chromium headless: foto sintética 900×650 com ruído → os 4 modos de
  enquadramento → WebP ≤100 KB decodificando em 512×512 → ZIP do pacote
  gerado → canto transparente no modo "inteira".

## Estrutura

- `build.py` — gerador (páginas, conversão da arte, zips, ícones, sitemap)
- `data_packs.py` — os 7 pacotes e as 42 figurinhas (slug, alt, legenda)
- `assets/js/criar.js` — o criador (canvas, modos, texto, pacote)
- `assets/js/zip.js` — gravador de ZIP "store" em JS puro (sem dependências)
- `assets/js/ads.js` — espaços Adsterra (vazios até o registro; sem
  popunder, sem social bar)
- `tools/make_sticker.py` — conversão arte → figurinha WebP
- `tools/submit_indexnow.py` — envio do sitemap ao IndexNow (pós-lançamento)
- Chave IndexNow: arquivo `1dcc383aff916ad523b3793317be381d.txt` na raiz.

## Guias (18 Dec 2026)

- **Como fazer figurinha com foto** (`/como-fazer-figurinha-com-foto/`) —
  Android/iPhone/PC: o botão Criar do próprio WhatsApp, figurinha animada
  de vídeo/GIF (512×512, até 500 KB, 10 s) e a comparação honesta com o
  criador daqui (pacote 3–30, contorno em zero).
- **Figurinha sem borda branca** (`/figurinha-sem-borda-branca/`) — fundo
  transparente + contorno em zero; gerada pelo `build.py` (antes era
  página órfã fora do gerador e do sitemap automático).
- Live: https://figurinhas-2yt.pages.dev
