"""Feriados nacionais pela BrasilAPI. Se a API falhar, a encomenda segue: melhor conferir depois que perder a venda."""
import json
import logging
from datetime import date
from http.client import HTTPException
from urllib.request import urlopen

from django.core.cache import cache

URL = "https://brasilapi.com.br/api/feriados/v1/{ano}"
TIMEOUT_SEGUNDOS = 3
CACHE_TTL_SEGUNDOS = 30 * 24 * 60 * 60

logger = logging.getLogger(__name__)


def feriados_do_ano(ano):
    """Devolve {data: nome}. API fora do ar ou resposta estranha: devolve vazio, registra no log e não guarda no cache."""
    chave_cache = f"loja:feriados:{ano}"
    feriados = cache.get(chave_cache)
    if feriados is not None:
        return feriados

    try:
        with urlopen(URL.format(ano=ano), timeout=TIMEOUT_SEGUNDOS) as resposta:
            feriados = {date.fromisoformat(item["date"]): str(item["name"]) for item in json.load(resposta)}
    except (OSError, HTTPException, ValueError, KeyError, TypeError) as erro:
        logger.warning("Feriados de %s não conferidos: %r", ano, erro)
        return {}

    cache.set(chave_cache, feriados, timeout=CACHE_TTL_SEGUNDOS)
    return feriados
