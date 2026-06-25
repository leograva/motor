"""Testes unitários do Rules Engine."""
import pytest
from datetime import datetime
from src.models.request import ChangeRequestDomain
from src.rules.engine import RulesEngine
from src.rules.production_rule import ProductionRule
from src.rules.testing_rule import TestingRule
from src.rules.rollback_rule import RollbackRule
from src.rules.window_rule import WindowRule


def make_change(**kwargs) -> ChangeRequestDomain:
    defaults = dict(
        title="Deploy v1.0",
        change_type="deploy",
        environment="staging",
        requester="user",
        service_name="svc",
        has_tests=True,
        has_rollback_plan=True,
        recent_incidents=0,
        scheduled_at=datetime(2026, 6, 24, 10, 0),  # terça-feira 10h
    )
    defaults.update(kwargs)
    return ChangeRequestDomain(**defaults)


# --- ProductionRule ---

def test_production_rule_passes_for_staging():
    rule = ProductionRule()
    result = rule.evaluate(make_change(environment="staging"))
    assert result.passed


def test_production_rule_passes_low_incidents():
    rule = ProductionRule()
    result = rule.evaluate(make_change(environment="production", recent_incidents=2))
    assert result.passed


def test_production_rule_fails_high_incidents():
    rule = ProductionRule()
    result = rule.evaluate(make_change(environment="production", recent_incidents=5))
    assert not result.passed


# --- TestingRule ---

def test_testing_rule_passes_with_tests():
    rule = TestingRule()
    result = rule.evaluate(make_change(change_type="deploy", has_tests=True))
    assert result.passed


def test_testing_rule_fails_without_tests():
    rule = TestingRule()
    result = rule.evaluate(make_change(change_type="deploy", has_tests=False))
    assert not result.passed


def test_testing_rule_passes_for_config():
    rule = TestingRule()
    result = rule.evaluate(make_change(change_type="config", has_tests=False))
    assert result.passed


# --- RollbackRule ---

def test_rollback_rule_fails_production_no_plan():
    rule = RollbackRule()
    result = rule.evaluate(make_change(environment="production", has_rollback_plan=False))
    assert not result.passed


def test_rollback_rule_passes_staging_no_plan():
    rule = RollbackRule()
    result = rule.evaluate(make_change(environment="staging", has_rollback_plan=False))
    assert result.passed


# --- WindowRule ---

def test_window_rule_blocks_weekend():
    rule = WindowRule()
    # Sábado
    saturday = datetime(2026, 6, 27, 10, 0)
    result = rule.evaluate(make_change(environment="production", scheduled_at=saturday))
    assert not result.passed


def test_window_rule_blocks_after_hours():
    rule = WindowRule()
    after_hours = datetime(2026, 6, 24, 19, 0)
    result = rule.evaluate(make_change(environment="production", scheduled_at=after_hours))
    assert not result.passed


def test_window_rule_passes_business_hours():
    rule = WindowRule()
    business = datetime(2026, 6, 24, 10, 0)
    result = rule.evaluate(make_change(environment="production", scheduled_at=business))
    assert result.passed


# --- Engine completo ---

def test_engine_all_pass():
    engine = RulesEngine()
    change = make_change(
        environment="production",
        has_tests=True,
        has_rollback_plan=True,
        recent_incidents=0,
        scheduled_at=datetime(2026, 6, 24, 10, 0),
    )
    result = engine.evaluate(change)
    assert result.passed


def test_engine_fails_when_any_rule_fails():
    engine = RulesEngine()
    change = make_change(
        environment="production",
        has_tests=False,  # falha no TestingRule
        has_rollback_plan=True,
        recent_incidents=0,
    )
    result = engine.evaluate(change)
    assert not result.passed
    assert any(not r.passed for r in result.details)
