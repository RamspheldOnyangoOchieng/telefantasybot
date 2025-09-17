#!/bin/bash

# Backup script for PostgreSQL database

set -e

BACKUP_DIR="/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="telefantasybot_backup_${TIMESTAMP}.sql"

echo "🗄️ Creating database backup..."

# Create backup directory if it doesn't exist
mkdir -p $BACKUP_DIR

# Create backup
pg_dump -h postgres -U telefantasy_user -d telefantasybot > "${BACKUP_DIR}/${BACKUP_NAME}"

# Compress backup
gzip "${BACKUP_DIR}/${BACKUP_NAME}"

echo "✅ Backup created: ${BACKUP_NAME}.gz"

# Keep only last 7 days of backups
find $BACKUP_DIR -name "telefantasybot_backup_*.sql.gz" -mtime +7 -delete

echo "🧹 Old backups cleaned up"
