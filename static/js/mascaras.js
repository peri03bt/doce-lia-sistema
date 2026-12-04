/* mascaras.js · máscaras de digitação dos formulários (Doce Lia)
   O campo pede a máscara pelo atributo, posto no widget do forms.py:
     forms.TextInput(attrs={"data-mascara": "telefone", "placeholder": "(11) 91234-5678", "inputmode": "tel"})
   Máscaras: telefone · cep · cpf · cnpj.
   Melhoria progressiva: sem JavaScript o formulário funciona igual, e o servidor confere de novo (loja/formatos.py).
   Máscara nova: uma função em MASCARAS aqui e a irmã dela no formatos.py. */
(function () {
  function digitos(valor) { return String(valor || "").replace(/\D/g, ""); }

  const MASCARAS = {
    telefone: function (valor) {
      const d = digitos(valor).slice(0, 11);
      if (d.length <= 2) return d ? "(" + d : "";
      if (d.length <= 6) return "(" + d.slice(0, 2) + ") " + d.slice(2);
      if (d.length <= 10) return "(" + d.slice(0, 2) + ") " + d.slice(2, 6) + "-" + d.slice(6);
      return "(" + d.slice(0, 2) + ") " + d.slice(2, 7) + "-" + d.slice(7);
    },
    cep: function (valor) {
      const d = digitos(valor).slice(0, 8);
      return d.length > 5 ? d.slice(0, 5) + "-" + d.slice(5) : d;
    },
    cpf: function (valor) {
      return digitos(valor).slice(0, 11)
        .replace(/^(\d{3})(\d)/, "$1.$2").replace(/^(\d{3})\.(\d{3})(\d)/, "$1.$2.$3").replace(/\.(\d{3})(\d)/, ".$1-$2");
    },
    cnpj: function (valor) {
      return digitos(valor).slice(0, 14)
        .replace(/^(\d{2})(\d)/, "$1.$2").replace(/^(\d{2})\.(\d{3})(\d)/, "$1.$2.$3")
        .replace(/\.(\d{3})(\d)/, ".$1/$2").replace(/(\d{4})(\d)/, "$1-$2");
    },
  };

  function aplicar(campo) {
    const mascara = MASCARAS[campo.dataset.mascara];
    if (!mascara) return;
    campo.addEventListener("input", function () { campo.value = mascara(campo.value); });
    if (campo.value) campo.value = mascara(campo.value); // valor que voltou do servidor (form com erro)
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-mascara]").forEach(aplicar);
  });
  window.mascaras = { aplicar: aplicar, ...MASCARAS };
})();
