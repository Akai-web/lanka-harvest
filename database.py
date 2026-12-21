# SQLite schema and migration helpers for harvest listings and buyer inquiries.
import os
import sqlite3
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if os.environ.get("VERCEL") == "1":
    DB_PATH = Path(tempfile.gettempdir()) / "lanka_harvest.db"
else:
    DB_PATH = BASE_DIR / "lanka_harvest.db"


def get_connection():
    """Return a SQLite connection with foreign keys enabled and dict-like rows"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn

# Create missing tables and migrate existing databases without discarding listings.
def init_db():
    """Initialize the SQLite database with the required tables."""
    conn = get_connection()
    cursor = conn.cursor()

    # Create listings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farmer_name TEXT NOT NULL,
            contact_phone TEXT NOT NULL,
            crop_name TEXT NOT NULL,
            district TEXT NOT NULL,
            quantity_kg REAL NOT NULL,
            price_per_kg REAL NOT NULL,
            notes TEXT,
            image_filename TEXT,
            status TEXT NOT NULL DEFAULT 'Available',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create inquiries table with foreign key to listings
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL,
            buyer_name TEXT NOT NULL,
            contact_phone TEXT NOT NULL,
            requested_kg REAL NOT NULL,
            message TEXT,
            status TEXT NOT NULL DEFAULT 'Pending',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (listing_id) REFERENCES listings(id) ON DELETE CASCADE
        )
    ''')

    # Add this nullable field for databases created before image uploads existed.
    listing_columns = {
        row["name"] for row in cursor.execute("PRAGMA table_info(listings)")
    }
    if "image_filename" not in listing_columns:
        cursor.execute("ALTER TABLE listings ADD COLUMN image_filename TEXT")

    conn.commit()
    conn.close()

# Add sample listings and inquiries only to an empty listings table.
def seed_db():
    conn = get_connection()
    cursor = conn.cursor()
    # Seed the listings table with sample data
    existing_count = cursor.execute("SELECT COUNT(*) FROM listings").fetchone()[0]
    if existing_count == 0:
        sample_listings = [
            (
                "Sunil Perera",
                "077 123 4567",
                "Red Onions",
                "Kurunegala",
                450.0,
                320.0,
                "Sun-dried farm batch ready for morning pickup.",
                "Available",
            ),
            (
                "R.M. Bandara",
                "071 234 5678",
                "Carrots",
                "Nuwara Eliya",
                280.0,
                240.0,
                "Freshly harvested highland carrots in gunny sacks.",
                "Available",
            ),
            (
                "K.Silva",
                "076 345 6789",
                "Tomatoes",
                "Dambulla",
                150.0,
                180.0,
                "Batch already claimed by local wholesale buyers.",
                "Sold Out",
            ),
        ]

        cursor.executemany(
            '''
            INSERT INTO listings (
                farmer_name, contact_phone, crop_name, district,
                quantity_kg, price_per_kg, notes, status
            )
              VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            sample_listings
        )

        carrot_id = cursor.execute(
            "SELECT id FROM listings WHERE crop_name = 'Carrots' LIMIT 1"
        ).fetchone()["id"]

        sample_inquiries = [
            (
                carrot_id,
                "Nihal K.",
                "077 987 6543",
                100.0,
                "Can pick up tomorrow morning near town.",
                "Pending",
            ),
            (
                carrot_id,
                "Amara S.",
                "071 876 5432",
                50.0,
                "Looking for steady weekly supply.",
                "Confirmed",
            ),
        ]

        cursor.executemany(
            '''
            INSERT INTO inquiries (
                listing_id, buyer_name, contact_phone,
                requested_kg, message, status
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ''',
            sample_inquiries
        )

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    seed_db()
    print("Database initialized and seeded successfully.")