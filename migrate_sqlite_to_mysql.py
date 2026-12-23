import sqlite3
from pathlib import Path
from urllib.parse import quote

from database import get_connection, init_db

BASE_DIR = Path(__file__).resolve().parent
SQLITE_PATH = BASE_DIR / "lanka_harvest.db"


def migrate():
    if not SQLITE_PATH.is_file():
        raise FileNotFoundError(f"SQLite database not found: {SQLITE_PATH}")

    init_db()
    sqlite_path = quote(SQLITE_PATH.resolve().as_posix(), safe="/:")
    sqlite_uri = f"file:{sqlite_path}?mode=ro"
    source = sqlite3.connect(sqlite_uri, uri=True)
    source.row_factory = sqlite3.Row
    target = get_connection()

    try:
        target_counts = target.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM listings) AS listing_count,
                (SELECT COUNT(*) FROM inquiries) AS inquiry_count
            """
        ).fetchone()
        if target_counts["listing_count"] or target_counts["inquiry_count"]:
            raise RuntimeError(
                "The MySQL tables must be empty before migration; "
                "no data was changed."
            )

        source_tables = {
            row["name"]
            for row in source.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        if "listings" not in source_tables:
            raise RuntimeError("The SQLite database does not contain a listings table.")

        listings = [dict(row) for row in source.execute("SELECT * FROM listings")]
        for listing in listings:
            listing.setdefault("image_filename", None)
            listing.setdefault("status", "Available")

        inquiries = []
        if "inquiries" in source_tables:
            inquiries = [
                dict(row) for row in source.execute("SELECT * FROM inquiries")
            ]

        target.executemany(
            """
            INSERT INTO listings (
                id, farmer_name, contact_phone, crop_name, district,
                quantity_kg, price_per_kg, notes, image_filename, status, created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            [
                (
                    listing["id"],
                    listing["farmer_name"],
                    listing["contact_phone"],
                    listing["crop_name"],
                    listing["district"],
                    listing["quantity_kg"],
                    listing["price_per_kg"],
                    listing.get("notes"),
                    listing["image_filename"],
                    listing["status"],
                    listing.get("created_at"),
                )
                for listing in listings
            ],
        )

        if inquiries:
            target.executemany(
                """
                INSERT INTO inquiries (
                    id, listing_id, buyer_name, contact_phone,
                    requested_kg, message, status, created_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    (
                        inquiry["id"],
                        inquiry["listing_id"],
                        inquiry["buyer_name"],
                        inquiry["contact_phone"],
                        inquiry["requested_kg"],
                        inquiry.get("message"),
                        inquiry.get("status", "Pending"),
                        inquiry.get("created_at"),
                    )
                    for inquiry in inquiries
                ],
            )

        target.commit()
        return len(listings), len(inquiries)
    except Exception:
        target.rollback()
        raise
    finally:
        source.close()
        target.close()


if __name__ == "__main__":
    listing_count, inquiry_count = migrate()
    print(
        f"Migrated {listing_count} listings and "
        f"{inquiry_count} inquiries to MySQL."
    )
