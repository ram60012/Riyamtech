# RiyamTech — IT Solutions, Technology Consulting & Digital Services

Production-ready Flask website for **RiyamTech** — IT Solutions, Technology
Consulting and Digital Services — at <https://riyamtech.com>.

The site is a full public marketing site (services, projects, blog, quote and
contact flows) plus a secure admin dashboard for managing enquiries, quotes
and site content. No content management system or JavaScript framework is
required: it is server-rendered Jinja2 with plain HTML/CSS and vanilla JS.

## Features

### Public site

- Home, About, Industries, Our Process, Careers and FAQ pages.
- Six individual service pages (as seeded in `app/seed.py`):
  `managed-it-services`, `website-development`, `cloud-solutions`,
  `software-application-development`, `it-consulting`,
  `cybersecurity-solutions`.
- Projects/portfolio listing and individual project pages.
- Blog listing and individual blog posts.
- Contact form (saves an enquiry; emails a notification when SMTP is
  configured) and a Request a Quote form (saves a quote request).
- Legal pages: Privacy Policy, Terms of Service, Cookie Policy.
- `sitemap.xml` and `robots.txt`.
- Responsive layout, SEO meta / Open Graph tags and JSON-LD organisation
  markup (see `app/templates/base.html`).

### Admin (`/admin`)

- Login/logout (Flask-Login, password-hashed accounts — no default
  credentials; see [Creating the admin account](#creating-the-admin-account)).
- Dashboard with enquiry / quote / content counts.
- Enquiries and quote requests: list, view, update status, delete.
- CRUD for blog posts, projects, services, FAQs and testimonials.
- Site settings (contact details, notification email, etc.).

## Tech stack

| Layer | Choice |
| --- | --- |
| Language / framework | Python 3.11+, Flask 3 |
| ORM / database | Flask-SQLAlchemy — SQLite by default, PostgreSQL-ready via `DATABASE_URL` |
| Auth / forms | Flask-Login, Flask-WTF / WTForms |
| Templates / frontend | Jinja2, HTML/CSS, vanilla JS (no build step) |
| Email | SMTP via the standard library (`MAIL_*` settings in `config.py`) |
| Production server | Gunicorn behind Nginx (see `DEPLOYMENT.md`) |
| Tests | pytest with Flask's test client |

## Project structure

```text
riyamtech/
├── run.py                  # Dev entry point: python run.py  -> http://127.0.0.1:5000
├── wsgi.py                 # Production WSGI entry point: gunicorn wsgi:application
├── config.py               # Config classes; every secret comes from env vars
├── requirements.txt        # Pinned Python dependencies
├── .env.example            # Template for local env vars (copy to .env; never commit .env)
├── .gitignore
├── README.md               # This file
├── DEPLOYMENT.md           # Production deployment guide
├── app/
│   ├── __init__.py         # Application factory: create_app(config_name)
│   │                       #   (+ db, login_manager, robots.txt, sitemap.xml)
│   ├── models.py           # SQLAlchemy models (Service, Project, BlogPost,
│   │                       #   ContactEnquiry, QuoteRequest, FAQ, Testimonial,
│   │                       #   BlogCategory, User, Setting)
│   ├── routes_public.py    # Blueprint public.* — all public routes
│   ├── routes_admin.py     # Blueprint admin.* — /admin/* dashboard + CRUD
│   ├── forms.py            # WTForms: contact, quote, login, admin CRUD forms
│   ├── email_utils.py      # SMTP notification helper (skips mail if unset)
│   ├── seed.py             # seed_data(db, app) + create_admin() (+ CLI)
│   ├── static/             # css/style.css, js/main.js, favicon.svg, images
│   └── templates/          # base.html, public/*, admin/*, errors/*
├── instance/               # SQLite database lives here (git-ignored)
│   └── riyamtech.db
└── tests/
    ├── conftest.py         # App/client fixtures, temp DB, seeded test admin
    └── test_app.py         # pytest suite (public pages, forms, admin, SEO files)
```

> The public interface that matters is the factory `app.create_app()`
> and the routes listed in [Routes](#routes).

## Routes

### Public

| Route | Page |
| --- | --- |
| `/` | Home |
| `/about` | About |
| `/services` | All services |
| `/services/<slug>` | One service (e.g. `/services/website-development`) |
| `/industries` | Industries served |
| `/process` | Our process |
| `/projects` | Projects / portfolio |
| `/projects/<slug>` | One project |
| `/blog` | Blog |
| `/blog/<slug>` | One blog post |
| `/contact` | Contact form |
| `/quote` | Request a Quote form |
| `/faq` | Frequently asked questions |
| `/careers` | Careers |
| `/privacy` | Privacy Policy |
| `/terms` | Terms of Service |
| `/cookies` | Cookie Policy |
| `/sitemap.xml` | XML sitemap |
| `/robots.txt` | Robots file |

### Admin

| Route | Purpose |
| --- | --- |
| `/admin/` | Dashboard (plain `/admin` redirects here; redirects to `/admin/login` when logged out) |
| `/admin/login` | Admin login |
| `/admin/logout` | Log out |
| `/admin/enquiries`, `/admin/quotes` | Enquiry / quote management |
| `/admin/blog`, `/admin/projects`, `/admin/services`, `/admin/faqs`, `/admin/testimonials` | Content CRUD |
| `/admin/settings` | Site settings |

## Local setup

Prerequisites: Python 3.11+ and `pip`. No Node, database server or other
service is needed for local development (SQLite is the default).

```bash
# 1. From the project root (~/workspace/riyamtech/)
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy the environment template and edit it
cp .env.example .env
# Edit .env: set a long random SECRET_KEY (see "Secrets" below).
# SMTP and ADMIN_* values are optional at this step.

# 4. Seed the site content (services, FAQs, sample projects/posts)
python -m app.seed seed

# 5. Create the admin account (see next section), then run the site
python run.py
# Open http://127.0.0.1:5000
```

> `run.py` loads `.env` automatically (via `python-dotenv`) and serves on
> `127.0.0.1:5000`. Set `FLASK_DEBUG=1` for the debugger/reloader in
> development only — never in production.

### Creating the admin account

There is **no default admin username or password**. Create the account
explicitly, with the password supplied only at creation time (never
committed to a file or to git):

```bash
# In your shell (do not put the password in .env or any committed file):
export ADMIN_USERNAME=your-admin-username
export ADMIN_PASSWORD='choose-a-long-random-password'
export ADMIN_EMAIL=you@example.com

python -m app.seed create-admin

# Then clear the password from the shell history / environment:
unset ADMIN_PASSWORD
```

`create-admin` reads `ADMIN_USERNAME`, `ADMIN_PASSWORD` and `ADMIN_EMAIL`
from the environment (see `app/seed.py` and `config.py`) and stores only a
password hash in the database. If any of the three is missing it refuses
to create an account — it never falls back to a default password.

### Admin login

1. Open <http://127.0.0.1:5000/admin> (or `https://riyamtech.com/admin`
   in production).
2. Log in with the username/password created above.
3. Use the dashboard to review enquiries/quotes and manage blog posts,
   projects, services, FAQs and testimonials.

If you forget the admin password, re-run `python -m app.seed create-admin`
with the same username and a new `ADMIN_PASSWORD` to reset it (or create a
second admin account and delete the old one from the dashboard).

## Configuration (environment variables)

All configuration lives in `config.py` and is read from the environment.
`.env` is loaded locally by `run.py` / `wsgi.py`; in production set the
variables in your hosting environment / systemd unit instead (see
`DEPLOYMENT.md`).

| Variable | Required | Default / notes |
| --- | --- | --- |
| `SECRET_KEY` | **Yes, in production** | Long random string. `config.py` falls back to a dev value — change it before deploying. Generate one with `python -c "import secrets; print(secrets.token_hex(32))"`. |
| `DATABASE_URL` | No | `sqlite:///instance/riyamtech.db` by default. For PostgreSQL: `postgresql://user:password@host:5432/riyamtech` |
| `MAIL_SERVER` | No | SMTP host, e.g. `smtp.gmail.com` |
| `MAIL_PORT` | No | `587` |
| `MAIL_USE_TLS` | No | `1` (use TLS) / `0` |
| `MAIL_USE_SSL` | No | `0` (set `1` for port 465 instead of TLS) |
| `MAIL_USERNAME` | No | SMTP username |
| `MAIL_PASSWORD` | No | SMTP password / app password |
| `MAIL_DEFAULT_SENDER` | No | From address; defaults to `MAIL_USERNAME` or `noreply@riyamtech.com` |
| `MAIL_NOTIFICATION_TO` | No | Where enquiry/quote notifications go; defaults to the sender |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` / `ADMIN_EMAIL` | Only at admin creation | Read by `app.seed.create_admin()`; see above |
| `SITE_URL` | No | `https://riyamtech.com` |
| `SITE_NAME` | No | `RiyamTech` |
| `FLASK_ENV` | No | `development` (default) / `production`; `wsgi.py` uses it |
| `SESSION_COOKIE_SECURE` | No | `1` in production (HTTPS only); `0` locally |
| `PORT` | No | `5000` |

### SMTP configuration

Email notifications for new enquiries/quotes are sent only when SMTP is
configured. If `MAIL_SERVER` is unset, the site still saves the enquiry /
quote and shows the visitor a success message — the email is skipped, not
faked, and the submission is visible in the admin dashboard.

```dotenv
MAIL_SERVER=smtp.example.com
MAIL_PORT=587
MAIL_USE_TLS=1
MAIL_USERNAME=hello@riyamtech.com
MAIL_PASSWORD=your-smtp-password-or-app-password
MAIL_DEFAULT_SENDER=hello@riyamtech.com
MAIL_NOTIFICATION_TO=hello@riyamtech.com
```

Notes:

- For Gmail / Google Workspace, use an **app password**, not your account
  password, and keep it out of git (see `.env.example`).
- For transactional providers (e.g. SendGrid, Mailgun, Amazon SES) use the
  SMTP host/port/credentials they provide.
- After changing mail settings, submit a test enquiry via `/contact` and
  check both the inbox and the admin enquiries list.

## How to add content (via the admin)

No code or database access is needed for day-to-day content:

1. Log in at `/admin`.
2. **Blog:** Admin → Blog → New Post. Fill in title, slug (lowercase,
   hyphenated, e.g. `why-small-businesses-need-backups`), excerpt, body,
   and publish. The post appears at `/blog/<slug>`.
3. **Projects:** Admin → Projects → New Project. Title, slug, summary,
   description, and (if supported) client/industry/tags and a cover image
   URL. It appears at `/projects/<slug>`.
4. **Services:** Admin → Services — edit the title, slug, short
   description and body of any of the six services. Changing a slug changes
   its public URL (`/services/<slug>`), so update any links to it.
5. **FAQs:** Admin → FAQ — add/edit questions and answers; they render on
   `/faq`.
6. **Testimonials:** Admin → Testimonials — add/edit client quotes shown
   on the home / service pages.
7. **Settings:** Admin → Settings — contact email, phone, notification
   address and other site-wide text.

Content is stored in the database, so back it up with the database (see
`DEPLOYMENT.md` — *Backups*). Draft/unpublished items are not shown
publicly.

## Security notes

- **No default credentials.** The admin account is created only via
  `ADMIN_*` env vars at creation time; no password is in the code, in
  `.env.example`, or in git history.
- **Secrets are env vars only.** `SECRET_KEY`, `DATABASE_URL` and `MAIL_*`
  come from the environment. `.env` is git-ignored — never commit it, and
  never paste a real secret into a chat, ticket or screenshot.
- **Passwords are hashed.** Admin passwords are stored as hashes
  (Werkzeug), never in plain text.
- **CSRF protection** is on for all forms (Flask-WTF). The test suite
  disables it only in its own test config (`tests/conftest.py`).
- **Sessions:** cookies are `HttpOnly`, `SameSite=Lax`, and `Secure` in
  production (see `config.py` / `SESSION_COOKIE_SECURE`).
- **Admin is login-gated:** every `/admin/*` route except the login page
  requires authentication (Flask-Login); unauthenticated requests redirect
  to `/admin/login`.
- **Dependencies:** keep `requirements.txt` pinned and update it
  deliberately (`pip list --outdated`, test, then commit the new pins).
- **Do not enable `FLASK_DEBUG=1` in production** — the debugger can
  expose code and allow remote code execution.

## Testing

```bash
source venv/bin/activate
python -m pytest -q            # whole suite
python -m pytest tests/test_app.py -v
python -m pytest tests/test_app.py::test_home_page -v   # one test
```

The suite (`tests/test_app.py`, fixtures in `tests/conftest.py`):

- Builds the app with `create_app()`, overrides the config for testing
  (`TESTING=True`, a temporary SQLite file, CSRF disabled, a test
  `SECRET_KEY`, `SESSION_COOKIE_SECURE=False`), creates the tables and
  seeds content via `app.seed.seed_data(db, app)` (with a minimal
  fallback if the seed module is unavailable). The test admin is created
  directly in the test database — `app.seed.create_admin()` is *not*
  used by the tests, because it builds its own app and would write to
  the real `instance/` database instead of the test database.
- Checks every public page returns 200, service/blog/project detail pages
  resolve, unknown URLs return 404, and `sitemap.xml` / `robots.txt`
  return 200.
- Checks unauthenticated `GET /admin/` redirects to the login page
  (plain `/admin` 308-redirects to `/admin/` first).
- Checks contact and quote form submissions save an enquiry / quote.
- Checks admin login with a seeded test admin works and the dashboard
  loads. The test admin credentials exist **only inside the test files**
  and are never used in production.

Tests are **not** run against the production database and never touch
`instance/riyamtech.db`.

## Deployment

See **`DEPLOYMENT.md`** for the full production guide: Python hosting
requirements, virtualenv + Gunicorn + systemd, Nginx reverse proxy with
HTTPS via Let's Encrypt, environment variables, PostgreSQL, static files,
backups, domain/DNS and a go-live checklist.

Summary: deploy on Python-compatible hosting (a VPS or a Python PaaS),
run `gunicorn wsgi:application` behind Nginx, set the env vars in the
systemd unit (never commit them), and point the domain at the server.
**PHP-only shared / cPanel hosting will NOT run this Flask app** — see
`DEPLOYMENT.md` for why and what to use instead.

## Legal pages — disclaimer

The Privacy Policy, Terms of Service and Cookie Policy shipped in
`app/templates/public/` are **starter content written for a small IT
services business**. They are not legal advice and have not been reviewed
by a lawyer for RiyamTech's jurisdiction, data practices or contracts.
Before going live — and especially before collecting personal data through
the contact/quote forms — have them reviewed by a qualified legal adviser
and update them to match what the site actually does (what data is
collected, where it is stored, how long it is kept, cookies used, and
contact details for privacy requests).

## Sample content — honesty note

The seed data (`python -m app.seed seed`) includes **sample projects,
sample blog posts and sample testimonials** so the site does not look
empty on first run. They are placeholders, not real RiyamTech work or
real client quotes:

- Replace every sample project with real work (real client, scope and
  outcome) or delete it before launch.
- Replace sample blog posts with real posts, or delete them.
- **Do not publish a testimonial unless it is a genuine quote from a real
  client** who has agreed to it being shown, attributed as they agreed.
  Delete all seeded testimonials until you have real ones.

Publishing invented client work or testimonials would mislead visitors
and could breach advertising / consumer-law rules.

## Troubleshooting

| Symptom | Likely cause / fix |
| --- | --- |
| `ModuleNotFoundError: app` | Run from the project root with the venv activated. |
| `python -m app.seed seed` fails | Run it after `pip install -r requirements.txt`; check the traceback — the seed module must exist and the DB directory (`instance/`) must be writable. |
| Pages load but forms show CSRF errors | Only in tests is CSRF disabled. In the browser, make sure cookies are enabled and you are not submitting a stale cached form. |
| No enquiry email arrives | Check `MAIL_*` in `.env`, the provider's credentials (app password for Gmail), and the admin enquiries list — the submission is saved even if email fails. |
| `/admin` redirects to login after logging in | Check `SECRET_KEY` is stable across restarts (a changing key invalidates sessions) and that cookies are not blocked. |
| Styles missing | Check `app/static/css/style.css` exists and the app serves `/static/...` (Flask serves it in dev; in production Nginx serves it — see `DEPLOYMENT.md`). |
| `sqlite3.OperationalError: unable to open database file` | The `instance/` directory must exist and be writable by the app user. |

## Licence

Private project for RiyamTech. All rights reserved.
