"""Rules Engine — orquestra todas as regras plugáveis."""
from dataclasses import dataclass
from typing import List
from src.models.request import ChangeRequestDomain
from src.rules.base import BaseRule, RuleResult
from src.rules.production_rule import ProductionRule
from src.rules.testing_rule import TestingRule
from src.rules.rollback_rule import RollbackRule
from src.rules.window_rule import WindowRule
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class EngineResult:
    passed: bool
    details: List[RuleResult]


def _default_rules() -> List[BaseRule]:
    """Retorna a lista padrão de regras. Adicione novas regras aqui."""
    return [
        ProductionRule(),
        TestingRule(),
        RollbackRule(),
        WindowRule(),
    ]


class RulesEngine:
    """
    Motor de regras plugável.
    Novas regras são adicionadas criando uma classe que herda de BaseRule
    e registrando em _default_rules().
    """

    def __init__(self, rules: List[BaseRule] | None = None):
        self.rules = rules or _default_rules()

    def evaluate(self, change: ChangeRequestDomain) -> EngineResult:
        results: List[RuleResult] = []

        for rule in self.rules:
            result = rule.evaluate(change)
            logger.info(
                "rule_evaluated",
                rule=rule.name,
                passed=result.passed,
                reason=result.reason,
            )
            results.append(result)

        overall_passed = all(r.passed for r in results)
        return EngineResult(passed=overall_passed, details=results)
