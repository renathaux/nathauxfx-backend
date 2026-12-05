# Historical numerical integrity, phase 2

## Reporting repair

`simulation_metrics` computes maximum percentage drawdown against the running
peak **at each drawdown**, independently of maximum dollar drawdown. Equity
100 → 80 → 200 now reports 20% (formerly 10%). Adding a later drop to 170 leaves
maximum percentage drawdown at 20%, while maximum dollar drawdown becomes 30.
This corrects reporting; it does not change signals, orders, or strategy rules.

## Explicit historical execution version

`POST /strategy-simulator/run` accepts `execution_model: "integrity_v2"` for
client-supplied static candles, in either synchronous FAST or REPLAY mode.
Omit the option or use `"legacy"` to preserve existing execution semantics.
The underlying `run_simulation(..., execution_model="integrity_v2")` and
`resolve_virtual_trade(..., execution_model="integrity_v2")` are also available.
The selected version appears in `execution_options` and `continuation`.
Resumed requests must explicitly use the same version; older continuation
payloads without a version count as legacy. Mixing versions fails with 409.

The background `/fast-jobs` API explicitly rejects `integrity_v2` with 400 and
`FAST_JOB_EXECUTION_MODEL_UNSUPPORTED_USE_STATIC_RUN`. Its existing workers,
caches, saved results and live consumers retain their established semantics.
No live evaluator, strategy definition, activation or broker mutation changed.

The v2 OHLC model observes the opening quote before the candle extrema:

- A gap through an existing stop fills at the open. BUY entry 100, SL 90,
  next open 80 resolves at -2R; SELL entry 100, SL 110, open 120 also gives -2R.
- A target already executable at the open fills at its limit price, without
  assuming favorable gap improvement. This event precedes a later stop touch.
- Existing protected stops retain already realized partial proceeds; gap loss
  applies only to the remaining fraction.
- TP1 executable at the open activates fixed protection before later extrema.
  A 100% TP1 exit reports TP1's price even when the open also passes TP2.
- If TP1 and newly activated fixed protection can both occur intrabar, their
  reversal order is unknown and the result is excluded as AMBIGUOUS_INTRABAR.
  The original simulator retains its previous treatment of this case.

Opening TP1 application assumes fills at configured levels; fees, spreads,
slippage beyond stop gaps, liquidity and tick order remain unmodeled. This is
an auditable historical model, not an assertion of broker execution precision.

## Isolated cTrader wire decoder

`services.ctrader_historical_decoder.decode_historical_trendbars(raw, digits=...)`
is a pure, explicitly invoked research/fixture API. It uses the cTrader wire
scale of 100000 for low and delta prices, then rounds to symbol digits using
decimal ROUND_HALF_UP. For example raw low 195012345 at two digits becomes
1950.12, and low 110000 at four digits becomes 1.1000 numerically.
It requires nonnegative integer wire fields, valid OHLC ordering, unique UTC
minute timestamps and nonnegative volume; invalid input rejects the batch.

No automatic ingestion wiring was made: `fetch_ctrader_historical_candles` is
also called by `indicator_stream_account_scope`, so the historical name does
not prove isolation from live consumers. The existing shared
`normalize_ctrader_candles`, including its original gold heuristic, is unchanged.
Do not use this patch to silently reinterpret existing live market data.

## Verification and limitations

Tests first reproduced the drawdown bug and missing versioned contracts.
The new tests cover BUY/SELL stop and target gaps, protected stops, intrabar
ambiguity, TP1 chronology, rounding and malformed raw rows. Route integration
uses real static aggregation and the real simulator/resolver with a supplied
virtual continuation; only authentication/account context is substituted.
No broker data, Neon connection or paid infrastructure is needed for these tests.

Run scoped verification from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=Backend .venv312/bin/python -m pytest Backend/tests/test_integrity_phase2.py Backend/tests/test_strategy_simulator.py Backend/tests/test_strategy_simulator_routes.py Backend/tests/test_strategy_fast_results.py Backend/tests/test_strategy_fast_aggregation.py -q
```

Full suite command:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=Backend .venv312/bin/python -m pytest Backend/tests -q --continue-on-collection-errors
```

Python 3.12.14 and locally installed Backend requirements plus pytest/httpx were
used. System Python 3.9 cannot evaluate some existing type annotations.
The unmodified baseline has 28 failures, 1261 passes, one skip and one collection
error (`test_multi_user_auth.py`: missing `services.deriv_user_connection_store`).
These baseline failures must be considered separately from the scoped repair;
they are not evidence that the complete application is ready to deploy.

Baseline failing test names:

- `Backend/tests/test_chart_closed_candle_fallback.py::test_panel_display_reader_prefers_memory_and_strips_forming_candle`
- `Backend/tests/test_chart_closed_candle_fallback.py::test_panel_display_reader_rechecks_freshness_after_forming_candle_removed`
- `Backend/tests/test_chart_closed_candle_fallback.py::test_panel_display_reader_never_uses_another_accounts_memory_frame`
- `Backend/tests/test_chart_closed_candle_fallback.py::test_panel_display_reader_rejects_health_from_previous_account`
- `Backend/tests/test_ctrader_candle_export.py::test_chart_history_is_two_month_bounded_closed_and_read_only`
- `Backend/tests/test_ctrader_candle_export.py::test_chart_history_ctrader_api_error_becomes_retryable_503`
- `Backend/tests/test_fundamental_engine_phase1.py::FundamentalApiTests::test_fundamentals_api`
- `Backend/tests/test_fundamental_insight_reliability.py::FundamentalInsightReliabilityTests::test_eurusd_xauusd_route_isolation`
- `Backend/tests/test_fundamental_insight_reliability.py::FundamentalInsightReliabilityTests::test_route_disables_snapshot_writes`
- `Backend/tests/test_simple_account_switch.py::test_actual_position_sync_a_b_a_preserves_frozen_management[same_worker]`
- `Backend/tests/test_simple_account_switch.py::test_actual_position_sync_a_b_a_preserves_frozen_management[other_worker]`
- `Backend/tests/test_strategy_lab_hardening.py::test_lab_math_remains_differentially_equal_to_production`
- `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_cross_field_and_unknown_setting_validation`
- `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_fixed_rule_rows_are_ignored_and_cannot_be_saved`
- `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_get_returns_current_defaults_and_validation_metadata`
- `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_history_is_newest_first_bounded_and_read_only`
- `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_invalid_update_is_rejected_without_partial_write`
- `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_legacy_bos_floor_row_is_read_without_losing_saved_value`
- `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_partial_update_validates_against_saved_configuration`
- `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_reset_requires_confirmation_and_restores_defaults`
- `Backend/tests/test_strategy_settings.py::StrategySettingsTests::test_valid_update_is_durable_and_preserves_unspecified_values`
- `Backend/tests/test_strategy_settings_wiring.py::StrategySettingsExecutionCacheTests::test_cache_avoids_cycle_reads_and_save_reset_refresh_it`
- `Backend/tests/test_strategy_settings_wiring.py::StrategySettingsExecutionCacheTests::test_concurrent_cache_miss_cannot_overwrite_completed_save`
- `Backend/tests/test_strategy_settings_wiring.py::StrategySettingsStructureWiringTests::test_buy_sell_and_choch_use_the_same_configured_floor`
- `Backend/tests/test_strategy_settings_wiring.py::StrategySettingsStructureWiringTests::test_stricter_floor_blocks_weak_close_and_wick_only_remains_rejected`
- `Backend/tests/test_v3b_snapshot_restore.py::test_empty_worker_without_exact_snapshot_mirrors_position_without_legacy_management`
- `Backend/tests/test_v3b_snapshot_restore.py::test_empty_worker_paused_position_wick_reaches_protection_only`
- `Backend/tests/test_xauusd_fundamental_engine_phase1.py::GoldInsightApiTests::test_route_supports_xauusd_and_preserves_eurusd_path`
- `Backend/tests/test_multi_user_auth.py`

Final scoped result: **116 passed**. Final full result: **1286 passed, 28 failed,
1 skipped, 1 collection error**, plus 47 passed subtests. Comparing exact failed
and errored test names against the unmodified baseline found **zero new failures**
and zero removed baseline failures. Full-suite failures remain unresolved and
are listed above. No deployment or push was performed by this change.
