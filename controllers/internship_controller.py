"""Controller for internship browsing (FR-05, FR-06, FR-07, FR-08).

Receives the HTTP request, asks the Model for data, picks the View.
Guests are allowed here - no login required (SRS 2.3).
Flask objects are imported from flask only (never from app) -> no circular import.
"""
import logging

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, url_for)

from models.internship import Internship

log = logging.getLogger(__name__)

internship_bp = Blueprint("internship", __name__)

FILTER_FIELDS = ("location", "work_type", "industry")  # FR-07

# Endpoints owned by teammates. The first one that exists is used, so a page
# never crashes with BuildError while their routes are not merged yet.
# Edit the names here if your routes are named differently.
_NAV_ENDPOINTS = {
    "login": ("auth.login", "login"),
    "register": ("auth.register", "register"),
    "logout": ("auth.logout", "logout"),
    "student_dashboard": ("student.dashboard", "student.student_dashboard"),
    "employer_dashboard": ("employer.dashboard", "employer.employer_dashboard"),
    "faq": ("main.faq", "faq"),
}
_APPLY_ENDPOINT = "student.apply_internship"  # Hagar - FR-09


def _endpoint_url(candidates, **values):
    for endpoint in candidates:
        if endpoint in current_app.view_functions:
            return url_for(endpoint, **values)
    return None


@internship_bp.context_processor
def inject_nav_urls():
    """URLs for the shared header (None when the route does not exist yet)."""
    nav = {name: _endpoint_url(eps) for name, eps in _NAV_ENDPOINTS.items()}
    nav["browse"] = url_for("internship.browse")
    return {"nav": nav}


@internship_bp.route("/internships")
def browse():
    """FR-05 browse, FR-06 search, FR-07 filter - one page, driven by ?query."""
    keyword = request.args.get("q", "").strip()
    selected = {f: request.args.get(f, "").strip() for f in FILTER_FIELDS}

    try:
        internships = Internship.find_active(
            keyword=keyword or None,
            location=selected["location"] or None,
            work_type=selected["work_type"] or None,
            industry=selected["industry"] or None,
        )
        options = Internship.get_filter_options()
    except Exception:  # NFR-04: user never sees a stack trace / HTTP 500 page
        log.exception("Could not load internships (q=%r, filters=%r)", keyword, selected)
        flash("We couldn't load internships right now. Please try again in a moment.", "error")
        internships, options = [], {"locations": [], "work_types": [], "industries": []}

    return render_template(
        "internships.html",
        internships=internships,
        options=options,
        keyword=keyword,
        selected=selected,
        is_filtered=bool(keyword or any(selected.values())),
    )


@internship_bp.route("/internships/<int:posting_id>")
def details(posting_id):
    """FR-08 - full details of one internship."""
    try:
        internship = Internship.get_by_id(posting_id)
    except Exception:
        log.exception("Could not load internship %s", posting_id)
        flash("We couldn't load that internship. Please try again.", "error")
        return redirect(url_for("internship.browse"))

    # UC-05 extension 2a: closed / expired / removed -> notice + back to the list
    if internship is None or not internship["is_open"]:
        flash("This internship has been closed or removed.", "warning")
        return redirect(url_for("internship.browse"))

    apply_url = _endpoint_url((_APPLY_ENDPOINT,), posting_id=posting_id)
    return render_template("internship_details.html", internship=internship, apply_url=apply_url)
