# Imagem do Doce Lia para o Azure Container Apps (produção).
# O que muda entre ambientes vem das variáveis DJANGO_* (ver docs/deploy-e-ambientes.md), nunca daqui.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# requirements antes do código: se só o código mudou, o Docker reaproveita a camada dos pacotes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Junta o static na imagem (o WhiteNoise serve). A chave abaixo serve só para este passo:
# a de produção chega pela variável DJANGO_SECRET_KEY quando o container sobe.
RUN DJANGO_SECRET_KEY=so-para-o-collectstatic python manage.py collectstatic --noinput

# Usuário sem poder de administrador dentro do container
RUN useradd --create-home doce && mkdir -p /app/media && chown -R doce /app/media
USER doce

EXPOSE 8000

# Ao subir: aplica as migrações no banco e liga o gunicorn na porta 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi --bind 0.0.0.0:8000 --workers 2 --timeout 60 --access-logfile -"]
