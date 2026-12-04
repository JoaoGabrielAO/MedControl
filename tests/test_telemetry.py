"""
Testes da observabilidade (logs, métricas e traces).

"Observabilidade começa no desenvolvimento": se a instrumentação quebrar,
o CI avisa antes de ir para produção.
"""

import json
import logging

import pytest
from prometheus_client import REGISTRY

from src.storage import MedicationStorage
from src.telemetry import FormatadorJson, log_evento, medir_operacao


def valor_metrica(nome, **labels):
    """Lê o valor atual de uma métrica do Prometheus (0 se ainda não existe)."""
    return REGISTRY.get_sample_value(nome, labels) or 0.0


@pytest.fixture
def storage(tmp_path):
    return MedicationStorage(filepath=str(tmp_path / "meds.json"))


@pytest.fixture
def logs_capturados():
    """Captura as linhas JSON produzidas pelo logger do MedControl."""
    linhas = []

    class Coletor(logging.Handler):
        def emit(self, record):
            linhas.append(json.loads(FormatadorJson().format(record)))

    logger = logging.getLogger("medcontrol")
    coletor = Coletor()
    logger.addHandler(coletor)
    yield linhas
    logger.removeHandler(coletor)


class TestMetricas:
    def test_cadastro_incrementa_contador_de_sucesso(self, storage):
        antes = valor_metrica(
            "medcontrol_operacoes_total", operacao="cadastrar_medicamento", resultado="sucesso"
        )
        storage.add("Losartana", "50mg", ["08:00"])
        depois = valor_metrica(
            "medcontrol_operacoes_total", operacao="cadastrar_medicamento", resultado="sucesso"
        )
        assert depois == antes + 1

    def test_cadastro_invalido_conta_como_invalido(self, storage):
        antes = valor_metrica(
            "medcontrol_operacoes_total", operacao="cadastrar_medicamento", resultado="invalido"
        )
        with pytest.raises(ValueError):
            storage.add("", "50mg", ["08:00"])
        depois = valor_metrica(
            "medcontrol_operacoes_total", operacao="cadastrar_medicamento", resultado="invalido"
        )
        assert depois == antes + 1

    def test_gauge_acompanha_quantidade_de_medicamentos(self, storage):
        storage.add("A", "1mg", ["08:00"])
        med = storage.add("B", "1mg", ["09:00"])
        assert valor_metrica("medcontrol_medicamentos_cadastrados") == 2
        storage.remove(med.id)
        assert valor_metrica("medcontrol_medicamentos_cadastrados") == 1

    def test_histograma_registra_duracao(self, storage):
        antes = valor_metrica(
            "medcontrol_operacao_duracao_segundos_count", operacao="cadastrar_medicamento"
        )
        storage.add("C", "1mg", ["10:00"])
        depois = valor_metrica(
            "medcontrol_operacao_duracao_segundos_count", operacao="cadastrar_medicamento"
        )
        assert depois == antes + 1

    def test_erro_inesperado_conta_como_erro(self):
        antes = valor_metrica("medcontrol_operacoes_total", operacao="teste_falha", resultado="erro")
        with pytest.raises(RuntimeError):
            with medir_operacao("teste_falha"):
                raise RuntimeError("falha simulada")
        depois = valor_metrica("medcontrol_operacoes_total", operacao="teste_falha", resultado="erro")
        assert depois == antes + 1


class TestLogs:
    def test_log_e_json_com_campos_padrao(self, logs_capturados):
        log_evento("INFO", "evento_teste", medicamento_id=7)
        log = logs_capturados[-1]
        assert log["level"] == "INFO"
        assert log["service"] == "medcontrol"
        assert log["event"] == "evento_teste"
        assert log["medicamento_id"] == 7

    def test_log_dentro_de_operacao_tem_trace_id(self, logs_capturados):
        with medir_operacao("operacao_rastreada"):
            pass
        log = logs_capturados[-1]
        assert log["event"] == "operacao_rastreada_sucesso"
        assert len(log["trace_id"]) == 32
        assert "duration_ms" in log

    def test_logs_nao_vazam_dados_de_saude(self, storage, logs_capturados):
        """LGPD: nome do remédio, observações e contraindicações nunca vão para o log."""
        storage.add(
            "RemedioSecretoXYZ",
            "10mg",
            ["08:00"],
            notes="ObservacaoPrivada",
            contraindicacoes="ContraindicacaoPrivada",
        )
        texto_dos_logs = json.dumps(logs_capturados, ensure_ascii=False)
        assert "RemedioSecretoXYZ" not in texto_dos_logs
        assert "ObservacaoPrivada" not in texto_dos_logs
        assert "ContraindicacaoPrivada" not in texto_dos_logs


class TestRecarregamento:
    def test_modulo_pode_ser_recarregado_sem_duplicar_metricas(self):
        """Streamlit Cloud recarrega módulos sem reiniciar o processo: não pode quebrar."""
        import importlib

        import src.telemetry as telemetria

        contador_antes = telemetria.OPERACOES_TOTAL
        recarregado = importlib.reload(telemetria)
        assert recarregado.OPERACOES_TOTAL is contador_antes
        assert recarregado.VIACEP_LATENCIA is not None
