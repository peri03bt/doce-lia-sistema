"""Regras puras das contas: sem banco, sem cache e sem pedido."""

# Limite de tentativas no login (M3).
MAXIMO_DE_FALHAS = 5
MINUTOS_DE_BLOQUEIO = 15


def login_bloqueado(falhas):
    """True a partir da 5ª senha errada seguida."""
    return falhas >= MAXIMO_DE_FALHAS
