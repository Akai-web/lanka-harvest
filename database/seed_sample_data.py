import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database.database import get_connection

LISTINGS = (
    (
        "Demo Farmer - Matale",
        "000-000-0001",
        "Mango",
        "Matale",
        180.0,
        280.0,
        "Seasonal mangoes, freshly picked. Indicative demo price; pickup by arrangement.",
        "Available",
    ),
    (
        "Demo Farmer - Nuwara Eliya",
        "000-000-0002",
        "Fresh Tea Leaves",
        "Nuwara Eliya",
        300.0,
        100.0,
        "Fresh green leaf from a small highland plot, available for local collection.",
        "Available",
    ),
    (
        "Demo Farmer - Kurunegala",
        "000-000-0003",
        "Mature Coconut",
        "Kurunegala",
        450.0,
        175.0,
        "Mature coconuts from a family grove, packed for bulk pickup.",
        "Available",
    ),
    (
        "Demo Farmer - Anuradhapura",
        "000-000-0004",
        "Nadu Paddy",
        "Anuradhapura",
        1000.0,
        120.0,
        "Clean, dry paddy from the latest harvest. Price per kg is indicative.",
        "Available",
    ),
    (
        "Demo Farmer - Galle",
        "000-000-0005",
        "Ceylon Cinnamon Quills",
        "Galle",
        65.0,
        1600.0,
        "Sorted cinnamon quills from a smallholder grower, packed in dry bundles.",
        "Available",
    ),
    (
        "Demo Farmer - Kandy",
        "000-000-0006",
        "Black Pepper",
        "Kandy",
        85.0,
        1450.0,
        "Sun-dried whole peppercorns, ready for weighing and collection.",
        "Available",
    ),
)

INQUIRIES = (
    (
        "Mango",
        "Demo Buyer - Matale",
        "000-000-0101",
        25.0,
        "Please confirm whether this batch is available for pickup this week.",
    ),
    (
        "Ceylon Cinnamon Quills",
        "Demo Buyer - Galle",
        "000-000-0102",
        10.0,
        "Interested in a small sample order before discussing regular supply.",
    ),
)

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


def seed_sample_data():
    db = get_connection()
    try:
        for table, required_columns in REQUIRED_COLUMNS.items():
            columns = {
                row["Field"]
                for row in db.execute(f"SHOW COLUMNS FROM `{table}`").fetchall()
            }
            missing_columns = required_columns - columns
            if missing_columns:
                raise RuntimeError(
                    f"The MySQL table {table} is missing required columns: "
                    + ", ".join(sorted(missing_columns))
                )

        listing_count = db.execute(
            "SELECT COUNT(*) AS row_count FROM listings"
        ).fetchone()["row_count"]
        inquiry_count = db.execute(
            "SELECT COUNT(*) AS row_count FROM inquiries"
        ).fetchone()["row_count"]
        if listing_count or inquiry_count:
            raise RuntimeError(
                "Sample seeding refused: listings and inquiries must both be empty."
            )

        listing_ids = {}
        for listing in LISTINGS:
            cursor = db.execute(
                """
                INSERT INTO listings (
                    farmer_name, contact_phone, crop_name, district,
                    quantity_kg, price_per_kg, notes, status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                listing,
            )
            listing_ids[listing[2]] = cursor.lastrowid

        for crop_name, buyer_name, contact_phone, requested_kg, message in INQUIRIES:
            db.execute(
                """
                INSERT INTO inquiries (
                    listing_id, buyer_name, contact_phone, requested_kg, message, status
                )
                VALUES (%s, %s, %s, %s, %s, 'Pending')
                """,
                (
                    listing_ids[crop_name],
                    buyer_name,
                    contact_phone,
                    requested_kg,
                    message,
                ),
            )

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_sample_data()
    print(f"Seeded {len(LISTINGS)} demo listings and {len(INQUIRIES)} demo inquiries.")
