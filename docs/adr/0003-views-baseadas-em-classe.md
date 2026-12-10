# ADR 0003 — Toda view é baseada em classe (CBV)

Data: 2026-12-04 · Status: aceito · Commits/Branch: projeto sem git

Atualizado em 2026-12-10 (E21): exemplos da tabela apontam para as views novas; a área da Dona Lia passou de `LoginRequiredMixin` para `SoEquipeMixin` (ver ADR 0007). A decisão não mudou.

## 1. Contexto
O projeto nasceu com views em função (`def inicio(request)`), o primeiro formato que a turma aprende. Com login, formulários e mensagens, as funções passaram a repetir o que as classes genéricas do Django já fazem (renderizar template, buscar objeto ou 404, exigir login). O dono decidiu adotar CBV como padrão.

## 2. Decisão
Toda view é uma classe, escolhida pela tarefa:

| Tarefa | Classe | Exemplo |
|---|---|---|
| Página só com template | `TemplateView` | `loja/views.py::SobreView` |
| Página com contexto calculado | `TemplateView` + `get_context_data` | `loja/views.py::InicioView` |
| Lista do banco | `ListView` + `get_queryset` | `cardapio/views.py::CardapioView` |
| Um objeto pelo id, com 404 | `DetailView` | `loja/views.py::EncomendaOkView` |
| Formulário com regra extra (dois forms, PRG) | `TemplateView` com `get` e `post` | `loja/views.py::EncomendaView` |
| JSON | `View` com `get` devolvendo `JsonResponse` | `cardapio/views.py::CardapioJsonView` |
| Só equipe (`is_staff`) | `SoEquipeMixin` primeiro na herança | `loja/views.py::PainelView`, `PainelStatusView` |
| Login e logout | `LoginView` / `LogoutView` herdadas | `contas/views.py::EntrarView`, `SairView` |
| Cadastro | `CreateView` com o `UserCreationForm` estendido | `contas/views.py::CadastroView` |

Nome da classe: assunto + `View` (`EncomendaView`). A rota chama `.as_view()` e mantém o `name=` de antes.

## 3. Alternativas descartadas
- **Manter função e converter só quando tocar:** deixaria dois padrões convivendo; o dono preferiu converter tudo de uma vez.
- **`FormView` na encomenda:** a página tem dois formulários (`EncomendaForm` e `ItemForm`) e a conferência de data depende dos dois; `FormView` trata um só.

## 4. Consequências
- Conversão feita em 04/12/2026, sem mudar rota, nome de rota, template nem contexto. Coberta por `loja/tests.py` e `cardapio/tests.py`.
- O código das views deixou de bater com o guia passo a passo do Encontro 18 (que usa função).
