# Opus Symmetry

**Electricity markets, battery storage and the data behind them, with the code to check every number.**

Live at [www.opus-symmetry.fr](https://www.opus-symmetry.fr)

Opus Symmetry is a Django blog about the French power market: why prices go negative, how a battery makes money, and how much a better price forecast is worth. Articles are written in a notebook style, code first, then the result.

It is the companion of [ElectricityPricing2026_FR](https://github.com/fork71enthropy/ElectricityPricing2026_FR), a live dashboard of French day-ahead prices and grid data.

## Features

- **Articles** written in Markdown, with syntax-highlighted code, tables, a cover image and a "What to remember" box.
- **Clean URLs** (`/post/<slug>/`), with permanent redirects from the old `/post/<id>/` addresses.
- **SEO and AI discoverability**: meta descriptions, canonical URLs, Open Graph, JSON-LD `BlogPosting`, `sitemap.xml`, `robots.txt` and an RSS feed at `/feed/`.
- **Archive** for older articles, kept online but out of the home page.
- **Quizzes** attached to articles, with a timer and score tracking.
- **Comments and likes** for signed-in readers.
- **Subscriptions** with email notifications sent through Resend.
- **Live grid panel** on the home page, linking to the ElectricityPricing dashboard.

## Stack

| Layer | Tools |
|---|---|
| Backend | Python, Django 4.2 |
| Database | PostgreSQL |
| Content | Markdown, Pygments |
| Email | Resend via django-anymail |
| Static and media | WhiteNoise for static files, a Railway volume for uploaded images |
| Deployment | Docker, Gunicorn, Railway |

## Project structure

```
blog/          Django project settings, URLs, robots.txt, context processors
post/          Articles, home page, archive, sitemap, RSS feed
comment/       Comments on articles
quiz/          Quizzes, questions, attempts
internaute/    Sign up, sign in, subscriptions
my_profile/    About page, projects, books
api/           Public read-only JSON API (/api/posts/), cached and rate limited
templates/     Base layout, header, footer
```

## Run it locally

Requirements: Python 3.10 or later and a local PostgreSQL database.

```bash
git clone https://github.com/fork71enthropy/blog.git
cd blog
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file at the root of the project:

```
SECRET_KEY=change-me
DEBUG=True
ADMIN_URL=my-admin/
DATABASE_URL=postgresql://user:password@localhost:5432/blog_db
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

Then:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/.

## Tests

```bash
python manage.py test
```

## Configuration

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django secret key |
| `DEBUG` | `True` in development only |
| `DATABASE_URL` | PostgreSQL connection URL |
| `ADMIN_URL` | Required, the app does not start without it. Path of the admin site, with a trailing slash |
| `RESEND_API_KEY` | API key for outgoing email |
| `EMAIL_BACKEND` | Email backend, console backend in development |
| `MEDIA_ROOT` | Folder for uploaded images (a mounted volume in production) |
| `SITE_URL` | Public URL, used in canonical links, the sitemap and the feed |
| `MCP_API_KEY` | Optional, shared with the MCP server: raises its API limits from 30 to 300 requests per minute and from 500 to 5000 per hour |
| `AUTHOR_NAME`, `AUTHOR_URL` | Author shown in metadata and structured data |

## Deployment

The site runs on Railway from the `main` branch:

- the Dockerfile installs dependencies, runs `collectstatic` and starts Gunicorn;
- a pre-deploy command runs `python manage.py migrate`;
- PostgreSQL is a Railway service, linked to the web service through a reference variable;
- uploaded images live on a Railway volume mounted at `MEDIA_ROOT`.

Every change goes through a feature branch, is tested locally, then merged into `main`.

## Author

Written by [fork71enthropy](https://github.com/fork71enthropy), an engineering student specialising in energy data.
