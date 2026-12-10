# ADR 0008 — A confirmação da encomenda só abre para a equipe, o dono da conta ou quem a fez neste navegador

Data: 2026-12-10 · Status: aceito · Commits/Branch: main

## 1. Contexto
`/encomenda/<id>/ok/` (`loja/views.py::EncomendaOkView`) abria qualquer encomenda pelo número. Trocando o número no endereço, qualquer pessoa via nome, itens, data e forma de entrega dos outros clientes (falha de acesso apontada na revisão de segurança de 10/12/2026). O número é sequencial, fácil de adivinhar.

## 2. Decisão
- A regra mora em `loja/acesso.py::pode_ver_encomenda`: pode ver a equipe (`is_staff`), o dono da conta (`Encomenda.usuario`) e quem fez a encomenda nesta sessão.
- Ao gravar a encomenda (formulário ou carrinho), o número entra na sessão (`loja/acesso.py::guardar_na_sessao`, chave `encomendas_feitas`, só as 20 últimas). O cookie guarda só o `sessionid`; o número fica no servidor.
- Quem não pode ver recebe **404**, como se a encomenda não existisse, e não 403: não confirma que o número existe.

## 3. Alternativas descartadas
- **Exigir login para ver a confirmação**: o visitante compra sem conta (decisão do dono) e perderia a página logo depois de comprar.
- **Trocar o número por um código aleatório (UUID) no endereço**: resolve o chute, mas quem recebe o link continua vendo; muda a rota e o número que a Dona Lia usa no atendimento.

## 4. Consequências
- O visitante sem conta perde o acesso à confirmação quando a sessão acaba (logout ou 14 dias). O cliente com conta continua vendo as próprias encomendas.
- Toda página nova que mostre uma encomenda usa `pode_ver_encomenda`.
