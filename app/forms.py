"""Flask-WTF forms for RiyamTech.

CSRF protection is provided by Flask-WTF / CSRFProtect (enabled in
``create_app``). Service choices are populated from the database in the
routes at request time — never at import time — so forms import cleanly
without an application context.

Field names are a superset covering both field-naming variants used by
the templates (e.g. BlogForm has both ``category_id`` and ``category``;
TestimonialForm has both ``author`` and ``name``; SettingsForm has both
``email`` and ``contact_email``). Routes map the aliases explicitly and
only apply a field that was actually submitted, so an edit can never
wipe a value that the rendered template did not include.
"""
from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    IntegerField,
    PasswordField,
    SelectField,
    SelectMultipleField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional
from wtforms.widgets import CheckboxInput, ListWidget

BUDGET_CHOICES = [
    ("", "Select a budget (optional)"),
    ("under-1000", "Under $1,000"),
    ("1000-5000", "$1,000 – $5,000"),
    ("5000-10000", "$5,000 – $10,000"),
    ("10000-25000", "$10,000 – $25,000"),
    ("25000-plus", "$25,000+"),
    ("not-sure", "Not sure yet"),
]

CONTACT_METHOD_CHOICES = [
    ("email", "Email"),
    ("phone", "Phone"),
    ("either", "Either"),
]


class ContactForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=200)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    phone = StringField("Phone", validators=[Optional(), Length(max=50)])
    company = StringField("Company", validators=[Optional(), Length(max=200)])
    # Choices populated in routes_public.contact from active services.
    service = SelectField("Service", validators=[Optional()], choices=[])
    budget = SelectField("Budget", validators=[Optional()], choices=BUDGET_CHOICES)
    message = TextAreaField(
        "Message", validators=[DataRequired(), Length(min=10, max=5000)]
    )
    submit = SubmitField("Send Enquiry")


class QuoteForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=200)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    phone = StringField("Phone", validators=[Optional(), Length(max=50)])
    company = StringField("Company", validators=[Optional(), Length(max=200)])
    # Choices populated in routes_public.quote from active services.
    # Rendered as checkboxes in the template via the widget below.
    services = SelectMultipleField(
        "Services",
        validators=[Optional()],
        choices=[],
        widget=ListWidget(prefix_label=False),
        option_widget=CheckboxInput(),
    )
    project_details = TextAreaField(
        "Project Details", validators=[DataRequired(), Length(min=10, max=5000)]
    )
    budget = SelectField("Budget", validators=[Optional()], choices=BUDGET_CHOICES)
    contact_method = SelectField(
        "Preferred Contact Method",
        validators=[Optional()],
        choices=CONTACT_METHOD_CHOICES,
    )
    submit = SubmitField("Request a Quote")


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(max=80)])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")
    submit = SubmitField("Log In")


class BlogForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=300)])
    slug = StringField("Slug", validators=[DataRequired(), Length(max=200)])
    excerpt = TextAreaField("Excerpt", validators=[Optional(), Length(max=500)])
    content = TextAreaField("Content", validators=[DataRequired()])
    # Both names are accepted; routes map either to BlogPost.category_id.
    # Choices populated in routes_admin from BlogCategory rows.
    category_id = SelectField("Category", coerce=int, validators=[Optional()], choices=[])
    category = SelectField("Category", coerce=int, validators=[Optional()], choices=[])
    author = StringField("Author", validators=[Optional(), Length(max=200)])
    published = BooleanField("Published")
    submit = SubmitField("Save Post")


class ProjectForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=300)])
    slug = StringField("Slug", validators=[DataRequired(), Length(max=200)])
    description = TextAreaField("Description", validators=[Optional()])
    content = TextAreaField("Content", validators=[Optional()])
    category = StringField("Category", validators=[Optional(), Length(max=120)])
    technologies = StringField(
        "Technologies (comma-separated)", validators=[Optional(), Length(max=500)]
    )
    image_url = StringField("Image URL", validators=[Optional(), Length(max=500)])
    # Aliases: ``image`` -> Project.image_url, ``url`` -> Project.url,
    # ``featured`` -> Project.is_featured (via properties on the model).
    image = StringField("Image URL", validators=[Optional(), Length(max=500)])
    url = StringField("Project URL", validators=[Optional(), Length(max=500)])
    is_sample = BooleanField("Sample / placeholder project")
    is_featured = BooleanField("Featured on homepage")
    featured = BooleanField("Featured on homepage")
    submit = SubmitField("Save Project")


class ServiceForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=200)])
    slug = StringField("Slug", validators=[DataRequired(), Length(max=120)])
    short_description = TextAreaField(
        "Short Description", validators=[Optional(), Length(max=500)]
    )
    description = TextAreaField("Description", validators=[Optional()])
    content = TextAreaField("Content", validators=[Optional()])
    icon = StringField("Icon", validators=[Optional(), Length(max=100)])
    features = TextAreaField(
        "Features (one per line, or JSON list)", validators=[Optional()]
    )
    benefits = TextAreaField("Benefits", validators=[Optional()])
    order = IntegerField("Display Order", validators=[Optional(), NumberRange(min=0)], default=0)
    is_active = BooleanField("Active", default=True)
    submit = SubmitField("Save Service")


class FAQForm(FlaskForm):
    question = StringField("Question", validators=[DataRequired(), Length(max=500)])
    answer = TextAreaField("Answer", validators=[DataRequired()])
    category = StringField("Category", validators=[Optional(), Length(max=120)])
    order = IntegerField("Display Order", validators=[Optional(), NumberRange(min=0)], default=0)
    is_active = BooleanField("Active", default=True)
    submit = SubmitField("Save FAQ")


class TestimonialForm(FlaskForm):
    # Both names are accepted; routes map ``name`` or ``author`` to
    # Testimonial.author (``name`` is a property on the model). Neither is
    # DataRequired here because a template renders only one of them; the
    # routes require that at least one is filled in.
    author = StringField("Author", validators=[Optional(), Length(max=200)])
    name = StringField("Name", validators=[Optional(), Length(max=200)])
    role = StringField("Role", validators=[Optional(), Length(max=200)])
    company = StringField("Company", validators=[Optional(), Length(max=200)])
    content = TextAreaField("Testimonial", validators=[DataRequired()])
    rating = IntegerField(
        "Rating (1–5)", validators=[Optional(), NumberRange(min=1, max=5)], default=5
    )
    is_sample = BooleanField("Sample / placeholder testimonial")
    is_active = BooleanField("Active", default=True)
    submit = SubmitField("Save Testimonial")


class SettingsForm(FlaskForm):
    site_name = StringField("Site Name", validators=[DataRequired(), Length(max=200)])
    tagline = StringField("Tagline", validators=[Optional(), Length(max=500)])
    email = StringField("Contact Email", validators=[Optional(), Email(), Length(max=120)])
    # Alias for ``email``; routes read contact_email first.
    contact_email = StringField(
        "Contact Email", validators=[Optional(), Email(), Length(max=120)]
    )
    phone = StringField("Phone", validators=[Optional(), Length(max=50)])
    address = TextAreaField("Address", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Save Settings")
