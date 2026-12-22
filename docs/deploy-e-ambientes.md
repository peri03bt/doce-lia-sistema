Estado: vigente · Atualizado: 2026-12-21 · Verificado contra: ef29362 (com as mudanças de produção ainda fora do commit)

# Deploy e ambientes — Doce Lia

O mesmo código roda em dois lugares. O que muda entre eles vem só das **variáveis de ambiente** (`.env` no computador; "Variáveis de ambiente" do App Service no Azure). Decisão e alternativas: `docs/adr/0009-deploy-no-azure-com-postgresql.md`.

**Hoje (2026-12-21) a produção roda no Azure Container Apps**, porque a assinatura não tem cota do App Service B1: ver a seção "Produção atual: Azure Container Apps" e o `docs/adr/0010-producao-no-azure-container-apps.md`.

## Os dois ambientes

| | Desenvolvimento (computador) | Produção (Azure App Service, Linux) |
|---|---|---|
| Servidor | `python manage.py runserver` | `gunicorn` (o App Service acha o `config/wsgi.py` sozinho) |
| Banco | SQLite (`db.sqlite3`), com `DJANGO_DB_HOST` vazio | Azure Database for PostgreSQL (Flexible Server), com `DJANGO_DB_*` preenchidas |
| Static (CSS, JS, imagens do site) | `runserver` | WhiteNoise, depois do `collectstatic` (pasta `staticfiles/`) |
| Fotos dos produtos (`media/`) | pasta `media/` do projeto | `/home/media` (`DJANGO_MEDIA_ROOT`): a pasta `/home` sobrevive a um deploy novo |
| HTTPS | não há | certificado do `*.azurewebsites.net`, com `DJANGO_HTTPS=True` |
| `DEBUG` | `True` | `False` |

## Variáveis de ambiente

Modelo comentado: `.env.example`. Todas são lidas em `config/settings.py`.

| Variável | Para que serve | Produção (Azure) |
|---|---|---|
| `DJANGO_SECRET_KEY` | chave que assina sessão, cookies e tokens; sem ela o projeto não sobe | chave nova, gerada só para produção |
| `DJANGO_DEBUG` | `True` mostra o erro detalhado; nunca em produção | `False` |
| `DJANGO_ALLOWED_HOSTS` | domínios que o site aceita | vazio (o `WEBSITE_HOSTNAME` entra sozinho) ou domínio próprio |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | origens `https://` aceitas no POST dos formulários | vazio (o `https://` + `WEBSITE_HOSTNAME` entra sozinho) |
| `WEBSITE_HOSTNAME` | criada **pelo Azure**, com o endereço do site | não preencher |
| `DJANGO_HTTPS` | liga redirecionamento para HTTPS, cookies seguros e HSTS (1 hora) | `True` |
| `DJANGO_DB_HOST` | vazio = SQLite; preenchido = PostgreSQL | `<servidor>.postgres.database.azure.com` |
| `DJANGO_DB_PORT` / `DJANGO_DB_NAME` | porta e nome do banco | `5432` / `doce_lia` |
| `DJANGO_DB_USER` / `DJANGO_DB_PASSWORD` | usuário e senha do banco | os do servidor criado no Azure |
| `DJANGO_DB_SSLMODE` | criptografia da conexão com o banco | `require` (o Azure exige) |
| `DJANGO_MEDIA_ROOT` | pasta das fotos enviadas | `/home/media` |

## Peças de produção no código

| Peça | Onde | Por quê |
|---|---|---|
| `STATIC_ROOT` e `STORAGES` | `config/settings.py` | `collectstatic` junta o static de todos os apps (o admin incluído) em `staticfiles/`; WhiteNoise serve comprimido. Usa `CompressedStaticFilesStorage` (sem manifest) para os testes rodarem sem `collectstatic` |
| `WhiteNoiseMiddleware` | `config/settings.py::MIDDLEWARE`, logo depois do `SecurityMiddleware` | com `DEBUG=False` o Django não serve static |
| `SECURE_PROXY_SSL_HEADER` | `config/settings.py` | o HTTPS termina no proxy do Azure; sem isso o `SECURE_SSL_REDIRECT` entra em laço |
| rota `media/` com `django.views.static.serve` | `config/urls.py` | WhiteNoise não serve upload; numa loja pequena o Django dá conta (site grande: Azure Blob Storage) |
| `templates/500.html` | sem `extends "base.html"` | o erro pode vir do banco ou do context processor do carrinho, que o `base.html` usa |
| testes | `config/tests.py` | media com `DEBUG=False` e página 500 |

## Conferir antes de publicar

```bash
python manage.py test                                    # OK
python manage.py makemigrations --check --dry-run       # No changes detected
# com as variáveis de produção no terminal (DJANGO_DEBUG=False, DJANGO_HTTPS=True, WEBSITE_HOSTNAME=...):
python manage.py check --deploy    # sobra só o W021 (preload do HSTS), de propósito: endereço temporário
python manage.py collectstatic --noinput
pip-audit -r requirements.txt
```

Testado em 2026-12-14: 94 testes OK no SQLite e no PostgreSQL 17 (Docker), com Django 5.2.20, `collectstatic` com 138 arquivos e `check --deploy` com 1 aviso (W021).

## Produção atual: Azure Container Apps

| Peça | Onde | O que faz |
|---|---|---|
| `Dockerfile` | raiz | Python 3.14; instala o `requirements.txt`, roda o `collectstatic`; ao subir, `migrate` e `gunicorn` na porta 8000 |
| `.dockerignore` | raiz | deixa fora da imagem `.env`, `db.sqlite3`, `media/`, `.venv/` e `.git/` |
| `.github/workflows/deploy.yml` | GitHub Actions | a cada push na `main`: imagem nova em `ghcr.io/peri03bt/doce-lia-sistema` e troca da imagem do app `doce-lia` |
| app `doce-lia` | grupo `rg-doce-lia`, Brazil South | variáveis `DJANGO_*` como na tabela acima; `DJANGO_SECRET_KEY` e `DJANGO_DB_PASSWORD` como *secrets* do app |

Diferenças para o App Service:
- Não existe `WEBSITE_HOSTNAME`: `DJANGO_ALLOWED_HOSTS` e `DJANGO_CSRF_TRUSTED_ORIGINS` levam o endereço do app (`doce-lia.<...>.brazilsouth.azurecontainerapps.io`).
- `DJANGO_MEDIA_ROOT=/app/media`: as fotos enviadas somem a cada deploy, até montar um Azure Files nessa pasta.
- O fluxo da equipe é: branch → PR → CI verde → 1 aprovação → merge → `deploy.yml` → site atualizado em poucos minutos.

## Como ver o log em produção

Os logs do Django e da aplicação são enviados para o console, com nível mínimo `INFO` (`config/settings.py::LOGGING`). No Azure Container Apps, abra o recurso `doce-lia`, entre em **Monitoramento → Logs** e consulte os logs do contêiner (`ContainerAppConsoleLogs_CL`, quando a saída estiver configurada no workspace do Log Analytics). Também é possível abrir **Monitoramento → Métricas** ou a área de logs ao vivo do recurso, conforme o plano e a configuração da conta.

Na saída do contêiner, procure pelo texto `encomenda N criada`, trocando `N` pelo número desejado. Esse registro contém só o identificador da encomenda; não registra nome, telefone, endereço ou outros dados pessoais.

## Pontos de atenção

- **Trocar SQLite por PostgreSQL não leva os dados.** O banco novo começa vazio: `migrate`, `createsuperuser` e os produtos de novo pelo admin (ou `dumpdata`/`loaddata`, só com dados fictícios).
- **`DJANGO_HTTPS=True` no computador** manda o `runserver` para `https://`, que ele não tem. Localmente, deixe `False`.
- **Plano gratuito tem prazo.** O crédito do teste do Azure acaba; desligar ou excluir o grupo de recursos no fim evita cobrança.
- **`gunicorn` não roda no Windows.** Ele só é usado no Azure (Linux); no computador continua o `runserver`.
