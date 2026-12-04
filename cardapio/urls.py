# Ajuda: ninguém
from django.urls import path

from . import views

urlpatterns = [
    path("", views.CardapioView.as_view(), name="cardapio"),
    path("api/todos_produtos", views.CardapioJsonView.as_view(), name="api_todos_produtos"),
]
