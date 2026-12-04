# ADR 0002 — Toda mensagem ao usuário sai pelo django.contrib.messages e aparece como toast

Data: 2026-12-04 · Status: aceito · Commits/Branch: projeto sem git

## 1. Contexto
Os retornos ao usuário estavam espalhados: aviso fixo no `templates/registration/login.html`, `.alerta` no topo da página e mensagens do admin com estilo próprio. O sistema Lista Referencial (FENAPRO) já usa um toast único (`templates/components/toast.html` naquele projeto), e o dono quis o mesmo comportamento aqui, com a cara do Design System da Doce Lia.

## 2. Decisão
- Toda mensagem de resultado (sucesso, erro, aviso, info) é criada na view com `messages.<nível>(request, "...")`. Nenhum aviso de resultado é escrito direto no template.
- O toast tem visual em `static/css/toast.css` (só tokens do `static/css/tokens.css`) e comportamento em `static/js/toast.js`, carregados no site (`templates/base.html`, via `ds.css`) e no admin (`templates/admin/base_site.html`).
- `MESSAGE_TAGS` (`config/settings.py`) traduz os níveis para `sucesso`, `erro`, `aviso` e `info`.
- O template continua escrevendo cada mensagem como `.alerta` (ou `li` no admin); o `toast.js` as converte. Sem JavaScript, a mensagem aparece do mesmo jeito.
- Código JavaScript da página pode chamar `toast.sucesso/erro/aviso/info(mensagem, {duracao, fixo, titulo})`.

## 3. Alternativas descartadas
- **Copiar o componente do FENAPRO como está:** usa FontAwesome, Nunito e a paleta âmbar da FENAPRO; aqui os ícones são SVG e as cores são os tokens da Doce Lia.
- **Template tag `{% toast %}`, como no FENAPRO:** o `messages` do Django já entrega a mensagem; uma tag a mais seria um segundo caminho.

## 4. Consequências
- `.alerta` estático de conteúdo (ex.: as regras de antecedência em `loja/templates/loja/encomenda.html`) não é mensagem e continua no template.
- As mensagens do admin ganharam as cores de volta (a tag `sucesso` não batia com o `li.success` do `admin.css`).
- Vitrine em `/design-system/`, seção Toast.
