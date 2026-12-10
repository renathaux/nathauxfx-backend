import os

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from live_integrity.schema import normalize_definition
from personal_edition import strategy
from personal_edition import schema_policy


def test_strategy_definition_is_valid_and_single_versioned_contract():
    normalized = normalize_definition(strategy.strategy_definition())
    assert normalized["symbols"] == ["EURUSD", "XAUUSD"]
    assert normalized["risk"]["value"] == 1.0
    assert normalized["risk"]["max_concurrent_positions"] == 1
    assert strategy.source_hash() == strategy.source_hash()
    descriptor = strategy.descriptor()
    assert descriptor["strategy_id"] == "nathauxfx-personal-v1"
    assert descriptor["creation_api"] is False
    assert descriptor["clone_api"] is False
    assert descriptor["delete_api"] is False


def test_schema_policy_never_drops_execution_or_market_history():
    assert schema_policy.NEVER_DROP_IN_V38 <= schema_policy.KEEP_TABLES
    assert "saved_strategies" in schema_policy.REVIEW_BEFORE_REMOVAL
    assert "indicator_candles" not in schema_policy.REVIEW_BEFORE_REMOVAL


def test_personal_bootstrap_prunes_legacy_surface(monkeypatch):
    import personal_edition.bootstrap as bootstrap

    legacy = FastAPI()

    @legacy.get("/")
    def legacy_home():
        return {"legacy": True}

    @legacy.post("/signup")
    def legacy_signup():
        return {"legacy": True}

    @legacy.post("/auth/signup")
    def legacy_auth_signup():
        return {"legacy": True}

    @legacy.post("/auth/login")
    def legacy_login():
        return {"legacy": True}

    @legacy.get("/strategies")
    def legacy_strategies():
        return {"legacy": True}

    monkeypatch.setattr(bootstrap, "create_legacy_app", lambda: legacy)
    monkeypatch.setattr(bootstrap, "_app", None)
    monkeypatch.setenv("PERSONAL_OWNER_EMAIL", "owner@example.com")
    app = bootstrap.create_app()
    paths = [route.path for route in app.routes if getattr(route, "path", None)]

    assert "/signup" not in paths
    assert "/auth/signup" not in paths
    assert "/strategies" not in paths
    assert paths.count("/auth/login") == 1
    assert "/personal/health" in paths

    response = TestClient(app).get("/personal/health")
    assert response.status_code == 200
    assert response.json()["personal_edition"] is True

