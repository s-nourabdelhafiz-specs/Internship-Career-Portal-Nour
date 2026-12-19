"""Skills Management (student): view, add and remove skills."""
import logging

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   session, url_for)

from controllers.access import csrf_token, role_required, verify_csrf
from models.skill import MAX_SKILLS, Skill

log = logging.getLogger(__name__)

skills_bp = Blueprint("skills", __name__)


@skills_bp.context_processor
def _inject_csrf():
    return {"csrf_token": csrf_token}


@skills_bp.route("/student/skills")
@role_required("Student")
def manage():
    try:
        skills = Skill.list_for_user(session["user_id"])
    except Exception:
        log.exception("Could not load skills for user %s", session["user_id"])
        flash("We couldn't load your skills right now. Please try again.", "error")
        skills = []
    if skills is None:
        abort(404)
    return render_template("student_skills.html", skills=skills, max_skills=MAX_SKILLS)


@skills_bp.route("/student/skills/add", methods=["POST"])
@role_required("Student")
def add():
    verify_csrf()
    raw = request.form.get("skill", "")
    if not raw.strip():
        flash("Enter at least one skill.", "warning")
        return redirect(url_for("skills.manage"))
    try:
        result = Skill.add(session["user_id"], raw)
    except LookupError:
        abort(404)
    except Exception:
        log.exception("Could not add skills for user %s", session["user_id"])
        flash("We couldn't save your skills. Please try again.", "error")
        return redirect(url_for("skills.manage"))

    if result["added"]:
        flash("Added: " + ", ".join(result["added"]) + ".", "success")
    if result["duplicates"]:
        flash("Already in your list: " + ", ".join(result["duplicates"]) + ".", "warning")
    if result["invalid"]:
        flash("Skipped (use letters, numbers, spaces and + # . / & -, max 40 characters): "
              + ", ".join(result["invalid"]) + ".", "warning")
    if result["limit_reached"]:
        flash(f"You can keep up to {MAX_SKILLS} skills. Remove one to add another.", "warning")
    return redirect(url_for("skills.manage"))


@skills_bp.route("/student/skills/remove", methods=["POST"])
@role_required("Student")
def remove():
    verify_csrf()
    name = request.form.get("skill", "")
    try:
        removed = Skill.remove(session["user_id"], name)
    except LookupError:
        abort(404)
    except Exception:
        log.exception("Could not remove a skill for user %s", session["user_id"])
        flash("We couldn't remove that skill. Please try again.", "error")
        return redirect(url_for("skills.manage"))
    flash("Skill removed." if removed else "That skill was not in your list.",
          "success" if removed else "warning")
    return redirect(url_for("skills.manage"))
