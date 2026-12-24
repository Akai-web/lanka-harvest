import os
import ssl
from pathlib import Path

import pymysql
from dotenv import dotenv_values, load_dotenv
from pymysql.cursors import DictCursor

DOTENV_PATH = Path(__file__).resolve().parents[1] / "docs" / ".env"
load_dotenv(DOTENV_PATH, encoding="utf-8-sig")
DOTENV_VALUES = dotenv_values(DOTENV_PATH, encoding="utf-8-sig")


def _tls_setting(name):
    value = DOTENV_VALUES.get(name)
    if value is not None:
        return value
    return os.environ.get(name)


class DatabaseConnection:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, query, params=()):
        cursor = self.connection.cursor()
        cursor.execute(query, params)
        return cursor

    def executemany(self, query, params):
        cursor = self.connection.cursor()
        cursor.executemany(query, params)
        return cursor

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()


def get_connection():
    required = (
        "MYSQLHOST",
        "MYSQLPORT",
        "MYSQLDATABASE",
        "MYSQLUSER",
        "MYSQLPASSWORD",
    )
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        raise RuntimeError(
            "Set the required MySQL environment variables: " + ", ".join(missing)
        )

    try:
        port = int(os.environ["MYSQLPORT"])
    except ValueError as error:
        raise RuntimeError("MYSQLPORT must be an integer.") from error
    if not 1 <= port <= 65535:
        raise RuntimeError("MYSQLPORT must be between 1 and 65535.")

    verify_setting = _tls_setting("MYSQL_SSL_VERIFY")
    ssl_mode = (_tls_setting("MYSQL_SSL_MODE") or "").strip().upper()
    if ssl_mode:
        if ssl_mode == "REQUIRED_NO_VERIFY":
            if verify_setting and verify_setting.strip().lower() != "false":
                raise RuntimeError(
                    "MYSQL_SSL_MODE conflicts with MYSQL_SSL_VERIFY."
                )
            verify_setting = "false"
        elif ssl_mode == "VERIFY_IDENTITY":
            if verify_setting and verify_setting.strip().lower() != "true":
                raise RuntimeError(
                    "MYSQL_SSL_MODE conflicts with MYSQL_SSL_VERIFY."
                )
            verify_setting = "true"
        else:
            raise RuntimeError(
                "MYSQL_SSL_MODE must be VERIFY_IDENTITY or REQUIRED_NO_VERIFY."
            )

    verify_setting = (verify_setting or "true").strip().lower()
    if verify_setting not in {"true", "false"}:
        raise RuntimeError("MYSQL_SSL_VERIFY must be either true or false.")

    ssl_ca = _tls_setting("MYSQL_SSL_CA") or None
    tls_context = ssl.create_default_context(cafile=ssl_ca)
    if verify_setting == "false":
        tls_context.check_hostname = False
        tls_context.verify_mode = ssl.CERT_NONE
    else:
        tls_context.check_hostname = True
        tls_context.verify_mode = ssl.CERT_REQUIRED

    connection_options = {
        "host": os.environ["MYSQLHOST"],
        "port": port,
        "user": os.environ["MYSQLUSER"],
        "password": os.environ["MYSQLPASSWORD"],
        "database": os.environ["MYSQLDATABASE"],
        "charset": "utf8mb4",
        "cursorclass": DictCursor,
        "connect_timeout": 10,
        "read_timeout": 10,
        "write_timeout": 10,
        "ssl": tls_context,
    }

    return DatabaseConnection(pymysql.connect(**connection_options))


def init_db():
    conn = get_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS listings (
                id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                farmer_name VARCHAR(255) NOT NULL,
                contact_phone VARCHAR(50) NOT NULL,
                crop_name VARCHAR(255) NOT NULL,
                district VARCHAR(100) NOT NULL,
                quantity_kg DOUBLE NOT NULL,
                price_per_kg DOUBLE NOT NULL,
                notes TEXT,
                image_filename VARCHAR(255),
                status VARCHAR(50) NOT NULL DEFAULT 'Available',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS inquiries (
                id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                listing_id INT NOT NULL,
                buyer_name VARCHAR(255) NOT NULL,
                contact_phone VARCHAR(50) NOT NULL,
                requested_kg DOUBLE NOT NULL,
                message TEXT,
                status VARCHAR(50) NOT NULL DEFAULT 'Pending',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_inquiries_listing
                    FOREIGN KEY (listing_id) REFERENCES listings(id)
                    ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        )

        listing_columns = {
            row["Field"] for row in conn.execute("SHOW COLUMNS FROM listings").fetchall()
        }
        if "image_filename" not in listing_columns:
            conn.execute(
                "ALTER TABLE listings ADD COLUMN image_filename VARCHAR(255)"
            )
        conn.commit()
    finally:
        conn.close()


def seed_db():
    conn = get_connection()
    try:
        existing_count = conn.execute(
            "SELECT COUNT(*) AS listing_count FROM listings"
        ).fetchone()["listing_count"]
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

            conn.executemany(
                """
                INSERT INTO listings (
                    farmer_name, contact_phone, crop_name, district,
                    quantity_kg, price_per_kg, notes, status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                sample_listings,
            )

            carrot_id = conn.execute(
                "SELECT id FROM listings WHERE crop_name = %s LIMIT 1",
                ("Carrots",),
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

            conn.executemany(
                """
                INSERT INTO inquiries (
                    listing_id, buyer_name, contact_phone,
                    requested_kg, message, status
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                sample_inquiries,
            )

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("MySQL tables initialized. Use seed_sample_data.py to add demo records.")
