# Comandos mais usados no Django (e para que servem)

Todos rodam no **terminal cmd** do VS Code, na pasta `doce-lia-sistema` (onde está o `manage.py`). Quase todos precisam do ambiente ativo: o `(.venv)` aparece no começo da linha.

> **Pense assim:** o `manage.py` é o **controle remoto** do projeto. Cada comando é um botão: `python manage.py` + o nome do botão.

---

## 1. Terminal: andar pelas pastas

| Comando | Para que serve |
|---|---|
| `cd doce-lia-sistema` | Entra na pasta |
| `cd ..` | Volta uma pasta |
| `dir` | Lista o que tem na pasta (confira se o `manage.py` está ali) |
| `cls` | Limpa a tela do terminal |
| `copy db.sqlite3 db_backup.sqlite3` | Faz uma cópia de segurança do banco |

## 2. Python e ambiente virtual (o estojo)

| Comando | Para que serve |
|---|---|
| `py -0p` | Lista os Pythons instalados no computador |
| `python --version` | Mostra a versão do Python em uso (com o `.venv` ativo: a do ambiente) |
| `py -3.14 -m venv .venv` | Cria o ambiente virtual com o Python 3.14 |
| `.venv\Scripts\activate.bat` | Liga o ambiente (aparece `(.venv)`) |
| `deactivate` | Desliga o ambiente |
| `rmdir /s /q .venv` | Apaga o ambiente, para recriar (o código e o banco não são tocados) |

## 3. Pacotes (pip)

| Comando | Para que serve |
|---|---|
| `pip install -r requirements.txt` | Instala tudo o que o projeto precisa, de uma vez |
| `pip install "django==5.2.*"` | Instala só o Django 5.2 |
| `pip list` | Mostra os pacotes instalados no ambiente |
| `pip freeze > requirements.txt` | Anota no `requirements.txt` os pacotes e as versões que você tem |
| `python -m pip install --upgrade pip` | Atualiza o próprio pip |

## 4. Criar projeto e app (já feitos neste projeto)

| Comando | Para que serve |
|---|---|
| `django-admin startproject config .` | Cria o projeto (a pasta `config` e o `manage.py`) na pasta atual. O ponto no fim importa |
| `python manage.py startapp cardapio` | Cria um app novo (uma loja dentro do prédio). Depois, ponha o nome dele no `INSTALLED_APPS` e faça o `include` das URLs dele no `config/urls.py` |

## 5. Rodar e conferir

| Comando | Para que serve |
|---|---|
| `python manage.py runserver` | Liga o servidor em `http://127.0.0.1:8000/` |
| `Ctrl+C` | Desliga o servidor (faça isso antes de rodar outro comando) |
| `python manage.py check` | Procura erros de configuração sem ligar o servidor. O certo é `no issues (0 silenced)` |

## 6. Banco de dados e migrações

| Comando | Para que serve |
|---|---|
| `python manage.py makemigrations` | Lê o `models.py` e **escreve** a migração (a receita), ex.: `0001_initial.py`. Rode toda vez que mudar um model |
| `python manage.py sqlmigrate cardapio 0001` | **Mostra** o SQL que a migração vai rodar. Não muda nada no banco |
| `python manage.py migrate` | **Aplica** as migrações no `db.sqlite3`: cria ou muda as tabelas |
| `python manage.py showmigrations` | Lista as migrações: `[X]` já aplicada, `[ ]` falta aplicar |
| `python -m sqlite3 db.sqlite3 "SELECT ..."` | Roda um SQL direto no banco (precisa do Python 3.12 ou mais novo) |
| `python -X utf8 -m sqlite3 db.sqlite3 < sql\arquivo.sql` | Roda um arquivo `.sql` inteiro no banco |
| `python rodar_sql.py sql\arquivo.sql` | O mesmo, em qualquer Python 3, com a saída em forma de tabela |

**A ordem certa:** mudou o `models.py` → `makemigrations` → `migrate`. Rodou só o `migrate` e ele disse `No migrations to apply`? Faltou o `makemigrations`.

## 7. Admin e usuários

| Comando | Para que serve |
|---|---|
| `python manage.py createsuperuser` | Cria o usuário que entra em `/admin/` e pode tudo |
| `python manage.py changepassword <usuario>` | Troca a senha de um usuário (esqueceu a senha? é este) |

## 8. Para explorar

| Comando | Para que serve |
|---|---|
| `python manage.py shell` | Abre o Python já com o projeto carregado, para testar os models (Encontro 15) |
| `python manage.py help` | Lista todos os comandos do `manage.py` |
| `python manage.py help migrate` | Explica um comando e as opções dele |

---

## Os erros mais comuns

| O que apareceu | O que fazer |
|---|---|
| `can't open file '...manage.py'` | Você está na pasta errada: `cd` até a pasta do `manage.py` |
| `ModuleNotFoundError: No module named 'django'` | O `.venv` não está ativo (`activate.bat`) ou faltou o `pip install -r requirements.txt` |
| `Error: That port is already in use.` | Já tem um `runserver` ligado em outro terminal: feche com `Ctrl+C` |
| `You have 1 unapplied migration(s)` | Rode `python manage.py migrate` |
| `No changes detected` | O `models.py` não foi salvo, ou o app não está no `INSTALLED_APPS` |
| `No module named sqlite3.__main__` | Python 3.11 ou antigo: use o `rodar_sql.py` ou atualize o Python (README) |
| `Activate.ps1 não pode ser carregado` | O terminal é o PowerShell: abra um **cmd** |
