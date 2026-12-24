import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database.database import get_connection

REQUIRED_COLUMNS = {
    "listings": {
        "id",
        "farmer_name",
        "contact_phone",
        "crop_name",
        "district",
        "quantity_kg",
        "price_per_kg",
        "notes",
        "image_filename",
        "status",
        "created_at",
    },
    "inquiries": {
        "id",
        "listing_id",
        "buyer_name",
        "contact_phone",
        "requested_kg",
        "message",
        "status",
        "created_at",
    },
}


def migrate():
    db = get_connection()
    try:
        existing_tables = {
            row["TABLE_NAME"]
            for row in db.execute(
                """
                SELECT TABLE_NAME
                FROM information_schema.tables
                WHERE TABLE_SCHEMA = DATABASE()
                """
            ).fetchall()
        }
        missing_tables = {"listings", "inquiries"} - existing_tables
        if missing_tables:
            raise RuntimeError(
                "Initialize the listings and inquiries tables first; missing: "
                + ", ".join(sorted(missing_tables))
            )

        for table, expected_columns in REQUIRED_COLUMNS.items():
            actual_columns = {
                row["Field"]
                for row in db.execute(f"SHOW COLUMNS FROM `{table}`").fetchall()
            }
            missing_columns = expected_columns - actual_columns
            if missing_columns:
                raise RuntimeError(
                    f"The {table} table is missing required columns: "
                    + ", ".join(sorted(missing_columns))
                )

        db.execute(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(254) NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                role VARCHAR(16) NOT NULL,
                display_name VARCHAR(255) NOT NULL,
                contact_phone VARCHAR(50) NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uq_accounts_email (email),
                CONSTRAINT chk_accounts_role CHECK (role IN ('Farmer', 'Buyer'))
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        )
        account_columns = {
            row["Field"]
            for row in db.execute("SHOW COLUMNS FROM accounts").fetchall()
        }
        missing_account_columns = {
            "id",
            "email",
            "password_hash",
            "role",
            "display_name",
            "contact_phone",
            "created_at",
        } - account_columns
        if missing_account_columns:
            raise RuntimeError(
                "The accounts table is missing required columns: "
                + ", ".join(sorted(missing_account_columns))
            )

        for table, column, index_name, constraint_name in (
            ("listings", "farmer_id", "idx_listings_farmer_id", "fk_listings_farmer"),
            ("inquiries", "buyer_id", "idx_inquiries_buyer_id", "fk_inquiries_buyer"),
        ):
            columns = {
                row["Field"]
                for row in db.execute(f"SHOW COLUMNS FROM `{table}`").fetchall()
            }
            if column not in columns:
                db.execute(
                    f"ALTER TABLE `{table}` "
                    f"ADD COLUMN `{column}` INT UNSIGNED NULL"
                )

            indexes = {
                row["Key_name"]
                for row in db.execute(f"SHOW INDEX FROM `{table}`").fetchall()
            }
            if index_name not in indexes:
                db.execute(
                    f"CREATE INDEX `{index_name}` ON `{table}` (`{column}`)"
                )

            constraint = db.execute(
                """
                SELECT CONSTRAINT_NAME
                FROM information_schema.TABLE_CONSTRAINTS
                WHERE CONSTRAINT_SCHEMA = DATABASE()
                  AND TABLE_NAME = %s
                  AND CONSTRAINT_NAME = %s
                """,
                (table, constraint_name),
            ).fetchone()
            if constraint is None:
                db.execute(
                    f"ALTER TABLE `{table}` "
                    f"ADD CONSTRAINT `{constraint_name}` "
                    f"FOREIGN KEY (`{column}`) REFERENCES accounts(id) "
                    "ON DELETE RESTRICT"
                )

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    migrate()
    print("Account schema is ready. Existing rows remain unassigned until mapped.")
