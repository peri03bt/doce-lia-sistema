from django.db import models

from .choices import Categoria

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

    def ilustracao(self):
        """Desenho da categoria em static/img/, para o produto que ainda não tem foto."""
        return f"img/{self.categoria}.svg"

# Create your models here