# Observabilidade, Telemetria e DevSecOps aplicados ao MedControl

**Centro Universitário de Brasília (CEUB)**
Curso: Engenharia de Software · Disciplina: Integração DevOps · Turma B (Noturno, Taguatinga II)
Professor: Ígor Pedro Leitão Mascarenhas Martins
Integrantes: [Nome completo 1 — RA] · [Nome completo 2 — RA] · [Nome completo 3 — RA] · [Nome completo 4 — RA]
Brasília, dezembro de 2026

Repositório: <https://github.com/JoaoGabrielAO/MedControl> (branch `Develop`)

---

## Resumo

Este trabalho apresenta a aplicação de práticas de observabilidade, telemetria e DevSecOps ao
MedControl, aplicação web para controle de medicamentos e horários voltada a idosos e
cuidadores. O sistema, já entregue com versionamento, integração contínua e conteinerização na
primeira etapa da disciplina, foi instrumentado para emitir os três sinais clássicos de
telemetria: métricas, logs estruturados e traces. As métricas são expostas no formato do
Prometheus e visualizadas em um painel do Grafana organizado pelos quatro sinais dourados de
SRE. Os logs são gravados em JSON e correlacionados aos traces por meio do `trace_id`. Os
traces são produzidos com OpenTelemetry e enviados ao Jaeger. Foram definidos indicadores (SLI)
e objetivos (SLO) de nível de serviço, além de cinco regras de alerta. No pipeline de CI foram
incluídas análise estática de segurança (bandit), auditoria de dependências (pip-audit), build
da imagem Docker com teste de fumaça e atualização automática de dependências (Dependabot). Uma
simulação de incidente, na qual a API externa ViaCEP deixa de responder, demonstra como a
correlação entre os três sinais leva da detecção à causa e como o aprendizado é transformado em
teste automatizado. A suíte passou de 42 para 62 testes, todos aprovados no CI em três versões
do Python.

**Palavras-chave:** observabilidade; telemetria; SRE; OpenTelemetry; DevSecOps.

---

## Sumário

1. Introdução
2. Fundamentação teórica
3. O MedControl e o ponto de partida
4. Desenvolvimento
5. Resultados e evidências
6. Simulação de incidente
7. Segurança no ciclo DevOps
8. Cultura de colaboração
9. Limitações e trabalhos futuros
10. Conclusão
11. Referências

---

## 1. Introdução

O Brasil tem mais de 32 milhões de pessoas com 60 anos ou mais (IBGE, 2022). Boa parte delas
usa vários medicamentos de uso contínuo ao mesmo tempo, situação chamada de polifarmácia. Nesse
cenário, esquecer uma dose ou confundir remédios parecidos é um risco concreto à saúde. O
MedControl foi criado para ajudar idosos e cuidadores a registrar remédios, doses e horários, e
a identificar rapidamente doses atrasadas.

Em um sistema desse tipo, uma falha silenciosa tem consequência real: se o aplicativo deixa de
funcionar corretamente e ninguém percebe, alguém pode deixar de tomar um remédio. Por isso não
basta que o software passe nos testes antes da entrega. É preciso que ele possa ser **operado**:
que a equipe consiga saber, em produção, se ele está funcionando e, quando não estiver,
**por quê**.

O objetivo deste trabalho é aplicar ao MedControl os conteúdos da segunda etapa da disciplina:

- os conceitos de observabilidade (métricas, logs e traces);
- o papel da telemetria na antecipação de falhas e na melhoria contínua;
- as ferramentas Prometheus, Grafana, Elastic Stack e OpenTelemetry;
- a segurança no ciclo DevOps e as práticas seguras de desenvolvimento e deploy;
- a integração entre times e a cultura ágil e *lean*.

---

## 2. Fundamentação teórica

### 2.1 Monitoramento, telemetria e observabilidade

**Monitoramento** é o acompanhamento de indicadores conhecidos para detectar condições
previstas, por exemplo alertar quando a taxa de erros ultrapassa um limite. Ele responde à
pergunta "está funcionando?".

**Observabilidade** é a capacidade de entender o estado interno de um sistema a partir dos
sinais que ele emite. Ela permite investigar situações que não foram previstas, como descobrir
por que apenas algumas requisições falham. Ela ajuda a responder "por quê?".

**Telemetria** é o processo de medir, coletar e transportar dados sobre a execução do software.
É o meio pelo qual tanto o monitoramento quanto a observabilidade obtêm informação. Os conceitos
são complementares, e não sinônimos.

### 2.2 Os três sinais

| Sinal | Definição | Pergunta que responde |
|---|---|---|
| **Métricas** | Valores numéricos ao longo do tempo (séries temporais) | Quanto? Com que frequência? |
| **Logs** | Registros de eventos com contexto | O que aconteceu? |
| **Traces** | Caminho de uma requisição entre operações e serviços, composto por *spans* | Onde ocorreu a demora? |

Nenhum sinal responde sozinho a todas as perguntas. A investigação de falhas depende da
**correlação** entre eles. As métricas indicam quando e em qual serviço o problema começou. Os
logs mostram o que aconteceu no mesmo intervalo e permitem formular uma hipótese. Os traces
localizam a operação responsável.

Há três tipos fundamentais de métrica:

- **Counter:** contador acumulado, que só aumenta (zera se o processo reiniciar).
- **Gauge:** valor que sobe e desce.
- **Histogram:** distribuição de valores em faixas, que permite estimar percentis como o p95.

Os *labels* de uma métrica devem ter poucos valores possíveis. Usar identificadores únicos (CPF,
ID) como *label* cria uma série temporal por valor e sobrecarrega o armazenamento.

### 2.3 Sinais dourados

A engenharia de confiabilidade (SRE) do Google propõe quatro sinais dourados para orientar o
monitoramento de serviços (BEYER et al., 2016):

- **Latência:** tempo de resposta.
- **Tráfego:** volume de requisições.
- **Erros:** taxa de falhas.
- **Saturação:** quão perto o sistema está do limite de capacidade.

O **p95** de latência é o valor abaixo do qual ficam aproximadamente 95% das observações. Ele
representa a experiência da maioria dos usuários sem ser distorcido por casos isolados, como a
média seria.

### 2.4 SLI, SLO e SLA

- **SLI** (*Service Level Indicator*): a medida observada, por exemplo a proporção de
  requisições válidas concluídas com sucesso.
- **SLO** (*Service Level Objective*): a meta interna para o indicador, por exemplo 99,9% de
  sucesso em 30 dias.
- **SLA** (*Service Level Agreement*): o compromisso formal com o cliente, com condições e
  possíveis consequências.

### 2.5 Ferramentas

| Ferramenta | Papel |
|---|---|
| **Prometheus** | Coleta métricas por *scraping* HTTP (normalmente em `/metrics`), armazena séries temporais, permite consultas com PromQL e avalia regras de alerta |
| **Grafana** | Visualiza dados de diferentes fontes em painéis e configura alertas. Não substitui a instrumentação nem o armazenamento |
| **Elastic Stack (ELK)** | Ingestão (Logstash/Beats), indexação e busca (Elasticsearch) e exploração visual (Kibana) de dados, especialmente logs |
| **OpenTelemetry** | Padrão aberto com APIs, SDKs e o Collector para instrumentar, coletar, processar e exportar telemetria. Não é, por si só, banco de dados nem painel |
| **Jaeger** | Armazena e exibe traces distribuídos, compatível com o protocolo OTLP do OpenTelemetry |

### 2.6 DevSecOps

DevSecOps é a integração da segurança em todas as etapas do ciclo DevOps, em vez de tratá-la
como uma fase final. A ideia central é "deslocar para a esquerda" (*shift-left*), ou seja,
encontrar problemas o mais cedo possível, quando corrigir é mais barato. Entre as práticas mais
comuns estão:

- **SAST** (*Static Application Security Testing*): análise do código-fonte em busca de padrões inseguros.
- **SCA** (*Software Composition Analysis*): verificação de vulnerabilidades conhecidas nas dependências.
- **Gestão de segredos:** senhas e chaves fora do repositório.
- **Menor privilégio:** cada componente com apenas as permissões necessárias.

O OWASP Top 10 lista, entre os principais riscos, componentes vulneráveis e desatualizados e
falhas de registro e monitoramento de segurança (OWASP, 2021).

### 2.7 Cultura ágil e *lean*

DevOps é, antes de tudo, uma cultura de colaboração entre desenvolvimento e operação. Segundo Kim
et al. (2016), ela se apoia em três princípios ("as três maneiras"):

1. o fluxo rápido do trabalho do desenvolvimento até a produção;
2. o *feedback* rápido e constante;
3. a cultura de aprendizado e experimentação contínuos.

Do pensamento *lean* vem a busca por eliminar desperdícios, como tarefas manuais repetitivas.
O *post-mortem* sem culpa (*blameless*) foca em melhorar o sistema, não em apontar culpados.

---

## 3. O MedControl e o ponto de partida

O MedControl é uma aplicação em Python com interface web em Streamlit, persistência em arquivo
JSON e uma versão de linha de comando. Suas funcionalidades são:

- cadastro de medicamentos com nome, dosagem, horários e observações;
- lembrete com o status de cada medicamento: atrasado, próximo (30 minutos) ou em dia;
- busca por nome;
- informativo com "para que serve" e contraindicações;
- busca de farmácia por CEP, por meio da API pública ViaCEP.

Ao fim da primeira etapa, o projeto já tinha versionamento no GitHub com branches de
funcionalidade e pull requests, testes automatizados com pytest, linting com flake8, CI no GitHub
Actions e um Dockerfile. Uma revisão antes desta etapa encontrou problemas que foram corrigidos:

| Problema encontrado | Correção |
|---|---|
| O CI nunca rodava na branch de trabalho: o gatilho esperava `develop`, mas a branch se chama `Develop` | Gatilho ajustado |
| O flake8 falhava em cinco arquivos (falta de quebra de linha no final) | Arquivos corrigidos |
| A dependência `requests` faltava no `requirements.txt`, salvo em UTF-16 | Arquivo refeito em UTF-8 |
| O Dockerfile estava em `tests/` e executava `python app.py`, que não inicia uma aplicação Streamlit | Dockerfile movido e corrigido |
| A busca por nome foi apagada por engano em um merge | Funcionalidade restaurada (ver seção 8) |

---

## 4. Desenvolvimento

### 4.1 Arquitetura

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

Toda a infraestrutura é descrita como código em um `docker-compose.yml`. O comando
`docker compose up` sobe o aplicativo, o Prometheus, o Grafana e o Jaeger. O Elastic Stack fica
em um perfil opcional (`--profile elk`), porque exige cerca de 2 GB de memória.

### 4.2 Instrumentação: um ponto único para os três sinais

A instrumentação foi concentrada no módulo `src/telemetry.py`. A função `medir_operacao` envolve
cada operação relevante (cadastrar, remover, atualizar observações, carregar e salvar dados) e
gera, ao mesmo tempo, os três sinais:

```python
with medir_operacao("cadastrar_medicamento") as span:
    med = self._add(nome, dosagem, horarios, ...)
    span.set_attribute("medcontrol.medicamento_id", med.id)
```

Ao executar o bloco, a função:

1. abre um *span* do OpenTelemetry com o nome da operação;
2. mede a duração e a registra em um histograma do Prometheus;
3. incrementa o contador de operações, classificando o resultado como `sucesso`, `invalido`
   (erro de entrada do usuário, que não conta como falha do sistema) ou `erro` (falha do sistema);
4. grava um log JSON com o resultado, a duração e o `trace_id` do *span*.

A consulta ao ViaCEP foi extraída para o módulo `src/cep.py`, com tempo limite de 10 segundos,
tratamento de cada tipo de falha e instrumentação própria. Ela é a única dependência externa do
sistema e, por isso, o ponto mais importante a observar.

### 4.3 Métricas

| Métrica | Tipo | Finalidade |
|---|---|---|
| `medcontrol_operacoes_total{operacao, resultado}` | Counter | Tráfego e erros |
| `medcontrol_operacao_duracao_segundos{operacao}` | Histogram | Latência (p50 e p95) |
| `medcontrol_medicamentos_cadastrados` | Gauge | Volume de dados |
| `medcontrol_medicamentos_atrasados` | Gauge | Alerta de negócio: dose atrasada |
| `medcontrol_viacep_requisicoes_total{resultado}` | Counter | Disponibilidade da API externa |
| `medcontrol_viacep_latencia_segundos` | Histogram | Latência da API externa |
| `process_resident_memory_bytes` | Gauge | Saturação (memória do processo) |

Os *labels* foram limitados a valores de baixa cardinalidade (operação e resultado). O
Prometheus coleta o endpoint `/metrics` a cada 15 segundos.

Um detalhe de operação foi identificado durante os testes: o Streamlit só executa o script da
aplicação quando o primeiro usuário abre a página. Se o servidor de métricas fosse iniciado ali,
o Prometheus veria o alvo fora do ar até o primeiro acesso. Para resolver, foi criado o ponto de
entrada `iniciar.py`, que inicia o servidor de métricas antes do Streamlit, no mesmo processo.

### 4.4 Logs estruturados e privacidade

Os logs são emitidos em JSON, com os campos `timestamp`, `level`, `service`, `event`, o contexto
da operação e, quando há um trace ativo, `trace_id` e `span_id`. Os níveis seguem a convenção:

- `INFO`: eventos esperados;
- `WARNING`: entrada inválida ou CEP inexistente;
- `ERROR`: falha do sistema.

Por envolver dados de saúde, sensíveis segundo a LGPD (BRASIL, 2018), os logs **não registram**
nome do medicamento, observações, contraindicações nem CEP, apenas identificadores, contagens,
durações e resultados. O teste automatizado `test_logs_nao_vazam_dados_de_saude` cadastra um
medicamento com nome e observações únicos e falha se algum desses textos aparecer nos logs.

### 4.5 Traces

O SDK do OpenTelemetry cria *spans* para `carregar_dados`, `cadastrar_medicamento`,
`salvar_dados`, `remover_medicamento`, `atualizar_observacoes` e `consultar_viacep`. Os spans são
aninhados: `cadastrar_medicamento` contém `salvar_dados`. A exportação segue as variáveis padrão
do OpenTelemetry: com `OTEL_EXPORTER_OTLP_ENDPOINT` definida, os spans são enviados via OTLP/HTTP
ao Jaeger.

### 4.6 Painel e alertas

O painel do Grafana é provisionado automaticamente, como arquivo versionado no repositório, e
organizado em três faixas:

- **visão geral:** disponibilidade, SLI de sucesso, medicamentos cadastrados e doses atrasadas;
- **sinais dourados:** tráfego, erros, latência p95 e memória;
- **dependência externa:** latência p50/p95 e resultado das chamadas ao ViaCEP.

Os SLOs adotados (valores acadêmicos, a serem ajustados com histórico real) foram:

| SLI | SLO | Janela |
|---|---|---|
| Operações válidas concluídas sem erro de sistema | ≥ 99% | 30 dias |
| Latência p95 das operações locais | < 500 ms | 30 dias |
| Latência p95 da consulta de CEP | < 2 s | 30 dias |
| Disponibilidade do app | ≥ 99% | 30 dias |

Não foi definido SLA, pois o MedControl não é um serviço prestado sob contrato.

As regras de alerta usam a cláusula `for`, de modo que só disparam se a condição se mantiver.
Isso evita alarmes por picos momentâneos e torna o alerta acionável.

| Alerta | Condição | Duração | Severidade |
|---|---|---|---|
| `MedControlForaDoAr` | `up == 0` | 1 min | crítica |
| `MedControlTaxaDeErrosAlta` | erros > 1% das operações | 5 min | alta |
| `ViaCepLento` | p95 > 2 s | 5 min | média |
| `ViaCepFalhando` | falhas > 0,1 por segundo | 5 min | média |
| `DoseAtrasada` | medicamentos atrasados > 0 | 10 min | aviso (negócio) |

### 4.7 Pipeline de CI

O workflow do GitHub Actions é executado a cada *push* e *pull request* nas branches `main` e
`Develop`, em três estágios:

1. **Lint e testes:** flake8 e pytest com cobertura, em matriz com Python 3.10, 3.11 e 3.12.
2. **Segurança:** bandit (SAST) e pip-audit (SCA).
3. **Docker:** executado só se os anteriores passarem. Faz o build da imagem e um teste de
   fumaça (*smoke test*): sobe o container e verifica se a aplicação e o endpoint `/metrics`
   respondem.

---

## 5. Resultados e evidências

- **Testes:** a suíte passou de 42 para 62 testes. Os novos testes cobrem o comportamento da
  telemetria (contadores, histograma, *gauge*, presença do `trace_id` nos logs e ausência de
  dados de saúde) e a consulta de CEP com a API simulada: sucesso, CEP inexistente, erro HTTP
  500, *timeout* e uso obrigatório de tempo limite.
- **CI:** a execução do pipeline na branch `Develop` foi aprovada em todos os jobs: lint e
  testes nas três versões do Python, segurança, e build e smoke test da imagem Docker
  (<https://github.com/JoaoGabrielAO/MedControl/actions/runs/47401397534>).
- **Segurança:** o bandit não apontou problemas de severidade média ou alta, e o pip-audit não
  encontrou vulnerabilidades conhecidas nas dependências.
- **Execução da stack:** no GitHub Codespaces, os quatro containers subiram, e o MedControl foi
  marcado como `healthy` pelo *health check*. O Prometheus reportou os alvos `medcontrol` e
  `prometheus` com `health: up`, e o Jaeger listou o serviço `medcontrol`.
- **Log real coletado:** a consulta ao ViaCEP levou 185,61 ms:

```json
{"timestamp": "2026-12-04T19:23:39.123167+00:00", "level": "INFO", "service": "medcontrol",
 "event": "viacep_sucesso", "dependencia": "viacep", "duration_ms": 185.61,
 "trace_id": "08fdcf73cfdf64e9081ca4c411abd207", "span_id": "b15cbbd4db626ee6"}
```

> **[Inserir aqui as capturas de tela:** painel do Grafana, trace no Jaeger, alerta no Prometheus
> e saída do `docker compose ps`.**]**

---

## 6. Simulação de incidente

**Cenário:** usuários relatam que a busca de farmácia por CEP "trava".

Para reproduzir o problema, a variável `MEDCONTROL_VIACEP_URL` aponta a consulta para um endereço
que não responde. Assim, cada chamada espera os 10 segundos do tempo limite. A investigação segue
o fluxo de correlação:

1. **Detectar (métricas):** no Grafana, a latência p95 do ViaCEP sobe para cerca de 10 s e o
   contador registra `falha_conexao`. Os alertas `ViaCepLento` e `ViaCepFalhando` passam a
   disparar. As métricas mostram **quando** e **em qual componente** o problema começou.
2. **Investigar (logs):** surgem eventos `viacep_falha_conexao` com `"erro": "ConnectTimeout"`.
   Hipótese: a dependência externa está inacessível.
3. **Localizar (traces):** no Jaeger, o span `consultar_viacep` dura cerca de 10 s e está
   marcado com erro. O tempo é gasto esperando a API, não no código do MedControl.
4. **Mitigar:** a URL é restaurada e o painel confirma a recuperação.
5. **Aprender:** no *post-mortem* sem culpa, o cenário foi transformado no teste
   `test_timeout_vira_falha_de_conexao`. Ele garante que a aplicação nunca espera
   indefinidamente por uma dependência e que o usuário recebe uma mensagem clara em vez de uma
   tela travada.

O exercício mostra o papel da telemetria na melhoria contínua: o tempo de detecção cai, a causa é
localizada com evidências e o aprendizado volta para o código como teste de regressão.

---

## 7. Segurança no ciclo DevOps

| Prática | Implementação no MedControl | Risco mitigado |
|---|---|---|
| SAST | bandit no CI a cada *push* | Padrões de código inseguros |
| SCA | pip-audit no CI | Dependências com vulnerabilidades conhecidas |
| Atualização contínua | Dependabot para pip, GitHub Actions e imagem Docker | Componentes desatualizados |
| Menor privilégio no CI | `permissions: contents: read` no workflow | Uso indevido do token do pipeline |
| Menor privilégio no container | Usuário `medcontrol` (não root) no Dockerfile | Escalada de privilégio em caso de invasão |
| Gestão de segredos | Senha do Grafana em `.env`, fora do Git; só o `.env.example` é versionado. O Compose se recusa a subir sem a senha | Credenciais expostas no repositório |
| Privacidade | Logs sem dados de saúde, garantido por teste | Vazamento de dados sensíveis (LGPD) |
| Resiliência | Tempo limite nas chamadas externas, validação de entrada e `HEALTHCHECK` no container | Indisponibilidade silenciosa |
| Verificação da entrega | Smoke test da imagem no CI | Imagem que não sobe chegar à produção |

---

## 8. Cultura de colaboração

O desenvolvimento seguiu práticas de integração entre desenvolvimento e operação:

- **Fluxo:** cada funcionalidade em sua própria branch (`feature/lembrete-notificacao-v2`,
  `feature/filtro-busca`, `feature/informativo-remedio`), integrada por *pull request*.
- **Feedback:** o CI devolve o resultado de lint, testes, segurança e build em cerca de dois
  minutos, e uma falha impede a entrega.
- **Lean:** o que é repetitivo foi automatizado: testes, análises de segurança, build, criação
  do painel e das fontes de dados do Grafana.
- **Aprendizado sem culpa:** ao integrar a funcionalidade de informativo do remédio, o arquivo
  `app.py` foi sobrescrito e a busca por nome, entregue no PR anterior, desapareceu sem que nenhum
  teste falhasse. O problema foi encontrado comparando o histórico do Git, e a funcionalidade foi
  restaurada. A lição registrada é revisar o *diff* completo de cada PR e ampliar a cobertura de
  testes da interface, e não buscar um responsável.

---

## 9. Limitações e trabalhos futuros

- **Persistência:** o armazenamento em arquivo JSON não suporta vários usuários simultâneos. Um
  banco de dados (por exemplo, PostgreSQL) seria necessário em produção, e permitiria observar
  também a saturação do *pool* de conexões.
- **Notificação de alertas:** as regras são avaliadas pelo Prometheus, mas não há Alertmanager
  configurado para notificar o cuidador por e-mail ou mensagem.
- **DAST:** não foram feitos testes dinâmicos de segurança contra a aplicação em execução. O uso
  do OWASP ZAP no pipeline é o próximo passo natural.
- **Coletor OpenTelemetry:** os traces são enviados diretamente ao Jaeger. Em um ambiente maior,
  o OpenTelemetry Collector centralizaria recepção, processamento e exportação dos três sinais.
- **Calibração dos SLOs:** os limites foram definidos para fins acadêmicos e devem ser ajustados
  com dados reais de uso.

---

## 10. Conclusão

A instrumentação transformou o MedControl de um sistema que apenas "funciona nos testes" em um
sistema que pode ser operado. Métricas, logs e traces, emitidos a partir de um único ponto do
código e correlacionados pelo `trace_id`, permitem detectar uma degradação, formular e confirmar
uma hipótese e localizar a causa, como mostrou a simulação de indisponibilidade do ViaCEP.

O trabalho também mostrou que observabilidade começa no desenvolvimento. A instrumentação foi
tratada como requisito de qualidade, testada no CI e versionada junto com o código, inclusive o
painel e os alertas. A segurança, por sua vez, foi incorporada ao mesmo pipeline por meio de
análise estática, auditoria de dependências, menor privilégio, gestão de segredos e cuidado com
dados pessoais. Para um aplicativo que lida com a saúde de idosos, saber por que algo falhou e
proteger os dados de quem o usa são partes do mesmo compromisso com a confiabilidade.

---

## 11. Referências

BEYER, B.; JONES, C.; PETOFF, J.; MURPHY, N. R. (org.). **Site Reliability Engineering: How
Google Runs Production Systems.** Sebastopol: O'Reilly Media, 2016. Disponível em:
<https://sre.google/sre-book/table-of-contents/>.

BRASIL. **Lei nº 13.709, de 14 de agosto de 2018.** Lei Geral de Proteção de Dados Pessoais
(LGPD). Brasília, 2018.

IBGE – INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. **Censo Demográfico 2022.** Rio de
Janeiro: IBGE, 2023.

KIM, G.; HUMBLE, J.; DEBOIS, P.; WILLIS, J. **The DevOps Handbook.** Portland: IT Revolution
Press, 2016.

OPENTELEMETRY. **OpenTelemetry Documentation.** Disponível em: <https://opentelemetry.io/docs/>.

OWASP FOUNDATION. **OWASP Top 10:2021.** Disponível em: <https://owasp.org/Top10/>.

PROMETHEUS. **Prometheus Documentation.** Disponível em: <https://prometheus.io/docs/>.

GRAFANA LABS. **Grafana Documentation.** Disponível em: <https://grafana.com/docs/grafana/latest/>.

ELASTIC. **Elastic Stack Documentation.** Disponível em: <https://www.elastic.co/guide/>.

JAEGER. **Jaeger Documentation.** Disponível em: <https://www.jaegertracing.io/docs/>.

MARTINS, I. P. L. M. **Observabilidade de software: da entrega de código à confiabilidade em
produção.** Material de aula, Integração DevOps. Brasília: CEUB, 2026.
