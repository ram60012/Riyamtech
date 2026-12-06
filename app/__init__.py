"""Flask application factory for RiyamTech."""
import os
from datetime import datetime, timezone

from flask import Flask, Response, render_template, request, url_for
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect

from config import config_by_name

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "admin.login"
login_manager.login_message_category = "info"
csrf = CSRFProtect()


def create_app(config_name=None):
    """Create and configure the Flask application."""
    config_name = config_name or os.environ.get("FLASK_ENV", "development")
    config_class = config_by_name.get(config_name, config_by_name["default"])

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_class)

    # SQLite needs its directory to exist before the first connection.
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Import models here (after db exists) so tables are registered.
    # Imported for side effects / LoginManager user loader registration.
    from app import models  # noqa: F401

    @login_manager.user_loader
    def load_user(user_id):
        return models.User.query.get(int(user_id))

    # Blueprints
    from app.routes_admin import admin_bp
    from app.routes_public import public_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp)

    # -- Context processor: site settings + services + year + canonical --
    @app.context_processor
    def inject_site():
        settings = {}
        try:
            for row in models.Setting.query.all():
                settings[row.key] = row.value
        except Exception:
            # Database may not exist yet (first run before db.create_all()).
            settings = {}
        try:
            services = (
                models.Service.query.filter_by(is_active=True)
                .order_by(models.Service.order, models.Service.title)
                .all()
            )
        except Exception:
            services = []
        canonical = request.url if request else app.config.get("SITE_URL", "https://riyamtech.com")
        now = datetime.now(timezone.utc)
        return {
            "site_settings": settings,
            "site_name": settings.get("site_name", app.config.get("SITE_NAME", "RiyamTech")),
            "services": services,
            "current_year": now.year,
            # base.html uses {{ now.year }} in the footer.
            "now": now,
            "canonical": canonical,
        }

    # -- Error handlers --
    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("errors/404.html", title="Page Not Found"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html", title="Something Went Wrong"), 500

    # -- robots.txt --
    @app.route("/robots.txt")
    def robots_txt():
        lines = [
            "User-agent: *",
            "Allow: /",
            f"Sitemap: {app.config.get('SITE_URL', 'https://riyamtech.com')}/sitemap.xml",
        ]
        return Response("\n".join(lines) + "\n", mimetype="text/plain")

    # -- Dynamic sitemap.xml --
    @app.route("/sitemap.xml")
    def sitemap_xml():
        base = app.config.get("SITE_URL", "https://riyamtech.com").rstrip("/")
        urls = [base + "/", base + "/about", base + "/services", base + "/industries",
                base + "/process", base + "/projects", base + "/blog", base + "/contact",
                base + "/quote", base + "/faq", base + "/careers", base + "/privacy",
                base + "/terms", base + "/cookies"]
        try:
            for s in models.Service.query.filter_by(is_active=True).all():
                urls.append(f"{base}/services/{s.slug}")
            for p in models.Project.query.all():
                urls.append(f"{base}/projects/{p.slug}")
            for b in models.BlogPost.query.filter_by(published=True).all():
                urls.append(f"{base}/blog/{b.slug}")
        except Exception:
            pass
        xml = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for u in urls:
            xml.append(f"  <url><loc>{u}</loc></url>")
        xml.append("</urlset>")
        return Response("\n".join(xml), mimetype="application/xml")

    return app
