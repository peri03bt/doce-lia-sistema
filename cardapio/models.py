from django.db import models
from django.utils.text import slugify

from .choices import Categoria


FOTOS_PRODUTOS = frozenset({
    "bolo-de-pote",
    "bolo-de-pote-de-chocolate",
    "bolo-de-pote-de-doce-de-leite",
    "bolo-de-pote-de-limao",
    "bolo-de-pote-de-maracuja",
    "bolo-de-pote-de-ninho-com-morango",
    "bolo-de-pote-de-pacoca",
    "bolo-de-pote-de-prestigio",
    "bolo-de-pote-red-velvet",
    "bolo-de-festa",
    "bolo-de-festa-de-abacaxi-com-coco",
    "bolo-de-festa-de-chocolate",
    "bolo-de-festa-de-doce-de-leite-com-nozes",
    "bolo-de-festa-de-morango",
    "bolo-de-festa-de-ninho-com-nutella",
    "bolo-de-festa-de-prestigio",
    "bolo-de-festa-floresta-negra",
    "arroz-doce",
    "bolo-de-mandioca",
    "bolo-de-milho",
    "canjica",
    "cuscuz-doce",
    "pamonha-doce",
    "pe-de-moleque",
    "quentao-sem-alcool",
})

class Produto(models.Model):
    nome = models.CharField("nome", max_length=80)
    categoria = models.CharField("categoria", max_length=10, choices=Categoria.choices)
    descricao = models.TextField("descrição", blank=True)
    imagem = models.ImageField("imagem", upload_to="produtos/", blank=True, default="")
    preco = models.DecimalField("preço", max_digits=7, decimal_places=2)
    unidade = models.CharField("unidade", max_length=20, default="unidade")
    so_sao_joao = models.BooleanField("só no São João", default=False)
    disponivel = models.BooleanField("disponível", default=True)

    class Meta:
        verbose_name = "produto"
        verbose_name_plural = "produtos"
        ordering = ["categoria", "nome"]

    def __str__(self):
        return self.nome

    def preco_formatado(self):
        return f"R$ {self.preco:.2f}".replace(".", ",")

    def foto_id(self):
        """Identificador da foto ilustrativa, quando existe no catálogo estático."""
        identificador = slugify(self.nome)
        return identificador if identificador in FOTOS_PRODUTOS else ""

    def ilustracao(self):
        """Desenho genérico da categoria, usado quando não há ilustração específica."""
        return f"img/{self.categoria}.svg"

    def foto_id(self):
        """Identificador da foto ilustrativa, quando existe no catálogo estático."""
        identificador = slugify(self.nome)
        return identificador if identificador in FOTOS_PRODUTOS else ""

# Create your models here