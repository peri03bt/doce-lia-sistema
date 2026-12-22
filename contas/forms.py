# Ajuda: guia do professor E21
"""Cadastro do cliente: o UserCreationForm do Django (usuário e senha duas vezes) com os campos do Usuario."""
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model

from loja.choices import Zona
from loja.formatos import formatar_telefone

from .models import Usuario


class CadastroForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = ["username", "first_name", "email", "telefone", "endereco", "zona"]
        labels = {
            "username": "Usuário",
            "first_name": "Nome",
            "email": "E-mail",
            "telefone": "Telefone",
            "endereco": "Endereço",
            "zona": "Zona da entrega",
        }
        help_texts = {
            "username": "Para entrar no site. Letras, números e @ . + - _",
            "email": "Opcional.",
            "endereco": "Opcional. Já vem preenchido na encomenda com entrega.",
            "zona": "Opcional. A taxa de entrega depende da zona.",
        }
        widgets = {
            "username": forms.TextInput(attrs={"placeholder": "Ex.: maria.silva", "autocomplete": "username"}),
            "first_name": forms.TextInput(attrs={"placeholder": "Ex.: Maria da Silva", "autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"placeholder": "Ex.: maria@exemplo.com", "autocomplete": "email"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(11) 91234-5678", "data-mascara": "telefone",
                                               "inputmode": "tel", "autocomplete": "tel", "maxlength": "15"}),
            "endereco": forms.TextInput(attrs={"placeholder": "Ex.: Rua Exemplo, 100, apto 12 · Centro",
                                               "autocomplete": "street-address"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Nome e telefone são o mínimo para a Dona Lia falar com o cliente; o resto é opcional.
        self.fields["first_name"].required = True
        self.fields["telefone"].required = True
        self.fields["zona"].choices = [("", "Escolha a zona")] + Zona.choices
        self.fields["password1"].widget.attrs["placeholder"] = "Pelo menos 8 caracteres"
        self.fields["password2"].widget.attrs["placeholder"] = "A mesma senha de novo"

    def clean_email(self):
     email = self.cleaned_data.get("email")

     if email:
        Usuario = get_user_model()

        if Usuario.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Este e-mail já está cadastrado.")

     return email

    def clean_telefone(self):
        return formatar_telefone(self.cleaned_data["telefone"])
