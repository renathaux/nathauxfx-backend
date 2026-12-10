import pytest
from fastapi import HTTPException


def test_account_switch_revokes_authority_and_disables_auto(monkeypatch):
    import api
    import ctrader_connector
    import personal_edition.routes as routes

    class Runtime:
        can_execute = True
        reason = None

        def revoke_entries(self, *, reason=None):
            self.can_execute = False
            self.reason = reason

    runtime = Runtime()
    state = {"id": "old", "env": "demo"}
    calls = []
    monkeypatch.setattr(routes, "require_owner", lambda request, csrf=False: None)
    monkeypatch.setattr(routes, "_personal_recovery_runtime", lambda: runtime)
    monkeypatch.setattr(ctrader_connector, "get_active_ctrader_account_id", lambda: state["id"])
    monkeypatch.setattr(ctrader_connector, "get_active_ctrader_account_env", lambda: state["env"])

    def switch(account_id, confirmed=False):
        state.update(id=str(account_id), env="live")
        return {"ok": True, "live_account": {"account_id": str(account_id), "mode": "live"}}

    monkeypatch.setattr(api, "switch_ctrader_account_with_studio_management", switch)
    monkeypatch.setattr(api, "live_auto_toggle", lambda payload: calls.append(payload) or {"enabled": False})
    result = routes.personal_select_account({"account_id": "new"}, object())
    assert result["auto_enabled"] is False
    assert calls and calls[0]["enabled"] is False
    assert runtime.can_execute is False
    assert runtime.reason == "ACCOUNT_SELECTION_CHANGED"


def test_live_auto_requires_explicit_owner_confirmation(monkeypatch):
    import personal_edition.routes as routes

    class Runtime:
        can_execute = True

    monkeypatch.setattr(routes, "require_owner", lambda request, csrf=False: None)
    monkeypatch.setattr(routes, "_personal_recovery_runtime", lambda: Runtime())
    with pytest.raises(HTTPException) as error:
        routes.personal_live_auto({"enabled": True}, object())
    assert error.value.detail == "PERSONAL_OWNER_AUTHORIZATION_REQUIRED"
