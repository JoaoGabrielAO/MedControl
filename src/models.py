"""Modelos de dados da aplicação MedControl."""

from dataclasses import dataclass, field
from typing import List


@dataclass
class Medication:
    """Representa um medicamento cadastrado."""

    id: int
    name: str
    dosage: str
    schedules: List[str]
    notes: str = ""
    para_que_serve: str = ""
    contraindicacoes: str = ""
    # Doses confirmadas, no formato "AAAA-MM-DD HH:MM" (data + horário da dose)
    doses_tomadas: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Converte o medicamento para dicionário (serialização JSON)."""
        return {
            "id": self.id,
            "name": self.name,
            "dosage": self.dosage,
            "schedules": self.schedules,
            "notes": self.notes,
            "para_que_serve": self.para_que_serve,
            "contraindicacoes": self.contraindicacoes,
            "doses_tomadas": self.doses_tomadas,
        }

    @staticmethod
    def from_dict(data: dict) -> "Medication":
        """Cria um objeto Medication a partir de um dicionário."""
        return Medication(
            id=data["id"],
            name=data["name"],
            dosage=data["dosage"],
            schedules=data["schedules"],
            notes=data.get("notes", ""),
            para_que_serve=data.get("para_que_serve", ""),
            contraindicacoes=data.get("contraindicacoes", ""),
            doses_tomadas=data.get("doses_tomadas", []),
        )
