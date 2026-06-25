"""Testes do Feature Engineering."""
import pytest
from datetime import datetime
from src.models.request import ChangeRequestDomain
from src.ml.feature_engineering import FeatureEngineer, FEATURE_COLUMNS


def make_change(**kwargs) -> ChangeRequestDomain:
    defaults = dict(
        title="Test",
        change_type="deploy",
        environment="production",
        requester="user",
        service_name="svc",
        has_tests=True,
        has_rollback_plan=True,
        recent_incidents=2,
        deployment_frequency=5.0,
        last_failure_days=30,
        scheduled_at=datetime(2026, 6, 24, 10, 0),
    )
    defaults.update(kwargs)
    return ChangeRequestDomain(**defaults)


def test_transform_returns_all_columns():
    fe = FeatureEngineer()
    change = make_change()
    features = fe.transform(change)
    for col in FEATURE_COLUMNS:
        assert col in features, f"Feature '{col}' ausente"


def test_is_production_flag():
    fe = FeatureEngineer()
    prod = fe.transform(make_change(environment="production"))
    stg = fe.transform(make_change(environment="staging"))
    assert prod["is_production"] == 1
    assert stg["is_production"] == 0


def test_business_hours_flag():
    fe = FeatureEngineer()
    biz = fe.transform(make_change(scheduled_at=datetime(2026, 6, 24, 10, 0)))
    after = fe.transform(make_change(scheduled_at=datetime(2026, 6, 24, 19, 0)))
    assert biz["is_business_hours"] == 1
    assert after["is_business_hours"] == 0


def test_weekend_flag():
    fe = FeatureEngineer()
    saturday = datetime(2026, 6, 27, 10, 0)
    tuesday = datetime(2026, 6, 24, 10, 0)
    assert fe.transform(make_change(scheduled_at=saturday))["is_weekend"] == 1
    assert fe.transform(make_change(scheduled_at=tuesday))["is_weekend"] == 0


def test_incidents_capped_at_20():
    fe = FeatureEngineer()
    features = fe.transform(make_change(recent_incidents=99))
    assert features["recent_incidents"] == 20


def test_to_dataframe_shape():
    fe = FeatureEngineer()
    df = fe.to_dataframe(make_change())
    assert df.shape == (1, len(FEATURE_COLUMNS))
    assert list(df.columns) == FEATURE_COLUMNS
