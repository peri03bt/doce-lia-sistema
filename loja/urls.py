# Ajuda: guia do professor E20
from django.urls import path

from . import views

urlpatterns = [
    path("", views.InicioView.as_view(), name="inicio"),
    path("encomenda/", views.EncomendaView.as_view(), name="encomenda"),
    path("encomenda/<int:id>/ok/", views.EncomendaOkView.as_view(), name="encomenda_ok"),
    path("carrinho/", views.CarrinhoView.as_view(), name="carrinho"),
    path("carrinho/adicionar/<int:id>/", views.CarrinhoAdicionarView.as_view(), name="carrinho_adicionar"),
    path("carrinho/esvaziar/", views.CarrinhoEsvaziarView.as_view(), name="carrinho_esvaziar"),
    path("sobre/", views.SobreView.as_view(), name="sobre"),
    path("pedidos/", views.PedidosView.as_view(), name="pedidos"),
    path("cookies/", views.ResponderCookiesView.as_view(), name="responder_cookies"),
    path("design-system/", views.DesignSystemView.as_view(), name="design_system"),
]
