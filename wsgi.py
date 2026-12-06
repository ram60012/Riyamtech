"""Production WSGI entry point.

Exposes ``application`` (and ``app`` as an alias) for gunicorn, e.g.::

    gunicorn wsgi:application
"""
import os

from dotenv import load_dotenv

load_dotenv()

from app import create_app  # noqa: E402

application = create_app(os.environ.get("FLASK_ENV", "production"))
app = application
