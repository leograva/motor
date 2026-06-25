"""Regra: testes automatizados obrigatórios para deploy/hotfix."""
from src.models.request import ChangeRequestDomain
from src.rules.base import BaseRule, RuleResult

REQUIRES_TESTS = {"deploy", "hotfix"}


class TestingRule(BaseRule):
    name = "testing_rule"
    description = "Exige testes automatizados para deploys e hotfixes"

    def evaluate(self, change: ChangeRequestDomain) -> RuleResult:
        if change.change_type not in REQUIRES_TESTS:
            return RuleResult(
                rule_name=self.name,
                passed=True,
                reason=f"Tipo '{change.change_type}' não exige testes automatizados",
            )

        if not change.has_tests:
            return RuleResult(
                rule_name=self.name,
                passed=False,
                reason=f"Tipo '{change.change_type}' requer cobertura de testes automatizados",
            )

        return RuleResult(rule_name=self.name, passed=True, reason="Testes automatizados confirmados")
