import json
import re
from json import JSONDecodeError
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from django.core.cache import cache

CACHE_TTL_SEGUNDOS = 24 * 60 * 60
TIMEOUT_SEGUNDOS = 3


class CepInvalido(Exception):
    pass


class CepNaoEncontrado(Exception):
    pass


class CepIndisponivel(Exception):
    pass


def _normalizar_cep(cep):
    if not re.fullmatch(r"[0-9]{5}-?[0-9]{3}", cep):
        raise CepInvalido
    return cep.replace("-", "")


def _consultar_json(url):
    try:
        with urlopen(url, timeout=TIMEOUT_SEGUNDOS) as resposta:
            dados = json.load(resposta)
    except HTTPError as erro:
        if erro.code == 404:
            raise CepNaoEncontrado from erro
        raise CepIndisponivel from erro
    except (URLError, TimeoutError, OSError, JSONDecodeError, UnicodeDecodeError) as erro:
        raise CepIndisponivel from erro

    if not isinstance(dados, dict):
        raise CepIndisponivel
    return dados


def _montar_resposta(cep, dados, campos):
    valores = {}
    for campo, origem in campos.items():
        valor = dados.get(origem, "")
        if valor is None and campo in ("rua", "bairro"):
            valor = ""
        if not isinstance(valor, str):
            raise CepIndisponivel
        valores[campo] = valor.strip()

    if not valores["cidade"] or not valores["uf"]:
        raise CepIndisponivel

    return {
        "cep": f"{cep[:5]}-{cep[5:]}",
        "rua": valores["rua"],
        "bairro": valores["bairro"],
        "cidade": valores["cidade"],
        "uf": valores["uf"],
    }


def _buscar_viacep(cep):
    dados = _consultar_json(f"https://viacep.com.br/ws/{cep}/json/")
    if dados.get("erro") is True:
        raise CepNaoEncontrado
    return _montar_resposta(
        cep,
        dados,
        {"rua": "logradouro", "bairro": "bairro", "cidade": "localidade", "uf": "uf"},
    )


def _buscar_brasilapi(cep):
    dados = _consultar_json(f"https://brasilapi.com.br/api/cep/v1/{cep}")
    return _montar_resposta(
        cep,
        dados,
        {"rua": "street", "bairro": "neighborhood", "cidade": "city", "uf": "state"},
    )


def buscar_cep(cep):
    cep_normalizado = _normalizar_cep(cep)
    chave_cache = f"loja:cep:{cep_normalizado}"
    resultado = cache.get(chave_cache)
    if resultado is not None:
        return resultado

    try:
        resultado = _buscar_viacep(cep_normalizado)
    except (CepIndisponivel, CepNaoEncontrado):
        resultado = _buscar_brasilapi(cep_normalizado)

    cache.set(chave_cache, resultado, timeout=CACHE_TTL_SEGUNDOS)
    return resultado
