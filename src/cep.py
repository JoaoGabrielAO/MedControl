"""
Consulta de endereço pelo CEP usando a API pública ViaCEP.

É a única dependência externa do MedControl, por isso é a parte mais
importante de observar: medimos latência, sucesso e falhas de cada chamada.
O CEP digitado NÃO é registrado em log (pode identificar onde a pessoa mora).
"""

import os
import time

import requests
from opentelemetry import trace

from src.telemetry import VIACEP_LATENCIA, VIACEP_REQUISICOES, log_evento, tracer

# A URL pode ser trocada por variável de ambiente para SIMULAR INCIDENTES
# (ex.: apontar para um endereço que não responde e ver o alerta disparar)
URL_VIACEP = os.getenv("MEDCONTROL_VIACEP_URL") or "https://viacep.com.br/ws/{cep}/json/"
TEMPO_LIMITE_SEGUNDOS = 10


class CepInvalidoError(ValueError):
    """O CEP digitado não tem 8 números."""


class CepNaoEncontradoError(LookupError):
    """O CEP tem formato correto, mas não existe."""


class ViaCepIndisponivelError(RuntimeError):
    """A API ViaCEP não respondeu ou respondeu com erro."""


def cep_e_valido(cep):
    """Um CEP válido tem exatamente 8 dígitos."""
    return len(cep) == 8 and cep.isdigit()


def buscar_endereco(cep):
    """
    Busca o endereço de um CEP e devolve um texto formatado.

    Levanta:
        CepInvalidoError, CepNaoEncontradoError ou ViaCepIndisponivelError
    """
    cep = (cep or "").strip().replace("-", "")

    if not cep_e_valido(cep):
        VIACEP_REQUISICOES.labels(resultado="invalido").inc()
        raise CepInvalidoError("Digite um CEP válido com 8 números.")

    with tracer.start_as_current_span("consultar_viacep") as span:
        span.set_attribute("http.method", "GET")
        span.set_attribute("server.address", "viacep.com.br")

        inicio = time.perf_counter()
        try:
            resposta = requests.get(URL_VIACEP.format(cep=cep), timeout=TEMPO_LIMITE_SEGUNDOS)
        except requests.RequestException as erro:
            _registrar(span, inicio, "falha_conexao", "ERROR", erro=type(erro).__name__)
            raise ViaCepIndisponivelError("Sem conexão com o ViaCEP.") from erro

        span.set_attribute("http.status_code", resposta.status_code)

        if resposta.status_code != 200:
            _registrar(span, inicio, "erro_http", "ERROR", status_code=resposta.status_code)
            raise ViaCepIndisponivelError("Erro ao comunicar com a API do ViaCEP.")

        dados = resposta.json()
        if "erro" in dados:
            _registrar(span, inicio, "nao_encontrado", "WARNING")
            raise CepNaoEncontradoError("CEP não encontrado. Verifique os números.")

        _registrar(span, inicio, "sucesso", "INFO")
        return (
            f"{dados.get('logradouro', '')}, {dados.get('bairro', '')} - "
            f"{dados.get('localidade', '')}/{dados.get('uf', '')}"
        )


def _registrar(span, inicio, resultado, nivel, **campos):
    duracao = time.perf_counter() - inicio
    VIACEP_REQUISICOES.labels(resultado=resultado).inc()
    VIACEP_LATENCIA.observe(duracao)
    span.set_attribute("medcontrol.resultado", resultado)
    if nivel == "ERROR":
        span.set_status(trace.Status(trace.StatusCode.ERROR))
    log_evento(
        nivel,
        f"viacep_{resultado}",
        dependencia="viacep",
        duration_ms=round(duracao * 1000, 2),
        **campos,
    )
