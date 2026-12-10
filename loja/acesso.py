# Ajuda: guia do professor E21
"""Quem pode ver uma encomenda: a equipe, o dono da conta ou quem acabou de fazê-la neste navegador.

Sem isto, /encomenda/1/ok/, /encomenda/2/ok/... mostrariam nome, itens e endereço de qualquer cliente
para quem trocasse o número no endereço.
"""
CHAVE_ENCOMENDAS = "encomendas_feitas"
ENCOMENDAS_LEMBRADAS = 20  # as mais recentes bastam; a lista da sessão não cresce sem fim


def guardar_na_sessao(request, encomenda):
    """O visitante sem conta volta à confirmação da própria encomenda pela sessão (o logout apaga)."""
    feitas = request.session.get(CHAVE_ENCOMENDAS, [])
    request.session[CHAVE_ENCOMENDAS] = (feitas + [encomenda.id])[-ENCOMENDAS_LEMBRADAS:]


def pode_ver_encomenda(request, encomenda):
    usuario = request.user
    if usuario.is_staff:
        return True
    if usuario.is_authenticated and encomenda.usuario_id == usuario.pk:
        return True
    return encomenda.id in request.session.get(CHAVE_ENCOMENDAS, [])
