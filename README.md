# Doce Lia · sistema (UC3 · Programador Web · Senac)

Projeto Django da Doce Lia no ponto de **início do Encontro 14**. O projeto já vem com:
- **Dois apps:** `loja` (as páginas da loja) e `cardapio` (o cardápio), os dois registrados no `settings.py`.
- **Sete páginas prontas**, todas com o **Design System** da Doce Lia.
- **Login** da área da Dona Lia.
- **Banco** com as migrações do Django aplicadas.

**Fica para hoje:** os `models.py` (a classe `Produto`) e o `admin.py`. Eles vêm como o `startapp` cria: quase vazios.

---

## 1. Coloque o projeto no seu computador

1. Extraia o `.zip` numa pasta sua (ex.: `Documentos\uc3`).
2. No VS Code: **Arquivo › Abrir Pasta** e escolha `doce-lia-sistema` (a pasta onde está o `manage.py`).
3. Abra um terminal **cmd** no VS Code (no `+` do terminal, escolha *Command Prompt*).

## 2. Confira o Python

```
py -0p
```

Precisa aparecer o **3.12, 3.13 ou 3.14** (recomendado: 3.14). O 3.15 ainda não funciona com o Django 5.2. Só tem 3.11 ou menos? Veja **Python antigo**, no fim.

## 3. Crie o ambiente e instale o Django

```
py -3.14 -m venv .venv
.venv\Scripts\activate.bat
python --version
pip install -r requirements.txt
```

Troque o `3.14` pela versão que apareceu no `py -0p`. No VS Code: `Ctrl+Shift+P` › **Python: Select Interpreter** › o que termina em `.venv\Scripts\python.exe`.

## 4. Confira se tudo funciona

```
python manage.py check
python manage.py migrate
python manage.py runserver
```

O `check` diz `no issues (0 silenced)`; o `migrate` diz `No migrations to apply.` (o banco já vem pronto). Abra as páginas da tabela abaixo.

## 5. Crie o seu superusuário

O banco vem **sem nenhum usuário**. Com o servidor parado:

```
python manage.py createsuperuser
```

Usuário inventado, e-mail só Enter, senha inventada e guardada fora do código. Com ele você entra em **Entrar** (a área Pedidos) e no `/admin/`.

---

## As páginas

| Endereço | Página | App | O que tem |
|---|---|---|---|
| `/` | Início | loja | Destaque, 3 produtos do cardápio e como encomendar |
| `/cardapio/` | Cardápio | cardapio | Um cartão por produto (`{% for %}`) e filtro por categoria (`?categoria=pote`) |
| `/encomenda/` | Encomenda | loja | Formulário (`EncomendaForm` e `ItemForm`) que confere as regras e grava a encomenda no banco |
| `/encomenda/<id>/ok/` | Confirmação | loja | Número, itens, taxa e total da encomenda gravada |
| `/sobre/` | Sobre | loja | A história da Doce Lia (fictícia) |
| `/contas/login/` | Entrar | Django (auth) | Login com o superusuário |
| `/pedidos/` | Pedidos | loja | Área da Dona Lia: lista as encomendas do banco, a mais nova primeiro; só abre com login (`LoginRequiredMixin`) |
| `/design-system/` | Design System | loja | Cores, fontes, botões, cartões, formulário e tabela |
| `/admin/` | Admin | Django | Cadastro pelo admin (o Produto entra hoje) |
| qualquer outro | 404 | — | Página de erro da Doce Lia (aparece só com `DEBUG = False`) |

## O Design System

Tudo o que dá a cara do site mora em **`static/css/ds.css`**:

- **Tokens no `:root`:** cores (`--cor-principal`, `--cor-destaque`...), fontes, espaços (`--esp-4`...) e cantos (`--raio`).
- **Componentes:** `.btn`, `.btn--secundario`, `.cartao`, `.selo`, `.alerta`, `.campo`, `.tabela`, `.grade`, `.filtros`.

Para pôr a cara da sua agência, **não mexa no ds.css**: mude as variáveis ou cole o CSS da UC2 em **`static/css/estilo.css`**, que carrega depois e tem a palavra final. Veja tudo funcionando em `/design-system/`.

## O caminho de cada pedido

```
navegador → config/urls.py ─┬─ admin/        → admin do Django
                            ├─ contas/       → login e logout do Django
                            ├─ cardapio/     → cardapio/urls.py → cardapio/views.py → cardapio/cardapio.html
                            └─ (o resto)     → loja/urls.py     → loja/views.py     → loja/*.html
todas as páginas: {% extends "base.html" %} → partials/_navbar.html + _footer.html
```

## A pasta

```
doce-lia-sistema/
├── manage.py · requirements.txt · db.sqlite3 · rodar_sql.py
├── README.md · COMANDOS-DJANGO.md · CLAUDE.md (regras do projeto)
├── docs/                  ← regras-de-negocio.md e adr/ (decisões)
├── config/
│   ├── settings.py        ← apps loja e cardapio, templates, static, login
│   └── urls.py            ← admin/, contas/, cardapio/ e o include da loja
├── loja/
│   ├── views.py · urls.py
│   ├── models.py          ← hoje
│   ├── admin.py           ← hoje
│   └── templates/loja/    ← inicio, encomenda, sobre, pedidos, design_system
├── cardapio/
│   ├── views.py · urls.py
│   ├── models.py          ← hoje
│   ├── admin.py           ← hoje
│   └── templates/cardapio/cardapio.html
├── templates/
│   ├── base.html
│   ├── 404.html
│   ├── partials/_navbar.html · _footer.html
│   └── registration/login.html
└── static/
    ├── css/ds.css         ← o Design System
    ├── css/estilo.css     ← a cara da sua agência
    └── img/logo.svg · pote.svg · festa.svg · sao_joao.svg
```

A pasta `.venv` **não vem no zip**: cada um cria a sua no passo 3.

## Hoje (Encontro 14): onde mora o Produto?

O Produto é do cardápio, então a classe vai em **`cardapio/models.py`** e é registrada em **`cardapio/admin.py`**. A tabela que o `migrate` cria se chama **`cardapio_produto`** (app + model). Nos slides do Encontro 14 aparece `loja_produto` porque, lá, o model estava no app loja: o nome muda, o caminho é o mesmo.

---

## Python antigo (3.11 ou menos)

O `manage.py` para com a mensagem *Este projeto precisa do Python 3.12 ou mais novo*. Para resolver:

1. Baixe o **Python 3.14** em `python.org/downloads/windows` (Windows installer 64-bit). Marque **Add python.exe to PATH**. Sem senha de administrador, desmarque *Use admin privileges*.
2. Feche e abra o terminal e confira com `py -0p`.
3. Apague o ambiente velho e refaça o passo 3: `rmdir /s /q .venv` e `py -3.14 -m venv .venv`.

Não dá para instalar nada no laboratório? Chame o professor.
