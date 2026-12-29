# Ajuda: guia do professor E20
"""Confere a data da encomenda contra o produto (RN01, RN02, RN03, RN07).

No E17 este arquivo lia o request.POST campo a campo. No E18 os formulários
(forms.py) fazem essa parte; aqui fica o que depende do produto e do banco.
"""
from datetime import date

from cardapio.choices import Categoria

from .feriados import feriados_do_ano
from .models import bolos_de_festa_no_dia
from .regras import LIMITE_FESTA_POR_DIA, cabe_no_dia, data_valida, dias_minimos, epoca_sao_joao


def erros_de_data(produto, data_entrega, quantidade, hoje=None):
    hoje = hoje or date.today()
    erros = []
    if produto.so_sao_joao and not epoca_sao_joao(data_entrega):
        erros.append(f"{produto.nome} só pode ser entregue em maio ou junho.")
    elif not data_valida(produto.categoria, data_entrega, hoje):
        minimo = dias_minimos(produto.categoria, data_entrega)
        erros.append(f"{produto.nome}: a entrega precisa de pelo menos {minimo} dia(s) de antecedência.")
    if produto.categoria == Categoria.FESTA:
        ja = bolos_de_festa_no_dia(data_entrega)
        if not cabe_no_dia(ja, quantidade):
            erros.append(f"Já temos {ja} bolo(s) de festa nesse dia; o limite é {LIMITE_FESTA_POR_DIA}.")
    return erros


def erro_de_feriado(data_entrega):
    """RN11: não há entrega nem retirada em feriado nacional. Devolve a mensagem ou None."""
    nome = feriados_do_ano(data_entrega.year).get(data_entrega)
    if nome:
        return f"Não entregamos em feriados ({nome}). Escolha outro dia."
    return None


def data_aceita_para_itens(form, itens):
    """Confere a data contra cada item (produto e quantidade) e marca os erros no campo da data.

    Devolve True se está tudo certo. Serve à encomenda de um item e ao carrinho (Encontro 20).
    """
    data_entrega = form.cleaned_data["data_entrega"]
    erros = []
    for produto, quantidade in itens:
        erros += erros_de_data(produto, data_entrega, quantidade)
    feriado = erro_de_feriado(data_entrega)  # fora do laço: o aviso é um só, não um por item
    if feriado:
        erros.append(feriado)
    for erro in erros:
        form.add_error("data_entrega", erro)
    return not erros


def data_aceita(form, item):
    """A encomenda de um item só: o ItemForm."""
    return data_aceita_para_itens(form, [(item.cleaned_data["produto"], item.cleaned_data["quantidade"])])
