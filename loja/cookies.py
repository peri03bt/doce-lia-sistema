# Ajuda: guia do professor E20
"""Cookies da Doce Lia: o aviso e as preferências que o site lembra (Encontro 19).

LGPD: só opções do cardápio e da encomenda, nunca nome, telefone, endereço, sabor (texto livre) ou
sem lactose (dado de saúde é sensível). Preferência só se grava com aviso_cookies=sim, e todo valor
lido é conferido, porque o cookie mora no navegador e o cliente pode trocar. LGPD
"""
from cardapio.choices import Categoria
from cardapio.models import Produto

from .choices import Forma, TamanhoBolo, Zona

COOKIE_AVISO = "aviso_cookies"            # a resposta ao aviso: "sim" ou "nao"; é necessário, não pede aceite
COOKIE_ZONA = "zona_preferida"            # 1, 2 ou 3
COOKIE_FORMA = "forma_preferida"          # entrega ou retirada
COOKIE_PRODUTO = "produto_preferido"      # id de um produto disponível
COOKIE_TAMANHO = "tamanho_preferido"      # 1, 1.5, 2 ou 3 (kg do bolo de festa)
COOKIE_CATEGORIA = "categoria_preferida"  # pote, festa ou sao_joao (filtro do cardápio)
PREFERENCIAS = (COOKIE_ZONA, COOKIE_FORMA, COOKIE_PRODUTO, COOKIE_TAMANHO, COOKIE_CATEGORIA)

DIAS = 60 * 60 * 24  # max_age conta em segundos
VALIDADE_AVISO = 180 * DIAS
VALIDADE_PREFERENCIA = 90 * DIAS


def aceitou_cookies(request):
    return request.COOKIES.get(COOKIE_AVISO) == "sim"


def como_texto(valores):
    """O cookie é sempre texto: Zona.values (1, 2, 3) vira {"1", "2", "3"} para comparar."""
    return {str(valor) for valor in valores}


def ler_preferencia(request, nome, validos):
    """Devolve o valor do cookie só se ele estiver entre os válidos; senão None."""
    valor = request.COOKIES.get(nome)
    return valor if valor in validos else None


def gravar_preferencia(request, resposta, nome, valor):
    """Grava no objeto da resposta, e só com o aceite. Valor vazio (retirada sem zona, pote sem tamanho) não grava."""
    if aceitou_cookies(request) and valor not in (None, ""):
        resposta.set_cookie(nome, str(valor), max_age=VALIDADE_PREFERENCIA, samesite="Lax")


def apagar_preferencias(resposta):
    for nome in PREFERENCIAS:
        resposta.delete_cookie(nome)


def encomenda_lembrada(request):
    """Valores iniciais do EncomendaForm a partir dos cookies."""
    return {
        "forma": ler_preferencia(request, COOKIE_FORMA, como_texto(Forma.values)),
        "zona": ler_preferencia(request, COOKIE_ZONA, como_texto(Zona.values)),
    }


def item_lembrado(request):
    """Valores iniciais do ItemForm a partir dos cookies. Produto que saiu do cardápio não volta marcado."""
    disponiveis = como_texto(Produto.objects.filter(disponivel=True).values_list("pk", flat=True))
    return {
        "produto": ler_preferencia(request, COOKIE_PRODUTO, disponiveis),
        "kg": ler_preferencia(request, COOKIE_TAMANHO, como_texto(TamanhoBolo.values)),
    }


def lembrar_encomenda(request, resposta, encomenda):
    """Depois da encomenda gravada (pela página de encomenda ou pelo carrinho): guarda forma e zona."""
    gravar_preferencia(request, resposta, COOKIE_FORMA, encomenda.forma)
    gravar_preferencia(request, resposta, COOKIE_ZONA, encomenda.zona)


def lembrar_item(request, resposta, item):
    """Depois da encomenda de um item só: guarda produto e tamanho. item é o cleaned_data do ItemForm."""
    gravar_preferencia(request, resposta, COOKIE_PRODUTO, item["produto"].pk)
    gravar_preferencia(request, resposta, COOKIE_TAMANHO, item["kg"])


def categoria_lembrada(request):
    return ler_preferencia(request, COOKIE_CATEGORIA, como_texto(Categoria.values))
