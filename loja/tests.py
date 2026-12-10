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
from .forms import AdicionarAoCarrinhoForm, EncomendaForm, ItemForm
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

    FORMULARIOS = (EncomendaForm, ItemForm, AdicionarAoCarrinhoForm)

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


class CarrinhoTest(TestCase):
    """Encontro 20: o carrinho na sessão (só id e quantidade) e a finalização com as regras do kit para cada item."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Bolo de pote", categoria=Categoria.POTE, preco=Decimal("9.00"))
        cls.canjica = Produto.objects.create(nome="Canjica", categoria=Categoria.SAO_JOAO, preco=Decimal("8.00"),
                                             so_sao_joao=True)
        cls.festa = Produto.objects.create(nome="Bolo de festa", categoria=Categoria.FESTA, preco=Decimal("90.00"), unidade="kg")
        ano = date.today().year + 1
        cls.junho = date(ano, 6, 15)   # época de São João, sempre no futuro
        cls.agosto = date(ano, 8, 10)  # fora da época

    def adicionar(self, produto, quantidade):
        return self.client.post(reverse("carrinho_adicionar", args=[produto.id]), {"quantidade": quantidade})

    def sessao(self):
        return self.client.session.get("carrinho", [])

    def finalizar(self, data):
        return self.client.post(reverse("carrinho"), {
            "nome": "Cliente Teste", "telefone": "00000000000", "data_entrega": data.isoformat(), "forma": Forma.RETIRADA})

    def test_mesmo_produto_soma_na_mesma_linha(self):
        self.assertRedirects(self.adicionar(self.pote, 4), reverse("carrinho"))
        self.adicionar(self.pote, 2)
        self.assertEqual(self.sessao(), [{"produto": self.pote.id, "qtd": 6}])  # só id e quantidade, nunca o objeto

    def test_carrinho_mostra_itens_e_soma(self):
        self.adicionar(self.pote, 6)
        self.adicionar(self.canjica, 3)
        pagina = self.client.get(reverse("carrinho"))
        self.assertEqual([(i.produto.nome, i.quantidade) for i in pagina.context["itens"]], [("Bolo de pote", 6), ("Canjica", 3)])
        self.assertEqual(pagina.context["soma"], Decimal("78.00"))  # R$ 54,00 + R$ 24,00
        self.assertContains(pagina, "R$ 78,00")

    def test_quantidade_acima_de_50_fica_em_50_e_texto_nao_muda_nada(self):
        self.adicionar(self.pote, 80)
        self.assertEqual(self.sessao()[0]["qtd"], 50)
        resposta = self.adicionar(self.pote, "dois")
        self.assertIn(("erro", "Quantidade inválida: use um número a partir de 1."), mensagens(resposta))
        self.assertEqual(self.sessao()[0]["qtd"], 50)

    def test_get_em_adicionar_da_405(self):
        self.assertEqual(self.client.get(reverse("carrinho_adicionar", args=[self.pote.id])).status_code, 405)

    def test_bolo_de_festa_vai_para_a_encomenda(self):
        self.assertRedirects(self.adicionar(self.festa, 1), reverse("encomenda"))
        self.assertEqual(self.sessao(), [])

    def test_carrinho_e_de_cada_visitante(self):
        self.adicionar(self.pote, 4)
        outro = self.client_class()  # outro navegador: outro sessionid
        self.assertEqual(list(outro.get(reverse("carrinho")).context["itens"]), [])

    def test_produto_que_saiu_do_cardapio_fica_de_fora(self):
        self.adicionar(self.pote, 2)
        self.adicionar(self.canjica, 1)
        Produto.objects.filter(id=self.canjica.id).update(disponivel=False)
        self.assertEqual([i.produto for i in self.client.get(reverse("carrinho")).context["itens"]], [self.pote])

    def test_finalizar_grava_um_item_por_linha_e_esvazia(self):
        self.adicionar(self.pote, 6)
        self.adicionar(self.canjica, 3)
        resposta = self.finalizar(self.junho)
        encomenda = Encomenda.objects.get()
        self.assertRedirects(resposta, reverse("encomenda_ok", args=[encomenda.id]))
        self.assertEqual(sorted((i.produto.nome, i.quantidade) for i in encomenda.itens.all()),
                         [("Bolo de pote", 6), ("Canjica", 3)])
        self.assertEqual(encomenda.total(), Decimal("78.00"))
        self.assertEqual(self.sessao(), [])  # sem o pop, o cliente compraria duas vezes

    def test_canjica_em_agosto_e_recusada_e_nada_grava(self):
        self.adicionar(self.canjica, 3)
        resposta = self.finalizar(self.agosto)
        self.assertFalse(Encomenda.objects.exists())
        self.assertContains(resposta, "Canjica só pode ser entregue em maio ou junho.")
        self.assertEqual(self.sessao()[0]["qtd"], 3)  # o carrinho continua para corrigir a data

    def test_finalizar_carrinho_vazio_avisa(self):
        resposta = self.finalizar(self.junho)
        self.assertRedirects(resposta, reverse("carrinho"))
        self.assertFalse(Encomenda.objects.exists())

    def test_esvaziar_so_por_post(self):
        self.adicionar(self.pote, 2)
        self.assertEqual(self.client.get(reverse("carrinho_esvaziar")).status_code, 405)
        self.client.post(reverse("carrinho_esvaziar"))
        self.assertEqual(self.sessao(), [])


class CarrinhoFlutuanteTest(TestCase):
    """Botão flutuante e modal do carrinho em toda página (loja/context_processors.py e partials/_carrinho_flutuante.html)."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Bolo de pote", categoria=Categoria.POTE, preco=Decimal("9.00"))
        cls.limao = Produto.objects.create(nome="Bolo de pote de limão", categoria=Categoria.POTE, preco=Decimal("2.50"))

    def adicionar(self, produto, quantidade):
        self.client.post(reverse("carrinho_adicionar", args=[produto.id]), {"quantidade": quantidade})

    def test_modal_mostra_itens_soma_e_contador(self):
        self.adicionar(self.pote, 2)
        self.adicionar(self.limao, 4)
        pagina = self.client.get(reverse("cardapio"))
        self.assertEqual(pagina.context["carrinho_quantidade"], 6)  # unidades, não linhas
        self.assertEqual(pagina.context["carrinho_soma"], Decimal("28.00"))  # R$ 18,00 + R$ 10,00
        self.assertContains(pagina, 'popovertarget="carrinho-modal"')
        self.assertContains(pagina, '<span class="contador" aria-hidden="true">6</span>', html=True)
        self.assertContains(pagina, "R$ 28,00")

    def test_finalizar_compra_leva_para_a_pagina_do_carrinho(self):
        self.adicionar(self.pote, 1)
        pagina = self.client.get(reverse("inicio"))
        self.assertContains(pagina, f'<a class="btn" href="{reverse("carrinho")}">Finalizar compra</a>', html=True)

    def test_carrinho_vazio_sem_contador_e_com_link_para_o_cardapio(self):
        pagina = self.client.get(reverse("inicio"))
        self.assertEqual(pagina.context["carrinho_quantidade"], 0)
        self.assertNotContains(pagina, 'class="contador"')
        self.assertNotContains(pagina, "Finalizar compra")
        self.assertContains(pagina, "O carrinho está vazio.")

    def test_pagina_do_carrinho_nao_repete_o_botao(self):
        self.adicionar(self.pote, 1)
        self.assertNotContains(self.client.get(reverse("carrinho")), 'popovertarget="carrinho-modal"')
