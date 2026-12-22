/* assistente.js · envio e exibição das mensagens do assistente virtual */
(function () {
  const formulario = document.querySelector("[data-chat-form]");
  if (!formulario) return;

  const caixaMensagens = document.querySelector("#assistente-mensagens");
  const campoMensagem = formulario.querySelector('[name="message"]');
  const botaoEnviar = formulario.querySelector('button[type="submit"]');
  const endpoint = formulario.dataset.endpoint;
  const csrfToken = formulario.querySelector('[name="csrfmiddlewaretoken"]').value;
  let enviando = false;

  function adicionarMensagem(remetente, texto, erro) {
    const mensagem = document.createElement("p");
    mensagem.className = erro ? "alerta alerta--erro" : "alerta alerta--info";
    mensagem.dataset.remetente = remetente;
    mensagem.textContent = texto;
    caixaMensagens.appendChild(mensagem);
    mensagem.scrollIntoView({ block: "nearest" });
  }

  formulario.addEventListener("submit", function (evento) {
    evento.preventDefault();
    if (enviando) return;

    const texto = campoMensagem.value.trim();
    if (!texto) {
      campoMensagem.value = "";
      campoMensagem.focus();
      campoMensagem.reportValidity();
      return;
    }

    enviando = true;
    botaoEnviar.disabled = true;
    adicionarMensagem("cliente", texto, false);
    campoMensagem.value = "";

    const digitando = document.createElement("p");
    digitando.className = "suave";
    digitando.setAttribute("role", "status");
    digitando.textContent = "Digitando...";
    caixaMensagens.appendChild(digitando);
    digitando.scrollIntoView({ block: "nearest" });

    fetch(endpoint, {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify({ message: texto }),
    })
      .then(function (resposta) {
        return resposta.json().then(
          function (dados) {
            if (!resposta.ok) {
              return Promise.reject(
                dados && typeof dados.erro === "string"
                  ? dados.erro
                  : "O assistente está temporariamente indisponível. Tente novamente."
              );
            }
            if (!dados || typeof dados.resposta !== "string" || !dados.resposta.trim()) {
              return Promise.reject("O assistente não retornou uma resposta válida. Tente novamente.");
            }
            return dados.resposta.trim();
          },
          function () {
            return Promise.reject("O assistente retornou uma resposta inválida. Tente novamente.");
          }
        );
      })
      .then(function (textoResposta) {
        adicionarMensagem("assistente", textoResposta, false);
      })
      .catch(function (erro) {
        const mensagemErro = typeof erro === "string"
          ? erro
          : "Não foi possível conectar ao assistente. Tente novamente.";
        adicionarMensagem("assistente", mensagemErro, true);
      })
      .then(function () {
        digitando.remove();
        enviando = false;
        botaoEnviar.disabled = false;
        campoMensagem.focus();
      });
  });
})();
