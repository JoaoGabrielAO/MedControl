# Roteiro da apresentação — Menção 2 (segue o guia do professor)

Apresentação individual, **cerca de 12 minutos**, na ordem do guia:

| Parte | Tópico do guia | Tempo |
|---|---|---|
| 0 | Contexto resumido da solução (Menção 1) | 1 min 30 |
| 1 | **1.1 Cenários de testes** | 3 min |
| 2 | **1.2 Integração Contínua (CI)** | 3 min |
| 3 | **1.3 Observabilidade** | 4 min |
| 4 | Conclusão | 30 s |

---

## Antes de começar (checklist)

- [ ] **App rodando** (para mostrar no contexto). No PowerShell:

  ```powershell
  cd "C:\Users\Usuario\OneDrive\Área de Trabalho\medControl\medcontrol"
  ..\.venv\Scripts\python -m streamlit run app.py
  ```

  Abre em http://localhost:8501. Cadastre 1 ou 2 remédios antes.
- [ ] **App no ar (desafio CI/CD):** https://medcontrol-729rkg8mhkf54yfepxwhme.streamlit.app/ — fazer *Reboot* antes (Manage app → ⋮ → Reboot app).
- [ ] Abas abertas no navegador:
  1. Repositório: https://github.com/JoaoGabrielAO/MedControl
  2. Actions (última execução verde): https://github.com/JoaoGabrielAO/MedControl/actions
  3. Cenários de teste: `docs/CENARIOS_DE_TESTE.md` no GitHub
  4. Slides
- [ ] Terminal aberto na pasta do projeto, para rodar `pytest` ao vivo.

---

## 0. Contexto resumido (1 min 30)

**Mostrar:** o app rodando.

> "O MedControl é um app para **idosos e cuidadores controlarem remédios, doses e horários**.
> Muitos idosos tomam vários remédios ao mesmo tempo, e esquecer uma dose é um risco real."

Faça rápido no app: **cadastrar um remédio** com horário que já passou, mostrar o **status
🔴 atrasado**, clicar em **"✅ Tomei"** (a dose vira ✅ Tomado e o remédio fica 🟢) e
**buscar uma farmácia por CEP** (`01001-000`).

> "Uma dose que passou fica vermelha **até alguém confirmar** que tomou. Isso evita que um
> remédio esquecido suma do alerta."

> "Na Menção 1 eu apresentei o app, o Git e o Docker. Agora vou mostrar a evolução: os
> testes, o pipeline de CI e a observabilidade."

---

## 1. Cenários de testes — guia 1.1 (3 min)

### Apresentação dos cenários

**Mostrar:** `docs/CENARIOS_DE_TESTE.md` no GitHub (role pelas tabelas).

> "Eu documentei **33 cenários automatizados**, divididos em quatro áreas: cadastro de
> remédios, lembretes, busca por CEP e telemetria. Cada cenário tem a entrada, o resultado
> esperado e o teste que verifica."

Cite os tipos, apontando a tabela da seção 2 do documento:

- **caminho feliz:** cadastrar, listar, remover;
- **entrada inválida:** nome vazio, sem horário → o sistema recusa;
- **casos limite:** lista vazia, virada da meia-noite;
- **regra de negócio:** o cálculo de "atrasado" (é o que avisa o cuidador);
- **API externa com mock:** simulo o ViaCEP respondendo, dando erro 500 e ficando fora do ar,
  **sem depender da internet**;
- **privacidade (LGPD):** os logs não podem conter o nome do remédio.

### Demonstração dos testes e resultados

**Rodar ao vivo** no terminal:

```powershell
..\.venv\Scripts\python -m pytest tests -v
```

> "São **78 testes, todos passando**, em cerca de 2 segundos."

Se quiser mostrar a cobertura:

```powershell
..\.venv\Scripts\python -m pytest tests --cov=src
```

> "Os módulos principais têm entre 75% e 100% de cobertura. O único sem teste é a versão de
> linha de comando, que não é a interface principal."

### Contribuição para a qualidade

> "Os testes **evitam regressão**: numa vez, a busca por nome foi apagada por engano em um
> merge. Com teste, isso é pego antes. Eles também **garantem as regras de saúde**, como o
> status atrasado, e que o app **não trava** se a API de CEP cair."

---

## 2. Integração Contínua — guia 1.2 (3 min)

### Apresentação do pipeline e das etapas

**Mostrar:** `.github/workflows/ci.yml`.

> "O pipeline roda no **GitHub Actions** a cada push e pull request. São quatro etapas:"

| Etapa | O que faz |
|---|---|
| 1. **Lint & Test** | flake8 verifica o padrão do código e o pytest roda os 78 testes, em Python 3.10, 3.11 e 3.12 |
| 2. **Segurança** | bandit procura falhas no meu código (SAST) e pip-audit procura bibliotecas vulneráveis (SCA) |
| 3. **Build Docker** | Só roda se 1 e 2 passarem. Monta a imagem e faz um *smoke test*: sobe o container e verifica se o app responde |
| 4. **Publicação** | Publica a imagem no Docker Hub (quando o acesso está configurado) |

### Demonstração da execução

**Mostrar:** a aba **Actions** → clicar na última execução verde.

> "Aqui está o desenho: os jobs em sequência, e o Docker só roda depois dos testes e da
> segurança."

Clique em **Lint & Test (Python 3.12)** → abra o passo **Testes com pytest** e mostre
**78 passed**.

> Opcional, se der tempo: fazer um pequeno commit ao vivo (por exemplo, editar o README pelo
> GitHub) e mostrar o pipeline começando sozinho.

### Integração dos testes ao pipeline

> "Os testes não dependem de alguém lembrar de rodar: **todo push roda tudo**. Se um teste
> falhar, o pipeline fica vermelho, o pull request mostra o erro e a imagem Docker **não é
> gerada**. É o *feedback* rápido da cultura DevOps."

---

## 3. Observabilidade — guia 1.3 (4 min)

**Mostrar:** os slides de observabilidade. Se perguntarem do código, `src/telemetry.py`.

### Conceito e importância

> "**Monitoramento** responde 'está funcionando?'. **Observabilidade** é conseguir entender
> **por que** algo falhou, a partir dos dados que o sistema emite. Num app de saúde, uma falha
> silenciosa pode fazer alguém ficar sem remédio. Por isso é importante."

### Métricas, logs e traces — aplicados ao MedControl

| Sinal | O que é | No MedControl |
|---|---|---|
| **Métricas** | Números ao longo do tempo | Quantidade de cadastros, taxa de erros, tempo de resposta, **remédios atrasados**, tempo de resposta do ViaCEP |
| **Logs** | Registro de eventos | "remédio cadastrado", "CEP não encontrado", "falha de conexão com o ViaCEP", sempre em JSON e **sem dados de saúde** (LGPD) |
| **Traces** | Caminho de uma operação, etapa por etapa | Na busca de farmácia, mostra quanto tempo foi gasto no app e quanto esperando o ViaCEP |

> "Métricas dizem **quando**, logs dizem **o quê**, traces dizem **onde**."

### Telemetria na identificação e antecipação de falhas

Conte o exemplo:

> "Imagine que o ViaCEP fica lento. A **métrica** de tempo de resposta sobe e um alerta
> dispara **antes** de os usuários reclamarem. O **log** mostra 'falha de conexão'. O **trace**
> mostra que os 10 segundos foram gastos esperando a API. Conclusão: o problema é externo,
> não do meu código."

E a antecipação:

> "Também dá para antecipar: um alerta de **dose atrasada** avisa o cuidador, e um alerta de
> taxa de erros alta aparece antes do sistema cair."

### Melhoria contínua

> "Cada incidente vira aprendizado. O caso do ViaCEP virou um teste automatizado de
> *timeout*, que agora roda no pipeline. E as métricas mostram o que melhorar: se a busca por
> CEP for a parte mais lenta, é ali que eu otimizo."

### Ferramentas — como seriam usadas no MedControl

| Ferramenta | Uso no MedControl |
|---|---|
| **Prometheus** | Coleta as métricas do app a cada 15 s e avalia os alertas (app fora do ar, erros > 1%, ViaCEP lento, dose atrasada) |
| **Grafana** | Painel com tráfego, erros, latência e remédios atrasados |
| **Elastic Stack (ELK)** | Junta e pesquisa os logs: "mostre todas as falhas do ViaCEP de ontem" |
| **OpenTelemetry** | Padrão aberto para gerar os traces (e métricas/logs) no código, sem ficar preso a uma ferramenta |

> "Eu deixei isso **implementado** no projeto: o app já gera os três sinais e o
> `docker-compose.yml` sobe Prometheus, Grafana e Jaeger. Mas o mais importante é o conceito:
> saber **o que** medir e **por quê**."

---

## 4. Conclusão (30 s)

> "Resumindo a evolução: **78 testes** documentados em cenários, um **pipeline de CI** que
> testa, verifica a segurança e monta a imagem a cada push, e a aplicação preparada para ser
> **observada** com métricas, logs e traces. Obrigado, fico à disposição para perguntas."

---

## Perguntas prováveis

| Pergunta | Resposta curta |
|---|---|
| Diferença entre monitoramento e observabilidade? | Monitoramento vê o que eu já previ ("está no ar?"). Observabilidade deixa investigar o que eu não previ ("por que falhou?"). |
| O que é telemetria? | A coleta e o envio automático dos dados do sistema (métricas, logs, traces). |
| O que é mock? | Um "dublê" da API: simula o ViaCEP para o teste não depender da internet. |
| Unitário x integração? | Unitário testa uma parte isolada. Integração testa partes juntas, como salvar e ler o arquivo. |
| O que acontece se um teste falhar no CI? | O pipeline fica vermelho e a imagem Docker não é gerada. |
| CI x CD? | CI integra e testa cada mudança. CD entrega/publica automaticamente. |
| O que é smoke test? | Teste rápido para ver se o sistema "liga": o container sobe e responde. |
| SAST x SCA? | SAST analisa o meu código (bandit). SCA analisa as bibliotecas (pip-audit). |
| O que é p95? | O tempo abaixo do qual ficam 95% das respostas. Mostra a experiência da maioria. |
| O que não pode ir para o log? | Dados de saúde: nome do remédio, observações, contraindicações. Por causa da LGPD. |
| Por que OpenTelemetry? | É padrão aberto: se trocar de ferramenta, não muda o código. |
| Próximos passos? | Banco de dados, login, alerta no celular do cuidador e hospedar o app (CD). |

Mais perguntas: [ROTEIRO_SEMINARIO.md](ROTEIRO_SEMINARIO.md).
