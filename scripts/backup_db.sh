#!/usr/bin/env bash
# Off-host backup helper (TechDesign: "Off-Host Backup Routine").
# Usage:  DATABASE_URL=postgres://... ./scripts/backup_db.sh
# Writes backups/gooddaze_YYYYmmdd_HHMMSS.sql (Postgres) or .sqlite3 (SQLite dev DB),
# plus gooddaze_media_*.tgz with the uploaded product photos (set MEDIA_ROOT if yours isn't ./media).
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
# Product photos live on disk, not in the database, so back them up too.
media_dir="${MEDIA_ROOT:-media}"
if [[ -d "$media_dir" ]]; then
  media_out="backups/gooddaze_media_${stamp}.tgz"
  tar czf "$media_out" -C "$(dirname "$media_dir")" "$(basename "$media_dir")"
  echo "Photos backed up to $media_out ($(du -h "$media_out" | cut -f1))"
fi
echo "Backup written to $out ($(du -h "$out" | cut -f1))"
echo "Restore test: load it into a scratch database and open /admin/ before you rely on it."
