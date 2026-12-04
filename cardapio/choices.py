from django.db import models



class Categoria(models.TextChoices):
    POTE = "pote", "Bolo de pote"
    FESTA = "festa", "Bolo de festa"
    SAO_JOAO = "sao_joao", "São João"