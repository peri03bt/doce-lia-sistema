# Ajuda: guia do professor E18
from django.contrib import admin

from .models import Encomenda, ItemEncomenda


class ItemEncomendaInline(admin.TabularInline):
    model = ItemEncomenda
    extra = 0


@admin.register(Encomenda)
class EncomendaAdmin(admin.ModelAdmin):
    list_display = ("id", "nome", "data_entrega", "forma", "status")
    list_filter = ("status", "data_entrega")
    inlines = [ItemEncomendaInline]
