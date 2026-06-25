"""Regra: plano de rollback obrigatório em produção."""
from src.models.request import ChangeRequestDomain
from src.rules.base import BaseRule, RuleResult


class RollbackRule(BaseRule):
    name = "rollback_rule"
    description = "Exige plano de rollback documentado para mudanças em produção"

    def evaluate(self, change: ChangeRequestDomain) -> RuleResult:
        if change.environment != "production":
            return RuleResult(rule_name=self.name, passed=True, reason="Não é produção — rollback não obrigatório")

        if not change.has_rollback_plan:
            return RuleResult(
                rule_name=self.name,
                passed=False,
                reason="Mudanças em produção exigem plano de rollback documentado",
            )

        return RuleResult(rule_name=self.name, passed=True, reason="Plano de rollback presente")
