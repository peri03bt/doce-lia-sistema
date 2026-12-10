# ADR 0007 — O usuário do sistema é o contas.Usuario, um AbstractUser com telefone, endereço e zona

Data: 2026-12-10 · Status: aceito · Commits/Branch: main

## 1. Contexto
No Encontro 21 o dono pediu, além da área da Dona Lia, o cadastro do cliente com uma classe `Usuario` de campos básicos e a encomenda ligada a quem está logado. Até o E20 o projeto usava o `User` padrão do Django, e o banco de cada aluno já tinha migrações aplicadas e as encomendas do E18.

## 2. Decisão
- `contas/models.py::Usuario(AbstractUser)` com `telefone`, `endereco` e `zona` (`loja.choices.Zona`); `AUTH_USER_MODEL = "contas.Usuario"` em `config/settings.py`. Decisão do dono, 10/12/2026.
- Todo código que precisa do usuário usa `get_user_model()` ou `settings.AUTH_USER_MODEL`, nunca `django.contrib.auth.models.User`.
- `Encomenda.usuario`: FK opcional, `on_delete=SET_NULL` (apagar a conta não apaga a encomenda). Visitante continua comprando sem conta.
- Com o cadastro aberto, a área da Dona Lia passa a exigir `is_staff` (`contas/mixins.py::SoEquipeMixin`), e não só login. O cadastro do site nunca cria conta da equipe.
- Troca feita sem perder dados: `dumpdata cardapio loja` e `dumpdata auth.user` (com o modelo renomeado para `contas.usuario` no JSON), banco antigo guardado com outro nome, `makemigrations contas loja`, `migrate` e `loaddata` (receita no `README.md`).

## 3. Alternativas descartadas
- **Perfil 1:1 com o `User` padrão** (`Usuario(OneToOneField(User))`): não exige banco novo, mas cria duas tabelas para uma pessoa e duas consultas para nome e telefone. O dono preferiu o usuário customizado, que é o que a documentação do Django recomenda para projeto novo.
- **Trocar o `AUTH_USER_MODEL` mantendo o banco**: o Django não suporta; o `migrate` para com `InconsistentMigrationHistory` porque o `admin` já foi migrado contra o `auth.User`.

## 4. Consequências
- Quem já tinha o banco do E20 precisa da receita do `README.md` uma vez (ou de um banco novo, se não quiser guardar as encomendas).
- Voltar ao `User` padrão exige a mesma troca de banco ao contrário.
- O `login_required` sozinho não protege mais o painel: qualquer cliente cadastrado passaria. Toda página da equipe usa `SoEquipeMixin`.
