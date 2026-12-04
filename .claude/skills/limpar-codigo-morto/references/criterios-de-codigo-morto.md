# Critérios de código morto

Fonte única de como confirmar, classificar e agrupar os candidatos do `scripts/levantar_candidatos.py`. O agent `auditor-de-codigo-morto` aplica; a skill `limpar-codigo-morto` apaga só o que o dono aprovar.

## 1. Veredito de cada candidato

| Veredito | Quando | Vai para o plano? |
|---|---|---|
| **Morto** | Nenhuma referência no projeto (Grep pelo nome, pelo texto e pelo caminho), nenhum chamador implícito da seção 2, e os testes não dependem dele (ou dependem só para testar a própria peça morta) | Sim |
| **Provável** | Nenhuma referência estática, mas há chance de uso dinâmico (nome montado em texto, `getattr`, JS que monta classe) que não deu para excluir | Sim, marcado, nunca no lote 1 |
| **Vivo** | Achou uso, ou cai na seção 2 | Não; entra só na contagem de falsos positivos |
| **Pergunta** | Depende de decisão do dono (seção 4) | Não; vira pergunta |

Evidência obrigatória em todo veredito: o comando de Grep que rodou e o resultado (`0 resultados fora do próprio arquivo`, ou `usado em loja/views.py::PedidosView`). Sem número de linha como referência final: `arquivo::símbolo`.

## 2. Chamados sem ninguém citar (nunca são mortos por falta de referência)

**Python/Django**
- Campo de model e membro de `TextChoices`/`IntegerChoices`: vivo enquanto existir no banco e nas migrações. Tirar campo exige `makemigrations`, e tirar opção muda dado gravado: sempre **Pergunta**.
- Migrações: nunca apagar nem editar migração aplicada.
- `AppConfig`, `ready()`, `signals.py` importado no `ready`, `@receiver`.
- Management commands (`management/commands/*.py`, classe `Command`): chamados pelo terminal; vivos se aparecem em doc (`CLAUDE.md`, `README.md`, `COMANDOS-DJANGO.md`), senão **Pergunta**.
- Métodos que o Django chama: `__str__`, `get_*`, `clean`, `clean_<campo>`, `save`, `form_valid`, `get_context_data`, `dispatch`, `get`/`post`, `has_*_permission`, atributos de `Meta` e de `ModelAdmin`.
- Método de model chamado por template (`{{ pedido.total }}`, `{% if pedido.cancelada %}`): busque o nome nos `.html`.
- Nome usado como texto: `"loja.apps.LojaConfig"`, `template_name`, `reverse("nome")`, `{% url 'nome' %}`, `INSTALLED_APPS`, `MIDDLEWARE`, `ROOT_URLCONF`.
- Template tags e filtros (`templatetags/`).
- Testes (`test_*`, `setUp*`): nunca candidatos, só seguem a peça que testam.

**Templates e estáticos**
- `registration/*.html`, `admin/*.html`, `404.html`, `500.html`, `<model>_list.html` e afins: o Django procura pelo nome.
- CSS/JS citado por `@import`, `url(...)` ou `{% static %}` com caminho relativo: o script procura pelo nome do arquivo; confirme o caminho.
- Classe CSS montada na hora (`alerta--{{ message.tags }}`, `` `toast--${tipo}` ``) ou escrita pelo Django (`errorlist`, `helptext`): viva se a base aparece no código.
- Componente do Design System que só aparece na vitrine (`design_system.html`) é **vivo**: a vitrine é a documentação dele.
- CSS do admin estiliza HTML do Django que não está no projeto.

**Dependências**
- Pacote sem `import` pode ser exigido por outro (Pillow para `ImageField`, `asgiref` e `sqlparse` do Django, servidor como `gunicorn`): confira com `pip show <pacote>` (campo `Required-by`) no `.venv` do projeto.

**Node (knip)**
- Arquivo de entrada de build, config (`vite.config`, `eslint.config`) e script do `package.json`: vivos.

## 3. Código legado (vivo, mas candidato a sair)

Código ainda chamado, mas que repete algo que tem substituto no projeto (ex.: lista antiga em Python ao lado do model que a substituiu). Não é morto: vai para a seção **LEGADO** do relatório com "quem ainda usa" e "o que substitui", e a saída vira **Pergunta**. Trocar o chamador é refatoração, não limpeza.

Símbolo morto **dentro** de arquivo legado (ex.: método sem chamador num módulo que ainda é usado): segue a regra normal da seção 1 e vai para o lote 2. Só vira Pergunta se o doc normativo cita o **símbolo**; doc que cita só o arquivo não segura o símbolo.

## 4. Sempre pergunta ao dono

- Campo de model, opção de choices, rota pública (URL que alguém pode ter salvo), comando de terminal.
- Material de aula ou de exemplo citado em doc, ADR ou `CLAUDE.md`.
- Qualquer coisa que um doc normativo (ADR, regra de negócio, `CLAUDE.md`) cita: tirar o código exige mudar o doc junto.

Itens com o mesmo motivo viram **uma** pergunta, com a lista dentro (ex.: "as 5 opções de choices sem uso ficam?"). Campo de model e opção de choices sem uso só entram se o dono pediu essa revisão: o script já os tira do levantamento.

## 5. Lotes

Um lote, uma intenção, do mais seguro ao mais arriscado:

1. **Sem risco**: arquivo de backup, `.py` vazio, import não usado, variável local não usada, código comentado.
2. **Código Python morto**: função, método, classe sem chamador.
3. **Front**: template, partial, estático, classe CSS.
4. **Dependências**: pacote do `requirements.txt` ou `package.json` (muda o ambiente de todo mundo).
5. **Provável e legado**: só depois de cada pergunta respondida.

Cada lote lista: o que sai (`arquivo::símbolo`), a evidência, o doc que muda junto e o teste que cobre a área.
