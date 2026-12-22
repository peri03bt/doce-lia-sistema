# Ajuda: guia do professor E20
"""O carrinho na sessão (Encontro 20).

A sessão mora no servidor (tabela django_session); o navegador leva só o cookie sessionid.
Na sessão vai só JSON: a lista de linhas {"produto": id, "qtd": n}, nunca o objeto Produto.
Bolo de festa não entra: precisa de tamanho e segue pela página de encomenda.
"""
from django.db import transaction

from cardapio.choices import Categoria
from cardapio.models import Produto

from .models import ItemEncomenda

CHAVE_DA_SESSAO = "carrinho"
CHAVE_NOMES_DA_SESSAO = "carrinho_nomes"
QUANTIDADE_MAXIMA = 50  # por produto, o mesmo limite do ItemForm


def cabe_no_carrinho(produto):
    return produto.disponivel and produto.categoria != Categoria.FESTA


class Carrinho:
    def __init__(self, request):
        self.sessao = request.session
        self.linhas = self.sessao.get(CHAVE_DA_SESSAO, [])
        self.nomes_removidos = []
        self._nomes = self.sessao.get(CHAVE_NOMES_DA_SESSAO, {})

    def linha_do(self, produto_id):
        for linha in self.linhas:
            if linha["produto"] == produto_id:  # compara número com número: guarde sempre o id, não o objeto
                return linha
        return None

    def somar(self, produto, quantidade):
        """Soma a quantidade na linha do produto (ou cria a linha), até o máximo."""
        linha = self.linha_do(produto.id)
        if linha is None:
            linha = {"produto": produto.id, "qtd": 0}
            self.linhas.append(linha)
        linha["qtd"] = min(linha["qtd"] + quantidade, QUANTIDADE_MAXIMA)
        self.sessao[CHAVE_DA_SESSAO] = self.linhas  # reatribui: assim o Django percebe que a sessão mudou
        nomes = self.sessao.get(CHAVE_NOMES_DA_SESSAO, {})
        nomes[str(produto.id)] = produto.nome
        self.sessao[CHAVE_NOMES_DA_SESSAO] = nomes

    def itens(self):
        """Cada linha vira um ItemEncomenda, ainda sem gravar. Produto apagado, em falta ou de festa fica de fora."""
        produtos = Produto.objects.in_bulk([linha["produto"] for linha in self.linhas])  # uma consulta só
        itens = []
        linhas_validas = []
        for linha in self.linhas:
            produto = produtos.get(linha["produto"])
            if produto is not None and cabe_no_carrinho(produto):
                itens.append(ItemEncomenda(
                    produto=produto, preco_unitario=produto.preco, quantidade=linha["qtd"]
                ))
                linhas_validas.append(linha)
            else:
                nome = produto.nome if produto is not None else self._nomes.get(str(linha["produto"]))
                self.nomes_removidos.append(nome or "Produto removido")
                self._nomes.pop(str(linha["produto"]), None)
        if len(linhas_validas) != len(self.linhas):
            self.linhas = linhas_validas
            self.sessao[CHAVE_DA_SESSAO] = self.linhas
            self.sessao[CHAVE_NOMES_DA_SESSAO] = self._nomes
        return itens

    def esvaziar(self):
        self.sessao.pop(CHAVE_DA_SESSAO, None)  # pop, e não del: não quebra se o carrinho já estava vazio
        self.sessao.pop(CHAVE_NOMES_DA_SESSAO, None)

    @transaction.atomic
    def finalizar(self, form, itens):
        """Grava a encomenda e todos os itens, tudo ou nada, e esvazia o carrinho."""
        encomenda = form.save()
        for item in itens:
            item.encomenda = encomenda
            item.preco_unitario = item.produto.preco
        ItemEncomenda.objects.bulk_create(itens)
        self.esvaziar()
        return encomenda


def soma_dos_itens(itens):
    """Soma dos subtotais, sem a taxa: a taxa depende da forma e da zona, escolhidas ao finalizar."""
    return sum((item.subtotal() for item in itens), 0)


def quantidade_dos_itens(itens):
    """Quantas unidades há no carrinho, somando as linhas: é o número do contador do botão flutuante."""
    return sum(item.quantidade for item in itens)
