#!/bin/bash

# Restore script for PostgreSQL database

set -e

if [ -z "$1" ]; then
    echo "Usage: $0 <backup_file.sql.gz>"
    echo "Available backups:"
    ls -la /backups/telefantasybot_backup_*.sql.gz 2>/dev/null || echo "No backups found"
    exit 1
fi

BACKUP_FILE="$1"

if [ ! -f "$BACKUP_FILE" ]; then
    echo "❌ Backup file not found: $BACKUP_FILE"
    exit 1
fi

echo "🔄 Restoring database from backup: $BACKUP_FILE"

# Extract backup
TEMP_FILE="/tmp/restore_$(date +%s).sql"
gunzip -c "$BACKUP_FILE" > "$TEMP_FILE"

# Drop existing database and recreate
echo "⚠️ Dropping existing database..."
dropdb -h postgres -U telefantasy_user telefantasybot || true
createdb -h postgres -U telefantasy_user telefantasybot

# Restore from backup
echo "📥 Restoring from backup..."
psql -h postgres -U telefantasy_user -d telefantasybot < "$TEMP_FILE"

# Clean up temporary file
rm "$TEMP_FILE"

echo "✅ Database restored successfully!"
