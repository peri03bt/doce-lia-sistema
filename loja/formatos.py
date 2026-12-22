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
    """Aceita CEP vazio ou oito dígitos e devolve o formato 00000-000."""
    d = digitos(valor)
    if not d:
        return ""
    if len(d) != 8:
        raise ValidationError("Informe um CEP com 8 números, por exemplo 12345-678.")
    return f"{d[:5]}-{d[5:]}"
