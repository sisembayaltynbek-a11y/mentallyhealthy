# Өзгеріске қадам

Django site with a seven-day workbook, private user profiles, and an always-available breathing practice.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Local development uses SQLite and `DEBUG=True` by default. The local database, environment files, and collected static files are excluded from Git.

## Render deployment

The root `render.yaml` defines a Django web service and PostgreSQL database. Connect the repository containing these files to Render as a Blueprint; Render will install dependencies, run Django's deployment check, collect static files, apply migrations, and start Gunicorn.

The Blueprint currently selects Render's free plans for previewing the deployment. Free web services can sleep, and free PostgreSQL databases expire after 30 days. Do not use this configuration for real user data; choose paid plans before launching to users.

Render generates `DJANGO_SECRET_KEY` and supplies `DATABASE_URL` and `RENDER_EXTERNAL_HOSTNAME`. For a custom domain, add its hostname to `DJANGO_ALLOWED_HOSTS` and its `https://` origin to `DJANGO_CSRF_TRUSTED_ORIGINS`.
