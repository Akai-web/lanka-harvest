<div align="center">

<img src="static/images/lankaharvest-logo.png" alt="Lanka Harvest logo" width="170">

# Lanka Harvest

### A local marketplace connecting Sri Lankan farmers and fresh-produce buyers.

Discover harvests, compare prices, and contact farmers directly to arrange pickup.

<br>

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-black?style=for-the-badge&logo=flask&logoColor=white)
![MySQL](https://img.shields.io/badge/Database-MySQL-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-Templates-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-Custom%20styling-1572B6?style=for-the-badge&logo=css3&logoColor=white)

</div>

---

## About the project

**Lanka Harvest** is a Sri Lankan produce marketplace and price-comparison board. Farmers can publish harvest listings with prices and availability, while buyers can browse local produce and send pickup inquiries.

## What you can do

| For farmers | For buyers |
| --- | --- |
| Add and manage harvest listings | Browse and search available produce |
| Share quantity, price, district, and notes | Filter by district and sort by price or quantity |
| Upload a listing photo | Compare listings and contact sellers |

## Built with

- **Python** and **Flask** for the web application
- **HTML** templates and custom **CSS** for the interface
- **MySQL** for listings and buyer inquiries

## Run it locally

**Requirements:** Python 3.11 or newer, MySQL Server, and Windows PowerShell. MySQL Workbench is optional; it is a client for managing MySQL, not the database server itself.

Create the `rwps_db` schema in Workbench if it does not already exist:

```sql
CREATE DATABASE IF NOT EXISTS rwps_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
```

Copy `.env.example` to `.env`, then set `MYSQLHOST`, `MYSQLPORT`, `MYSQLDATABASE`, `MYSQLUSER`, and `MYSQLPASSWORD` to match your MySQL connection. Keep `.env` private and out of Git. `database.py` loads this project-local `.env` explicitly; TLS settings in it take precedence over matching process environment settings. TLS is always enabled and certificate verification is on by default; set `MYSQL_SSL_CA` to a CA certificate file path if your provider uses a custom CA.

For a temporary demo or migration against a trusted Railway endpoint with a self-signed proxy certificate, add `MYSQL_SSL_VERIFY=false` to `.env` (or use `MYSQL_SSL_MODE=REQUIRED_NO_VERIFY`). This disables certificate and hostname verification but **does not disable TLS encryption**. Use it only when needed; without certificate verification, a network attacker could impersonate the server. Remove the override or use `MYSQL_SSL_VERIFY=true` when you have a trusted CA certificate.

From the project directory, install dependencies and run the app:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your database connection details before continuing.
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

The application expects its tables to have been created by an administrator; its runtime user only needs data permissions. `python database.py` is an optional local setup utility that creates tables and seeds legacy sample listings, and therefore requires DDL permissions. For curated demo data, run `python seed_sample_data.py` after schema setup; it refuses to seed if either table already contains rows. Locally uploaded images are stored in `static/uploads/`.

To keep existing SQLite listings and inquiries, back up `lanka_harvest.db`, set `.env` to the MySQL connection, and run this **before** starting the app:

```powershell
python migrate_sqlite_to_mysql.py
```

The migration preserves record IDs and refuses to write if the MySQL tables already contain data. It copies image filenames, not the image files; move the photos separately if you need to keep them.

If PowerShell blocks virtual-environment activation, run the commands directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe database.py
.\.venv\Scripts\python.exe app.py
```

## Project structure

```text
lanka-harvest/
├── app.py                 # Flask routes and application
├── database.py            # MySQL schema and sample data
├── migrate_sqlite_to_mysql.py # One-time SQLite data migration
├── seed_sample_data.py    # Safe demo listings and inquiries
├── requirements.txt       # Python dependencies
├── templates/             # HTML pages
├── static/
│   ├── css/               # Stylesheets
│   ├── images/            # Project images
│   └── uploads/           # Listing photos
└── docs/                  # Project notes
```

## Important notes

- The app has no authentication or authorization. Anyone who can reach it can use listing and inquiry management actions.
- Local image uploads are not backed up or shared automatically.
- Check any competition or submission rules before hosting the app.

## Push to GitHub

Create an empty GitHub repository, then run these commands from the project directory. Replace the URL with your repository's HTTPS or SSH URL:

```powershell
git init
git add .
git status
git commit -m "Prepare Lanka Harvest"
git branch -M main
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```

The ignore rules keep the virtual environment, Python caches, local database files, `.env` secrets, and uploaded files out of Git while retaining `static/uploads/.gitkeep`.

### Deploy on Vercel with Railway MySQL

`app.py` exposes the Flask application as `app`, and `vercel.json` configures routing. A MySQL server running on your computer is not reachable by Vercel. Create a hosted MySQL service in [Railway](https://docs.railway.com/databases/mysql), then enable **Settings → Networking → Public Access** to get its TCP proxy hostname and port. Railway notes that traffic through the TCP proxy can incur network-egress charges.

Connect to the Railway public endpoint as `root` only for one-time setup. The client prompts for the password; do not put it in the command:

```powershell
mysql --host=hopper.proxy.rlwy.net --port=57271 --user=root --password --ssl-mode=REQUIRED
```

In the SQL below, replace `railway` with the actual `MYSQLDATABASE` value from Railway if it differs:

```sql
CREATE DATABASE IF NOT EXISTS railway
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE railway;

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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE USER 'lankaharvest_app'@'%'
    IDENTIFIED BY '<set-a-new-secret-privately>'
    REQUIRE SSL;

GRANT SELECT, INSERT, UPDATE, DELETE
    ON railway.* TO 'lankaharvest_app'@'%';

SHOW GRANTS FOR 'lankaharvest_app'@'%';
```

In Vercel, add `MYSQLHOST`, `MYSQLPORT`, `MYSQLDATABASE`, `MYSQLUSER`, and `MYSQLPASSWORD`. Use the Railway **public** hostname and port, the database name you confirmed, `lankaharvest_app`, and its password set privately in Vercel. The app does not read `MYSQL_ROOT_PASSWORD`, `MYSQL_URL`, or `MYSQL_PUBLIC_URL`. Optional TLS settings are `MYSQL_SSL_CA`, `MYSQL_SSL_VERIFY`, or `MYSQL_SSL_MODE`; verification is strict by default. Only use `MYSQL_SSL_VERIFY=false` or `MYSQL_SSL_MODE=REQUIRED_NO_VERIFY` temporarily for a trusted demo/migration if the proxy certificate cannot be verified.

To migrate existing local SQLite records, set the same Railway variables in your ignored local `.env` and run `python migrate_sqlite_to_mysql.py` once. The migration requires the tables above to exist and be empty. **Do not run `python database.py` or start the app first**: `database.py` seeds sample listings, and the migration refuses a non-empty target. **Uploaded photos are stored on Vercel's temporary filesystem and will not persist across restarts or redeploys; use separate persistent object storage for them.**

If the database should instead contain demo content, run `python seed_sample_data.py` after tables exist and only while both tables are empty. Do not run it after migrating or seeding other listings.

---

<div align="center">

Made with 🌱 for Sri Lankan farmers and communities.

</div>
