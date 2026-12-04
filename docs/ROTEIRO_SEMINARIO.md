# 🎤 Roteiro do Seminário — MedControl (Menção 2)

> Guia para apresentar no dia **11/12/2026**: preparação, o que falar em cada slide, os comandos
> da demonstração e as respostas para as perguntas que o professor pode fazer.
> **Lembre:** a nota é individual. Todo mundo do grupo precisa saber explicar **qualquer** slide.

**Duração prevista:** ~15 min de apresentação + ~4 min de demo + perguntas.

---

## ✅ 1. Checklist de preparação

### Até o dia anterior
- [ ] Ler este roteiro inteiro e o [TRABALHO_ESCRITO.md](TRABALHO_ESCRITO.md)
- [ ] Preencher os nomes do grupo no slide 1 e na capa do trabalho escrito
- [ ] Ensaiar a apresentação **cronometrando** pelo menos uma vez
- [ ] Ensaiar a demo no Codespace, incluindo a simulação de incidente
- [ ] Tirar prints (plano B): painel do Grafana, trace no Jaeger, logs JSON, alerta no Prometheus e `docker compose ps`
- [ ] Baixar os slides em **PDF e PowerPoint** e salvar num pendrive ou no Drive
- [ ] Entregar o trabalho escrito (exportar o `.md` para PDF ou Word, se o professor pedir arquivo)

### 30 minutos antes
1. Abra <https://github.com/codespaces> e **ligue** o Codespace do MedControl.
2. No terminal:
   ```bash
   git pull
   docker compose up -d --build
   docker compose ps          # os 4 serviços precisam estar "Up"
   ```
3. Abra o app (porta 8501) e **cadastre 3 remédios**, um deles com horário de uns 20 minutos atrás (fica atrasado).
4. Busque um CEP (ex.: `70040010`) para gerar traces.
5. Deixe abertas, em abas separadas: **app (8501)**, **Grafana (3000)**, **Jaeger (16686)**, **Prometheus (9090)** e o **terminal**.
6. Faça login no Grafana (`admin` / senha do `.env`) e deixe o painel "MedControl — Observabilidade" aberto.

---

## 👥 2. Divisão sugerida das falas

Ajuste ao tamanho do grupo. Com 4 pessoas:

| Pessoa | Slides | Tema | Tempo |
|---|---|---|---|
| **1** | 1 a 5 | Abertura, problema, solução, pipeline e conceitos | ~4 min |
| **2** | 6 a 10 | Os três sinais, métricas, logs, traces e arquitetura | ~6 min |
| **3** | 11 a 13 | Painel, SLI/SLO/alertas e simulação de incidente | ~4 min |
| **4** | 14 a 17 | DevSecOps, cultura, demo ao vivo e conclusão | ~6 min |

Com 2 pessoas: a pessoa 1 faz os slides 1 a 10 e a pessoa 2 faz os slides 11 a 17. Sozinho: siga a ordem.

---

## 🗣️ 3. O que falar em cada slide

> As mesmas falas estão nas **notas do apresentador** de cada slide.
> Não decore palavra por palavra: entenda a **ideia-chave** (em negrito) e fale com suas palavras.

### Slide 1: Capa (30 s)
"Nosso projeto é o MedControl, um app para idosos e cuidadores controlarem remédios e horários. Na Menção 1 mostramos Git, CI e Docker. Agora vamos mostrar **como o sistema é observado em produção** e como colocamos **segurança no pipeline**."

### Slide 2: O problema (1 min)
- 32 milhões de brasileiros com 60+ (IBGE 2022). Muitos tomam vários remédios ao mesmo tempo (**polifarmácia**).
- Controle no papel se perde.
- **Ideia-chave:** num app de saúde, uma falha silenciosa faz alguém perder um remédio. Não basta saber se está no ar: precisamos explicar **por que** falhou.

### Slide 3: A solução (1 min)
- Cadastro, lembretes (atrasado / próximo / em dia), busca, informativo do remédio e farmácia por CEP.
- **Guardem o ViaCEP:** é a única dependência externa, e é ela que vamos derrubar na simulação.

### Slide 4: Pipeline (1 min)
- Código em branch e PR → CI com lint e 62 testes em 3 versões do Python → segurança (bandit, pip-audit) → build Docker e smoke test → operação com telemetria.
- **Ideia-chave:** o pipeline **previne** defeitos, a operação **revela** o comportamento real. Um incidente vira teste.

### Slide 5: Conceitos (1 min)
- **Monitoramento:** "está funcionando?" (ex.: alerta se o app cair).
- **Observabilidade:** "por quê?" (ex.: por que só algumas buscas de CEP falham).
- **Telemetria:** o meio, ou seja, medir, coletar e transportar os dados.

### Slide 6: Uma operação, três sinais (1 min 30)
- A função `medir_operacao` (em `src/telemetry.py`) envolve cada operação e gera **ao mesmo tempo**: métrica (contador + duração), log JSON e span.
- O `trace_id` liga os três.
- Só registramos o **ID** do remédio, nunca o nome.

### Slide 7: Métricas (1 min 30)
- **Counter** só sobe: total de operações por resultado.
- **Gauge** sobe e desce: remédios cadastrados e doses atrasadas.
- **Histogram** distribui em faixas e permite calcular o p95: duração das operações e do ViaCEP.
- O Prometheus faz **scraping** do `/metrics` a cada 15 s.
- **Cardinalidade:** labels com poucos valores. Nunca use ID como label.

### Slide 8: Logs (1 min 30)
- É um log **real**: JSON permite filtrar por campo.
- Níveis: INFO, WARNING (erro do usuário) e ERROR (falha do sistema).
- `trace_id` → abre o trace correspondente no Jaeger.
- **LGPD:** nome do remédio é dado de saúde e CEP é localização. Não logamos, e **um teste garante isso**.

### Slide 9: Traces (1 min 30)
- Trace = caminho da requisição, feito de **spans** (operação + duração + atributos).
- `cadastrar_medicamento` tem o filho `salvar_dados`.
- ViaCEP normal levou **186 ms** (medido); no incidente vai a **10 s** (o timeout) e fica marcado com erro.

### Slide 10: Arquitetura (1 min 30)
- Prometheus **coleta e guarda** métricas e avalia alertas → Grafana **só visualiza**.
- OpenTelemetry **instrumenta e exporta** (não é banco nem painel) → Jaeger guarda e mostra os traces.
- Logs: arquivo JSON → Filebeat → Elasticsearch → Kibana (opcional, pesado).
- Tudo sobe com `docker compose up`: **infraestrutura como código**.

### Slide 11: Painel (1 min)
- Os 4 **sinais dourados**: latência (p95), tráfego (ops/s), erros (% de falha) e saturação (memória).
- O painel é criado automaticamente (provisioning), versionado no Git.

### Slide 12: SLI, SLO e alertas (1 min 30)
- **SLI** = medida, **SLO** = meta interna, **SLA** = contrato com o cliente (não temos, porque não é serviço vendido).
- O `for:` exige que a condição dure 1 a 10 min, para não dar alarme falso por um pico. **Alerta acionável.**
- `DoseAtrasada` é um **alerta de negócio**.

### Slide 13: Simulação de incidente (2 min)
- Mesma sequência do slide 10 da aula: **métricas** (quando/onde) → **logs** (o quê, hipótese) → **traces** (onde, confirmação) → **mitigar** → **aprender**.
- Post-mortem sem culpa: virou o teste `test_timeout_vira_falha_de_conexao`.

### Slide 14: DevSecOps (1 min 30)
- **Shift-left:** segurança desde o começo, não no fim.
- SAST (bandit) analisa o **nosso** código. SCA (pip-audit) analisa as **bibliotecas**.
- Dependabot, CI só com leitura, container sem root, senha no `.env` fora do Git, logs sem dado sensível.

### Slide 15: Cultura (1 min)
- Branch + PR por funcionalidade. Feedback do CI em cerca de 2 min.
- Lean: automatizar o repetitivo.
- **Exemplo real** de post-mortem sem culpa: um merge apagou a busca por nome; achamos pelo histórico do Git e restauramos. Lição: revisar o diff e ter teste.

### Slide 16: Demo (3 a 4 min): ver seção 4

### Slide 17: Conclusão (30 s)
- Observar é projetar: a instrumentação é requisito de qualidade.
- Métricas dizem **quando**, logs dizem **o quê**, traces dizem **onde**.
- Segurança dentro do pipeline.
- "Perguntas?"

---

## 💻 4. Roteiro da demonstração ao vivo

| # | Ação | O que falar |
|---|---|---|
| 1 | Terminal: `docker compose ps` | "Quatro containers no ar; o app está *healthy* pelo health check." |
| 2 | **App (8501)**: mostrar a lista com 🔴 atrasado | "Este remédio está atrasado, e isso vira a métrica `medicamentos_atrasados`." |
| 3 | Terminal: `docker logs medcontrol --tail 5` | "Logs em JSON, com trace_id, sem nome de remédio." |
| 4 | **Jaeger (16686)**: Service `medcontrol` → Find Traces → abrir `consultar_viacep` | "Aqui está o span da API externa, com duração e status HTTP." |
| 5 | **Grafana (3000)**: painel MedControl | "Os quatro sinais dourados e a faixa do ViaCEP." |
| 6 | **Simular incidente** (comando abaixo) e buscar CEP 3 vezes no app | "Derrubamos o ViaCEP: cada busca agora espera 10 s." |
| 7 | Logs + Jaeger de novo | "Log `viacep_falha_conexao`, span de 10 s com erro: confirmamos a causa." |
| 8 | **Prometheus (9090)** → Alerts | "O alerta `ViaCepLento` fica *Pending* e, depois de 5 min, *Firing*." |
| 9 | Restaurar (comando abaixo) | "Mitigamos e o painel volta ao normal." |

**Simular o incidente:**
```bash
MEDCONTROL_VIACEP_URL="http://10.255.255.1/ws/{cep}/json/" docker compose up -d medcontrol
```

**Restaurar:**
```bash
MEDCONTROL_VIACEP_URL= docker compose up -d medcontrol
```

> ⏱️ O alerta leva cerca de 5 minutos para mudar para *Firing*. Se quiser mostrá-lo disparado, **simule o incidente no começo da apresentação** e volte a ele na demo.
> ⚠️ Recriar o container zera as métricas em memória. Isso é normal: o Counter reinicia junto com o processo.

### Plano B (se a internet ou o Codespace falhar)
Mostre os prints, abra o repositório no GitHub (arquivos `docs/OBSERVABILIDADE.md`, `src/telemetry.py` e `observabilidade/prometheus/alertas.yml`) e a execução verde do CI na aba **Actions**.

---

## ❓ 5. Banco de perguntas e respostas

### Conceitos
**Qual a diferença entre monitoramento e observabilidade?**
Monitoramento acompanha indicadores **conhecidos** e responde "está funcionando?". Observabilidade é a capacidade de entender o estado interno pelos sinais emitidos, inclusive em situações **não previstas**, e responde "por quê?". Exemplo nosso: o alerta de app fora do ar é monitoramento; descobrir que as buscas de CEP falham por timeout na API externa é observabilidade.

**O que é telemetria?**
É o processo de medir, coletar e transportar dados sobre a execução. No nosso caso: `prometheus_client` para métricas, SDK do OpenTelemetry para traces e Filebeat para logs.

**Quais são os três sinais e o que cada um responde?**
Métricas respondem "quanto e com que frequência", logs respondem "o que aconteceu" e traces respondem "onde ocorreu a demora". Nenhum responde tudo sozinho.

**Como vocês correlacionam os sinais?**
Pelo `trace_id`: todo log emitido dentro de uma operação carrega o ID do trace. As métricas mostram o momento do problema, nos logs desse momento pego o `trace_id` e abro o trace no Jaeger.

### Métricas
**Diferença entre counter, gauge e histogram?**
- Counter só aumenta (zera se o processo reiniciar), como o total de operações.
- Gauge sobe e desce, como os remédios cadastrados.
- Histogram distribui os valores em faixas (buckets), como a duração das operações, e permite calcular percentis.

**O que é p95? Por que não usar a média?**
É o valor até o qual ficam 95% das medições. A média esconde casos lentos e pode ser puxada por extremos; o p95 mostra o que a maioria dos usuários realmente sente.

**O que é cardinalidade e por que não usar ID como label?**
Cada combinação diferente de labels cria uma série temporal nova no Prometheus. Com o ID do remédio como label, seriam milhares de séries, o que pesa no armazenamento e nas consultas. Usamos só `operacao` e `resultado`, que têm poucos valores.

**Como o Prometheus pega as métricas?**
Por **pull** (scraping): a cada 15 s ele faz um GET em `medcontrol:8000/metrics`. A aplicação só expõe; quem coleta é o Prometheus.

**O que faz `rate()` no PromQL?**
Calcula a taxa por segundo de um counter numa janela de tempo. Por exemplo, `rate(medcontrol_operacoes_total[5m])` dá as operações por segundo nos últimos 5 minutos.

**Por que vocês separam "invalido" de "erro"?**
Erro de digitação do usuário (nome vazio, CEP com letra) não é falha do sistema. Se contasse como erro, o SLO cairia sem o sistema ter problema nenhum.

### Logs
**Por que log estruturado (JSON)?**
Dá para buscar e filtrar por campo (`level=ERROR`, `event=viacep_falha_conexao`) no Kibana ou em qualquer ferramenta, sem depender de expressão regular em texto livre.

**O que vocês não colocam no log, e por quê?**
Nome do remédio, observações, contraindicações e CEP. São dados de saúde e de localização, sensíveis pela LGPD. Registramos só ID, contagens, durações e resultados. O teste `test_logs_nao_vazam_dados_de_saude` garante isso.

**Quais níveis de log vocês usam?**
INFO para eventos esperados, WARNING para situações anormais recuperáveis (entrada inválida, CEP inexistente) e ERROR para falha de operação (ViaCEP fora do ar, arquivo corrompido).

### Traces
**O que é um span?**
Uma operação dentro de um trace, com nome, início, duração, atributos e status. Spans podem ser aninhados: `cadastrar_medicamento` contém `salvar_dados`.

**O que é OTLP?**
O protocolo padrão do OpenTelemetry para enviar telemetria. Usamos OTLP/HTTP na porta 4318 do Jaeger.

**Faz sentido trace num sistema que não é de microsserviços?**
Sim. Mesmo num único serviço, o trace mostra quanto tempo cada etapa leva e isola a dependência externa (ViaCEP). Se o sistema crescer para vários serviços, o mesmo padrão propaga o contexto entre eles.

### Ferramentas
**Qual o papel de cada ferramenta?**
- Prometheus coleta e armazena métricas e avalia alertas.
- Grafana visualiza (não armazena).
- Elastic Stack faz ingestão, indexação e busca de logs: Filebeat, Elasticsearch e Kibana.
- OpenTelemetry é o padrão de instrumentação e exportação.
- Jaeger armazena e exibe os traces.

**OpenTelemetry é um banco de dados?**
Não. Ele instrumenta, coleta, processa e exporta. Quem guarda é o backend: Jaeger para traces, Prometheus para métricas e Elasticsearch para logs.

**O que é o OpenTelemetry Collector? Vocês usam?**
É um serviço com receivers, processors e exporters que recebe, trata e encaminha telemetria. Não usamos: enviamos os traces direto ao Jaeger para simplificar. Em produção, o Collector seria o próximo passo.

**Por que o ELK é opcional?**
O Elasticsearch precisa de cerca de 2 GB de RAM. Deixamos no profile `elk` do Compose (`docker compose --profile elk up`) para a stack principal rodar em máquinas simples.

**Por que o painel do Grafana não precisa ser configurado na mão?**
Usamos *provisioning*: o datasource e o painel são arquivos versionados no Git (`observabilidade/grafana/`), carregados quando o Grafana sobe. É infraestrutura como código.

### SRE: SLI, SLO, SLA e alertas
**Diferença entre SLI, SLO e SLA?**
SLI é a medida (ex.: % de operações sem erro), SLO é a meta interna (≥ 99% em 30 dias) e SLA é o contrato com o cliente, com consequência. Não temos SLA porque o MedControl não é vendido.

**Quais são os sinais dourados?**
Latência, tráfego, erros e saturação. No nosso painel: p95 por operação, operações por segundo, % de falhas de sistema e memória do processo.

**Por que o alerta tem `for: 5m`?**
Para só disparar se a condição se mantiver. Um pico de 10 segundos não acorda ninguém. Isso deixa o alerta **acionável** e reduz alarme falso.

**Como os limites dos alertas foram definidos?**
Para fins acadêmicos. O slide da aula diz que o limite é ilustrativo e deve ser ajustado com o histórico, a capacidade e o impacto real. Em produção, observaríamos algumas semanas antes de fixar.

**O alerta chega para alguém?**
Hoje o alerta aparece no Prometheus e no Grafana. Não configuramos o Alertmanager para mandar e-mail ou mensagem; está nos trabalhos futuros.

**A telemetria garante que vocês preveem toda falha?**
Não. Ela reduz o tempo de detecção e ajuda a ver degradação antes da queda total (ex.: o p95 subindo), mas não prevê tudo.

### DevSecOps
**O que é DevSecOps / shift-left?**
Colocar segurança em todas as etapas do ciclo, desde o começo, e não só no fim. Achar o problema cedo é mais barato.

**Diferença entre SAST, SCA e DAST?**
- SAST analisa o código-fonte parado (bandit).
- SCA analisa as dependências de terceiros (pip-audit).
- DAST ataca o app rodando, por exemplo com OWASP ZAP. Esse não fizemos; é trabalho futuro.

**O que o bandit encontraria?**
Padrões inseguros em Python: `requests` sem timeout, uso de `eval`, senha escrita no código, `subprocess` com `shell=True`, entre outros. Hoje não há problema de severidade média ou alta.

**Por que o container não roda como root?**
Princípio do menor privilégio: se alguém invadir o app, fica com um usuário comum dentro do container, não com o administrador.

**Como vocês tratam senhas?**
A senha do Grafana fica num `.env` que está no `.gitignore`. No repositório só vai o `.env.example`, sem segredo real. O Compose se recusa a subir sem a senha definida.

**Para que serve o `permissions: contents: read` no workflow?**
Limita o token do GitHub Actions a só ler o repositório. Se uma ação de terceiros for comprometida, ela não consegue alterar o código.

**O que é o Dependabot?**
Um serviço do GitHub que abre pull requests automaticamente quando há atualização, principalmente de segurança, nas dependências (pip), nas Actions e na imagem Docker.

### Cultura
**Como vocês aplicaram cultura ágil/lean?**
Branch e PR por funcionalidade, integração pequena e frequente, feedback do CI em cerca de 2 minutos, automação do que é repetitivo e post-mortem sem culpa.

**O que é post-mortem sem culpa? Têm um exemplo?**
É analisar um incidente buscando melhorar o sistema, não culpar pessoas. Exemplo real: um merge sobrescreveu o `app.py` e a busca por nome sumiu. Encontramos pelo histórico do Git, restauramos, e a lição foi revisar o diff completo do PR e ampliar testes.

### Sobre o projeto e o código
**Onde está a instrumentação no código?**
Em `src/telemetry.py` (logs, métricas e traces, e a função `medir_operacao`), usada em `src/storage.py` e `src/cep.py`.

**Para que serve o `iniciar.py`?**
O Streamlit só executa o `app.py` quando alguém abre a página. Sem o `iniciar.py`, o `/metrics` só existiria depois do primeiro acesso e o Prometheus veria o app "fora do ar". O `iniciar.py` sobe as métricas primeiro e depois o Streamlit, no mesmo processo.

**Como vocês testam a telemetria sem internet?**
A API ViaCEP é simulada com `unittest.mock`: os testes reproduzem sucesso, CEP inexistente, erro 500 e timeout sem depender da rede.

**Quantos testes? Rodam onde?**
São 62 testes, rodando no CI do GitHub Actions com Python 3.10, 3.11 e 3.12, mais o job de segurança e o build Docker com smoke test.

**O que é o smoke test?**
Um teste rápido do básico: o CI sobe o container e verifica se o app (`/_stcore/health`) e o `/metrics` respondem. Se não responderem, a entrega falha.

**Quais as limitações do projeto?**
Dados em arquivo JSON (não suporta muitos usuários), sem Alertmanager, sem DAST, sem OpenTelemetry Collector e SLOs ainda não calibrados com dados reais.

### Revisão da Menção 1 (pode cair)
**Diferença entre CI e CD?**
CI integra e testa cada mudança automaticamente. CD automatiza a entrega: Continuous Delivery deixa pronto para produção; Continuous Deployment publica sozinho.

**Docker vs Docker Compose?**
O Docker roda um container a partir de uma imagem. O Compose descreve e sobe vários containers juntos (nosso app + Prometheus + Grafana + Jaeger) num arquivo YAML.

**O que é infraestrutura como código?**
Descrever a infraestrutura em arquivos versionados (Dockerfile, docker-compose.yml, configs do Prometheus e do Grafana) em vez de configurar na mão. Isso dá reprodutibilidade e histórico.

**E Kubernetes?**
Orquestra containers em vários servidores: escala, reinicia containers com falha e faz deploy sem parada. Para o MedControl atual o Compose basta. Com muitos usuários, migraríamos para Kubernetes, e o Prometheus continuaria coletando as métricas da mesma forma.

---

## 📌 6. Cola rápida (1 linha cada)

| Termo | Em uma linha |
|---|---|
| Observabilidade | Entender o estado interno pelos sinais emitidos: "por quê?" |
| Monitoramento | Acompanhar indicadores conhecidos: "está funcionando?" |
| Telemetria | Medir, coletar e transportar dados de execução |
| Métrica / Log / Trace | Quanto? / O que aconteceu? / Onde demorou? |
| Counter / Gauge / Histogram | Só sobe / sobe e desce / distribuição em faixas |
| p95 | 95% das medições ficam até esse valor |
| Span | Uma operação dentro de um trace, com duração |
| `trace_id` | ID que liga logs e spans da mesma operação |
| Sinais dourados | Latência, tráfego, erros e saturação |
| SLI / SLO / SLA | Medida / meta interna / contrato com o cliente |
| Scraping | O Prometheus puxa as métricas em `/metrics` |
| PromQL | Linguagem de consulta do Prometheus |
| OTLP | Protocolo do OpenTelemetry para enviar telemetria |
| SAST / SCA / DAST | Analisa o código / as dependências / o app rodando |
| Shift-left | Segurança desde o início do ciclo |
| Menor privilégio | Só a permissão necessária |
| Post-mortem sem culpa | Aprender com o incidente sem culpar pessoas |
