"""Admin routes for RiyamTech (``/admin``).

All pages except login require login. Login is protected against
brute force: 5 failed attempts lock the account for 15 minutes
(``failed_attempts`` / ``locked_until`` on User). Deletes are POST-only.

Compatibility notes (the frontend templates were still being revised
while this backend was written, and two naming variants circulated):
- Edit/delete/detail routes are registered under BOTH parameter names
  (``<int:id>`` and the named ``<int:post_id>`` / ``<int:faq_id>`` /
  ``<int:project_id>`` / ``<int:testimonial_id>`` / ``<int:enquiry_id>`` /
  ``<int:quote_id>``), so ``url_for`` works whichever variant a
  template uses.
- Delete buttons in the edit forms POST back to the edit route with a
  hidden ``delete=1`` field (one variant) or to the ``/delete`` route
  (the other); edit handlers handle the former first, before validation.
- Saves are explicit and only apply fields actually submitted, mapping
  the form-field aliases defined in ``app/forms.py`` (e.g. BlogForm
  ``category`` / ``category_id``, TestimonialForm ``name`` / ``author``,
  ProjectForm ``image`` / ``image_url`` and ``featured`` / ``is_featured``,
  SettingsForm ``contact_email`` / ``email``). An edit therefore never
  wipes a value the rendered template did not include.
"""
import json
from datetime import datetime, timedelta, timezone

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app import db
from app.forms import (
    BlogForm,
    FAQForm,
    LoginForm,
    ProjectForm,
    ServiceForm,
    SettingsForm,
    TestimonialForm,
)
from app.models import (
    BlogCategory,
    BlogPost,
    ContactEnquiry,
    FAQ,
    Project,
    QuoteRequest,
    Service,
    Setting,
    Testimonial,
    User,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
ENQUIRY_STATUSES = ["New", "In Progress", "Resolved"]


def _utcnow():
    return datetime.now(timezone.utc)


def _get_or_create_setting(key, default=""):
    setting = Setting.query.filter_by(key=key).first()
    if setting is None:
        setting = Setting(key=key, value=default)
        db.session.add(setting)
    return setting


def _parse_list(text):
    """Parse a textarea value into a list: JSON list, or one item per line."""
    if not text:
        return []
    if isinstance(text, list):
        return [str(v) for v in text]
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [str(v) for v in parsed]
    except (ValueError, TypeError):
        pass
    return [line.strip() for line in text.splitlines() if line.strip()]


def _category_choices():
    return [(0, "No category")] + [
        (c.id, c.name) for c in BlogCategory.query.order_by(BlogCategory.name).all()
    ]


def _delete_requested():
    return request.method == "POST" and request.form.get("delete") == "1"


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is not None and user.is_locked():
            flash(
                "This account is temporarily locked after too many failed "
                "login attempts. Please try again later.",
                "danger",
            )
            return render_template("admin/login.html", title="Admin Login", form=form)
        if user is not None and user.check_password(form.password.data):
            user.failed_attempts = 0
            user.locked_until = None
            user.last_login = _utcnow()
            db.session.commit()
            login_user(user, remember=bool(form.remember.data))
            next_page = request.args.get("next")
            # Only allow relative next URLs (no open redirect).
            if next_page and not next_page.startswith("/"):
                next_page = None
            return redirect(next_page or url_for("admin.dashboard"))
        # Failed attempt — track it on the account if it exists.
        if user is not None:
            user.failed_attempts = (user.failed_attempts or 0) + 1
            if user.failed_attempts >= MAX_FAILED_ATTEMPTS:
                user.locked_until = _utcnow() + timedelta(minutes=LOCKOUT_MINUTES)
                flash(
                    f"Too many failed login attempts. This account is locked "
                    f"for {LOCKOUT_MINUTES} minutes.",
                    "danger",
                )
            else:
                flash("Invalid username or password.", "danger")
            db.session.commit()
        else:
            flash("Invalid username or password.", "danger")
    return render_template("admin/login.html", title="Admin Login", form=form)


@admin_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("admin.login"))


@admin_bp.route("/")
@login_required
def dashboard():
    enquiries = ContactEnquiry.query.count()
    quotes = QuoteRequest.query.count()
    blog_posts = BlogPost.query.count()
    projects = Project.query.count()
    stats = {
        "enquiries": enquiries,
        "quotes": quotes,
        "blog_posts": blog_posts,
        "projects": projects,
        # Aliases (one template variant uses stats.total_*).
        "total_enquiries": enquiries,
        "total_quotes": quotes,
        "total_posts": blog_posts,
        "total_projects": projects,
        "services": Service.query.count(),
        "new_enquiries": ContactEnquiry.query.filter_by(status="New").count(),
        "new_quotes": QuoteRequest.query.filter_by(status="New").count(),
    }
    recent_enquiries = (
        ContactEnquiry.query.order_by(ContactEnquiry.created_at.desc()).limit(10).all()
    )
    return render_template(
        "admin/dashboard.html",
        title="Admin Dashboard",
        stats=stats,
        recent_enquiries=recent_enquiries,
    )


# ---------------------------------------------------------------- enquiries
@admin_bp.route("/enquiries")
@login_required
def enquiries():
    status = request.args.get("status")
    query = ContactEnquiry.query
    if status in ENQUIRY_STATUSES:
        query = query.filter_by(status=status)
    enquiries = query.order_by(ContactEnquiry.created_at.desc()).all()
    return render_template(
        "admin/enquiries.html",
        title="Enquiries",
        enquiries=enquiries,
        statuses=ENQUIRY_STATUSES,
        current_status=status,
    )


@admin_bp.route("/enquiries/<int:enquiry_id>", methods=["GET", "POST"])
@admin_bp.route("/enquiries/<int:id>", methods=["GET", "POST"])
@login_required
def enquiry_detail(enquiry_id=None, id=None):
    enquiry = ContactEnquiry.query.get_or_404(enquiry_id or id)
    if request.method == "POST":
        new_status = request.form.get("status")
        if new_status in ENQUIRY_STATUSES:
            enquiry.status = new_status
            db.session.commit()
            flash("Enquiry status updated.", "success")
        else:
            flash("Invalid status.", "danger")
        return redirect(url_for("admin.enquiries"))
    return render_template(
        "admin/enquiries.html",
        title="Enquiry",
        enquiries=[enquiry],
        enquiry=enquiry,
        statuses=ENQUIRY_STATUSES,
        current_status=None,
    )


@admin_bp.route("/enquiries/<int:enquiry_id>/delete", methods=["POST"])
@admin_bp.route("/enquiries/<int:id>/delete", methods=["POST"])
@login_required
def enquiry_delete(enquiry_id=None, id=None):
    enquiry = ContactEnquiry.query.get_or_404(enquiry_id or id)
    db.session.delete(enquiry)
    db.session.commit()
    flash("Enquiry deleted.", "success")
    return redirect(url_for("admin.enquiries"))


# ---------------------------------------------------------------- quotes
@admin_bp.route("/quotes")
@login_required
def quotes():
    status = request.args.get("status")
    query = QuoteRequest.query
    if status in ENQUIRY_STATUSES:
        query = query.filter_by(status=status)
    quotes = query.order_by(QuoteRequest.created_at.desc()).all()
    return render_template(
        "admin/quotes.html",
        title="Quote Requests",
        quotes=quotes,
        statuses=ENQUIRY_STATUSES,
        current_status=status,
    )


@admin_bp.route("/quotes/<int:quote_id>", methods=["GET", "POST"])
@admin_bp.route("/quotes/<int:id>", methods=["GET", "POST"])
@login_required
def quote_detail(quote_id=None, id=None):
    quote = QuoteRequest.query.get_or_404(quote_id or id)
    if request.method == "POST":
        new_status = request.form.get("status")
        if new_status in ENQUIRY_STATUSES:
            quote.status = new_status
            db.session.commit()
            flash("Quote status updated.", "success")
        else:
            flash("Invalid status.", "danger")
        return redirect(url_for("admin.quotes"))
    return render_template(
        "admin/quotes.html",
        title="Quote Request",
        quotes=[quote],
        quote=quote,
        statuses=ENQUIRY_STATUSES,
        current_status=None,
    )


# ---------------------------------------------------------------- blog
@admin_bp.route("/blog")
@login_required
def blog_list():
    posts = BlogPost.query.order_by(BlogPost.created_at.desc()).all()
    return render_template("admin/blog_list.html", title="Blog Posts", posts=posts)


def _save_blog_post(form, post):
    """Map BlogForm onto a BlogPost (category/category_id -> category_id)."""
    post.title = form.title.data
    post.slug = form.slug.data
    post.excerpt = form.excerpt.data or None
    post.content = form.content.data
    category_id = (form.category_id.data or form.category.data) or None
    post.category_id = category_id
    post.author = form.author.data or None
    post.published = bool(form.published.data)


@admin_bp.route("/blog/new", methods=["GET", "POST"])
@login_required
def blog_new():
    form = BlogForm()
    form.category_id.choices = _category_choices()
    form.category.choices = _category_choices()
    if form.validate_on_submit():
        post = BlogPost()
        _save_blog_post(form, post)
        if post.published:
            post.published_at = _utcnow()
        db.session.add(post)
        db.session.commit()
        flash("Blog post created.", "success")
        return redirect(url_for("admin.blog_list"))
    return render_template(
        "admin/blog_form.html", title="New Blog Post", form=form, post=None
    )


@admin_bp.route("/blog/<int:id>/edit", methods=["GET", "POST"])
@admin_bp.route("/blog/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def blog_edit(id=None, post_id=None):
    post = BlogPost.query.get_or_404(id or post_id)
    if _delete_requested():
        db.session.delete(post)
        db.session.commit()
        flash("Blog post deleted.", "success")
        return redirect(url_for("admin.blog_list"))
    form = BlogForm(obj=post)
    form.category_id.choices = _category_choices()
    form.category.choices = _category_choices()
    if form.validate_on_submit():
        was_published = post.published
        _save_blog_post(form, post)
        if post.published and not was_published and not post.published_at:
            post.published_at = _utcnow()
        db.session.commit()
        flash("Blog post updated.", "success")
        return redirect(url_for("admin.blog_list"))
    return render_template(
        "admin/blog_form.html", title="Edit Blog Post", form=form, post=post
    )


@admin_bp.route("/blog/<int:post_id>/delete", methods=["POST"])
@admin_bp.route("/blog/<int:id>/delete", methods=["POST"])
@login_required
def blog_delete(post_id=None, id=None):
    post = BlogPost.query.get_or_404(post_id or id)
    db.session.delete(post)
    db.session.commit()
    flash("Blog post deleted.", "success")
    return redirect(url_for("admin.blog_list"))


# ---------------------------------------------------------------- projects
@admin_bp.route("/projects")
@login_required
def projects_list():
    projects = Project.query.order_by(Project.title).all()
    return render_template(
        "admin/projects_list.html", title="Projects", projects=projects
    )


def _save_project(form, project):
    """Map ProjectForm onto a Project, honouring the field aliases.

    Boolean flags are only applied when the template actually submitted
    them, so an edit never clears a flag the form did not render.
    """
    project.title = form.title.data
    project.slug = form.slug.data
    if "description" in request.form:
        project.description = form.description.data or None
    if "content" in request.form:
        project.content = form.content.data or None
    if "category" in request.form:
        project.category = form.category.data or None
    if "technologies" in request.form:
        project.technologies = form.technologies.data or None
    if "image" in request.form or "image_url" in request.form:
        project.image_url = form.image.data or form.image_url.data or None
    if "url" in request.form:
        project.url = form.url.data or None
    if "is_featured" in request.form:
        project.is_featured = bool(form.is_featured.data)
    elif "featured" in request.form:
        project.is_featured = bool(form.featured.data)
    if "is_sample" in request.form:
        project.is_sample = bool(form.is_sample.data)


@admin_bp.route("/projects/new", methods=["GET", "POST"])
@login_required
def project_new():
    form = ProjectForm()
    if form.validate_on_submit():
        project = Project()
        _save_project(form, project)
        db.session.add(project)
        db.session.commit()
        flash("Project created.", "success")
        return redirect(url_for("admin.projects_list"))
    return render_template(
        "admin/project_form.html", title="New Project", form=form, project=None
    )


@admin_bp.route("/projects/<int:id>/edit", methods=["GET", "POST"])
@admin_bp.route("/projects/<int:project_id>/edit", methods=["GET", "POST"])
@login_required
def project_edit(id=None, project_id=None):
    project = Project.query.get_or_404(id or project_id)
    if _delete_requested():
        db.session.delete(project)
        db.session.commit()
        flash("Project deleted.", "success")
        return redirect(url_for("admin.projects_list"))
    form = ProjectForm(obj=project)
    if form.validate_on_submit():
        _save_project(form, project)
        db.session.commit()
        flash("Project updated.", "success")
        return redirect(url_for("admin.projects_list"))
    return render_template(
        "admin/project_form.html", title="Edit Project", form=form, project=project
    )


@admin_bp.route("/projects/<int:project_id>/delete", methods=["POST"])
@admin_bp.route("/projects/<int:id>/delete", methods=["POST"])
@login_required
def project_delete(project_id=None, id=None):
    project = Project.query.get_or_404(project_id or id)
    db.session.delete(project)
    db.session.commit()
    flash("Project deleted.", "success")
    return redirect(url_for("admin.projects_list"))


# ---------------------------------------------------------------- services
def _save_service(form, service):
    """Map ServiceForm onto a Service, applying only submitted fields.

    ``features`` is stored as a JSON list (templates render it via
    ``service.feature_list()`` or by iterating it); ``benefits`` is
    plain text (one template renders ``{{ service.benefits }}``, another
    iterates it — the model exposes it as a line-iterating string).
    """
    if "title" in request.form:
        service.title = form.title.data
    if "slug" in request.form:
        service.slug = form.slug.data
    if "short_description" in request.form:
        service.short_description = form.short_description.data or None
    if "description" in request.form:
        service.description = form.description.data or None
    if "content" in request.form:
        service.content = form.content.data or None
    if "icon" in request.form:
        service.icon = form.icon.data or None
    if "features" in request.form:
        service.features = _parse_list(form.features.data)
    if "benefits" in request.form:
        service.benefits = form.benefits.data or None
    if "order" in request.form:
        service.order = form.order.data or 0
    if "is_active" in request.form:
        service.is_active = bool(form.is_active.data)


@admin_bp.route("/services", methods=["GET", "POST"])
@login_required
def services_list():
    # POST here is the "new service" flow: one template variant posts a
    # new service form to this URL (its action falls back to
    # url_for('admin.services_list') when there is no service yet).
    if request.method == "POST":
        form = ServiceForm()
        if form.validate_on_submit():
            service = Service(is_active=True)
            _save_service(form, service)
            db.session.add(service)
            db.session.commit()
            flash("Service created.", "success")
            return redirect(url_for("admin.services_list"))
        return render_template(
            "admin/service_form.html", title="New Service", form=form, service=None
        )
    services = Service.query.order_by(Service.order, Service.title).all()
    return render_template(
        "admin/services_list.html", title="Services", services=services
    )


@admin_bp.route("/services/new", methods=["GET", "POST"])
@login_required
def service_new():
    form = ServiceForm()
    if form.validate_on_submit():
        service = Service(is_active=True)
        _save_service(form, service)
        db.session.add(service)
        db.session.commit()
        flash("Service created.", "success")
        return redirect(url_for("admin.services_list"))
    return render_template(
        "admin/service_form.html", title="New Service", form=form, service=None
    )


@admin_bp.route("/services/<int:id>/edit", methods=["GET", "POST"])
@admin_bp.route("/services/<int:service_id>/edit", methods=["GET", "POST"])
@login_required
def service_edit(id=None, service_id=None):
    service = Service.query.get_or_404(id or service_id)
    form = ServiceForm(obj=service)
    if request.method == "GET":
        # The JSON-list features column needs plain text for the textarea.
        form.features.data = "\n".join(service.feature_list())
        form.benefits.data = str(service.benefits or "")
    if form.validate_on_submit():
        _save_service(form, service)
        db.session.commit()
        flash("Service updated.", "success")
        return redirect(url_for("admin.services_list"))
    return render_template(
        "admin/service_form.html", title="Edit Service", form=form, service=service
    )


# ---------------------------------------------------------------- FAQs
def _save_faq(form, faq):
    faq.question = form.question.data
    faq.answer = form.answer.data
    if "category" in request.form:
        faq.category = form.category.data or None
    if "order" in request.form:
        faq.order = form.order.data or 0
    if "is_active" in request.form:
        faq.is_active = bool(form.is_active.data)


@admin_bp.route("/faqs")
@login_required
def faq_list():
    faqs = FAQ.query.order_by(FAQ.order, FAQ.question).all()
    return render_template("admin/faq_list.html", title="FAQs", faqs=faqs)


@admin_bp.route("/faqs/new", methods=["GET", "POST"])
@login_required
def faq_new():
    form = FAQForm()
    if form.validate_on_submit():
        faq = FAQ()
        _save_faq(form, faq)
        db.session.add(faq)
        db.session.commit()
        flash("FAQ created.", "success")
        return redirect(url_for("admin.faq_list"))
    return render_template("admin/faq_form.html", title="New FAQ", form=form, faq=None)


@admin_bp.route("/faqs/<int:id>/edit", methods=["GET", "POST"])
@admin_bp.route("/faqs/<int:faq_id>/edit", methods=["GET", "POST"])
@login_required
def faq_edit(id=None, faq_id=None):
    faq = FAQ.query.get_or_404(id or faq_id)
    if _delete_requested():
        db.session.delete(faq)
        db.session.commit()
        flash("FAQ deleted.", "success")
        return redirect(url_for("admin.faq_list"))
    form = FAQForm(obj=faq)
    if form.validate_on_submit():
        _save_faq(form, faq)
        db.session.commit()
        flash("FAQ updated.", "success")
        return redirect(url_for("admin.faq_list"))
    return render_template(
        "admin/faq_form.html", title="Edit FAQ", form=form, faq=faq
    )


@admin_bp.route("/faqs/<int:faq_id>/delete", methods=["POST"])
@admin_bp.route("/faqs/<int:id>/delete", methods=["POST"])
@login_required
def faq_delete(faq_id=None, id=None):
    faq = FAQ.query.get_or_404(faq_id or id)
    db.session.delete(faq)
    db.session.commit()
    flash("FAQ deleted.", "success")
    return redirect(url_for("admin.faq_list"))


# ---------------------------------------------------------------- testimonials
def _save_testimonial(form, testimonial):
    """Map TestimonialForm onto a Testimonial (name/author -> author)."""
    author = form.name.data or form.author.data
    testimonial.author = author or None
    if "role" in request.form:
        testimonial.role = form.role.data or None
    if "company" in request.form:
        testimonial.company = form.company.data or None
    testimonial.content = form.content.data
    if "rating" in request.form:
        testimonial.rating = form.rating.data or 5
    if "is_sample" in request.form:
        testimonial.is_sample = bool(form.is_sample.data)
    if "is_active" in request.form:
        testimonial.is_active = bool(form.is_active.data)


@admin_bp.route("/testimonials")
@login_required
def testimonials_list():
    testimonials = Testimonial.query.order_by(Testimonial.created_at.desc()).all()
    return render_template(
        "admin/testimonials_list.html",
        title="Testimonials",
        testimonials=testimonials,
    )


@admin_bp.route("/testimonials/new", methods=["GET", "POST"])
@login_required
def testimonial_new():
    form = TestimonialForm()
    if form.validate_on_submit():
        if not (form.name.data or form.author.data):
            flash("Author / name is required.", "danger")
            return render_template(
                "admin/testimonial_form.html",
                title="New Testimonial",
                form=form,
                testimonial=None,
            )
        testimonial = Testimonial()
        _save_testimonial(form, testimonial)
        db.session.add(testimonial)
        db.session.commit()
        flash("Testimonial created.", "success")
        return redirect(url_for("admin.testimonials_list"))
    return render_template(
        "admin/testimonial_form.html",
        title="New Testimonial",
        form=form,
        testimonial=None,
    )


@admin_bp.route("/testimonials/<int:id>/edit", methods=["GET", "POST"])
@admin_bp.route("/testimonials/<int:testimonial_id>/edit", methods=["GET", "POST"])
@login_required
def testimonial_edit(id=None, testimonial_id=None):
    testimonial = Testimonial.query.get_or_404(id or testimonial_id)
    if _delete_requested():
        db.session.delete(testimonial)
        db.session.commit()
        flash("Testimonial deleted.", "success")
        return redirect(url_for("admin.testimonials_list"))
    form = TestimonialForm(obj=testimonial)
    if form.validate_on_submit():
        if not (form.name.data or form.author.data):
            flash("Author / name is required.", "danger")
        else:
            _save_testimonial(form, testimonial)
            db.session.commit()
            flash("Testimonial updated.", "success")
            return redirect(url_for("admin.testimonials_list"))
    return render_template(
        "admin/testimonial_form.html",
        title="Edit Testimonial",
        form=form,
        testimonial=testimonial,
    )


@admin_bp.route("/testimonials/<int:testimonial_id>/delete", methods=["POST"])
@admin_bp.route("/testimonials/<int:id>/delete", methods=["POST"])
@login_required
def testimonial_delete(testimonial_id=None, id=None):
    testimonial = Testimonial.query.get_or_404(testimonial_id or id)
    db.session.delete(testimonial)
    db.session.commit()
    flash("Testimonial deleted.", "success")
    return redirect(url_for("admin.testimonials_list"))


# ---------------------------------------------------------------- settings
@admin_bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    form = SettingsForm()
    if form.validate_on_submit():
        updates = {
            "site_name": form.site_name.data,
            "email": form.contact_email.data or form.email.data,
            "phone": form.phone.data,
            "address": form.address.data,
        }
        # tagline is only rendered by one template variant; only update
        # it when it was actually submitted.
        if "tagline" in request.form:
            updates["tagline"] = form.tagline.data
        for key, value in updates.items():
            setting = _get_or_create_setting(key)
            setting.value = value or ""
        db.session.commit()
        flash("Settings saved.", "success")
        return redirect(url_for("admin.settings"))
    # GET: pre-fill from stored settings.
    stored = {s.key: s.value for s in Setting.query.all()}
    form.site_name.data = stored.get("site_name", "RiyamTech")
    form.tagline.data = stored.get("tagline", "")
    form.email.data = stored.get("email", "")
    form.contact_email.data = stored.get("email", "")
    form.phone.data = stored.get("phone", "")
    form.address.data = stored.get("address", "")
    return render_template("admin/settings.html", title="Site Settings", form=form)
