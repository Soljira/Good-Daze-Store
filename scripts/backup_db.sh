#!/usr/bin/env bash
# Off-host backup helper (TechDesign: "Off-Host Backup Routine").
# Usage:  DATABASE_URL=postgres://... ./scripts/backup_db.sh
# Writes backups/gooddaze_YYYYmmdd_HHMMSS.sql (Postgres) or .sqlite3 (SQLite dev DB).
# Copy the resulting file OFF the hosting provider (your laptop, Google Drive, etc.).
set -euo pipefail
mkdir -p backups
stamp=$(date +%Y%m%d_%H%M%S)

if [[ -n "${DATABASE_URL:-}" && "$DATABASE_URL" == postgres* ]]; then
  out="backups/gooddaze_${stamp}.sql"
  pg_dump --no-owner --no-privileges "$DATABASE_URL" > "$out"
else
  out="backups/gooddaze_${stamp}.sqlite3"
  cp db.sqlite3 "$out"
fi
echo "Backup written to $out ($(du -h "$out" | cut -f1))"
echo "Restore test: load it into a scratch database and open /admin/ before you rely on it."
