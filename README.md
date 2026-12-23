<div align="center">

<img src="static/images/lankaharvest-logo.png" alt="Lanka Harvest logo" width="170">

# Lanka Harvest

### A local marketplace connecting Sri Lankan farmers and fresh-produce buyers.

Discover harvests, compare prices, and contact farmers directly to arrange pickup.

<br>

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-black?style=for-the-badge&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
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
- **SQLite** for listings and buyer inquiries

## Run it locally

**Requirements:** Python 3.11 or newer and Windows PowerShell.

From the project directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python database.py
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

`database.py` creates the SQLite tables, enables the inquiry-to-listing foreign key, and seeds sample records if there are no listings. The app also initializes the schema at startup. The local database is `lanka_harvest.db`; uploaded images are stored in `static/uploads/`.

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
├── database.py            # SQLite schema and sample data
├── requirements.txt       # Python dependencies
├── templates/             # HTML pages
├── static/
│   ├── css/               # Stylesheets
│   ├── images/            # Project images
│   └── uploads/           # Listing photos
└── docs/                  # Project notes
```

## Important notes

- This MVP has no authentication or authorization. Anyone who can reach the app can use listing and inquiry management actions.
- The database and uploaded images are stored locally and are not backed up or shared automatically.
- The project is intended for local execution. Check any competition or submission rules before hosting it.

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

The ignore rules keep the virtual environment, Python caches, local database, `.env` secrets, and uploaded files out of Git while retaining `static/uploads/.gitkeep`.

### Optional: deploy on Vercel

`app.py` exposes the Flask application as `app`, and `vercel.json` configures routing. Set `SECRET_KEY` to a fresh, private value in the Vercel project environment variables; never commit `.env`.

**Vercel storage warning:** SQLite data and uploaded images use ephemeral function storage and can disappear across cold starts, redeploys, or function instances. A production deployment needs persistent database and file storage. Confirm hosting is allowed by your project rules before deploying.

---

<div align="center">

Made with 🌱 for Sri Lankan farmers and communities.

</div>
