import csv
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database.database import get_connection

MAPPING_PATH = Path(__file__).with_name("legacy_ownership.csv")
EXPECTED_HEADERS = ("record_type", "record_id", "owner_email")


def read_mapping():
    if not MAPPING_PATH.is_file():
        raise FileNotFoundError(
            "Create database/legacy_ownership.csv using the documented columns "
            "before assigning existing rows."
        )

    mappings = {"listing": {}, "inquiry": {}}
    with MAPPING_PATH.open("r", encoding="utf-8-sig", newline="") as mapping_file:
        reader = csv.DictReader(mapping_file)
        if tuple(reader.fieldnames or ()) != EXPECTED_HEADERS:
            raise ValueError(
                "The mapping CSV headers must be: "
                + ",".join(EXPECTED_HEADERS)
            )

        for line_number, row in enumerate(reader, start=2):
            record_type = (row["record_type"] or "").strip().lower()
            if record_type not in mappings:
                raise ValueError(
                    f"Invalid record_type on mapping row {line_number}."
                )
            try:
                record_id = int(row["record_id"])
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Invalid record_id on mapping row {line_number}."
                ) from error
            if record_id <= 0:
                raise ValueError(
                    f"record_id must be positive on mapping row {line_number}."
                )

            email = (row["owner_email"] or "").strip().lower()
            if not email:
                raise ValueError(
                    f"owner_email is required on mapping row {line_number}."
                )
            if record_id in mappings[record_type]:
                raise ValueError(
                    f"Duplicate {record_type} ID on mapping row {line_number}."
                )
            mappings[record_type][record_id] = email

    return mappings


def assign_owners():
    mappings = read_mapping()
    db = get_connection()
    try:
        accounts = {
            row["email"]: (row["id"], row["role"])
            for row in db.execute(
                "SELECT id, email, role FROM accounts"
            ).fetchall()
        }
        unassigned = {
            "listing": {
                row["id"]
                for row in db.execute(
                    "SELECT id FROM listings WHERE farmer_id IS NULL"
                ).fetchall()
            },
            "inquiry": {
                row["id"]
                for row in db.execute(
                    "SELECT id FROM inquiries WHERE buyer_id IS NULL"
                ).fetchall()
            },
        }

        for record_type in ("listing", "inquiry"):
            if set(mappings[record_type]) != unassigned[record_type]:
                raise ValueError(
                    f"The CSV must map every unassigned {record_type} ID exactly "
                    "once and must not include already-assigned or unknown IDs."
                )

            required_role = "Farmer" if record_type == "listing" else "Buyer"
            for email in mappings[record_type].values():
                account = accounts.get(email)
                if account is None or account[1] != required_role:
                    raise ValueError(
                        f"Every {record_type} owner must be an existing "
                        f"{required_role} account."
                    )

        for record_type, table, column in (
            ("listing", "listings", "farmer_id"),
            ("inquiry", "inquiries", "buyer_id"),
        ):
            for record_id, email in mappings[record_type].items():
                account_id = accounts[email][0]
                cursor = db.execute(
                    f"UPDATE `{table}` SET `{column}` = %s "
                    f"WHERE id = %s AND `{column}` IS NULL",
                    (account_id, record_id),
                )
                if cursor.rowcount != 1:
                    raise RuntimeError(
                        f"The unassigned {record_type} ID {record_id} changed "
                        "while mapping; no partial mapping was committed."
                    )

        db.commit()
        return len(mappings["listing"]), len(mappings["inquiry"])
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    listing_count, inquiry_count = assign_owners()
    print(
        f"Assigned owners for {listing_count} listings and "
        f"{inquiry_count} inquiries."
    )
