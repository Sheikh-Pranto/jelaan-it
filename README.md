# Jelaan IT - Company Portfolio

Django + Django REST Framework + PostgreSQL backend for the Jelaan IT website.

## Quick start
1. `python -m venv .venv` and activate it
2. `pip install -r requirements.txt`
3. Create the database with `scripts/db_setup.sql`
4. Copy `.env.example` to `.env` and fill in the values
5. `python manage.py migrate && python manage.py createsuperuser`
6. `python manage.py runserver`

## Pages
| URL | Description |
|-----|-------------|
| / | Public website (hero, services, contact) |
| /about/ | About Us |
| /dashboard/ | Custom admin dashboard (staff login, role based) |

Roles: **Administrator** (superuser), **Manager** (group `Manager`), **Support** (group `Support`).
Create team members in the dashboard under *Team & roles*. Brand colors live in `static/css/brand.css`.

## Analytics (privacy friendly)
Page views, button clicks and service interest are stored in `AnalyticsEvent` without cookies or raw IP
addresses (visitors are a salted daily hash). Bots, staff users and "Do Not Track" visitors are ignored.
Live visitors come from a 45-second heartbeat. Remove old data with `python manage.py prune_analytics --days 180`.

## API (v1)
| Method | Path | Description |
|--------|------|-------------|
| GET | /api/v1/services/ | Active services |
| GET | /api/v1/services/<slug>/ | Single service |
| GET | /api/v1/company/ | Public contact information |
| POST | /api/v1/inquiries/ | Submit a contact form or service request (rate limited) |
| POST | /api/v1/track/ | Website analytics events (rate limited) |

## Security highlights
Django ORM (parameterised queries), input sanitising, rate limiting, honeypot,
login lockout (django-axes), strict CORS, hidden admin URL, secure cookies and
HSTS in production, secrets only in `.env`. Run `python manage.py check --deploy`
before going live.
