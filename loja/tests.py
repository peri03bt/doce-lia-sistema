# Ajuda: ninguém
"""Testes da loja: páginas, encomenda (regras RN01, RN02, RN06), login e logout. Só dados fictícios."""
from datetime import date, timedelta
from decimal import Decimal

from django import forms
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from cardapio.choices import Categoria
from cardapio.models import Produto

from .choices import Forma, Zona
from .cookies import PREFERENCIAS
from .forms import EncomendaForm, ItemForm
from .models import Encomenda


def mensagens(resposta):
    return [(m.tags, str(m)) for m in get_messages(resposta.wsgi_request)]


class PaginasTest(TestCase):
    def test_paginas_publicas_abrem(self):
        for nome in ("inicio", "encomenda", "sobre", "design_system", "login"):
            with self.subTest(pagina=nome):
                self.assertEqual(self.client.get(reverse(nome)).status_code, 200)

    def test_inicio_mostra_produtos_disponiveis_do_banco(self):
        Produto.objects.create(nome="Bolo de pote teste", categoria=Categoria.POTE, preco=Decimal("9.00"))
        Produto.objects.create(nome="Canjica teste", categoria=Categoria.SAO_JOAO, preco=Decimal("12.00"), disponivel=False)
        resposta = self.client.get(reverse("inicio"))
        self.assertEqual([p.nome for p in resposta.context["destaques"]], ["Bolo de pote teste"])
        self.assertContains(resposta, "R$ 9,00")
        self.assertContains(resposta, "img/pote.svg")  # sem foto, mostra o desenho da categoria

    def test_pedidos_exige_login(self):
        resposta = self.client.get(reverse("pedidos"))
        self.assertRedirects(resposta, f"{reverse('login')}?next={reverse('pedidos')}")

    def test_confirmacao_de_encomenda_inexistente_da_404(self):
        self.assertEqual(self.client.get(reverse("encomenda_ok", args=[999])).status_code, 404)


class EncomendaTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE, preco=Decimal("12.00"))
        cls.festa = Produto.objects.create(nome="Bolo de festa", categoria=Categoria.FESTA, preco=Decimal("90.00"), unidade="kg")
        cls.data = date.today() + timedelta(days=10)

    def dados(self, **extra):
        base = {"nome": "Cliente Teste", "telefone": "00000000000", "data_entrega": self.data.isoformat(),
                "forma": Forma.RETIRADA, "produto": self.pote.id, "sabor": "Chocolate", "quantidade": 3}
        base.update(extra)
        return base

    def test_encomenda_valida_grava_redireciona_e_avisa(self):
        resposta = self.client.post(reverse("encomenda"), self.dados())
        encomenda = Encomenda.objects.get()
        self.assertRedirects(resposta, reverse("encomenda_ok", args=[encomenda.id]))
        self.assertEqual(encomenda.total(), Decimal("36.00"))
        self.assertIn(("sucesso", f"Encomenda nº {encomenda.id} recebida! Obrigada, Cliente Teste."), mensagens(resposta))

    def test_pedidos_lista_as_encomendas_do_banco(self):
        self.client.post(reverse("encomenda"), self.dados(nome="Primeira Cliente"))
        self.client.post(reverse("encomenda"), self.dados(nome="Segunda Cliente", quantidade=2))
        self.client.force_login(User.objects.create_user("dona", password="senha-teste-123"))
        resposta = self.client.get(reverse("pedidos"))
        self.assertEqual([p.nome for p in resposta.context["pedidos"]], ["Segunda Cliente", "Primeira Cliente"])
        self.assertContains(resposta, "2 × Brigadeiro de pote")
        self.assertContains(resposta, "R$ 24,00")
        self.assertContains(resposta, "Recebida")

    def test_pedidos_nao_faz_consulta_por_linha(self):
        self.client.force_login(User.objects.create_user("dona", password="senha-teste-123"))
        for _ in range(3):
            self.client.post(reverse("encomenda"), self.dados())
        # sessão, usuário, encomendas, itens e produtos: o número não cresce com a quantidade de pedidos
        with self.assertNumQueries(5):
            self.client.get(reverse("pedidos"))

    def test_encomenda_invalida_nao_grava_e_avisa(self):
        resposta = self.client.post(reverse("encomenda"), self.dados(nome=""))
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Encomenda.objects.exists())
        self.assertIn(("erro", "A encomenda não foi enviada. Confira os campos marcados."), mensagens(resposta))

    def test_entrega_sem_zona_e_endereco_recusada(self):
        resposta = self.client.post(reverse("encomenda"), self.dados(forma=Forma.ENTREGA))
        self.assertFalse(Encomenda.objects.exists())
        self.assertTrue(resposta.context["form"].errors)

    def test_festa_sem_tamanho_recusada(self):
        self.client.post(reverse("encomenda"), self.dados(produto=self.festa.id, quantidade=1))
        self.assertFalse(Encomenda.objects.exists())

    def test_setimo_bolo_de_festa_no_dia_recusado(self):
        """RN02: no máximo 6 bolos de festa por data de entrega."""
        self.client.post(reverse("encomenda"), self.dados(produto=self.festa.id, quantidade=6, kg="1"))
        resposta = self.client.post(reverse("encomenda"), self.dados(produto=self.festa.id, quantidade=1, kg="1"))
        self.assertEqual(Encomenda.objects.count(), 1)
        self.assertIn("Já temos 6 bolo(s) de festa nesse dia; o limite é 6.", resposta.context["form"].errors["data_entrega"])

    def test_festa_de_2kg_na_zona_3_soma_a_taxa(self):
        """RN06: 2 kg x R$ 90,00 + taxa da zona 3 (R$ 10,00)."""
        self.client.post(reverse("encomenda"), self.dados(
            produto=self.festa.id, quantidade=1, kg="2", forma=Forma.ENTREGA, zona=Zona.ZONA_3, endereco="Rua Exemplo, 100"))
        self.assertEqual(Encomenda.objects.get().total(), Decimal("190.00"))


class LoginTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.create_user("teste", password="senha-teste-123")

    def test_login_errado_avisa(self):
        resposta = self.client.post(reverse("login"), {"username": "teste", "password": "errada"})
        self.assertIn(("erro", "Usuário ou senha errados. Maiúscula e minúscula fazem diferença."), mensagens(resposta))

    def test_login_certo_abre_pedidos_e_avisa(self):
        resposta = self.client.post(reverse("login"), {"username": "teste", "password": "senha-teste-123", "next": reverse("pedidos")})
        self.assertRedirects(resposta, reverse("pedidos"))
        self.assertIn(("sucesso", "Olá, teste! Você entrou na área da Dona Lia."), mensagens(resposta))

    def test_logout_avisa(self):
        self.client.login(username="teste", password="senha-teste-123")
        resposta = self.client.post(reverse("logout"))
        self.assertIn(("info", "Você saiu da área da Dona Lia."), mensagens(resposta))


class FormulariosPadraoTest(TestCase):
    """Regra do projeto: todo campo de digitação tem placeholder; toda lista começa com "Escolha..."."""

    FORMULARIOS = (EncomendaForm, ItemForm)

    def test_todo_campo_de_digitacao_tem_placeholder(self):
        for formulario in self.FORMULARIOS:
            for nome, campo in formulario().fields.items():
                widget = campo.widget
                if isinstance(widget, (forms.Select, forms.CheckboxInput, forms.HiddenInput)):
                    continue
                with self.subTest(formulario=formulario.__name__, campo=nome):
                    self.assertTrue(widget.attrs.get("placeholder"))

    def test_toda_lista_comeca_com_escolha(self):
        for formulario in self.FORMULARIOS:
            for nome, campo in formulario().fields.items():
                if not isinstance(campo.widget, forms.Select):
                    continue
                valor, rotulo = list(campo.widget.choices)[0]
                with self.subTest(formulario=formulario.__name__, campo=nome):
                    self.assertEqual(str(valor), "")
                    self.assertTrue(str(rotulo).startswith("Escolha"))

    def test_telefone_tem_mascara_e_volta_formatado(self):
        form = EncomendaForm()
        self.assertEqual(form.fields["telefone"].widget.attrs["data-mascara"], "telefone")
        dados = {"nome": "Cliente Teste", "telefone": "11912345678", "data_entrega": "2030-03-10", "forma": Forma.RETIRADA}
        form = EncomendaForm(dados)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["telefone"], "(11) 91234-5678")

    def test_telefone_sem_ddd_recusado(self):
        form = EncomendaForm({"nome": "Cliente Teste", "telefone": "91234-5678", "data_entrega": "2030-03-10", "forma": Forma.RETIRADA})
        self.assertIn("Informe o telefone com DDD, por exemplo (11) 91234-5678.", form.errors["telefone"])


class CookiesTest(TestCase):
    """Encontro 19: aviso de cookies e preferências da encomenda. Só opções, nunca dado pessoal, e só com o aceite."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE, preco=Decimal("12.00"))
        cls.festa = Produto.objects.create(nome="Bolo de festa", categoria=Categoria.FESTA, preco=Decimal("90.00"), unidade="kg")
        cls.data = date.today() + timedelta(days=10)

    def entrega(self, **extra):
        base = {"nome": "Cliente Teste", "telefone": "00000000000", "data_entrega": self.data.isoformat(),
                "forma": Forma.ENTREGA, "zona": Zona.ZONA_2, "endereco": "Rua Exemplo, 100",
                "produto": self.pote.id, "sabor": "Chocolate", "quantidade": 1}
        base.update(extra)
        return base

    def test_aviso_aparece_ate_responder(self):
        self.assertContains(self.client.get(reverse("inicio")), "aviso-cookies")
        self.client.cookies["aviso_cookies"] = "nao"
        self.assertNotContains(self.client.get(reverse("inicio")), "aviso-cookies")

    def test_aceitar_grava_sim_e_volta_para_a_pagina(self):
        resposta = self.client.post(reverse("responder_cookies"), {"resposta": "sim", "proximo": "/sobre/"})
        self.assertRedirects(resposta, "/sobre/")
        self.assertEqual(resposta.cookies["aviso_cookies"].value, "sim")

    def test_resposta_estranha_vale_como_recusa_e_apaga_as_preferencias(self):
        self.client.cookies["zona_preferida"] = "2"
        resposta = self.client.post(reverse("responder_cookies"), {"resposta": "talvez", "proximo": "/"})
        self.assertEqual(resposta.cookies["aviso_cookies"].value, "nao")
        for nome in PREFERENCIAS:
            with self.subTest(cookie=nome):
                self.assertEqual(resposta.cookies[nome].value, "")  # delete_cookie manda o cookie vazio e vencido

    def test_proximo_de_fora_do_site_volta_para_o_inicio(self):
        resposta = self.client.post(reverse("responder_cookies"), {"resposta": "sim", "proximo": "https://golpe.example/"})
        self.assertRedirects(resposta, "/", fetch_redirect_response=False)

    def test_get_nao_chega_a_view(self):
        self.assertEqual(self.client.get(reverse("responder_cookies")).status_code, 405)

    def test_entrega_com_aceite_grava_so_as_opcoes(self):
        self.client.cookies["aviso_cookies"] = "sim"
        resposta = self.client.post(reverse("encomenda"), self.entrega(produto=self.festa.id, kg="1.5"))
        gravados = {nome: resposta.cookies[nome].value for nome in resposta.cookies if nome != "messages"}
        # nada de nome, telefone, endereço, sabor ou sem lactose
        self.assertEqual(gravados, {"forma_preferida": "entrega", "zona_preferida": "2",
                                    "produto_preferido": str(self.festa.id), "tamanho_preferido": "1.5"})
        pagina = self.client.get(reverse("encomenda"))
        self.assertEqual(pagina.context["form"].initial, {"forma": "entrega", "zona": "2"})
        self.assertEqual(pagina.context["item"].initial, {"produto": str(self.festa.id), "kg": "1.5"})
        self.assertContains(pagina, '<option value="1.5" selected>')

    def test_sem_aceite_nao_grava_preferencia(self):
        for aviso in (None, "nao"):
            with self.subTest(aviso=aviso):
                if aviso:
                    self.client.cookies["aviso_cookies"] = aviso
                resposta = self.client.post(reverse("encomenda"), self.entrega())
                self.assertFalse(set(PREFERENCIAS) & set(resposta.cookies))

    def test_retirada_de_pote_grava_so_forma_e_produto(self):
        self.client.cookies["aviso_cookies"] = "sim"
        retirada = self.entrega(forma=Forma.RETIRADA, zona="", endereco="")
        resposta = self.client.post(reverse("encomenda"), retirada)
        self.assertEqual(set(PREFERENCIAS) & set(resposta.cookies), {"forma_preferida", "produto_preferido"})

    def test_valor_inventado_no_navegador_e_ignorado(self):
        indisponivel = Produto.objects.create(nome="Canjica", categoria=Categoria.SAO_JOAO, preco=Decimal("12.00"), disponivel=False)
        casos = {"zona_preferida": ("9", "Maria"), "forma_preferida": ("voando",), "tamanho_preferido": ("5", "1,5"),
                 "produto_preferido": ("999", "abc", str(indisponivel.id))}
        for nome, valores in casos.items():
            for valor in valores:
                with self.subTest(cookie=nome, valor=valor):
                    self.client.cookies[nome] = valor
                    pagina = self.client.get(reverse("encomenda"))
                    iniciais = {**pagina.context["form"].initial, **pagina.context["item"].initial}
                    self.assertTrue(all(v is None for v in iniciais.values()))
                    del self.client.cookies[nome]
