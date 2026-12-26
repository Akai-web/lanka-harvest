from io import BytesIO
import unittest
from unittest.mock import patch

from werkzeug.security import check_password_hash

import app as app_module
from database import migrate_accounts
from database import migrate_inquiry_workflow
from database import migrate_listing_images


class FakeCursor:
    def __init__(self, rows=None, row=None, rowcount=1):
        self.rows = rows or []
        self.row = row
        self.rowcount = rowcount

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.row


class FakeDatabase:
    def __init__(self, account=None, listing=None, inquiries=None):
        self.account = account
        self.listing = listing
        self.public_listings = []
        self.inquiries = inquiries or []
        self.farmer_listings = []
        self.image_data = None
        self.queries = []
        self.created_account = None
        self.created_inquiry = None
        self.created_listing = None
        self.updated_listing = None
        self.workflow_inquiry = None
        self.workflow_listing = None
        self.stock_update = None
        self.commits = 0
        self.rollbacks = 0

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
        if "INSERT INTO listings" in normalized:
            self.created_listing = params
            return FakeCursor()
        if normalized.startswith("UPDATE listings SET crop_name"):
            self.updated_listing = params
            return FakeCursor()
        if "quantity_kg = quantity_kg + %s" in normalized:
            self.stock_update = ("restore", params)
            return FakeCursor()
        if normalized.startswith("UPDATE listings SET quantity_kg = %s"):
            self.stock_update = ("reserve", params)
            return FakeCursor()
        if "FROM inquiries AS i" in normalized and "FOR UPDATE" in normalized:
            if self.workflow_inquiry and params == (
                self.workflow_inquiry["id"],
                self.workflow_listing["farmer_id"],
            ):
                return FakeCursor(
                    row={
                        **self.workflow_inquiry,
                        "quantity_kg": self.workflow_listing["quantity_kg"],
                        "listing_status": self.workflow_listing["status"],
                    }
                )
            return FakeCursor()
        if "FROM inquiries WHERE id = %s AND buyer_id = %s FOR UPDATE" in normalized:
            if self.workflow_inquiry and params == (
                self.workflow_inquiry["id"],
                self.workflow_inquiry["buyer_id"],
            ):
                return FakeCursor(row=self.workflow_inquiry)
            return FakeCursor()
        if "UPDATE inquiries SET status = 'Confirmed'" in normalized:
            self.workflow_inquiry.update(status="Confirmed", stock_reserved=1)
            return FakeCursor()
        if "UPDATE inquiries SET status = 'Pending'" in normalized:
            self.workflow_inquiry.update(status="Pending", stock_reserved=0)
            return FakeCursor()
        if "UPDATE inquiries SET status = 'Pickup arranged'" in normalized:
            self.workflow_inquiry["status"] = "Pickup arranged"
            return FakeCursor()
        if "UPDATE inquiries SET status = 'Completed'" in normalized:
            self.workflow_inquiry["status"] = "Completed"
            return FakeCursor()
        if "SELECT image_data FROM listings WHERE image_filename = %s" in normalized:
            return FakeCursor(row={"image_data": self.image_data})
        if "FROM listings WHERE 1=1" in normalized:
            return FakeCursor(rows=self.public_listings)
        if "SELECT id FROM accounts WHERE email = %s" in normalized:
            return FakeCursor(row={"id": 29})
        if "FROM listings WHERE id = %s AND farmer_id = %s" in normalized:
            if self.listing and params == (
                self.listing["id"],
                self.listing["farmer_id"],
            ):
                return FakeCursor(row=self.listing)
            return FakeCursor()
        if "FROM listings WHERE id = %s" in normalized:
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
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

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

    def set_workflow_inquiry(
        self, status="Pending", requested_kg=50.0, quantity_kg=180.0, stock_reserved=0
    ):
        self.database.workflow_inquiry = {
            "id": 5,
            "listing_id": 8,
            "requested_kg": requested_kg,
            "status": status,
            "stock_reserved": stock_reserved,
            "buyer_id": 7,
        }
        self.database.workflow_listing = {
            "farmer_id": 1,
            "quantity_kg": quantity_kg,
            "status": "Available" if quantity_kg > 0 else "Sold Out",
        }

    def test_farmer_routes_require_authentication(self):
        response = self.client.get("/new")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_farmer_post_alias_reaches_the_listing_form(self):
        self.set_account("Farmer", 1)
        response = self.client.get("/farmer/post")
        self.assertEqual(response.status_code, 200)

    def test_buyer_cannot_access_farmer_edit_route(self):
        self.set_account("Buyer", 2)
        response = self.client.get("/listing/8/edit")
        self.assertEqual(response.status_code, 403)
        self.assertIn(b"This page is reserved", response.data)

    def test_unknown_page_uses_branded_not_found_page(self):
        response = self.client.get("/this-page-does-not-exist")
        self.assertEqual(response.status_code, 404)
        self.assertIn(b"Looks like this page wandered off", response.data)
        self.assertIn(b"Back to the marketplace", response.data)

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

    def test_anonymous_listing_detail_hides_farmer_phone_and_formats_date(self):
        self.database.listing = sample_listing()
        self.database.listing["created_at"] = "2026-12-24 07:01:21"
        response = self.client.get("/listing/8")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"0700000000", response.data)
        self.assertIn(b"December 24, 2026 at 07:01 AM", response.data)

    def test_buyer_can_view_farmer_phone_after_sign_in(self):
        self.set_account("Buyer", 7)
        self.database.listing = sample_listing()
        response = self.client.get("/listing/8")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"0700000000", response.data)

    def test_listing_image_bytes_are_saved_with_the_listing(self):
        self.set_account("Farmer", 1)
        jpeg = b"\xff\xd8\xff" + b"sample-jpeg-data"
        response = self.client.post(
            "/new",
            data={
                "csrf_token": "test-csrf-token",
                "crop_name": "Tomatoes",
                "district": "Kandy",
                "quantity_kg": "20",
                "price_per_kg": "250",
                "notes": "",
                "image": (BytesIO(jpeg), "tomatoes.jpg"),
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.database.created_listing[-2].endswith(".jpg"))
        self.assertEqual(self.database.created_listing[-1], jpeg)

    def test_listing_image_route_serves_bytes_from_database(self):
        self.database.image_data = b"\xff\xd8\xffpersisted-jpeg"
        response = self.client.get("/uploads/harvest-photo.jpg")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/jpeg")
        self.assertEqual(response.data, self.database.image_data)

    def test_marketplace_renders_image_element_for_uploaded_photo(self):
        listing = sample_listing()
        listing["image_filename"] = "stored-tomatoes.jpg"
        self.database.public_listings = [listing]
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'<img', response.data)
        self.assertIn(b"/uploads/stored-tomatoes.jpg", response.data)

    def test_editing_listing_replaces_persisted_image_bytes(self):
        self.set_account("Farmer", 1)
        self.database.listing = sample_listing()
        jpeg = b"\xff\xd8\xff" + b"replacement-jpeg"
        response = self.client.post(
            "/listing/8/edit",
            data={
                "csrf_token": "test-csrf-token",
                "crop_name": "Mango",
                "district": "Kandy",
                "quantity_kg": "100",
                "price_per_kg": "350",
                "status": "Available",
                "notes": "",
                "image": (BytesIO(jpeg), "mango.jpg"),
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.database.updated_listing[6].endswith(".jpg"))
        self.assertEqual(self.database.updated_listing[7], jpeg)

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

    def test_confirm_reserves_requested_quantity(self):
        self.set_account("Farmer", 1)
        self.set_workflow_inquiry()
        response = self.client.post(
            "/inquiry/5/confirm", data={"csrf_token": "test-csrf-token"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.database.stock_update,
            ("reserve", (130.0, "Available", 8, 1, 50.0)),
        )
        self.assertEqual(self.database.workflow_inquiry["status"], "Confirmed")
        self.assertEqual(self.database.workflow_inquiry["stock_reserved"], 1)

    def test_confirming_exact_remaining_stock_marks_listing_sold_out(self):
        self.set_account("Farmer", 1)
        self.set_workflow_inquiry(quantity_kg=50.0)
        response = self.client.post(
            "/inquiry/5/confirm", data={"csrf_token": "test-csrf-token"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.database.stock_update,
            ("reserve", (0.0, "Sold Out", 8, 1, 50.0)),
        )

    def test_confirmation_is_refused_when_remaining_stock_is_insufficient(self):
        self.set_account("Farmer", 1)
        self.set_workflow_inquiry(quantity_kg=30.0)
        response = self.client.post(
            "/inquiry/5/confirm", data={"csrf_token": "test-csrf-token"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(self.database.stock_update)
        self.assertEqual(self.database.workflow_inquiry["status"], "Pending")
        self.assertGreater(self.database.rollbacks, 0)

    def test_farmer_can_undo_confirmation_and_restore_reserved_stock(self):
        self.set_account("Farmer", 1)
        self.set_workflow_inquiry(
            status="Confirmed", quantity_kg=130.0, stock_reserved=1
        )
        response = self.client.post(
            "/inquiry/5/undo-confirmation",
            data={"csrf_token": "test-csrf-token"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            self.database.stock_update,
            ("restore", (50.0, 8, 1)),
        )
        self.assertEqual(self.database.workflow_inquiry["status"], "Pending")
        self.assertEqual(self.database.workflow_inquiry["stock_reserved"], 0)

    def test_farmer_views_undo_and_pickup_actions_for_confirmed_request(self):
        self.set_account("Farmer", 1)
        self.database.listing = sample_listing()
        self.database.inquiries = [
            {
                "id": 5,
                "listing_id": 8,
                "buyer_name": "Buyer Person",
                "contact_phone": "0700000000",
                "requested_kg": 50,
                "message": "",
                "status": "Confirmed",
                "created_at": "2026-01-01",
                "stock_reserved": 1,
            }
        ]
        response = self.client.get("/listing/8")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"/inquiry/5/undo-confirmation", response.data)
        self.assertIn(b"/inquiry/5/pickup-arranged", response.data)

    def test_farmer_cannot_undo_after_pickup_is_arranged(self):
        self.set_account("Farmer", 1)
        self.set_workflow_inquiry(
            status="Pickup arranged", quantity_kg=130.0, stock_reserved=1
        )
        response = self.client.post(
            "/inquiry/5/undo-confirmation",
            data={"csrf_token": "test-csrf-token"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(self.database.stock_update)
        self.assertEqual(self.database.workflow_inquiry["status"], "Pickup arranged")

    def test_farmer_arranges_pickup_then_buyer_completes_request(self):
        self.set_account("Farmer", 1)
        self.set_workflow_inquiry(
            status="Confirmed", quantity_kg=130.0, stock_reserved=1
        )
        response = self.client.post(
            "/inquiry/5/pickup-arranged",
            data={"csrf_token": "test-csrf-token"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.database.workflow_inquiry["status"], "Pickup arranged")

        self.set_account("Buyer", 7)
        response = self.client.post(
            "/inquiry/5/complete", data={"csrf_token": "test-csrf-token"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.database.workflow_inquiry["status"], "Completed")

    def test_buyer_dashboard_offers_completion_after_pickup_is_arranged(self):
        self.set_account("Buyer", 7)
        self.database.inquiries = [
            {
                "id": 5,
                "listing_id": 8,
                "requested_kg": 50,
                "message": "",
                "status": "Pickup arranged",
                "listing_status": "Available",
                "created_at": "2026-01-01",
                "crop_name": "Mango",
                "district": "Kandy",
            }
        ]
        response = self.client.get("/buyer/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"/inquiry/5/complete", response.data)
        self.assertIn(b"Confirm received", response.data)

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

    def test_new_farmer_dashboard_has_zero_counts_and_next_steps(self):
        self.set_account("Farmer", 1)
        response = self.client.get("/farmer/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Your listings", response.data)
        self.assertIn(b"Buyer requests", response.data)
        self.assertIn(b"Create your first listing", response.data)
        self.assertIn(b"No requests yet", response.data)
        self.assertEqual(response.data.count(b'class="stat-value">'), 4)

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

    def test_listing_image_migration_adds_nullable_blob_column(self):
        class ImageSchemaDatabase:
            def __init__(self):
                self.statements = []

            def execute(self, query, params=()):
                normalized = " ".join(query.split())
                self.statements.append((normalized, params))
                if "FROM information_schema.tables" in normalized:
                    return FakeCursor(row={"TABLE_NAME": "listings"})
                if normalized == "SHOW COLUMNS FROM listings":
                    return FakeCursor(
                        rows=[{"Field": "image_filename"}, {"Field": "id"}]
                    )
                return FakeCursor()

            def commit(self):
                self.committed = True

            def rollback(self):
                self.rolled_back = True

            def close(self):
                pass

        fake_db = ImageSchemaDatabase()
        with patch.object(
            migrate_listing_images, "get_connection", return_value=fake_db
        ):
            migrate_listing_images.migrate()

        self.assertIn(
            (
                "ALTER TABLE listings ADD COLUMN image_data LONGBLOB NULL",
                (),
            ),
            fake_db.statements,
        )
        self.assertTrue(fake_db.committed)

    def test_inquiry_workflow_migration_adds_stock_reservation_flag(self):
        class WorkflowSchemaDatabase:
            def __init__(self):
                self.statements = []

            def execute(self, query, params=()):
                normalized = " ".join(query.split())
                self.statements.append((normalized, params))
                if "FROM information_schema.tables" in normalized:
                    return FakeCursor(row={"TABLE_NAME": "inquiries"})
                if normalized == "SHOW COLUMNS FROM inquiries":
                    return FakeCursor(rows=[{"Field": "id"}, {"Field": "status"}])
                return FakeCursor()

            def commit(self):
                self.committed = True

            def rollback(self):
                self.rolled_back = True

            def close(self):
                pass

        fake_db = WorkflowSchemaDatabase()
        with patch.object(
            migrate_inquiry_workflow, "get_connection", return_value=fake_db
        ):
            migrate_inquiry_workflow.migrate()

        self.assertIn(
            (
                "ALTER TABLE inquiries ADD COLUMN stock_reserved TINYINT(1) NOT NULL DEFAULT 0",
                (),
            ),
            fake_db.statements,
        )
        self.assertTrue(fake_db.committed)


if __name__ == "__main__":
    unittest.main()
