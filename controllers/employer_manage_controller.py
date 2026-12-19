import logging
from datetime import date

from werkzeug.exceptions import HTTPException
from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   session, url_for)

from controllers.access import csrf_token, role_required, verify_csrf
from models.company import Company, validate_company
from models.posting import WORK_TYPES, Posting, validate_posting

log = logging.getLogger(__name__)

employer_mgmt_bp = Blueprint("employer_mgmt", __name__)


@employer_mgmt_bp.context_processor
def _inject_csrf():
    return {"csrf_token": csrf_token}

@employer_mgmt_bp.context_processor
def inject_nav_urls():
    return {"nav": {"browse": url_for("internship.browse")}}

def _as_form(row, keys):
    """Row -> {field: text} for pre-filling a form (None becomes '')."""
    return {k: ("" if row.get(k) is None else str(row[k])) for k in keys}


def _owned_posting_or_abort(posting_id):
    """UC-17: 404 if missing; 403 + security log if the posting belongs to someone else."""
    state, row = Posting.get_owned(posting_id, session["user_id"])
    if state == "not_found":
        abort(404)
    if state == "forbidden":
        log.warning("Security violation: user %s tried to access posting %s",
                    session["user_id"], posting_id)
        abort(403)
    return row

@employer_mgmt_bp.route("/employer/company", methods=["GET", "POST"])
@role_required("Employer")
def company():
    try:
        current = Company.get_for_user(session["user_id"])
    except Exception:
        log.exception("Could not load company profile for user %s", session["user_id"])
        flash("We couldn't load your company profile. Please try again.", "error")
        return redirect(url_for("employer_mgmt.postings"))
    if current is None:
        abort(404)

    keys = ("company_name", "industry", "website_url", "logo_url", "description")
    values, errors = _as_form(current, keys), {}

    if request.method == "POST":
        verify_csrf()
        values, errors = validate_company(request.form)
        if not errors:
            try:
                Company.update(session["user_id"], values)
            except Exception:
                log.exception("Could not save company profile for user %s", session["user_id"])
                flash("We couldn't save your changes. Please try again.", "error")
                return render_template("employer_company.html", values=values, errors=errors)
            flash("Company profile saved.", "success")
            return redirect(url_for("employer_mgmt.company"))
    return render_template("employer_company.html", values=values, errors=errors)


@employer_mgmt_bp.route("/employer/postings")
@role_required("Employer")
def postings():
    try:
        rows = Posting.list_for_employer(session["user_id"])
    except Exception:
        log.exception("Could not load postings for user %s", session["user_id"])
        flash("We couldn't load your internships right now. Please try again.", "error")
        rows = []
    return render_template("employer_postings.html", postings=rows)

@employer_mgmt_bp.route("/employer/postings/<int:posting_id>/edit", methods=["GET", "POST"])
@role_required("Employer")
def edit_posting(posting_id):
    try:
        row = _owned_posting_or_abort(posting_id)
    except HTTPException:
        raise
    except Exception:
        log.exception("Could not load posting %s", posting_id)
        flash("We couldn't load that internship. Please try again.", "error")
        return redirect(url_for("employer_mgmt.postings"))

    if str(row["status"]).lower() != "active":
        flash("Only active internships can be edited.", "warning")
        return redirect(url_for("employer_mgmt.postings"))

    keys = ("title", "description", "requirements", "location", "work_type",
            "industry", "duration", "stipend", "deadline")
    values, errors = _as_form(row, keys), {}
    if values["stipend"]:
        values["stipend"] = f"{float(values['stipend']):.2f}"

    if request.method == "POST":
        verify_csrf()
        values, errors = validate_posting(request.form)
        if not errors:
            try:
                Posting.update(posting_id, session["user_id"], values)
            except Exception:
                log.exception("Could not update posting %s", posting_id)
                flash("We couldn't save your changes. Please try again.", "error")
            else:
                flash("Internship updated.", "success")
                return redirect(url_for("employer_mgmt.postings"))
    return render_template("employer_posting_form.html", posting_id=posting_id,
                           values=values, errors=errors, work_types=WORK_TYPES,
                           today=date.today().isoformat())

@employer_mgmt_bp.route("/employer/postings/<int:posting_id>/close", methods=["POST"])
@role_required("Employer")
def close_posting(posting_id):
    verify_csrf()
    _owned_posting_or_abort(posting_id)
    try:
        closed = Posting.close(posting_id, session["user_id"])
    except Exception:
        log.exception("Could not close posting %s", posting_id)
        flash("We couldn't close that internship. Please try again.", "error")
        return redirect(url_for("employer_mgmt.postings"))
    flash("Internship closed. Students can no longer see or apply to it." if closed
          else "Only active internships can be closed.", "success" if closed else "warning")
    return redirect(url_for("employer_mgmt.postings"))


@employer_mgmt_bp.route("/employer/postings/<int:posting_id>/delete", methods=["GET", "POST"])
@role_required("Employer")
def delete_posting(posting_id):
    row = _owned_posting_or_abort(posting_id)

    if request.method == "GET":
        try:
            applications = Posting.application_count(posting_id)
        except Exception:
            log.exception("Could not count applications for posting %s", posting_id)
            flash("We couldn't load that internship. Please try again.", "error")
            return redirect(url_for("employer_mgmt.postings"))
        return render_template("employer_posting_delete.html", posting=row, applications=applications)

    verify_csrf()
    try:
        result = Posting.delete(posting_id, session["user_id"])
    except Exception:
        log.exception("Could not delete posting %s", posting_id)
        flash("We couldn't delete that internship. Please try again.", "error")
        return redirect(url_for("employer_mgmt.postings"))

    if result in ("forbidden", "not_found"):
        abort(403 if result == "forbidden" else 404)
    messages = {
        "deleted": ("Internship deleted.", "success"),
        "closed_instead": ("This internship already has applications, so it was closed instead of "
                           "deleted. Students' application history is kept.", "warning"),
        "kept_closed": ("This internship already has applications, so it stays closed to keep "
                        "students' application history.", "warning"),
        "blocked": ("This internship was suspended by an administrator and can't be deleted.", "warning"),
    }
    flash(*messages[result])
    return redirect(url_for("employer_mgmt.postings"))