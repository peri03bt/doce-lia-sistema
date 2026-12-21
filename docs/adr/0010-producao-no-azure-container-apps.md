# ADR 0010 — A produção roda no Azure Container Apps enquanto o App Service não tem cota

Data: 2026-12-21 · Status: aceito · Commits/Branch: main

## 1. Contexto
O ADR 0009 escolheu o Azure App Service (plano B1). A assinatura da turma ficou com cota 0 de instâncias B1 na região Brazil South, mesmo com cartão e pagamento conforme o uso; o pedido de aumento ao suporte não tinha resposta. O site precisava ir ao ar no mesmo dia para a equipe treinar o fluxo de branch → PR → CI → merge → deploy.

## 2. Decisão
- Hospedagem: **Azure Container Apps** (plano de consumo), app `doce-lia` no grupo `rg-doce-lia`, com o mesmo PostgreSQL do ADR 0009.
- O projeto ganha um `Dockerfile`: `collectstatic` na construção da imagem; `migrate` e `gunicorn` (porta 8000) quando o container sobe.
- A imagem fica no **GitHub Container Registry** (`ghcr.io`), de graça para repositório público.
- `.github/workflows/deploy.yml`: cada push na `main` (ou seja, cada merge de PR) gera a imagem e troca a do site. O login no Azure é por OIDC (variáveis `AZURE_*` do repositório), sem senha guardada no GitHub.
- Configuração só por variáveis `DJANGO_*`, como antes. Chave e senha do banco ficam como *secrets* do Container App.

## 3. Alternativas descartadas
- **Esperar a cota do B1**: o site não sairia no dia.
- **Outros planos do App Service (S1, P0v3)**: mais caros que o necessário para a turma.
- **Azure Container Registry**: cobra por mês; o `ghcr.io` resolve sem custo.
- **Senha de serviço do Azure como secret do GitHub (`AZURE_CREDENTIALS`)**: funciona, mas é uma senha a mais para vazar e expirar; o OIDC não guarda segredo.

## 4. Consequências
- Sem `WEBSITE_HOSTNAME` (é variável do App Service): `DJANGO_ALLOWED_HOSTS` e `DJANGO_CSRF_TRUSTED_ORIGINS` recebem o endereço `*.azurecontainerapps.io` do app.
- **As fotos enviadas pelo admin somem quando o container é recriado** (a cada deploy). Para guardar, montar um compartilhamento do Azure Files em `DJANGO_MEDIA_ROOT` ou ir para o Blob Storage.
- Com zero réplicas fora de uso, a primeira visita depois de um tempo parado demora alguns segundos.
- Quando a cota do B1 sair, voltar ao App Service é trocar o lugar de publicação; o código continua o mesmo.

## 5. Verificação
2026-12-21: imagem construída pelo `deploy.yml`, site no ar com o PostgreSQL do Azure.
