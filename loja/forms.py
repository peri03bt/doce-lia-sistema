# Ajuda: guia do professor E21
"""Formulários da encomenda: um ModelForm (grava a Encomenda), um Form (dados do item) e a quantidade do carrinho."""
from decimal import Decimal

from django import forms

from cardapio.choices import Categoria
from cardapio.models import Produto

from .choices import Forma, TamanhoBolo, Zona
from .formatos import formatar_cep, formatar_telefone
from .models import Encomenda


class EncomendaForm(forms.ModelForm):
    cep = forms.CharField(
        label="CEP",
        required=False,
        help_text=("Opcional. A API de CEP da loja sugere rua, bairro e município. "
                   "Confira, complete o endereço e informe número e complemento; o CEP não é salvo no pedido."),
        widget=forms.TextInput(attrs={
            "placeholder": "Ex.: 12345-678",
            "data-mascara": "cep",
            "data-busca-cep": "",
            "data-url-cep": "/api/cep/",
            "inputmode": "numeric",
            "autocomplete": "postal-code",
            "maxlength": "9",
        }),
    )

    class Meta:
        model = Encomenda
        fields = ["nome", "telefone", "data_entrega", "forma", "zona", "endereco", "sem_lactose"]
        labels = {
            "nome": "Nome",
            "telefone": "Telefone",
            "data_entrega": "Data de entrega",
            "forma": "Entrega ou retirada",
            "zona": "Zona da entrega",  
            "endereco": "Endereço da entrega",
            "sem_lactose": "Versão sem lactose",
        }
        help_texts = {
            "nome": "Para chamar você pelo nome.",
            "telefone": "Para avisar quando o pedido estiver pronto.",
            "data_entrega": "Para saber quando preparar.",
            "zona": "A taxa depende da zona. Só para entrega.",
            "endereco": "Para levar até a sua porta. Só para entrega.",
            "sem_lactose": "O preço não muda.",
        }
        widgets = {
            "nome": forms.TextInput(attrs={"placeholder": "Ex.: Maria da Silva", "autocomplete": "name"}),
            "telefone": forms.TextInput(attrs={"placeholder": "(11) 91234-5678", "data-mascara": "telefone",
                                               "inputmode": "tel", "autocomplete": "tel", "maxlength": "15"}),
            "data_entrega": forms.DateInput(attrs={"type": "date", "placeholder": "dd/mm/aaaa"}, format="%Y-%m-%d"),
            "endereco": forms.TextInput(attrs={"placeholder": "Ex.: Rua Exemplo, 100, apto 12 · Centro",
                                               "autocomplete": "street-address"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.order_fields(["nome", "telefone", "data_entrega", "forma", "zona", "cep", "endereco", "sem_lactose"])
        self.fields["forma"].choices = [("", "Escolha entrega ou retirada")] + Forma.choices
        self.fields["zona"].choices = [("", "Escolha a zona")] + Zona.choices

    def clean_telefone(self):
        return formatar_telefone(self.cleaned_data["telefone"])

    def clean_cep(self):
        return formatar_cep(self.cleaned_data["cep"])

    def clean(self):
        dados = super().clean()
        if dados.get("forma") == Forma.ENTREGA:
            if not dados.get("zona"):
                self.add_error("zona", "Escolha a zona da entrega.")
            if not dados.get("endereco"):
                self.add_error("endereco", "Informe o endereço da entrega.")
        else:
            dados["zona"] = None
            dados["endereco"] = ""
        return dados


class ItemForm(forms.Form):
    produto = forms.ModelChoiceField(queryset=Produto.objects.filter(disponivel=True), empty_label="Escolha o produto")
    sabor = forms.CharField(max_length=60, required=False,
                            widget=forms.TextInput(attrs={"placeholder": "Ex.: chocolate com morango"}))
    quantidade = forms.IntegerField(min_value=1, max_value=50, widget=forms.NumberInput(attrs={"placeholder": "Ex.: 2"}))
    kg = forms.TypedChoiceField(choices=[("", "Escolha o tamanho")] + TamanhoBolo.choices, coerce=Decimal, empty_value=None,
                                required=False, label="Tamanho (só bolo de festa)")

    def clean(self):
        dados = super().clean()
        produto = dados.get("produto")
        if produto and produto.categoria == Categoria.FESTA and not dados.get("kg"):
            self.add_error("kg", "Escolha o tamanho do bolo de festa.")
        elif produto and produto.categoria != Categoria.FESTA:
            dados["kg"] = None
        return dados


class AdicionarAoCarrinhoForm(forms.Form):
    """Botão Adicionar ao carrinho, um por cartão do cardápio. Acima de 50 o carrinho segura em 50."""

    quantidade = forms.IntegerField(min_value=1, initial=1, widget=forms.NumberInput(
        attrs={"placeholder": "Ex.: 2", "min": "1", "max": "50", "inputmode": "numeric"}))


class DiaDoPainelForm(forms.Form):
    """O dia que o painel mostra (?data=2030-03-10). Vazio ou inválido: o painel abre no dia de hoje."""

    data = forms.DateField(label="Data de entrega", widget=forms.DateInput(
        attrs={"type": "date", "placeholder": "dd/mm/aaaa"}, format="%Y-%m-%d"))
