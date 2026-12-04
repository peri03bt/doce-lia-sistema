# Regras de negócio da Doce Lia

Estado: vigente · Atualizado: 2026-12-04 · Verificado contra: código de 04/12/2026 (projeto sem git)

Regras do kit da Doce Lia (loja fictícia de doces). Cada regra cita onde vive no código. **Código vence este doc** quando descreve comportamento; regra nova ou mudança de regra é decisão do dono do projeto (pergunte antes).

## Encomenda: data de entrega

| Regra | O que diz | Onde vive |
|---|---|---|
| RN01 | Nada é entregue no mesmo dia: o mínimo é 1 dia de antecedência | `loja/regras.py::dias_minimos`, `loja/regras.py::data_valida` |
| RN07 | Bolo de festa pede 3 dias de antecedência; em maio e junho, 5 | `loja/regras.py::dias_minimos` |
| RN03 | Doce de São João só é entregue em maio ou junho | `loja/regras.py::epoca_sao_joao`, `loja/conferir.py::erros_de_data` (usa `Produto.so_sao_joao`) |
| RN02 | No máximo 6 bolos de festa por data de entrega; encomenda cancelada não conta | `loja/regras.py::LIMITE_FESTA_POR_DIA`, `loja/regras.py::cabe_no_dia`, `loja/models.py::bolos_de_festa_no_dia` |

As quatro são conferidas juntas em `loja/conferir.py::data_aceita`, que marca o erro no campo da data do formulário.

## Encomenda: item e valores

| Regra | O que diz | Onde vive |
|---|---|---|
| RN04 | Bolo de festa só sai em 1; 1,5; 2 ou 3 kg, e o tamanho é obrigatório | `loja/choices.py::TamanhoBolo`, `loja/forms.py::ItemForm.clean` |
| RN06 | Retirada não paga taxa; entrega paga pela zona: R$ 6,00, R$ 8,00 ou R$ 10,00 | `loja/choices.py::TaxaEntrega`, `loja/choices.py::Zona.taxa`, `loja/regras.py::taxa_entrega` |
| RN10 | Total = soma dos itens (preço × quantidade, ou preço × kg × quantidade) + taxa | `loja/regras.py::preco_item`, `loja/regras.py::total_encomenda`, `loja/models.py::Encomenda.total` |
| — | Entrega exige zona e endereço; na retirada, os dois são apagados | `loja/forms.py::EncomendaForm.clean` |
| — | Quantidade de 1 a 50 por item | `loja/forms.py::ItemForm` |
| — | Só produto disponível aparece no formulário e no cardápio | `loja/forms.py::ItemForm`, `cardapio/views.py::CardapioView` |

## Status da encomenda

`recebida` (padrão) → `confirmada` → `pronta` → `entregue`; ou `cancelada`. Opções em `loja/choices.py::StatusEncomenda`. Hoje o status só muda pelo admin.

## Acesso

- Área Pedidos (`/pedidos/`) só com login (`loja/views.py::PedidosView`, `LoginRequiredMixin`).
- Admin (`/admin/`) só para usuário da equipe (`is_staff`).
