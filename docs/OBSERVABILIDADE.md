# 🔭 Observabilidade, Telemetria e DevSecOps no MedControl

> Como o MedControl emite **métricas, logs e traces**, como esses sinais são coletados por
> **Prometheus, Grafana, Jaeger (OpenTelemetry) e Elastic Stack**, e quais práticas de
> **segurança** fazem parte do pipeline.

---

## 1. Por que observar um app de medicamentos?

Em um sistema que avisa idosos e cuidadores sobre **doses atrasadas**, uma falha silenciosa
pode fazer alguém perder um remédio. Por isso não basta saber se o app "está no ar"
(monitoramento). Também precisamos conseguir explicar **por que** algo deu errado
(observabilidade).

| Pergunta | Sinal que responde | Onde ver |
|---|---|---|
| Quantas operações? Com que frequência? Quantas falharam? | **Métricas** | Prometheus / Grafana |
| O que aconteceu exatamente naquele momento? | **Logs** estruturados (JSON) | Terminal / Kibana |
| Onde a operação demorou? | **Traces** (spans) | Jaeger |

---

## 2. Arquitetura

```
                       ┌────────────── /metrics (8000) ──────────────┐
                       │                                             ▼
┌──────────────────────┴──┐   OTLP/HTTP (4318)  ┌─────────┐   ┌────────────┐   ┌─────────┐
│  MedControl (Streamlit) │ ──────────────────▶ │ Jaeger  │   │ Prometheus │◀──│ Grafana │
│  src/telemetry.py       │      traces         └─────────┘   │  + alertas │   │ painel  │
│  • prometheus_client    │                                   └────────────┘   └─────────┘
│  • OpenTelemetry SDK    │   logs JSON   ┌──────────┐   ┌───────────────┐   ┌────────┐
│  • logging (JSON)       │ ────────────▶ │ Filebeat │──▶│ Elasticsearch │◀──│ Kibana │
└─────────────────────────┘  (arquivo)    └──────────┘   └───────────────┘   └────────┘
```

Todo o código de instrumentação está em [`src/telemetry.py`](../src/telemetry.py). A função
`medir_operacao()` gera **os três sinais ao mesmo tempo** para cada operação (cadastrar,
remover, salvar, carregar...):

```python
with medir_operacao("cadastrar_medicamento") as span:
    ...  # cria um span, mede a duração, incrementa o contador e grava um log JSON
```

---

## 3. Métricas (Prometheus)

| Métrica | Tipo | Labels | Para que serve |
|---|---|---|---|
| `medcontrol_operacoes_total` | Counter | `operacao`, `resultado` | Tráfego e erros |
| `medcontrol_operacao_duracao_segundos` | Histogram | `operacao` | Latência (p50/p95) |
| `medcontrol_medicamentos_cadastrados` | Gauge | — | Volume de dados |
| `medcontrol_medicamentos_atrasados` | Gauge | — | **Alerta de negócio** (dose atrasada) |
| `medcontrol_viacep_requisicoes_total` | Counter | `resultado` | Saúde da dependência externa |
| `medcontrol_viacep_latencia_segundos` | Histogram | — | Latência da API ViaCEP |
| `process_resident_memory_bytes` | Gauge | — | Saturação (memória) |

**Valores de `resultado`:** `sucesso`, `invalido` (erro de digitação do usuário, que **não**
conta como falha do sistema) e `erro` (falha do sistema).

> ⚠️ **Cardinalidade:** nunca usamos ID ou nome do remédio como label. Cada valor diferente de
> label cria uma série temporal nova no Prometheus.

### Sinais dourados no MedControl

| Sinal dourado | Consulta PromQL |
|---|---|
| **Latência** | `histogram_quantile(0.95, sum(rate(medcontrol_operacao_duracao_segundos_bucket[5m])) by (le, operacao))` |
| **Tráfego** | `sum(rate(medcontrol_operacoes_total[5m])) by (operacao)` |
| **Erros** | `sum(rate(medcontrol_operacoes_total{resultado="erro"}[5m])) / sum(rate(medcontrol_operacoes_total[5m]))` |
| **Saturação** | `process_resident_memory_bytes{job="medcontrol"}` |

---

## 4. Logs estruturados (JSON)

Exemplo real de log gerado pelo MedControl:

```json
{
  "timestamp": "2026-12-04T17:43:32.130478+00:00",
  "level": "ERROR",
  "service": "medcontrol",
  "event": "viacep_falha_conexao",
  "dependencia": "viacep",
  "duration_ms": 10003.4,
  "erro": "ConnectTimeout",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "span_id": "00f067aa0ba902b7"
}
```

- **Níveis usados:** `INFO` (eventos esperados), `WARNING` (entrada inválida, CEP inexistente)
  e `ERROR` (falha de sistema, arquivo corrompido, ViaCEP fora do ar).
- **Correlação:** todo log emitido dentro de uma operação carrega o `trace_id`. É só copiar o
  valor e buscar no Jaeger para ver o trace completo.
- **Privacidade (LGPD):** os logs **nunca** contêm nome do remédio, observações,
  contraindicações ou CEP, porque são dados de saúde ou de localização. Há um teste automatizado
  que garante isso (`test_logs_nao_vazam_dados_de_saude`).

---

## 5. Traces (OpenTelemetry + Jaeger)

Spans gerados: `carregar_dados`, `cadastrar_medicamento`, `salvar_dados`,
`remover_medicamento`, `atualizar_observacoes` e `consultar_viacep`.

Exemplo: ao cadastrar um remédio, o trace mostra um span **pai** `cadastrar_medicamento` com um
span **filho** `salvar_dados`. Assim dá para ver se a demora está na validação ou na escrita em
disco.

O envio é configurado por variáveis de ambiente (padrão OpenTelemetry):

| Variável | Efeito |
|---|---|
| `OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4318` | Envia traces ao Jaeger via OTLP |
| `MEDCONTROL_TRACE_CONSOLE=1` | Imprime os spans no terminal (útil sem Docker) |

---

## 6. SLI, SLO e alertas

| SLI (indicador) | SLO (objetivo) | Janela |
|---|---|---|
| % de operações válidas concluídas sem erro de sistema | **≥ 99%** | 30 dias |
| Latência p95 das operações locais | **< 500 ms** | 30 dias |
| Latência p95 da consulta de CEP | **< 2 s** | 30 dias |
| Disponibilidade do app (`up`) | **≥ 99%** | 30 dias |

> Valores definidos para fins acadêmicos. Em produção, devem ser ajustados com histórico real.
> Não há SLA (acordo formal com cliente), pois o MedControl não é um serviço contratado.

Alertas configurados em [`observabilidade/prometheus/alertas.yml`](../observabilidade/prometheus/alertas.yml):

| Alerta | Condição | Por quanto tempo | Severidade |
|---|---|---|---|
| `MedControlForaDoAr` | `up == 0` | 1 min | crítica |
| `MedControlTaxaDeErrosAlta` | erros > 1% das operações | 5 min | alta |
| `ViaCepLento` | p95 > 2 s | 5 min | média |
| `ViaCepFalhando` | falhas > 0,1/s | 5 min | média |
| `DoseAtrasada` | medicamentos atrasados > 0 | 10 min | aviso (negócio) |

O `for:` evita alarmes por picos momentâneos. O alerta só dispara se a condição se
**sustentar**, para que seja **acionável**.

---

## 7. Como executar a stack

```bash
cp .env.example .env              # defina a senha do Grafana
docker compose up -d --build      # app + Prometheus + Grafana + Jaeger
docker compose --profile elk up -d  # (opcional) + Elasticsearch, Kibana e Filebeat
```

| Serviço | URL |
|---|---|
| MedControl | http://localhost:8501 |
| Métricas brutas | http://localhost:8000/metrics |
| Prometheus (consultas e alertas) | http://localhost:9090 |
| Grafana (painel "MedControl — Observabilidade") | http://localhost:3000 |
| Jaeger (traces) | http://localhost:16686 |
| Kibana (logs, com `--profile elk`) | http://localhost:5601 |

Sem Docker, também dá para rodar só o app com métricas:

```bash
python iniciar.py                 # sobe /metrics na porta 8000 e a interface na 8501
```

---

## 8. Simulação de incidente (roteiro para o seminário)

**Cenário:** usuários relatam que a busca de farmácia por CEP "trava".

1. **Provocar a falha:** suba o app apontando o ViaCEP para um endereço que não responde.
   ```bash
   MEDCONTROL_VIACEP_URL="http://10.255.255.1/ws/{cep}/json/" docker compose up -d medcontrol
   ```
   (`10.255.255.1` é um endereço que não responde, então cada busca espera os 10 s do timeout.)
   Faça algumas buscas de CEP na interface.
2. **Métricas (quando? onde?):** no Grafana, o painel *ViaCEP — latência* sobe para cerca de
   10 s e *chamadas por resultado* mostra `falha_conexao`. Em seguida disparam os alertas
   `ViaCepLento` e `ViaCepFalhando` (Prometheus → *Alerts*).
3. **Logs (o quê?):** `docker logs medcontrol` mostra eventos
   `"event": "viacep_falha_conexao", "erro": "ConnectTimeout"`. Formulamos a hipótese de que a
   dependência externa está inacessível.
4. **Traces (onde demorou?):** no Jaeger, busque o serviço `medcontrol`, operação
   `consultar_viacep`. O span dura cerca de 10 s e está marcado com erro, o que confirma que o
   tempo é gasto esperando a API externa.
5. **Mitigar:** volte a URL ao normal (`MEDCONTROL_VIACEP_URL= docker compose up -d medcontrol`) e confirme a
   recuperação no painel.
6. **Aprender (post-mortem sem culpa):** o incidente virou o teste automatizado
   `test_timeout_vira_falha_de_conexao`, que garante que o app nunca trava sem limite de tempo
   (`timeout=10`) e mostra uma mensagem amigável ao usuário.

---

## 9. DevSecOps: segurança no ciclo

| Prática | Onde |
|---|---|
| **SAST** (análise estática de segurança) com `bandit` | Job `security` no CI |
| **SCA** (dependências vulneráveis) com `pip-audit` | Job `security` no CI |
| **Atualização automática** de dependências, Actions e imagem Docker | `.github/dependabot.yml` |
| Pipeline com **permissão mínima** (`contents: read`) | `.github/workflows/ci.yml` |
| Container **sem root** (`USER medcontrol`) e com `HEALTHCHECK` | `Dockerfile` |
| **Sem segredos no código**: senha do Grafana vem do `.env` (fora do Git) | `docker-compose.yml`, `.env.example` |
| `timeout` em chamadas externas e validação de entrada | `src/cep.py`, `src/storage.py` |
| Logs sem dados pessoais/saúde, com **teste que garante** isso | `tests/test_telemetry.py` |
| Smoke test da imagem: o app e o `/metrics` precisam responder | Job `docker` no CI |

**Fluxo do pipeline:** `lint + testes (3 versões do Python)` → `segurança (bandit + pip-audit)`
→ `build Docker + smoke test`.
