# Ajuda: guia do professor E21
"""Views da loja, todas baseadas em classe (CBV): cada página escolhe a classe genérica do Django que já faz o trabalho."""
import logging

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import connection, transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.generic import DetailView, ListView, TemplateView

from cardapio.models import Produto
from contas.mixins import SoEquipeMixin

from .acesso import guardar_na_sessao, pode_ver_encomenda
from .carrinho import Carrinho, cabe_no_carrinho, soma_dos_itens
from .cep import CepIndisponivel, CepInvalido, CepNaoEncontrado, buscar_cep
from .conferir import data_aceita, data_aceita_para_itens
from .cookies import (COOKIE_AVISO, VALIDADE_AVISO, apagar_preferencias, encomenda_lembrada, item_lembrado,
                      lembrar_encomenda, lembrar_item)
from .forms import AdicionarAoCarrinhoForm, DiaDoPainelForm, EncomendaForm, ItemForm
from .models import Encomenda, ItemEncomenda
from .regras import total_do_dia

logger = logging.getLogger(__name__)


def dados_iniciais(request):
    """A encomenda abre com as escolhas lembradas pelos cookies e, para quem entrou, com os dados da conta."""
    iniciais = encomenda_lembrada(request)
    if request.user.is_authenticated:
        iniciais.update({campo: valor for campo, valor in request.user.dados_da_encomenda().items() if valor})
    return iniciais


def ligar_ao_cliente(request, form):
    """Quem está logado fica ligado à encomenda; visitante sem conta deixa o campo usuario vazio."""
    if request.user.is_authenticated:
        form.instance.usuario = request.user


class CepView(View):
    def get(self, request, cep, *args, **kwargs):
        try:
            resultado = buscar_cep(cep)
        except CepInvalido:
            return JsonResponse({"erro": "CEP inválido"}, status=400)
        except CepNaoEncontrado:
            return JsonResponse({"erro": "CEP não encontrado"}, status=404)
        except CepIndisponivel:
            return JsonResponse({"erro": "Serviço de CEP indisponível"}, status=503)
        return JsonResponse(resultado)


class InicioView(TemplateView):
    template_name = "loja/inicio.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["destaques"] = Produto.objects.filter(disponivel=True)[:3]
        return contexto


class SaudeView(View):
    def get(self, request, *args, **kwargs):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            return JsonResponse({"site": "ok", "banco": "erro"}, status=503)
        return JsonResponse({"site": "ok", "banco": "ok"})


class EncomendaView(TemplateView):
    """Dois formulários na mesma página: a encomenda (ModelForm) e o item (Form). Só grava se os dois e a data passarem."""

    template_name = "loja/encomenda.html"

    def get(self, request, *args, **kwargs):
        # Com o aceite, a encomenda abre com as escolhas da última vez (forma, zona, produto e tamanho).
        form = EncomendaForm(initial=dados_iniciais(request))
        item = ItemForm(initial=item_lembrado(request))
        return self.render_to_response({"form": form, "item": item})

    def post(self, request, *args, **kwargs):
        form = EncomendaForm(request.POST)
        item = ItemForm(request.POST)
        form_ok = form.is_valid()  # os dois rodam sempre, para mostrar todos os erros de uma vez
        item_ok = item.is_valid()
        if form_ok and item_ok and data_aceita(form, item):
            ligar_ao_cliente(request, form)
            with transaction.atomic():
                nova = form.save()
                ItemEncomenda.objects.create(
                    encomenda=nova,
                    preco_unitario=item.cleaned_data["produto"].preco,
                    **item.cleaned_data,
                )
            logger.info("encomenda %s criada", nova.id)
            guardar_na_sessao(request, nova)
            messages.success(request, f"Encomenda nº {nova.id} recebida! Obrigada, {nova.nome}.")
            resposta = redirect("encomenda_ok", id=nova.id)
            # os cookies vão neste mesmo objeto: um redirect novo perderia o Set-Cookie
            lembrar_encomenda(request, resposta, nova)
            lembrar_item(request, resposta, item.cleaned_data)
            return resposta
        messages.error(request, "A encomenda não foi enviada. Confira os campos marcados.")
        return self.render_to_response({"form": form, "item": item})


class CarrinhoView(TemplateView):
    """O carrinho da sessão. GET mostra os itens; POST finaliza: confere a data de cada item e grava a encomenda."""

    template_name = "loja/carrinho.html"

    def contexto(self, itens, form):
        return {"itens": itens, "soma": soma_dos_itens(itens), "form": form}

    def avisar_itens_removidos(self, request, carrinho):
        if carrinho.nomes_removidos:
            messages.warning(request, "Item selecionado indisponível no cardápio e por isso foi retirado do carrinho.")

    def get(self, request, *args, **kwargs):
        carrinho = Carrinho(request)
        itens = carrinho.itens()
        self.avisar_itens_removidos(request, carrinho)
        return self.render_to_response(self.contexto(itens, EncomendaForm(initial=dados_iniciais(request))))

    def post(self, request, *args, **kwargs):
        carrinho = Carrinho(request)
        itens = carrinho.itens()
        self.avisar_itens_removidos(request, carrinho)
        if not itens:
            messages.error(request, "O carrinho está vazio. Escolha os doces no cardápio.")
            return redirect("carrinho")
        form = EncomendaForm(request.POST)
        pedidos = [(item.produto, item.quantidade) for item in itens]
        if form.is_valid() and data_aceita_para_itens(form, pedidos):
            ligar_ao_cliente(request, form)
            nova = carrinho.finalizar(form, itens)
            logger.info("encomenda %s criada", nova.id)
            guardar_na_sessao(request, nova)
            messages.success(request, f"Encomenda nº {nova.id} recebida! Obrigada, {nova.nome}.")
            resposta = redirect("encomenda_ok", id=nova.id)
            lembrar_encomenda(request, resposta, nova)
            return resposta
        messages.error(request, "A encomenda não foi enviada. Confira os campos marcados.")
        return self.render_to_response(self.contexto(itens, form))


class CarrinhoAdicionarView(View):
    """Botão Adicionar ao carrinho do cardápio. Só POST (GET dá 405). Bolo de festa vai para a encomenda."""

    http_method_names = ["post"]

    def post(self, request, id, *args, **kwargs):
        produto = get_object_or_404(Produto, id=id, disponivel=True)
        if not cabe_no_carrinho(produto):
            messages.info(request, f"{produto.nome} precisa do tamanho: faça a encomenda por aqui.")
            return redirect("encomenda")
        form = AdicionarAoCarrinhoForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Quantidade inválida: use um número a partir de 1.")
            return redirect("cardapio")
        Carrinho(request).somar(produto, form.cleaned_data["quantidade"])
        messages.success(request, f"{produto.nome} entrou no carrinho.")
        return redirect("carrinho")


class CarrinhoEsvaziarView(View):
    """Botão Esvaziar: é um form POST com a ficha do CSRF, nunca um link."""

    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        Carrinho(request).esvaziar()
        messages.info(request, "O carrinho foi esvaziado.")
        return redirect("carrinho")


class EncomendaOkView(DetailView):
    'Nota Fiscal da encomenda'
    model = Encomenda
    pk_url_kwarg = "id"
    context_object_name = "encomenda"
    template_name = "loja/encomenda_ok.html"

    def get_object(self, queryset=None):
        encomenda = super().get_object(queryset)
        # 404, e não 403: quem não pode ver nem fica sabendo que o número existe
        if not pode_ver_encomenda(self.request, encomenda):
            raise Http404("Encomenda não encontrada.")
        return encomenda


class SobreView(TemplateView):
    template_name = "loja/sobre.html"


class MinhasEncomendasView(LoginRequiredMixin, ListView):
    template_name = "loja/minhas_encomendas.html"
    context_object_name = "encomendas"

    def get_queryset(self):
        return (self.request.user.encomendas
                .order_by("-criada_em")
                .prefetch_related("itens__produto"))


class PainelView(SoEquipeMixin, ListView):
    """Área da Dona Lia: as encomendas de um dia (?data=, ou hoje), na ordem em que chegaram, e o total do dia."""

    template_name = "loja/painel.html"
    context_object_name = "encomendas"

    def get(self, request, *args, **kwargs):
        self.form = DiaDoPainelForm(request.GET)
        self.dia = self.form.cleaned_data["data"] if self.form.is_valid() else timezone.localdate()
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        # Os itens e os produtos vêm junto: sem isso, cada linha da tabela faria duas consultas a mais.
        encomendas = Encomenda.objects.filter(data_entrega=self.dia).order_by("criada_em")
        return encomendas.prefetch_related("itens__produto")

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["dia"] = self.dia
        contexto["form"] = DiaDoPainelForm(initial={"data": self.dia})
        contexto["total_do_dia"] = total_do_dia(self.object_list)  # RF10
        return contexto


class PainelStatusView(SoEquipeMixin, View):
    """Botão Marcar como... do painel. Só POST (GET dá 405). RN09: só aceita o próximo status ou cancelada."""

    http_method_names = ["post"]

    def post(self, request, id, *args, **kwargs):
        encomenda = get_object_or_404(Encomenda, id=id)
        novo = request.POST.get("status")
        if novo in encomenda.proximos_status():
            encomenda.status = novo
            encomenda.save(update_fields=["status"])
            messages.success(request, f"Encomenda nº {encomenda.id}: {encomenda.get_status_display().lower()}.")
        else:
            messages.error(request, "Essa mudança de status não é permitida.")
        return redirect(f"{reverse('painel')}?data={encomenda.data_entrega.isoformat()}")


class DesignSystemView(TemplateView):
    template_name = "loja/design_system.html"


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
