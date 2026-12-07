/* Figurinhas — carregador de anúncios (padrão da frota).
   A estrutura de espaços já está nas páginas (page-top = topo,
   page-mid = abaixo do criador na página inicial / abaixo do conteúdo
   principal nas páginas de pacote e no passo a passo, page-bottom =
   rodapé). Nenhum espaço fica dentro do fluxo do criador nem cobre
   conteúdo. O registro no Adsterra é uma etapa de console ainda
   pendente — até os códigos serem ligados aqui, os espaços vazios
   se removem sozinhos e nada aparece.
   SEM popunder, SEM social bar (regra da frota para sites novos).
   SEM Smartlink: nenhuma URL de Smartlink existe neste repositório —
   ela só entra quando o registro no Adsterra for feito (ver
   CHAIN_OWED.md, item 6). */
window.ADS_CONFIG = {
  slots: {
    "page-top": "",
    "page-mid": "",
    "page-bottom": ""
  }
};
(function () {
  var cfg = window.ADS_CONFIG || { slots: {} };
  function fill(slot) {
    var code = cfg.slots[slot.getAttribute("data-slot")];
    if (!code) return false;
    var label = document.createElement("div");
    label.className = "ad-label";
    label.textContent = "Publicidade";
    slot.appendChild(label);
    var box = document.createElement("div");
    box.innerHTML = code;
    slot.appendChild(box);
    box.querySelectorAll("script").forEach(function (old) {
      var s = document.createElement("script");
      for (var i = 0; i < old.attributes.length; i++) {
        s.setAttribute(old.attributes[i].name, old.attributes[i].value);
      }
      s.textContent = old.textContent;
      old.replaceWith(s);
    });
    slot.classList.add("filled");
    return true;
  }
  function run() {
    document.querySelectorAll(".ad-slot[data-slot]").forEach(function (slot) {
      if (!fill(slot)) {
        setTimeout(function () { slot.remove(); }, 4500);
      }
    });
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else { run(); }
})();
