-- V38.1 guarded cleanup proposal; NOT registered with Alembic and NOT run.
-- Execute only on an archived, isolated copy after preflight reports zero rows.
BEGIN;
DO $$
DECLARE
  confirmation text := current_setting('nathauxfx.personal_cleanup_confirmation', true);
  table_name text;
  row_count bigint;
BEGIN
  IF confirmation IS DISTINCT FROM 'I_UNDERSTAND_V38_1_DATA_REMOVAL' THEN
    RAISE EXCEPTION 'PERSONAL_CLEANUP_CONFIRMATION_REQUIRED';
  END IF;
  FOREACH table_name IN ARRAY ARRAY[
    'flowsignal_email_verification_codes', 'flowsignal_password_reset_codes',
    'users', 'deriv_binary_demo_settings', 'deriv_v5_demo_executions',
    'broker_integration_test_submissions', 'playing_with_neon'
  ] LOOP
    IF to_regclass('public.' || table_name) IS NOT NULL THEN
      EXECUTE format('SELECT count(*) FROM public.%I', table_name) INTO row_count;
      IF row_count <> 0 THEN
        RAISE EXCEPTION 'PERSONAL_CLEANUP_TABLE_NOT_EMPTY: % (% rows)', table_name, row_count;
      END IF;
    END IF;
  END LOOP;
END $$;
DROP TABLE IF EXISTS flowsignal_email_verification_codes;
DROP TABLE IF EXISTS flowsignal_password_reset_codes;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS deriv_binary_demo_settings;
DROP TABLE IF EXISTS deriv_v5_demo_executions;
DROP TABLE IF EXISTS broker_integration_test_submissions;
DROP TABLE IF EXISTS playing_with_neon;
COMMIT;
