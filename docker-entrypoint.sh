#!/bin/bash
set -e

echo "=== Bricks Manager Docker Entrypoint ==="

# Fix permissions if running as root
if [ "$(id -u)" = "0" ]; then
    echo "Running as root, preparing mounted volume directories..."

    # Create data directories if they don't exist
    mkdir -p /app/data/uploads /app/data/cache/images /app/data/output /app/data/instance /app/data/logs

    # Do not recurse through bind mounts here.  On Docker Desktop mounts (for
    # example a OneDrive folder on Windows), recursive chmod/chown can delay
    # startup for minutes.  The application only needs its mount roots to be
    # writable to create new files and directories.
    for folder in /app/data /app/data/cache /app/data/cache/images /app/data/output /app/data/logs; do
        chown appuser:appuser "$folder"
        chmod 0775 "$folder"
    done
    if [ "${BRICK_MANAGER_READ_ONLY:-false}" != "true" ]; then
        chown appuser:appuser /app/data/uploads /app/data/instance
        chmod 0775 /app/data/uploads /app/data/instance
        if [ -n "${BRICK_MANAGER_BACKUP_FOLDER:-}" ]; then
            mkdir -p "$BRICK_MANAGER_BACKUP_FOLDER"
            chown appuser:appuser "$BRICK_MANAGER_BACKUP_FOLDER"
            chmod 0775 "$BRICK_MANAGER_BACKUP_FOLDER"
        fi
    fi

    echo "Permissions fixed. Switching to appuser..."
    # Use su-exec to switch to appuser and re-execute this script
    exec su-exec appuser bash "$0" "$@"
fi

echo "Running as appuser ($(id -u):$(id -g))"

# Create data directories (when running as appuser after switch)
mkdir -p /app/data/uploads /app/data/cache/images /app/data/output /app/data/instance /app/data/logs

# Check if database exists
DB_PATH="/app/data/instance/brick_manager.db"
MIGRATIONS_PATH="/app/brick_manager/migrations"

export SQLALCHEMY_DATABASE_URI="${SQLALCHEMY_DATABASE_URI:-sqlite:////app/data/instance/brick_manager.db}"
cd /app/brick_manager

if [ "${1:-}" = "collection-admin" ]; then
    shift
    exec python -m services.collection_volume_service "$@"
fi

if [ ! -f "$DB_PATH" ]; then
    if [ "${BRICK_MANAGER_READ_ONLY:-false}" = "true" ] || [ "${BRICK_MANAGER_REQUIRE_EXISTING_DB:-false}" = "true" ]; then
        echo "Collection missing. Run the explicit database initialization first." >&2
        exit 1
    fi
    echo "Database not found. The application will initialize a new database."
else
    echo "Database already exists at $DB_PATH"
fi

if [ "${BRICK_MANAGER_READ_ONLY:-false}" != "true" ] && { compgen -G "$MIGRATIONS_PATH/*.sql" > /dev/null || compgen -G "$MIGRATIONS_PATH/*.py" > /dev/null; }; then
    echo "Applying restart-safe SQLite migrations..."
    python -m services.migration_service "$DB_PATH" "$MIGRATIONS_PATH"
fi

echo "Starting Bricks Manager application..."
echo "Database: $SQLALCHEMY_DATABASE_URI"
echo "Working directory: $(pwd)"

# Execute the main command
exec "$@"
