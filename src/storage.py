"""Módulo de persistência de dados em arquivo JSON."""

import json
import os
from typing import List, Optional

from src.models import Medication
from src.telemetry import MEDICAMENTOS_CADASTRADOS, log_evento, medir_operacao

DEFAULT_DATA_FILE = "data/medications.json"


class MedicationStorage:
    """Gerencia o armazenamento e recuperação de medicamentos em JSON."""

    def __init__(self, filepath: str = DEFAULT_DATA_FILE):
        self.filepath = filepath
        self._ensure_data_dir()
        self._medications: List[Medication] = self._load()
        # Garante que o contador nunca volte atrás após remoções
        self._id_counter: int = max(
            (med.id for med in self._medications), default=0
        )
        self._atualizar_metrica_de_quantidade()

    def _atualizar_metrica_de_quantidade(self) -> None:
        """Atualiza o gauge do Prometheus com a quantidade de medicamentos."""
        MEDICAMENTOS_CADASTRADOS.set(len(self._medications))

    # ------------------------------------------------------------------
    # Persistência
    # ------------------------------------------------------------------

    def _ensure_data_dir(self) -> None:
        """Garante que o diretório de dados existe."""
        directory = os.path.dirname(self.filepath)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)

    def _load(self) -> List[Medication]:
        """Carrega os dados do arquivo JSON."""
        with medir_operacao("carregar_dados") as span:
            if not os.path.exists(self.filepath):
                span.set_attribute("medcontrol.arquivo_existe", False)
                return []
            with open(self.filepath, "r", encoding="utf-8") as f:
                try:
                    raw = json.load(f)
                    medicamentos = [Medication.from_dict(item) for item in raw]
                    span.set_attribute("medcontrol.quantidade", len(medicamentos))
                    return medicamentos
                except (json.JSONDecodeError, KeyError) as erro:
                    # Arquivo corrompido: o app continua, mas registramos o problema
                    log_evento("ERROR", "arquivo_de_dados_corrompido", erro=type(erro).__name__)
                    return []

    def _save(self) -> None:
        """Persiste os dados no arquivo JSON."""
        with medir_operacao("salvar_dados", quantidade=len(self._medications)):
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(
                    [med.to_dict() for med in self._medications],
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
        self._atualizar_metrica_de_quantidade()

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def _next_id(self) -> int:
        """Gera o próximo ID único, nunca reutilizando IDs de itens removidos."""
        self._id_counter += 1
        return self._id_counter

    def add(
        self,
        name: str,
        dosage: str,
        schedules: List[str],
        notes: str = "",
        para_que_serve: str = "",
        contraindicacoes: str = "",
    ) -> Medication:
        """Adiciona um novo medicamento."""
        with medir_operacao("cadastrar_medicamento") as span:
            med = self._add(name, dosage, schedules, notes, para_que_serve, contraindicacoes)
            # Só o ID vai para a telemetria; o nome do remédio é dado de saúde
            span.set_attribute("medcontrol.medicamento_id", med.id)
            span.set_attribute("medcontrol.quantidade_horarios", len(med.schedules))
            return med

    def _add(
        self,
        name: str,
        dosage: str,
        schedules: List[str],
        notes: str,
        para_que_serve: str,
        contraindicacoes: str,
    ) -> Medication:
        if not name or not name.strip():
            raise ValueError("O nome do medicamento não pode ser vazio.")
        if not dosage or not dosage.strip():
            raise ValueError("A dosagem não pode ser vazia.")
        if not schedules:
            raise ValueError("Informe ao menos um horário.")

        med = Medication(
            id=self._next_id(),
            name=name.strip(),
            dosage=dosage.strip(),
            schedules=[s.strip() for s in schedules if s.strip()],
            notes=notes.strip(),
            para_que_serve=para_que_serve.strip(),
            contraindicacoes=contraindicacoes.strip(),
        )
        self._medications.append(med)
        self._save()
        return med

    def list_all(self) -> List[Medication]:
        """Retorna todos os medicamentos cadastrados."""
        return list(self._medications)

    def get_by_id(self, medication_id: int) -> Optional[Medication]:
        """Busca um medicamento pelo ID."""
        for med in self._medications:
            if med.id == medication_id:
                return med
        return None

    def remove(self, medication_id: int) -> bool:
        """Remove um medicamento pelo ID. Retorna True se removido."""
        with medir_operacao("remover_medicamento", medicamento_id=medication_id) as span:
            original_count = len(self._medications)
            self._medications = [m for m in self._medications if m.id != medication_id]
            removido = len(self._medications) < original_count
            span.set_attribute("medcontrol.encontrado", removido)
            if removido:
                self._save()
            return removido

    def update_notes(self, medication_id: int, notes: str) -> bool:
        """Atualiza as observações de um medicamento."""
        with medir_operacao("atualizar_observacoes", medicamento_id=medication_id) as span:
            med = self.get_by_id(medication_id)
            span.set_attribute("medcontrol.encontrado", med is not None)
            if med is None:
                return False
            med.notes = notes.strip()
            self._save()
            return True

    def confirmar_dose(self, medication_id: int, horario: str, data: str) -> bool:
        """
        Registra que a dose de um horário foi tomada em uma data ("AAAA-MM-DD").

        Retorna False se o medicamento não existir.
        Levanta ValueError se o horário não for um dos horários do medicamento.
        """
        with medir_operacao("confirmar_dose", medicamento_id=medication_id) as span:
            med = self.get_by_id(medication_id)
            span.set_attribute("medcontrol.encontrado", med is not None)
            if med is None:
                return False
            horario = horario.strip()
            if horario not in med.schedules:
                raise ValueError("Esse horário não pertence ao medicamento.")
            registro = f"{data} {horario}"
            if registro not in med.doses_tomadas:
                med.doses_tomadas.append(registro)
                self._save()
            return True

    def desfazer_confirmacao(self, medication_id: int, horario: str, data: str) -> bool:
        """Desfaz a confirmação de uma dose (caso o usuário tenha clicado por engano)."""
        with medir_operacao("desfazer_confirmacao", medicamento_id=medication_id):
            med = self.get_by_id(medication_id)
            registro = f"{data} {horario.strip()}"
            if med is None or registro not in med.doses_tomadas:
                return False
            med.doses_tomadas.remove(registro)
            self._save()
            return True

    def count(self) -> int:
        """Retorna a quantidade de medicamentos cadastrados."""
        return len(self._medications)
