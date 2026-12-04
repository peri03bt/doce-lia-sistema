# ADR 0005 — A imagem antiga do produto é apagada do disco quando a foto é trocada, limpa ou o produto é apagado

Data: 2026-12-04 · Status: aceito

## Contexto

O `ImageField` do Django grava o arquivo novo e nunca apaga o antigo. Cada troca de foto de um produto no admin deixava um arquivo órfão em `media/produtos/`, que nenhum produto usa e que só ocupa espaço.

## Decisão

`cardapio/signals.py` (ligado em `cardapio/apps.py::CardapioConfig.ready`):
- `pre_save` lembra qual era a imagem gravada no banco;
- `post_save` apaga o arquivo antigo se a imagem mudou ou foi limpa;
- `post_delete` apaga o arquivo do produto apagado.

O arquivo só sai depois que o banco confirma (`transaction.on_commit`) e só se nenhum outro produto aponta para ele. Para o que já tinha acumulado: `python manage.py limpar_imagens_orfas` lista, e com `--apagar` apaga.

## Alternativas descartadas

- **`django-cleanup`**: faz o mesmo para todos os models, mas é dependência nova para um campo só (regra "pacote novo só se o Django não resolve").
- **Sobrescrever `save()` e `delete()` do `Produto`**: apagar em massa (`queryset.delete()`, ação "apagar selecionados" do admin) não chama `delete()` do model, e o arquivo ficaria. O sinal `post_delete` é enviado nesses casos também.
- **Apagar na hora, sem `on_commit`**: se a gravação falhasse depois, o produto ficaria apontando para um arquivo que já não existe.

## Consequências

- `queryset.update(imagem=...)` não envia sinal: trocar imagem assim não apaga a antiga (o comando `limpar_imagens_orfas` resolve).
- Model novo com `ImageField` ou `FileField` precisa do mesmo tratamento.
- Testes em `cardapio/tests.py::ImagemDoProdutoTest`, com `MEDIA_ROOT` temporário: a pasta `media/` real nunca é tocada.
