import streamlit as st
import sys
import os

sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from src.storage import MedicationStorage  # noqa: E402
from src.cep import (  # noqa: E402
    CepInvalidoError,
    CepNaoEncontradoError,
    ViaCepIndisponivelError,
    buscar_endereco,
)
from src.telemetry import (  # noqa: E402
    MEDICAMENTOS_ATRASADOS,
    iniciar_servidor_de_metricas,
    log_evento,
)
from src.reminders import (  # noqa: E402
    data_de_hoje,
    verificar_status_da_dose,
    verificar_status_do_medicamento,
    pegar_emoji_do_status,
    pegar_texto_do_status,
)

st.set_page_config(page_title="MedControl 💊", layout="centered")

# Observabilidade: expõe /metrics na porta 8000 para o Prometheus (só sobe uma vez)
iniciar_servidor_de_metricas()

storage = MedicationStorage()

# Atualiza a métrica de doses atrasadas (usada no alerta do Prometheus/Grafana)
MEDICAMENTOS_ATRASADOS.set(
    sum(1 for m in storage.list_all() if verificar_status_do_medicamento(m.schedules, m.doses_tomadas) == "atrasado")
)

st.title("💊 MedControl")
st.markdown("---")


menu = st.sidebar.selectbox("O que deseja fazer?", ["Listar Medicamentos", "Cadastrar Novo", "Remover", "Buscar Farmácia (CEP)"])

if menu == "Listar Medicamentos":
    st.header("📋 Lista de Remédios")
    medicamentos = storage.list_all()

    # Campo de busca: o usuário digita um texto e a gente filtra pelo nome
    texto_busca = st.text_input("🔎 Buscar medicamento pelo nome")

    if texto_busca:
        # Deixamos tudo em minúsculo para a busca não diferenciar maiúsculas de minúsculas
        texto_busca_minusculo = texto_busca.strip().lower()

        medicamentos_filtrados = []
        for med in medicamentos:
            if texto_busca_minusculo in med.name.lower():
                medicamentos_filtrados.append(med)

        medicamentos = medicamentos_filtrados

    if not medicamentos:
        if texto_busca:
            st.info("Nenhum medicamento encontrado com esse nome.")
        else:
            st.info("Nenhum medicamento cadastrado ainda.")
    else:
        # Contamos quantos remédios estão atrasados ou próximos
        quantidade_atrasados = 0
        quantidade_proximos = 0

        for med in medicamentos:
            status_do_medicamento = verificar_status_do_medicamento(med.schedules, med.doses_tomadas)
            if status_do_medicamento == "atrasado":
                quantidade_atrasados = quantidade_atrasados + 1
            elif status_do_medicamento == "proximo":
                quantidade_proximos = quantidade_proximos + 1

        if quantidade_atrasados > 0:
            st.error(f"🔴 {quantidade_atrasados} medicamento(s) com horário atrasado!")

        if quantidade_proximos > 0:
            st.warning(f"🟡 {quantidade_proximos} medicamento(s) com horário próximo (próximos 30 min).")

        # Agora mostramos cada medicamento com seu status individual
        for med in medicamentos:
            status_do_medicamento = verificar_status_do_medicamento(med.schedules, med.doses_tomadas)
            emoji = pegar_emoji_do_status(status_do_medicamento)
            texto_status = pegar_texto_do_status(status_do_medicamento)

            with st.expander(f"{emoji} {med.name} - {med.dosage}"):
                st.write(f"**Status:** {emoji} {texto_status}")

                # Doses de hoje: cada horário com seu status e o botão "Tomei"
                st.write("**Doses de hoje:**")
                hoje = data_de_hoje()
                for horario in med.schedules:
                    status_da_dose = verificar_status_da_dose(horario, med.doses_tomadas)
                    coluna_texto, coluna_botao = st.columns([3, 1])
                    coluna_texto.write(
                        f"{pegar_emoji_do_status(status_da_dose)} {horario} — {pegar_texto_do_status(status_da_dose)}"
                    )
                    if status_da_dose == "tomado":
                        if coluna_botao.button("Desfazer", key=f"desfazer_{med.id}_{horario}"):
                            storage.desfazer_confirmacao(med.id, horario, hoje)
                            st.rerun()
                    elif status_da_dose is not None:
                        if coluna_botao.button("✅ Tomei", key=f"tomei_{med.id}_{horario}"):
                            storage.confirmar_dose(med.id, horario, hoje)
                            st.rerun()

                st.write(f"**Observações:** {med.notes if med.notes else 'Sem observações.'}")

                if med.para_que_serve:
                    st.write(f"**Para que serve:** {med.para_que_serve}")

                if med.contraindicacoes:
                    st.write(f"**Contraindicações:** {med.contraindicacoes}")

                st.caption(f"ID: {med.id}")

elif menu == "Cadastrar Novo":
    st.header("📝 Novo Cadastro")
    
    with st.form("form_cadastro"):
        nome = st.text_input("Nome do Medicamento")
        dosagem = st.text_input("Dosagem (ex: 50mg, 1 comprimido)")
        horarios = st.text_input("Horários (separe por vírgula, ex: 08:00, 20:00)")
        notas = st.text_area("Observações Adicionais")
        para_que_serve = st.text_area("Para que serve (opcional)")
        contraindicacoes = st.text_area("Contraindicações (opcional)")

        enviado = st.form_submit_button("Salvar Medicamento")

        if enviado:
            if nome and dosagem and horarios:
                lista_horarios = [h.strip() for h in horarios.split(",")]
                try:
                    storage.add(
                        nome,
                        dosagem,
                        lista_horarios,
                        notas,
                        para_que_serve,
                        contraindicacoes,
                    )
                    st.success(f"✅ {nome} cadastrado com sucesso!")
                except ValueError as e:
                    st.error(f"Dados inválidos: {e}")
                except Exception:
                    st.error("Erro inesperado ao salvar. A equipe foi notificada pelos logs.")
            else:
                log_evento("WARNING", "cadastro_incompleto")
                st.error("Por favor, preencha o nome, dosagem e pelo menos um horário.")

elif menu == "Remover":
    st.header("🗑️ Remover Medicamento")
    medicamentos = storage.list_all()
    
    if medicamentos:
        opcoes = {f"{m.id} - {m.name}": m.id for m in medicamentos}
        escolha = st.selectbox("Selecione o medicamento para remover", list(opcoes.keys()))
        
        if st.button("Confirmar Exclusão", type="primary"):
            if storage.remove(opcoes[escolha]):
                st.success("Medicamento removido!")
                st.rerun()
    else:
        st.info("Nada para remover.")


elif menu == "Buscar Farmácia (CEP)":
    st.header("📍 Encontrar Farmácia")
    st.write("Digite o CEP para encontrar o endereço da farmácia de confiança.")
    
    cep_input = st.text_input("Digite o CEP (apenas números):", max_chars=8)
    
    if st.button("Buscar Endereço"):
        try:
            endereco = buscar_endereco(cep_input)
            st.success(f"**Endereço encontrado:** {endereco}")
        except CepInvalidoError as erro:
            st.warning(str(erro))
        except CepNaoEncontradoError as erro:
            st.error(str(erro))
        except ViaCepIndisponivelError as erro:
            st.error(f"{erro} Verifique sua internet e tente novamente.")
