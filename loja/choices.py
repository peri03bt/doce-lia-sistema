# Ajuda: guia do professor E18
"""Opções da loja, nas classes de escolhas do próprio Django.

TextChoices = opções de texto · IntegerChoices = opções de número inteiro.
Decimal + models.Choices = opções de número com casas decimais (dinheiro e quilo).
Cada opção tem o valor que vai para o banco e o rótulo que aparece na tela.
"""
from decimal import Decimal

from django.db import models


class Forma(models.TextChoices):
    ENTREGA = "entrega", "Entrega"
    RETIRADA = "retirada", "Retirada"


class TaxaEntrega(Decimal, models.Choices):
    """RN06: a taxa de cada zona. O nome de cada opção é o mesmo da Zona."""
    ZONA_1 = "6.00", "R$ 6,00"
    ZONA_2 = "8.00", "R$ 8,00"
    ZONA_3 = "10.00", "R$ 10,00"


class Zona(models.IntegerChoices):
    ZONA_1 = 1, "Zona 1 (R$ 6,00)"
    ZONA_2 = 2, "Zona 2 (R$ 8,00)"
    ZONA_3 = 3, "Zona 3 (R$ 10,00)"

    @property
    def taxa(self):
        """Zona.ZONA_2.taxa -> Decimal('8.00')"""
        return TaxaEntrega[self.name].value


class StatusEncomenda(models.TextChoices):
    RECEBIDA = "recebida", "Recebida"
    CONFIRMADA = "confirmada", "Confirmada"
    PRONTA = "pronta", "Pronta"
    ENTREGUE = "entregue", "Entregue"
    CANCELADA = "cancelada", "Cancelada"


class TamanhoBolo(Decimal, models.Choices):
    """RN04: o bolo de festa só sai em 1, 1,5, 2 ou 3 kg."""
    UM = "1", "1 kg"
    UM_E_MEIO = "1.5", "1,5 kg"
    DOIS = "2", "2 kg"
    TRES = "3", "3 kg"
