# Ajuda: ninguém
"""Testes da loja: páginas, encomenda (RN01, RN02, RN06), painel (RN09, RF10), login e logout. Só dados fictícios."""
import json
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from cardapio.choices import Categoria
from cardapio.models import Produto

from contas.forms import CadastroForm

from .choices import Forma, StatusEncomenda, Zona
from .cookies import PREFERENCIAS
from .forms import AdicionarAoCarrinhoForm, DiaDoPainelForm, EncomendaForm, ItemForm
from .models import Encomenda
from .regras import status_permitidos, total_do_dia

Usuario = get_user_model()


def mensagens(resposta):
    return [(m.tags, str(m)) for m in get_messages(resposta.wsgi_request)]


class CepApiTest(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def resposta_json(self, dados):
        return BytesIO(json.dumps(dados).encode("utf-8"))

    def consultar(self, cep="00000-000"):
        return self.client.get(reverse("cep", kwargs={"cep": cep}))

    def test_busca_viacep_e_padroniza_os_campos(self):
        dados = {
            "cep": "00000-000",
            "logradouro": "Rua Exemplo",
            "bairro": "Centro",
            "localidade": "Cidade Exemplo",
            "uf": "SP",
        }
        with patch("loja.cep.urlopen", return_value=self.resposta_json(dados)) as abrir:
            resposta = self.consultar()

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(
            resposta.json(),
            {"cep": "00000-000", "rua": "Rua Exemplo", "bairro": "Centro",
             "cidade": "Cidade Exemplo", "uf": "SP"},
        )
        abrir.assert_called_once_with("https://viacep.com.br/ws/00000000/json/", timeout=3)

    def test_erro_viacep_usa_brasilapi_com_o_mesmo_formato(self):
        dados = {
            "cep": "00000000",
            "street": "Rua Exemplo",
            "neighborhood": "Centro",
            "city": "Cidade Exemplo",
            "state": "SP",
        }
        with patch(
            "loja.cep.urlopen",
            side_effect=[self.resposta_json({"erro": True}), self.resposta_json(dados)],
        ) as abrir:
            resposta = self.consultar()

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(
            resposta.json(),
            {"cep": "00000-000", "rua": "Rua Exemplo", "bairro": "Centro",
             "cidade": "Cidade Exemplo", "uf": "SP"},
        )
        self.assertEqual(abrir.call_count, 2)
        self.assertEqual(abrir.call_args_list[1].args[0], "https://brasilapi.com.br/api/cep/v1/00000000")
        self.assertEqual(abrir.call_args_list[1].kwargs["timeout"], 3)

    def test_falha_de_rede_no_viacep_tambem_usa_brasilapi(self):
        dados = {"street": "", "neighborhood": "", "city": "Cidade Exemplo", "state": "SP"}
        with patch(
            "loja.cep.urlopen",
            side_effect=[URLError("sem conexão"), self.resposta_json(dados)],
        ) as abrir:
            resposta = self.consultar()

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(abrir.call_count, 2)

    def test_cep_invalido_retorna_400_sem_chamar_api(self):
        with patch("loja.cep.urlopen") as abrir:
            resposta = self.consultar("123")

        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(resposta.json(), {"erro": "CEP inválido"})
        abrir.assert_not_called()

    def test_cep_ausente_nas_duas_apis_retorna_404(self):
        erro_brasilapi = HTTPError(
            "https://brasilapi.com.br/api/cep/v1/00000000", 404, "Não encontrado", None, None
        )
        with patch(
            "loja.cep.urlopen",
            side_effect=[self.resposta_json({"erro": True}), erro_brasilapi],
        ):
            resposta = self.consultar()

        self.assertEqual(resposta.status_code, 404)
        self.assertEqual(resposta.json(), {"erro": "CEP não encontrado"})

    def test_duas_apis_indisponiveis_retorna_503(self):
        with patch("loja.cep.urlopen", side_effect=URLError("sem conexão")) as abrir:
            resposta = self.consultar()

        self.assertEqual(resposta.status_code, 503)
        self.assertEqual(resposta.json(), {"erro": "Serviço de CEP indisponível"})
        self.assertEqual(abrir.call_count, 2)

    def test_consulta_valida_fica_em_cache_por_um_dia(self):
        dados = {
            "cep": "00000-000",
            "logradouro": "Rua Exemplo",
            "bairro": "Centro",
            "localidade": "Cidade Exemplo",
            "uf": "SP",
        }
        with patch("loja.cep.urlopen", return_value=self.resposta_json(dados)) as abrir:
            with patch("loja.cep.cache.set", wraps=cache.set) as definir_cache:
                primeira = self.consultar()
                segunda = self.consultar()

        self.assertEqual(primeira.json(), segunda.json())
        abrir.assert_called_once()
        self.assertEqual(definir_cache.call_args.kwargs["timeout"], 24 * 60 * 60)


class PaginasTest(TestCase):
    def test_paginas_publicas_abrem(self):
        for nome in ("inicio", "encomenda", "sobre", "design_system", "login"):
            with self.subTest(pagina=nome):
                self.assertEqual(self.client.get(reverse(nome)).status_code, 200)

    def test_marca_exibe_monograma_tipografico(self):
        resposta = self.client.get(reverse("inicio"))
        self.assertContains(resposta, '<span class="logo__monograma" aria-hidden="true">L</span>')

    def test_encomenda_mostra_cep_opcional_e_api_da_loja(self):
        resposta = self.client.get(reverse("encomenda"))

        self.assertContains(resposta, 'name="cep"')
        self.assertContains(resposta, 'data-busca-cep')
        self.assertContains(resposta, 'data-url-cep="/api/cep/"')
        self.assertContains(resposta, "js/cep.js")
        self.assertContains(resposta, "API de CEP")

    def test_inicio_mostra_produtos_disponiveis_do_banco(self):
        Produto.objects.create(nome="Bolo de pote teste", categoria=Categoria.POTE, preco=Decimal("9.00"))
        Produto.objects.create(nome="Canjica teste", categoria=Categoria.SAO_JOAO, preco=Decimal("12.00"), disponivel=False)
        resposta = self.client.get(reverse("inicio"))
        self.assertEqual([p.nome for p in resposta.context["destaques"]], ["Bolo de pote teste"])
        self.assertContains(resposta, "R$ 9,00")
        self.assertContains(resposta, "img/pote.svg")  # sem foto, mostra o desenho da categoria

    def test_inicio_mostra_carrossel_com_navegacao_acessivel(self):
        resposta = self.client.get(reverse("inicio"))

        self.assertContains(resposta, 'aria-label="Destaques da Doce Lia"')
        self.assertContains(resposta, 'aria-label="1 de 3: Doces de família"')
        self.assertContains(resposta, 'href="#destaque-inicio-2"')
        self.assertContains(resposta, "Um bolo especial para celebrar")
        self.assertContains(resposta, "Foto ilustrativa")

    def test_sobre_mostra_a_historia_e_links_principais(self):
        resposta = self.client.get(reverse("sobre"))

        self.assertContains(resposta, "Nossa história")
        self.assertContains(resposta, "Uma receita de família virou uma tradição")
        self.assertContains(resposta, "Quando chega o São João")
        self.assertContains(resposta, reverse("encomenda"))
        self.assertContains(resposta, reverse("cardapio"))

    def test_cabecalho_mostra_logo_e_navegacao_destacada(self):
        resposta = self.client.get(reverse("sobre"))

        self.assertContains(resposta, 'class="topo"')
        self.assertContains(resposta, 'class="logo"')
        self.assertContains(resposta, 'aria-label="Menu principal"')
        self.assertContains(resposta, 'img/logo.svg')

    def test_painel_exige_login(self):
        resposta = self.client.get(reverse("painel"))
        self.assertRedirects(resposta, f"{reverse('login')}?next={reverse('painel')}")

    def test_confirmacao_de_encomenda_inexistente_da_404(self):
        self.assertEqual(self.client.get(reverse("encomenda_ok", args=[999])).status_code, 404)


class MinhasEncomendasTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.produto = Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE,
                                             preco=Decimal("12.00"))
        cls.cliente = Usuario.objects.create_user("cliente", password="senha-teste-123")
        cls.outro_cliente = Usuario.objects.create_user("outro", password="senha-teste-123")

    def criar_encomenda(self, usuario, data_criacao):
        encomenda = Encomenda.objects.create(
            usuario=usuario,
            nome="Cliente Teste",
            telefone="(00) 00000-0000",
            data_entrega=date.today() + timedelta(days=10),
            forma=Forma.RETIRADA,
        )
        Encomenda.objects.filter(pk=encomenda.pk).update(criada_em=data_criacao)
        encomenda.refresh_from_db()
        encomenda.itens.create(produto=self.produto, quantidade=2)
        return encomenda

    def test_exige_login(self):
        resposta = self.client.get(reverse("minhas_encomendas"))
        self.assertRedirects(resposta, f"{reverse('login')}?next={reverse('minhas_encomendas')}")

    def test_mostra_apenas_encomendas_da_conta_em_ordem_recente(self):
        antiga = self.criar_encomenda(self.cliente, "2026-01-01T10:00:00Z")
        recente = self.criar_encomenda(self.cliente, "2026-01-02T10:00:00Z")
        alheia = self.criar_encomenda(self.outro_cliente, "2026-01-03T10:00:00Z")
        self.client.force_login(self.cliente)

        resposta = self.client.get(reverse("minhas_encomendas"))

        self.assertEqual([e.id for e in resposta.context["encomendas"]], [recente.id, antiga.id])
        self.assertContains(resposta, "Data de entrega:")
        self.assertContains(resposta, "Recebida")
        self.assertContains(resposta, "R$ 24,00")
        self.assertContains(resposta, reverse("encomenda_ok", args=[recente.id]))
        self.assertNotContains(resposta, reverse("encomenda_ok", args=[alheia.id]))

    def test_sem_encomendas_linka_para_o_cardapio(self):
        self.client.force_login(self.cliente)
        resposta = self.client.get(reverse("minhas_encomendas"))
        self.assertContains(resposta, "Você ainda não fez encomendas.")
        self.assertContains(resposta, reverse("cardapio"))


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

    def test_encomenda_invalida_nao_grava_e_avisa(self):
        resposta = self.client.post(reverse("encomenda"), self.dados(nome=""))
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Encomenda.objects.exists())
        self.assertIn(("erro", "A encomenda não foi enviada. Confira os campos marcados."), mensagens(resposta))

    def test_entrega_sem_zona_e_endereco_recusada(self):
        resposta = self.client.post(reverse("encomenda"), self.dados(forma=Forma.ENTREGA))
        self.assertFalse(Encomenda.objects.exists())
        self.assertTrue(resposta.context["form"].errors)

    def test_cep_da_consulta_nao_altera_o_endereco_salvo(self):
        self.client.post(reverse("encomenda"), self.dados(
            forma=Forma.ENTREGA, zona=Zona.ZONA_1, endereco="Rua Exemplo, 100", cep="12345-678"))

        encomenda = Encomenda.objects.get()
        self.assertEqual(encomenda.endereco, "Rua Exemplo, 100")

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
        Usuario.objects.create_user("teste", password="senha-teste-123")

    def test_login_errado_avisa(self):
        resposta = self.client.post(reverse("login"), {"username": "teste", "password": "errada"})
        self.assertIn(("erro", "Usuário ou senha errados. Maiúscula e minúscula fazem diferença."), mensagens(resposta))

    def test_login_certo_volta_para_o_next_e_avisa(self):
        resposta = self.client.post(reverse("login"), {"username": "teste", "password": "senha-teste-123", "next": reverse("carrinho")})
        self.assertRedirects(resposta, reverse("carrinho"))
        self.assertIn(("sucesso", "Olá, teste! Você entrou."), mensagens(resposta))

    def test_cliente_sem_next_vai_para_o_inicio(self):
        resposta = self.client.post(reverse("login"), {"username": "teste", "password": "senha-teste-123"})
        self.assertRedirects(resposta, reverse("inicio"))

    def test_equipe_sem_next_vai_para_o_painel(self):
        Usuario.objects.create_user("dona", password="senha-teste-123", is_staff=True)
        resposta = self.client.post(reverse("login"), {"username": "dona", "password": "senha-teste-123"})
        self.assertRedirects(resposta, reverse("painel"))

    def test_logout_avisa(self):
        self.client.login(username="teste", password="senha-teste-123")
        resposta = self.client.post(reverse("logout"))
        self.assertIn(("info", "Você saiu da sua conta."), mensagens(resposta))


class FormulariosPadraoTest(TestCase):
    """Regra do projeto: todo campo de digitação tem placeholder; toda lista começa com "Escolha..."."""

    FORMULARIOS = (EncomendaForm, ItemForm, AdicionarAoCarrinhoForm, DiaDoPainelForm, CadastroForm)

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

    def test_cep_opcional_e_validado_no_servidor(self):
        dados = {"nome": "Cliente Teste", "telefone": "11912345678", "data_entrega": "2030-03-10",
                 "forma": Forma.RETIRADA, "cep": "12345678"}
        form = EncomendaForm(dados)

        self.assertFalse(form.fields["cep"].required)
        self.assertEqual(form.fields["cep"].widget.attrs["data-mascara"], "cep")
        self.assertEqual(form.fields["cep"].widget.attrs["data-url-cep"], "/api/cep/")
        self.assertEqual(form.fields["cep"].widget.attrs["autocomplete"], "postal-code")
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["cep"], "12345-678")

        form = EncomendaForm({**dados, "cep": "12345"})
        self.assertIn("Informe um CEP com 8 números, por exemplo 12345-678.", form.errors["cep"])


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
        # messages e sessionid são do Django (o sessionid é só um número; a sessão guarda o nº da encomenda no servidor)
        gravados = {nome: resposta.cookies[nome].value for nome in resposta.cookies if nome not in ("messages", "sessionid")}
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
        resposta = self.client.get(reverse("carrinho"))
        self.assertEqual([i.produto for i in resposta.context["itens"]], [self.pote])
        self.assertEqual(self.sessao(), [{"produto": self.pote.id, "qtd": 2}])
        self.assertIn(("aviso", "Item selecionado indisponível no cardápio e por isso foi retirado do carrinho."),
                      mensagens(resposta))

    def test_produto_apagado_fica_de_fora_e_guarda_nome(self):
        self.adicionar(self.pote, 2)
        self.pote.delete()
        resposta = self.client.get(reverse("carrinho"))
        self.assertEqual(list(resposta.context["itens"]), [])
        self.assertEqual(self.sessao(), [])
        self.assertIn(("aviso", "Item selecionado indisponível no cardápio e por isso foi retirado do carrinho."),
                      mensagens(resposta))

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


class StatusRegraTest(TestCase):
    """RN09 e RF10 em regras.py: sem servidor."""

    def test_cada_status_vai_para_o_seguinte_ou_cancelada(self):
        self.assertEqual(status_permitidos(StatusEncomenda.RECEBIDA), [StatusEncomenda.CONFIRMADA, StatusEncomenda.CANCELADA])
        self.assertEqual(status_permitidos("confirmada"), [StatusEncomenda.PRONTA, StatusEncomenda.CANCELADA])
        self.assertEqual(status_permitidos(StatusEncomenda.PRONTA), [StatusEncomenda.ENTREGUE, StatusEncomenda.CANCELADA])

    def test_entregue_e_cancelada_sao_o_fim_do_caminho(self):
        self.assertEqual(status_permitidos(StatusEncomenda.ENTREGUE), [])
        self.assertEqual(status_permitidos(StatusEncomenda.CANCELADA), [])

    def test_total_do_dia_vazio_e_zero(self):
        self.assertEqual(total_do_dia([]), Decimal("0.00"))


class PainelTest(TestCase):
    """Encontro 21: a área da Dona Lia. Só a equipe (is_staff) entra; lista do dia, status (RN09) e total (RF10)."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE, preco=Decimal("12.00"))
        cls.dia = date.today() + timedelta(days=10)
        cls.dona = Usuario.objects.create_user("dona", password="senha-teste-123", is_staff=True)
        cls.cliente = Usuario.objects.create_user("cliente", password="senha-teste-123")

    def encomenda(self, nome="Cliente Teste", quantidade=1, dia=None, status=StatusEncomenda.RECEBIDA):
        nova = Encomenda.objects.create(nome=nome, telefone="(00) 00000-0000", data_entrega=dia or self.dia,
                                        forma=Forma.RETIRADA, status=status)
        nova.itens.create(produto=self.pote, quantidade=quantidade)
        return nova

    def painel(self, dia=None):
        return self.client.get(reverse("painel"), {"data": (dia or self.dia).isoformat()})

    def test_lista_so_o_dia_escolhido_na_ordem_de_chegada(self):
        self.encomenda("Primeira Cliente")
        self.encomenda("Segunda Cliente", quantidade=2)
        self.encomenda("Outro Dia", dia=self.dia + timedelta(days=1))
        self.client.force_login(self.dona)
        resposta = self.painel()
        self.assertEqual([e.nome for e in resposta.context["encomendas"]], ["Primeira Cliente", "Segunda Cliente"])
        self.assertContains(resposta, "2 × Brigadeiro de pote")
        self.assertContains(resposta, "Marcar como confirmada")

    def test_sem_data_abre_no_dia_de_hoje(self):
        self.client.force_login(self.dona)
        self.assertEqual(self.client.get(reverse("painel")).context["dia"], date.today())

    def test_total_do_dia_sem_as_canceladas(self):
        self.encomenda(quantidade=1)
        self.encomenda(quantidade=2)
        self.encomenda(quantidade=5, status=StatusEncomenda.CANCELADA)
        self.client.force_login(self.dona)
        resposta = self.painel()
        self.assertEqual(resposta.context["total_do_dia"], Decimal("36.00"))
        self.assertContains(resposta, "R$ 36,00")

    def test_dia_vazio_avisa_e_soma_zero(self):
        self.client.force_login(self.dona)
        resposta = self.painel()
        self.assertContains(resposta, "Nenhuma encomenda para esse dia.")
        self.assertContains(resposta, "R$ 0,00")

    def test_dashboard_mostra_produto_faturamento_e_zona_do_dia(self):
        pote = self.encomenda("Primeira Cliente", quantidade=2)
        pote.forma = Forma.ENTREGA
        pote.zona = Zona.ZONA_2
        pote.endereco = "Rua Exemplo, 100"
        pote.save(update_fields=["forma", "zona", "endereco"])

        segunda = self.encomenda("Segunda Cliente", quantidade=1)
        segunda.forma = Forma.ENTREGA
        segunda.zona = Zona.ZONA_2
        segunda.endereco = "Rua Exemplo, 200"
        segunda.save(update_fields=["forma", "zona", "endereco"])

        self.client.force_login(self.dona)
        resposta = self.painel()

        self.assertEqual(resposta.context["produto_mais_pedido"]["quantidade"], 3)
        self.assertEqual(resposta.context["zona_mais_requisitada"]["nome"], Zona.ZONA_2.label)
        self.assertContains(resposta, "Produto mais pedido")
        self.assertContains(resposta, "Faturamento")
        self.assertContains(resposta, "Zona mais requisitada")
        self.assertContains(resposta, "Histórico de Pedidos")
        self.assertContains(resposta, 'class="painel-resumo"')
        self.assertContains(resposta, "Abrir ou fechar resumo do dia")

    def test_dashboard_nao_conta_canceladas_nos_indicadores(self):
        ativa = self.encomenda("Cliente Ativo", quantidade=1)
        ativa.forma = Forma.ENTREGA
        ativa.zona = Zona.ZONA_1
        ativa.endereco = "Rua Exemplo, 300"
        ativa.save(update_fields=["forma", "zona", "endereco"])

        cancelada = self.encomenda("Cliente Cancelado", quantidade=5, status=StatusEncomenda.CANCELADA)
        cancelada.forma = Forma.ENTREGA
        cancelada.zona = Zona.ZONA_3
        cancelada.endereco = "Rua Exemplo, 400"
        cancelada.save(update_fields=["forma", "zona", "endereco"])

        self.client.force_login(self.dona)
        resposta = self.painel()

        self.assertEqual(resposta.context["produto_mais_pedido"]["quantidade"], 1)
        self.assertEqual(resposta.context["zona_mais_requisitada"]["nome"], Zona.ZONA_1.label)

    def test_cliente_logado_nao_ve_o_painel(self):
        self.client.force_login(self.cliente)
        resposta = self.painel()
        self.assertRedirects(resposta, reverse("inicio"))
        self.assertIn(("aviso", "Essa página é só da equipe da Doce Lia."), mensagens(resposta))

    def test_painel_nao_faz_consulta_por_linha(self):
        for _ in range(3):
            self.encomenda()
        self.client.force_login(self.dona)
        # sessão, usuário, encomendas, itens e produtos: o número não cresce com a quantidade de encomendas
        with self.assertNumQueries(5):
            self.painel()

    def test_mudar_para_o_proximo_status_grava_e_volta_ao_dia(self):
        encomenda = self.encomenda()
        self.client.force_login(self.dona)
        resposta = self.client.post(reverse("painel_status", args=[encomenda.id]), {"status": StatusEncomenda.CONFIRMADA})
        self.assertRedirects(resposta, f"{reverse('painel')}?data={self.dia.isoformat()}")
        encomenda.refresh_from_db()
        self.assertEqual(encomenda.status, StatusEncomenda.CONFIRMADA)
        self.assertIn(("sucesso", f"Encomenda nº {encomenda.id}: confirmada."), mensagens(resposta))

    def test_pular_status_e_recusado(self):
        encomenda = self.encomenda()
        self.client.force_login(self.dona)
        for invalido in (StatusEncomenda.ENTREGUE, "voando", ""):
            with self.subTest(status=invalido):
                resposta = self.client.post(reverse("painel_status", args=[encomenda.id]), {"status": invalido})
                encomenda.refresh_from_db()
                self.assertEqual(encomenda.status, StatusEncomenda.RECEBIDA)
                self.assertIn(("erro", "Essa mudança de status não é permitida."), mensagens(resposta))

    def test_entregue_fica_sem_botao(self):
        self.encomenda(status=StatusEncomenda.ENTREGUE)
        self.client.force_login(self.dona)
        resposta = self.painel()
        self.assertNotContains(resposta, "Marcar como")
        self.assertContains(resposta, "Fim do caminho")

    def test_status_por_get_da_405(self):
        encomenda = self.encomenda()
        self.client.force_login(self.dona)
        self.assertEqual(self.client.get(reverse("painel_status", args=[encomenda.id])).status_code, 405)

    def test_cliente_nao_muda_status(self):
        encomenda = self.encomenda()
        self.client.force_login(self.cliente)
        self.client.post(reverse("painel_status", args=[encomenda.id]), {"status": StatusEncomenda.CONFIRMADA})
        encomenda.refresh_from_db()
        self.assertEqual(encomenda.status, StatusEncomenda.RECEBIDA)


class ConfirmacaoProtegidaTest(TestCase):
    """/encomenda/<id>/ok/ só abre para a equipe, o dono da conta ou quem fez a encomenda neste navegador."""

    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE, preco=Decimal("12.00"))
        cls.dona = Usuario.objects.create_user("dona", password="senha-teste-123", is_staff=True)
        cls.cliente = Usuario.objects.create_user("cliente", password="senha-teste-123")
        cls.outro = Usuario.objects.create_user("outro", password="senha-teste-123")

    def dados(self):
        return {"nome": "Cliente Teste", "telefone": "00000000000", "data_entrega": (date.today() + timedelta(days=10)).isoformat(),
                "forma": Forma.RETIRADA, "produto": self.pote.id, "sabor": "Chocolate", "quantidade": 1}

    def confirmacao(self, encomenda):
        return self.client.get(reverse("encomenda_ok", args=[encomenda.id]))

    def test_visitante_ve_a_que_acabou_de_fazer(self):
        self.client.post(reverse("encomenda"), self.dados())
        self.assertEqual(self.confirmacao(Encomenda.objects.get()).status_code, 200)

    def test_outro_navegador_nao_ve(self):
        self.client.post(reverse("encomenda"), self.dados())
        encomenda = Encomenda.objects.get()
        self.client.logout()  # sessão nova: como outra pessoa trocando o número no endereço
        self.assertEqual(self.confirmacao(encomenda).status_code, 404)

    def test_dono_da_conta_ve_mesmo_depois_de_sair_e_entrar(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("encomenda"), self.dados())
        encomenda = Encomenda.objects.get()
        self.client.logout()
        self.client.force_login(self.cliente)
        self.assertEqual(self.confirmacao(encomenda).status_code, 200)

    def test_outro_cliente_logado_nao_ve(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("encomenda"), self.dados())
        encomenda = Encomenda.objects.get()
        self.client.logout()
        self.client.force_login(self.outro)
        self.assertEqual(self.confirmacao(encomenda).status_code, 404)

    def test_equipe_ve_qualquer_uma(self):
        self.client.post(reverse("encomenda"), self.dados())
        encomenda = Encomenda.objects.get()
        self.client.logout()
        self.client.force_login(self.dona)
        self.assertEqual(self.confirmacao(encomenda).status_code, 200)

    def test_finalizar_o_carrinho_tambem_libera_a_confirmacao(self):
        self.client.post(reverse("carrinho_adicionar", args=[self.pote.id]), {"quantidade": 1})
        dados = {k: v for k, v in self.dados().items() if k not in ("produto", "sabor", "quantidade")}
        resposta = self.client.post(reverse("carrinho"), dados)
        self.assertRedirects(resposta, reverse("encomenda_ok", args=[Encomenda.objects.get().id]))
