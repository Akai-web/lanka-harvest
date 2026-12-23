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

Copy `.env.example` to `.env`, then set `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` to match your MySQL connection. Keep `.env` private and out of Git.
Use a dedicated MySQL account for the app with access limited to `rwps_db`; do not deploy using the MySQL `root` account.

From the project directory, install dependencies and initialize the schema:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your MySQL connection details before continuing.
python database.py
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

`database.py` creates the MySQL tables and seeds sample records if the listings table is empty. The app also initializes the schema at startup. Locally uploaded images are stored in `static/uploads/`. Existing data in an old SQLite database is not copied automatically.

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

In Railway MySQL, create `rwps_db` and a dedicated app user instead of using `root`:

```sql
CREATE DATABASE IF NOT EXISTS rwps_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

CREATE USER 'lanka_harvest_app'@'%'
    IDENTIFIED BY 'replace-with-a-new-unique-password';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, REFERENCES
    ON rwps_db.* TO 'lanka_harvest_app'@'%';
```

Use the Railway **public** hostname and port in Vercel's project environment variables, not Railway's private/internal hostname. Set `SECRET_KEY`, `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` (`rwps_db`). Never paste the new password into chat or commit it; store it only in Vercel's environment settings and your ignored local `.env`. If your provider requires a TLS CA certificate, set `MYSQL_SSL_CA` to its certificate path.

To migrate existing local SQLite records, point your local `.env` at the hosted database and run `python migrate_sqlite_to_mysql.py` once before serving traffic. The MySQL database then keeps listings and inquiries across Vercel restarts. Uploaded images still use temporary Vercel storage and can disappear; add persistent object storage when you're ready.

---

<div align="center">

Made with 🌱 for Sri Lankan farmers and communities.

</div>
