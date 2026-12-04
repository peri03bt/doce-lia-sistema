"""A imagem acompanha o produto: trocou, limpou ou apagou o produto, o arquivo antigo sai da pasta media/.

O Django só grava o arquivo novo e nunca apaga o antigo. Sem isto, cada troca de foto no admin deixa um
arquivo órfão em media/produtos/.
"""
from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import Produto


def apagar_imagem_sem_uso(nome, storage):
    """Apaga o arquivo se nenhum produto aponta mais para ele (dois produtos podem dividir a mesma foto)."""
    if not nome or Produto.objects.filter(imagem=nome).exists():
        return
    storage.delete(nome)


def apagar_depois_de_gravar(nome, storage):
    # Só depois que o banco confirmou: se a gravação falhar, o arquivo antigo continua valendo.
    transaction.on_commit(lambda: apagar_imagem_sem_uso(nome, storage))


@receiver(pre_save, sender=Produto)
def lembrar_imagem_antiga(sender, instance, **kwargs):
    antigo = Produto.objects.filter(pk=instance.pk).only("imagem").first() if instance.pk else None
    instance._imagem_antiga = antigo.imagem.name if antigo else ""


@receiver(post_save, sender=Produto)
def apagar_imagem_trocada(sender, instance, **kwargs):
    antiga = getattr(instance, "_imagem_antiga", "")
    if antiga and antiga != instance.imagem.name:
        apagar_depois_de_gravar(antiga, instance.imagem.storage)


@receiver(post_delete, sender=Produto)
def apagar_imagem_do_produto_apagado(sender, instance, **kwargs):
    if instance.imagem:
        apagar_depois_de_gravar(instance.imagem.name, instance.imagem.storage)
