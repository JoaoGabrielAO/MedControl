# Roteiro da apresentação (critérios do professor)

Apresentação individual, **cerca de 10 minutos**, na ordem dos critérios:

1. Objetivo da solução
2. Escopo
3. Testes aplicados e tipos de teste
4. Aplicação funcionando (frontend)
5. Pipeline até o CI publicar a imagem no Docker Hub

Extra, se sobrar tempo ou perguntarem: observabilidade e segurança (seção 6).

---

## Antes de começar (checklist)

- [ ] **App rodando** no computador. No PowerShell:

  ```powershell
  cd "C:\Users\Usuario\OneDrive\Área de Trabalho\medControl\medcontrol"
  ..\.venv\Scripts\python -m streamlit run app.py
  ```

  Abre em http://localhost:8501. Cadastre 1 ou 2 remédios antes, para a tela não ficar vazia.
- [ ] Aba do **GitHub**: https://github.com/JoaoGabrielAO/MedControl
- [ ] Aba do **GitHub Actions** com a última execução verde (todos os jobs, inclusive *Publicar imagem no Docker Hub*).
- [ ] Aba do **Docker Hub** com o repositório `medcontrol` mostrando as tags (`latest`, `develop` e o hash do commit).
- [ ] Plano B se o app não abrir no computador: abrir o Codespace e rodar o mesmo comando lá.

---

## 1. Objetivo da solução (1 min)

**Mostrar:** a página inicial do repositório (README).

> "O MedControl é um aplicativo para **idosos e cuidadores controlarem remédios, doses e
> horários**. O Brasil tem mais de 32 milhões de pessoas com 60 anos ou mais, e muitas tomam
> vários remédios ao mesmo tempo. Esquecer uma dose ou confundir um remédio é um risco real.
> O objetivo é deixar claro **o que tomar, quando tomar, e avisar quando uma dose está
> atrasada**."

---

## 2. Escopo (1 min)

> "O que **está** no escopo:"

- cadastrar remédio com nome, dosagem, horários e observações;
- listar, buscar por nome e remover;
- lembrete com o status de cada remédio: **atrasado**, **próximo** (30 min) ou **em dia**;
- informativo do remédio: para que serve e contraindicações;
- buscar farmácia por **CEP**, usando a API pública ViaCEP;
- dados salvos em arquivo JSON.

> "O que **não está** no escopo: login de usuários, banco de dados, app de celular e envio de
> notificação. Ficam como trabalhos futuros."

**Tecnologias:** Python, Streamlit (frontend), pytest, Docker, GitHub Actions e Docker Hub.

---

## 3. Testes aplicados e tipos de teste (2 min)

**Mostrar:** a pasta `tests/` no GitHub e, na aba Actions, o log do job *Lint & Test*
mostrando **62 passed**.

> "São **62 testes automatizados** com pytest, rodando no CI em três versões do Python
> (3.10, 3.11 e 3.12)."

| Tipo de teste | O que verifica | Onde |
|---|---|---|
| **Unitário (caminho feliz)** | Cadastrar, listar, remover e atualizar funcionam | `tests/test_medcontrol.py` |
| **Entrada inválida (teste negativo)** | Nome vazio, dosagem vazia ou sem horário são recusados | `tests/test_medcontrol.py` |
| **Casos limite** | Lista vazia, muitos remédios, IDs não reutilizados | `tests/test_medcontrol.py` |
| **Regra de negócio** | Status atrasado / próximo / em dia nos lembretes | `tests/test_reminders.py` |
| **Com mock (API simulada)** | CEP válido, CEP inexistente, erro 500 e **timeout** do ViaCEP, sem depender da internet | `tests/test_cep.py` |
| **Persistência** | Os dados continuam lá depois de fechar e abrir o app | `tests/test_medcontrol.py` |
| **Privacidade (LGPD)** | Os logs não gravam nome do remédio nem observações | `tests/test_telemetry.py` |
| **Análise estática (lint)** | Padrão de código com flake8 | pipeline |
| **Segurança: SAST e SCA** | bandit no meu código, pip-audit nas bibliotecas | pipeline |
| **Smoke test do container** | A imagem Docker sobe e responde | pipeline |

> "Também medimos a **cobertura** com pytest-cov. Se qualquer teste falhar, o pipeline para e
> a imagem **não é publicada**."

---

## 4. Aplicação funcionando (3 min)

**Mostrar:** o app em http://localhost:8501.

Sequência:

1. **Cadastrar** um remédio, por exemplo *Losartana, 50 mg, 08:00 e 20:00*, com observação
   "tomar após o café".
2. Mostrar a **lista** e o **status do lembrete** (atrasado, próximo ou em dia).
   > Para mostrar um "atrasado", cadastre um remédio com horário 1 hora antes de agora.
3. **Buscar por nome**.
4. Abrir o **informativo** (para que serve e contraindicações).
5. **Buscar farmácia por CEP**, por exemplo `01001-000`, para mostrar a integração com a API
   ViaCEP.
6. **Tentar cadastrar sem nome**, para mostrar a validação (o mesmo caso que os testes cobrem).
7. **Remover** um remédio.

> "Tudo isso que eu mostrei na tela está coberto pelos testes que apresentei antes."

---

## 5. Pipeline até a publicação no Docker Hub (2 min)

**Mostrar:** `.github/workflows/ci.yml` e depois a aba **Actions** (abrir a última execução
para aparecer o desenho dos jobs).

> "A cada push, o GitHub Actions roda quatro etapas, uma dependendo da outra:"

1. **Lint & Test**: flake8 e os 62 testes, em três versões do Python.
2. **Segurança**: bandit (SAST) e pip-audit (SCA).
3. **Build da imagem Docker**: só roda se as duas anteriores passarem. Monta a imagem e faz
   um *smoke test*: sobe o container e verifica se o app responde.
4. **Publicar no Docker Hub**: faz login com um **token guardado nos *secrets* do GitHub**
   (a senha não fica no código) e envia a imagem com duas tags:
   - `latest` (branch main) ou `develop` (branch Develop);
   - o hash do commit, para saber exatamente qual versão está publicada.

**Mostrar:** a página do Docker Hub com as tags.

> "Com isso, qualquer pessoa roda o app com um comando:"

```bash
docker run -p 8501:8501 <usuario>/medcontrol:latest
```

**Se perguntarem por que não publica em pull request:**
> "PR é código ainda em revisão. Só publico o que já entrou na branch."

**Se perguntarem do Dockerfile:**
> "Imagem `python:3.12-slim`, usuário **sem root**, e um HEALTHCHECK que verifica se o app
> está de pé."

---

## 6. Extra: observabilidade e segurança (se sobrar tempo, 1 min)

> "Além disso, preparei o app para ser observado em produção: **métricas** (Prometheus),
> **logs** em JSON e **traces** (OpenTelemetry/Jaeger), tudo gerado em um ponto só do código,
> `src/telemetry.py`. E o Dependabot abre PR sozinho quando sai atualização de dependência."

Detalhes, se o professor quiser: [OBSERVABILIDADE.md](OBSERVABILIDADE.md).

---

## Conclusão (30 s)

> "Resumindo: o MedControl resolve um problema real de saúde; tem 62 testes de vários tipos;
> funciona pelo navegador; e a cada push o pipeline testa, verifica a segurança, monta a
> imagem e publica no Docker Hub automaticamente. Obrigado, fico à disposição para perguntas."

---

## Perguntas prováveis

| Pergunta | Resposta curta |
|---|---|
| Qual a diferença entre CI e CD? | CI integra e testa cada mudança automaticamente. CD entrega/publica automaticamente. Publicar a imagem no Docker Hub já é um passo de entrega. |
| Por que Docker? | O app roda igual em qualquer máquina: no meu PC, no CI ou em um servidor. |
| O que é um *secret*? | Uma variável protegida do GitHub. O token do Docker Hub fica lá, nunca no código. |
| O que é mock? | Um "dublê" da API. Simula as respostas do ViaCEP, para o teste não depender da internet. |
| O que é smoke test? | Teste rápido para ver se o sistema "liga": o container sobe e responde. |
| Unitário x integração? | Unitário testa uma parte isolada. Integração testa partes juntas, como o app salvando e lendo o arquivo. |
| E se um teste falhar? | O pipeline para e a imagem não é publicada. |
| O que é SAST e SCA? | SAST analisa o meu código (bandit). SCA analisa as bibliotecas que eu uso (pip-audit). |
| Por que três versões do Python? | Para garantir que o app funciona em mais de um ambiente. |
| Trabalhos futuros? | Banco de dados, login, notificação no celular e deploy automático em um servidor. |
