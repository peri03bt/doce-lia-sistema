(() => {
  class ErroConsultaCEP extends Error {}

  const campoCep = document.querySelector("[data-busca-cep]");
  if (!campoCep) return;

  const campoEndereco = document.querySelector("#id_endereco");
  if (!campoEndereco) return;

  let ultimaConsulta = "";
  let enderecoSugeridoAnterior = "";
  let numeroRequisicao = 0;

  function digitos(valor) {
    return valor.replace(/\D/g, "");
  }

  campoCep.addEventListener("input", () => {
    ultimaConsulta = "";
    numeroRequisicao += 1;
  });

  campoCep.addEventListener("blur", async () => {
    const cep = digitos(campoCep.value);
    if (cep.length !== 8 || cep === ultimaConsulta) return;

    ultimaConsulta = cep;
    const requisicaoAtual = ++numeroRequisicao;

    try {
      const resposta = await fetch(
        `${campoCep.dataset.urlCep}${encodeURIComponent(cep)}/`,
        { headers: { Accept: "application/json" } }
      );
      const endereco = await resposta.json();
      if (requisicaoAtual !== numeroRequisicao) return;
      if (!endereco || typeof endereco !== "object") {
        throw new ErroConsultaCEP("Não foi possível interpretar a resposta da consulta.");
      }

      if (!resposta.ok) {
        throw new ErroConsultaCEP(
          typeof endereco.erro === "string"
            ? endereco.erro
            : "Não foi possível localizar esse CEP."
        );
      }

      const rua = typeof endereco.rua === "string" ? endereco.rua.trim() : "";
      const bairro = typeof endereco.bairro === "string" ? endereco.bairro.trim() : "";
      const cidade = typeof endereco.cidade === "string" ? endereco.cidade.trim() : "";
      const uf = typeof endereco.uf === "string" ? endereco.uf.trim() : "";
      if (!rua && !bairro && !cidade && !uf) {
        throw new ErroConsultaCEP("A consulta não retornou dados de endereço.");
      }

      const localidade = [bairro, [cidade, uf].filter(Boolean).join(" - ")]
        .filter(Boolean)
        .join(", ");
      const enderecoAtual = campoEndereco.value.trim();
      const detalhes = enderecoAtual && enderecoAtual !== enderecoSugeridoAnterior
        ? enderecoAtual.split(",").slice(1).join(",").trim()
        : "";
      const sugestao = [rua, detalhes, localidade].filter(Boolean).join(", ");

      campoEndereco.value = sugestao;
      enderecoSugeridoAnterior = sugestao;
      window.toast.info(
        `Endereço encontrado: ${[rua, bairro, cidade, uf].filter(Boolean).join(", ")}. Confira e complete número e complemento.`
      );
    } catch (erro) {
      if (requisicaoAtual !== numeroRequisicao) return;
      ultimaConsulta = "";
      window.toast.erro(erro instanceof ErroConsultaCEP
        ? erro.message
        : "Não foi possível consultar o CEP. Tente novamente.");
    }
  });
})();
