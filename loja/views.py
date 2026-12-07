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
from .choices import Zona
from .forms import EncomendaForm, ItemForm
from .models import Encomenda, ItemEncomenda

# Cookies da loja (Encontro 19). Só a zona, nunca nome, telefone ou endereço (LGPD: finalidade e necessidade).
COOKIE_AVISO = "aviso_cookies"    # a resposta ao aviso: "sim" ou "nao"
COOKIE_ZONA = "zona_preferida"    # só o número da zona, e só com o "sim"
DIAS = 60 * 60 * 24               # max_age conta em segundos


def zona_lembrada(request):
    """Lê o cookie zona_preferida; só vale uma zona que existe, porque o cookie vem do navegador e o cliente pode trocar."""
    zona = request.COOKIES.get(COOKIE_ZONA)
    return zona if zona in {str(valor) for valor in Zona.values} else None


def lembrar_zona(request, resposta, encomenda):
    """Guarda só o número da zona, e só se o cliente aceitou os cookies. Retirada não tem zona: nada a guardar."""
    if request.COOKIES.get(COOKIE_AVISO) == "sim" and encomenda.zona:
        resposta.set_cookie(COOKIE_ZONA, str(encomenda.zona), max_age=90 * DIAS, samesite="Lax")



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
        form = EncomendaForm(initial={"zona": zona_lembrada(request)})
        return self.render_to_response({"form": form, "item": ItemForm()})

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
            lembrar_zona(request, resposta, nova)  # o cookie vai neste mesmo objeto: um redirect novo perderia o Set-Cookie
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
        resposta.set_cookie(COOKIE_AVISO, "sim" if aceitou else "nao", max_age=180 * DIAS, samesite="Lax")
        if aceitou:
            messages.success(request, "Combinado: a próxima encomenda já vem com a sua zona marcada.")
        else:
            resposta.delete_cookie(COOKIE_ZONA)
            messages.info(request, "Tudo bem: não guardamos a sua zona.")
        return resposta
