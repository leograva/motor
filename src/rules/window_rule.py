"""Regra: janela de manutenção proibida."""
from datetime import datetime, time
from src.models.request import ChangeRequestDomain
from src.rules.base import BaseRule, RuleResult

# Horários bloqueados para produção: 18h-08h e fins de semana
BLOCKED_START = time(18, 0)
BLOCKED_END = time(8, 0)


class WindowRule(BaseRule):
    name = "window_rule"
    description = "Bloqueia mudanças fora da janela de manutenção permitida em produção"

    def evaluate(self, change: ChangeRequestDomain) -> RuleResult:
        if change.environment != "production":
            return RuleResult(rule_name=self.name, passed=True, reason="Não é produção — janela não aplicável")

        now = change.scheduled_at or datetime.utcnow()
        weekday = now.weekday()  # 0=Segunda, 5=Sábado, 6=Domingo
        current_time = now.time()

        if weekday in (5, 6):
            return RuleResult(
                rule_name=self.name,
                passed=False,
                reason=f"Mudanças em produção são proibidas nos fins de semana (dia {weekday})",
            )

        # Janela bloqueada: após 18h ou antes de 8h
        in_blocked_window = current_time >= BLOCKED_START or current_time < BLOCKED_END
        if in_blocked_window:
            return RuleResult(
                rule_name=self.name,
                passed=False,
                reason=f"Mudança agendada fora da janela permitida (08:00-18:00). Horário: {current_time}",
            )

        return RuleResult(rule_name=self.name, passed=True, reason="Dentro da janela de manutenção permitida")
