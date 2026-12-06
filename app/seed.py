"""Seed data and admin creation for RiyamTech.

Usage (from the project root, ``~/workspace/riyamtech``)::

    python -m app.seed seed          # create tables + seed if empty
    python -m app.seed create-admin  # create admin from env vars

``create-admin`` reads ADMIN_USERNAME / ADMIN_PASSWORD / ADMIN_EMAIL
from the environment (or ``.env``). It NEVER creates a default
password: if the variables are absent it prints instructions and
exits without creating an admin.
"""
import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv


def _utcnow():
    return datetime.now(timezone.utc)


SERVICES = [
    {
        "slug": "managed-it-services",
        "title": "Managed IT Services",
        "short_description": "Proactive monitoring, maintenance and support that keeps your systems running smoothly.",
        "description": (
            "Our managed IT services give you a full IT team without the overhead of hiring one. "
            "We monitor your systems around the clock, apply patches and updates, manage backups, "
            "and resolve issues before they disrupt your business — so your team can focus on "
            "its work instead of its technology."
        ),
        "icon": "server",
        "features": [
            "24/7 system monitoring and alerting",
            "Patch management and software updates",
            "Backup management and disaster recovery",
            "Helpdesk support for your team",
            "IT asset and licence management",
        ],
        "benefits": "Fewer outages, predictable IT costs and faster support when something goes wrong.",
        "order": 1,
    },
    {
        "slug": "website-development",
        "title": "Website Development",
        "short_description": "Fast, responsive, search-friendly websites that turn visitors into customers.",
        "description": (
            "We design and build modern websites for small and growing businesses — from simple "
            "brochure sites to e-commerce stores. Every site is mobile-friendly, optimised for "
            "search engines, and built so you can update content yourself."
        ),
        "icon": "globe",
        "features": [
            "Custom design matched to your brand",
            "Responsive layouts for mobile, tablet and desktop",
            "Search engine optimisation (SEO) built in",
            "Contact and enquiry forms",
            "Content management so you can edit pages",
        ],
        "benefits": "A professional online presence that works for your business day and night.",
        "order": 2,
    },
    {
        "slug": "cloud-solutions",
        "title": "Cloud Solutions",
        "short_description": "Move to the cloud safely — migration, hosting and ongoing optimisation.",
        "description": (
            "We help businesses move to the cloud and get the most from it: migrating email, files "
            "and applications, setting up secure cloud hosting, and optimising costs as you grow. "
            "We work with the major cloud platforms and choose the setup that fits your budget "
            "and your needs."
        ),
        "icon": "cloud",
        "features": [
            "Cloud migration planning and execution",
            "Cloud hosting setup and management",
            "Microsoft 365 and Google Workspace setup",
            "Cloud backup and disaster recovery",
            "Cost monitoring and optimisation",
        ],
        "benefits": "Work from anywhere, scale up or down easily, and stop worrying about on-site servers.",
        "order": 3,
    },
    {
        "slug": "software-application-development",
        "title": "Software & Application Development",
        "short_description": "Custom software, web apps and integrations built around how your business works.",
        "description": (
            "Off-the-shelf software does not always fit. We build custom web applications, "
            "internal tools and integrations that automate your manual processes, connect your "
            "existing systems, and give your team software that matches the way you actually work."
        ),
        "icon": "code",
        "features": [
            "Custom web applications and dashboards",
            "Business process automation",
            "API integrations with your existing tools",
            "Database design and reporting",
            "Ongoing maintenance and improvements",
        ],
        "benefits": "Less manual work, fewer errors, and systems that grow with your business.",
        "order": 4,
    },
    {
        "slug": "it-consulting",
        "title": "IT Consulting",
        "short_description": "Independent, practical technology advice to help you spend wisely and plan ahead.",
        "description": (
            "Not sure what technology your business needs next? Our consultants review your current "
            "setup, understand your goals, and give you a clear, jargon-free plan — what to fix now, "
            "what to plan for, and what not to spend money on."
        ),
        "icon": "compass",
        "features": [
            "Technology audits and reviews",
            "IT strategy and roadmaps",
            "Software and vendor selection",
            "Digital transformation planning",
            "Project scoping and budgeting",
        ],
        "benefits": "Clear decisions, no wasted spending, and a technology plan your whole team understands.",
        "order": 5,
    },
    {
        "slug": "cybersecurity-solutions",
        "title": "Cybersecurity Solutions",
        "short_description": "Protect your business, your data and your customers from cyber threats.",
        "description": (
            "Cyber attacks target businesses of every size. We protect yours with practical, "
            "layered security: firewalls and endpoint protection, email security, staff training, "
            "and regular checks that find weaknesses before attackers do."
        ),
        "icon": "shield",
        "features": [
            "Security assessments and audits",
            "Firewall and endpoint protection",
            "Email security and anti-phishing",
            "Staff cybersecurity awareness training",
            "Incident response planning",
        ],
        "benefits": "Peace of mind that your data — and your customers' data — is protected.",
        "order": 6,
    },
]

FAQS = [
    {
        "question": "What services does RiyamTech offer?",
        "answer": "We offer managed IT services, website development, cloud solutions, custom software and application development, IT consulting and cybersecurity solutions. See our Services page for details on each.",
        "category": "General",
        "order": 1,
    },
    {
        "question": "How much does a website cost?",
        "answer": "It depends on what you need — a simple brochure website costs far less than an e-commerce store or a custom web application. Send us a quote request with a few details about your project and we will give you a clear, no-obligation estimate.",
        "category": "Pricing",
        "order": 2,
    },
    {
        "question": "Do you work with small businesses?",
        "answer": "Yes — small and growing businesses are our main focus. Our services are priced and packaged for businesses that need reliable technology without an in-house IT department.",
        "category": "General",
        "order": 3,
    },
    {
        "question": "How quickly can you start a project?",
        "answer": "It depends on our current workload, but we usually begin discovery within one to two weeks of agreeing the scope. Urgent support work can often start sooner — contact us and we will give you a realistic timeline.",
        "category": "Projects",
        "order": 4,
    },
    {
        "question": "Do you provide ongoing support after a project finishes?",
        "answer": "Yes. We offer ongoing support and maintenance plans for websites, software and IT systems, so you are never left on your own after launch.",
        "category": "Support",
        "order": 5,
    },
    {
        "question": "How do I get a quote?",
        "answer": "Use the Request a Quote page, or email hello@riyamtech.com with a short description of what you need. We will reply with questions if needed, then a written quote.",
        "category": "Pricing",
        "order": 6,
    },
]

# Testimonials are SAMPLES ONLY — no real client names are invented.
TESTIMONIALS = [
    {
        "author": "— Placeholder, Small Business Owner",
        "role": "Small Business Owner",
        "company": "Sample testimonial — placeholder",
        "content": "Sample testimonial — placeholder. Replace this with a real client testimonial once RiyamTech has client feedback to share.",
        "rating": 5,
        "is_sample": True,
    },
    {
        "author": "— Placeholder, Operations Manager",
        "role": "Operations Manager",
        "company": "Sample testimonial — placeholder",
        "content": "Sample testimonial — placeholder. Replace this with a real client testimonial once RiyamTech has client feedback to share.",
        "rating": 5,
        "is_sample": True,
    },
    {
        "author": "— Placeholder, Business Owner",
        "role": "Business Owner",
        "company": "Sample testimonial — placeholder",
        "content": "Sample testimonial — placeholder. Replace this with a real client testimonial once RiyamTech has client feedback to share.",
        "rating": 5,
        "is_sample": True,
    },
]

BLOG_CATEGORIES = [
    ("cloud", "Cloud"),
    ("cybersecurity", "Cybersecurity"),
    ("web-development", "Web Development"),
    ("digital-transformation", "Digital Transformation"),
]

BLOG_POSTS = [
    {
        "slug": "moving-your-small-business-to-the-cloud",
        "title": "Moving Your Small Business to the Cloud: A Practical Guide",
        "excerpt": "What to move first, what to leave alone, and how to avoid the common mistakes when migrating to the cloud.",
        "content": (
            "Moving to the cloud sounds simple — until you start. The safest approach is to move in "
            "stages: start with email and file storage, which are low-risk and deliver immediate "
            "benefits, then move line-of-business applications once your team is comfortable.\n\n"
            "Before you migrate anything, take stock of what you have: which applications you use, "
            "where your data lives, and who needs access to what. Check that each application has a "
            "cloud equivalent or can run in the cloud at all — some older desktop software cannot.\n\n"
            "Plan for the transition, not just the destination. Keep backups of everything before "
            "you move it, migrate outside business hours where possible, and train your team on the "
            "new tools before the old ones are switched off. A good migration is boring: nobody "
            "notices it happened, and everyone can find their files on Monday morning."
        ),
        "category": "cloud",
        "author": "RiyamTech",
    },
    {
        "slug": "five-cybersecurity-basics-every-small-business-needs",
        "title": "Five Cybersecurity Basics Every Small Business Needs",
        "excerpt": "You do not need an enterprise budget to be secure — these five basics stop most attacks.",
        "content": (
            "Most cyber attacks on small businesses are not sophisticated. They rely on weak "
            "passwords, unpatched software and people clicking malicious links. Five basics stop "
            "the majority of them:\n\n"
            "1. Multi-factor authentication (MFA) on email and all important accounts.\n"
            "2. Automatic updates for operating systems and software.\n"
            "3. Regular, tested backups — including at least one copy kept offline.\n"
            "4. Email filtering and a healthy suspicion of unexpected attachments and links.\n"
            "5. Short, regular security training for everyone, not just IT staff.\n\n"
            "None of these is expensive, and together they make your business a much harder "
            "target. Attackers look for easy wins; these basics take you off that list."
        ),
        "category": "cybersecurity",
        "author": "RiyamTech",
    },
    {
        "slug": "what-makes-a-good-business-website",
        "title": "What Makes a Good Business Website in 2026",
        "excerpt": "Speed, clarity and trust: the three things visitors judge your website on in the first few seconds.",
        "content": (
            "A good business website does three things in the first few seconds: it tells visitors "
            "what you do, it loads fast, and it looks trustworthy. Everything else is secondary.\n\n"
            "Start with clarity. Your homepage should state what you offer and who it is for, in "
            "plain language, above the fold. Visitors should not have to guess. Then make it fast: "
            "pages that load in under three seconds keep visitors; slow pages send them back to "
            "the search results.\n\n"
            "Trust comes from the details: real contact information, genuine photos, customer "
            "testimonials, and a site that works flawlessly on a phone. Finally, give every page "
            "one clear next step — a contact form, a phone number, a quote request — so interested "
            "visitors know exactly what to do next."
        ),
        "category": "web-development",
        "author": "RiyamTech",
    },
    {
        "slug": "digital-transformation-without-the-jargon",
        "title": "Digital Transformation Without the Jargon",
        "excerpt": "Digital transformation is just using technology to work better — here is how to start small.",
        "content": (
            "Digital transformation is often sold as a huge, expensive project. In practice it is "
            "much simpler: finding the manual, repetitive work in your business and replacing it "
            "with something faster and more reliable.\n\n"
            "Start with one process that costs you time every week — invoicing, scheduling, "
            "tracking stock, following up leads. Digitise that one thing properly, measure the "
            "time saved, and then move to the next. Small wins build momentum and pay for "
            "themselves.\n\n"
            "The goal is not technology for its own sake. It is fewer errors, faster service and "
            "more time for the work that actually grows your business."
        ),
        "category": "digital-transformation",
        "author": "RiyamTech",
    },
]

PROJECTS = [
    {
        "slug": "sample-project-business-website",
        "title": "Sample Project: Business Website Redesign",
        "description": "Sample project — placeholder. A responsive business website with an enquiry form, service pages and search optimisation. Replace with a real case study.",
        "category": "Web Development",
        "technologies": "HTML, CSS, JavaScript, Flask",
        "is_sample": True,
        "is_featured": True,
    },
    {
        "slug": "sample-project-cloud-migration",
        "title": "Sample Project: Cloud Migration",
        "description": "Sample project — placeholder. Migration of email, files and backups to the cloud for a small business. Replace with a real case study.",
        "category": "Cloud Solutions",
        "technologies": "Microsoft 365, Cloud Storage",
        "is_sample": True,
        "is_featured": True,
    },
    {
        "slug": "sample-project-custom-dashboard",
        "title": "Sample Project: Custom Business Dashboard",
        "description": "Sample project — placeholder. A custom dashboard bringing sales, stock and reporting into one place. Replace with a real case study.",
        "category": "Software Development",
        "technologies": "Python, Flask, SQL",
        "is_sample": True,
        "is_featured": False,
    },
    {
        "slug": "sample-project-cybersecurity-review",
        "title": "Sample Project: Cybersecurity Review",
        "description": "Sample project — placeholder. A security assessment covering passwords, backups, email security and staff training. Replace with a real case study.",
        "category": "Cybersecurity",
        "technologies": "Security Audit, MFA, Backups",
        "is_sample": True,
        "is_featured": False,
    },
]

SETTINGS = {
    "site_name": "RiyamTech",
    "tagline": "IT Solutions, Technology Consulting & Digital Services",
    "email": "hello@riyamtech.com",
    "phone": "",
    "address": "",
}


def seed_data(db, app):
    """Seed the database if it is empty. Safe to run repeatedly."""
    from app.models import (
        BlogCategory,
        BlogPost,
        FAQ,
        Project,
        Service,
        Setting,
        Testimonial,
    )

    with app.app_context():
        db.create_all()

        if Service.query.count() == 0:
            for s in SERVICES:
                db.session.add(
                    Service(
                        slug=s["slug"],
                        title=s["title"],
                        short_description=s["short_description"],
                        # description = short card text; content = long body.
                        description=s["short_description"],
                        content=s["description"],
                        icon=s["icon"],
                        features=s["features"],  # JSON list column
                        benefits=s["benefits"],  # plain text
                        order=s["order"],
                        is_active=True,
                    )
                )
            print(f"Seeded {len(SERVICES)} services.")

        if FAQ.query.count() == 0:
            for f in FAQS:
                db.session.add(FAQ(**f, is_active=True))
            print(f"Seeded {len(FAQS)} FAQs.")

        if Testimonial.query.count() == 0:
            for t in TESTIMONIALS:
                db.session.add(Testimonial(**t, is_active=True))
            print(f"Seeded {len(TESTIMONIALS)} sample testimonials.")

        if BlogCategory.query.count() == 0:
            for slug, name in BLOG_CATEGORIES:
                db.session.add(BlogCategory(slug=slug, name=name))
            db.session.flush()
        categories = {c.slug: c for c in BlogCategory.query.all()}
        if BlogPost.query.count() == 0:
            for p in BLOG_POSTS:
                db.session.add(
                    BlogPost(
                        slug=p["slug"],
                        title=p["title"],
                        excerpt=p["excerpt"],
                        content=p["content"],
                        category_id=categories[p["category"]].id,
                        author=p["author"],
                        published=True,
                        published_at=_utcnow(),
                    )
                )
            print(f"Seeded {len(BLOG_POSTS)} blog posts.")

        if Project.query.count() == 0:
            for p in PROJECTS:
                db.session.add(Project(**p, content=p["description"]))
            print(f"Seeded {len(PROJECTS)} sample projects.")

        for key, value in SETTINGS.items():
            if Setting.query.filter_by(key=key).first() is None:
                db.session.add(Setting(key=key, value=value))
        print("Seeded site settings.")

        db.session.commit()
        print("Seeding complete.")


def create_admin(username=None, password=None, email=None):
    """Create an admin user from env vars (or explicit arguments).

    Returns True on success, False if credentials are missing or the
    user already exists. NEVER creates a default password.
    """
    from app import create_app, db
    from app.models import User

    load_dotenv()
    username = username or os.environ.get("ADMIN_USERNAME")
    password = password or os.environ.get("ADMIN_PASSWORD")
    email = email or os.environ.get("ADMIN_EMAIL")

    if not username or not password or not email:
        print(
            "Admin not created: set ADMIN_USERNAME, ADMIN_PASSWORD and "
            "ADMIN_EMAIL in the environment (or .env) first.\n"
            "Example:\n"
            "  ADMIN_USERNAME=admin ADMIN_PASSWORD='<strong-password>' "
            "ADMIN_EMAIL=admin@riyamtech.com python -m app.seed create-admin"
        )
        return False

    app = create_app()
    with app.app_context():
        db.create_all()
        if User.query.filter_by(username=username).first():
            print(f"Admin user '{username}' already exists.")
            return False
        if User.query.filter_by(email=email).first():
            print(f"A user with email '{email}' already exists.")
            return False
        user = User(username=username, email=email, is_admin=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        print(f"Admin user '{username}' created.")
        return True


if __name__ == "__main__":
    load_dotenv()
    command = sys.argv[1] if len(sys.argv) > 1 else "seed"
    if command == "seed":
        from app import create_app, db

        seed_data(db, create_app())
    elif command == "create-admin":
        ok = create_admin()
        sys.exit(0 if ok else 1)
    else:
        print("Usage: python -m app.seed [seed|create-admin]")
        sys.exit(2)
