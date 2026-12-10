# Jelaan IT - Company Portfolio

Django + Django REST Framework + PostgreSQL backend for the Jelaan IT website.

## Quick start
1. `python -m venv .venv` and activate it
2. `pip install -r requirements.txt`
3. Create the database with `scripts/db_setup.sql`
4. Copy `.env.example` to `.env` and fill in the values
5. `python manage.py migrate && python manage.py createsuperuser`
6. `python manage.py runserver`

## API (v1)
| Method | Path | Description |
|--------|------|-------------|
| GET | /api/v1/services/ | Active services |
| GET | /api/v1/services/<slug>/ | Single service |
| GET | /api/v1/company/ | Public contact information |
| POST | /api/v1/inquiries/ | Submit a contact form (rate limited) |

## Security highlights
Django ORM (parameterised queries), input sanitising, rate limiting, honeypot,
login lockout (django-axes), strict CORS, hidden admin URL, secure cookies and
HSTS in production, secrets only in `.env`. Run `python manage.py check --deploy`
before going live.
