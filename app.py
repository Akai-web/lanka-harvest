import os
import sqlite3
import tempfile
from uuid import uuid4
from pathlib import Path

from flask import (
    Flask,
    g,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)

from database import DB_PATH, init_db

# Resolve the database path relative to this application.
BASE_DIR = Path(__file__).resolve().parent
if os.environ.get("VERCEL") == "1":
    UPLOAD_FOLDER = Path(tempfile.gettempdir()) / "lankaharvest-uploads"
else:
    UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"

# Configure the Flask application and its session secret.
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-in-prod")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

# Add the image column to existing databases and create missing tables.
init_db()


# Reuse one SQLite connection for the current application context.
def get_db():
    if "db" not in g:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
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
        sql += " AND (LOWER(crop_name) LIKE ? OR LOWER(farmer_name) LIKE ? OR LOWER(notes) LIKE ?)"
        pattern = f"%{q.lower()}%"
        params.extend([pattern, pattern, pattern])

    if district:
        sql += " AND district = ?"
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


# Validate and create a new harvest listing.
@app.route("/new", methods=["GET", "POST"])
def new_listing():
    errors = []
    form_data = {}

    if request.method == "POST":
        form_data = {
            "farmer_name": request.form.get("farmer_name", "").strip(),
            "contact_phone": request.form.get("contact_phone", "").strip(),
            "crop_name": request.form.get("crop_name", "").strip(),
            "district": request.form.get("district", "").strip(),
            "quantity_kg": request.form.get("quantity_kg", "").strip(),
            "price_per_kg": request.form.get("price_per_kg", "").strip(),
            "notes": request.form.get("notes", "").strip(),
        }

        if not form_data["farmer_name"]:
            errors.append("Farmer full name is required.")
        if not form_data["contact_phone"]:
            errors.append("Contact phone number is required.")    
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
                        farmer_name, contact_phone, crop_name, district,
                        quantity_kg, price_per_kg, status, notes, image_filename
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 'Available', ?, ?)
                    """,
                    (
                        form_data["farmer_name"],
                        form_data["contact_phone"],
                        form_data["crop_name"],
                        form_data["district"],
                        qty_val,
                        price_val,
                        form_data["notes"],
                        image_filename,
                    ),
                )
                db.commit()
            except sqlite3.Error:
                remove_listing_image(image_filename)
                raise
            return redirect(url_for("index"))
    return render_template("form.html", listing=None, form_data=form_data, errors=errors)


# Show a listing and accept buyer inquiries for it.
@app.route("/listing/<int:listing_id>", methods=["GET", "POST"])
def listing_detail(listing_id):
    db = get_db()
    listing = db.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
    if listing is None:
        return "Harvest listing not found.", 404

    inquiry_errors = []
    inquiry_data = {}

    if request.method == "POST":
        inquiry_data = {
            "buyer_name": request.form.get("buyer_name", "").strip(),
            "contact_phone": request.form.get("contact_phone", "").strip(),
            "requested_kg": request.form.get("requested_kg", "").strip(),
            "message": request.form.get("message", "").strip(),
        }

        if not inquiry_data["buyer_name"]:
            inquiry_errors.append("Buyer name is required.")
        if not inquiry_data["contact_phone"]:
            inquiry_errors.append("Contact phone is required.")    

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
                    listing_id, buyer_name, contact_phone, requested_kg, message, status
                )
                VALUES (?, ?, ?, ?, ?, 'Pending')
                """,
                (
                    listing_id,
                    inquiry_data["buyer_name"],
                    inquiry_data["contact_phone"],
                    req_kg_val,
                    inquiry_data["message"],
                ),
            )
            db.commit()                     
            return redirect(url_for("listing_detail", listing_id=listing_id))
    inquiries = db.execute(
        "SELECT * FROM inquiries WHERE listing_id = ? ORDER BY id DESC",
        (listing_id,),
    ).fetchall()

    return render_template(
        "detail.html",
        listing=listing,
        inquiries=inquiries,
        inquiry_errors=inquiry_errors,
        inquiry_data=inquiry_data,
    )


# Confirm a pending inquiry and return to its listing.
@app.route("/inquiry/<int:inquiry_id>/confirm", methods=["POST"])
def confirm_inquiry(inquiry_id):
    db = get_db()
    inquiry = db.execute(
        "SELECT id, listing_id FROM inquiries WHERE id = ?", (inquiry_id,)
    ).fetchone()
    if inquiry is None:
        return "Inquiry not found.", 404

    db.execute(
        "UPDATE inquiries SET status = 'Confirmed' WHERE id = ? AND status = 'Pending'",
        (inquiry_id,),
    )
    db.commit()
    return redirect(url_for("listing_detail", listing_id=inquiry["listing_id"]))


# Validate and save changes to an existing listing.
@app.route("/listing/<int:listing_id>/edit", methods=["GET", "POST"])
def edit_listing(listing_id):
    db = get_db()
    listing = db.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
    if listing is None:
        return "Harvest listing not found.", 404

    errors = []
    form_data = dict(listing)

    if request.method == "POST":
        form_data = {
            "farmer_name": request.form.get("farmer_name", "").strip(),
            "contact_phone": request.form.get("contact_phone", "").strip(),
            "crop_name": request.form.get("crop_name", "").strip(),
            "district": request.form.get("district", "").strip(),
            "quantity_kg": request.form.get("quantity_kg", "").strip(),
            "price_per_kg": request.form.get("price_per_kg", "").strip(),
            "status": request.form.get("status", "Available").strip(),
            "notes": request.form.get("notes", "").strip(),
        }

        if not form_data["farmer_name"]:
            errors.append("Farmer full name is required.")
        if not form_data["contact_phone"]:
            errors.append("Contact phone number is required.")    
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
                    SET farmer_name = ?, contact_phone = ?, crop_name = ?, district = ?,
                        quantity_kg = ?, price_per_kg = ?, status = ?, notes = ?,
                        image_filename = ?
                    WHERE id = ?
                    """,
                    (
                        form_data["farmer_name"],
                        form_data["contact_phone"],
                        form_data["crop_name"],
                        form_data["district"],
                        qty_val,
                        price_val,
                        form_data["status"],
                        form_data["notes"],
                        image_filename,
                        listing_id,
                    ),
                )
                db.commit()
            except sqlite3.Error:
                if image_filename != listing["image_filename"]:
                    remove_listing_image(image_filename)
                raise

            if image_filename != listing["image_filename"]:
                remove_listing_image(listing["image_filename"])
            return redirect(url_for("listing_detail", listing_id=listing_id))
    return render_template("form.html", listing=listing, form_data=form_data, errors=errors)


# Remove a listing and its related inquiries.
@app.route("/listing/<int:listing_id>/delete", methods=["POST"])
def delete_listing(listing_id):
    db = get_db()
    listing = db.execute(
        "SELECT id, image_filename FROM listings WHERE id = ?", (listing_id,)
    ).fetchone()
    if listing is None:
        return "Harvest listing not found.", 404

    db.execute("DELETE FROM inquiries WHERE listing_id = ?", (listing_id,))
    db.execute("DELETE FROM listings WHERE id = ?", (listing_id,))
    db.commit()
    remove_listing_image(listing["image_filename"])
    return redirect(url_for("index"))


# Start Flask's development server when run directly.
if __name__ == "__main__":
    app.run(debug=True)