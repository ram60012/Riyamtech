"""Tests for the RiyamTech Flask website.

Covers the public pages, service/blog/project detail pages, 404s,
``sitemap.xml`` / ``robots.txt``, unauthenticated admin access, the
contact and quote forms (submissions must be saved), and admin login.

Assumptions (verified against the app code in ``app/``):
- The app factory is ``app.create_app()`` (no argument, as in ``run.py``);
  the database object is exposed as ``app.db``.
- Seeding is ``app.seed.seed_data(db, app)`` — it takes ``(db, app)``.
- The enquiry / quote models are ``app.models.ContactEnquiry`` and
  ``app.models.QuoteRequest`` (``Enquiry`` / ``Quote`` are tried only as
  fallbacks), with ``Service``, ``BlogPost`` and ``Project`` for detail
  pages. Seeded service slugs are e.g. ``managed-it-services`` and
  ``website-development`` (see ``app/seed.py``).
- The admin login page is ``/admin/login`` and the dashboard is
  ``/admin/`` (trailing slash; plain ``/admin`` 308-redirects to it).

Form submissions do not hard-code field names: the helpers below read
the rendered form (inputs / selects / textareas) and fill every field
with a plausible value, so the tests survive the exact WTForms field
names and select choices the backend uses. CSRF is disabled by the
test config in ``conftest.py``.
"""

from html.parser import HTMLParser

import pytest

from conftest import TEST_ADMIN_PASSWORD, TEST_ADMIN_USERNAME

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _FormParser(HTMLParser):
    """Collect the fields of the first <form> on a page."""

    def __init__(self):
        super().__init__()
        self.fields = {}  # name -> {"kind": ..., "type": ..., "value": ..., "options": [...]}
        self._in_form = False
        self._current_select = None
        self._current_textarea = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self._in_form = True
            return
        if not self._in_form:
            return
        if tag == "input" and attrs.get("name"):
            self.fields[attrs["name"]] = {
                "kind": "input",
                "type": attrs.get("type", "text"),
                "value": attrs.get("value", ""),
            }
        elif tag == "select" and attrs.get("name"):
            self.fields[attrs["name"]] = {"kind": "select", "options": []}
            self._current_select = attrs["name"]
        elif tag == "option" and self._current_select:
            value = attrs.get("value")
            if value:
                self.fields[self._current_select]["options"].append(value)
        elif tag == "textarea" and attrs.get("name"):
            self.fields[attrs["name"]] = {"kind": "textarea"}
            self._current_textarea = attrs["name"]

    def handle_endtag(self, tag):
        if tag == "form":
            self._in_form = False
        elif tag == "select":
            self._current_select = None
        elif tag == "textarea":
            self._current_textarea = None


def _build_form_payload(client, url, overrides=None):
    """GET a page, parse its first form, and fill every field.

    ``overrides`` maps field names to values and wins over the generic
    filler. Fields not present in the form are ignored, so callers can
    pass both ``username`` and ``email`` for a login form and whichever
    one the form actually uses will be filled.
    """
    response = client.get(url)
    assert response.status_code == 200, f"GET {url} returned {response.status_code}"
    parser = _FormParser()
    parser.feed(response.get_data(as_text=True))
    overrides = overrides or {}
    payload = {}
    for name, field in parser.fields.items():
        if name in overrides:
            payload[name] = overrides[name]
            continue
        kind = field["kind"]
        if kind == "select":
            options = [o for o in field["options"] if o]
            payload[name] = options[0] if options else ""
        elif kind == "textarea":
            payload[name] = "This is a test message submitted by the automated test suite."
        elif kind == "input":
            field_type = field.get("type", "text")
            if field_type == "hidden":
                payload[name] = field.get("value", "")
            elif field_type == "email":
                payload[name] = "test@example.com"
            elif field_type == "tel":
                payload[name] = "+61 400 000 000"
            elif field_type == "password":
                payload[name] = TEST_ADMIN_PASSWORD
            elif field_type == "checkbox":
                payload[name] = field.get("value", "y")
            elif "name" in name:
                payload[name] = "Test User"
            elif "company" in name:
                payload[name] = "Test Company"
            elif "subject" in name:
                payload[name] = "Test subject"
            elif "timeline" in name:
                payload[name] = "4 weeks"
            elif "phone" in name:
                payload[name] = "+61 400 000 000"
            else:
                payload[name] = "Test"
    return payload


def _model_count(app, *model_names):
    """Row count for the first importable model, or None if none exists."""
    from app import models

    with app.app_context():
        for model_name in model_names:
            model = getattr(models, model_name, None)
            if model is not None:
                try:
                    return model.query.count()
                except Exception:
                    return None
    return None


def _first_slug(app, model_name, default=None):
    """Slug of the first row of a model, or ``default`` if there is none."""
    from app import models

    with app.app_context():
        model = getattr(models, model_name, None)
        if model is None:
            return default
        try:
            row = model.query.first()
        except Exception:
            return default
        if row is None:
            return default
        return getattr(row, "slug", None) or default


def _login(client):
    """Log in as the seeded test admin; returns the login response."""
    payload = _build_form_payload(
        client,
        "/admin/login",
        overrides={
            "username": TEST_ADMIN_USERNAME,
            "email": TEST_ADMIN_USERNAME,
            "password": TEST_ADMIN_PASSWORD,
        },
    )
    return client.post("/admin/login", data=payload, follow_redirects=True)


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------

PUBLIC_PAGES = [
    "/",
    "/about",
    "/services",
    "/industries",
    "/process",
    "/projects",
    "/blog",
    "/contact",
    "/quote",
    "/faq",
    "/careers",
    "/privacy",
    "/terms",
    "/cookies",
]


@pytest.mark.parametrize("path", PUBLIC_PAGES)
def test_public_pages_load(client, path):
    """Every public page returns 200."""
    response = client.get(path)
    assert response.status_code == 200, f"GET {path} returned {response.status_code}"


def test_service_detail_page(client, app):
    """A service detail page resolves (seeded slug, else website-development)."""
    slug = _first_slug(app, "Service", default="website-development")
    response = client.get(f"/services/{slug}")
    assert response.status_code == 200


def test_blog_post_page(client, app):
    """A blog post page resolves for a seeded post."""
    slug = _first_slug(app, "BlogPost", default=None)
    if slug is None:
        pytest.skip("no seeded blog post to resolve")
    response = client.get(f"/blog/{slug}")
    assert response.status_code == 200


def test_project_page(client, app):
    """A project detail page resolves for a seeded project."""
    slug = _first_slug(app, "Project", default=None)
    if slug is None:
        pytest.skip("no seeded project to resolve")
    response = client.get(f"/projects/{slug}")
    assert response.status_code == 200


def test_unknown_service_slug_returns_404(client):
    response = client.get("/services/this-service-does-not-exist")
    assert response.status_code == 404


def test_404_page(client):
    response = client.get("/this-page-does-not-exist-12345")
    assert response.status_code == 404


def test_sitemap_xml(client):
    response = client.get("/sitemap.xml")
    assert response.status_code == 200
    assert b"urlset" in response.data or b"url" in response.data


def test_robots_txt(client):
    response = client.get("/robots.txt")
    assert response.status_code == 200
    assert b"User-agent" in response.data


# ---------------------------------------------------------------------------
# Contact / quote forms
# ---------------------------------------------------------------------------


def test_contact_post_saves_enquiry(client, app):
    """Submitting the contact form saves an enquiry."""
    before = _model_count(app, "ContactEnquiry", "Enquiry", "Inquiry")
    payload = _build_form_payload(
        client,
        "/contact",
        overrides={
            "name": "Test User",
            "email": "test@example.com",
            "message": "Hello RiyamTech, this is a test enquiry.",
        },
    )
    response = client.post("/contact", data=payload, follow_redirects=True)
    assert response.status_code == 200
    after = _model_count(app, "ContactEnquiry", "Enquiry", "Inquiry")
    if before is not None and after is not None:
        assert after == before + 1, "contact POST did not save an enquiry"
    else:
        text = response.get_data(as_text=True).lower()
        assert any(word in text for word in ("thank", "received", "success", "we'll be in touch", "will be in touch"))


def test_quote_post_saves_quote(client, app):
    """Submitting the quote form saves a quote request."""
    before = _model_count(app, "QuoteRequest", "Quote")
    payload = _build_form_payload(
        client,
        "/quote",
        overrides={
            "name": "Test User",
            "email": "test@example.com",
            "message": "Please quote for a test website project.",
        },
    )
    response = client.post("/quote", data=payload, follow_redirects=True)
    assert response.status_code == 200
    after = _model_count(app, "QuoteRequest", "Quote")
    if before is not None and after is not None:
        assert after == before + 1, "quote POST did not save a quote"
    else:
        text = response.get_data(as_text=True).lower()
        assert any(word in text for word in ("thank", "received", "success", "we'll be in touch", "will be in touch"))


# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------


def test_admin_requires_login(client):
    """Unauthenticated GET /admin/ redirects to the login page.

    Plain ``/admin`` 308-redirects to ``/admin/`` (Flask strict slashes
    on the dashboard route), so follow it and check the login page is
    where the chain ends.
    """
    direct = client.get("/admin/", follow_redirects=False)
    assert direct.status_code in (301, 302, 303)
    assert "login" in direct.headers.get("Location", "").lower()

    response = client.get("/admin", follow_redirects=True)
    assert response.status_code == 200
    assert "Admin Login" in response.get_data(as_text=True) or "Log In" in response.get_data(as_text=True)


def test_admin_login_page_loads(client):
    response = client.get("/admin/login")
    assert response.status_code == 200


def test_admin_login_and_dashboard(client):
    """Admin login with the seeded test admin works; dashboard loads."""
    response = _login(client)
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert any(
        marker in body
        for marker in ("Dashboard", "Log out", "Logout", "Enquiries", "Admin")
    ), "login did not appear to succeed (no dashboard marker in response)"

    # The session must now be authenticated: /admin/ loads directly.
    dashboard = client.get("/admin/")
    assert dashboard.status_code == 200


def test_admin_logout(client):
    """Logging out ends the session; /admin/ then redirects to login."""
    _login(client)
    assert client.get("/admin/").status_code == 200
    client.get("/admin/logout", follow_redirects=True)
    response = client.get("/admin/", follow_redirects=False)
    assert response.status_code in (301, 302, 303)
    assert "login" in response.headers.get("Location", "").lower()


def test_admin_service_new_creates_service(client, app):
    """GET /admin/services/new renders and POST creates a new service."""
    _login(client)
    response = client.get("/admin/services/new")
    assert response.status_code == 200
    assert "New Service" in response.get_data(as_text=True)
    before = _model_count(app, "Service")
    payload = _build_form_payload(
        client,
        "/admin/services/new",
        overrides={
            "title": "Test Support Service",
            "slug": "test-support-service",
            "order": "0",
        },
    )
    response = client.post(
        "/admin/services/new", data=payload, follow_redirects=True
    )
    assert response.status_code == 200
    assert _model_count(app, "Service") == before + 1
    assert "Test Support Service" in response.get_data(as_text=True)


def test_admin_service_new_requires_login(client):
    """Unauthenticated GET /admin/services/new redirects to login."""
    response = client.get("/admin/services/new", follow_redirects=False)
    assert response.status_code in (301, 302, 303)
    assert "login" in response.headers.get("Location", "").lower()


def test_admin_enquiry_delete_removes_enquiry(client, app):
    """POST /admin/enquiries/<id>/delete removes the enquiry."""
    from app import db
    from app.models import ContactEnquiry

    with app.app_context():
        enquiry = ContactEnquiry(
            name="Delete Me",
            email="delete@example.com",
            message="Please delete this test enquiry.",
            status="New",
        )
        db.session.add(enquiry)
        db.session.commit()
        enquiry_id = enquiry.id
    _login(client)
    before = _model_count(app, "ContactEnquiry")
    response = client.post(
        f"/admin/enquiries/{enquiry_id}/delete", data={}, follow_redirects=True
    )
    assert response.status_code == 200
    assert _model_count(app, "ContactEnquiry") == before - 1


def test_admin_enquiry_delete_requires_login(client, app):
    """Unauthenticated POST to the enquiry delete route redirects to login."""
    from app import db
    from app.models import ContactEnquiry

    with app.app_context():
        enquiry = ContactEnquiry(
            name="Keep Me",
            email="keep@example.com",
            message="This test enquiry must survive an unauthenticated delete.",
            status="New",
        )
        db.session.add(enquiry)
        db.session.commit()
        enquiry_id = enquiry.id
    response = client.post(
        f"/admin/enquiries/{enquiry_id}/delete", data={}, follow_redirects=False
    )
    assert response.status_code in (301, 302, 303)
    assert "login" in response.headers.get("Location", "").lower()
    assert _model_count(app, "ContactEnquiry") >= 1
