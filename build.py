#!/usr/bin/env python3
"""Figurinhas — criador de figurinhas para WhatsApp + pacotes originais.
Base estática gerada (padrão da frota WebMint).
Cor: fúcsia duro #D500F9 sobre branco puro (distinta do verde do WhatsApp
e de todas as cores da frota). Verificado em 7 de dezembro de 2026.

REGRAS DO PRODUTO:
- O criador roda 100% no navegador do visitante: nenhuma foto é enviada
  para servidor. Essa frase é promessa pública e está nas páginas.
- Rascunhos do criador ficam salvos SOMENTE no navegador do visitante
  (IndexedDB, "salvo neste aparelho") — nunca sobem para servidor.
- Pacotes = arte ORIGINAL gerada para o site. Nenhum personagem
  protegido, nenhuma marca, nenhuma pessoa real.
- Figurinha de verdade: WebP 512x512 com transparência, até 100 KB
  (a especificação real de figurinha estática do WhatsApp).
- Nada de botão falso de "adicionar ao WhatsApp": o WhatsApp não tem
  importação oficial pelo navegador; a página de instruções explica o
  caminho real (aplicativo de figurinhas) sem enrolação.
"""
import io, json, os, sys, zipfile
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data_packs import PACKS
from tools.make_sticker import to_sticker

BASE = "https://figurinhas-2yt.pages.dev"
BRAND = "Figurinhas"
ROOT = os.path.dirname(os.path.abspath(__file__))
CHECKED = "18 de dezembro de 2026"
ACCENT = "#D500F9"
INDEXNOW_KEY = "1dcc383aff916ad523b3793317be381d"
TOTAL_STICKERS = sum(len(p["stickers"]) for p in PACKS)

NAV = [("Criar figurinhas", "/criar/"), ("Pacotes prontos", "/pacotes/"),
       ("Como adicionar", "/como-adicionar/"), ("Sobre", "/sobre/")]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def head(title, desc, path, ld_extra="", noindex=False):
    url = BASE + path
    ld = json.dumps({"@context": "https://schema.org", "@type": "WebSite",
                     "name": BRAND, "url": BASE + "/"})
    robots = '<meta name="robots" content="noindex, follow">' if noindex else ''
    canon = '' if noindex else f'<link rel="canonical" href="{url}">'
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{robots}{canon}
<meta name="google-site-verification" content="4cG-Xgdo_r61ClE7yeh8MrbAPYSqcxFUXi9z2Y-alfo">
<meta name="msvalidate.01" content="1E87C6B7FD19545AFC1FB12AB9DDC39A">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-48.png" sizes="48x48" type="image/png">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="icon" href="/favicon-16.png" sizes="16x16" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Nunito:wght@700;800;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/css/style.css?v=rounded18">
<script type="application/ld+json">{ld}</script>
{ld_extra}
</head>
<body>
<header class="site-head">
  <div class="head-in">
    <a class="brand" href="/"><img class="mark" src="/logo.svg" alt="" width="38" height="38"><span>Figur<em>inhas</em></span></a>
    <nav>{''.join(f'<a href="{h}">{t}</a>' for t, h in NAV)}</nav>
  </div>
</header>
<main>
"""


SISTERS = [
    ("PhotoMint", "P", "#AEEA00", "https://photomint.pages.dev", "Editor de fotos no navegador — recorte, ajuste e monte suas fotos"),
    ("Nomes do Brasil", "N", "#009739", "https://nomes-brasil.pages.dev", "Significado dos nomes: origem, variantes e nomes parecidos"),
    ("WebMint", "W", "#25FB8E", "https://webmintpk.pages.dev", "Todos os nossos sites gratuitos em um só lugar"),
]


def sisters():
    cards = "".join(
        f'<a class="sister-card" style="--sc:{c}" href="{u}">'
        f'<span class="sister-mark">{m}</span><span class="sister-body"><strong>{n}</strong>'
        f'<span>{d}</span></span><span class="sister-go">Abrir →</span></a>'
        for n, m, c, u, d in SISTERS)
    return f"""<section class="sisters">
  <h2>Sites relacionados</h2>
  <div class="sister-grid">{cards}</div>
</section>
"""


DIRECTORY = [('Study & Scholarships',
  [('ScholarPath', 'https://web.scholarpath.workers.dev', 'Scholarships for Pakistani students'),
   ('Scholarship Deadline Wire', 'https://scholarship-deadline-wire.pages.dev', 'Verified scholarship deadlines, dated'),
   ('Meritwala', 'https://meritwala.pages.dev', 'MDCAT merit calculator'),
   ('GradeHisab', 'https://gradehisab.pages.dev', 'GPA & CGPA calculator'),
   ('Typing Test Hub', 'https://typingtesthub.pages.dev', 'Typing speed test & courses'),
   ('FundsProof', 'https://fundsproof.pages.dev', 'Proof-of-funds calculator for visas')]),
 ('Travel & Visas',
  [('ETA Atlas', 'https://eta-atlas.pages.dev', 'ETA, ESTA & ETIAS checker'),
   ('Arrival Atlas', 'https://arrival-atlas.pages.dev', 'Digital arrival forms guide'),
   ('Travel Rules Wire', 'https://travel-rules-wire.pages.dev', 'Travel rules, dated changes'),
   ('Descent Atlas', 'https://citizenship-atlas.pages.dev', 'Citizenship by descent checker'),
   ('Work-Abroad Finder', 'https://work-abroad-finder.pages.dev', 'Work abroad by passport & age'),
   ('UAE Fines Hub', 'https://uae-fines-hub.pages.dev', 'UAE fines & overstay costs'),
   ('Gulf Settlement Wire', 'https://gulf-settlement-wire.pages.dev', 'Gulf gratuity & settlement rights'),
   ('PaperChain', 'https://paperchain.pages.dev', 'Apostille & attestation chain builder'),
   ('Family Rights Atlas', 'https://family-rights-atlas.pages.dev', 'Spouse & dependant rights abroad'),
   ('CertRoute', 'https://certroute.pages.dev', 'Vaccine certificate checker'),
   ('CanIPackIt', 'https://canipackit.pages.dev', 'Can I pack this food? Border checker')]),
 ('Creator Tools',
  [('CreatorFlow', 'https://creatorsflow-ai.pages.dev', 'Free tools for YouTubers'),
   ('SubtitleFlow', 'https://subtitleflow-ai.pages.dev', 'Subtitle tools & converters'),
   ('Creator Money Wire', 'https://creator-money-wire.pages.dev', 'YouTube pay & policy news'),
   ('YT Earnings', 'https://yt-earnings.pages.dev', 'YouTube money calculator'),
   ('PriceMyDeal', 'https://pricemydeal.pages.dev', 'Brand-deal price calculator'),
   ('CutMint', 'https://cutmint.pages.dev', 'Auto video editor in your browser'),
   ('SoundMint', 'https://soundmint-b7t.pages.dev', 'Beat maker & voice studio'),
   ('ToonMint', 'https://toonmint.pages.dev', 'Cartoon & animation maker'),
   ('PhotoMint', 'https://photomint.pages.dev', 'Photo editor & ID photos'),
   ('GuestMint', 'https://guestmint.pages.dev', 'Record podcast guests remotely'),
   ('ClipMint', 'https://clipmint-580.pages.dev', 'Shorts clipping & captions service')]),
 ('Money & Pakistan Tools',
  [('PakCalc', 'https://pakcalc.pages.dev', 'Pakistan income tax calculator'),
   ('BijliHisab', 'https://bijlihisab.pages.dev', 'Electricity bill calculator'),
   ('PhoneHisab', 'https://phonehisab.pages.dev', 'Mobile PTA tax calculator')]),
 ('Everyday Tools',
  [('Data File Workbench', 'https://datafileworkbench.pages.dev', 'Convert & clean data files'),
   ('PDF Tools Hub', 'https://pdftoolshub.pages.dev', 'PDF tools in your browser'),
   ('Image Tools Hub', 'https://imagetoolshub-38j.pages.dev', 'Image tools in your browser'),
   ('Text Tools Hub', 'https://texttoolshub.pages.dev', 'Word counter & text tools'),
   ('DraftMint', 'https://draftmint.pages.dev', 'Writing tools & word finder'),
   ('Datemint', 'https://datemint.pages.dev', 'Age & date calculators'),
   ('Qraftly', 'https://qraftly.pages.dev', 'QR code maker'),
   ('PehchanPhoto', 'https://pehchanphoto.pages.dev', 'ID photo maker')]),
 ('Fun & Entertainment',
  [('Playpocket', 'https://playpocket.pages.dev', '200 free browser games'),
   ('Dreamland', 'https://dreamlandhd.pages.dev', 'Free legal movies & anime'),
   ('Dreamland Audio', 'https://dreamland-audio.pages.dev', 'Free audiobooks read aloud'),
   ('AniMint', 'https://animint.pages.dev', 'Anime charts, seasons & manga'),
   ('Anime Watch-Order Wire', 'https://anime-watch-order-wire.pages.dev', 'Anime watch orders & filler skips'),
   ('Whirlpop', 'https://whirlpop.pages.dev', 'Spin wheel & name picker'),
   ('PartyMint', 'https://partymint.pages.dev', 'Multiplayer party games on phones')]),
 ('Hub', [('WebMint', 'https://webmintpk.pages.dev', 'All our sites in one hub')])]


def directory():
    groups = ""
    for gname, entries in DIRECTORY:
        links = "".join(
            f'<li><a href="{u}"><strong>{esc(n)}</strong> — {esc(l)}</a></li>'
            for n, u, l in entries)
        groups += f'<div class="fleet-group"><h3>{esc(gname)}</h3><ul>{links}</ul></div>'
    return ('<section class="fleet-dir" id="all-our-websites">\n'
            '  <h2>All our websites</h2>\n'
            '  <p class="small">Every free tool and guide in the WebMint fleet — one family, no sign-ups.</p>\n'
            f'  <div class="fleet-grid">{groups}</div>\n'
            '</section>\n')


def foot(with_directory=False):
    return f"""<div class="ad-slot" data-slot="page-bottom"></div>
</main>
{sisters()}
{ directory() if with_directory else ''}
<footer class="site-foot">
  <div class="foot-in">
  <p><strong>{BRAND}</strong> — criar figurinhas para WhatsApp com as suas fotos e baixar pacotes de figurinhas originais, tudo grátis e sem cadastro. Verificado em {CHECKED}.</p>
  <p class="small">As suas fotos são processadas no seu próprio aparelho e nunca são enviadas para os nossos servidores. As figurinhas dos pacotes são arte original criada para este site.</p>
  <p class="small"><a href="/como-fazer-figurinha-com-foto/">Como fazer figurinha com foto</a> · <a href="/figurinha-sem-borda-branca/">Figurinha sem borda branca</a> · <a href="/como-adicionar/">Como adicionar ao WhatsApp</a></p>
  <p class="small"><a href="/sobre/">Sobre</a> · <a href="/privacidade/">Privacidade</a> · <a href="/#all-our-websites">Todos os nossos sites</a></p>
  </div>
</footer>
<script src="/assets/js/ads.js" defer></script>
</body>
</html>
"""


def breadcrumb_ld(items):
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + p}
                                for i, (n, p) in enumerate(items)]}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + '</script>'


def faq_ld(items):
    return ('<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]},
        ensure_ascii=False) + '</script>')


def faq_html(items):
    return "<section>\n  <p class=\"eyebrow\">Dúvidas frequentes</p>\n  <h2 style=\"margin-top:0\">Perguntas frequentes</h2>\n" + "".join(
        f"  <h3>{esc(q)}</h3>\n  <p>{esc(a)}</p>\n" for q, a in items) + "</section>"


# 16 Dec 2026 ads audit: the 728x90 leader sits BELOW the hero, never
# above it (fleet pattern). head() no longer emits it; page() inserts
# it after the hero section, or at the top of the body on hero-less
# pages. The loader viewport-gates it on phones.
LEADER_SLOT = '<div class="ad-slot leader-slot" data-slot="page-top"></div>\n'


def _leader_below_hero(body):
    i = body.find('class="hero')
    if i == -1:
        i = body.find("hero-band")
    if i == -1:
        return LEADER_SLOT + body
    start = body.rfind("<section", 0, i)
    if start == -1:
        return LEADER_SLOT + body
    depth = 0
    for m in re.finditer(r"</?section\b[^>]*>", body[start:]):
        depth += -1 if m.group(0).startswith("</") else 1
        if depth == 0:
            end = start + m.end()
            return body[:end] + "\n" + LEADER_SLOT + body[end:]
    return LEADER_SLOT + body


def page(title, desc, path, body, ld_extra="", scripts=""):
    body = _leader_below_hero(body)
    html = head(title, desc, path, ld_extra) + body + foot(with_directory=(path == "/"))
    if scripts:
        html = html.replace("</body>", scripts + "\n</body>")
    return html


def sticker_url(pack, sslug):
    return f"/figurinhas/{pack['slug']}/{sslug}.webp"


def pack_card(p):
    figs = "".join(
        f'<img src="{sticker_url(p, s)}" alt="{esc(a)}" loading="lazy" width="56" height="56">'
        for s, a, _ in p["stickers"][:4])
    return (f'<a class="card" href="/pacotes/{p["slug"]}/">'
            f'<span class="card-title">{esc(p["name"])}</span>'
            f'<span class="card-figs">{figs}</span>'
            f'<span class="card-ex">{esc(p["desc"])}</span>'
            f'<span class="card-go">Ver o pacote e baixar →</span></a>')


PAGES = {}

# ------------------------------------------------- o criador (herói do site)
# O criador é o produto: ele aparece INTEIRO na página inicial (o visitante
# já começa fazendo a primeira figurinha) e na página /criar/. O markup é
# um só, compartilhado — os scripts (zip.js, rascunhos.js, criar.js) são
# carregados nas duas páginas.
MAKER_HTML = """
<div id="criador">
<div id="soltar" role="button" tabindex="0" aria-label="Escolher uma foto para virar figurinha">
  Toque aqui para escolher uma foto — ou arraste o arquivo para cá, ou cole (Ctrl+V)
  <input id="foto" type="file" accept="image/*" hidden>
</div>
<div class="maker">
  <div class="stage-wrap">
    <canvas id="palco" width="512" height="512"></canvas>
    <div id="palco-vazio"><svg width="52" height="52" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="9" cy="9" r="1.8"/><path d="m21 15.5-4.6-4.6a1.5 1.5 0 0 0-2.1 0L6 19.2"/></svg><span>Sua figurinha aparece aqui.<br>Escolha uma foto para começar.</span></div>
  </div>
  <div class="controls">
    <div>
      <span class="small" style="font-weight:800;color:var(--ink)">COMO A FOTO ENTRA NO QUADRADO</span>
      <div class="mode-row" style="margin-top:6px">
        <button type="button" data-modo="cover" class="ativo">Preencher (cortar sobras)</button>
        <button type="button" data-modo="contain">Inteira, fundo transparente</button>
        <button type="button" data-modo="color">Inteira, fundo colorido</button>
        <button type="button" data-modo="circle">Círculo</button>
      </div>
    </div>
    <label id="cor-wrap" style="display:none">Cor do fundo
      <input type="color" id="cor-fundo" value="#D500F9">
    </label>
    <label>Zoom
      <input type="range" id="zoom" min="0.5" max="3" step="0.01" value="1">
    </label>
    <label>Texto de cima
      <input type="text" id="texto-cima" maxlength="42" placeholder="Ex.: BOM DIA">
    </label>
    <label>Texto de baixo
      <input type="text" id="texto-baixo" maxlength="42" placeholder="Ex.: TURMA DO BAIRRO">
    </label>
    <div>
      <span class="small" style="font-weight:800;color:var(--ink)">FORMA DA FIGURINHA</span>
      <div class="mode-row" style="margin-top:6px">
        <button type="button" data-forma="none" class="ativo">Quadrada</button>
        <button type="button" data-forma="circle">Círculo</button>
        <button type="button" data-forma="star">Estrela</button>
        <button type="button" data-forma="heart">Coração</button>
      </div>
    </div>
    <div>
      <span class="small" style="font-weight:800;color:var(--ink)">CONTORNO E SOMBRA DO RECORTE</span>
      <label style="margin-top:6px">Largura do contorno
        <input type="range" id="contorno-largura" min="0" max="24" step="1" value="0">
      </label>
      <label>Cor do contorno
        <input type="color" id="contorno-cor" value="#ffffff">
      </label>
      <label class="check"><input type="checkbox" id="sombra"> Sombra projetada (a figurinha “flutua” na conversa)</label>
      <label>Distância da sombra
        <input type="range" id="sombra-dist" min="2" max="30" step="1" value="10">
      </label>
    </div>
    <label class="check"><input type="checkbox" id="remover-fundo"> <span>Remover o fundo da foto <span class="small" style="display:block;font-weight:400">Jeito simples, feito no seu aparelho: apaga a cor das bordas da foto. <strong>Funciona melhor com fundo liso</strong> (parede, céu, uma cor só). Em foto com fundo cheio de detalhes, o recorte pode ficar falhado — sem truque, é a limitação do método.</span></span></label>
    <div>
      <span class="small" style="font-weight:800;color:var(--ink)">FIGURINHA SÓ DE TEXTO</span>
      <label class="check" style="margin-top:6px"><input type="checkbox" id="modo-texto"> Criar figurinha só de texto (sem foto)</label>
      <div id="texto-fig-wrap" style="display:none;flex-direction:column;gap:14px">
        <label>Texto da figurinha
          <input type="text" id="texto-fig" maxlength="60" placeholder="Ex.: BOM DIA, FAMÍLIA!">
        </label>
        <label>Fonte
          <select id="fonte-texto">
            <option value="impacto">Impacto — grossa, a clássica das figurinhas</option>
            <option value="redonda">Redonda — divertida</option>
            <option value="serifada">Serifada — elegante</option>
            <option value="maquina">Máquina de escrever</option>
          </select>
        </label>
        <label>Cor do texto
          <input type="color" id="cor-texto" value="#ffffff">
        </label>
        <label>Cor do contorno do texto
          <input type="color" id="cor-contorno-texto" value="#14100e">
        </label>
        <p class="small" style="margin:0">A figurinha de texto usa os mesmos controles de forma, contorno e sombra daqui de cima — e entra no pacote igualzinho à de foto.</p>
      </div>
    </div>
    <p class="small" style="margin:0">Dica: arraste a foto no quadrado para reposicionar.</p>
    <div class="btn-row">
      <button type="button" class="btn" id="adicionar">Adicionar ao pacote</button>
      <button type="button" class="btn dark" id="baixar-uma">Baixar só esta figurinha</button>
    </div>
    <p id="status" role="status">Escolha uma foto para começar o seu pacote.</p>
  </div>
</div>
<section>
  <p class="eyebrow">Monte o seu</p>
  <h2 style="margin-top:0">Seu pacote</h2>
  <p id="pacote-contagem">Seu pacote está vazio — crie a primeira figurinha.</p>
  <div class="pack-list" id="pacote-lista"></div>
  <div class="controls" style="max-width:520px">
    <label>Nome do pacote
      <input type="text" id="nome-pacote" maxlength="60" placeholder="Ex.: Família Silva">
    </label>
    <label>Seu nome (autor do pacote)
      <input type="text" id="autor-pacote" maxlength="40" placeholder="Ex.: Maria">
    </label>
  </div>
  <p style="margin-top:14px"><button type="button" class="btn" id="baixar-pacote" disabled>Baixar pacote (.zip)</button></p>
  <p class="small">Baixou? Agora siga o <a href="/como-adicionar/">passo a passo para adicionar o pacote ao WhatsApp</a> — leva dois minutos e usa um aplicativo de figurinhas gratuito.</p>
</section>
<section id="rascunhos" hidden>
  <p class="eyebrow">Neste aparelho</p>
  <h2 style="margin-top:0">Meus rascunhos</h2>
  <p id="rascunhos-info"></p>
  <p class="small">O rascunho fica <strong>salvo neste aparelho</strong>, no armazenamento do seu navegador — não vai para servidor nenhum. Ele some se você limpar os dados do navegador ou apagar aqui embaixo.</p>
  <p><button type="button" class="btn dark" id="apagar-rascunhos">Apagar rascunhos</button></p>
</section>
</div>
"""
MAKER_SCRIPTS = ('<script src="/assets/js/zip.js" defer></script>'
                 '<script src="/assets/js/rascunhos.js" defer></script>'
                 '<script src="/assets/js/criar.js" defer></script>')

# ------------------------------------------------------------------ home
HOME_FAQ = [
    ("Como criar figurinhas para WhatsApp de graça?",
     "Abra o criador, escolha uma foto sua, enquadre no quadrado, escolha o fundo (transparente, colorido ou círculo), escreva um texto se quiser e adicione ao pacote. Repita até montar de 3 a 30 figurinhas, baixe o pacote e adicione ao WhatsApp com um aplicativo de figurinhas — o passo a passo completo está na página Como adicionar."),
    ("As minhas fotos são enviadas para algum servidor?",
     "Não. O criador funciona inteiro dentro do seu navegador: a foto é recortada, convertida e empacotada no seu próprio aparelho. Nada é enviado para nós — você pode conferir fechando a internet depois que a página carrega: a ferramenta continua funcionando."),
    ("Qual é o tamanho certo de uma figurinha do WhatsApp?",
     "512×512 pixels, no formato WebP e com até 100 KB por figurinha estática. Figurinha animada também é 512×512 em WebP, mas pode ter até 500 KB e até 10 segundos. É exatamente o formato estático que o nosso criador entrega — você não precisa se preocupar com tamanho nem formato."),
    ("Por que o site não adiciona o pacote direto no meu WhatsApp?",
     "Porque isso não existe: o WhatsApp não oferece importação oficial de pacotes pelo navegador. O caminho que funciona é baixar o pacote e importá-lo com um aplicativo de figurinhas (gratuito, na loja do seu celular). Site que promete adicionar direto está escondendo alguma etapa de você."),
    ("Comecei um pacote e precisei sair. Perco as figurinhas?",
     "Não: as figurinhas que você adiciona ao pacote ficam salvas como rascunho neste aparelho, no armazenamento do seu navegador. Ao voltar ao criador, elas são restauradas para você terminar o pacote. O rascunho não vai para servidor nenhum e some se você limpar os dados do navegador ou tocar em “Apagar rascunhos”."),
    ("As figurinhas dos pacotes prontos são livres para usar?",
     "Sim, para uso pessoal nas suas conversas. Toda a arte dos pacotes foi criada originalmente para este site — nenhum personagem de desenho, marca ou pessoa real."),
]
PAGES["index.html"] = page(
    "Criar figurinhas para WhatsApp grátis — sua foto vira figurinha em segundos",
    "Transforme suas fotos em figurinhas para WhatsApp aqui mesmo, de graça: WebP 512×512 até 100 KB, sem cadastro, e suas fotos nunca saem do seu aparelho. Rascunhos salvos neste aparelho e pacotes prontos de arte original para baixar.",
    "/", f"""
<section class="hero hero-home">
  <span class="kicker">Criador de figurinhas · grátis · sem cadastro</span>
  <h1>Sua foto vira <span class="hl">figurinha do WhatsApp</span> em segundos — grátis</h1>
  <p class="lede">Escolha uma foto aqui embaixo e veja ela virar figurinha no formato exato do WhatsApp (WebP 512×512, até 100 KB). Monte um pacote com 3 a 30 figurinhas suas, baixe e pronto. <strong>Sem cadastro, sem instalar nada — e suas fotos nunca saem do seu aparelho.</strong></p>
  <div class="hero-figs">
    <img src="/figurinhas/bom-dia/sol.webp" alt="Figurinha de sol sorrindo dando joinha" width="96" height="96">
    <img src="/figurinhas/animais/gato-acenando.webp" alt="Figurinha de gatinho laranja acenando" width="96" height="96">
    <img src="/figurinhas/engracadas/gato-rindo.webp" alt="Figurinha de gato laranja rindo muito" width="96" height="96">
    <span>Figurinhas prontas saem assim — as suas, com a sua foto, do mesmo jeito.</span>
  </div>
  <div class="stats">
    <div class="stat"><b>{len(PACKS)}</b><span>pacotes prontos</span></div>
    <div class="stat"><b>{TOTAL_STICKERS}</b><span>figurinhas de arte original</span></div>
    <div class="stat"><b>512×512</b><span>formato exato do WhatsApp</span></div>
    <div class="stat"><b>0</b><span>fotos enviadas para servidores</span></div>
  </div>
  <p class="small">Comece agora: o criador é a primeira coisa da página, é só escolher a primeira foto. Se sair no meio, suas figurinhas ficam <strong>salvas neste aparelho</strong> para você continuar depois.</p>
</section>
{MAKER_HTML}
<div class="ad-slot" data-slot="page-mid"></div>
<section class="band bleed">
  <p class="eyebrow">Passo a passo</p>
  <h2>Como funciona o criador</h2>
  <ol class="steps">
    <li><strong>Escolha uma foto sua</strong> — da galeria, arrastando o arquivo ou colando da área de transferência.</li>
    <li><strong>Enquadre e personalize</strong> — preencha o quadrado, deixe a foto inteira com fundo transparente ou colorido, ou recorte em círculo, estrela ou coração; arraste para reposicionar, escreva um texto, ajuste o contorno e a sombra do recorte — ou crie uma figurinha só de texto, sem foto.</li>
    <li><strong>Monte o pacote</strong> — adicione de 3 a 30 figurinhas, dê um nome ao pacote e baixe o arquivo .zip. Saiu no meio? O rascunho fica salvo neste aparelho.</li>
    <li><strong>Adicione ao WhatsApp</strong> — com um aplicativo de figurinhas gratuito, seguindo o <a href="/como-adicionar/">passo a passo honesto</a>. (O WhatsApp não tem importação oficial pelo navegador — nenhum site adiciona direto, e a gente não finge que sim.)</li>
  </ol>
  <div class="note-box"><strong>Privacidade de verdade:</strong> todo o processamento acontece no seu navegador. Suas fotos nunca são enviadas para servidor nenhum — nem para o nosso. Os rascunhos também ficam só neste aparelho.</div>
</section>
<section class="sec">
  <p class="eyebrow">Prontos para baixar</p>
  <h2>Pacotes prontos</h2>
  <p>Sem tempo de criar as suas? Baixe pacotes prontos: {len(PACKS)} pacotes · {TOTAL_STICKERS} figurinhas de arte original, já no formato certo do WhatsApp. Baixe o pacote inteiro em .zip ou figurinha por figurinha.</p>
  <div class="cards">
    {''.join(pack_card(p) for p in PACKS)}
  </div>
</section>
<section class="sec">
  <p class="eyebrow">Guias honestos</p>
  <h2>Aprenda do jeito certo</h2>
  <div class="cards">
    <a class="card" href="/como-fazer-figurinha-com-foto/"><span class="card-title">Como fazer figurinha com foto</span><span class="card-ex">Android, iPhone e PC: o botão Criar do próprio WhatsApp e o nosso criador, comparados sem enrolação — inclusive figurinha animada.</span><span class="card-go">Ver o passo a passo →</span></a>
    <a class="card" href="/figurinha-sem-borda-branca/"><span class="card-title">Figurinha sem borda branca</span><span class="card-ex">Fundo transparente e contorno em zero: como tirar a borda branca que o WhatsApp desenha sozinho.</span><span class="card-go">Tirar a borda →</span></a>
    <a class="card" href="/como-adicionar/"><span class="card-title">Como adicionar ao WhatsApp</span><span class="card-ex">O caminho verdadeiro para o pacote entrar no WhatsApp — e o que fazer se o pacote não aparecer.</span><span class="card-go">Adicionar o pacote →</span></a>
  </div>
</section>
{faq_html(HOME_FAQ).replace('<section>', '<section class="band bleed">', 1)}
<section class="closing bleed">
  <p class="eyebrow">Grátis · sem cadastro</p>
  <h2>Sua foto vira figurinha em segundos.</h2>
  <p>Escolha uma foto, enquadre, monte o pacote e baixe — tudo aqui em cima, no criador, sem instalar nada e sem enviar a sua foto para servidor nenhum.</p>
  <p><a class="btn light" href="#criador">Criar minha figurinha</a></p>
  <p class="fine">O aviso honesto: o WhatsApp não tem importação oficial de pacotes pelo navegador — depois de baixar, você adiciona o pacote com um aplicativo de figurinhas gratuito, seguindo o <a href="/como-adicionar/">passo a passo</a>. Nenhum site adiciona direto, e a gente não finge que sim.</p>
</section>
""", faq_ld(HOME_FAQ) + ('<script type="application/ld+json">' + json.dumps({
    "@context": "https://schema.org", "@type": "WebApplication",
    "name": "Criador de Figurinhas para WhatsApp — Figurinhas",
    "url": BASE + "/", "applicationCategory": "MultimediaApplication",
    "operatingSystem": "Web", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "BRL"},
    "description": "Crie figurinhas para WhatsApp com suas fotos: WebP 512×512 até 100 KB, processado no navegador, rascunhos salvos neste aparelho."},
    ensure_ascii=False) + '</script>'), scripts=MAKER_SCRIPTS)

# ------------------------------------------------------------------ criar
CRIAR_FAQ = [
    ("Qual foto fica melhor como figurinha?",
     "Fotos com o assunto bem no centro e fundo simples funcionam melhor: rosto, pet, um objeto. No modo “Preencher”, você pode arrastar e dar zoom para enquadrar só o que importa."),
    ("O que o modo “fundo transparente” faz?",
     "Ele mantém a sua foto inteira, sem cortar nada, e completa o quadrado com transparência — a figurinha aparece no WhatsApp só com a foto, sem bordas. Já o modo “Preencher” corta as sobras para a foto ocupar o quadrado todo."),
    ("Posso colocar texto na figurinha?",
     "Pode: um texto em cima e um embaixo, com o contorno grosso branco-e-preto clássico das figurinhas de frases. Escreva curto — figurinha boa se lê de relance."),
    ("Dá para colocar contorno e sombra, igual figurinha recortada?",
     "Dá: ajuste a largura e a cor do contorno e ligue a sombra projetada com a distância que quiser. O contorno segue o recorte da foto (ou da forma escolhida) e já sai aplicado no arquivo exportado, dentro da especificação do WhatsApp."),
    ("Posso recortar a figurinha em círculo, estrela ou coração?",
     "Pode: na parte “Forma da figurinha” você escolhe quadrada, círculo, estrela ou coração. A forma é aplicada à foto antes da exportação — o arquivo continua WebP 512×512 com transparência e até 100 KB."),
    ("Dá para fazer figurinha só de texto, sem foto?",
     "Dá: ligue o modo “figurinha só de texto”, escreva a frase, escolha a fonte (impacto, redonda, serifada ou máquina de escrever), a cor do texto e a do contorno. Ela sai no formato exato do WhatsApp e entra no pacote igual às figurinhas de foto."),
    ("O criador remove o fundo da foto?",
     "Tem uma opção de remover o fundo que trabalha do jeito simples: apaga a cor encontrada nas bordas da foto. Funciona melhor com fundo liso (parede, céu, uma cor só). Em foto com fundo cheio de detalhes, o recorte pode ficar falhado — a gente prefere avisar a fingir que é remoção profissional."),
    ("Quantas figurinhas cabem num pacote?",
     "O WhatsApp aceita pacotes de 3 a 30 figurinhas. Se o seu pacote tiver menos de 3, o aplicativo de figurinhas vai pedir para completar — crie pelo menos 3 antes de baixar."),
    ("A figurinha sai em qual formato?",
     "WebP de 512×512 pixels com transparência e até 100 KB — a especificação oficial das figurinhas estáticas do WhatsApp. Se uma foto muito detalhada passar do limite, o criador avisa em vez de entregar arquivo errado."),
    ("Se eu fechar a página no meio do pacote, perco tudo?",
     "Não. As figurinhas já adicionadas ficam salvas como rascunho neste aparelho (no armazenamento do seu navegador) e são restauradas quando você volta ao criador. Nada disso vai para servidor — e você apaga o rascunho quando quiser, no botão “Apagar rascunhos”."),
]
PAGES["criar/index.html"] = page(
    "Criar figurinhas para WhatsApp — faça figurinhas com suas fotos, grátis",
    "Crie figurinhas para WhatsApp com as suas fotos: recorte quadrado ou círculo, fundo transparente ou colorido, texto com contorno, saída em WebP 512×512 até 100 KB e pacote .zip para baixar. Tudo no seu navegador — suas fotos não são enviadas para servidor nenhum.",
    "/criar/", f"""
<section class="hero">
  <span class="kicker">Criador de figurinhas · 100% no seu navegador</span>
  <h1>Criar figurinhas para <span class="hl">WhatsApp</span></h1>
  <p class="lede">Escolha uma foto, enquadre, personalize e monte o seu pacote. <strong>Suas fotos são processadas no seu próprio aparelho e nunca enviadas para os nossos servidores.</strong> A saída já vem no ponto: WebP 512×512, com transparência e até 100 KB. Se sair no meio, o pacote fica salvo como rascunho <strong>neste aparelho</strong> para você terminar depois.</p>
</section>
{MAKER_HTML}
{faq_html(CRIAR_FAQ)}
""", faq_ld(CRIAR_FAQ) + ('<script type="application/ld+json">' + json.dumps({
    "@context": "https://schema.org", "@type": "WebApplication",
    "name": "Criador de Figurinhas para WhatsApp — Figurinhas",
    "url": BASE + "/criar/", "applicationCategory": "MultimediaApplication",
    "operatingSystem": "Web", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "BRL"},
    "description": "Crie figurinhas para WhatsApp com suas fotos: WebP 512×512 até 100 KB, processado no navegador."},
    ensure_ascii=False) + '</script>') + breadcrumb_ld([(BRAND, "/"), ("Criar figurinhas", "/criar/")]),
    scripts=MAKER_SCRIPTS)

# ------------------------------------------------------------------ pacotes
PAGES["pacotes/index.html"] = page(
    "Pacotes de figurinhas para WhatsApp — bom dia, boa noite, parabéns e mais",
    f"Baixe {len(PACKS)} pacotes de figurinhas para WhatsApp com {TOTAL_STICKERS} figurinhas de arte original: bom dia, boa noite, parabéns, engraçadas, frases de carinho, animais fofos e profissões. WebP 512×512, grátis.",
    "/pacotes/", f"""
<section class="hero">
  <span class="kicker">{len(PACKS)} pacotes · {TOTAL_STICKERS} figurinhas · arte original</span>
  <h1>Pacotes de <span class="hl">figurinhas</span></h1>
  <p class="lede">Cada pacote já vem no formato exato do WhatsApp (WebP 512×512 com transparência, até 100 KB por figurinha). Baixe o pacote inteiro em .zip ou pegue figurinhas uma a uma — e veja <a href="/como-adicionar/">como adicionar ao WhatsApp</a>.</p>
</section>
<div class="cards">
  {''.join(pack_card(p) for p in PACKS)}
</div>
<div class="ad-slot" data-slot="page-mid"></div>
<section>
  <h2>Prefere figurinhas com as suas fotos?</h2>
  <p>Use o <a href="/criar/">criador de figurinhas</a>: ele transforma qualquer foto sua em figurinha no tamanho certo e monta o pacote para você baixar — tudo no seu navegador, sem enviar a foto para ninguém.</p>
</section>
""", breadcrumb_ld([(BRAND, "/"), ("Pacotes de figurinhas", "/pacotes/")]))

for p in PACKS:
    cells = "".join(
        f'<figure class="fig-cell"><img src="{sticker_url(p, s)}" alt="{esc(a)}" loading="lazy" width="512" height="512">'
        f'<span class="fig-name">{esc(cap)}</span>'
        f'<a href="{sticker_url(p, s)}" download>Baixar esta (.webp)</a></figure>'
        for s, a, cap in p["stickers"])
    items_ld = ('<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": "ItemList",
        "name": p["name"],
        "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": cap,
                             "image": BASE + sticker_url(p, s)}
                            for i, (s, a, cap) in enumerate(p["stickers"])]},
        ensure_ascii=False) + '</script>')
    others = "".join(pack_card(x) for x in PACKS if x["slug"] != p["slug"])
    PAGES[f"pacotes/{p['slug']}/index.html"] = page(
        f"{p['name']} para WhatsApp — pacote grátis para baixar",
        f"Baixe o pacote {p['name']} para WhatsApp: {len(p['stickers'])} figurinhas em WebP 512×512 com transparência, arte original. {p['desc']}",
        f"/pacotes/{p['slug']}/", f"""
<nav class="crumbs"><a href="/">Início</a> › <a href="/pacotes/">Pacotes</a> › <strong>{esc(p['short'])}</strong></nav>
<section class="hero">
  <span class="kicker">Pacote pronto · {len(p['stickers'])} figurinhas · WebP 512×512</span>
  <h1>{esc(p['name'])}</h1>
  <p class="lede">{esc(p['desc'])}</p>
  <p><a class="btn" href="/downloads/{p['slug']}.zip">Baixar o pacote inteiro (.zip)</a></p>
  <p class="small">Depois de baixar, siga o <a href="/como-adicionar/">passo a passo para adicionar ao WhatsApp</a>.</p>
</section>
<div class="fig-grid">
{cells}
</div>
<div class="ad-slot" data-slot="page-mid"></div>
<section>
  <h2>Sobre este pacote</h2>
  <ul class="notes">
    <li><strong>Arte original</strong> criada para este site — nenhum personagem protegido, marca ou pessoa real.</li>
    <li><strong>Formato certo:</strong> cada figurinha é um WebP de 512×512 pixels com transparência e menos de 100 KB, a especificação do WhatsApp.</li>
    <li><strong>Uso pessoal livre</strong> nas suas conversas e grupos.</li>
  </ul>
</section>
<section>
  <h2>Outros pacotes</h2>
  <div class="cards">{others}</div>
</section>
""", items_ld + breadcrumb_ld([(BRAND, "/"), ("Pacotes", "/pacotes/"), (p["name"], f"/pacotes/{p['slug']}/")]))

# ------------------------------------------------------------------ como adicionar
ADD_FAQ = [
    ("Por que preciso de um aplicativo de figurinhas?",
     "Porque o WhatsApp só aceita pacotes novos pelo aplicativo dele quando eles chegam por um aplicativo de figurinhas (sticker app) instalado no celular. Não existe importação oficial pelo navegador — nenhum site consegue pular essa etapa, e quem promete isso está escondendo a etapa de você."),
    ("O aplicativo de figurinhas é pago?",
     "Existem vários gratuitos na Play Store (Android) e na App Store (iPhone). Procure por “figurinhas para WhatsApp” ou “sticker maker” e escolha um bem avaliado. O passo a passo é o mesmo em quase todos."),
    ("Preciso descompactar o arquivo .zip?",
     "Na maioria dos celulares, sim — e é simples: no Android, abra o app Arquivos e toque no .zip para extrair; no iPhone, abra o app Arquivos e toque no .zip, que ele descompacta sozinho. Alguns aplicativos de figurinhas aceitam importar a pasta extraída ou até os arquivos .webp direto."),
    ("O pacote que eu criei com minhas fotos segue o mesmo caminho?",
     "Segue. O .zip baixado do criador tem as suas figurinhas em .webp mais o ícone da bandeja (tray.png) — é só importar pelo aplicativo de figurinhas do mesmo jeito."),
    ("Quantas figurinhas um pacote pode ter?",
     "De 3 a 30 figurinhas por pacote. Nossos pacotes prontos têm 6; o criador deixa você montar pacotes com até 30 das suas fotos."),
    ("Adicionei o pacote e ele não aparece no WhatsApp. O que fazer?",
     "Confira nesta ordem: o pacote tem de 3 a 30 figurinhas; todas são WebP 512×512 com até 100 KB (animada: até 500 KB e 10 segundos, e pacote animado não mistura figurinha parada); você tocou em “Adicionar ao WhatsApp” dentro do aplicativo de figurinhas e confirmou em “Salvar” no WhatsApp; e o WhatsApp está atualizado. Depois feche e reabra a conversa e abra o catálogo de figurinhas — o pacote novo entra no fim da lista."),
]
PAGES["como-adicionar/index.html"] = page(
    "Como adicionar figurinhas ao WhatsApp — o passo a passo verdadeiro",
    "Aprenda como adicionar pacotes de figurinhas ao WhatsApp: baixe o .zip, descompacte e importe com um aplicativo de figurinhas gratuito. Sem promessa falsa de “adicionar direto” — o WhatsApp não tem importação pelo navegador.",
    "/como-adicionar/", f"""
<section class="hero">
  <span class="kicker">Passo a passo · Android e iPhone</span>
  <h1>Como adicionar figurinhas ao <span class="hl">WhatsApp</span></h1>
  <p class="lede">Vamos ser diretos: <strong>o WhatsApp não tem importação oficial de pacotes pelo navegador</strong>. Nenhum site — nem o nosso — consegue colocar o pacote direto no seu WhatsApp. O caminho que funciona de verdade é este, e leva uns dois minutos:</p>
</section>
<section>
  <h2>O passo a passo</h2>
  <ol class="steps">
    <li><strong>Baixe o pacote.</strong> Escolha um <a href="/pacotes/">pacote pronto</a> ou <a href="/criar/">crie o seu</a> e baixe o arquivo .zip.</li>
    <li><strong>Descompacte o .zip.</strong> No Android: abra o app <em>Arquivos</em> (ou <em>Files do Google</em>), encontre o .zip na pasta Downloads e toque em “Extrair”. No iPhone: abra o app <em>Arquivos</em> e toque no .zip — ele descompacta sozinho. Dentro estão as figurinhas em .webp (e o tray.png, o ícone do pacote).</li>
    <li><strong>Instale um aplicativo de figurinhas.</strong> Na Play Store ou na App Store, procure por “figurinhas para WhatsApp” ou “sticker maker”. Há vários gratuitos e bem avaliados; escolha um e instale.</li>
    <li><strong>Importe as figurinhas.</strong> No aplicativo, crie um pacote novo (botão “+” ou “Criar pacote”), dê um nome a ele, adicione os arquivos .webp que você descompactou e toque em <strong>“Adicionar ao WhatsApp”</strong> (ou “Salvar pacote”).</li>
    <li><strong>Confirme e use.</strong> O WhatsApp abre pedindo confirmação — toque em “Salvar”. Pronto: abra uma conversa, toque no ícone de figurinhas e o seu pacote estará lá.</li>
  </ol>
  <div class="warn-box"><strong>Se algo der errado:</strong> pacote com menos de 3 figurinhas é recusado (complete com mais algumas); figurinha fora do formato WebP 512×512 até 100 KB também. As nossas já saem no formato certo — se você montar o pacote com figurinhas de outros lugares, confira o tamanho delas.</div>
</section>
<section>
  <h2>O pacote não aparece? Confira nesta ordem</h2>
  <ol class="steps">
    <li><strong>Quantidade:</strong> o pacote precisa ter de 3 a 30 figurinhas. Com 1 ou 2, o WhatsApp recusa sem explicar direito.</li>
    <li><strong>Formato:</strong> cada figurinha estática é WebP de exatamente 512×512 pixels e até 100 KB. Animada: WebP 512×512, até 500 KB e até 10 segundos — e um pacote é só de animadas ou só de paradas, nunca misturado.</li>
    <li><strong>Você confirmou?</strong> Dentro do aplicativo de figurinhas, toque em “Adicionar ao WhatsApp”; o WhatsApp abre pedindo confirmação e é preciso tocar em “Salvar”. Sem essa confirmação, nada entra.</li>
    <li><strong>Procure no fim da lista:</strong> feche e reabra a conversa, abra o catálogo de figurinhas e role até o fim — pacote novo entra por último.</li>
    <li><strong>Atualize o WhatsApp</strong> na Play Store ou na App Store: pacotes personalizados e o botão Criar são recursos das versões atuais.</li>
  </ol>
  <p>Ainda não criou as suas? Veja <a href="/como-fazer-figurinha-com-foto/">como fazer figurinha com foto no Android, iPhone e PC</a>.</p>
</section>
<div class="ad-slot" data-slot="page-mid"></div>
{faq_html(ADD_FAQ)}
""", faq_ld(ADD_FAQ) + breadcrumb_ld([(BRAND, "/"), ("Como adicionar ao WhatsApp", "/como-adicionar/")]))

# -------------------------------------------------- guias (18 Dec 2026 slot)
# Mined strong questions: "como fazer figurinha com foto no WhatsApp
# (Android/iPhone/PC)" and "dá pra criar figurinha sem borda branca".
# The sem-borda page existed since 12 Dec as a hand-written orphan
# (0 ad slots, stale head, manual sitemap entry a rebuild would drop);
# it is now generated here like every other page.
_TBL = 'style="border-collapse:collapse;width:100%"'
_TD = 'style="border:1px solid rgba(127,127,127,.35);padding:.5rem;text-align:left;vertical-align:top"'

FOTO_FAQ = [
    ("Como fazer figurinha com foto no WhatsApp?",
     "No celular, abra uma conversa, abra o catálogo de figurinhas e toque em Criar: escolha uma foto da galeria ou tire uma com a câmera, recorte, coloque texto ou desenho e envie — a figurinha fica salva na sua bandeja. No PC, o WhatsApp Web tem o mesmo Criar, ou você usa um criador no navegador como o nosso e baixa o pacote."),
    ("O botão Criar não aparece no meu WhatsApp. O que fazer?",
     "Atualize o WhatsApp para a versão mais recente na Play Store ou na App Store — o criador dentro da conversa e os pacotes personalizados são recursos das versões atuais. Se mesmo atualizado não aparecer, o caminho do criador no navegador continua funcionando: crie o pacote aqui e adicione com um aplicativo de figurinhas."),
    ("Dá para fazer figurinha animada a partir de vídeo ou GIF?",
     "Dá, pelo próprio WhatsApp: no botão Criar, escolha um vídeo curto da galeria e recorte o trecho (Android e iPhone); no Android, um GIF também pode virar figurinha. O limite da animada é WebP 512×512, até 500 KB e até 10 segundos. O nosso criador faz figurinhas estáticas — dizemos isso claramente em vez de prometer animada que não entregamos."),
    ("Como tirar a borda branca da figurinha?",
     "Dentro do WhatsApp, em geral não dá: o aplicativo desenha um contorno branco em volta da figurinha criada nele. Aqui no criador você controla o contorno — inclusive deixando a largura em zero — com fundo transparente. Veja o guia da figurinha sem borda branca."),
    ("Minhas fotos são enviadas para algum servidor?",
     "Não. Neste site a criação acontece inteira no seu navegador: a foto não sai do seu aparelho, não há cadastro e o rascunho do pacote fica salvo só neste aparelho."),
]
_DEVICE_JS = """<script>
(function(){var btns=document.querySelectorAll('[data-device]'),panels=document.querySelectorAll('[data-device-panel]');
function show(d){btns.forEach(function(b){var on=b.getAttribute('data-device')===d;b.classList.toggle('ativo',on);b.setAttribute('aria-pressed',on);});
panels.forEach(function(p){p.hidden=p.getAttribute('data-device-panel')!==d;});}
btns.forEach(function(b){b.addEventListener('click',function(){show(b.getAttribute('data-device'));});});show('android');})();
</script>"""
PAGES["como-fazer-figurinha-com-foto/index.html"] = page(
    "Como fazer figurinha com foto no WhatsApp — Android, iPhone e PC",
    "Como fazer figurinha com foto no WhatsApp no Android, iPhone e PC: o botão Criar dentro da conversa, figurinha animada de vídeo/GIF, e quando vale usar um criador no navegador (pacote de 3 a 30, sem borda branca). Grátis, sem cadastro.",
    "/como-fazer-figurinha-com-foto/", f"""
<section class="hero">
  <span class="kicker">Guia · Android, iPhone e PC · verificado em {CHECKED}</span>
  <h1>Como fazer figurinha com foto no <span class="hl">WhatsApp</span></h1>
  <p class="lede">Existem dois caminhos de verdade: o botão <strong>Criar</strong> dentro do próprio WhatsApp (uma figurinha por vez, direto na conversa) e um <strong>criador no navegador</strong> como o nosso (pacote inteiro de 3 a 30, com controle do contorno). Abaixo, o passo a passo do seu aparelho — e a comparação honesta, porque este site é nosso e você merece saber onde cada um ganha.</p>
  <p><a class="btn" href="/criar/">Criar minha figurinha agora</a></p>
</section>
<section>
  <p class="eyebrow">Escolha o seu aparelho</p>
  <h2 style="margin-top:0">Passo a passo no botão Criar do WhatsApp</h2>
  <div class="mode-row" role="group" aria-label="Escolha o aparelho">
    <button type="button" data-device="android" class="ativo" aria-pressed="true">Android</button>
    <button type="button" data-device="iphone" aria-pressed="false">iPhone</button>
    <button type="button" data-device="pc" aria-pressed="false">PC (WhatsApp Web)</button>
  </div>
  <div data-device-panel="android">
    <ol class="steps">
      <li>Abra uma <strong>conversa</strong> qualquer (para testar sem enviar para ninguém, use a conversa com você mesmo, se ela existir).</li>
      <li>Toque no ícone de <strong>emoji</strong> ao lado do campo de mensagem e depois no ícone de <strong>figurinhas</strong> (o quadrado com o canto dobrado).</li>
      <li>Toque em <strong>Criar</strong> e escolha o caminho <strong>Recentes › Mostrar mais › Fotos</strong> — ou tire a foto na hora com a câmera.</li>
      <li>Recorte, coloque texto, emoji ou desenho por cima.</li>
      <li>Toque em <strong>enviar</strong>: a figurinha vai para a conversa e fica salva na sua bandeja.</li>
    </ol>
    <p class="small">No Android, um <strong>GIF</strong> também pode virar figurinha animada, e um <strong>vídeo curto</strong> da galeria vira animada pelo mesmo botão Criar.</p>
  </div>
  <div data-device-panel="iphone" hidden>
    <ol class="steps">
      <li>Abra uma <strong>conversa</strong> qualquer (a conversa com você mesmo é ótima para testar).</li>
      <li>Toque no ícone de <strong>figurinhas</strong> dentro do campo de mensagem.</li>
      <li>Toque no ícone de <strong>criar figurinha</strong> e depois em <strong>Usar uma foto</strong>; escolha a imagem da galeria.</li>
      <li>Escolha um dos ajustes de recorte e coloque texto, emoji ou desenho.</li>
      <li>Toque em <strong>enviar</strong>: a figurinha sai na conversa e fica salva na bandeja.</li>
    </ol>
    <p class="small">No iPhone, a figurinha animada nasce de um <strong>vídeo curto</strong> da galeria pelo botão Criar (o caminho do GIF é do Android).</p>
  </div>
  <div data-device-panel="pc" hidden>
    <ol class="steps">
      <li>Abra o <strong>WhatsApp Web</strong> no computador e entre numa conversa.</li>
      <li>Clique no ícone de <strong>figurinhas</strong> e depois em <strong>Criar</strong>.</li>
      <li>Selecione uma imagem do computador, edite com texto, formas e emojis.</li>
      <li>Clique na seta de enviar para criar a figurinha.</li>
    </ol>
    <p class="small">Quer montar um <strong>pacote inteiro</strong> no PC, com nome e autor? É aí que o <a href="/criar/">nosso criador no navegador</a> ganha: você baixa o .zip e adiciona pelo celular seguindo o <a href="/como-adicionar/">passo a passo</a>.</p>
  </div>
  <div class="warn-box"><strong>O botão Criar não aparece?</strong> Atualize o WhatsApp na Play Store ou na App Store — o criador na conversa é recurso das versões atuais. Enquanto isso, o criador daqui funciona em qualquer navegador, sem instalar nada.</div>
</section>
<div class="ad-slot" data-slot="page-mid"></div>
<section>
  <p class="eyebrow">Comparação honesta · este site é nosso</p>
  <h2 style="margin-top:0">Botão Criar do WhatsApp × criador daqui</h2>
  <div style="overflow-x:auto"><table {_TBL}>
    <tr><th {_TD}></th><th {_TD}>Criar (dentro do WhatsApp)</th><th {_TD}>Figurinhas (este site)</th></tr>
    <tr><th {_TD}>Melhor para</th><td {_TD}>Uma figurinha rápida, direto na conversa</td><td {_TD}>Pacote inteiro de 3 a 30, com nome e autor, para baixar e compartilhar</td></tr>
    <tr><th {_TD}>Borda branca</th><td {_TD}>O WhatsApp desenha um contorno branco e não oferece botão para tirar</td><td {_TD}>Você controla largura e cor do contorno — inclusive <a href="/figurinha-sem-borda-branca/">zero, sem borda</a></td></tr>
    <tr><th {_TD}>Figurinha animada</th><td {_TD}>Sim: de vídeo curto (Android e iPhone) e de GIF (Android)</td><td {_TD}>Não: só estáticas. Preferimos dizer isso a prometer o que não entregamos</td></tr>
    <tr><th {_TD}>Texto e formas</th><td {_TD}>Texto, emoji e desenho por cima da foto</td><td {_TD}>Texto em cima/embaixo, figurinha só de texto com 4 fontes, círculo/estrela/coração, sombra do recorte</td></tr>
    <tr><th {_TD}>Privacidade</th><td {_TD}>A foto fica no seu aparelho e na conversa</td><td {_TD}>A foto nunca sai do aparelho: tudo roda no navegador, sem cadastro; rascunho salvo só neste aparelho</td></tr>
    <tr><th {_TD}>Como entra no WhatsApp</th><td {_TD}>Já nasce dentro dele</td><td {_TD}>Baixa o .zip e adiciona com um aplicativo de figurinhas gratuito — <a href="/como-adicionar/">o passo a passo verdadeiro</a> (não existe importação pelo navegador)</td></tr>
  </table></div>
</section>
<section>
  <h2>O tamanho certo (estática e animada)</h2>
  <div style="overflow-x:auto"><table {_TBL}>
    <tr><th {_TD}>Regra</th><th {_TD}>Estática</th><th {_TD}>Animada</th></tr>
    <tr><th {_TD}>Tamanho</th><td {_TD}>Exatamente 512×512 px</td><td {_TD}>Exatamente 512×512 px</td></tr>
    <tr><th {_TD}>Formato</th><td {_TD}>WebP com transparência</td><td {_TD}>WebP animado</td></tr>
    <tr><th {_TD}>Peso máximo</th><td {_TD}>100 KB</td><td {_TD}>500 KB</td></tr>
    <tr><th {_TD}>Duração</th><td {_TD}>—</td><td {_TD}>Até 10 segundos</td></tr>
    <tr><th {_TD}>Por pacote</th><td {_TD} colspan="2">3 a 30 figurinhas — um pacote é só de estáticas ou só de animadas, nunca misturado</td></tr>
  </table></div>
  <p class="small">Nosso criador já exporta a estática exatamente nessa especificação; você não precisa converter nada.</p>
</section>
<section>
  <p class="eyebrow">Resposta em 10 segundos</p>
  <h2 style="margin-top:0">Resumo</h2>
  <ul class="notes">
    <li><strong>Uma figurinha rápida:</strong> conversa › figurinhas › Criar › foto › enviar.</li>
    <li><strong>Pacote sem borda branca:</strong> <a href="/criar/">criador daqui</a>, fundo transparente e contorno em zero.</li>
    <li><strong>Animada:</strong> vídeo curto no botão Criar (GIF só no Android); limite de 500 KB e 10 segundos.</li>
  </ul>
</section>
{faq_html(FOTO_FAQ)}
""", faq_ld(FOTO_FAQ) + breadcrumb_ld([(BRAND, "/"), ("Como fazer figurinha com foto", "/como-fazer-figurinha-com-foto/")]),
    scripts=_DEVICE_JS)

BORDA_FAQ = [
    ("Como criar figurinhas para WhatsApp grátis?",
     "Escolha a foto no criador, ajuste enquadramento, texto e contorno, monte um pacote de 3 a 30 e baixe — grátis, sem cadastro, sem instalar nada."),
    ("Qual é o tamanho certo de uma figurinha do WhatsApp?",
     "512×512 pixels em WebP, até 100 KB para figurinha estática (animada: até 500 KB e 10 segundos). O criador exporta exatamente nesse formato."),
    ("Como fazer figurinha com foto sem borda branca?",
     "Use foto inteira com fundo transparente, remova o fundo da foto e reduza a largura do contorno até zero."),
    ("Minhas fotos são enviadas para algum servidor?",
     "Não. A criação acontece no seu aparelho, no navegador; as fotos não saem daí."),
]
PAGES["figurinha-sem-borda-branca/index.html"] = page(
    "Figurinha sem borda branca: fundo transparente no WhatsApp",
    "Dá pra criar figurinha sem borda branca: fundo transparente, remoção do fundo da foto e contorno em zero, em WebP 512×512 até 100 KB. Grátis, sem cadastro, e suas fotos nunca saem do aparelho.",
    "/figurinha-sem-borda-branca/", f"""
<section class="hero">
  <span class="kicker">Guia · fundo transparente · verificado em {CHECKED}</span>
  <h1>Dá pra criar figurinha <span class="hl">sem borda branca</span>?</h1>
  <p class="lede">Dá. O segredo é o <strong>fundo transparente</strong>: em vez de preencher o quadrado, você deixa a foto inteira com fundo transparente e ajusta o contorno do recorte — inclusive deixando o contorno em zero para sumir com a borda. (Dentro do WhatsApp, o botão Criar desenha um contorno branco sozinho; aqui quem manda no contorno é você.)</p>
  <p><a class="btn" href="/criar/">Criar sem borda agora</a></p>
</section>
<section>
  <h2>Passo a passo</h2>
  <ol class="steps">
    <li>Escolha a foto no <a href="/criar/">criador</a> (ele também está na página inicial).</li>
    <li>Em “como a foto entra no quadrado”, selecione <strong>inteira, fundo transparente</strong>.</li>
    <li>Para remover o fundo da foto, ligue <strong>“remover o fundo”</strong> — funciona melhor com fundo liso (parede, céu, uma cor só). Em fundo cheio de detalhes o recorte pode ficar falhado; é a limitação do método, sem truque.</li>
    <li>Em “contorno e sombra do recorte”, reduza a <strong>largura do contorno até a borda branca desaparecer</strong> — ou mantenha um contorno fino colorido, que ajuda a figurinha a se destacar no chat escuro.</li>
    <li>Baixe o pacote e adicione ao WhatsApp com o <a href="/como-adicionar/">passo a passo de como adicionar</a>.</li>
  </ol>
</section>
<div class="ad-slot" data-slot="page-mid"></div>
<section>
  <h2>O tamanho certo</h2>
  <p>Figurinha estática do WhatsApp: <strong>WebP 512×512, até 100 KB</strong>. O criador já exporta nesse formato exato, em pacotes de 3 a 30 figurinhas. Suas fotos nunca saem do seu aparelho — tudo é feito no navegador, sem cadastro.</p>
  <h2>Figurinha animada?</h2>
  <p>Este criador faz figurinhas estáticas. Figurinha animada a partir de vídeo ou GIF é outro formato (512×512, até 500 KB e 10 segundos) e nasce no botão Criar do próprio WhatsApp — o caminho completo está no guia de <a href="/como-fazer-figurinha-com-foto/">como fazer figurinha com foto</a>. Figurinha só de texto, sim: crie direto no criador.</p>
</section>
<section>
  <p class="eyebrow">Resposta em 10 segundos</p>
  <h2 style="margin-top:0">Resumo</h2>
  <ul class="notes">
    <li><strong>Sem borda:</strong> foto inteira, fundo transparente, contorno em zero.</li>
    <li><strong>Formato:</strong> WebP 512×512, até 100 KB — o criador já entrega assim.</li>
    <li><strong>Privacidade:</strong> a foto nunca sai do seu aparelho.</li>
  </ul>
</section>
{faq_html(BORDA_FAQ)}
""", faq_ld(BORDA_FAQ) + breadcrumb_ld([(BRAND, "/"), ("Figurinha sem borda branca", "/figurinha-sem-borda-branca/")]))


# ------------------------------------------------------------------ sobre / privacidade / 404
PAGES["sobre/index.html"] = page(
    "Sobre o Figurinhas — quem faz e como as figurinhas são criadas",
    "O Figurinhas é um site brasileiro gratuito para criar figurinhas de WhatsApp com suas fotos e baixar pacotes de arte original. Sem cadastro, sem envio de fotos para servidor.",
    "/sobre/", f"""
<section class="hero">
  <span class="kicker">Sobre</span>
  <h1>Sobre o <span class="hl">Figurinhas</span></h1>
  <p class="lede">Um site brasileiro, gratuito e sem cadastro, para criar figurinhas com as suas fotos e baixar pacotes prontos de arte original.</p>
</section>
<section>
  <h2>Nossas regras</h2>
  <ul class="notes">
    <li><strong>Suas fotos ficam com você.</strong> O criador roda inteiro no seu navegador; nenhuma foto é enviada para os nossos servidores. É uma escolha técnica e uma promessa pública.</li>
    <li><strong>Arte original, sempre.</strong> As figurinhas dos pacotes foram desenhadas para este site. Nada de personagem de desenho ou de jogo, marca famosa ou meme de pessoa real — além de ser o certo, é o que a lei de direitos autorais manda.</li>
    <li><strong>Formato de verdade.</strong> Figurinha estática de WhatsApp é WebP 512×512 com até 100 KB. Tudo aqui sai nesse formato — inclusive o que você cria.</li>
    <li><strong>Sem promessa falsa.</strong> Não existe “adicionar direto ao WhatsApp” pelo navegador; a gente explica o caminho real em vez de fingir um botão mágico.</li>
    <li><strong>Conteúdo para a família.</strong> Os pacotes são de bom dia, boa noite, parabéns, humor leve, carinho, animais e profissões — nada adulto, nada ofensivo.</li>
  </ul>
  <p>Hoje são <strong>{len(PACKS)} pacotes</strong> e <strong>{TOTAL_STICKERS} figurinhas</strong> prontas, mais o criador para você fazer as suas. Página verificada em {CHECKED}.</p>
</section>
""", breadcrumb_ld([(BRAND, "/"), ("Sobre", "/sobre/")]))

PAGES["privacidade/index.html"] = page(
    "Privacidade — Figurinhas",
    "Política de privacidade do Figurinhas: suas fotos nunca saem do seu aparelho, não há cadastro, e os downloads são arquivos comuns.",
    "/privacidade/", f"""
<section class="hero">
  <span class="kicker">Privacidade</span>
  <h1>Política de <span class="hl">privacidade</span></h1>
</section>
<section>
  <h2>O básico</h2>
  <ul class="notes">
    <li>O Figurinhas <strong>não tem cadastro</strong> e não pede nome, e-mail ou telefone.</li>
    <li><strong>Suas fotos nunca saem do seu aparelho.</strong> O criador de figurinhas processa tudo no seu navegador (recorte, texto, conversão e o arquivo .zip). Nós não recebemos, não vemos e não guardamos as suas imagens.</li>
    <li><strong>Rascunhos ficam só no seu navegador.</strong> As figurinhas que você monta são salvas como rascunho no armazenamento local do seu navegador (neste aparelho) para você continuar depois. Elas não são enviadas para nós, não têm relação com cadastro nenhum e você pode apagá-las no botão “Apagar rascunhos” do criador — ou limpando os dados do navegador.</li>
    <li>Os pacotes prontos são arquivos estáticos: baixar um pacote é como baixar uma imagem qualquer.</li>
    <li>Usamos estatísticas anônimas de visitas (quais páginas são abertas) para decidir quais pacotes criar.</li>
    <li>Quando os anúncios forem ativados, serão servidos pela rede de anúncios (Adsterra), que pode usar cookies próprios conforme a política dela. Os espaços de anúncio ficam vazios até lá.</li>
    <li>Links para outros sites (a nossa rede de sites gratuitos) levam a páginas com políticas próprias.</li>
  </ul>
  <p class="small">Página verificada em {CHECKED}.</p>
</section>
""", breadcrumb_ld([(BRAND, "/"), ("Privacidade", "/privacidade/")]))

PAGES["404.html"] = head(
    "Página não encontrada — Figurinhas",
    "Essa página não existe. Crie uma figurinha ou baixe um pacote pronto.",
    "/404.html", noindex=True) + f"""
<section class="hero">
  <span class="kicker">Erro 404</span>
  <h1>Essa figurinha não está <span class="hl">aqui</span></h1>
  <p class="lede">A página que você procura não existe — mas você pode criar a sua figurinha ou baixar um pacote pronto:</p>
  <p><a class="btn" href="/criar/">Criar figurinha</a> <a class="btn dark" href="/pacotes/">Ver pacotes</a></p>
</section>
""" + foot()


# ------------------------------------------------------------------ assets gerados
def find_raw(pack_slug, sslug):
    folder = os.path.join(ROOT, "art-raw", pack_slug)
    needle = f"-{sslug}-0-"
    for fn in sorted(os.listdir(folder)):
        if needle in fn and fn.endswith(".webp"):
            return os.path.join(folder, fn)
    raise FileNotFoundError(f"arte bruta não encontrada: {pack_slug}/{sslug}")


def build_stickers_and_zips():
    from PIL import Image
    for p in PACKS:
        outdir = os.path.join(ROOT, "figurinhas", p["slug"])
        os.makedirs(outdir, exist_ok=True)
        webps = []
        for sslug, alt, cap in p["stickers"]:
            dst = os.path.join(outdir, sslug + ".webp")
            n, q = to_sticker(find_raw(p["slug"], sslug), dst)
            assert n <= 100 * 1024, f"{dst} passou de 100 KB ({n})"
            webps.append((sslug, dst))
        # tray icon 96x96 PNG a partir da primeira figurinha
        first = Image.open(webps[0][1]).convert("RGBA").resize((96, 96), Image.LANCZOS)
        tray_buf = io.BytesIO()
        first.save(tray_buf, "PNG")
        dl = os.path.join(ROOT, "downloads")
        os.makedirs(dl, exist_ok=True)
        meta = json.dumps({"nome": p["name"], "autor": BRAND, "figurinhas": len(webps),
                           "criado_com": "Figurinhas — figurinhas para WhatsApp"},
                          ensure_ascii=False, indent=2).encode("utf-8")
        with zipfile.ZipFile(os.path.join(dl, p["slug"] + ".zip"), "w", zipfile.ZIP_DEFLATED) as z:
            for i, (sslug, path) in enumerate(webps, 1):
                z.write(path, f"{i:02d}.webp")
            z.writestr("tray.png", tray_buf.getvalue())
            z.writestr("pacote.json", meta)
    print(f"figurinhas + zips OK: {TOTAL_STICKERS} figurinhas, {len(PACKS)} pacotes")


def build_icons():
    # Master = icon-512.png, rendered from logo.svg (peeled-sticker mark in
    # #D500F9). All other sizes + favicon.ico derive from it so a rebuild
    # never regresses the logo. To change the mark: edit logo.svg, re-render
    # icon-512.png, rebuild.
    from PIL import Image, ImageDraw, ImageFont
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    master = Image.open(os.path.join(ROOT, "icon-512.png")).convert("RGBA")

    def icon(size):
        return master.resize((size, size), Image.LANCZOS)
    icon(192).save(os.path.join(ROOT, "icon-192.png"))
    icon(180).save(os.path.join(ROOT, "apple-touch-icon.png"))
    icon(48).save(os.path.join(ROOT, "favicon-48.png"))
    icon(32).save(os.path.join(ROOT, "favicon-32.png"))
    icon(16).save(os.path.join(ROOT, "favicon-16.png"))
    master.save(os.path.join(ROOT, "favicon.ico"), format="ICO",
                sizes=[(16, 16), (32, 32), (48, 48)])
    # og.png 1200x630 — new mark at left, wordmark + tagline at right
    og = Image.new("RGB", (1200, 630), (255, 255, 255))
    d = ImageDraw.Draw(og)
    d.rectangle([0, 0, 1200, 18], fill=(213, 0, 249))
    og.paste(icon(330), (70, 150), icon(330))
    f1 = ImageFont.truetype(font_path, 92)
    f2 = ImageFont.truetype(font_path, 38)
    d.text((460, 205), "Figurinhas", font=f1, fill=(34, 16, 42))
    d.text((460, 345), "Crie figurinhas para WhatsApp", font=f2, fill=(90, 77, 102))
    d.text((460, 405), "com suas fotos e baixe pacotes", font=f2, fill=(90, 77, 102))
    d.text((460, 465), "originais grátis", font=f2, fill=(90, 77, 102))
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    og.save(os.path.join(ROOT, "assets", "og.png"))
    print("ícones + og OK")


def write(path, content):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    build_stickers_and_zips()
    build_icons()
    for path, html in PAGES.items():
        write(path, html)
    # Sitemap derives from PAGES (18 Dec 2026: the hand-listed URLs dropped
    # the sem-borda guide on rebuild; new pages must enter automatically).
    urls = ["/" if p == "index.html" else "/" + p.replace("index.html", "")
            for p in PAGES if p != "404.html"]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{BASE}{u}</loc></url>" for u in urls]
    sm.append("</urlset>")
    write("sitemap.xml", "\n".join(sm) + "\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    write("site.webmanifest", json.dumps({
        "name": BRAND, "short_name": BRAND, "start_url": "/", "display": "standalone",
        "background_color": "#ffffff", "theme_color": ACCENT,
        "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, indent=1))
    write(INDEXNOW_KEY + ".txt", INDEXNOW_KEY + "\n")
    print(f"OK: {len(PAGES)} páginas · {len(PACKS)} pacotes · {TOTAL_STICKERS} figurinhas · sitemap {len(urls)} URLs")


if __name__ == "__main__":
    main()
