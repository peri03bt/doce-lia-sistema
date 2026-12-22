# ADR 0011 — Cada item guarda o preço unitário aplicado na encomenda

Data: 2026-12-22 · Status: aceito

## 1. Contexto

`ItemEncomenda.subtotal()` e o total da encomenda consultavam `Produto.preco`.
Alterar o preço no cardápio mudava, então, o total exibido para encomendas já feitas.
Além disso, a gravação direta da encomenda e do item não era atômica.

## 2. Decisão

- `ItemEncomenda.preco_unitario` registra o preço do produto no momento em que o pedido é finalizado.
- Subtotal e total usam esse valor salvo, multiplicado pela quantidade e, quando aplicável, pelo peso.
- A gravação da encomenda e do item na página de encomenda ocorre na mesma transação.
- Itens já existentes são preenchidos com o preço atual do produto durante a migração; o preço histórico anterior não pode ser recuperado.

## 3. Alternativa descartada

Continuar calculando os valores a partir de `Produto.preco` manteria os totais antigos sujeitos a alterações futuras no cardápio.

## 4. Consequências

- Atualizar o preço do produto afeta novos pedidos, mas não altera os valores dos itens já gravados.
- O vínculo com `Produto` continua sendo usado para o nome, a categoria e outras informações do cardápio.
- A migração de dados fixa para os pedidos existentes o preço atualmente cadastrado, não um valor histórico desconhecido.
