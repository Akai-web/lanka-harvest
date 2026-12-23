<p align="center">
  <img src="./static/images/lankaharvest-logo.png" alt="Lanka Harvest Logo" width="220" />
</p>

<h1 align="center">Lanka Harvest</h1>

<p align="center">
  <strong>A fresh produce marketplace connecting Sri Lankan farmers and buyers.</strong>
</p>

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
  <a href="#problem-statement">Problem</a> •
  <a href="#participant-details">Participant</a> •
  <a href="#key-features">Features</a> •
  <a href="#system-architecture">Architecture</a> •
  <a href="#tech-stack">Tech Stack</a> •
  <a href="#project-structure">Structure</a> •
  <a href="#setup--installation">Setup</a>
</p>

<img src="https://capsule-render.vercel.app/api?type=rect&color=0:16a34a,50:22c55e,100:14532d&height=3&section=header" width="100%" />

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
- **Listing management:** Create, edit, update status, view, and delete harvest listings.
- **Image uploads:** Attach a validated image to each listing.
- **Buyer inquiries:** Submit pickup quantity, contact details, and a message.
- **Inquiry confirmation:** Mark pending buyer inquiries as confirmed.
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
   +-- listings
   +-- inquiries
```

The application uses Flask routes to serve HTML templates and manage listings and inquiries. Database credentials and TLS options are loaded from environment variables or an ignored local `.env` file.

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
├── requirements.txt             # Python dependencies
├── vercel.json                  # Vercel deployment configuration
├── .env.example                 # Example database environment variables
├── lanka_harvest.db             # Local legacy SQLite database
├── database/
│   ├── database.py              # MySQL connection, schema, and seed helpers
│   ├── migrate_sqlite_to_mysql.py
│   └── seed_sample_data.py
├── design/
│   ├── Lanka-harvest Logo.png
│   ├── Desktop Wireframes/
│   └── Mobile Wireframes/
├── docs/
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
python -m pip install -r requirements.txt
```

4. Copy the environment template:

```powershell
Copy-Item .env.example .env
```

5. Set these values in `.env`:

```env
MYSQLHOST=localhost
MYSQLPORT=3306
MYSQLDATABASE=rwps_db
MYSQLUSER=root
MYSQLPASSWORD=your_password
```

6. Initialize the MySQL tables:

```powershell
python database/database.py
```

7. Start the application:

```powershell
python app.py
```

8. Visit [http://127.0.0.1:5000](http://127.0.0.1:5000).

If PowerShell blocks virtual-environment activation:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe database/database.py
.\.venv\Scripts\python.exe app.py
```

---

## Database Migration

To migrate the existing SQLite records to MySQL:

1. Back up `lanka_harvest.db`.
2. Configure `.env` with the MySQL connection details.
3. Ensure the MySQL tables exist and are empty.
4. Run:

```powershell
python database/migrate_sqlite_to_mysql.py
```

The migration preserves record IDs and rejects targets that already contain listings or inquiries.

---

## Deployment

`app.py` exposes a Flask application named `app`, and `vercel.json` routes requests to it.

For Vercel deployment:

1. Create and connect a hosted MySQL database.
2. Create the required `listings` and `inquiries` tables.
3. Add these variables in Vercel:
   - `MYSQLHOST`
   - `MYSQLPORT`
   - `MYSQLDATABASE`
   - `MYSQLUSER`
   - `MYSQLPASSWORD`
4. Optional TLS variables:
   - `MYSQL_SSL_CA`
   - `MYSQL_SSL_VERIFY`
   - `MYSQL_SSL_MODE`

TLS verification is enabled by default. Uploaded images stored on Vercel require external persistent object storage because Vercel's filesystem is temporary.

---

## Security and Privacy Notes

- Never commit `.env`, database passwords, or private credentials.
- `.env` and uploaded listing images should remain ignored by Git.
- The current prototype does not include authentication or authorization.
- Database queries use parameterized values to reduce SQL-injection risk.
- Uploaded images are checked by file extension and file signature.

---

## Future Improvements

- Farmer and buyer accounts
- Authentication and protected management actions
- Saved searches and price alerts
- District-based location maps
- Sinhala and Tamil interface support
- Persistent cloud image storage
- Mobile application
- Real-time inquiry notifications

---

<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:14532d,50:22c55e,100:86efac&height=110&section=footer" width="100%" />
</p>
