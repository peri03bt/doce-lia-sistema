# Ajuda: guia do professor E20
"""Dados que toda página recebe. Registrado em TEMPLATES (config/settings.py)."""
from .carrinho import Carrinho, quantidade_dos_itens, soma_dos_itens


def carrinho(request):
    """O carrinho da sessão em toda página, para o botão flutuante e o modal (templates/partials/_carrinho_flutuante.html).

    Carrinho vazio não consulta o banco: itens() só busca produto quando há linha na sessão.
    """
    itens = Carrinho(request).itens()
    return {
        "carrinho_itens": itens,
        "carrinho_soma": soma_dos_itens(itens),
        "carrinho_quantidade": quantidade_dos_itens(itens),
    }
