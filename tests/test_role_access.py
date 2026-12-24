import unittest
from unittest.mock import patch

from werkzeug.security import check_password_hash

import app as app_module
from database import migrate_accounts


class FakeCursor:
    def __init__(self, rows=None, row=None):
        self.rows = rows or []
        self.row = row

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.row


class FakeDatabase:
    def __init__(self, account=None, listing=None, inquiries=None):
        self.account = account
        self.listing = listing
        self.inquiries = inquiries or []
        self.farmer_listings = []
        self.queries = []
        self.created_account = None
        self.created_inquiry = None

    def execute(self, query, params=()):
        normalized = " ".join(query.split())
        self.queries.append((normalized, params))
        if "FROM accounts WHERE id = %s" in normalized:
            row = self.account if self.account and params[0] == self.account["id"] else None
            return FakeCursor(row=row)
        if "INSERT INTO accounts" in normalized:
            self.created_account = params
            return FakeCursor()
        if "INSERT INTO inquiries" in normalized:
            self.created_inquiry = params
            return FakeCursor()
        if "SELECT id FROM accounts WHERE email = %s" in normalized:
            return FakeCursor(row={"id": 29})
        if "SELECT * FROM listings WHERE id = %s AND farmer_id = %s" in normalized:
            if self.listing and params == (
                self.listing["id"],
                self.listing["farmer_id"],
            ):
                return FakeCursor(row=self.listing)
            return FakeCursor()
        if "SELECT * FROM listings WHERE id = %s" in normalized:
            if self.listing and params[0] == self.listing["id"]:
                return FakeCursor(row=self.listing)
            return FakeCursor()
        if "SELECT * FROM inquiries WHERE listing_id = %s" in normalized:
            return FakeCursor(rows=self.inquiries)
        if "FROM inquiries AS i" in normalized and "WHERE i.buyer_id = %s" in normalized:
            return FakeCursor(rows=self.inquiries)
        if "FROM inquiries AS i" in normalized and "WHERE l.farmer_id = %s" in normalized:
            return FakeCursor(rows=self.inquiries)
        if "FROM listings AS l" in normalized and "WHERE l.farmer_id = %s" in normalized:
            return FakeCursor(rows=self.farmer_listings)
        return FakeCursor()

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass


def sample_listing():
    return {
        "id": 8,
        "farmer_id": 1,
        "farmer_name": "A Farmer",
        "contact_phone": "0700000000",
        "crop_name": "Mango",
        "district": "Kandy",
        "quantity_kg": 100.0,
        "price_per_kg": 350.0,
        "notes": "",
        "image_filename": None,
        "status": "Available",
        "created_at": "2026-01-01",
    }


class RoleAccessTests(unittest.TestCase):
    def setUp(self):
        app_module.app.config.update(
            TESTING=True,
            SECRET_KEY="test-only-secret",
            SESSION_COOKIE_SECURE=False,
        )
        self.client = app_module.app.test_client()
        self.database = FakeDatabase()
        self.db_patch = patch.object(
            app_module, "get_connection", return_value=self.database
        )
        self.db_patch.start()
        self.addCleanup(self.db_patch.stop)

    def set_account(self, role, account_id):
        self.database.account = {
            "id": account_id,
            "email": f"{role.lower()}@example.test",
            "role": role,
            "display_name": f"{role} Person",
            "contact_phone": "0700000000",
        }
        with self.client.session_transaction() as browser_session:
            browser_session["account_id"] = account_id
            browser_session["csrf_token"] = "test-csrf-token"

    def test_farmer_routes_require_authentication(self):
        response = self.client.get("/new")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_buyer_cannot_access_farmer_edit_route(self):
        self.set_account("Buyer", 2)
        response = self.client.get("/listing/8/edit")
        self.assertEqual(response.status_code, 403)

    def test_farmer_cannot_edit_another_farmers_listing(self):
        self.set_account("Farmer", 2)
        self.database.listing = sample_listing()
        response = self.client.get("/listing/8/edit")
        self.assertEqual(response.status_code, 404)

    def test_farmer_cannot_delete_another_farmers_listing(self):
        self.set_account("Farmer", 2)
        self.database.listing = sample_listing()
        response = self.client.post(
            "/listing/8/delete", data={"csrf_token": "test-csrf-token"}
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(any(query.startswith("DELETE") for query, _ in self.database.queries))

    def test_buyer_does_not_receive_other_buyers_inquiry_details(self):
        self.set_account("Buyer", 7)
        self.database.listing = sample_listing()
        self.database.inquiries = [
            {
                "id": 4,
                "buyer_name": "Private Buyer Name",
                "contact_phone": "0711111111",
                "requested_kg": 10,
                "message": "Private request",
                "status": "Pending",
            }
        ]
        response = self.client.get("/listing/8")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"Private Buyer Name", response.data)
        self.assertFalse(
            any("SELECT * FROM inquiries WHERE listing_id" in query for query, _ in self.database.queries)
        )

    def test_buyer_request_uses_signed_in_account_not_form_identity(self):
        self.set_account("Buyer", 7)
        self.database.listing = sample_listing()
        response = self.client.post(
            "/listing/8",
            data={
                "csrf_token": "test-csrf-token",
                "requested_kg": "12.5",
                "message": "Pickup tomorrow",
                "buyer_name": "Spoofed Name",
                "contact_phone": "0000000000",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.database.created_inquiry,
            (8, 7, "Buyer Person", "0700000000", 12.5, "Pickup tomorrow"),
        )

    def test_farmer_dashboard_shows_only_owned_request_details_and_stats(self):
        self.set_account("Farmer", 1)
        listing = sample_listing()
        listing.update(
            inquiry_count=1,
            requested_kg_total=12.5,
            pending_count=1,
            confirmed_count=0,
        )
        self.database.farmer_listings = [listing]
        self.database.inquiries = [
            {
                "id": 4,
                "buyer_name": "Buyer Person",
                "contact_phone": "0700000000",
                "requested_kg": 12.5,
                "message": "Pickup tomorrow",
                "status": "Pending",
                "created_at": "2026-01-01",
                "crop_name": "Mango",
                "district": "Kandy",
            }
        ]
        response = self.client.get("/farmer/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"12.5 kg", response.data)
        self.assertIn(b"Pickup tomorrow", response.data)
        self.assertIn(b"Buyer Person", response.data)
        farmer_query = next(
            (query, params)
            for query, params in self.database.queries
            if "WHERE l.farmer_id = %s" in query
        )
        self.assertEqual(farmer_query[1], (1,))

    def test_registration_hashes_password_and_saves_selected_role(self):
        response = self.client.get("/register")
        self.assertEqual(response.status_code, 200)
        with self.client.session_transaction() as browser_session:
            token = browser_session["csrf_token"]

        response = self.client.post(
            "/register",
            data={
                "csrf_token": token,
                "display_name": "New Farmer",
                "contact_phone": "0771234567",
                "email": "FARMER@example.test",
                "role": "Farmer",
                "password": "a-strong-password-value",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.database.created_account[0], "farmer@example.test")
        self.assertEqual(self.database.created_account[2], "Farmer")
        self.assertNotEqual(
            self.database.created_account[1], "a-strong-password-value"
        )
        self.assertTrue(
            check_password_hash(
                self.database.created_account[1], "a-strong-password-value"
            )
        )

    def test_post_without_csrf_token_is_rejected(self):
        response = self.client.post("/logout")
        self.assertEqual(response.status_code, 400)


class SchemaMigrationTests(unittest.TestCase):
    def test_auth_schema_migration_adds_nullable_owner_references(self):
        class SchemaDatabase:
            def __init__(self):
                self.statements = []

            def execute(self, query, params=()):
                normalized = " ".join(query.split())
                self.statements.append((normalized, params))
                if "FROM information_schema.tables" in normalized:
                    return FakeCursor(
                        rows=[{"TABLE_NAME": "listings"}, {"TABLE_NAME": "inquiries"}]
                    )
                if normalized.startswith("SHOW COLUMNS FROM `"):
                    table = normalized.split("`")[1]
                    return FakeCursor(
                        rows=[{"Field": name} for name in migrate_accounts.REQUIRED_COLUMNS[table]]
                    )
                if normalized == "SHOW COLUMNS FROM accounts":
                    columns = {
                        "id",
                        "email",
                        "password_hash",
                        "role",
                        "display_name",
                        "contact_phone",
                        "created_at",
                    }
                    return FakeCursor(rows=[{"Field": name} for name in columns])
                if normalized.startswith("SHOW INDEX FROM"):
                    return FakeCursor()
                if "FROM information_schema.TABLE_CONSTRAINTS" in normalized:
                    return FakeCursor()
                return FakeCursor()

            def commit(self):
                self.committed = True

            def rollback(self):
                self.rolled_back = True

            def close(self):
                pass

        fake_db = SchemaDatabase()
        with patch.object(migrate_accounts, "get_connection", return_value=fake_db):
            migrate_accounts.migrate()

        statements = [query for query, _ in fake_db.statements]
        self.assertTrue(
            any("ADD COLUMN `farmer_id` INT UNSIGNED NULL" in query for query in statements)
        )
        self.assertTrue(
            any("ADD COLUMN `buyer_id` INT UNSIGNED NULL" in query for query in statements)
        )
        self.assertTrue(any("FOREIGN KEY (`farmer_id`)" in query for query in statements))
        self.assertTrue(any("FOREIGN KEY (`buyer_id`)" in query for query in statements))
        self.assertFalse(any(query.startswith(("INSERT", "UPDATE", "DELETE")) for query in statements))
        self.assertTrue(fake_db.committed)


if __name__ == "__main__":
    unittest.main()
