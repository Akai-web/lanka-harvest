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
  <a href="#screens">Screens</a> •
  <a href="#key-features">Features</a> •
  <a href="#about-the-code">Code</a> •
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
- **Search, filtering, and sorting:** Search by crop, filter by district, and sort by newest or price (low-to-high or high-to-low).
- **Farmer and Buyer accounts:** Register and sign in to separate role-specific dashboards.
- **Owner-only listing management:** Farmers can create, edit, and delete only their own listings.
- **Persistent harvest photos:** Validated images up to 5 MB are stored in MySQL and served from listing records.
- **Private buyer inquiries:** Only signed-in Buyers can send requests; request details are private to the listing Farmer and submitting Buyer.
- **Inquiry lifecycle:** Farmers confirm requests, which reserves stock; they can undo before pickup or arrange pickup, and Buyers confirm receipt.
- **Role-specific dashboards:** Farmers manage listings and buyer requests; Buyers track their own inquiries and statuses.
- **Responsive interface:** Shared navigation and custom HTML/CSS layouts support desktop and mobile screens.

---

## Screens

| Page | What it does |
| :--- | :--- |
| **Marketplace** (`index.html`) | Search crop names, filter by Sri Lankan district, sort by newest or price, and browse listing cards with status, price, quantity, farmer name, and photo when available. |
| **Create account / Sign in** (`auth.html`) | Register as a Farmer or Buyer with contact details, or sign in to an existing account. |
| **Farmer dashboard** (`farmer_dashboard.html`) | Review listing and inquiry totals, manage owned harvests, and handle requests through confirmation, undo, and pickup arrangement. |
| **Buyer dashboard** (`buyer_dashboard.html`) | Track the Buyer’s own requests, status, requested quantity, and confirm receipt after pickup is arranged. |
| **Post / Edit harvest** (`form.html`) | Enter crop, district, available kilograms, price per kilogram, pickup notes, and an optional photo; edit existing listing status and photo. |
| **Harvest details** (`detail.html`) | View harvest information and notes; Buyers can inquire about available listings, while the Farmer-owner can manage the listing and its requests. |

---

## About the Code

```text
Browser
   |
   | HTTP requests and HTML forms
   v
Flask application (app.py)
   |              |
   |              +-- Jinja templates (templates/)
   |
   | PyMySQL
   v
MySQL database
   +-- accounts (Farmer and Buyer accounts)
   +-- listings (farmer_id -> accounts.id, image_data)
   +-- inquiries (buyer_id -> accounts.id, listing_id -> listings.id)
       stock_reserved tracks inventory reserved by a confirmed request
```

`app.py` contains the Flask routes for the marketplace, account flows, dashboards, listing management, and inquiry transitions. `templates/` contains the Jinja pages, while `static/css/style.css` provides the shared interface styling. `database/database.py` loads local settings from `docs/.env`, opens TLS-configured MySQL connections, and initializes the legacy base tables; separate migration scripts add accounts, stored image bytes, and inquiry stock-reservation support.

New harvest photos are validated and saved to the MySQL `listings.image_data` column, rather than relying on Vercel's temporary filesystem. `tests/test_role_access.py` uses a mocked database to exercise role access, ownership, inquiry privacy, image handling, and inquiry transitions without connecting to a live database.

---

## Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | HTML5, CSS3, Jinja templates | Server-rendered, responsive marketplace pages |
| **Backend** | Python 3.11+, Flask | Routes, validation, and application logic |
| **Database** | MySQL / PyMySQL | Accounts, listings, photos, and inquiries |
| **Configuration** | python-dotenv | Loads local configuration from `docs/.env` |
| **Testing** | Python `unittest` | Mocked application and migration tests |
| **Hosting** | Vercel and MySQL-compatible hosting | Serverless Flask app and persistent relational data |

---

## Project Structure

```text
lanka-harvest/
├── app.py
├── requirements.txt             # Application dependencies
├── vercel.json                  # Vercel Python entry point and route
├── .gitignore
├── database/
│   ├── __init__.py
│   ├── database.py              # MySQL connection and base-table initializer
│   ├── assign_legacy_owners.py
│   ├── legacy_ownership.example.csv
│   ├── migrate_accounts.py
│   ├── migrate_inquiry_workflow.py
│   ├── migrate_listing_images.py
│   ├── migrate_sqlite_to_mysql.py
│   └── seed_sample_data.py
├── design/
│   ├── Lanka-harvest Logo.png
│   ├── Desktop Wireframes/
│   └── Mobile Wireframes/
├── docs/
│   ├── README.md
│   ├── .env.example
│   ├── .gitignore
│   ├── requirements.txt
│   ├── vercel.json
│   └── purpose.md
├── static/
│   ├── css/style.css
│   ├── images/
│   │   ├── gtmetrix-score.png
│   │   └── lankaharvest-logo.png
│   └── uploads/.gitkeep         # Legacy local-upload directory
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── auth.html
│   ├── farmer_dashboard.html
│   ├── buyer_dashboard.html
│   ├── form.html
│   └── detail.html
└── tests/
    └── test_role_access.py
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

3. Install the dependencies from the repository-root requirements file:

```powershell
python -m pip install -r .\requirements.txt
```

4. Copy the local environment template:

```powershell
Copy-Item .\docs\.env.example .\docs\.env
```

5. Set the MySQL values and a unique `SECRET_KEY` in ignored `docs/.env`. Use a DDL-capable database account only for schema setup; the running app should use a restricted account:

```env
MYSQLHOST=your-mysql-host
MYSQLPORT=3306
MYSQLDATABASE=your-database
MYSQLUSER=your-app-user
MYSQLPASSWORD=your-password
SECRET_KEY=generate-a-long-random-secret
```

6. With a DDL-capable account configured, initialize the base tables and apply the feature migrations:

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

Visit [http://127.0.0.1:5000](http://127.0.0.1:5000). The base initializer creates tables but does not insert sample records; run `python .\database\seed_sample_data.py` separately if you want demo data.

If PowerShell blocks virtual-environment activation:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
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

The Vercel configuration and dependency manifest are already at the repository root (`vercel.json` and `requirements.txt`). For deployment:

1. Create and connect a hosted MySQL database.
2. Create the base tables, then run `database/migrate_accounts.py`, `database/migrate_listing_images.py`, and `database/migrate_inquiry_workflow.py` with a DDL-capable connection before deploying the account, image, and inquiry workflow features.
3. Add these variables in Vercel:
   - `MYSQLHOST`
   - `MYSQLPORT`
   - `MYSQLDATABASE`
   - `MYSQLUSER`
   - `MYSQLPASSWORD`
   - `SECRET_KEY` (generate a unique value; do not use a source-code default)
4. Optional MySQL TLS settings:
   - `MYSQL_SSL_CA`
   - `MYSQL_SSL_VERIFY`
   - `MYSQL_SSL_MODE` (`VERIFY_IDENTITY` or `REQUIRED_NO_VERIFY`)

TLS certificate and hostname verification are enabled by default. New listing photos are stored in the MySQL `listings.image_data` BLOB column, not Vercel's temporary filesystem. This keeps new uploads available across serverless invocations, but increases database storage and backup size. Legacy files that exist only in a local upload directory are not durable on Vercel.

---

## Security and Privacy Notes

- Never commit `.env`, database passwords, or private credentials.
- Keep `docs/.env` and `database/legacy_ownership.csv` private; the root `.gitignore` excludes environment files, local databases, the private mapping file, and legacy files in `static/uploads/`.
- Passwords are stored as Werkzeug password hashes; sessions use an HttpOnly, SameSite cookie and CSRF tokens protect form submissions.
- Route-level checks enforce account roles and listing ownership; hiding buttons in the interface is not the security boundary.
- Inquiry transitions check the Farmer/Buyer owner and lock relevant rows while changing status and reserving inventory.
- Database queries use parameterized values to reduce SQL-injection risk.
- Listing images are restricted by file type and signature and limited to 5 MB. New image bytes are stored in MySQL; legacy filesystem-only photos are available only when their files exist locally.
- Listing contact details are shown to the listing Farmer and signed-in Buyers; unauthenticated visitors are prompted to sign in as a Buyer.
- Account recovery and email verification are not implemented yet.

---

## AI Disclosure

This project has received AI-assisted development from the **Copilot agent**. AI assistance was used to make and document the following changes:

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
