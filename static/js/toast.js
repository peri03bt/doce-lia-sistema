/* toast.js · o aviso que flutua no canto da tela e some sozinho (Design System da Doce Lia)
   O visual mora no ds.css (.toast); aqui só o comportamento. Veja tudo funcionando em /design-system/.

   No JavaScript:
     toast.sucesso("Encomenda recebida!")
     toast.erro("Não deu para salvar.")
     toast.aviso("Confira a data de entrega.")
     toast.info("A Dona Lia confirma pelo WhatsApp.")
     toast.sucesso("Salvo", { duracao: 8000, titulo: "Pronto", fixo: true })
       duracao: milissegundos até sumir (0 = só fecha no ×) · fixo: true = só fecha no × · titulo: troca o título padrão
   No Django: messages.success(request, "...") vira toast sozinho, no site e no admin (o template entrega, este arquivo mostra).
   Regra do sistema: toda mensagem para o usuário sai por django.contrib.messages; nada de aviso escrito direto no template.

   Comportamento: no máximo 5 empilhados; mensagem repetida ganha contador (×2) em vez de duplicar;
   o mouse em cima pausa o tempo; a mensagem entra como texto, nunca como HTML. */
(function () {
  const MAX_VISIVEIS = 5;
  const DURACAO_PADRAO = 4000;
  const SAIDA_MS = 220;
  const SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';

  const TIPOS = {
    sucesso: { titulo: "Tudo certo", icone: '<polyline points="20 6 9 17 4 12"/>', papel: "status" },
    erro: { titulo: "Algo deu errado", icone: '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>', papel: "alert" },
    aviso: { titulo: "Atenção", icone: '<line x1="12" y1="5" x2="12" y2="13"/><line x1="12" y1="19" x2="12.01" y2="19"/>', papel: "alert" },
    info: { titulo: "Para você saber", icone: '<line x1="12" y1="11" x2="12" y2="19"/><line x1="12" y1="5" x2="12.01" y2="5"/>', papel: "status" },
  };

  function pilha() {
    let el = document.querySelector(".toast-pilha");
    if (!el) {
      el = document.createElement("div");
      el.className = "toast-pilha";
      document.body.appendChild(el);
    }
    return el;
  }

  function agendar(el, ms) {
    clearTimeout(el._timer);
    el._restante = ms;
    el._inicio = Date.now();
    el._timer = setTimeout(function () { fechar(el); }, ms);
  }

  function repetir(el) {
    const n = Number(el.dataset.contagem) + 1;
    el.dataset.contagem = n;
    const chip = el.querySelector(".toast__contagem");
    chip.hidden = false;
    chip.textContent = "×" + n;
    if (el._duracao) {
      const barra = el.querySelector(".toast__progresso");
      barra.style.animation = "none";
      void barra.offsetWidth; // reflow: reinicia a animação da barra
      barra.style.animation = "";
      agendar(el, el._duracao);
    }
  }

  function fechar(el) {
    if (!el || el.classList.contains("saindo")) return;
    clearTimeout(el._timer);
    el.classList.add("saindo");
    el.classList.remove("mostrar");
    setTimeout(function () { el.remove(); }, SAIDA_MS);
  }

  function mostrar(tipo, mensagem, opcoes) {
    const cfg = Object.assign({ duracao: DURACAO_PADRAO, fixo: false, titulo: null }, opcoes);
    if (!TIPOS[tipo]) tipo = "info";
    const texto = String(mensagem == null ? "" : mensagem);
    const lugar = pilha();

    const igual = Array.from(lugar.querySelectorAll(".toast:not(.saindo)")).find(function (el) {
      return el.dataset.tipo === tipo && el.dataset.texto === texto;
    });
    if (igual) { repetir(igual); return igual; }

    const abertos = lugar.querySelectorAll(".toast:not(.saindo)");
    if (abertos.length >= MAX_VISIVEIS) fechar(abertos[0]);

    const el = document.createElement("div");
    el.className = "toast toast--" + tipo;
    el.dataset.tipo = tipo;
    el.dataset.texto = texto;
    el.dataset.contagem = 1;
    el.setAttribute("role", TIPOS[tipo].papel);
    el.innerHTML =
      '<div class="toast__icone">' + SVG + TIPOS[tipo].icone + "</svg></div>" +
      '<div class="toast__corpo"><div class="toast__topo"><span class="toast__titulo"></span><span class="toast__contagem" hidden></span></div>' +
      '<div class="toast__mensagem"></div></div>' +
      '<button type="button" class="toast__fechar" aria-label="Fechar aviso">&times;</button>';
    el.querySelector(".toast__titulo").textContent = cfg.titulo || TIPOS[tipo].titulo;
    el.querySelector(".toast__mensagem").textContent = texto;
    el.querySelector(".toast__fechar").addEventListener("click", function () { fechar(el); });

    if (cfg.duracao > 0 && !cfg.fixo) {
      el.insertAdjacentHTML("beforeend", '<div class="toast__trilho"><div class="toast__progresso"></div></div>');
      el.style.setProperty("--toast-duracao", cfg.duracao + "ms");
      el._duracao = cfg.duracao;
      el.addEventListener("mouseenter", function () {
        clearTimeout(el._timer);
        el._restante -= Date.now() - el._inicio;
        el.classList.add("pausado");
      });
      el.addEventListener("mouseleave", function () {
        el.classList.remove("pausado");
        agendar(el, Math.max(el._restante, 600));
      });
      agendar(el, cfg.duracao);
    } else {
      el.classList.add("toast--fixo");
    }

    lugar.appendChild(el);
    void el.offsetWidth; // reflow: a entrada precisa de um estado inicial
    el.classList.add("mostrar");
    return el;
  }

  window.toast = {
    sucesso: function (m, o) { return mostrar("sucesso", m, o); },
    erro: function (m, o) { return mostrar("erro", m, o); },
    aviso: function (m, o) { return mostrar("aviso", m, o); },
    info: function (m, o) { return mostrar("info", m, o); },
    fechar: fechar,
    limpar: function () { document.querySelectorAll(".toast-pilha .toast").forEach(fechar); },
  };

  /* Mensagens do Django: o site (base.html, .alerta--sucesso) e o admin (ul.messagelist, li.sucesso) escrevem
     cada mensagem na página, e ela aparece mesmo sem JavaScript. Aqui cada uma vira toast e a caixa some.
     A tag (sucesso, erro, aviso, info) vem do MESSAGE_TAGS do settings.py. */
  function tipoDaMensagem(el) {
    return Object.keys(TIPOS).find(function (t) {
      return el.classList.contains("alerta--" + t) || el.classList.contains(t);
    }) || "info";
  }
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-mensagens-toast], ul.messagelist").forEach(function (caixa) {
      caixa.querySelectorAll(".alerta, li").forEach(function (msg, i) {
        const tipo = tipoDaMensagem(msg);
        setTimeout(function () { mostrar(tipo, msg.textContent.trim()); }, i * 150);
      });
      caixa.remove();
    });
  });
})();
