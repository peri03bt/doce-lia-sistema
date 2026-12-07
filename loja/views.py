# Ajuda: guia do professor E19
"""Views da loja, todas baseadas em classe (CBV): cada página escolhe a classe genérica do Django que já faz o trabalho."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import DetailView, ListView, TemplateView

from cardapio.models import Produto

from .conferir import data_aceita
from .cookies import (COOKIE_AVISO, VALIDADE_AVISO, apagar_preferencias, encomenda_lembrada, item_lembrado,
                      lembrar_encomenda)
from .forms import EncomendaForm, ItemForm
from .models import Encomenda, ItemEncomenda


class InicioView(TemplateView):
    template_name = "loja/inicio.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["destaques"] = Produto.objects.filter(disponivel=True)[:3]
        return contexto


class EncomendaView(TemplateView):
    """Dois formulários na mesma página: a encomenda (ModelForm) e o item (Form). Só grava se os dois e a data passarem."""

    template_name = "loja/encomenda.html"

    def get(self, request, *args, **kwargs):
        # Com o aceite, a encomenda abre com as escolhas da última vez (forma, zona, produto e tamanho).
        form = EncomendaForm(initial=encomenda_lembrada(request))
        item = ItemForm(initial=item_lembrado(request))
        return self.render_to_response({"form": form, "item": item})

    def post(self, request, *args, **kwargs):
        form = EncomendaForm(request.POST)
        item = ItemForm(request.POST)
        form_ok = form.is_valid()  # os dois rodam sempre, para mostrar todos os erros de uma vez
        item_ok = item.is_valid()
        if form_ok and item_ok and data_aceita(form, item):
            nova = form.save()
            ItemEncomenda.objects.create(encomenda=nova, **item.cleaned_data)
            messages.success(request, f"Encomenda nº {nova.id} recebida! Obrigada, {nova.nome}.")
            resposta = redirect("encomenda_ok", id=nova.id)
            lembrar_encomenda(request, resposta, nova, item.cleaned_data)  # o cookie vai neste mesmo objeto: um redirect novo perderia o Set-Cookie
            return resposta
        messages.error(request, "A encomenda não foi enviada. Confira os campos marcados.")
        return self.render_to_response({"form": form, "item": item})


class EncomendaOkView(DetailView):
    model = Encomenda
    pk_url_kwarg = "id"
    context_object_name = "encomenda"
    template_name = "loja/encomenda_ok.html"


class SobreView(TemplateView):
    template_name = "loja/sobre.html"


class PedidosView(LoginRequiredMixin, ListView):
    """Área da Dona Lia: só entra quem fez login. Lista as encomendas do banco, a mais nova primeiro."""

    template_name = "loja/pedidos.html"
    context_object_name = "pedidos"
    # Os itens e os produtos vêm junto: sem isso, cada linha da tabela faria duas consultas a mais.
    queryset = Encomenda.objects.prefetch_related("itens__produto").order_by("-criada_em")


class DesignSystemView(TemplateView):
    template_name = "loja/design_system.html"


class EntrarView(LoginView):
    """Login da área da Dona Lia, com o resultado em mensagem (toast)."""

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.GET.get("next"):
            messages.warning(request, "Sua conta não tem acesso a esta página.")
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, f"Olá, {form.get_user().get_username()}! Você entrou na área da Dona Lia.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Usuário ou senha errados. Maiúscula e minúscula fazem diferença.")
        return super().form_invalid(form)


class SairView(LogoutView):
    """Logout com aviso de saída (toast)."""

    def post(self, request, *args, **kwargs):
        resposta = super().post(request, *args, **kwargs)
        messages.info(request, "Você saiu da área da Dona Lia.")
        return resposta


class ResponderCookiesView(View):
    """Resposta ao aviso de cookies: grava aviso_cookies e volta para a página de onde o cliente veio. Só POST (GET dá 405)."""

    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        aceitou = request.POST.get("resposta") == "sim"
        destino = request.POST.get("proximo", "/")
        # O destino vem do formulário: só volta para dentro do próprio site, nunca para um endereço de fora.
        if not url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()}):
            destino = "/"
        resposta = redirect(destino)
        resposta.set_cookie(COOKIE_AVISO, "sim" if aceitou else "nao", max_age=VALIDADE_AVISO, samesite="Lax")
        if aceitou:
            messages.success(request, "Combinado: a próxima encomenda já vem com as suas escolhas marcadas.")
        else:
            apagar_preferencias(resposta)
            messages.info(request, "Tudo bem: não guardamos as suas escolhas.")
        return resposta
