"""Non-destructive V38 database policy.

These classifications are used for the isolated branch and review report.  No
DROP/TRUNCATE operation is performed by this module.
"""

KEEP_TABLES = {
    "alembic_version", "ctrader_oauth_tokens", "flowsignal_users", "flowsignal_sessions",
    "flowsignal_owner_sessions", "runtime_settings", "strategy_setting_audit",
    "indicator_candles", "indicator_events", "indicator_event_lifecycle",
    "indicator_stream_state", "indicator_stream_generations", "indicator_stream_heads",
    "v3b_signal_transitions", "strategy_setup_lifecycle", "strategy_setup_generations",
    "trade_submission_attempts", "execution_protocol_state", "execution_risk_audits",
    "forex_execution_snapshots", "auto_trade_state_audit", "recovery_accounts",
    "recovery_attempts", "recovery_checkpoint_heads", "recovery_legacy_adoptions",
    "recovery_mutations", "fundamental_factor_inputs", "fundamental_insight_snapshots",
    "currency_strength_snapshots", "economic_events", "economic_event_observations",
    "economic_event_provider_links", "economic_event_disagreements", "economic_provider_fetches",
    "economic_backfill_jobs", "news_trading_mode_audit",
}

REVIEW_BEFORE_REMOVAL = {
    "saved_strategies": "Replace with one versioned personal strategy record after export and ledger reconciliation.",
    "strategy_studio_selection": "Strategy Studio ownership/activation state; remove only after personal strategy cutover.",
    "strategy_studio_live_state": "Legacy Studio live state; verify no open broker position references first.",
    "users": "Legacy file-auth compatibility table; currently empty but retain until old sessions are proven unused.",
    "flowsignal_email_verification_codes": "Public-registration workflow; remove after all personal auth tests pass.",
    "flowsignal_password_reset_codes": "Multi-user/password-reset workflow; replace with owner-only password rotation first.",
    "deriv_binary_demo_settings": "Retired Deriv integration; confirm no code/import references.",
    "deriv_v5_demo_executions": "Retired Deriv integration; confirm no recovery or audit references.",
    "broker_integration_test_submissions": "Test-only broker records; preserve in archive before removal.",
    "playing_with_neon": "Unrelated sample table; archive and remove only after repository-wide reference check.",
}

NEVER_DROP_IN_V38 = {
    "ctrader_oauth_tokens", "trade_submission_attempts", "execution_protocol_state",
    "execution_risk_audits", "recovery_accounts", "recovery_attempts",
    "recovery_checkpoint_heads", "recovery_legacy_adoptions", "recovery_mutations",
    "indicator_candles", "indicator_events", "indicator_event_lifecycle",
}

