# Ajuda: ninguém
"""Views do cardápio, baseadas em classe (CBV): a página com a lista e o JSON para quem consome por API."""
from django.http import JsonResponse
from django.views import View
from django.views.generic import ListView

from .choices import Categoria
from .models import Produto

## CBV - Classed-based view
class CardapioView(ListView):
    """Produtos disponíveis; ?categoria=pote filtra por uma categoria."""

    template_name = "cardapio/cardapio.html"
    context_object_name = "produtos"

    def get_queryset(self):
        produtos = Produto.objects.filter(disponivel=True)
        categoria = self.request.GET.get("categoria", "")
        if categoria:
            produtos = produtos.filter(categoria=categoria)
        return produtos

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["categorias"] = Categoria.choices
        contexto["categoria"] = self.request.GET.get("categoria", "")
        return contexto


class CardapioJsonView(View):
    def get(self, request, *args, **kwargs):
        # O JSON não sabe o que é um QuerySet: cada produto vira um dicionário.
        produtos = [
            {
                "id": produto.id,
                "nome": produto.nome,
                "categoria": produto.categoria,
                "descricao": produto.descricao,
                "preco": produto.preco,  # Decimal: o JsonResponse envia como texto ("9.00")
            }
            for produto in Produto.objects.all()
        ]
        return JsonResponse({"produtos": produtos, "qtd_produtos": len(produtos)})
