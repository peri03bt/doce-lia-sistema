# Ajuda: guia do professor E21
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    """O admin de usuários do Django, com os três campos a mais do Usuario."""

    fieldsets = UserAdmin.fieldsets + (("Contato e entrega", {"fields": ["telefone", "endereco", "zona"]}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Contato e entrega", {"fields": ["telefone", "endereco", "zona"]}),)
    list_display = ("username", "first_name", "telefone", "is_staff")
