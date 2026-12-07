/* Figurinhas — criador de figurinhas 100% no navegador.
   Nenhuma foto é enviada para servidor: todo o processamento (recorte,
   fundo, texto, conversão para WebP 512x512 até 100 KB e montagem do
   pacote .zip) acontece no aparelho de quem está usando. */
(function () {
  "use strict";
  var SIZE = 512;
  var MAX_BYTES = 100 * 1024; // limite real de figurinha estática do WhatsApp

  var state = {
    img: null,
    mode: "cover", // cover | contain | color | circle
    zoom: 1,
    ox: 0,
    oy: 0,
    color: "#D500F9",
    textTop: "",
    textBottom: "",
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

  function drawSticker(canvas, img, opts) {
    var ctx = canvas.getContext("2d");
    canvas.width = SIZE;
    canvas.height = SIZE;
    ctx.clearRect(0, 0, SIZE, SIZE);
    if (!img) return;
    var iw = img.naturalWidth || img.width;
    var ih = img.naturalHeight || img.height;
    var scale = fitScale(img, opts.mode) * (opts.zoom || 1);
    var dw = iw * scale;
    var dh = ih * scale;
    var x = (SIZE - dw) / 2 + (opts.ox || 0);
    var y = (SIZE - dh) / 2 + (opts.oy || 0);
    ctx.save();
    if (opts.mode === "color") {
      ctx.fillStyle = opts.color || "#ffffff";
      ctx.fillRect(0, 0, SIZE, SIZE);
    }
    if (opts.mode === "circle") {
      ctx.beginPath();
      ctx.arc(SIZE / 2, SIZE / 2, SIZE / 2 - 4, 0, Math.PI * 2);
      ctx.clip();
    }
    ctx.drawImage(img, x, y, dw, dh);
    ctx.restore();
    drawText(ctx, (opts.textTop || "").toUpperCase(), true);
    drawText(ctx, (opts.textBottom || "").toUpperCase(), false);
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
      drawSticker(canvas, state.img, state);
      if (empty) empty.style.display = state.img ? "none" : "flex";
    }
    function setStatus(msg) { if (status) status.textContent = msg; }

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

    // arrastar para reposicionar
    var dragging = null;
    canvas.addEventListener("pointerdown", function (e) {
      if (!state.img) return;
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
          autor: authorEl ? authorEl.value.trim() : ""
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
        renderPack();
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
      if (!state.img) { setStatus("Primeiro escolha uma foto."); return; }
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
      if (!state.img) { setStatus("Primeiro escolha uma foto."); return; }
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
    canvasToWebp: canvasToWebp,
    MAX_BYTES: MAX_BYTES,
    SIZE: SIZE,
    state: state
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else { init(); }
})();
