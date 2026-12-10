"""Add an optional physical set-box label without altering collection rows."""


def upgrade(connection):
    columns = {
        row[1] for row in connection.execute("PRAGMA table_info(user_sets)")
    }
    if columns and "storage_location" not in columns:
        connection.execute("ALTER TABLE user_sets ADD COLUMN storage_location TEXT")
