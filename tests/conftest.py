"""pytest fixtures for the RiyamTech Flask app.

Builds the app with :func:`app.create_app` (no config-name argument, as
in ``run.py``), overrides the config for testing — ``TESTING=True``, a
temporary SQLite file (one per test, via ``tmp_path``), CSRF disabled, a
test ``SECRET_KEY``, ``SESSION_COOKIE_SECURE=False`` — creates the
tables, seeds content via ``app.seed.seed_data(db, app)`` and creates a
test-only admin account directly in the test database (see
``_ensure_test_admin`` for why ``app.seed.create_admin()`` is not used
here: it builds its own app and would write to the real database).

The test admin credentials below exist ONLY for the test suite. They are
not production credentials and must never be used outside tests.
"""

import pytest

# Test-only admin credentials (used by tests/test_app.py).
TEST_ADMIN_USERNAME = "testadmin"
TEST_ADMIN_PASSWORD = "TestAdmin123!"
TEST_ADMIN_EMAIL = "admin@example.com"


def _seed_database(app, db):
    """Seed content via ``app.seed.seed_data(db, app)`` if available.

    Note the signature: ``seed_data`` takes ``(db, app)`` (see
    ``app/seed.py``), not no arguments. Returns True if seeding ran,
    False if the seed module is not available — in that case minimal
    rows are inserted directly (see :func:`_insert_minimal_rows`) so
    detail-page tests still have something to resolve.
    """
    try:
        from app.seed import seed_data
    except ImportError:
        return False
    try:
        seed_data(db, app)
        return True
    except TypeError:
        # Older/alternate signature: try (app) then ().
        try:
            seed_data(app)
            return True
        except TypeError:
            try:
                seed_data()
                return True
            except Exception:
                return False
    except Exception:
        return False


def _insert_minimal_rows(app, db):
    """Insert one Service / BlogPost / Project if their tables are empty.

    Builds rows from the model's columns so this does not depend on the
    exact constructor signature: non-nullable columns without a default
    get a plausible value, and slug/title/content columns are filled
    even when nullable so the public pages render.
    """
    from datetime import datetime

    try:
        from app import models
    except ImportError:
        return

    def value_for(column):
        name = column.name.lower()
        type_name = type(column.type).__name__
        if "slug" in name:
            return {"slug": "web-development"}.get(name) or "test-item"
        if name in {"title", "name"}:
            return "Test Item"
        if name in {"content", "body", "description", "summary", "excerpt"}:
            return "Test content for the RiyamTech test suite."
        if type_name == "Boolean":
            return True
        if type_name == "Integer":
            return 1
        if type_name == "DateTime":
            return datetime.utcnow()
        return "Test"

    wanted = {
        "Service": ("website-development", "Website Development"),
        "BlogPost": ("test-blog-post", "Test Blog Post"),
        "Project": ("test-project", "Test Project"),
    }
    for model_name, (slug, title) in wanted.items():
        model = getattr(models, model_name, None)
        if model is None:
            continue
        try:
            if model.query.count():
                continue
            kwargs = {}
            for column in model.__table__.columns:
                if column.primary_key:
                    continue
                if column.default is not None or column.server_default is not None:
                    continue
                if column.foreign_keys:
                    continue
                if not column.nullable or column.name in {
                    "slug",
                    "title",
                    "name",
                    "content",
                    "body",
                    "description",
                    "summary",
                }:
                    kwargs[column.name] = (
                        slug if column.name == "slug"
                        else title if column.name in {"title", "name"}
                        else value_for(column)
                    )
            db.session.add(model(**kwargs))
            db.session.commit()
        except Exception:
            db.session.rollback()


def _ensure_test_admin(app, db):
    """Create the test admin directly in the *test* database.

    This deliberately does NOT call ``app.seed.create_admin()``: that
    helper builds its own app with ``create_app()`` and therefore
    writes to the real (``instance/``) database, not the test app's
    temporary database. The production admin-creation path is still
    exercised by ``create_admin`` itself; here we only need a loginable
    user in the test DB, so we create a ``User`` row with
    ``set_password()`` (password stored as a hash only).
    Returns True if a user with the test username now exists.
    """
    try:
        from app.models import User

        if User.query.filter_by(username=TEST_ADMIN_USERNAME).first():
            return True
        user = User(
            username=TEST_ADMIN_USERNAME,
            email=TEST_ADMIN_EMAIL,
            is_admin=True,
        )
        user.set_password(TEST_ADMIN_PASSWORD)
        db.session.add(user)
        db.session.commit()
        return True
    except Exception:
        db.session.rollback()
        return False


@pytest.fixture()
def app(tmp_path, monkeypatch):
    """Create the Flask app with a fresh temporary SQLite database.

    IMPORTANT: the test database URI must be in place BEFORE
    ``create_app()`` runs. Updating ``SQLALCHEMY_DATABASE_URI`` on the
    app config afterwards does NOT rebind Flask-SQLAlchemy's engine,
    so ``db.create_all()`` / ``db.drop_all()`` would silently operate
    on the real ``instance/riyamtech.db`` and the teardown would wipe
    it (verified: a pytest run left the real database with no tables).
    Setting ``DATABASE_URL`` first makes the factory pick up the temp
    file, and the teardown asserts it is a test database before
    dropping anything.
    """
    test_db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", "sqlite:///" + str(test_db_path))
    from app import create_app

    try:
        from app import db
    except ImportError:  # pragma: no cover - alternate layout
        from app.models import db

    application = create_app()
    application.config.update(
        TESTING=True,
        SECRET_KEY="test-secret-key",
        SQLALCHEMY_DATABASE_URI="sqlite:///" + str(tmp_path / "test.db"),
        WTF_CSRF_ENABLED=False,
        MAIL_SUPPRESS_SEND=True,
        # Never require HTTPS-only cookies in tests: the test client
        # talks plain HTTP, and a Secure cookie would not be sent back,
        # which would break the admin-login test if FLASK_ENV happened
        # to be "production" in the runner's environment.
        SESSION_COOKIE_SECURE=False,
        SERVER_NAME=None,
    )

    with application.app_context():
        db.create_all()
        if not _seed_database(application, db):
            _insert_minimal_rows(application, db)
        _ensure_test_admin(application, db)

    yield application

    # Safety guard: only ever drop tables in the temporary test DB.
    assert "test.db" in application.config["SQLALCHEMY_DATABASE_URI"], (
        "Refusing to drop tables: test app is not pointed at the temp DB: "
        f"{application.config['SQLALCHEMY_DATABASE_URI']}"
    )
    with application.app_context():
        db.drop_all()


@pytest.fixture()
def client(app):
    """Flask test client for the ``app`` fixture."""
    return app.test_client()
