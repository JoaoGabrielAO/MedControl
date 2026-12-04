"""
Testes da consulta de CEP (ViaCEP).

A API externa é simulada (mock): os testes não dependem de internet
e conseguem reproduzir falhas como timeout e erro 500.
"""

from unittest.mock import MagicMock, patch

import pytest
import requests
from prometheus_client import REGISTRY

from src.cep import (
    CepInvalidoError,
    CepNaoEncontradoError,
    ViaCepIndisponivelError,
    buscar_endereco,
    cep_e_valido,
)


def valor_metrica(resultado):
    return (
        REGISTRY.get_sample_value("medcontrol_viacep_requisicoes_total", {"resultado": resultado})
        or 0.0
    )


def resposta_falsa(status_code=200, dados=None):
    resposta = MagicMock()
    resposta.status_code = status_code
    resposta.json.return_value = dados or {}
    return resposta


class TestValidacaoCep:
    @pytest.mark.parametrize("cep", ["70000000", "72000123"])
    def test_cep_valido(self, cep):
        assert cep_e_valido(cep)

    @pytest.mark.parametrize("cep", ["", "1234567", "123456789", "7000a000"])
    def test_cep_invalido(self, cep):
        assert not cep_e_valido(cep)

    def test_cep_invalido_nao_chama_api(self):
        with patch("src.cep.requests.get") as get:
            with pytest.raises(CepInvalidoError):
                buscar_endereco("123")
            get.assert_not_called()


class TestConsultaViaCep:
    def test_sucesso_retorna_endereco_formatado(self):
        dados = {"logradouro": "QS 1", "bairro": "Taguatinga", "localidade": "Brasília", "uf": "DF"}
        antes = valor_metrica("sucesso")
        with patch("src.cep.requests.get", return_value=resposta_falsa(200, dados)):
            endereco = buscar_endereco("72000-000")
        assert endereco == "QS 1, Taguatinga - Brasília/DF"
        assert valor_metrica("sucesso") == antes + 1

    def test_cep_inexistente(self):
        with patch("src.cep.requests.get", return_value=resposta_falsa(200, {"erro": True})):
            with pytest.raises(CepNaoEncontradoError):
                buscar_endereco("99999999")

    def test_erro_http_da_api(self):
        antes = valor_metrica("erro_http")
        with patch("src.cep.requests.get", return_value=resposta_falsa(500)):
            with pytest.raises(ViaCepIndisponivelError):
                buscar_endereco("70000000")
        assert valor_metrica("erro_http") == antes + 1

    def test_timeout_vira_falha_de_conexao(self):
        """Cenário de incidente: a API externa fica lenta e estoura o tempo limite."""
        antes = valor_metrica("falha_conexao")
        with patch("src.cep.requests.get", side_effect=requests.Timeout()):
            with pytest.raises(ViaCepIndisponivelError):
                buscar_endereco("70000000")
        assert valor_metrica("falha_conexao") == antes + 1

    def test_requisicao_usa_timeout(self):
        with patch("src.cep.requests.get", return_value=resposta_falsa(200, {})) as get:
            buscar_endereco("70000000")
        assert get.call_args.kwargs["timeout"] > 0
