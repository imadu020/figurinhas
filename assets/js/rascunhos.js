/* Figurinhas — rascunhos salvos NESTE APARELHO (IndexedDB do navegador).
   As figurinhas que a pessoa monta ficam guardadas só no navegador dela,
   para ela sair e voltar depois e terminar o pacote. Nada é enviado para
   servidor nenhum: é o mesmo princípio do criador (tudo local), só que
   persistente entre visitas. Os dados saem daqui apenas se a pessoa
   baixar o pacote ou apagar os rascunhos. */
(function (global) {
  "use strict";
  var DB_NAME = "figurinhas";
  var DB_VERSION = 1;
  var STORE = "rascunhos";
  var KEY = "pacote-atual";

  function supported() {
    try { return typeof indexedDB !== "undefined" && !!indexedDB; }
    catch (e) { return false; }
  }

  function openDb() {
    return new Promise(function (resolve, reject) {
      if (!supported()) { reject(new Error("IndexedDB indisponível")); return; }
      var req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = function () {
        if (!req.result.objectStoreNames.contains(STORE)) {
          req.result.createObjectStore(STORE);
        }
      };
      req.onsuccess = function () { resolve(req.result); };
      req.onerror = function () { reject(req.error); };
    });
  }

  function tx(mode, fn) {
    return openDb().then(function (db) {
      return new Promise(function (resolve, reject) {
        var t = db.transaction(STORE, mode);
        var store = t.objectStore(STORE);
        var out;
        try { out = fn(store); } catch (e) { reject(e); return; }
        t.oncomplete = function () { db.close(); resolve(out && out._value); };
        t.onerror = function () { db.close(); reject(t.error); };
        t.onabort = function () { db.close(); reject(t.error || new Error("transação abortada")); };
      });
    });
  }

  function requestValue(req) {
    // embrulha um IDBRequest para capturarmos o resultado no oncomplete da tx
    var holder = { _value: undefined };
    req.onsuccess = function () { holder._value = req.result; };
    return holder;
  }

  /* items: [{blob}] -> guarda {items:[{type, data:ArrayBuffer}], nome, autor, salvoEm} */
  function save(items, meta) {
    meta = meta || {};
    var chain = Promise.resolve([]);
    (items || []).forEach(function (item) {
      chain = chain.then(function (arr) {
        return item.blob.arrayBuffer().then(function (buf) {
          arr.push({ type: item.blob.type || "image/webp", data: buf });
          return arr;
        });
      });
    });
    return chain.then(function (arr) {
      var rec = {
        items: arr,
        nome: meta.nome || "",
        autor: meta.autor || "",
        controles: meta.controles || null,
        salvoEm: Date.now()
      };
      return tx("readwrite", function (store) { store.put(rec, KEY); })
        .then(function () { return rec; });
    });
  }

  /* -> {items: [{blob}], nome, autor, salvoEm} | null */
  function load() {
    if (!supported()) return Promise.resolve(null);
    return tx("readonly", function (store) { return requestValue(store.get(KEY)); })
      .then(function (rec) {
        if (!rec || !rec.items) return null;
        return {
          items: rec.items.map(function (it) {
            return { blob: new Blob([it.data], { type: it.type || "image/webp" }) };
          }),
          nome: rec.nome || "",
          autor: rec.autor || "",
          controles: rec.controles || null,
          salvoEm: rec.salvoEm || 0
        };
      })
      .catch(function () { return null; });
  }

  function clear() {
    if (!supported()) return Promise.resolve();
    return tx("readwrite", function (store) { store.delete(KEY); })
      .catch(function () { /* rascunho é conveniência; falhar em silêncio */ });
  }

  global.FigDrafts = { save: save, load: load, clear: clear, supported: supported };
})(typeof window !== "undefined" ? window : globalThis);
