<p align="center">
  <img src="../static/images/lankaharvest-logo.png" alt="Lanka Harvest Logo" width="220" />
</p>

<h1 align="center">Lanka Harvest</h1>

<p align="center">
  <strong>A fresh produce marketplace connecting Sri Lankan farmers and buyers.</strong>
</p>

**Project link:** [https://lanka-harvest.vercel.app/](https://lanka-harvest.vercel.app/)

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=20&pause=1200&color=22C55E&center=true&vCenter=true&repeat=true&width=760&lines=Discover+Fresh+Harvests;Compare+Local+Produce+Prices;Connect+Farmers+with+Buyers" alt="Animated Lanka Harvest banner" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Project-Lanka%20Harvest-16a34a?style=for-the-badge" alt="Project" />
  <img src="https://img.shields.io/badge/Platform-Web%20Application-0ea5e9?style=for-the-badge" alt="Web Application" />
  <img src="https://img.shields.io/badge/Backend-Flask-111827?style=for-the-badge&logo=flask&logoColor=white" alt="Flask" />
  <img src="https://img.shields.io/badge/Database-MySQL-4479A1?style=for-the-badge&logo=mysql&logoColor=white" alt="MySQL" />
</p>

<p align="center">
  <a href="#project-overview">Overview</a> •
  <a href="#performance">Performance</a> •
  <a href="#problem-statement">Problem</a> •
  <a href="#participant-details">Participant</a> •
  <a href="#key-features">Features</a> •
  <a href="#system-architecture">Architecture</a> •
  <a href="#tech-stack">Tech Stack</a> •
  <a href="#project-structure">Structure</a> •
  <a href="#setup--installation">Setup</a> •
  <a href="#ai-disclosure">AI Disclosure</a>
</p>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:16a34a,50:22c55e,100:14532d&height=3&section=header" width="100%" />

---

## Project Overview

Lanka Harvest is a web marketplace for Sri Lankan fresh produce. Farmers can publish harvest listings with crop, quantity, district, price, availability, and photos. Buyers can discover and compare listings, then send pickup inquiries. Role-specific accounts, private inquiry workflows, and stock reservation help farmers and buyers manage requests through pickup.

---

## Performance

![GTmetrix performance report for Lanka Harvest](../static/images/gtmetrix-score.png)

GTmetrix Grade: **A** · Performance: **92%** · Structure: **100%**

LCP: **1.3s** · TBT: **0ms** · CLS: **0**

---

## Problem Statement

Sri Lankan farmers and fresh-produce buyers often find it difficult to discover each other and compare harvest availability or prices. Buyers may not know what is currently available in nearby districts, while farmers need a clear and accessible way to publish harvest details.

**Lanka Harvest** provides a simple web marketplace where farmers can publish harvest listings and buyers can search, filter, compare, and submit pickup inquiries.

---

## Participant Details

| Attribute | Details |
| :--- | :--- |
| **Participant Name** | H.P.G. Akain Sansilu Abeyrathna |
| **Grade** | Grade 9 |
| **School** | St. Thomas' College |
| **Project** | Lanka Harvest |

---

## Key Features

- **Marketplace discovery:** Browse fresh produce listings with crop, quantity, price, district, and availability.
- **Search and filters:** Search listings and filter them by district.
- **Flexible sorting:** Sort listings by newest, quantity, or price.
- **Farmer and Buyer accounts:** Register and sign in to separate role-specific dashboards.
- **Owner-only listing management:** Farmers can create, edit, and delete only their own listings.
- **Persistent image uploads:** Validated photo bytes are stored in MySQL so Vercel function instances can serve them on later requests.
- **Private buyer inquiries:** Only signed-in Buyers can send requests; request details are private to the listing Farmer and submitting Buyer.
- **Inquiry lifecycle and stock reservation:** Farmer confirmation reserves the requested quantity; farmers can undo before pickup, arrange pickup, and buyers confirm completion.
- **Inquiry management and stats:** Farmers see request details and per-listing inquiry totals.
- **Responsive interface:** Use a custom HTML and CSS interface across desktop and mobile screens.
- **Secure database access:** Connect to MySQL with environment-based configuration and TLS support.

---

## Screens

| Screen | Description |
| :--- | :--- |
| **Home / Marketplace** | Search and filter produce listings. |
| **Add / Edit Listing** | Enter crop, farmer, district, quantity, price, status, and photo details. |
| **Listing Details** | View listing information and submit or confirm buyer inquiries. |

---

## System Architecture

```text
Browser
   |
   | HTTP requests
   v
Flask Application (app.py)
   |
   | PyMySQL
   v
MySQL Database
   |
   +-- accounts
   +-- listings (farmer_id -> accounts.id)
   +-- inquiries (buyer_id -> accounts.id)
```

The application uses Flask routes to serve HTML templates and manage listings and inquiries. Database credentials, the session signing key, and local TLS options are loaded from environment variables or ignored `docs/.env`.

---

## Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | HTML5, CSS3, Jinja templates | Responsive marketplace interface |
| **Backend** | Python 3.11+, Flask | Routes, validation, and application logic |
| **Database** | MySQL / PyMySQL | Listings and buyer inquiries |
| **Configuration** | python-dotenv | Secure environment-variable loading |
| **Deployment** | Vercel | Serverless Flask hosting |
| **Database hosting** | Railway-compatible MySQL | Public or private MySQL deployment |

---

## Project Structure

```text
lanka-harvest/
├── app.py                       # Flask routes and application setup
├── database/
│   ├── database.py              # MySQL connection, schema, and seed helpers
│   ├── migrate_sqlite_to_mysql.py
│   ├── migrate_accounts.py      # Account/ownership schema migration
│   ├── migrate_listing_images.py # Persistent image BLOB column
│   ├── assign_legacy_owners.py  # Explicit old-record mapping
│   ├── legacy_ownership.example.csv
│   └── seed_sample_data.py
├── design/    
│   ├── Lanka-harvest Logo.png
│   ├── Desktop Wireframes/
│   └── Mobile Wireframes/
├── docs/
|   ├──requirements.txt     # Python packages (move to root for Vercel)
│   ├── README.md
│   ├── .env.example
│   ├── .gitignore
│   ├── vercel.json              # Move to root for Vercel
│   └── purpose.md
├── static/
│   ├── css/
│   │   └── style.css
│   ├── images/
│   │   └── lankaharvest-logo.png
│   └── uploads/
│       └── .gitkeep
└── templates/
    ├── base.html
    ├── index.html
    ├── auth.html
    ├── farmer_dashboard.html
    ├── buyer_dashboard.html
    ├── form.html
    └── detail.html
```

---

## Setup & Installation

### Requirements

- Python 3.11 or newer
- MySQL Server
- Windows PowerShell
- A modern web browser

### Local Setup

1. Open a terminal in the project directory.
2. Create and activate a virtual environment:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install the dependencies:

```powershell
python -m pip install -r .\design\requirements.txt
```

4. Copy the environment template:

```powershell
Copy-Item docs/.env.example docs/.env
```

5. Set the MySQL values and a unique `SECRET_KEY` in ignored `docs/.env`. Use a DDL-capable database account only for schema setup; the deployed app should use a restricted application account:

```env
MYSQLHOST=your-mysql-host
MYSQLPORT=3306
MYSQLDATABASE=your-database
MYSQLUSER=your-app-user
MYSQLPASSWORD=your-password
SECRET_KEY=generate-a-long-random-secret
```

6. With a DDL-capable database account configured locally, initialize the base tables and account/ownership schema:

```powershell
python .\database\database.py
python .\database\migrate_accounts.py
python .\database\migrate_listing_images.py
python .\database\migrate_inquiry_workflow.py
```

Then switch `docs/.env` to the restricted app account and start the application:

```powershell
python .\app.py
```

Visit [http://127.0.0.1:5000](http://127.0.0.1:5000). The schema initializer creates tables only; use `python .\database\seed_sample_data.py` separately if you want demo records.

If PowerShell blocks virtual-environment activation:

```powershell
.\.venv\Scripts\python.exe -m pip install -r design\requirements.txt
.\.venv\Scripts\python.exe database\database.py
.\.venv\Scripts\python.exe database\migrate_accounts.py
.\.venv\Scripts\python.exe database\migrate_listing_images.py
.\.venv\Scripts\python.exe database\migrate_inquiry_workflow.py
.\.venv\Scripts\python.exe app.py
```

---

## Database Migration

To migrate the existing SQLite records to MySQL:

1. Back up `lanka_harvest.db`.
2. Configure ignored `docs/.env` with the MySQL connection details.
3. Initialize empty `listings` and `inquiries` tables with `python .\database\database.py`; this command does not seed rows.
4. Run:

```powershell
python .\database\migrate_sqlite_to_mysql.py
```

The migration preserves record IDs and refuses non-empty target tables. Afterward, run `python .\database\migrate_accounts.py`, `python .\database\migrate_listing_images.py`, and `python .\database\migrate_inquiry_workflow.py` with DDL privileges to add account ownership, persistent image storage, and stock reservation support.

Pending inquiries do not reserve inventory. When the Farmer confirms one, the app locks the inquiry and listing rows, checks remaining quantity, and deducts the request in the same transaction. The new `stock_reserved` flag allows an undo to restore only inventory reserved by this workflow; existing confirmations remain unreserved until changed through the new workflow.

### Assigning existing records

Legacy listings and inquiries remain unassigned until a maintainer maps them. Do not infer ownership from a name or phone number. After the corresponding Farmer and Buyer accounts have registered, copy `database/legacy_ownership.example.csv` to the ignored `database/legacy_ownership.csv` and add one row per existing record:

```csv
record_type,record_id,owner_email
listing,12,farmer@example.test
inquiry,34,buyer@example.test
```

Use `listing` with a Farmer email and `inquiry` with a Buyer email. The mapper requires every currently unassigned record to be mapped exactly once and checks that the account role matches. Run it with the restricted app database account:

```powershell
python .\database\assign_legacy_owners.py
```

Until mapped, old listings remain visible but cannot be edited or receive new inquiries.

---

## Tests

Run the mocked authentication, role, ownership, inquiry-privacy, CSRF, and schema-migration checks from the repository root:

```powershell
python -m unittest discover -s tests -v
```

These tests do not connect to Railway or alter a live database.

---

## Deployment

`app.py` exposes a Flask application named `app`, and `vercel.json` routes requests to it.

For Vercel deployment:

1. Create and connect a hosted MySQL database.
2. Create the base tables, then run `database/migrate_accounts.py`, `database/migrate_listing_images.py`, and `database/migrate_inquiry_workflow.py` with a DDL-capable connection before deploying the account, image, and inquiry workflow features.
3. Add these variables in Vercel:
   - `MYSQLHOST`
   - `MYSQLPORT`
   - `MYSQLDATABASE`
   - `MYSQLUSER`
   - `MYSQLPASSWORD`
   - `SECRET_KEY` (generate a unique value; do not use a source-code default)
4. Optional TLS variables:
   - `MYSQL_SSL_CA`
   - `MYSQL_SSL_VERIFY`
   - `MYSQL_SSL_MODE`

TLS verification is enabled by default. New listing photos are stored in the MySQL `listings.image_data` BLOB column, not Vercel's temporary filesystem. This avoids an additional storage service, but photos increase database storage and backup size. Images that were already lost from Vercel cannot be recovered and must be uploaded again.

Vercel reads `requirements.txt` and `vercel.json` from the repository root. In the current worktree those files are under `design/` and `docs/`, respectively; restore them to the repository root before deploying if this layout is retained.

---

## Security and Privacy Notes

- Never commit `.env`, database passwords, or private credentials.
- `docs/.env`, the private legacy ownership CSV, and uploaded listing images should remain ignored by Git.
- Passwords are stored as Werkzeug password hashes; sessions use an HttpOnly, SameSite cookie and CSRF tokens protect form submissions.
- Route-level checks enforce account roles and listing ownership; hiding buttons in the interface is not the security boundary.
- Inquiry transitions check the Farmer/Buyer owner and lock relevant rows while changing status and reserving inventory.
- Database queries use parameterized values to reduce SQL-injection risk.
- Uploaded images are checked by file extension and file signature.
- New listing photos are stored in MySQL; old filesystem-only images are served only if their local files still exist.
- Account recovery and email verification are not implemented yet.

---

## AI Disclosure

This project has received AI-assisted development from the **Copillot agent**. AI assistance was used to make and document the following changes:

| File(s) | AI-assisted changes | Why |
| :--- | :--- | :--- |
| `docs/README.md` | Project presentation, role features, database/migration setup, security notes, and this disclosure. | Document expected use and deployment behavior. |
| `app.py`, `templates/`, `static/css/style.css` | Persistent image uploads, `/farmer/post` alias, phone visibility rules, readable dates, and dashboard summaries/empty states. | Keep listing photos available across Vercel invocations and improve privacy and usability. |
| `database/migrate_accounts.py` | Account table and nullable owner-reference schema changes. | Prepare MySQL for authenticated accounts while preserving old records for explicit mapping. |
| `database/migrate_listing_images.py` | Adds the nullable MySQL image BLOB column. | Make newly uploaded photos persistent across serverless invocations. |
| `database/migrate_inquiry_workflow.py` | Adds a reservation marker for inquiry stock. | Support safe confirmation undo without restoring inventory from older, unreserved confirmations. |
| `app.py`, inquiry dashboard/detail templates | Atomic stock reservation, confirmation undo, pickup arrangement, and buyer completion actions. | Prevent over-confirming limited harvest stock and give both sides clear follow-up steps. |
| `database/assign_legacy_owners.py`, `database/legacy_ownership.example.csv` | Validated mapping of old listing and inquiry IDs to registered users. | Avoid guessing owners or exposing unmapped private requests. |
| `database/database.py` | Base-table initializer no longer seeds implicitly. | Keep schema setup from silently populating tables before a guarded data migration. |
| `docs/.env.example`, `.gitignore` | Configuration placeholders and ignores for local secrets/mapping data. | Keep credentials and owner mappings out of Git. |
| `tests/test_role_access.py` | Mocked authentication, ownership, privacy, image storage/serving, inquiry transitions, stock reservation/undo, dashboards, and schema migrations. | Verify these behaviors without connecting to Railway. |

AI-generated or AI-assisted changes should be reviewed and tested by the project maintainer before production use. No real credentials should be added to this disclosure or committed to the repository.

---

## Future Improvements

- Email verification and account recovery
- Saved searches and price alerts
- District-based location maps
- Sinhala and Tamil interface support
- Image storage optimization and CDN delivery for larger-scale use
- Mobile application
- Real-time inquiry notifications

---

<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:14532d,50:22c55e,100:86efac&height=110&section=footer" width="100%" />
</p>
