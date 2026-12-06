"""Public (unauthenticated) routes for RiyamTech."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app import db
from app.email_utils import send_notification
from app.forms import ContactForm, QuoteForm
from app.models import BlogPost, ContactEnquiry, FAQ, Project, QuoteRequest, Service, Testimonial

public_bp = Blueprint("public", __name__)


def _render(template, title, meta_description=None, canonical=None, **kwargs):
    """Render a public page with the standard SEO variables.

    ``canonical`` defaults (via the context processor) to the current URL;
    pass an explicit value when a canonical URL is known.
    """
    kwargs.setdefault("breadcrumbs", None)
    return render_template(
        template,
        title=title,
        meta_description=meta_description or title,
        canonical=canonical or request.url,
        **kwargs,
    )


def _service_choices():
    services = (
        Service.query.filter_by(is_active=True)
        .order_by(Service.order, Service.title)
        .all()
    )
    return [(s.slug, s.title) for s in services]


@public_bp.route("/")
def home():
    services = (
        Service.query.filter_by(is_active=True)
        .order_by(Service.order, Service.title)
        .all()
    )
    featured_projects = (
        Project.query.filter_by(is_featured=True).order_by(Project.title).all()
    )
    latest_posts = (
        BlogPost.query.filter_by(published=True)
        .order_by(BlogPost.published_at.desc(), BlogPost.created_at.desc())
        .limit(3)
        .all()
    )
    testimonials = (
        Testimonial.query.filter_by(is_active=True)
        .order_by(Testimonial.created_at.desc())
        .all()
    )
    return _render(
        "public/home.html",
        title="RiyamTech — IT Solutions, Technology Consulting & Digital Services",
        meta_description="RiyamTech delivers managed IT services, website and software "
        "development, cloud solutions, IT consulting and cybersecurity for growing businesses.",
        services=services,
        featured_projects=featured_projects,
        latest_posts=latest_posts,
        testimonials=testimonials,
    )


# Alias endpoint: templates use both url_for('public.home') and
# url_for('public.index') for the homepage.
public_bp.add_url_rule("/", endpoint="index", view_func=home)


@public_bp.route("/about")
def about():
    return _render(
        "public/about.html",
        title="About RiyamTech",
        meta_description="About RiyamTech — an IT solutions and technology consulting company.",
        breadcrumbs=[("Home", url_for("public.home")), ("About", None)],
    )


@public_bp.route("/services")
def services():
    services = (
        Service.query.filter_by(is_active=True)
        .order_by(Service.order, Service.title)
        .all()
    )
    return _render(
        "public/services.html",
        title="Our Services — RiyamTech",
        meta_description="Managed IT services, website development, cloud solutions, software "
        "development, IT consulting and cybersecurity from RiyamTech.",
        services=services,
        breadcrumbs=[("Home", url_for("public.home")), ("Services", None)],
    )


@public_bp.route("/services/<slug>")
def service_detail(slug):
    service = Service.query.filter_by(slug=slug, is_active=True).first_or_404()
    return _render(
        "public/service_detail.html",
        title=f"{service.title} — RiyamTech",
        meta_description=service.short_description or service.title,
        service=service,
        breadcrumbs=[
            ("Home", url_for("public.home")),
            ("Services", url_for("public.services")),
            (service.title, None),
        ],
    )


@public_bp.route("/industries")
def industries():
    return _render(
        "public/industries.html",
        title="Industries We Serve — RiyamTech",
        meta_description="IT solutions for healthcare, retail, finance, education, "
        "manufacturing and professional services.",
        breadcrumbs=[("Home", url_for("public.home")), ("Industries", None)],
    )


@public_bp.route("/process")
def process():
    return _render(
        "public/process.html",
        title="Our Process — RiyamTech",
        meta_description="How RiyamTech works: discover, design, build, launch and support.",
        breadcrumbs=[("Home", url_for("public.home")), ("Our Process", None)],
    )


@public_bp.route("/projects")
def projects():
    projects = Project.query.order_by(Project.is_featured.desc(), Project.title).all()
    return _render(
        "public/projects.html",
        title="Our Work — RiyamTech",
        meta_description="Selected projects and case studies from RiyamTech.",
        projects=projects,
        breadcrumbs=[("Home", url_for("public.home")), ("Projects", None)],
    )


@public_bp.route("/projects/<slug>")
def project_detail(slug):
    project = Project.query.filter_by(slug=slug).first_or_404()
    return _render(
        "public/project_detail.html",
        title=f"{project.title} — RiyamTech",
        meta_description=(project.description or project.title)[:160],
        project=project,
        breadcrumbs=[
            ("Home", url_for("public.home")),
            ("Projects", url_for("public.projects")),
            (project.title, None),
        ],
    )


@public_bp.route("/blog")
def blog():
    from app.models import BlogCategory

    categories = BlogCategory.query.order_by(BlogCategory.name).all()
    category_slug = request.args.get("category")
    query = BlogPost.query.filter_by(published=True)
    current_category = None
    if category_slug:
        current_category = BlogCategory.query.filter_by(slug=category_slug).first()
        if current_category is not None:
            query = query.filter_by(category_id=current_category.id)
    posts = query.order_by(
        BlogPost.published_at.desc(), BlogPost.created_at.desc()
    ).all()
    return _render(
        "public/blog.html",
        title="Blog — RiyamTech",
        meta_description="Insights on cloud, cybersecurity, web development and digital "
        "transformation from RiyamTech.",
        posts=posts,
        categories=categories,
        current_category=current_category,
        breadcrumbs=[("Home", url_for("public.home")), ("Blog", None)],
    )


@public_bp.route("/blog/<slug>")
def blog_post(slug):
    post = BlogPost.query.filter_by(slug=slug, published=True).first_or_404()
    return _render(
        "public/blog_post.html",
        title=f"{post.title} — RiyamTech Blog",
        meta_description=post.excerpt or post.title,
        post=post,
        breadcrumbs=[
            ("Home", url_for("public.home")),
            ("Blog", url_for("public.blog")),
            (post.title, None),
        ],
    )


@public_bp.route("/contact", methods=["GET", "POST"])
def contact():
    form = ContactForm()
    form.service.choices = [("", "Select a service (optional)")] + _service_choices()
    if form.validate_on_submit():
        enquiry = ContactEnquiry(
            name=form.name.data,
            email=form.email.data,
            phone=form.phone.data or None,
            company=form.company.data or None,
            service=form.service.data or None,
            budget=form.budget.data or None,
            message=form.message.data,
        )
        db.session.add(enquiry)
        db.session.commit()
        emailed = send_notification(
            subject=f"New enquiry from {enquiry.name} — RiyamTech",
            body=(
                f"Name: {enquiry.name}\nEmail: {enquiry.email}\n"
                f"Phone: {enquiry.phone or '-'}\nCompany: {enquiry.company or '-'}\n"
                f"Service: {enquiry.service or '-'}\nBudget: {enquiry.budget or '-'}\n\n"
                f"{enquiry.message}"
            ),
        )
        if emailed:
            flash(
                "Thank you — your enquiry has been saved and an email notification "
                "has been sent to our team. We will be in touch soon.",
                "success",
            )
        else:
            flash(
                "Thank you — your enquiry has been saved. We will be in touch soon.",
                "success",
            )
        return redirect(url_for("public.contact"))
    return _render(
        "public/contact.html",
        title="Contact Us — RiyamTech",
        meta_description="Contact RiyamTech for IT solutions, a quote or support.",
        form=form,
        breadcrumbs=[("Home", url_for("public.home")), ("Contact", None)],
    )


@public_bp.route("/quote", methods=["GET", "POST"])
def quote():
    form = QuoteForm()
    form.services.choices = _service_choices()
    if form.validate_on_submit():
        quote_request = QuoteRequest(
            name=form.name.data,
            email=form.email.data,
            phone=form.phone.data or None,
            company=form.company.data or None,
            services=", ".join(form.services.data or []),
            project_details=form.project_details.data,
            budget=form.budget.data or None,
            contact_method=form.contact_method.data or None,
        )
        db.session.add(quote_request)
        db.session.commit()
        emailed = send_notification(
            subject=f"New quote request from {quote_request.name} — RiyamTech",
            body=(
                f"Name: {quote_request.name}\nEmail: {quote_request.email}\n"
                f"Phone: {quote_request.phone or '-'}\nCompany: {quote_request.company or '-'}\n"
                f"Services: {quote_request.services or '-'}\n"
                f"Budget: {quote_request.budget or '-'}\n"
                f"Preferred contact: {quote_request.contact_method or '-'}\n\n"
                f"{quote_request.project_details}"
            ),
        )
        if emailed:
            flash(
                "Thank you — your quote request has been saved and an email "
                "notification has been sent to our team. We will be in touch soon.",
                "success",
            )
        else:
            flash(
                "Thank you — your quote request has been saved. We will be in touch soon.",
                "success",
            )
        return redirect(url_for("public.quote"))
    return _render(
        "public/quote.html",
        title="Request a Quote — RiyamTech",
        meta_description="Request a quote for IT services, web or software development, "
        "cloud or cybersecurity from RiyamTech.",
        form=form,
        breadcrumbs=[("Home", url_for("public.home")), ("Request a Quote", None)],
    )


@public_bp.route("/faq")
def faq():
    faqs = (
        FAQ.query.filter_by(is_active=True)
        .order_by(FAQ.order, FAQ.question)
        .all()
    )
    return _render(
        "public/faq.html",
        title="Frequently Asked Questions — RiyamTech",
        meta_description="Frequently asked questions about RiyamTech services, pricing and support.",
        faqs=faqs,
        breadcrumbs=[("Home", url_for("public.home")), ("FAQ", None)],
    )


@public_bp.route("/careers")
def careers():
    return _render(
        "public/careers.html",
        title="Careers — RiyamTech",
        meta_description="Careers at RiyamTech.",
        breadcrumbs=[("Home", url_for("public.home")), ("Careers", None)],
    )


@public_bp.route("/privacy")
def privacy():
    return _render(
        "public/privacy.html",
        title="Privacy Policy — RiyamTech",
        meta_description="RiyamTech privacy policy.",
        breadcrumbs=[("Home", url_for("public.home")), ("Privacy Policy", None)],
    )


@public_bp.route("/terms")
def terms():
    return _render(
        "public/terms.html",
        title="Terms of Service — RiyamTech",
        meta_description="RiyamTech terms of service.",
        breadcrumbs=[("Home", url_for("public.home")), ("Terms of Service", None)],
    )


@public_bp.route("/cookies")
def cookies():
    return _render(
        "public/cookies.html",
        title="Cookie Policy — RiyamTech",
        meta_description="RiyamTech cookie policy.",
        breadcrumbs=[("Home", url_for("public.home")), ("Cookie Policy", None)],
    )
