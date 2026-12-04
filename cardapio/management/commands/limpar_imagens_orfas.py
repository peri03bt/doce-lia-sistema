"""Lista (e, com --apagar, apaga) as imagens de media/produtos/ que nenhum produto usa.

Serve para o que acumulou antes da limpeza automática do cardapio/signals.py.
Sem --apagar só mostra a lista: nada sai do disco.
"""
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand

from cardapio.models import Produto

PASTA = Produto._meta.get_field("imagem").upload_to


class Command(BaseCommand):
    help = "Lista as imagens de produto que nenhum produto usa; com --apagar, apaga."

    def add_arguments(self, parser):
        parser.add_argument("--apagar", action="store_true", help="apaga de verdade (sem isto, só lista)")

    def handle(self, *args, apagar=False, **options):
        if not default_storage.exists(PASTA):
            self.stdout.write("Pasta de imagens ainda não existe.")
            return
        em_uso = set(Produto.objects.exclude(imagem="").values_list("imagem", flat=True))
        _, arquivos = default_storage.listdir(PASTA)
        orfas = sorted(PASTA + nome for nome in arquivos if PASTA + nome not in em_uso)
        if not orfas:
            self.stdout.write(self.style.SUCCESS("Nenhuma imagem órfã."))
            return
        for nome in orfas:
            if apagar:
                default_storage.delete(nome)
            self.stdout.write(("apagada: " if apagar else "órfã: ") + nome)
        if not apagar:
            self.stdout.write(self.style.WARNING(f"{len(orfas)} órfã(s). Rode com --apagar para apagar."))
