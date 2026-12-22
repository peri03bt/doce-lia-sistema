# ADR 0004 — Todo formulário tem placeholder, "Escolha..." nos selects e máscara nos campos com formato

Data: 2026-12-04 · Status: aceito · Commits/Branch: projeto sem git

## 1. Contexto
Os campos da encomenda não mostravam exemplo do que digitar, os selects abriam com `---------` e o telefone aceitava qualquer texto. Os outros sistemas do dono já resolvem isso: o site FENAPRO com `static/js/formularios.js` (máscara por atributo `data-mascara`, JavaScript puro, placeholder no widget) e a Lista Referencial com `jquery.mask`.

## 2. Decisão
- Todo campo de digitação tem placeholder com exemplo fictício; todo select começa com uma opção vazia "Escolha...".
- Campos com formato (telefone, CEP, CPF, CNPJ) recebem `data-mascara` no widget; `static/js/mascaras.js` (carregado no `templates/base.html`) aplica a máscara em qualquer página.
- O servidor confere de novo cada campo com máscara (`loja/formatos.py`, chamado no `clean_<campo>` do form) e normaliza o valor antes de salvar ou usar.
- `loja/tests.py::FormulariosPadraoTest` garante placeholder e "Escolha..." em todos os formulários listados.

## 3. Alternativas descartadas
- **jQuery Mask Plugin, como na Lista Referencial:** traria jQuery inteiro para quatro máscaras, e a máscara ficaria amarrada a `#id` no template, longe do form.
- **Máscara só no navegador:** quem desliga o JavaScript (ou manda o POST direto) gravaria telefone em qualquer formato.

## 4. Consequências
- Telefone sem DDD é recusado com "Informe o telefone com DDD, por exemplo (11) 91234-5678.", e o banco guarda `(11) 91234-5678`.
- O CEP da encomenda é validado no servidor, consulta o endpoint local ViaCEP/BrasilAPI e preenche o endereço; não é persistido como campo separado. Na retirada, os campos de CEP, zona e endereço ficam ocultos.
- O admin ainda não usa as máscaras: cadastro de encomenda é feito pelo site.
