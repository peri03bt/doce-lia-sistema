"""Executor dos testes: nenhum teste depende da BrasilAPI estar no ar."""
from io import BytesIO
from unittest.mock import patch

from django.test.runner import DiscoverRunner


class SemFeriadosRunner(DiscoverRunner):
    """Por padrão a API de feriados responde uma lista vazia. O teste que precisa de feriado troca a resposta."""

    def run_tests(self, *args, **kwargs):
        with patch("loja.feriados.urlopen", side_effect=lambda *a, **k: BytesIO(b"[]")):
            return super().run_tests(*args, **kwargs)
