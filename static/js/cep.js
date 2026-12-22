(function () {
  const formulario = document.querySelector("[data-formulario-encomenda]");
  if (!formulario) return;

  const campoCep = formulario.querySelector('[name="cep"]');
  const forma = formulario.querySelector('[name="forma"]');
  const endereco = formulario.querySelector('[name="endereco"]');
  const camposEntrega = Array.from(formulario.querySelectorAll("[data-campo-entrega]"));
  if (!camposEntrega.length) {
    ["cep", "zona", "endereco"].forEach(function (nome) {
      const campo = formulario.querySelector('[name="' + nome + '"]');
      const grupo = campo && campo.closest("p");
      if (grupo) {
        grupo.dataset.campoEntrega = "";
        camposEntrega.push(grupo);
      }
    });
  }
  if (!campoCep || !forma || !endereco || !camposEntrega.length) return;

  let controlador = null;
  let cepConsultado = "";
  let enderecoPreenchido = "";
  let enderecoEditadoManualmente = false;

  function digitos(valor) {
    return String(valor || "").replace(/\D/g, "");
  }

  function cancelarConsulta() {
    if (controlador) controlador.abort();
    controlador = null;
    cepConsultado = "";
  }

  async function preencherEndereco() {
    const cep = digitos(campoCep.value);
    if (forma.value === "retirada") return;
    if (cep.length !== 8) {
      cancelarConsulta();
      return;
    }
    if (cep === cepConsultado) return;

    if (controlador) controlador.abort();
    const consulta = new AbortController();
    controlador = consulta;
    cepConsultado = cep;

    try {
      const resposta = await fetch("/api/cep/" + cep + "/", {
        headers: { Accept: "application/json" },
        signal: consulta.signal,
      });
      const dados = await resposta.json();
      if (controlador !== consulta || digitos(campoCep.value) !== cep || forma.value === "retirada") return;
      if (!resposta.ok) {
        cepConsultado = "";
        window.toast.erro(dados.erro || "Não foi possível consultar esse CEP.");
        return;
      }

      const partes = [dados.rua, dados.bairro, dados.cidade].filter(Boolean);
      if (dados.uf) partes.push(dados.uf);
      const enderecoDaConsulta = partes.join(", ");
      if (!enderecoEditadoManualmente) {
        endereco.value = enderecoDaConsulta;
        enderecoPreenchido = enderecoDaConsulta;
      }
      window.toast.sucesso("Endereço localizado. Confira e informe o número.");
    } catch (erro) {
      if (erro.name === "AbortError" || controlador !== consulta) return;
      cepConsultado = "";
      window.toast.erro("Não foi possível consultar o CEP. Preencha o endereço manualmente.");
    } finally {
      if (controlador === consulta) controlador = null;
    }
  }

  function atualizarForma() {
    const retirada = forma.value === "retirada";
    camposEntrega.forEach(function (campo) { campo.hidden = retirada; });
    if (retirada) cancelarConsulta();
    else preencherEndereco();
  }

  campoCep.addEventListener("input", preencherEndereco);
  campoCep.addEventListener("change", preencherEndereco);
  endereco.addEventListener("input", function () {
    enderecoEditadoManualmente = endereco.value !== enderecoPreenchido;
  });
  forma.addEventListener("change", atualizarForma);
  atualizarForma();
})();
