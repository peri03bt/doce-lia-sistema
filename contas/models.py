# Ajuda: guia do professor E21
"""O usuário do sistema: a Dona Lia (equipe) e o cliente que se cadastra no site.

AbstractUser já traz usuário, senha, nome, sobrenome, e-mail, is_staff e o resto do login.
O Usuario só acrescenta o que a encomenda precisa: telefone, endereço e zona.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models

from loja.choices import Zona


class Usuario(AbstractUser):
    telefone = models.CharField(max_length=20, blank=True)
    endereco = models.CharField("endereço", max_length=200, blank=True)
    zona = models.PositiveSmallIntegerField(null=True, blank=True, choices=Zona.choices)

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários"

    def __str__(self):
        return self.get_full_name() or self.username

    def dados_da_encomenda(self):
        """O que o formulário da encomenda já pode trazer preenchido para quem entrou."""
        return {"nome": self.get_full_name(), "telefone": self.telefone, "endereco": self.endereco, "zona": self.zona}
