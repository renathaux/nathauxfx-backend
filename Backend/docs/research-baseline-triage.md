# Backend baseline failures: isolated evidence

All original28failures and the collection error were rerun individually, with
explicit local SQLite DATABASE_URL and no Neon access. **12pass individually,
16stillfail, one collection error.** Nothing was suppressed or asserted away.
Private full logs are outside the source tree; this table retains exact identities
and observed failure categories.

The research differential test `test_lab_math_remains_differentially_equal_to_production`
passes alone. Importing `api` before running it reproduces the consolidation
mismatch (`True != False`). The API installs process-global production/XAUUSD
and settings adapters; generic legacy math and patched production functions are
then compared in a contaminated interpreter. Nine settings tests and two
structure-floor tests also pass individually. A minimal local reproduction is:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=Backend python -c "import api,pytest; raise SystemExit(pytest.main(['Backend/tests/test_strategy_lab_hardening.py::test_lab_math_remains_differentially_equal_to_production','Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_get_returns_current_defaults_and_validation_metadata','-q']))"
```

That command reports2failures; running the parity test directly reports1pass.
No changes to live implementation or legacy test assertions were made.

| Exact test | Isolated outcome | Evidence |
|---|---|---|
| `Backend/tests/test_chart_closed_candle_fallback.py::test_panel_display_reader_prefers_memory_and_strips_forming_candle` | FAIL | E   sqlite3.OperationalError: no such table: indicator_stream_generations |
| `Backend/tests/test_chart_closed_candle_fallback.py::test_panel_display_reader_rechecks_freshness_after_forming_candle_removed` | FAIL | E   sqlite3.OperationalError: no such table: indicator_stream_generations |
| `Backend/tests/test_chart_closed_candle_fallback.py::test_panel_display_reader_never_uses_another_accounts_memory_frame` | FAIL | E   sqlite3.OperationalError: no such table: indicator_stream_generations |
| `Backend/tests/test_chart_closed_candle_fallback.py::test_panel_display_reader_rejects_health_from_previous_account` | FAIL | E   sqlite3.OperationalError: no such table: indicator_stream_generations |
| `Backend/tests/test_ctrader_candle_export.py::test_chart_history_is_two_month_bounded_closed_and_read_only` | FAIL | E   AttributeError: 'Query' object has no attribute 'tzinfo' |
| `Backend/tests/test_ctrader_candle_export.py::test_chart_history_ctrader_api_error_becomes_retryable_503` | FAIL | E   AttributeError: 'Query' object has no attribute 'tzinfo' |
| `Backend/tests/test_fundamental_engine_phase1.py::FundamentalApiTests::test_fundamentals_api` | FAIL | E   AssertionError: {'sym[173 chars]ed': True, 'message': 'Fundamental coverage is[159 chars]True} != {'sym[173 chars]ed': False}, 'data_quality': {'status': 'INSUF[29 chars]True} |
| `Backend/tests/test_fundamental_insight_reliability.py::FundamentalInsightReliabilityTests::test_eurusd_xauusd_route_isolation` | FAIL | E   AssertionError: {'symbol': 'EURUSD', 'trading_guidance': {'execution_connect[137 chars]s.'}} != {'symbol': 'EURUSD'} |
| `Backend/tests/test_fundamental_insight_reliability.py::FundamentalInsightReliabilityTests::test_route_disables_snapshot_writes` | FAIL | E   AssertionError: {'sym[28 chars] True, 'trading_guidance': {'execution_connect[137 chars]s.'}} != {'sym[28 chars] True} |
| `Backend/tests/test_simple_account_switch.py::test_actual_position_sync_a_b_a_preserves_frozen_management[same_worker]` | FAIL | E   AssertionError: assert {'ok': True, 'symbol': 'EURUSD', 'side': 'BUY', 'action': 'BUY', ...} is None |
| `Backend/tests/test_simple_account_switch.py::test_actual_position_sync_a_b_a_preserves_frozen_management[other_worker]` | FAIL | E   AssertionError: assert {'ok': True, 'symbol': 'EURUSD', 'side': 'BUY', 'action': 'BUY', ...} is None |
| `Backend/tests/test_strategy_lab_hardening.py::test_lab_math_remains_differentially_equal_to_production` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_cross_field_and_unknown_setting_validation` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_fixed_rule_rows_are_ignored_and_cannot_be_saved` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_get_returns_current_defaults_and_validation_metadata` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_history_is_newest_first_bounded_and_read_only` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_invalid_update_is_rejected_without_partial_write` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_legacy_bos_floor_row_is_read_without_losing_saved_value` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_partial_update_validates_against_saved_configuration` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_reset_requires_confirmation_and_restores_defaults` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_valid_update_is_durable_and_preserves_unspecified_values` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_strategy_settings_wiring.py::StrategySettingsExecutionCacheTests::test_cache_avoids_cycle_reads_and_save_reset_refresh_it` | FAIL | E   services.active_strategy_config_service.ActiveStrategyConfigError: unknown active strategy setting(s): minimum_rr |
| `Backend/tests/test_strategy_settings_wiring.py::StrategySettingsExecutionCacheTests::test_concurrent_cache_miss_cannot_overwrite_completed_save` | FAIL | E   services.active_strategy_config_service.ActiveStrategyConfigError: unknown active strategy setting(s): minimum_rr |
| `Backend/tests/test_strategy_settings_wiring.py::StrategySettingsStructureWiringTests::test_buy_sell_and_choch_use_the_same_configured_floor` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_strategy_settings_wiring.py::StrategySettingsStructureWiringTests::test_stricter_floor_blocks_weak_close_and_wick_only_remains_rejected` | PASS | Passes in fresh interpreter |
| `Backend/tests/test_v3b_snapshot_restore.py::test_empty_worker_without_exact_snapshot_mirrors_position_without_legacy_management` | FAIL | E   TypeError: 'NoneType' object is not subscriptable |
| `Backend/tests/test_v3b_snapshot_restore.py::test_empty_worker_paused_position_wick_reaches_protection_only` | FAIL | E   TypeError: 'NoneType' object is not subscriptable |
| `Backend/tests/test_xauusd_fundamental_engine_phase1.py::GoldInsightApiTests::test_route_supports_xauusd_and_preserves_eurusd_path` | FAIL | E   AssertionError: {'sym[28 chars] True, 'trading_guidance': {'execution_connect[137 chars]s.'}} != {'sym[28 chars] True} |
| `Backend/tests/test_multi_user_auth.py` | COLLECTION ERROR | E   ModuleNotFoundError: No module named 'services.deriv_user_connection_store' |

The16persistent failures comprise four missing-local-schema failures, two direct
FastAPI-handler Query-default failures, four changed fundamental-response
contracts, four live account/snapshot behavior failures, and two settings-cache
compatibility failures (`minimum_rr` is no longer an active editable field).
The collection error references absent `services.deriv_user_connection_store`.
These existing application/live issues remain blockers to full application
certification; they do not justify changing live code in this research scope.
