# Ajuda: guia do professor E21
"""Quem pode abrir a área da Dona Lia: só conta da equipe (is_staff)."""
from django.contrib import messages
from django.contrib.auth.mixins import UserPassesTestMixin
from django.shortcuts import redirect


class SoEquipeMixin(UserPassesTestMixin):
    """Sem login: vai para o login e volta depois (?next=). Cliente logado: volta para o início com aviso.

    Com o cadastro aberto, qualquer pessoa cria uma conta. Só login_required deixaria o cliente
    ver nome e telefone de todas as encomendas.
    """

    def test_func(self):
        return self.request.user.is_staff

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.warning(self.request, "Essa página é só da equipe da Doce Lia.")
            return redirect("inicio")
        return super().handle_no_permission()
