from django.contrib import admin

from .models import Produto



@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ["nome", "categoria", "preco", "unidade", "so_sao_joao", "disponivel"]
    list_filter = ["categoria", "disponivel", "so_sao_joao"]
    search_fields = ["nome", "descricao"]
    list_editable = ["preco", "disponivel"]