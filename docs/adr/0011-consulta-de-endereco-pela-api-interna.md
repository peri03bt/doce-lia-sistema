# 0011 — Consulta de endereço pela API interna

**Data:** 22/12/2026
**Estado:** aceita

## Contexto

No passo de entrega, o cliente pode informar um CEP para receber uma sugestão de rua, bairro e município. A API de consulta já existe em `GET /api/cep/<cep>/`; ela valida o CEP, consulta os provedores e padroniza a resposta.

## Decisão

O navegador consulta somente a API interna da loja, usando os campos `rua`, `bairro`, `cidade` e `uf` da resposta. O CEP é opcional e serve apenas para preencher a sugestão: não é persistido na encomenda. O cliente continua podendo editar o endereço e deve completar número e complemento.

## Consequências

- O front-end não depende diretamente de ViaCEP, BrasilAPI ou outro provedor.
- A consulta funciona quando a rota `/api/cep/<cep>/` está disponível na aplicação.
- O formulário confere o formato do CEP no servidor mesmo se o JavaScript estiver desativado.
