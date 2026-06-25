"""Contrato base do Rules Engine — plugável e extensível."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from src.models.request import ChangeRequestDomain


@dataclass
class RuleResult:
    rule_name: str
    passed: bool
    reason: str


class BaseRule(ABC):
    name: str
    description: str

    @abstractmethod
    def evaluate(self, change: ChangeRequestDomain) -> RuleResult:
        """Avalia a regra e retorna o resultado."""
        ...
