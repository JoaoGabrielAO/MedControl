# Cenários de teste — MedControl

Projeto: **MedControl** · Integração DevOps · CEUB
Integrante: **João Gabriel Araújo de Oliveira** (RA 22508159)

Este documento descreve os cenários de teste da solução, os testes automatizados que os
verificam, os resultados obtidos e a forma como os testes estão integrados ao pipeline de CI.

---

## 1. Estratégia

| Item | Escolha |
|---|---|
| Ferramenta | **pytest**, com **pytest-cov** para cobertura |
| Onde ficam | Pasta `tests/` (4 arquivos, 77 testes) |
| Isolamento | Cada teste usa um arquivo JSON temporário (`tmp_path`), sem tocar nos dados reais |
| Dependência externa | A API ViaCEP é substituída por **mock**, para o teste não depender da internet |
| Quando rodam | Localmente (`pytest`) e **automaticamente no CI** a cada push e pull request |
| Ambientes | Python 3.10, 3.11 e 3.12 (matriz no GitHub Actions) |

Como executar:

```bash
pip install -r requirements.txt
pytest tests/ -v --cov=src --cov-report=term-missing
```

---

## 2. Tipos de teste aplicados

| Tipo | Objetivo | Exemplos |
|---|---|---|
| **Unitário — caminho feliz** | O uso normal funciona | CT-01 a CT-06 |
| **Unitário — entrada inválida (negativo)** | Dados errados são recusados sem quebrar o sistema | CT-07 a CT-10 |
| **Casos limite** | Situações extremas ou incomuns | CT-11 a CT-15 |
| **Regra de negócio** | Cálculo do status do lembrete | CT-16 a CT-21 |
| **Integração com API externa (com mock)** | Respostas e falhas do ViaCEP | CT-22 a CT-27 |
| **Persistência** | Dados sobrevivem ao fechar e abrir o app | CT-05, CT-15 |
| **Telemetria e privacidade (LGPD)** | Métricas e logs corretos, sem dados de saúde | CT-28 a CT-31 |
| **Confirmação de dose** | Botão "Tomei": registro, regra de atraso e persistência | CT-32 a CT-33 |
| **Análise estática** | Padrão de código e falhas de segurança | CI-01 a CI-03 |
| **Smoke test do container** | A imagem Docker sobe e responde | CI-04 |

---

## 3. Cenários e testes automatizados

### 3.1 Cadastro e gerenciamento de medicamentos — `tests/test_medcontrol.py`

| ID | Cenário | Entrada / condição | Resultado esperado | Teste(s) |
|---|---|---|---|---|
| CT-01 | Cadastrar medicamento válido | Nome, dosagem e horários preenchidos | Medicamento criado com ID e dados corretos | `test_adicionar_medicamento_retorna_objeto_correto` |
| CT-02 | Listar medicamentos | Medicamentos cadastrados | Lista com todos os medicamentos | `test_listar_todos_retorna_lista_com_medicamentos` |
| CT-03 | Remover medicamento | ID existente | Retorna `True` e o item some da lista | `test_remover_medicamento_existente_retorna_true` |
| CT-04 | Buscar e atualizar | ID existente; nova observação | Medicamento encontrado; observação atualizada | `test_get_by_id_retorna_medicamento_correto`, `test_atualizar_observacoes` |
| CT-05 | Persistência | Cadastrar, criar nova instância | Dados continuam salvos no JSON | `test_persistencia_entre_instancias`, `test_serialization_to_dict`, `test_from_dict_recria_objeto` |
| CT-06 | IDs únicos | Vários cadastros | IDs únicos e crescentes | `test_ids_sao_unicos_e_crescentes` |
| CT-07 | Nome vazio | Nome `""` ou só espaços | Cadastro recusado (`ValueError`) | `test_nome_vazio_levanta_value_error`, `test_nome_apenas_espacos_levanta_value_error` |
| CT-08 | Dosagem vazia | Dosagem `""` | Cadastro recusado (`ValueError`) | `test_dosagem_vazia_levanta_value_error` |
| CT-09 | Sem horários | Lista de horários vazia | Cadastro recusado (`ValueError`) | `test_lista_de_horarios_vazia_levanta_value_error` |
| CT-10 | ID inexistente | Remover, buscar ou atualizar ID que não existe | Retorna `False`/`None`, sem erro | `test_remover_id_inexistente_retorna_false`, `test_get_by_id_inexistente_retorna_none`, `test_update_notes_id_inexistente_retorna_false` |
| CT-11 | Sistema vazio | Nenhum cadastro | Lista vazia e contagem zero | `test_listar_sem_medicamentos_retorna_lista_vazia`, `test_count_inicia_em_zero` |
| CT-12 | Volume | Muitos medicamentos | Todos cadastrados | `test_adicionar_muitos_medicamentos` |
| CT-13 | ID após remoção | Remover e cadastrar de novo | ID antigo não é reutilizado | `test_id_nao_reutilizado_apos_remocao` |
| CT-14 | Variações de entrada | 1 horário, muitos horários, espaços extras, horários vazios na lista | Aceita e normaliza os dados | `test_horario_unico_aceito`, `test_muitos_horarios_aceitos`, `test_nome_e_dosagem_sao_stripados`, `test_horarios_vazios_na_lista_sao_ignorados`, `test_notes_opcional_padrao_vazio`, `test_from_dict_sem_notes_usa_padrao` |
| CT-15 | Informativo do remédio | Com e sem "para que serve" e contraindicações | Salvo e recarregado corretamente; padrão vazio | `test_cadastro_com_informativo_completo`, `test_cadastro_sem_informativo_usa_padrao_vazio`, `test_informativo_persiste_apos_salvar_e_recarregar` |

### 3.2 Lembretes (regra de negócio) — `tests/test_reminders.py`

| ID | Cenário | Entrada / condição | Resultado esperado | Teste(s) |
|---|---|---|---|---|
| CT-16 | Conversão de horário | `"08:30"`, texto inválido, vazio | Minutos corretos; `None` se inválido | `test_converter_horario_valido`, `test_converter_horario_invalido_retorna_none`, `test_converter_horario_vazio_retorna_none` |
| CT-17 | Dose em dia | Horário distante do atual | Status `em_dia` | `test_horario_em_dia` |
| CT-18 | Dose próxima | Horário daqui a 15 min | Status `proximo` | `test_horario_proximo` |
| CT-19 | Dose atrasada | Horário que passou há 20 min | Status `atrasado`; depois de 1 h volta a `em_dia` | `test_horario_atrasado`, `test_horario_muito_atrasado_volta_a_em_dia` |
| CT-20 | Virada do dia, fuso e horário inválido | Perto da meia-noite; servidor em UTC; horário mal formatado | Cálculo correto no horário de Brasília; sem quebrar | `test_virada_do_dia`, `test_horario_invalido_retorna_none`, `test_horario_atual_usa_fuso_de_brasilia` |
| CT-21 | Status geral do remédio | Vários horários | Prioriza `atrasado`, depois `proximo`; lista vazia = `em_dia`; ignora horário inválido | `test_status_geral_prioriza_atrasado`, `test_status_geral_sem_atrasado_mas_com_proximo`, `test_status_geral_lista_vazia`, `test_status_geral_com_horario_invalido_no_meio` |

### 3.3 Busca de farmácia por CEP (API externa com mock) — `tests/test_cep.py`

| ID | Cenário | Entrada / condição | Resultado esperado | Teste(s) |
|---|---|---|---|---|
| CT-22 | CEP válido | 8 dígitos (ex.: `70000000`) | Aceito | `test_cep_valido` (parametrizado) |
| CT-23 | CEP inválido | Vazio, 7 ou 9 dígitos, com letra | Recusado **sem chamar a API** | `test_cep_invalido` (parametrizado), `test_cep_invalido_nao_chama_api` |
| CT-24 | Consulta com sucesso | API responde com endereço | Endereço formatado | `test_sucesso_retorna_endereco_formatado` |
| CT-25 | CEP inexistente | API responde `{"erro": true}` | Mensagem de CEP não encontrado | `test_cep_inexistente` |
| CT-26 | API com erro | API responde HTTP 500 | Erro tratado, mensagem amigável | `test_erro_http_da_api` |
| CT-27 | API fora do ar | API não responde (timeout) | Desiste em 10 s e informa falha de conexão | `test_timeout_vira_falha_de_conexao`, `test_requisicao_usa_timeout` |

### 3.4 Telemetria e privacidade — `tests/test_telemetry.py`

| ID | Cenário | Entrada / condição | Resultado esperado | Teste(s) |
|---|---|---|---|---|
| CT-28 | Métricas de operação | Cadastro válido, inválido e erro inesperado | Contador registra `sucesso`, `invalido` ou `erro` | `test_cadastro_incrementa_contador_de_sucesso`, `test_cadastro_invalido_conta_como_invalido`, `test_erro_inesperado_conta_como_erro` |
| CT-29 | Gauge e histograma | Cadastrar e remover | Quantidade atualizada; duração registrada | `test_gauge_acompanha_quantidade_de_medicamentos`, `test_histograma_registra_duracao` |
| CT-30 | Logs estruturados | Qualquer evento | Log em JSON com campos padrão e `trace_id` | `test_log_e_json_com_campos_padrao`, `test_log_dentro_de_operacao_tem_trace_id` |
| CT-31 | Privacidade (LGPD) | Cadastro com nome, observações e contraindicações | Nenhum desses dados aparece no log | `test_logs_nao_vazam_dados_de_saude` |

### 3.5 Confirmação de dose ("Tomei") — `tests/test_medcontrol.py` e `tests/test_reminders.py`

| ID | Cenário | Entrada / condição | Resultado esperado | Teste(s) |
|---|---|---|---|---|
| CT-32 | Registrar dose tomada | Clicar em "Tomei" em um horário do remédio | Dose salva com data e horário, sem duplicar; horário inexistente é recusado; dá para desfazer; continua salva após reabrir; arquivo antigo sem o campo funciona | `test_confirmar_dose_registra_data_e_horario`, `test_confirmar_duas_vezes_nao_duplica`, `test_confirmar_horario_que_nao_existe_levanta_erro`, `test_confirmar_medicamento_inexistente_retorna_false`, `test_desfazer_confirmacao`, `test_confirmacao_persiste_apos_recarregar`, `test_arquivo_antigo_sem_doses_tomadas_continua_funcionando` |
| CT-33 | Status com confirmação | Dose de 3 h atrás sem confirmar; confirmada hoje; confirmada ontem; doses futuras | Fica `atrasado` **até confirmar**; vira `tomado`; confirmação de ontem não vale hoje; `proximo`/`em_dia` para o futuro | `test_dose_que_passou_continua_atrasada_ate_confirmar`, `test_dose_confirmada_hoje_fica_tomada`, `test_confirmacao_de_ontem_nao_vale_hoje`, `test_dose_futura_proxima_e_em_dia`, `test_status_do_medicamento_todas_tomadas`, `test_status_do_medicamento_prioriza_atrasado`, `test_status_do_medicamento_ignora_horario_invalido` |

---

## 4. Verificações executadas no pipeline de CI

| ID | Verificação | Ferramenta | Falha quando |
|---|---|---|---|
| CI-01 | Padrão de código | flake8 | Código fora do padrão PEP 8 |
| CI-02 | Segurança do código (SAST) | bandit | Padrão inseguro de severidade média ou alta |
| CI-03 | Dependências vulneráveis (SCA) | pip-audit | Biblioteca com vulnerabilidade conhecida |
| CI-04 | Smoke test do container | Docker + curl | A imagem não sobe ou o app / `/metrics` não respondem |

---

## 5. Cenários de teste manual (interface)

Executados na demonstração do app (Streamlit, http://localhost:8501):

| ID | Cenário | Passos | Resultado esperado |
|---|---|---|---|
| CM-01 | Cadastrar | Preencher nome, dosagem e horários e salvar | Remédio aparece na lista |
| CM-02 | Validação | Tentar salvar sem nome | Mensagem de erro, nada é salvo |
| CM-03 | Lembrete | Cadastrar remédio com horário que já passou | Status "atrasado" |
| CM-08 | Confirmar dose | Na lista, clicar em "✅ Tomei" na dose atrasada | Dose vira "Tomado" e o remédio fica verde; "Desfazer" volta |
| CM-04 | Busca | Digitar parte do nome | Lista filtrada |
| CM-05 | CEP | Buscar `01001-000` | Endereço exibido |
| CM-06 | CEP inválido | Buscar `123` | Mensagem de CEP inválido |
| CM-07 | Remover | Remover um remédio | Some da lista |

---

## 6. Resultados

| Indicador | Resultado |
|---|---|
| Testes automatizados | **77 de 77 aprovados** |
| Versões do Python | 3.10, 3.11 e 3.12 — todas aprovadas |
| Cobertura dos módulos principais | `cep.py` 100%, `models.py` 100%, `storage.py` 95%, `telemetry.py` 80%, `reminders.py` 75% |
| Cobertura total de `src/` | 62% (a interface de linha de comando `cli.py` não tem testes automatizados) |
| SAST (bandit) e SCA (pip-audit) | Sem problemas encontrados |
| Execuções no CI | https://github.com/JoaoGabrielAO/MedControl/actions |

---

## 7. Contribuição dos testes para a qualidade

- **Evitam regressões:** se uma mudança quebrar algo que funcionava, o CI falha antes do merge.
  Exemplo real: a busca por nome foi apagada por engano em um merge; o caso virou ponto de
  atenção e foi restaurado.
- **Protegem as regras de saúde:** o status "atrasado" é o que avisa o cuidador; os cenários
  CT-16 a CT-21 garantem que esse cálculo está certo, inclusive na virada do dia.
- **Garantem resiliência:** os cenários CT-25 a CT-27 provam que o app não trava se o ViaCEP
  falhar. O teste de timeout nasceu de uma simulação de incidente.
- **Protegem a privacidade:** CT-31 impede que dados de saúde vazem nos logs (LGPD).
- **Documentam o comportamento:** os nomes dos testes descrevem o que o sistema deve fazer.
- **Dão confiança para entregar:** a imagem Docker só é construída e publicada se todos os
  testes e verificações passarem.
