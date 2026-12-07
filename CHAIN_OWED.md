# Chain owed — Figurinhas (todas as etapas precisam do Chrome logado do Imad)

Build local completo e verificado (spec check + teste do ZIP + e2e do
criador no Chromium headless). Nada abaixo pode ser feito da sandbox: a
PAT do GitHub não cria repositórios (403) e o login do Cloudflare é
bloqueado no navegador da nuvem. Juntar com os outros sites pendentes
numa única sessão de aba compartilhada.

1. **GitHub:** criar o repositório `imadu020/figurinhas` (privado) e
   enviar o `main` local.
2. **Cloudflare Pages:** criar o projeto `figurinhas` pelo fluxo LEGADO
   ("Import an existing Git repository"). Ajustes: branch de produção
   `main`, framework None, comando de build VAZIO, saída `/`. Confirmar
   que a URL final é https://figurinhas.pages.dev (o `BASE` do
   `build.py` assume isso — se o projeto sair com outro nome, atualizar
   o `BASE`, rodar `python3 build.py` de novo e enviar).
3. **Google Search Console:** adicionar a propriedade e enviar o
   `sitemap.xml` (a meta de verificação já está em todas as páginas —
   se o GSC emitir um código novo para esta propriedade, trocar a meta
   no `head()` do `build.py`, regerar e enviar).
4. **Bing Webmaster:** adicionar o site + sitemap (meta msvalidate já
   presente; mesmo cuidado do item 3 se sair código novo).
5. **GA4:** criar a propriedade, colocar o ID de medição no snippet do
   `head()` em `build.py`, regerar e enviar.
6. **Adsterra:** registrar o site, adult OFF, criar unidades Native +
   300×250 + 728×90 + Smartlink rotulado (**sem popunder, sem social
   bar**), colar as invoke keys em `assets/js/ads.js` (espaços
   `page-top`, `page-mid` e `page-bottom` — a estrutura já está nas
   páginas) e a URL do Smartlink no rodapé em `build.py`, regerar e
   enviar. Enquanto não houver URL real do Smartlink no repositório, o
   padrão de cliques de download (download normal + Smartlink uma vez
   por sessão, em nova aba, sem bloquear o download) NÃO está ligado —
   ele só pode ser ligado junto com esta etapa, usando a URL verdadeira.
7. **IndexNow:** com o site no ar, rodar `python3 tools/submit_indexnow.py`
   (chave `1dcc383aff916ad523b3793317be381d` já na raiz).
8. **Hub WebMint:** adicionar o cartão do Figurinhas (#D500F9) em
   webmintpk.pages.dev; sites irmãos adicionam o Figurinhas aos seus
   diretórios da frota na próxima regeração.
