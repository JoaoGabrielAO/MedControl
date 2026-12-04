# Roteiro: apresentando pelo próprio projeto

Apresentação individual, **cerca de 10 minutos**, mostrando o repositório no GitHub.
A ideia não é rodar Grafana ou Jaeger, e sim mostrar **onde cada coisa está no código** e
**explicar como cada ferramenta ajudaria** a operar o MedControl.

Deixe aberto antes de começar: https://github.com/JoaoGabrielAO/MedControl

> Dica: no GitHub, dentro de um arquivo, aperte **Ctrl+F** para achar o trecho citado.

---

## 0. Abertura (30 s)

**Mostrar:** a página inicial do repositório.

> "Meu projeto é o MedControl, um app para idosos e cuidadores controlarem remédios e
> horários. Na Menção 1 ele já tinha Git, testes, CI e Docker. Nesta etapa eu preparei o
> sistema para ser **observado em produção** e coloquei **segurança dentro do pipeline**."

---

## 1. Por que observar esse app (1 min)

**Mostrar:** o README (role a página até a lista de funcionalidades).

> "É um app de saúde. Se ele falhar e ninguém perceber, alguém pode deixar de tomar um
> remédio. Então não basta passar nos testes: eu preciso saber **se ele está funcionando**
> e, quando não estiver, **por quê**. Monitoramento responde 'está funcionando?'.
> Observabilidade responde 'por quê?'. E telemetria é a coleta dos dados que permite as
> duas coisas."

---

## 2. Os três sinais no código (2 min) — a parte mais importante

**Mostrar:** `src/telemetry.py`.

Role devagar, mostrando três trechos:

1. **Métricas** (procure `OPERACOES_TOTAL`):
   > "Aqui ficam as métricas, números ao longo do tempo. Tem *Counter*, que só sobe, como o
   > total de operações; *Gauge*, que sobe e desce, como os remédios atrasados; e
   > *Histogram*, que mede tempo de resposta."

2. **Logs** (procure `def log_evento`):
   > "Os logs são em JSON, com o `trace_id`. Assim eu consigo ligar um log ao trace da
   > mesma operação."

3. **Traces e o ponto único** (procure `def medir_operacao`):
   > "Essa função é o coração. Toda operação importante (cadastrar, remover, consultar CEP)
   > passa por aqui, e ela gera **os três sinais de uma vez**: abre um *span* de trace,
   > mede a duração, conta se deu sucesso ou erro e grava o log."

**Frase de fechamento:**
> "Métricas dizem **quando** deu problema, logs dizem **o quê**, traces dizem **onde**."

---

## 3. Como cada ferramenta ajudaria (2 min)

**Mostrar:** `docker-compose.yml` e depois a pasta `observabilidade/`.

> "Eu deixei a configuração de cada ferramenta pronta no repositório. O papel de cada uma:"

| Ferramenta | Como ajudaria no MedControl |
|---|---|
| **Prometheus** | Coleta as métricas do app a cada 15 segundos e dispara alertas. |
| **Grafana** | Mostra as métricas em gráficos: tráfego, erros, latência e saturação (os 4 sinais dourados). |
| **OpenTelemetry** | Padrão aberto que eu usei no código para gerar os traces. Não prende a um fornecedor. |
| **Jaeger** | Mostra cada trace: quanto tempo cada parte da operação levou. |
| **ELK (Elasticsearch, Kibana)** | Junta e pesquisa os logs JSON. Útil quando há muitos logs. |

Em seguida, abra `observabilidade/prometheus/alertas.yml`:

> "Aqui estão os alertas. Destaco o **DoseAtrasada**: não é um alerta técnico, é de negócio,
> avisa que um paciente está sem tomar o remédio. E todo alerta tem um `for`, ou seja, só
> dispara se o problema durar alguns minutos, para não ter alarme falso."

**Se perguntarem de SLI/SLO:**
> "SLI é o que eu meço, por exemplo a latência. SLO é a meta, por exemplo 95% das consultas
> de CEP abaixo de 2 segundos. SLA seria contrato com cliente, que não se aplica aqui."

---

## 4. Exemplo de incidente (1 min 30)

**Mostrar:** `src/cep.py` (procure `TEMPO_LIMITE_SEGUNDOS`) e depois `tests/test_cep.py`
(procure `test_timeout_vira_falha_de_conexao`).

> "O app consulta o ViaCEP, uma API externa. Imagine que ela parou de responder. Com a
> observabilidade:
> 1. a **métrica** de latência do ViaCEP sobe e o alerta dispara — sei **quando**;
> 2. o **log** mostra `viacep_falha_conexao` por timeout — sei **o quê**;
> 3. o **trace** mostra que os 10 segundos foram gastos esperando a API — sei **onde**.
>
> Conclusão: o problema é a dependência externa, não o meu código. E o aprendizado virou um
> teste: este aqui garante que o app nunca fica travado esperando, ele desiste em 10 segundos
> e mostra uma mensagem amigável."

---

## 5. DevSecOps: segurança no pipeline (2 min)

**Mostrar:** `.github/workflows/ci.yml` e depois a aba **Actions** (execuções verdes).

> "A cada push, o GitHub Actions roda três etapas:
> 1. **lint e 62 testes**, em três versões do Python;
> 2. **segurança**: o *bandit* analisa o meu código (SAST) e o *pip-audit* procura
>    vulnerabilidades nas bibliotecas (SCA);
> 3. **Docker**: só se as anteriores passarem, monta a imagem e testa se ela sobe.
>
> Isso é o *shift-left*: achar o problema cedo, quando é mais barato corrigir."

Mostre rapidamente mais três coisas:

- `.github/dependabot.yml` → "o Dependabot abre PR sozinho quando sai atualização."
- `Dockerfile` (procure `USER`) → "o container roda **sem ser root**, menor privilégio."
- `.env.example` → "a senha fica fora do Git; só o exemplo é versionado."

**Privacidade (LGPD):** abra `tests/test_telemetry.py` e procure
`test_logs_nao_vazam_dados_de_saude`.

> "Remédio é dado de saúde, protegido pela LGPD. Os logs não gravam o nome do remédio nem as
> observações, e este teste quebra o pipeline se algum dia isso vazar."

---

## 6. Conclusão (30 s)

> "Resumindo, aprendi três coisas: observabilidade começa no desenvolvimento, não depois do
> deploy; os três sinais se completam, nenhum responde sozinho; e segurança entra no
> pipeline desde o primeiro commit. Obrigado, fico à disposição para perguntas."

---

## Perguntas prováveis (respostas curtas)

| Pergunta | Resposta |
|---|---|
| Qual a diferença entre monitoramento e observabilidade? | Monitoramento vê o que eu já previ ("está no ar?"). Observabilidade deixa investigar o que eu não previ ("por que falhou?"). |
| Por que OpenTelemetry e não direto o Jaeger? | É um padrão aberto. Se eu trocar o Jaeger por outra ferramenta, não mudo o código. |
| Para que o `trace_id` no log? | Para ligar o log ao trace da mesma operação e investigar mais rápido. |
| O que é p95? | O tempo abaixo do qual ficam 95% das respostas. Mostra a experiência da maioria, sem ser distorcido por um caso isolado como a média. |
| O que são os 4 sinais dourados? | Latência, tráfego, erros e saturação. |
| SAST e SCA? | SAST analisa o **meu** código (bandit). SCA analisa as **bibliotecas** que eu uso (pip-audit). |
| E se o pipeline falhar? | O merge não deve ser feito; a imagem Docker nem é gerada. |
| O que faria a seguir? | Banco de dados no lugar do JSON, Alertmanager mandando alerta para o celular do cuidador e teste dinâmico de segurança (OWASP ZAP). |
| Onde entra cultura ágil/lean? | Automação tira trabalho manual repetitivo (desperdício), o CI dá feedback rápido e o post-mortem é sem culpa: foca em melhorar o sistema. |

Mais perguntas e respostas: [ROTEIRO_SEMINARIO.md](ROTEIRO_SEMINARIO.md), seção de perguntas.
