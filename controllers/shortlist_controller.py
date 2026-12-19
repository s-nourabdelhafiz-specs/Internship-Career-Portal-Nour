"""Shortlist Candidates (employer): review applicants and shortlist / un-shortlist them."""
import logging

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   session, url_for)

from controllers.access import csrf_token, role_required, verify_csrf
from models.shortlist import FILTER_STATUSES, Shortlist

log = logging.getLogger(__name__)

shortlist_bp = Blueprint("shortlist", __name__)

_MESSAGES = {
    "already": ("This candidate is already in that state.", "warning"),
    "withdrawn": ("The student withdrew this application, so it can't be changed.", "warning"),
    "invalid": ("This application can no longer be changed here.", "warning"),
    "changed": ("This application was updated a moment ago. The list has been refreshed.", "warning"),
}


@shortlist_bp.context_processor
def _inject_csrf():
    return {"csrf_token": csrf_token}


def _int_or_none(value):
    try:
        number = int(value)
        return number if number > 0 else None
    except (TypeError, ValueError):
        return None


def _clean_filters(source, posting_key, status_key):
    status = source.get(status_key, "")
    return _int_or_none(source.get(posting_key)), (status if status in FILTER_STATUSES else None)


def _back(posting_id, status):
    return redirect(url_for("shortlist.view", posting_id=posting_id, status=status))


@shortlist_bp.route("/employer/shortlist")
@role_required("Employer")
def view():
    posting_id, status = _clean_filters(request.args, "posting_id", "status")
    try:
        candidates = Shortlist.list_candidates(session["user_id"], posting_id, status)
        postings = Shortlist.list_postings(session["user_id"])
    except Exception:
        log.exception("Could not load candidates for employer user %s", session["user_id"])
        flash("We couldn't load candidates right now. Please try again in a moment.", "error")
        candidates, postings = [], []

    return render_template(
        "employer_shortlist.html",
        candidates=candidates,
        postings=postings,
        selected_posting=posting_id,
        selected_status=status,
        shortlisted_count=sum(1 for c in candidates if c["status"] == "Shortlisted"),
        pending_count=sum(1 for c in candidates if c["status"] == "Pending"),
        is_filtered=bool(posting_id or status),
    )


def _change(action, application_id, success_message):
    verify_csrf()
    posting_id, status = _clean_filters(request.form, "f_posting", "f_status")
    try:
        result = action(application_id, session["user_id"])
    except Exception:
        log.exception("Could not update application %s", application_id)
        flash("We couldn't update that application. Please try again.", "error")
        return _back(posting_id, status)

    if result == "not_found":  # UC-17: not the owner of this posting
        log.warning("Security violation: user %s tried to change application %s",
                    session["user_id"], application_id)
        abort(403)
    if result == "ok":
        flash(success_message, "success")
    else:
        flash(*_MESSAGES[result])
    return _back(posting_id, status)


@shortlist_bp.route("/employer/applications/<int:application_id>/shortlist", methods=["POST"])
@role_required("Employer")
def add_to_shortlist(application_id):
    return _change(Shortlist.shortlist, application_id, "Candidate shortlisted.")


@shortlist_bp.route("/employer/applications/<int:application_id>/unshortlist", methods=["POST"])
@role_required("Employer")
def remove_from_shortlist(application_id):
    return _change(Shortlist.unshortlist, application_id, "Candidate moved back to Pending.")
