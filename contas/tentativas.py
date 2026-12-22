import hashlib
import unicodedata

from django.core.cache import cache

from .regras import MINUTOS_DE_BLOQUEIO, login_bloqueado

SEGUNDOS = MINUTOS_DE_BLOQUEIO * 60


def ip_do_pedido(request):
    """No Azure, o primeiro item de X-Forwarded-For identifica o cliente."""
    encaminhados = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if encaminhados:
        primeiro = encaminhados.split(",", 1)[0].strip()
        if primeiro:
            return primeiro
    return request.META.get("REMOTE_ADDR", "")


def _chave(request):
    usuario = unicodedata.normalize("NFKC", request.POST.get("username", "")).strip().casefold()
    identidade = f"{usuario}\0{ip_do_pedido(request)}"
    identificador = hashlib.sha256(identidade.encode("utf-8")).hexdigest()
    return f"contas:login:{identificador}"


def esta_bloqueado(request):
    return login_bloqueado(cache.get(_chave(request), 0))


def registrar_falha(request):
    chave = _chave(request)
    if cache.add(chave, 1, timeout=SEGUNDOS):
        falhas = 1
    else:
        try:
            falhas = cache.incr(chave)
        except ValueError:
            if cache.add(chave, 1, timeout=SEGUNDOS):
                falhas = 1
            else:
                falhas = cache.incr(chave)

    if not cache.touch(chave, SEGUNDOS):
        cache.set(chave, falhas, timeout=SEGUNDOS)


def zerar_falhas(request):
    cache.delete(_chave(request))
