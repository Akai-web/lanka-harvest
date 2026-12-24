import os
import tempfile
import hmac
import re
import secrets
from datetime import timedelta
from functools import wraps
from uuid import uuid4
from pathlib import Path
from urllib.parse import urlsplit

import pymysql
from flask import (
    Flask,
    abort,
    g,
    redirect,
    render_template,
    request,
    session,
    send_from_directory,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from database.database import get_connection

# Resolve local upload storage relative to this application.
BASE_DIR = Path(__file__).resolve().parent
if os.environ.get("VERCEL") == "1":
    UPLOAD_FOLDER = Path(tempfile.gettempdir()) / "lankaharvest-uploads"
else:
    UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"

# Configure the Flask application and its session secret.
app = Flask(__name__)
secret_key = os.environ.get("SECRET_KEY")
if os.environ.get("VERCEL") == "1" and not secret_key:
    raise RuntimeError("Set SECRET_KEY in the Vercel project environment.")
app.config["SECRET_KEY"] = secret_key or "local-development-only-secret"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("VERCEL") == "1"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


def current_user():
    return getattr(g, "current_user", None)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            next_path = request.full_path if request.query_string else request.path
            return redirect(url_for("login", next=next_path))
        return view(*args, **kwargs)

    return wrapped


def role_required(role):
    def decorate(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = current_user()
            if user is None:
                next_path = request.full_path if request.query_string else request.path
                return redirect(url_for("login", next=next_path))
            if user["role"] != role:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorate


def _safe_next_path(value):
    if not value:
        return None
    parsed = urlsplit(value)
    if (
        parsed.scheme
        or parsed.netloc
        or not value.startswith("/")
        or value.startswith("//")
        or "\\" in value
    ):
        return None
    return value


def _valid_email(value):
    return bool(
        value
        and len(value) <= 254
        and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value)
    )


@app.before_request
def load_user_and_validate_csrf():
    g.current_user = None
    account_id = session.get("account_id")
    if account_id is not None:
        g.current_user = get_db().execute(
            """
            SELECT id, email, role, display_name, contact_phone
            FROM accounts
            WHERE id = %s
            """,
            (account_id,),
        ).fetchone()
        if g.current_user is None:
            session.clear()

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)

    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        supplied = request.form.get("csrf_token") or request.headers.get(
            "X-CSRF-Token", ""
        )
        if not hmac.compare_digest(session["csrf_token"], supplied):
            abort(400, description="Invalid or missing CSRF token.")


@app.context_processor
def inject_template_helpers():
    return {"current_user": current_user, "csrf_token": lambda: session["csrf_token"]}


# Reuse one MySQL connection for the current application context.
def get_db():
    if "db" not in g:
        g.db = get_connection()
    return g.db


# Close the context's database connection after each request.
@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# Validate the extension and file signature so renamed non-images are rejected.
def validate_listing_image(upload):
    if upload is None or not upload.filename:
        return None, None

    extension = Path(upload.filename).suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png", ".gif", ".webp"}:
        return None, "Choose a PNG, JPG, GIF, or WEBP image."

    header = upload.stream.read(12)
    upload.stream.seek(0)
    if extension in {".jpg", ".jpeg"}:
        is_valid = header.startswith(b"\xff\xd8\xff")
    elif extension == ".png":
        is_valid = header.startswith(b"\x89PNG\r\n\x1a\n")
    elif extension == ".gif":
        is_valid = header.startswith((b"GIF87a", b"GIF89a"))
    else:
        is_valid = header.startswith(b"RIFF") and header[8:12] == b"WEBP"

    if not is_valid:
        return None, "The selected file is not a valid image."
    return extension, None


# Store uploads under generated names instead of trusting client filenames.
def store_listing_image(upload, extension):
    if extension is None:
        return None

    filename = f"{uuid4().hex}{extension}"
    upload_folder = Path(app.config["UPLOAD_FOLDER"])
    upload_folder.mkdir(parents=True, exist_ok=True)
    upload.save(upload_folder / filename)
    return filename


# Accept only generated basenames before removing a stored upload.
def remove_listing_image(filename):
    if not filename:
        return
    if Path(filename).name != filename:
        raise ValueError("Invalid stored listing image filename.")

    image_path = Path(app.config["UPLOAD_FOLDER"]) / filename
    if image_path.is_file():
        image_path.unlink()


# Show the marketplace with optional search, district, and sort filters.
@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    district = request.args.get("district", "").strip()
    sort = request.args.get("sort", "newest").strip()

    sql = "SELECT * FROM listings WHERE 1=1"
    params = []

    if q:
        sql += " AND (LOWER(crop_name) LIKE %s OR LOWER(farmer_name) LIKE %s OR LOWER(notes) LIKE %s)"
        pattern = f"%{q.lower()}%"
        params.extend([pattern, pattern, pattern])

    if district:
        sql += " AND district = %s"
        params.append(district)

    if sort == "price_asc":
        sql += " ORDER BY price_per_kg ASC, id DESC"
    elif sort == "price_desc":
        sql += " ORDER BY price_per_kg DESC, id DESC"
    elif sort == "qty_desc":
        sql += " ORDER BY quantity_kg DESC, id DESC"
    else:
        sql += " ORDER BY id DESC"

    db = get_db()
    listings = db.execute(sql, params).fetchall()

    return render_template(
        "index.html",
        listings=listings,
        q=q,
        district=district,
        sort=sort,
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    errors = []
    form_data = {}

    if request.method == "POST":
        form_data = {
            "display_name": request.form.get("display_name", "").strip(),
            "email": request.form.get("email", "").strip().lower(),
            "contact_phone": request.form.get("contact_phone", "").strip(),
            "role": request.form.get("role", "").strip(),
        }
        password = request.form.get("password", "")

        if not form_data["display_name"]:
            errors.append("Name is required.")
        elif len(form_data["display_name"]) > 255:
            errors.append("Name must be 255 characters or fewer.")
        if not _valid_email(form_data["email"]):
            errors.append("Enter a valid email address.")
        if not form_data["contact_phone"]:
            errors.append("Contact phone is required.")
        elif len(form_data["contact_phone"]) > 50:
            errors.append("Contact phone must be 50 characters or fewer.")
        if form_data["role"] not in {"Farmer", "Buyer"}:
            errors.append("Choose Farmer or Buyer as your account type.")
        if len(password) < 12 or len(password) > 1024:
            errors.append("Password must be between 12 and 1024 characters.")

        if not errors:
            db = get_db()
            try:
                db.execute(
                    """
                    INSERT INTO accounts (
                        email, password_hash, role, display_name, contact_phone
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        form_data["email"],
                        generate_password_hash(password),
                        form_data["role"],
                        form_data["display_name"],
                        form_data["contact_phone"],
                    ),
                )
                db.commit()
            except pymysql.err.IntegrityError as error:
                db.rollback()
                if error.args and error.args[0] == 1062:
                    errors.append("An account with that email already exists.")
                else:
                    raise
            else:
                account = db.execute(
                    "SELECT id FROM accounts WHERE email = %s",
                    (form_data["email"],),
                ).fetchone()
                session.clear()
                session["account_id"] = account["id"]
                session["csrf_token"] = secrets.token_urlsafe(32)
                session.permanent = True
                return redirect(url_for("dashboard"))

    return render_template("auth.html", mode="register", errors=errors, form_data=form_data)


@app.route("/login", methods=["GET", "POST"])
def login():
    errors = []
    email = ""
    next_path = _safe_next_path(request.values.get("next"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        account = get_db().execute(
            "SELECT id, password_hash FROM accounts WHERE email = %s",
            (email,),
        ).fetchone()
        if (
            account is None
            or len(password) > 1024
            or not check_password_hash(account["password_hash"], password)
        ):
            errors.append("Email or password is incorrect.")
        else:
            session.clear()
            session["account_id"] = account["id"]
            session["csrf_token"] = secrets.token_urlsafe(32)
            session.permanent = True
            return redirect(next_path or url_for("dashboard"))

    return render_template(
        "auth.html",
        mode="login",
        errors=errors,
        form_data={},
        email=email,
        next_path=next_path or "",
    )


@app.route("/logout", methods=["POST"])
def logout():
    if current_user() is None:
        return redirect(url_for("index"))
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    endpoint = (
        "farmer_dashboard"
        if current_user()["role"] == "Farmer"
        else "buyer_dashboard"
    )
    return redirect(url_for(endpoint))


@app.route("/farmer/dashboard")
@role_required("Farmer")
def farmer_dashboard():
    db = get_db()
    listings = db.execute(
        """
        SELECT l.*,
               COUNT(i.id) AS inquiry_count,
               COALESCE(SUM(i.requested_kg), 0) AS requested_kg_total,
               COALESCE(SUM(i.status = 'Pending'), 0) AS pending_count,
               COALESCE(SUM(i.status = 'Confirmed'), 0) AS confirmed_count
        FROM listings AS l
        LEFT JOIN inquiries AS i ON i.listing_id = l.id
        WHERE l.farmer_id = %s
        GROUP BY l.id
        ORDER BY l.id DESC
        """,
        (current_user()["id"],),
    ).fetchall()
    inquiries = db.execute(
        """
        SELECT i.*, l.crop_name, l.district
        FROM inquiries AS i
        JOIN listings AS l ON l.id = i.listing_id
        WHERE l.farmer_id = %s
        ORDER BY i.id DESC
        """,
        (current_user()["id"],),
    ).fetchall()
    return render_template(
        "farmer_dashboard.html", listings=listings, inquiries=inquiries
    )


@app.route("/buyer/dashboard")
@role_required("Buyer")
def buyer_dashboard():
    inquiries = get_db().execute(
        """
        SELECT i.*, l.crop_name, l.district, l.status AS listing_status
        FROM inquiries AS i
        JOIN listings AS l ON l.id = i.listing_id
        WHERE i.buyer_id = %s
        ORDER BY i.id DESC
        """,
        (current_user()["id"],),
    ).fetchall()
    return render_template("buyer_dashboard.html", inquiries=inquiries)


# Validate and create a new harvest listing.
@app.route("/new", methods=["GET", "POST"])
@role_required("Farmer")
def new_listing():
    errors = []
    form_data = {}

    if request.method == "POST":
        form_data = {
            "crop_name": request.form.get("crop_name", "").strip(),
            "district": request.form.get("district", "").strip(),
            "quantity_kg": request.form.get("quantity_kg", "").strip(),
            "price_per_kg": request.form.get("price_per_kg", "").strip(),
            "notes": request.form.get("notes", "").strip(),
        }

        if not form_data["crop_name"]:
            errors.append("Crop or produce name is required.")    
        if not form_data["district"]:
            errors.append("Please select a district.")    

        qty_val = None
        price_val = None
        try:
            qty_val = float(form_data["quantity_kg"])
            if qty_val <= 0:
                errors.append("Quantity available must be greater than 0.")    
        except ValueError:
            errors.append("Quantity available must be a valid number.")     

        try:
            price_val = float(form_data["price_per_kg"])
            if price_val <= 0:
                errors.append("Price per kg must be greater than 0.")    
        except ValueError:
            errors.append("Price per kg must be a valid number.")     

        image_upload = request.files.get("image")
        image_extension, image_error = validate_listing_image(image_upload)
        if image_error:
            errors.append(image_error)

        if not errors:
            image_filename = store_listing_image(image_upload, image_extension)
            db = get_db()
            try:
                db.execute(
                    """
                    INSERT INTO listings (
                        farmer_id, farmer_name, contact_phone, crop_name, district,
                        quantity_kg, price_per_kg, status, notes, image_filename
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 'Available', %s, %s)
                    """,
                    (
                        current_user()["id"],
                        current_user()["display_name"],
                        current_user()["contact_phone"],
                        form_data["crop_name"],
                        form_data["district"],
                        qty_val,
                        price_val,
                        form_data["notes"],
                        image_filename,
                    ),
                )
                db.commit()
            except pymysql.MySQLError:
                remove_listing_image(image_filename)
                raise
            return redirect(url_for("index"))
    return render_template("form.html", listing=None, form_data=form_data, errors=errors)


# Show a listing and accept buyer inquiries for it.
@app.route("/listing/<int:listing_id>", methods=["GET", "POST"])
def listing_detail(listing_id):
    db = get_db()
    listing = db.execute("SELECT * FROM listings WHERE id = %s", (listing_id,)).fetchone()
    if listing is None:
        return "Harvest listing not found.", 404

    inquiry_errors = []
    inquiry_data = {}

    if request.method == "POST":
        if current_user() is None or current_user()["role"] != "Buyer":
            if current_user() is not None:
                abort(403)
            next_path = request.full_path if request.query_string else request.path
            return redirect(url_for("login", next=next_path))
        if listing["status"] != "Available" or listing["farmer_id"] is None:
            abort(409, description="This listing is not accepting inquiries.")

        inquiry_data = {
            "requested_kg": request.form.get("requested_kg", "").strip(),
            "message": request.form.get("message", "").strip(),
        }

        req_kg_val = None
        try:
            req_kg_val = float(inquiry_data["requested_kg"])
            if req_kg_val <= 0:
                inquiry_errors.append("Requested quantity must be greater than 0.")    
        except ValueError:
                inquiry_errors.append("Requested quantity must be a valid number.")   

        if not inquiry_errors:
            db.execute(
                """
                INSERT INTO inquiries (
                    listing_id, buyer_id, buyer_name, contact_phone,
                    requested_kg, message, status
                )
                VALUES (%s, %s, %s, %s, %s, %s, 'Pending')
                """,
                (
                    listing_id,
                    current_user()["id"],
                    current_user()["display_name"],
                    current_user()["contact_phone"],
                    req_kg_val,
                    inquiry_data["message"],
                ),
            )
            db.commit()                     
            return redirect(url_for("listing_detail", listing_id=listing_id))
    is_owner = (
        current_user() is not None
        and current_user()["role"] == "Farmer"
        and current_user()["id"] == listing["farmer_id"]
    )
    inquiries = []
    if is_owner:
        inquiries = db.execute(
            "SELECT * FROM inquiries WHERE listing_id = %s ORDER BY id DESC",
            (listing_id,),
        ).fetchall()

    return render_template(
        "detail.html",
        listing=listing,
        inquiries=inquiries,
        is_owner=is_owner,
        inquiry_errors=inquiry_errors,
        inquiry_data=inquiry_data,
    )


# Confirm a pending inquiry and return to its listing.
@app.route("/inquiry/<int:inquiry_id>/confirm", methods=["POST"])
@role_required("Farmer")
def confirm_inquiry(inquiry_id):
    db = get_db()
    inquiry = db.execute(
        """
        SELECT i.id, i.listing_id
        FROM inquiries AS i
        JOIN listings AS l ON l.id = i.listing_id
        WHERE i.id = %s AND l.farmer_id = %s
        """,
        (inquiry_id, current_user()["id"]),
    ).fetchone()
    if inquiry is None:
        return "Inquiry not found.", 404

    db.execute(
        """
        UPDATE inquiries
        SET status = 'Confirmed'
        WHERE id = %s AND status = 'Pending'
        """,
        (inquiry_id,),
    )
    db.commit()
    return redirect(url_for("listing_detail", listing_id=inquiry["listing_id"]))


# Validate and save changes to an existing listing.
@app.route("/listing/<int:listing_id>/edit", methods=["GET", "POST"])
@role_required("Farmer")
def edit_listing(listing_id):
    db = get_db()
    listing = db.execute(
        "SELECT * FROM listings WHERE id = %s AND farmer_id = %s",
        (listing_id, current_user()["id"]),
    ).fetchone()
    if listing is None:
        return "Harvest listing not found.", 404

    errors = []
    form_data = dict(listing)

    if request.method == "POST":
        form_data = {
            "crop_name": request.form.get("crop_name", "").strip(),
            "district": request.form.get("district", "").strip(),
            "quantity_kg": request.form.get("quantity_kg", "").strip(),
            "price_per_kg": request.form.get("price_per_kg", "").strip(),
            "status": request.form.get("status", "Available").strip(),
            "notes": request.form.get("notes", "").strip(),
        }

        if not form_data["crop_name"]:
            errors.append("Crop or produce name is required.")
        if not form_data["district"]:
            errors.append("Please select a district.")        
        if form_data["status"] not in ("Available", "Sold Out"):
            errors.append("Invalid listing status.")

        qty_val = None
        price_val = None
        try:
            qty_val = float(form_data["quantity_kg"])
            if qty_val <= 0:
                errors.append("Quantity available must be greater than 0.")
        except ValueError:
            errors.append("Quantity available must be a valid number.")

        try:
            price_val = float(form_data["price_per_kg"])
            if price_val <= 0:
                errors.append("Price per kg must be greater than 0.")
        except ValueError:
            errors.append("Price per kg must be a valid number.")     

        image_upload = request.files.get("image")
        image_extension, image_error = validate_listing_image(image_upload)
        if image_error:
            errors.append(image_error)

        if not errors:
            image_filename = store_listing_image(image_upload, image_extension)
            if image_filename is None:
                image_filename = listing["image_filename"]

            try:
                db.execute(
                    """
                    UPDATE listings
                    SET crop_name = %s, district = %s,
                        quantity_kg = %s, price_per_kg = %s, status = %s, notes = %s,
                        image_filename = %s
                    WHERE id = %s AND farmer_id = %s
                    """,
                    (
                        form_data["crop_name"],
                        form_data["district"],
                        qty_val,
                        price_val,
                        form_data["status"],
                        form_data["notes"],
                        image_filename,
                        listing_id,
                        current_user()["id"],
                    ),
                )
                db.commit()
            except pymysql.MySQLError:
                if image_filename != listing["image_filename"]:
                    remove_listing_image(image_filename)
                raise

            if image_filename != listing["image_filename"]:
                remove_listing_image(listing["image_filename"])
            return redirect(url_for("listing_detail", listing_id=listing_id))
    return render_template("form.html", listing=listing, form_data=form_data, errors=errors)


# Remove a listing and its related inquiries.
@app.route("/listing/<int:listing_id>/delete", methods=["POST"])
@role_required("Farmer")
def delete_listing(listing_id):
    db = get_db()
    listing = db.execute(
        """
        SELECT id, image_filename FROM listings
        WHERE id = %s AND farmer_id = %s
        """,
        (listing_id, current_user()["id"]),
    ).fetchone()
    if listing is None:
        return "Harvest listing not found.", 404

    db.execute("DELETE FROM inquiries WHERE listing_id = %s", (listing_id,))
    db.execute("DELETE FROM listings WHERE id = %s", (listing_id,))
    db.commit()
    remove_listing_image(listing["image_filename"])
    return redirect(url_for("index"))


# Start Flask's development server when run directly.
if __name__ == "__main__":
    app.run(debug=True)