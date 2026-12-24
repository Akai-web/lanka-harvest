import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database.database import get_connection


def migrate():
    db = get_connection()
    try:
        table = db.execute(
            """
            SELECT TABLE_NAME
            FROM information_schema.tables
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'listings'
            """
        ).fetchone()
        if table is None:
            raise RuntimeError("Initialize the listings table before this migration.")

        columns = {
            row["Field"]
            for row in db.execute("SHOW COLUMNS FROM listings").fetchall()
        }
        if "image_filename" not in columns:
            raise RuntimeError(
                "The listings table is missing image_filename; initialize the "
                "base schema first."
            )
        if "image_data" not in columns:
            db.execute(
                "ALTER TABLE listings ADD COLUMN image_data LONGBLOB NULL"
            )

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    migrate()
    print("Persistent listing image storage is ready.")
