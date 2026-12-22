"""Formatos de campos com máscara, conferidos no servidor.

A máscara do navegador (static/js/mascaras.js) ajuda quem digita; aqui o servidor confere de novo,
porque o JavaScript pode estar desligado. Cada função aqui é a irmã de uma máscara de lá.
"""
import re

from django.core.exceptions import ValidationError


def digitos(valor):
    return re.sub(r"\D", "", valor or "")


def formatar_telefone(valor):
    """Aceita 10 ou 11 dígitos (com DDD) e devolve (11) 91234-5678 ou (11) 3123-4567."""
    d = digitos(valor)
    if len(d) not in (10, 11):
        raise ValidationError("Informe o telefone com DDD, por exemplo (11) 91234-5678.")
    meio = 7 if len(d) == 11 else 6
    return f"({d[:2]}) {d[2:meio]}-{d[meio:]}"


def formatar_cep(valor):
    """Aceita oito dígitos e devolve o CEP no formato 00000-000."""
    if not re.fullmatch(r"[0-9]{5}-?[0-9]{3}", valor or ""):
        raise ValidationError("Informe um CEP com oito dígitos, por exemplo 00000-000.")
    d = digitos(valor)
    return f"{d[:5]}-{d[5:]}"
