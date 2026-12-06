# RiyamTech — Production Deployment Guide

How to deploy the RiyamTech Flask website (`~/workspace/riyamtech/`) to
production. Read `README.md` first for local setup; this guide covers only
what is different (or additional) in production.

## 1. Hosting — read this first

This is a **Python / Flask** application. It can only run where you can run
a persistent Python process (a WSGI server such as Gunicorn).

### What works

- A **VPS** (Ubuntu 22.04 / 24.04 LTS recommended) from e.g. DigitalOcean,
  Linode/Akamai, Vultr, Hetzner, AWS EC2, Google Compute Engine, Azure VM.
- A **Python PaaS**: Render, Railway, Fly.io, PythonAnywhere, Heroku,
  or a managed container host. Follow that platform's docs for the
  Gunicorn command and env vars below; the rest of this guide (systemd /
  Nginx) applies to a VPS.

### What does NOT work

> **PHP-only shared hosting / cPanel will NOT run this Flask app.**
>
> Shared cPanel hosting that only supports PHP (and sometimes Node) has no
> persistent Python WSGI process: there is no way to run `gunicorn
> wsgi:application`, no `systemd` service, and usually no way to install
> Python packages or keep a process alive. Uploading the files via FTP and
> visiting the domain will show a directory listing / 500 error, not the
> site. Do not try to "convert" the app to PHP — use a VPS or Python PaaS
> instead (a small VPS costs roughly the same as shared hosting).

If the domain/DNS is currently on cPanel, keep DNS there if you like — just
point the `A` record at the new server (see §7). The website itself must
live on the Python host.

## 2. Server setup (VPS, Ubuntu)

```bash
# As a non-root user with sudo, e.g. "deploy" (create it if needed):
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-venv python3-pip nginx git certbot \
    python3-certbot-nginx

# App directory (all commands below assume this path):
sudo mkdir -p /var/www/riyamtech
sudo chown deploy:deploy /var/www/riyamtech
cd /var/www/riyamtech
```

Get the code onto the server (one of):

```bash
git clone <your-repo-url> .        # preferred: deploy from git
# — or —
rsync -avz --exclude venv --exclude instance --exclude .env \
    ./ deploy@your-server:/var/www/riyamtech/
```

Never copy `venv/`, `instance/` or `.env` from a dev machine.

```bash
cd /var/www/riyamtech
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Environment variables

Create the production environment file. This file holds secrets — it must
**not** be committed to git and must be readable only by the app user:

```bash
nano /var/www/riyamtech/.env
```

```dotenv
SECRET_KEY=<generate: python3 -c "import secrets; print(secrets.token_hex(32))">
FLASK_ENV=production
DATABASE_URL=sqlite:///var/www/riyamtech/instance/riyamtech.db
# — or PostgreSQL (see §5) —
# DATABASE_URL=postgresql://riyamtech:<db-password>@127.0.0.1:5432/riyamtech
SITE_URL=https://riyamtech.com
MAIL_SERVER=smtp.example.com
MAIL_PORT=587
MAIL_USE_TLS=1
MAIL_USERNAME=hello@riyamtech.com
MAIL_PASSWORD=<smtp-password-or-app-password>
MAIL_DEFAULT_SENDER=hello@riyamtech.com
MAIL_NOTIFICATION_TO=hello@riyamtech.com
SESSION_COOKIE_SECURE=1
```

```bash
chmod 600 /var/www/riyamtech/.env
```

Notes:

- `SECRET_KEY` must be long, random and **stable**: changing it logs out
  every admin session and invalidates signed cookies. Generate it once
  and keep it.
- `FLASK_ENV=production` makes `wsgi.py` load `ProductionConfig`
  (`DEBUG=False`, secure cookies). Never set `FLASK_DEBUG=1` in production.
- Do **not** put `ADMIN_PASSWORD` in `.env` or in the systemd unit. Set it
  only in the shell at admin-creation time (see §4) and unset it after.
- If you use systemd (below), the unit loads this `.env` via
  `EnvironmentFile=` — so the variables do not also need to be in the unit.

Then seed and create the admin account:

```bash
cd /var/www/riyamtech
source venv/bin/activate
mkdir -p instance
python -m app.seed seed

export ADMIN_USERNAME=your-admin-username
export ADMIN_PASSWORD='choose-a-long-random-password'
export ADMIN_EMAIL=you@example.com
python -m app.seed create-admin
unset ADMIN_PASSWORD
```

## 4. Running the app — Gunicorn + systemd

Run the app with Gunicorn (already in `requirements.txt`), managed by
systemd so it starts on boot and restarts on failure. The WSGI entry
point is `wsgi.py`, which exposes `application`
(`gunicorn wsgi:application`).

Create `/etc/systemd/system/riyamtech.service`:

```ini
[Unit]
Description=RiyamTech Flask website (Gunicorn)
After=network.target

[Service]
User=deploy
Group=deploy
WorkingDirectory=/var/www/riyamtech
EnvironmentFile=/var/www/riyamtech/.env
ExecStart=/var/www/riyamtech/venv/bin/gunicorn \
    --workers 3 \
    --bind 127.0.0.1:8000 \
    --timeout 60 \
    wsgi:application
Restart=always
RestartSec=5
# Hardening (optional but recommended):
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now riyamtech
sudo systemctl status riyamtech
sudo journalctl -u riyamtech -f        # logs
```

Tuning: `--workers 3` suits a small site on a 1–2 vCPU VPS (a common rule
is `2 × vCPUs + 1`). Gunicorn binds to `127.0.0.1:8000` only — it is never
exposed directly; Nginx (§5) proxies to it.

For a PaaS, the equivalent start command is:

```bash
gunicorn wsgi:application
```

(or `gunicorn --workers 3 --bind 0.0.0.0:$PORT wsgi:application` where the
platform supplies `$PORT`).

## 5. Nginx reverse proxy + HTTPS (Let's Encrypt)

Create `/etc/nginx/sites-available/riyamtech`:

```nginx
server {
    listen 80;
    server_name riyamtech.com www.riyamtech.com;

    # Static files served directly by Nginx (fast, no Python involved).
    location /static/ {
        alias /var/www/riyamtech/app/static/;
        expires 7d;
        add_header Cache-Control "public, max-age=604800";
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        client_max_body_size 10m;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/riyamtech /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

HTTPS with Let's Encrypt (free, auto-renewing):

```bash
sudo certbot --nginx -d riyamtech.com -d www.riyamtech.com
# Certbot rewrites the Nginx config to redirect http -> https and adds the
# certificate. Test renewal with:
sudo certbot renew --dry-run
```

After HTTPS is live, confirm `SESSION_COOKIE_SECURE=1` is set (see §3) —
with HTTPS, secure cookies are required for admin sessions to work
reliably, and the app's `ProductionConfig` already defaults to secure
cookies.

### Static files

- In development Flask serves `app/static/` itself.
- In production Nginx serves `/static/` directly (config above) — that is
  why the `alias` path must match the deployed `app/static/` directory.
  There is no collect-static / build step: the files are plain CSS/JS.
- If you change a CSS/JS file, redeploy it and either bump its URL or
  wait for the 7-day browser cache to expire; for a quick fix, reload
  Nginx is not needed — the file is read from disk per request, but
  browsers may cache it.

## 6. Database

### SQLite (default, fine for a small site)

- The database file lives in `instance/riyamtech.db` (path from
  `DATABASE_URL`). It is created on first run / by the seed step.
- The `instance/` directory must be writable by the `deploy` user.
- **Backup:** copy the file while the app is running — SQLite is safe to
  copy for backup purposes, but the cleanest method is to copy it after a
  brief stop, or use the SQLite backup API:

```bash
# Simple scheduled backup (cron, daily):
# 0 2 * * * cp /var/www/riyamtech/instance/riyamtech.db \
#     /var/backups/riyamtech/riyamtech-$(date +\%F).db
# Keep off-server copies too (see "Backups" in the checklist below).
```

### PostgreSQL (recommended if traffic / data grows)

```bash
sudo apt install -y postgresql
sudo -u postgres psql -c "CREATE USER riyamtech WITH PASSWORD '<db-password>';"
sudo -u postgres psql -c "CREATE DATABASE riyamtech OWNER riyamtech;"
# Install the driver in the venv:
source /var/www/riyamtech/venv/bin/activate
pip install psycopg[binary]   # then add it to requirements.txt and commit
```

Set in `.env`:

```dotenv
DATABASE_URL=postgresql://riyamtech:<db-password>@127.0.0.1:5432/riyamtech
```

Then re-run the seed step (§3) to create the tables and content in
PostgreSQL. The app code does not change — SQLAlchemy handles the
difference. (SQLite `DATABASE_URL` values are of the form
`sqlite:///instance/riyamtech.db`; for an absolute path use four slashes,
e.g. `sqlite:////var/www/riyamtech/instance/riyamtech.db`.)

**Backup (PostgreSQL):**

```bash
pg_dump -U riyamtech -h 127.0.0.1 riyamtech \
    > /var/backups/riyamtech/riyamtech-$(date +%F).sql
```

## 7. Domain / DNS

1. In the DNS provider for `riyamtech.com` (registrar / Cloudflare /
   cPanel DNS — DNS can stay where it is), set:

   | Type | Host | Value |
   | --- | --- | --- |
   | `A` | `@` | `<your-server-IP>` |
   | `A` | `www` | `<your-server-IP>` |

   (Use `AAAA` records as well if the server has IPv6, and a `CNAME`
   for `www` pointing at `riyamtech.com` is an acceptable alternative.)
2. Wait for DNS propagation (minutes to a few hours; check with
   `dig riyamtech.com` / `nslookup riyamtech.com`).
3. Run Certbot (§5) **after** DNS points at the server — Let's Encrypt
   must be able to reach the server on the domain to verify it.
4. If email is sent from the domain, add/keep the provider's SPF/DKIM/
   DMARC records for the SMTP sender so enquiry notifications are not
   treated as spam.

## 8. Deploying updates

```bash
cd /var/www/riyamtech
git pull            # or rsync the changed files in
source venv/bin/activate
pip install -r requirements.txt   # only if requirements changed
sudo systemctl restart riyamtech
# Check:
sudo systemctl status riyamtech
curl -s -o /dev/null -w "%{http_code}\n" https://riyamtech.com/
curl -s -o /dev/null -w "%{http_code}\n" https://riyamtech.com/admin/login
```

Database changes: the app creates tables on start-up / via the seed
command; there is no migration framework in this project yet. If a future
change alters a model, back up the database first, then apply the change
manually or add Flask-Migrate before deploying the schema change.

## 9. Go-live checklist

- [ ] Hosting is a VPS or Python PaaS — **not** PHP-only cPanel (§1).
- [ ] `SECRET_KEY` is long, random, stable, and only in `.env` /
      the systemd `EnvironmentFile` (never in git).
- [ ] `FLASK_ENV=production`, `FLASK_DEBUG` is unset / `0`.
- [ ] `SESSION_COOKIE_SECURE=1` and the site is HTTPS-only
      (Certbot redirect in place).
- [ ] Admin account created with a strong password; no default
      credentials exist; `ADMIN_PASSWORD` is not stored in any file.
- [ ] Seed data reviewed: sample projects / blog posts / testimonials
      replaced with real content or deleted (see README — *Sample
      content — honesty note*).
- [ ] Legal pages (Privacy / Terms / Cookies) reviewed by a legal
      adviser for RiyamTech's jurisdiction and data practices.
- [ ] SMTP configured and a test enquiry from `/contact` arrives
      (and appears in `/admin` enquiries).
- [ ] Domain `A` records point at the server; `https://riyamtech.com`
      and `https://www.riyamtech.com` both load; certificate renews
      (`certbot renew --dry-run` passes).
- [ ] All public pages return 200; `/admin` redirects to login when
      logged out; `sitemap.xml` and `robots.txt` return 200.
- [ ] Backups: database backup scheduled **and** copied off-server;
      a restore has been tested at least once.
- [ ] `sudo journalctl -u riyamtech -f` shows no errors; Nginx error
      log (`/var/log/nginx/error.log`) is clean.
- [ ] Tests pass locally before each deploy: `python -m pytest -q`.
