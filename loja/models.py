# Ajuda: guia do professor E21
"""Models da loja: a encomenda e os itens dela. O Produto mora no app cardapio."""
from django.conf import settings
from django.db import models
from django.db.models import Sum

from cardapio.choices import Categoria
from cardapio.models import Produto

from .choices import Forma, StatusEncomenda, Zona
from .regras import preco_item, status_permitidos, taxa_entrega, total_encomenda


class Encomenda(models.Model):
    nome = models.CharField(max_length=100)
    telefone = models.CharField(max_length=20)
    data_entrega = models.DateField()
    forma = models.CharField(max_length=10, choices=Forma.choices)
    zona = models.PositiveSmallIntegerField(null=True, blank=True, choices=Zona.choices)
    endereco = models.CharField(max_length=200, blank=True)
    sem_lactose = models.BooleanField(default=False)
    status = models.CharField(max_length=12, choices=StatusEncomenda.choices,
                              default=StatusEncomenda.RECEBIDA)
    criada_em = models.DateTimeField(auto_now_add=True)
    # Quem fez a encomenda logado fica ligado a ela; visitante sem conta deixa vazio (E21).
    # SET_NULL: apagar a conta não apaga a encomenda da Dona Lia.
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="encomendas")

    def taxa(self):
        return taxa_entrega(self.forma, self.zona)

    def total(self):
        return total_encomenda(self.itens.all(), self.forma, self.zona)

    def cancelada(self):
        return self.status == StatusEncomenda.CANCELADA

    def proximos_status(self):
        """RN09: os status que o painel oferece como botão. O template chama sem parênteses."""
        return status_permitidos(self.status)

    def __str__(self):
        return f"Encomenda {self.id} - {self.nome}" 


class ItemEncomenda(models.Model):
    encomenda = models.ForeignKey(Encomenda, on_delete=models.CASCADE, related_name="itens")
    produto = models.ForeignKey(Produto, on_delete=models.PROTECT)
    sabor = models.CharField(max_length=60, blank=True)
    quantidade = models.PositiveIntegerField()
    kg = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)

    def subtotal(self):
        return preco_item(self.produto.preco, self.quantidade, self.kg)

    def __str__(self):
        return f"{self.quantidade} x {self.produto.nome}"


def bolos_de_festa_no_dia(data):
    """RN02: soma os bolos de festa já encomendados para a data (cancelada não conta)."""
    itens = ItemEncomenda.objects.filter(encomenda__data_entrega=data, produto__categoria=Categoria.FESTA)
    itens = itens.exclude(encomenda__status=StatusEncomenda.CANCELADA)
    return itens.aggregate(total=Sum("quantidade"))["total"] or 0


def produto_mais_pedido_no_dia(encomendas):
    """Retorna o produto com maior soma de unidades; canceladas não entram."""
    totais = {}
    for encomenda in encomendas:
        if encomenda.status == StatusEncomenda.CANCELADA:
            continue
        for item in encomenda.itens.all():
            totais[item.produto.nome] = totais.get(item.produto.nome, 0) + item.quantidade
    if not totais:
        return None
    nome = sorted(totais, key=lambda produto: (-totais[produto], produto))[0]
    return {"nome": nome, "quantidade": totais[nome]}


def zona_mais_requisitada_no_dia(encomendas):
    """Retorna a zona de entrega com mais encomendas; canceladas não entram."""
    totais = {}
    for encomenda in encomendas:
        if (encomenda.status != StatusEncomenda.CANCELADA
                and encomenda.forma == Forma.ENTREGA
                and encomenda.zona is not None):
            totais[encomenda.zona] = totais.get(encomenda.zona, 0) + 1
    if not totais:
        return None
    numero = max(totais, key=lambda zona: (totais[zona], -zona))
    zona = Zona(numero)
    return {"nome": zona.label, "total": totais[numero]}
