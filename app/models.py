"""SQLAlchemy models for RiyamTech.

All models use ``db.Model`` (the instance created in ``app/__init__.py``
and imported here). No raw SQL is used anywhere in the codebase —
queries go through the ORM only.
"""
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db


def _utcnow():
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=True, nullable=False)
    last_login = db.Column(db.DateTime, nullable=True)
    failed_attempts = db.Column(db.Integer, default=0, nullable=False)
    locked_until = db.Column(db.DateTime, nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_locked(self):
        if self.locked_until is None:
            return False
        return self.locked_until > _utcnow()

    def __repr__(self):
        return f"<User {self.username!r}>"


class Service(TimestampMixin, db.Model):
    __tablename__ = "services"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(120), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    short_description = db.Column(db.String(500), nullable=True)
    # Short text shown on cards / service-detail page head.
    description = db.Column(db.Text, nullable=True)
    # Long-form body shown on the service-detail page (template: service.content).
    content = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(100), nullable=True)
    # List of feature strings (JSON column; one template version iterates
    # service.features, another renders them via service.feature_list()).
    features = db.Column(db.JSON, nullable=True)
    # Stored as plain text in the ``benefits`` column, exposed as a
    # _LineStr: it prints as plain text (``{{ service.benefits }}``) and
    # iterates one item per line (``{% for b in service.benefits %}``),
    # so both template variants render it correctly.
    _benefits = db.Column("benefits", db.Text, nullable=True)

    @property
    def benefits(self):
        return _LineStr(self._benefits or "")

    @benefits.setter
    def benefits(self, value):
        if isinstance(value, list):
            self._benefits = "\n".join(str(v) for v in value)
        else:
            self._benefits = value
    order = db.Column(db.Integer, default=0, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    def feature_list(self):
        """Return features as a list (list, JSON string or line-split text)."""
        return _as_list(self.features)

    def benefit_list(self):
        return _as_list(self.benefits)

    def __repr__(self):
        return f"<Service {self.slug!r}>"


class _LineStr(str):
    """A string that iterates one item per line instead of per character.

    Lets a plain-text value work both as ``{{ value }}`` (prints the text)
    and as ``{% for item in value %}`` (yields each line).
    """

    def __iter__(self):
        text = str(self)
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return iter(lines if lines else ([text] if text else []))


def _as_list(value):
    """Normalise a JSON list / JSON string / plain text to a list of strings."""
    if not value:
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str):
        import json

        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, list) else [str(parsed)]
        except (ValueError, TypeError):
            return [line.strip() for line in value.splitlines() if line.strip()]
    return [str(value)]


class Testimonial(TimestampMixin, db.Model):
    __tablename__ = "testimonials"

    id = db.Column(db.Integer, primary_key=True)
    author = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(200), nullable=True)
    company = db.Column(db.String(200), nullable=True)
    content = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, default=5, nullable=False)
    is_sample = db.Column(db.Boolean, default=True, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    # Templates use ``t.name``; the stored column is ``author``.
    @property
    def name(self):
        return self.author

    @name.setter
    def name(self, value):
        self.author = value

    def __repr__(self):
        return f"<Testimonial {self.author!r}>"


class FAQ(TimestampMixin, db.Model):
    __tablename__ = "faqs"

    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(500), nullable=False)
    answer = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(120), nullable=True)
    order = db.Column(db.Integer, default=0, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    def __repr__(self):
        return f"<FAQ {self.question[:40]!r}>"


class BlogCategory(TimestampMixin, db.Model):
    __tablename__ = "blog_categories"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(120), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    posts = db.relationship("BlogPost", backref="category", lazy=True)

    def __str__(self):
        # Templates render {{ post.category }} — show the category name.
        return self.name

    def __repr__(self):
        return f"<BlogCategory {self.slug!r}>"


class BlogPost(TimestampMixin, db.Model):
    __tablename__ = "blog_posts"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(200), unique=True, nullable=False)
    title = db.Column(db.String(300), nullable=False)
    excerpt = db.Column(db.String(500), nullable=True)
    content = db.Column(db.Text, nullable=False)
    category_id = db.Column(
        db.Integer, db.ForeignKey("blog_categories.id"), nullable=True
    )
    author = db.Column(db.String(200), nullable=True)
    image = db.Column(db.String(500), nullable=True)
    published = db.Column(db.Boolean, default=False, nullable=False)
    published_at = db.Column(db.DateTime, nullable=True)

    def __repr__(self):
        return f"<BlogPost {self.slug!r}>"


class Project(TimestampMixin, db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(200), unique=True, nullable=False)
    title = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, nullable=True)
    # Long-form body shown on the project-detail page (template: project.content).
    content = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(120), nullable=True)
    technologies = db.Column(db.String(500), nullable=True)
    image_url = db.Column(db.String(500), nullable=True)
    url = db.Column(db.String(500), nullable=True)
    is_sample = db.Column(db.Boolean, default=True, nullable=False)
    is_featured = db.Column(db.Boolean, default=False, nullable=False)

    # Templates use ``project.image`` and ``form.featured``; the stored
    # columns are ``image_url`` / ``is_featured``.
    @property
    def image(self):
        return self.image_url

    @image.setter
    def image(self, value):
        self.image_url = value

    @property
    def featured(self):
        return self.is_featured

    @featured.setter
    def featured(self, value):
        self.is_featured = bool(value)

    def technology_list(self):
        if not self.technologies:
            return []
        return [t.strip() for t in self.technologies.split(",") if t.strip()]

    def __repr__(self):
        return f"<Project {self.slug!r}>"


class ContactEnquiry(TimestampMixin, db.Model):
    __tablename__ = "contact_enquiries"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(50), nullable=True)
    company = db.Column(db.String(200), nullable=True)
    service = db.Column(db.String(200), nullable=True)
    budget = db.Column(db.String(100), nullable=True)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(50), default="New", nullable=False)

    def __repr__(self):
        return f"<ContactEnquiry {self.id} {self.email!r}>"


class QuoteRequest(TimestampMixin, db.Model):
    __tablename__ = "quote_requests"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(50), nullable=True)
    company = db.Column(db.String(200), nullable=True)
    services = db.Column(db.Text, nullable=True)
    project_details = db.Column(db.Text, nullable=False)
    budget = db.Column(db.String(100), nullable=True)
    contact_method = db.Column(db.String(50), nullable=True)
    status = db.Column(db.String(50), default="New", nullable=False)

    def __repr__(self):
        return f"<QuoteRequest {self.id} {self.email!r}>"


class Setting(db.Model):
    __tablename__ = "settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(120), unique=True, nullable=False)
    value = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    def __repr__(self):
        return f"<Setting {self.key!r}>"
