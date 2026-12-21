# LankaHarvest

LankaHarvest is a local marketplace and price-comparison board for Sri Lankan
produce. Farmers can publish, edit, and remove harvest listings; buyers can
browse listings and submit pickup inquiries.

## Requirements

- Python 3.11 or newer
- Windows PowerShell (commands below use the included `.venv` folder)

## Run locally

From the project directory in PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python database.py
python app.py
```

Open <http://127.0.0.1:5000>. `python database.py` creates the SQLite tables,
enables the `inquiries.listing_id` foreign key, and seeds sample records when
the listings table is empty. The app also initializes the schema at startup.
The SQLite database is `lanka_harvest.db`; uploaded images are stored in
`static/uploads/`.

If PowerShell blocks virtual-environment activation, run the interpreter and
pip directly instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe database.py
.\.venv\Scripts\python.exe app.py
```

## MVP limitations

- There is no authentication or authorization. Listing and inquiry management
  actions are available to anyone who can reach the app.
- Data is stored in a local SQLite database and uploaded images are local
  files; neither is shared or backed up automatically.
- This project is intended for local execution. Check the competition's
  submission rules before hosting it; use local-only execution if required.

## GitHub

Create an empty GitHub repository first, then run these commands from the
project directory. Replace the URL with the repository's HTTPS or SSH URL:

```powershell
git init
git add .
git status
git commit -m "Prepare LankaHarvest MVP"
git branch -M main
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```

The ignore rules keep the virtual environment, Python caches, local database,
`.env` secrets, and uploaded files out of Git while retaining
`static/uploads/.gitkeep`.

## Optional Vercel deployment

`app.py` already exposes the Flask WSGI application as `app`; `vercel.json`
routes requests to it. Set `SECRET_KEY` in Vercel's project environment
variables to a fresh, private value before deployment. Do not commit `.env`.

**Important:** Vercel's function filesystem is ephemeral, and only temporary
storage is writable. The app currently writes SQLite to `lanka_harvest.db` and
uploads to `static/uploads/`, so Vercel redeploys/cold starts can lose data and
images, and write operations may fail where the deployed filesystem is
read-only. Vercel is not a persistent deployment for this SQLite-and-local-
uploads MVP. A hosted production version needs persistent database and file
storage. Hosting may also conflict with competition rules; verify them before
deploying and keep the app local if the rules require it.
