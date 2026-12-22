# Ajuda: guia do professor E21
from django.urls import path

from . import views

urlpatterns = [
    path("api/cep/<str:cep>/", views.CepView.as_view(), name="cep"),
    path("", views.InicioView.as_view(), name="inicio"),
    path("saude/", views.SaudeView.as_view(), name="saude"),
    path("encomenda/", views.EncomendaView.as_view(), name="encomenda"),
    path("encomenda/<int:id>/ok/", views.EncomendaOkView.as_view(), name="encomenda_ok"),
    path("carrinho/", views.CarrinhoView.as_view(), name="carrinho"),
    path("carrinho/adicionar/<int:id>/", views.CarrinhoAdicionarView.as_view(), name="carrinho_adicionar"),
    path("carrinho/esvaziar/", views.CarrinhoEsvaziarView.as_view(), name="carrinho_esvaziar"),
    path("sobre/", views.SobreView.as_view(), name="sobre"),
    path("fale-conosco/", views.FaleConoscoView.as_view(), name="fale_conosco"),
    path("fale-conosco/mensagem/", views.AssistenteMensagemView.as_view(), name="assistente_mensagem"),
    path("minhas-encomendas/", views.MinhasEncomendasView.as_view(), name="minhas_encomendas"),
    path("painel/", views.PainelView.as_view(), name="painel"),
    path("painel/<int:id>/status/", views.PainelStatusView.as_view(), name="painel_status"),
    path("cookies/", views.ResponderCookiesView.as_view(), name="responder_cookies"),
    path("design-system/", views.DesignSystemView.as_view(), name="design_system"),
]
