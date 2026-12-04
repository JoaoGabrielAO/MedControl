"""
Módulo de telemetria do MedControl (observabilidade).

Aqui ficam os três sinais clássicos de observabilidade:

1. LOGS     -> registros de eventos em formato JSON (estruturados)
2. MÉTRICAS -> números ao longo do tempo, expostos para o Prometheus em /metrics
3. TRACES   -> o caminho de cada operação, enviado ao Jaeger via OpenTelemetry

Regra de segurança (LGPD): NUNCA registramos o nome do remédio, observações,
contraindicações ou CEP nos logs/métricas. Esses são dados de saúde/pessoais.
Registramos apenas IDs, contagens, durações e resultados.
"""

import json
import logging
import os
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone

from prometheus_client import REGISTRY, Counter, Gauge, Histogram, start_http_server
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

NOME_DO_SERVICO = "medcontrol"

# ---------------------------------------------------------------------------
# 1. LOGS ESTRUTURADOS (JSON)
# ---------------------------------------------------------------------------


class FormatadorJson(logging.Formatter):
    """Transforma cada linha de log em um objeto JSON (fácil de buscar no Kibana)."""

    def format(self, record):
        dados = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "service": NOME_DO_SERVICO,
            "event": record.getMessage(),
        }

        # Campos extras enviados pelo log_evento (ex.: operacao, duration_ms)
        campos_extras = getattr(record, "campos", None)
        if campos_extras:
            dados.update(campos_extras)

        # Correlação: se existe um trace ativo, gravamos o trace_id no log
        span_atual = trace.get_current_span()
        contexto = span_atual.get_span_context()
        if contexto.is_valid:
            dados["trace_id"] = format(contexto.trace_id, "032x")
            dados["span_id"] = format(contexto.span_id, "016x")

        return json.dumps(dados, ensure_ascii=False)


def _criar_logger():
    logger = logging.getLogger(NOME_DO_SERVICO)

    if logger.handlers:
        # Já foi configurado (o Streamlit reexecuta o script várias vezes)
        return logger

    nivel = os.getenv("MEDCONTROL_LOG_LEVEL", "INFO").upper()
    logger.setLevel(nivel)
    logger.propagate = False

    formatador = FormatadorJson()

    # Saída padrão (aparece no terminal e no "docker logs")
    saida_terminal = logging.StreamHandler(sys.stdout)
    saida_terminal.setFormatter(formatador)
    logger.addHandler(saida_terminal)

    # Arquivo opcional, lido pelo Filebeat para enviar ao Elastic Stack
    arquivo_de_log = os.getenv("MEDCONTROL_LOG_FILE")
    if arquivo_de_log:
        pasta = os.path.dirname(arquivo_de_log)
        if pasta:
            os.makedirs(pasta, exist_ok=True)
        saida_arquivo = logging.FileHandler(arquivo_de_log, encoding="utf-8")
        saida_arquivo.setFormatter(formatador)
        logger.addHandler(saida_arquivo)

    return logger


logger = _criar_logger()


def log_evento(nivel, evento, **campos):
    """
    Registra um evento estruturado.

    Exemplo:
        log_evento("INFO", "medicamento_cadastrado", medicamento_id=3)
    """
    numero_do_nivel = logging.getLevelName(nivel.upper())
    logger.log(numero_do_nivel, evento, extra={"campos": campos})


# ---------------------------------------------------------------------------
# 2. MÉTRICAS (Prometheus)
# ---------------------------------------------------------------------------
# Labels têm poucos valores possíveis (operação e resultado).
# Nunca usamos ID ou nome do remédio como label (cardinalidade alta).


def _metrica(classe, nome, *args, **kwargs):
    """
    Cria a métrica, ou reaproveita a que já existe.

    Alguns ambientes (como o Streamlit Cloud) recarregam este módulo sem reiniciar
    o processo. Sem isso, o Prometheus recusaria registrar o mesmo nome de novo
    (DuplicateTimeseries) e o app inteiro cairia.
    """
    try:
        return classe(nome, *args, **kwargs)
    except ValueError:
        return REGISTRY._names_to_collectors[nome]


OPERACOES_TOTAL = _metrica(
    Counter,
    "medcontrol_operacoes_total",
    "Total de operações executadas no MedControl",
    ["operacao", "resultado"],
)

DURACAO_OPERACAO = _metrica(
    Histogram,
    "medcontrol_operacao_duracao_segundos",
    "Tempo de execução de cada operação",
    ["operacao"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)

MEDICAMENTOS_CADASTRADOS = _metrica(
    Gauge,
    "medcontrol_medicamentos_cadastrados",
    "Quantidade atual de medicamentos cadastrados",
)

MEDICAMENTOS_ATRASADOS = _metrica(
    Gauge,
    "medcontrol_medicamentos_atrasados",
    "Quantidade de medicamentos com dose atrasada na última verificação",
)

VIACEP_REQUISICOES = _metrica(
    Counter,
    "medcontrol_viacep_requisicoes_total",
    "Chamadas à API externa ViaCEP",
    ["resultado"],
)

VIACEP_LATENCIA = _metrica(
    Histogram,
    "medcontrol_viacep_latencia_segundos",
    "Tempo de resposta da API ViaCEP",
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10),
)

_servidor_de_metricas_iniciado = False


def iniciar_servidor_de_metricas(porta=None):
    """
    Sobe um pequeno servidor HTTP que expõe /metrics para o Prometheus.
    Só sobe uma vez por processo.
    """
    global _servidor_de_metricas_iniciado

    if _servidor_de_metricas_iniciado:
        return False

    if porta is None:
        porta = int(os.getenv("MEDCONTROL_METRICS_PORT", "8000"))

    try:
        start_http_server(porta)
    except OSError as erro:
        # Porta ocupada: o app continua funcionando, só sem métricas
        log_evento("WARNING", "servidor_metricas_indisponivel", porta=porta, erro=str(erro))
        return False

    _servidor_de_metricas_iniciado = True
    log_evento("INFO", "servidor_metricas_iniciado", porta=porta)
    return True


# ---------------------------------------------------------------------------
# 3. TRACES (OpenTelemetry)
# ---------------------------------------------------------------------------


def _configurar_traces():
    """
    Configura o OpenTelemetry.

    - Se a variável OTEL_EXPORTER_OTLP_ENDPOINT existir (ex.: http://jaeger:4318),
      os spans são enviados via OTLP para o Jaeger.
    - Se MEDCONTROL_TRACE_CONSOLE=1, os spans são impressos no terminal.
    - Sem nenhuma das duas, os traces ainda existem (gerando trace_id para os logs),
      mas não são exportados.
    """
    provedor = TracerProvider(resource=Resource.create({"service.name": NOME_DO_SERVICO}))

    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

        provedor.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))

    if os.getenv("MEDCONTROL_TRACE_CONSOLE") == "1":
        provedor.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

    trace.set_tracer_provider(provedor)


_configurar_traces()
tracer = trace.get_tracer(NOME_DO_SERVICO)


# ---------------------------------------------------------------------------
# Junta os três sinais em um único lugar
# ---------------------------------------------------------------------------


@contextmanager
def medir_operacao(operacao, **atributos):
    """
    Mede uma operação gerando os três sinais ao mesmo tempo:
    um span (trace), métricas de contagem/duração e um log estruturado.

    Uso:
        with medir_operacao("cadastrar_medicamento"):
            ...
    """
    inicio = time.perf_counter()

    with tracer.start_as_current_span(operacao) as span:
        for chave, valor in atributos.items():
            span.set_attribute(f"medcontrol.{chave}", valor)

        try:
            yield span
        except ValueError as erro:
            # Erro de validação: culpa da entrada do usuário, não do sistema
            _finalizar(operacao, inicio, "invalido", span, "WARNING", erro, atributos)
            raise
        except Exception as erro:
            span.record_exception(erro)
            span.set_status(trace.Status(trace.StatusCode.ERROR))
            _finalizar(operacao, inicio, "erro", span, "ERROR", erro, atributos)
            raise
        else:
            _finalizar(operacao, inicio, "sucesso", span, "INFO", None, atributos)


def _finalizar(operacao, inicio, resultado, span, nivel, erro, atributos):
    duracao = time.perf_counter() - inicio

    OPERACOES_TOTAL.labels(operacao=operacao, resultado=resultado).inc()
    DURACAO_OPERACAO.labels(operacao=operacao).observe(duracao)
    span.set_attribute("medcontrol.resultado", resultado)

    campos = dict(atributos)
    campos["operacao"] = operacao
    campos["resultado"] = resultado
    campos["duration_ms"] = round(duracao * 1000, 2)
    if erro is not None:
        campos["erro"] = type(erro).__name__

    log_evento(nivel, f"{operacao}_{resultado}", **campos)
