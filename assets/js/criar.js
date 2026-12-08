/* Figurinhas — criador de figurinhas 100% no navegador.
   Nenhuma foto é enviada para servidor: todo o processamento (recorte,
   fundo, texto, contorno, sombra, formas, remoção de fundo simples,
   conversão para WebP 512x512 até 100 KB e montagem do pacote .zip)
   acontece no aparelho de quem está usando. */
(function () {
  "use strict";
  var SIZE = 512;
  var MAX_BYTES = 100 * 1024; // limite real de figurinha estática do WhatsApp

  // pilhas de fontes do sistema (nenhuma fonte é baixada)
  var FONT_STACKS = {
    impacto: "'Arial Black', 'Arial Bold', Arial, sans-serif",
    redonda: "'Comic Sans MS', 'Comic Neue', 'Segoe UI', cursive",
    serifada: "Georgia, 'Times New Roman', serif",
    maquina: "'Courier New', Courier, monospace"
  };

  var state = {
    img: null,
    mode: "cover", // cover | contain | color | circle
    zoom: 1,
    ox: 0,
    oy: 0,
    color: "#D500F9",
    textTop: "",
    textBottom: "",
    // contorno + sombra do recorte
    outlineWidth: 0,
    outlineColor: "#ffffff",
    shadow: false,
    shadowOffset: 10,
    // forma (máscara) aplicada antes da exportação
    shape: "none", // none | circle | star | heart
    // remoção de fundo simples (croma a partir das bordas)
    removeBg: false,
    // figurinha só de texto
    textMode: false,
    stickerText: "",
    fontStyle: "impacto",
    textColor: "#ffffff",
    textOutlineColor: "#14100e",
    pack: [] // [{blob, url}]
  };

  function fitScale(img, mode) {
    var iw = img.naturalWidth || img.width;
    var ih = img.naturalHeight || img.height;
    if (mode === "contain" || mode === "color") {
      return Math.min(SIZE / iw, SIZE / ih);
    }
    return Math.max(SIZE / iw, SIZE / ih); // cover e circle preenchem o quadrado
  }

  function drawText(ctx, text, isTop) {
    if (!text) return;
    var size = 52;
    ctx.textAlign = "center";
    ctx.textBaseline = isTop ? "top" : "bottom";
    do {
      ctx.font = "900 " + size + "px 'Arial Black', Arial, sans-serif";
      size -= 4;
    } while (ctx.measureText(text).width > SIZE - 36 && size > 18);
    var y = isTop ? 16 : SIZE - 16;
    ctx.lineJoin = "round";
    ctx.miterLimit = 2;
    ctx.strokeStyle = "#14100e";
    ctx.lineWidth = Math.max(6, size / 5);
    ctx.strokeText(text, SIZE / 2, y);
    ctx.fillStyle = "#ffffff";
    ctx.fillText(text, SIZE / 2, y);
  }

  // ------------------------------------------------ remoção de fundo
  /* Remoção de fundo SIMPLES, 100% local: estima a cor do fundo pelas
     bordas da foto e apaga, por inundação a partir das bordas, os pixels
     parecidos com ela. Funciona bem com fundo liso (uma cor só, parede,
     céu). Fundo cheio de detalhes NÃO é removido direito — a interface
     diz isso com todas as letras. Nada aqui finge ser IA. */
  function removeBackground(img) {
    if (img._figSemFundo) return img._figSemFundo;
    var iw = img.naturalWidth || img.width;
    var ih = img.naturalHeight || img.height;
    var k = Math.min(1, 1024 / Math.max(iw, ih));
    var w = Math.max(1, Math.round(iw * k));
    var h = Math.max(1, Math.round(ih * k));
    var c = document.createElement("canvas");
    c.width = w; c.height = h;
    var ctx = c.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(img, 0, 0, w, h);
    var data;
    try { data = ctx.getImageData(0, 0, w, h); }
    catch (e) { return null; }
    var px = data.data;
    // cor média das quatro quinas (blocos 6x6)
    var br = 0, bg = 0, bb = 0, bn = 0;
    [[0, 0], [w - 6, 0], [0, h - 6], [w - 6, h - 6]].forEach(function (o) {
      for (var yy = 0; yy < 6; yy++) for (var xx = 0; xx < 6; xx++) {
        var i = ((o[1] + yy) * w + (o[0] + xx)) * 4;
        br += px[i]; bg += px[i + 1]; bb += px[i + 2]; bn++;
      }
    });
    br /= bn; bg /= bn; bb /= bn;
    function dist(i) {
      var dr = px[i] - br, dg = px[i + 1] - bg, db = px[i + 2] - bb;
      return Math.sqrt(dr * dr + dg * dg + db * db);
    }
    var TOL = 46;
    var fundo = new Uint8Array(w * h);
    var pilha = [];
    function empurra(x, y) {
      var p = y * w + x;
      if (fundo[p]) return;
      if (dist(p * 4) >= TOL) return;
      fundo[p] = 1; pilha.push(p);
    }
    for (var x = 0; x < w; x++) { empurra(x, 0); empurra(x, h - 1); }
    for (var y = 0; y < h; y++) { empurra(0, y); empurra(w - 1, y); }
    while (pilha.length) {
      var p = pilha.pop();
      var pxX = p % w, pxY = (p / w) | 0;
      if (pxX > 0) empurra(pxX - 1, pxY);
      if (pxX < w - 1) empurra(pxX + 1, pxY);
      if (pxY > 0) empurra(pxX, pxY - 1);
      if (pxY < h - 1) empurra(pxX, pxY + 1);
    }
    // aplica: fundo vira transparente; borda do assunto ganha um
    // desvanecimento leve para não serrilhar
    for (var p2 = 0; p2 < w * h; p2++) {
      var i2 = p2 * 4;
      if (fundo[p2]) { px[i2 + 3] = 0; continue; }
      var vizinhoFundo = (p2 % w > 0 && fundo[p2 - 1]) || (p2 % w < w - 1 && fundo[p2 + 1]) ||
        (p2 - w >= 0 && fundo[p2 - w]) || (p2 + w < w * h && fundo[p2 + w]);
      if (vizinhoFundo) {
        var d = dist(i2);
        if (d < TOL * 2.2) px[i2 + 3] = Math.min(px[i2 + 3], Math.round(255 * (d / (TOL * 2.2))));
      }
    }
    ctx.putImageData(data, 0, 0);
    img._figSemFundo = c;
    return c;
  }

  // ------------------------------------------------------- formas
  function shapePath(ctx, shape) {
    var c = SIZE / 2;
    ctx.beginPath();
    if (shape === "circle") {
      ctx.arc(c, c, SIZE / 2 - 6, 0, Math.PI * 2);
    } else if (shape === "star") {
      var R = SIZE / 2 - 8, r = R * 0.45;
      for (var i = 0; i < 10; i++) {
        var rad = i % 2 === 0 ? R : r;
        var a = -Math.PI / 2 + i * Math.PI / 5;
        var x = c + rad * Math.cos(a), yy = c + rad * Math.sin(a);
        if (i === 0) ctx.moveTo(x, yy); else ctx.lineTo(x, yy);
      }
      ctx.closePath();
    } else if (shape === "heart") {
      ctx.moveTo(c, SIZE - 42);
      ctx.bezierCurveTo(40, 320, 22, 190, 84, 112);
      ctx.bezierCurveTo(132, 50, 226, 52, c, 138);
      ctx.bezierCurveTo(286, 52, 380, 50, 428, 112);
      ctx.bezierCurveTo(490, 190, 472, 320, c, SIZE - 42);
      ctx.closePath();
    }
  }

  function applyShapeMask(layer, shape) {
    var ctx = layer.getContext("2d");
    ctx.save();
    ctx.globalCompositeOperation = "destination-in";
    shapePath(ctx, shape);
    ctx.fillStyle = "#000";
    ctx.fill();
    ctx.restore();
  }

  // ------------------------------------------- contorno + sombra
  /* Contorno de verdade (estilo figurinha recortada): desenha a
     silhueta da camada, tingida da cor escolhida, deslocada em todas
     as direções pela largura pedida — e a camada por cima. */
  function applyOutline(layer, width, color) {
    var sil = document.createElement("canvas");
    sil.width = SIZE; sil.height = SIZE;
    var sctx = sil.getContext("2d");
    sctx.drawImage(layer, 0, 0);
    sctx.globalCompositeOperation = "source-in";
    sctx.fillStyle = color;
    sctx.fillRect(0, 0, SIZE, SIZE);
    var out = document.createElement("canvas");
    out.width = SIZE; out.height = SIZE;
    var octx = out.getContext("2d");
    var steps = Math.max(10, width * 2);
    for (var i = 0; i < steps; i++) {
      var a = (Math.PI * 2 * i) / steps;
      octx.drawImage(sil, Math.cos(a) * width, Math.sin(a) * width);
    }
    octx.drawImage(layer, 0, 0);
    return out;
  }

  function finishLayer(ctx, layer, opts) {
    var final = layer;
    if (opts.outlineWidth && opts.outlineWidth > 0) {
      final = applyOutline(layer, opts.outlineWidth, opts.outlineColor || "#ffffff");
    }
    ctx.save();
    if (opts.shadow) {
      var off = opts.shadowOffset || 10;
      ctx.shadowColor = "rgba(20, 8, 24, 0.45)";
      ctx.shadowBlur = Math.max(6, off);
      ctx.shadowOffsetX = off;
      ctx.shadowOffsetY = off;
    }
    ctx.drawImage(final, 0, 0);
    ctx.restore();
  }

  // ------------------------------------------------- figurinha foto
  function drawSticker(canvas, img, opts) {
    opts = opts || {};
    var ctx = canvas.getContext("2d");
    canvas.width = SIZE;
    canvas.height = SIZE;
    ctx.clearRect(0, 0, SIZE, SIZE);
    if (!img) return;
    var src = img;
    if (opts.removeBg) {
      var semFundo = removeBackground(img);
      if (semFundo) src = semFundo;
    }
    var layer = document.createElement("canvas");
    layer.width = SIZE; layer.height = SIZE;
    var lctx = layer.getContext("2d");
    var iw = src.naturalWidth || src.width;
    var ih = src.naturalHeight || src.height;
    var scale = fitScale(src, opts.mode) * (opts.zoom || 1);
    var dw = iw * scale;
    var dh = ih * scale;
    var x = (SIZE - dw) / 2 + (opts.ox || 0);
    var y = (SIZE - dh) / 2 + (opts.oy || 0);
    if (opts.mode === "color") {
      lctx.fillStyle = opts.color || "#ffffff";
      lctx.fillRect(0, 0, SIZE, SIZE);
    }
    lctx.save();
    if (opts.mode === "circle") {
      lctx.beginPath();
      lctx.arc(SIZE / 2, SIZE / 2, SIZE / 2 - 4, 0, Math.PI * 2);
      lctx.clip();
    }
    lctx.drawImage(src, x, y, dw, dh);
    lctx.restore();
    if (opts.shape && opts.shape !== "none") applyShapeMask(layer, opts.shape);
    finishLayer(ctx, layer, opts);
    drawText(ctx, (opts.textTop || "").toUpperCase(), true);
    drawText(ctx, (opts.textBottom || "").toUpperCase(), false);
  }

  // ------------------------------------------------- figurinha texto
  function drawTextSticker(canvas, opts) {
    opts = opts || {};
    var ctx = canvas.getContext("2d");
    canvas.width = SIZE;
    canvas.height = SIZE;
    ctx.clearRect(0, 0, SIZE, SIZE);
    var text = (opts.stickerText || "").trim();
    if (!text) return;
    var layer = document.createElement("canvas");
    layer.width = SIZE; layer.height = SIZE;
    var lctx = layer.getContext("2d");
    var stack = FONT_STACKS[opts.fontStyle] || FONT_STACKS.impacto;
    var words = text.toUpperCase().split(/\s+/);
    var size = 118;
    var lines = [];
    while (size > 20) {
      lctx.font = "900 " + size + "px " + stack;
      lines = [];
      var cur = "";
      var ok = true;
      for (var i = 0; i < words.length; i++) {
        var tentativa = cur ? cur + " " + words[i] : words[i];
        if (lctx.measureText(tentativa).width <= SIZE - 72 || !cur) {
          if (lctx.measureText(tentativa).width > SIZE - 40 && cur) { ok = false; break; }
          cur = tentativa;
        } else {
          lines.push(cur); cur = words[i];
        }
      }
      if (ok) {
        if (cur) lines.push(cur);
        if (lines.length * size * 1.18 <= SIZE - 72) break;
      }
      size -= 6;
    }
    if (!lines.length) lines = [text.toUpperCase()];
    lctx.font = "900 " + size + "px " + stack;
    lctx.textAlign = "center";
    lctx.textBaseline = "middle";
    lctx.lineJoin = "round";
    lctx.miterLimit = 2;
    var lh = size * 1.18;
    var y0 = SIZE / 2 - ((lines.length - 1) * lh) / 2;
    lctx.strokeStyle = opts.textOutlineColor || "#14100e";
    lctx.lineWidth = Math.max(8, size / 5);
    lctx.fillStyle = opts.textColor || "#ffffff";
    lines.forEach(function (line, idx) {
      lctx.strokeText(line, SIZE / 2, y0 + idx * lh);
      lctx.fillText(line, SIZE / 2, y0 + idx * lh);
    });
    if (opts.shape && opts.shape !== "none") applyShapeMask(layer, opts.shape);
    finishLayer(ctx, layer, opts);
  }

  function canvasToWebp(canvas, maxBytes) {
    var qualities = [0.92, 0.85, 0.78, 0.7, 0.62, 0.54, 0.46, 0.38];
    function attempt(i) {
      return new Promise(function (resolve) {
        canvas.toBlob(function (blob) {
          if (blob && (blob.size <= maxBytes || i === qualities.length - 1)) {
            resolve(blob);
          } else {
            resolve(attempt(i + 1));
          }
        }, "image/webp", qualities[i]);
      });
    }
    return attempt(0);
  }

  function download(blob, filename) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () {
      URL.revokeObjectURL(a.href);
      a.remove();
    }, 4000);
  }

  function slug(s) {
    return (s || "meu-pacote").toLowerCase().normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "") || "meu-pacote";
  }

  // ---------------------------------------------------------- interface
  function init() {
    var canvas = document.getElementById("palco");
    if (!canvas) return;
    var fileInput = document.getElementById("foto");
    var drop = document.getElementById("soltar");
    var empty = document.getElementById("palco-vazio");
    var zoom = document.getElementById("zoom");
    var colorInput = document.getElementById("cor-fundo");
    var packList = document.getElementById("pacote-lista");
    var packCount = document.getElementById("pacote-contagem");
    var status = document.getElementById("status");

    function redraw() {
      if (state.textMode) drawTextSticker(canvas, state);
      else drawSticker(canvas, state.img, state);
      if (empty) empty.style.display = (state.img || state.textMode) ? "none" : "flex";
    }
    function setStatus(msg) { if (status) status.textContent = msg; }
    function hasContent() {
      return state.textMode ? state.stickerText.trim().length > 0 : !!state.img;
    }

    function loadFile(file) {
      if (!file || !/^image\//.test(file.type)) {
        setStatus("Escolha um arquivo de imagem (foto, PNG, JPG…).");
        return;
      }
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () {
        state.img = img;
        state.zoom = 1;
        state.ox = 0;
        state.oy = 0;
        if (zoom) zoom.value = 1;
        if (state.textMode) {
          state.textMode = false;
          var mt = document.getElementById("modo-texto");
          if (mt) mt.checked = false;
          var tw = document.getElementById("texto-fig-wrap");
          if (tw) tw.style.display = "none";
        }
        redraw();
        setStatus("Foto carregada. Ajuste o enquadramento, o fundo e o texto — depois adicione ao pacote.");
      };
      img.onerror = function () { setStatus("Não consegui abrir essa imagem. Tente outra."); };
      img.src = url;
    }

    if (fileInput) fileInput.addEventListener("change", function () { loadFile(fileInput.files[0]); });
    if (drop) {
      ["dragover", "dragenter"].forEach(function (ev) {
        drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add("sobre"); });
      });
      ["dragleave", "drop"].forEach(function (ev) {
        drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.remove("sobre"); });
      });
      drop.addEventListener("drop", function (e) {
        loadFile(e.dataTransfer.files && e.dataTransfer.files[0]);
      });
      drop.addEventListener("click", function () { if (fileInput) fileInput.click(); });
      drop.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); if (fileInput) fileInput.click(); }
      });
    }
    document.addEventListener("paste", function (e) {
      var item = e.clipboardData && e.clipboardData.files && e.clipboardData.files[0];
      if (item) loadFile(item);
    });

    document.querySelectorAll("[data-modo]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.mode = btn.getAttribute("data-modo");
        document.querySelectorAll("[data-modo]").forEach(function (b) {
          b.classList.toggle("ativo", b === btn);
        });
        var corWrap = document.getElementById("cor-wrap");
        if (corWrap) corWrap.style.display = state.mode === "color" ? "flex" : "none";
        redraw();
      });
    });
    if (zoom) zoom.addEventListener("input", function () { state.zoom = parseFloat(zoom.value); redraw(); });
    if (colorInput) colorInput.addEventListener("input", function () { state.color = colorInput.value; redraw(); });
    var tTop = document.getElementById("texto-cima");
    var tBottom = document.getElementById("texto-baixo");
    if (tTop) tTop.addEventListener("input", function () { state.textTop = tTop.value; redraw(); });
    if (tBottom) tBottom.addEventListener("input", function () { state.textBottom = tBottom.value; redraw(); });

    // forma (máscara): quadrada, círculo, estrela ou coração
    document.querySelectorAll("[data-forma]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.shape = btn.getAttribute("data-forma");
        document.querySelectorAll("[data-forma]").forEach(function (b) {
          b.classList.toggle("ativo", b === btn);
        });
        redraw();
        persistDrafts();
      });
    });

    // contorno + sombra
    var outW = document.getElementById("contorno-largura");
    var outC = document.getElementById("contorno-cor");
    var shT = document.getElementById("sombra");
    var shD = document.getElementById("sombra-dist");
    if (outW) outW.addEventListener("input", function () { state.outlineWidth = parseInt(outW.value, 10) || 0; redraw(); persistDrafts(); });
    if (outC) outC.addEventListener("input", function () { state.outlineColor = outC.value; redraw(); persistDrafts(); });
    if (shT) shT.addEventListener("change", function () { state.shadow = shT.checked; redraw(); persistDrafts(); });
    if (shD) shD.addEventListener("input", function () { state.shadowOffset = parseInt(shD.value, 10) || 10; redraw(); persistDrafts(); });

    // remoção de fundo simples
    var rbT = document.getElementById("remover-fundo");
    if (rbT) rbT.addEventListener("change", function () {
      state.removeBg = rbT.checked;
      redraw();
      persistDrafts();
      if (state.removeBg) {
        setStatus("Fundo removido do jeito simples: apaguei a cor das bordas da foto. Funciona melhor com fundo liso — se a foto tem fundo cheio de detalhes, o recorte pode ficar falhado.");
      }
    });

    // figurinha só de texto
    var mtT = document.getElementById("modo-texto");
    var tfT = document.getElementById("texto-fig");
    var ftS = document.getElementById("fonte-texto");
    var tcI = document.getElementById("cor-texto");
    var tocI = document.getElementById("cor-contorno-texto");
    if (mtT) mtT.addEventListener("change", function () {
      state.textMode = mtT.checked;
      var tw = document.getElementById("texto-fig-wrap");
      if (tw) tw.style.display = state.textMode ? "flex" : "none";
      redraw();
      persistDrafts();
      if (state.textMode) setStatus("Modo só de texto: escreva a frase, escolha a fonte e as cores — a figurinha sai no formato certo do WhatsApp.");
    });
    if (tfT) tfT.addEventListener("input", function () { state.stickerText = tfT.value; redraw(); persistDrafts(); });
    if (ftS) ftS.addEventListener("change", function () { state.fontStyle = ftS.value; redraw(); persistDrafts(); });
    if (tcI) tcI.addEventListener("input", function () { state.textColor = tcI.value; redraw(); persistDrafts(); });
    if (tocI) tocI.addEventListener("input", function () { state.textOutlineColor = tocI.value; redraw(); persistDrafts(); });

    // arrastar para reposicionar
    var dragging = null;
    canvas.addEventListener("pointerdown", function (e) {
      if (!state.img || state.textMode) return;
      dragging = { x: e.clientX, y: e.clientY, ox: state.ox, oy: state.oy };
      canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener("pointermove", function (e) {
      if (!dragging) return;
      var rect = canvas.getBoundingClientRect();
      var k = SIZE / rect.width;
      state.ox = dragging.ox + (e.clientX - dragging.x) * k;
      state.oy = dragging.oy + (e.clientY - dragging.y) * k;
      redraw();
    });
    ["pointerup", "pointercancel"].forEach(function (ev) {
      canvas.addEventListener(ev, function () { dragging = null; });
    });

    // ---------------------------------------------- rascunhos neste aparelho
    var draftsBox = document.getElementById("rascunhos");
    var draftsInfo = document.getElementById("rascunhos-info");
    var saveTimer = null;
    var draftsReady = false; // só persiste depois da tentativa de restauração

    function currentControls() {
      return {
        outlineWidth: state.outlineWidth,
        outlineColor: state.outlineColor,
        shadow: state.shadow,
        shadowOffset: state.shadowOffset,
        shape: state.shape,
        removeBg: state.removeBg,
        textMode: state.textMode,
        stickerText: state.stickerText,
        fontStyle: state.fontStyle,
        textColor: state.textColor,
        textOutlineColor: state.textOutlineColor,
        mode: state.mode,
        color: state.color,
        textTop: state.textTop,
        textBottom: state.textBottom
      };
    }

    function applyControls(c) {
      if (!c) return; // rascunho antigo, sem controles salvos: usa os padrões
      if (typeof c.outlineWidth === "number") state.outlineWidth = c.outlineWidth;
      if (c.outlineColor) state.outlineColor = c.outlineColor;
      if (typeof c.shadow === "boolean") state.shadow = c.shadow;
      if (typeof c.shadowOffset === "number") state.shadowOffset = c.shadowOffset;
      if (c.shape) state.shape = c.shape;
      if (typeof c.removeBg === "boolean") state.removeBg = c.removeBg;
      if (typeof c.textMode === "boolean") state.textMode = c.textMode;
      if (typeof c.stickerText === "string") state.stickerText = c.stickerText;
      if (c.fontStyle) state.fontStyle = c.fontStyle;
      if (c.textColor) state.textColor = c.textColor;
      if (c.textOutlineColor) state.textOutlineColor = c.textOutlineColor;
      if (c.mode) state.mode = c.mode;
      if (c.color) state.color = c.color;
      if (typeof c.textTop === "string") state.textTop = c.textTop;
      if (typeof c.textBottom === "string") state.textBottom = c.textBottom;
      // reflete nos campos da página
      if (outW) outW.value = state.outlineWidth;
      if (outC) outC.value = state.outlineColor;
      if (shT) shT.checked = state.shadow;
      if (shD) shD.value = state.shadowOffset;
      if (rbT) rbT.checked = state.removeBg;
      if (mtT) mtT.checked = state.textMode;
      if (tfT) tfT.value = state.stickerText;
      if (ftS) ftS.value = state.fontStyle;
      if (tcI) tcI.value = state.textColor;
      if (tocI) tocI.value = state.textOutlineColor;
      if (colorInput) colorInput.value = state.color;
      if (tTop) tTop.value = state.textTop;
      if (tBottom) tBottom.value = state.textBottom;
      var tw = document.getElementById("texto-fig-wrap");
      if (tw) tw.style.display = state.textMode ? "flex" : "none";
      var corWrap = document.getElementById("cor-wrap");
      if (corWrap) corWrap.style.display = state.mode === "color" ? "flex" : "none";
      document.querySelectorAll("[data-forma]").forEach(function (b) {
        b.classList.toggle("ativo", b.getAttribute("data-forma") === state.shape);
      });
      document.querySelectorAll("[data-modo]").forEach(function (b) {
        b.classList.toggle("ativo", b.getAttribute("data-modo") === state.mode);
      });
    }

    function renderDrafts() {
      if (!draftsBox) return;
      if (state.pack.length === 0) { draftsBox.hidden = true; return; }
      draftsBox.hidden = false;
      if (draftsInfo) {
        draftsInfo.textContent = "Você tem " + state.pack.length +
          (state.pack.length === 1 ? " figurinha salva" : " figurinhas salvas") +
          " neste aparelho. Pode fechar a página e voltar depois: ao reabrir o criador, " +
          "elas estarão aqui para você terminar o pacote. Nada foi enviado para servidor nenhum.";
      }
    }

    function persistDrafts() {
      if (!draftsReady) return;
      if (!window.FigDrafts || !window.FigDrafts.supported()) return;
      clearTimeout(saveTimer);
      saveTimer = setTimeout(function () {
        var nameEl = document.getElementById("nome-pacote");
        var authorEl = document.getElementById("autor-pacote");
        var meta = {
          nome: nameEl ? nameEl.value.trim() : "",
          autor: authorEl ? authorEl.value.trim() : "",
          controles: currentControls()
        };
        if (state.pack.length === 0) { window.FigDrafts.clear(); return; }
        window.FigDrafts.save(state.pack, meta).catch(function () { /* sem rascunho, sem problema */ });
      }, 250);
    }

    function restoreDrafts() {
      if (!window.FigDrafts || !window.FigDrafts.supported()) { draftsReady = true; return; }
      window.FigDrafts.load().then(function (rec) {
        draftsReady = true;
        if (!rec || !rec.items || rec.items.length === 0) return;
        rec.items.forEach(function (item) {
          state.pack.push({ blob: item.blob, url: URL.createObjectURL(item.blob) });
        });
        var nameEl = document.getElementById("nome-pacote");
        var authorEl = document.getElementById("autor-pacote");
        if (nameEl && rec.nome) nameEl.value = rec.nome;
        if (authorEl && rec.autor) authorEl.value = rec.autor;
        applyControls(rec.controles);
        renderPack();
        redraw();
        setStatus("Rascunhos restaurados: " + rec.items.length +
          (rec.items.length === 1 ? " figurinha salva" : " figurinhas salvas") +
          " neste aparelho. Continue montando o seu pacote.");
      }).catch(function () { draftsReady = true; });
    }

    var clearDraftsBtn = document.getElementById("apagar-rascunhos");
    if (clearDraftsBtn) clearDraftsBtn.addEventListener("click", function () {
      state.pack.forEach(function (item) { URL.revokeObjectURL(item.url); });
      state.pack = [];
      if (window.FigDrafts) window.FigDrafts.clear();
      renderPack();
      setStatus("Rascunhos apagados deste aparelho. Seu pacote ficou vazio — crie uma figurinha para começar outro.");
    });

    function renderPack() {
      if (!packList) return;
      packList.innerHTML = "";
      state.pack.forEach(function (item, i) {
        var fig = document.createElement("figure");
        fig.className = "pack-item";
        var im = document.createElement("img");
        im.src = item.url;
        im.alt = "Figurinha " + (i + 1) + " do seu pacote";
        var btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = "Remover";
        btn.addEventListener("click", function () {
          URL.revokeObjectURL(item.url);
          state.pack.splice(i, 1);
          renderPack();
        });
        fig.appendChild(im);
        fig.appendChild(btn);
        packList.appendChild(fig);
      });
      if (packCount) {
        packCount.textContent = state.pack.length === 0
          ? "Seu pacote está vazio — crie a primeira figurinha."
          : "Seu pacote tem " + state.pack.length +
            (state.pack.length === 1 ? " figurinha" : " figurinhas") +
            ". O WhatsApp aceita pacotes com 3 a 30 figurinhas.";
      }
      var dl = document.getElementById("baixar-pacote");
      if (dl) dl.disabled = state.pack.length === 0;
      renderDrafts();
      persistDrafts();
    }

    var addBtn = document.getElementById("adicionar");
    if (addBtn) addBtn.addEventListener("click", function () {
      if (!hasContent()) {
        setStatus(state.textMode ? "Primeiro escreva o texto da figurinha." : "Primeiro escolha uma foto.");
        return;
      }
      canvasToWebp(canvas, MAX_BYTES).then(function (blob) {
        if (blob.size > MAX_BYTES) {
          setStatus("Essa imagem é muito detalhada e passou de 100 KB mesmo comprimida. Tente aproximar menos ou usar o modo círculo.");
          return;
        }
        state.pack.push({ blob: blob, url: URL.createObjectURL(blob) });
        renderPack();
        setStatus("Figurinha adicionada ao pacote (" + blob.size.toLocaleString("pt-BR") + " bytes, dentro do limite de 100 KB).");
      });
    });

    var singleBtn = document.getElementById("baixar-uma");
    if (singleBtn) singleBtn.addEventListener("click", function () {
      if (!hasContent()) {
        setStatus(state.textMode ? "Primeiro escreva o texto da figurinha." : "Primeiro escolha uma foto.");
        return;
      }
      canvasToWebp(canvas, MAX_BYTES).then(function (blob) {
        download(blob, "figurinha.webp");
        setStatus("Figurinha baixada: figurinha.webp (512×512, " + blob.size.toLocaleString("pt-BR") + " bytes).");
      });
    });

    var packBtn = document.getElementById("baixar-pacote");
    if (packBtn) packBtn.addEventListener("click", function () {
      if (state.pack.length === 0) return;
      var nameEl = document.getElementById("nome-pacote");
      var authorEl = document.getElementById("autor-pacote");
      var packName = (nameEl && nameEl.value.trim()) || "Meu pacote de figurinhas";
      var author = (authorEl && authorEl.value.trim()) || "Figurinhas";
      setStatus("Montando o pacote…");
      var files = [];
      var chain = Promise.resolve();
      state.pack.forEach(function (item, i) {
        chain = chain.then(function () {
          return item.blob.arrayBuffer().then(function (buf) {
            files.push({
              name: String(i + 1).padStart(2, "0") + ".webp",
              data: new Uint8Array(buf)
            });
          });
        });
      });
      chain.then(function () {
        // ícone da bandeja: primeira figurinha em 96×96 PNG
        var first = new Image();
        first.onload = function () {
          var tc = document.createElement("canvas");
          tc.width = 96; tc.height = 96;
          tc.getContext("2d").drawImage(first, 0, 0, 96, 96);
          tc.toBlob(function (png) {
            png.arrayBuffer().then(function (buf) {
              files.push({ name: "tray.png", data: new Uint8Array(buf) });
              var meta = new TextEncoder().encode(JSON.stringify({
                nome: packName, autor: author, figurinhas: state.pack.length,
                criado_com: "Figurinhas — criar figurinhas para WhatsApp"
              }, null, 2));
              files.push({ name: "pacote.json", data: meta });
              var zip = window.FigZip.makeZip(files);
              download(zip, slug(packName) + ".zip");
              setStatus("Pacote baixado! Agora veja o passo a passo para adicionar ao WhatsApp (link abaixo do botão).");
            });
          }, "image/png");
        };
        first.src = state.pack[0].url;
      });
    });

    ["nome-pacote", "autor-pacote"].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.addEventListener("input", persistDrafts);
    });

    redraw();
    renderPack();
    restoreDrafts();
  }

  window.FigMaker = {
    drawSticker: drawSticker,
    drawTextSticker: drawTextSticker,
    removeBackground: removeBackground,
    canvasToWebp: canvasToWebp,
    FONT_STACKS: FONT_STACKS,
    MAX_BYTES: MAX_BYTES,
    SIZE: SIZE,
    state: state
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else { init(); }
})();
