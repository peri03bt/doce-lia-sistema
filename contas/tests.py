"""Testes das contas (E21): cadastro do cliente e a encomenda ligada a quem entrou. Só dados fictícios."""
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from cardapio.choices import Categoria
from cardapio.models import Produto
from loja.choices import Forma, Zona
from loja.models import Encomenda

from .regras import MAXIMO_DE_FALHAS, MINUTOS_DE_BLOQUEIO, login_bloqueado

Usuario = get_user_model()


def mensagens(resposta):
    return [(m.tags, str(m)) for m in get_messages(resposta.wsgi_request)]


class RegraDoLoginTest(SimpleTestCase):
    def test_cinco_falhas_bloqueiam_por_quinze_minutos(self):
        self.assertEqual(MAXIMO_DE_FALHAS, 5)
        self.assertEqual(MINUTOS_DE_BLOQUEIO, 15)
        self.assertFalse(login_bloqueado(4))
        self.assertTrue(login_bloqueado(5))


class CadastroTest(TestCase):
    def dados(self, **extra):
        base = {"username": "cliente.teste", "first_name": "Cliente Teste", "email": "cliente@exemplo.com",
                "telefone": "00000000000", "endereco": "Rua Exemplo, 100", "zona": Zona.ZONA_2,
                "password1": "senha-teste-123", "password2": "senha-teste-123"}
        base.update(extra)
        return base

    def test_usuario_e_o_model_do_projeto(self):
        self.assertEqual(Usuario._meta.label, "contas.Usuario")

    def test_cadastro_abre(self):
        self.assertContains(self.client.get(reverse("cadastro")), "Criar conta")

    def test_cadastro_cria_cliente_entra_e_avisa(self):
        resposta = self.client.post(reverse("cadastro"), self.dados())
        self.assertRedirects(resposta, reverse("inicio"))
        usuario = Usuario.objects.get()
        self.assertEqual(usuario.telefone, "(00) 00000-0000")
        self.assertFalse(usuario.is_staff)  # cadastro do site nunca cria conta da equipe
        self.assertTrue(usuario.check_password("senha-teste-123"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), usuario.pk)
        self.assertIn(("sucesso", "Conta criada! Olá, Cliente Teste."), mensagens(resposta))

    def test_is_staff_no_post_e_ignorado(self):
        self.client.post(reverse("cadastro"), self.dados(is_staff="on"))
        self.assertFalse(Usuario.objects.get().is_staff)

    def test_nome_e_telefone_sao_obrigatorios(self):
        resposta = self.client.post(reverse("cadastro"), self.dados(first_name="", telefone=""))
        self.assertFalse(Usuario.objects.exists())
        self.assertIn("first_name", resposta.context["form"].errors)
        self.assertIn("telefone", resposta.context["form"].errors)
        self.assertIn(("erro", "A conta não foi criada. Confira os campos marcados."), mensagens(resposta))

    def test_senhas_diferentes_recusadas(self):
        resposta = self.client.post(reverse("cadastro"), self.dados(password2="outra-senha-456"))
        self.assertFalse(Usuario.objects.exists())
        self.assertIn("password2", resposta.context["form"].errors)

    def test_usuario_repetido_recusado(self):
        Usuario.objects.create_user("cliente.teste", password="senha-teste-123")
        resposta = self.client.post(reverse("cadastro"), self.dados())
        self.assertEqual(Usuario.objects.count(), 1)
        self.assertIn("username", resposta.context["form"].errors)

    def test_quem_ja_entrou_volta_para_o_inicio(self):
        self.client.force_login(Usuario.objects.create_user("cliente", password="senha-teste-123"))
        self.assertRedirects(self.client.get(reverse("cadastro")), reverse("inicio"))


class LimiteTentativasLoginTest(TestCase):
    AVISO = ("erro", "Muitas tentativas erradas. Espere 15 minutos para tentar de novo.")

    @classmethod
    def setUpTestData(cls):
        Usuario.objects.create_user("teste", password="senha-teste-123")
        Usuario.objects.create_user("outro", password="outra-senha-456")

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def tentar_login(self, usuario="teste", senha="senha-errada", encaminhados="203.0.113.10, 10.0.0.1"):
        return self.client.post(
            reverse("login"),
            {"username": usuario, "password": senha},
            HTTP_X_FORWARDED_FOR=encaminhados,
        )

    def test_quinta_falha_bloqueia_senha_certa_pelo_primeiro_ip_encaminhado(self):
        for _ in range(5):
            resposta = self.tentar_login()

        self.assertIn(
            self.AVISO,
            mensagens(resposta),
        )

        resposta = self.tentar_login(senha="senha-teste-123", encaminhados="203.0.113.10, 10.0.0.2")
        self.assertEqual(resposta.status_code, 200)
        self.assertIn(self.AVISO, mensagens(resposta))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_contador_isolado_por_usuario_e_ip(self):
        for _ in range(5):
            self.tentar_login()

        outra_conta = self.tentar_login(usuario="outro", senha="outra-senha-456")
        self.assertRedirects(outra_conta, reverse("inicio"))
        self.client.logout()

        outro_ip = self.tentar_login(senha="senha-teste-123", encaminhados="203.0.113.11, 10.0.0.1")
        self.assertRedirects(outro_ip, reverse("inicio"))

    def test_login_certo_zera_as_falhas(self):
        for _ in range(4):
            self.tentar_login()

        resposta = self.tentar_login(senha="senha-teste-123")
        self.assertRedirects(resposta, reverse("inicio"))
        self.client.logout()

        for _ in range(4):
            resposta = self.tentar_login()
        self.assertIn(
            ("erro", "Usuário ou senha errados. Maiúscula e minúscula fazem diferença."),
            mensagens(resposta),
        )

    def test_nome_normalizado_nao_escapa_do_bloqueio(self):
        for _ in range(5):
            self.tentar_login(usuario="ＴＥＳＴＥ")

        resposta = self.tentar_login(senha="senha-teste-123")
        self.assertIn(self.AVISO, mensagens(resposta))
        self.assertNotIn("_auth_user_id", self.client.session)


class EncomendaDoClienteTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.pote = Produto.objects.create(nome="Brigadeiro de pote", categoria=Categoria.POTE, preco=Decimal("12.00"))
        cls.cliente = Usuario.objects.create_user("cliente", password="senha-teste-123", first_name="Cliente Teste",
                                                  telefone="(00) 00000-0000", endereco="Rua Exemplo, 100", zona=Zona.ZONA_1)

    def dados(self):
        return {"nome": "Cliente Teste", "telefone": "00000000000", "data_entrega": (date.today() + timedelta(days=10)).isoformat(),
                "forma": Forma.RETIRADA, "produto": self.pote.id, "sabor": "Chocolate", "quantidade": 1}

    def test_formulario_vem_com_os_dados_da_conta(self):
        self.client.force_login(self.cliente)
        iniciais = self.client.get(reverse("encomenda")).context["form"].initial
        self.assertEqual(iniciais["nome"], "Cliente Teste")
        self.assertEqual(iniciais["telefone"], "(00) 00000-0000")
        self.assertEqual(iniciais["zona"], Zona.ZONA_1)

    def test_encomenda_de_quem_entrou_fica_ligada_a_conta(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("encomenda"), self.dados())
        self.assertEqual(Encomenda.objects.get().usuario, self.cliente)

    def test_carrinho_de_quem_entrou_fica_ligado_a_conta(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("carrinho_adicionar", args=[self.pote.id]), {"quantidade": 2})
        dados = {k: v for k, v in self.dados().items() if k not in ("produto", "sabor", "quantidade")}
        self.client.post(reverse("carrinho"), dados)
        self.assertEqual(Encomenda.objects.get().usuario, self.cliente)

    def test_visitante_compra_sem_conta(self):
        self.client.post(reverse("encomenda"), self.dados())
        self.assertIsNone(Encomenda.objects.get().usuario)

    def test_apagar_a_conta_nao_apaga_a_encomenda(self):
        self.client.force_login(self.cliente)
        self.client.post(reverse("encomenda"), self.dados())
        self.cliente.delete()
        self.assertIsNone(Encomenda.objects.get().usuario)
