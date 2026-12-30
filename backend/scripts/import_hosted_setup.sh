#!/bin/bash
# Copies your setup, but no history, from a backup of the hosted database into an empty one.
#
#   scripts/import_hosted_setup.sh <backup.dump> <postgres container> [database]
#
# Kept: settings, AI instructions, facts, routines, tasks to pick from, day templates, time
# blocks, triggers, tactics and the list of calendars. Left out: past days, tasks, messages,
# events, brain dumps and every sign-in.
#
# The database is left as the hosted version had it. `lykke setup` updates it from there.
set -euo pipefail

backup=${1:?Which backup file?}
container=${2:?Which Postgres container?}
database=${3:-lykke_dev}

tables=(users usecase_configs factoids task_definitions routine_definitions
        time_block_definitions day_templates triggers tactics trigger_tactics calendars
        bot_personalities alembic_version)

target() { docker exec -i "$container" psql -XqU lykke -d "$database" -v ON_ERROR_STOP=1 "$@"; }
# The backup needs Postgres 17's tools. Older servers don't know transaction_timeout.
from_backup() {
  docker run --rm -i postgres:17 pg_restore -f - --no-owner --no-acl "$@" <"$backup" |
    sed '/^SET transaction_timeout/d'
}

if [ "$(target -Atc "select count(*) from pg_tables where schemaname = 'public'")" != 0 ]; then
  echo "$database already has tables. Use an empty database." >&2
  exit 1
fi

wanted=()
for table in "${tables[@]}"; do wanted+=(--table "$table"); done

{
  from_backup --section=pre-data | sed '/^CREATE SCHEMA public;/d'
  from_backup --data-only "${wanted[@]}"
  # Sign-ins stay behind, so calendars wait to be connected again. Clearing where Google
  # should continue from makes the first sync read everything; '{}' keeps the calendar on.
  cat <<'SQL'
UPDATE public.calendars
SET auth_token_id = NULL,
    last_sync_at = NULL,
    sync_subscription_id = NULL,
    sync_subscription = CASE WHEN jsonb_typeof(sync_subscription) = 'object'
                             THEN '{}'::jsonb END;
SQL
  from_backup --section=post-data
} | target --single-transaction -o /dev/null

for table in "${tables[@]}"; do
  echo "$table: $(target -Atc "select count(*) from public.$table")"
done
