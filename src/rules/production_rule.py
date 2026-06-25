"""Regra: limites de incidentes recentes em produção."""
from src.models.request import ChangeRequestDomain
from src.rules.base import BaseRule, RuleResult

MAX_RECENT_INCIDENTS = 3


class ProductionRule(BaseRule):
    name = "production_rule"
    description = "Bloqueia mudanças em produção quando há muitos incidentes recentes"

    def evaluate(self, change: ChangeRequestDomain) -> RuleResult:
        if change.environment != "production":
            return RuleResult(rule_name=self.name, passed=True, reason="Não é produção")

        if change.recent_incidents > MAX_RECENT_INCIDENTS:
            return RuleResult(
                rule_name=self.name,
                passed=False,
                reason=(
                    f"Serviço possui {change.recent_incidents} incidentes recentes "
                    f"(limite: {MAX_RECENT_INCIDENTS}). Estabilize antes de prosseguir."
                ),
            )

        return RuleResult(
            rule_name=self.name,
            passed=True,
            reason=f"Incidentes recentes ({change.recent_incidents}) dentro do limite aceitável",
        )
